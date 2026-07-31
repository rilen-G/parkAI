from math import log
from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

from ..schemas import Box, Detection
from .ph_plate import normalize_ocr, process_philippine_plate


def ocr_candidate_score(item: dict) -> float | None:
    """Score only OCR text that can become a supported Philippine plate."""
    result = process_philippine_plate(item.get("text"), item.get("confidence"))
    if not result.is_valid or result.is_ambiguous:
        return None
    exact_bonus = 100 if not result.was_corrected else 0
    return exact_bonus + (result.ocr_confidence or 0) * 10 - result.correction_count


def select_ocr_candidate(candidates: list[dict]) -> tuple[str | None, float | None]:
    valid = [(item, ocr_candidate_score(item)) for item in candidates]
    valid = [(item, score) for item, score in valid if score is not None]
    if not valid:
        return None, None
    best, _ = max(valid, key=lambda pair: pair[1])
    confidence = best.get("confidence")
    return str(best["text"]), float(confidence) if confidence is not None else None


def _area(detection: Detection) -> int:
    box = detection.bounding_box
    return max(0, box.x2 - box.x1) * max(0, box.y2 - box.y1)


def plate_aspect_ratio(detection: Detection) -> float:
    box = detection.bounding_box
    height = max(0, box.y2 - box.y1)
    return (max(0, box.x2 - box.x1) / height) if height else 0


def is_plausible_plate(
    detection: Detection,
    min_aspect_ratio: float = 1.0,
    max_aspect_ratio: float = 7.0,
) -> bool:
    """Reject vertical signs and extreme banners before OCR."""
    ratio = plate_aspect_ratio(detection)
    return min_aspect_ratio <= ratio <= max_aspect_ratio


def plate_candidate_score(detection: Detection) -> float:
    """Balance detector confidence, plate-like shape, and visible area."""
    ratio = plate_aspect_ratio(detection)
    shape_score = max(0.0, 1.0 - abs(log(max(ratio, .01) / 3.2)) / log(7.0))
    image_area = max(1, detection.image_width * detection.image_height)
    area_score = min(1.0, _area(detection) / image_area / .08)
    return detection.confidence * .55 + shape_score * .30 + area_score * .15


def select_closest_plate(
    detections: list[Detection],
    min_aspect_ratio: float = 1.0,
    max_aspect_ratio: float = 7.0,
) -> Detection | None:
    """Select the strongest geometrically plausible plate candidate."""
    plausible = [
        detection for detection in detections
        if is_plausible_plate(detection, min_aspect_ratio, max_aspect_ratio)
    ]
    if not plausible:
        return None
    return max(plausible, key=lambda plate: (plate_candidate_score(plate), plate.confidence, _area(plate)))


