from pathlib import Path

from PIL import Image, ImageEnhance, ImageOps

from ..schemas import Box, Detection
from .ph_plate import normalize_ocr, process_philippine_plate


def plate_candidate_score(item: dict) -> float | None:
    """Score only OCR text that can become a supported Philippine plate."""
    result = process_philippine_plate(item.get("text"), item.get("confidence"))
    if not result.is_valid or result.is_ambiguous:
        return None
    exact_bonus = 100 if not result.was_corrected else 0
    return exact_bonus + (result.ocr_confidence or 0) * 10 - result.correction_count


def select_ocr_candidate(candidates: list[dict]) -> tuple[str | None, float | None]:
    valid = [(item, plate_candidate_score(item)) for item in candidates]
    valid = [(item, score) for item, score in valid if score is not None]
    if not valid:
        return None, None
    best, _ = max(valid, key=lambda pair: pair[1])
    confidence = best.get("confidence")
    return str(best["text"]), float(confidence) if confidence is not None else None


def _area(detection: Detection) -> int:
    box = detection.bounding_box
    return max(0, box.x2 - box.x1) * max(0, box.y2 - box.y1)


def select_closest_plate(detections: list[Detection]) -> Detection | None:
    """Use the largest plate box as a deterministic closest-vehicle proxy."""
    if not detections:
        return None
    return max(detections, key=lambda plate: (_area(plate), plate.confidence))


class ModelRegistry:
    """Load the supplied detector and the OCR recognizer used on its crop."""

    def __init__(self, plate_path: Path, threshold: float, ocr_model: str = "cct-s-v2-global-model"):
        self.plate_path = plate_path
        self.threshold = threshold
        self.ocr_model = ocr_model
        self.plate = None
        self.reader = None
        self.warnings: list[str] = []

    def load(self):
        try:
            from ultralytics import YOLO
            if self.plate_path.exists():
                self.plate = YOLO(str(self.plate_path))
            else:
                self.warnings.append("License-plate model file is missing.")
        except Exception as exc:
            self.warnings.append(f"Model loading unavailable: {type(exc).__name__}")
        try:
            from fast_plate_ocr import LicensePlateRecognizer
            self.reader = LicensePlateRecognizer(self.ocr_model, device="cpu")
        except Exception as exc:
            self.warnings.append(f"OCR loading unavailable: {type(exc).__name__}")

    def detect(self, model, image: Image.Image) -> list[Detection]:
        detections = []
        result = model.predict(image, conf=self.threshold, verbose=False)[0]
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