class ModelRegistry:
    """Load independent plate, vehicle, and OCR models."""

    def __init__(
        self,
        plate_path: Path,
        threshold: float,
        ocr_model: str = "cct-s-v2-global-model",
        vehicle_path: Path | None = None,
        vehicle_threshold: float = 0.25,
        motorcycle_threshold: float = 0.15,
    ):
        self.plate_path = plate_path
        self.threshold = threshold
        self.ocr_model = ocr_model
        self.vehicle_path = vehicle_path
        self.vehicle_threshold = vehicle_threshold
        self.motorcycle_threshold = motorcycle_threshold
        self.plate = None
        self.vehicle = None
        self.reader = None
        self.warnings: list[str] = []

    def load(self):
        try:
            from ultralytics import YOLO
        except Exception as exc:
            self.warnings.append(f"Model loading unavailable: {type(exc).__name__}")
        else:
            if self.plate_path.exists():
                try:
                    self.plate = YOLO(str(self.plate_path))
                except Exception as exc:
                    self.warnings.append(f"License-plate model loading unavailable: {type(exc).__name__}")
            else:
                self.warnings.append("License-plate model file is missing.")
            if self.vehicle_path and self.vehicle_path.exists():
                try:
                    self.vehicle = YOLO(str(self.vehicle_path))
                except Exception as exc:
                    self.warnings.append(f"Vehicle model loading unavailable: {type(exc).__name__}")
            elif self.vehicle_path:
                self.warnings.append("Vehicle model file is missing; plate scanning remains available.")
        try:
            from fast_plate_ocr import LicensePlateRecognizer
            self.reader = LicensePlateRecognizer(self.ocr_model, device="cpu")
        except Exception as exc:
            self.warnings.append(f"OCR loading unavailable: {type(exc).__name__}")

    def detect(
        self,
        model,
        image: Image.Image,
        *,
        threshold: float | None = None,
        class_ids: tuple[int, ...] | None = None,
    ) -> list[Detection]:
        detections = []
        options = {
            "conf": self.threshold if threshold is None else threshold,
            "verbose": False,
        }
        if class_ids is not None:
            options["classes"] = list(class_ids)
        result = model.predict(image, **options)[0]
        names = result.names
        for box in result.boxes:
            cls = int(box.cls[0])
            confidence = float(box.conf[0])
            x1, y1, x2, y2 = map(float, box.xyxy[0])
            x1 = max(0, min(image.width, int(x1)))
            y1 = max(0, min(image.height, int(y1)))
            x2 = max(0, min(image.width, int(x2)))
            y2 = max(0, min(image.height, int(y2)))
            if x2 <= x1 or y2 <= y1:
                continue
            detections.append(Detection(
                class_id=cls,
                class_name=str(names.get(cls, cls) if isinstance(names, dict) else names[cls]),
                confidence=confidence,
                bounding_box=Box(x1=x1, y1=y1, x2=x2, y2=y2),
                image_width=image.width,
                image_height=image.height,
            ))
        return detections

    def detect_vehicles(self, image: Image.Image) -> list[Detection]:
        """Detect only COCO road vehicles that commonly carry license plates."""
        if not self.vehicle:
            return []
        candidates = self.detect(
            self.vehicle,
            image,
            threshold=min(self.vehicle_threshold, self.motorcycle_threshold),
            class_ids=(2, 3, 5, 7),
        )
        return [
            detection for detection in candidates
            if detection.confidence >= (
                self.motorcycle_threshold
                if detection.class_id == 3 or detection.class_name.lower() == "motorcycle"
                else self.vehicle_threshold
            )
        ]

    def ocr(self, crop: Image.Image):
        if not self.reader:
            return None, None, []
        import numpy as np

        rgb = crop.convert("RGB")
        variants = [
            np.asarray(rgb, dtype=np.uint8),
            np.asarray(ImageEnhance.Contrast(rgb).enhance(1.35), dtype=np.uint8),
            np.asarray(ImageEnhance.Sharpness(rgb).enhance(1.6), dtype=np.uint8),
            np.asarray(ImageOps.autocontrast(rgb), dtype=np.uint8),
        ]
        predictions = self.reader.run(variants, return_confidence=True)
        candidates = []
        for prediction in predictions:
            raw_plate = getattr(prediction, "plate", prediction if isinstance(prediction, str) else "")
            cleaned = normalize_ocr(str(raw_plate))
            if not cleaned:
                continue
            probabilities = getattr(prediction, "char_probs", None)
            confidence = None
            if probabilities is not None:
                values = np.asarray(probabilities, dtype=float).reshape(-1)
                values = values[np.isfinite(values)]
                if values.size:
                    confidence = float(values.mean())
            validation = process_philippine_plate(cleaned, confidence)
            candidates.append({
                "text": cleaned,
                "confidence": confidence,
                "validated_text": validation.final_text,
                "is_valid": validation.is_valid and not validation.is_ambiguous,
                "rejection_reason": validation.rejection_reason,
                "matched_pattern": validation.matched_pattern,
            })
        text, confidence = select_ocr_candidate(candidates)
        if text is None and candidates:
            fallback = max(candidates, key=lambda item: item.get("confidence") or 0)
            text, confidence = fallback["text"], fallback.get("confidence")
        return text, confidence, candidates
