import re
from pathlib import Path
from typing import Any
from PIL import Image
from ..schemas import Box, Detection
from .violation_rules import ComponentObservation

def normalize_ocr(text: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())


def plate_candidate_score(item: dict) -> float | None:
    """Score likely plate text while rejecting labels and cross-line OCR joins."""
    text = normalize_ocr(item.get("text"))
    if not 4 <= len(text) <= 8:
        return None

    confidence = float(item.get("confidence", 0))
    has_letters = any(char.isalpha() for char in text)
    has_digits = any(char.isdigit() for char in text)
    # Most plates contain a mixture of letters and digits. This is a ranking
    # preference, rather than a hard rule, so valid all-letter/number plates
    # can still be selected when they are the best readable candidate.
    format_bonus = 3.0 if has_letters and has_digits else 1.0 if has_digits else 0.0
    return confidence * 10 + len(text) + format_bonus


def select_ocr_candidate(candidates: list[dict]) -> tuple[str | None, float | None]:
    valid = [(item, plate_candidate_score(item)) for item in candidates]
    valid = [(item, score) for item, score in valid if score is not None]
    if not valid:
        return None, None
    best, _ = max(valid, key=lambda pair: pair[1])
    return str(best["text"]), float(best["confidence"])


def line_candidates(results: list) -> list[dict]:
    """Join EasyOCR words only when they occupy the same visual text row."""
    words = []
    for box, text, confidence in results:
        cleaned = normalize_ocr(str(text))
        if not cleaned:
            continue
        xs = [float(point[0]) for point in box]
        ys = [float(point[1]) for point in box]
        words.append({
            "text": cleaned,
            "confidence": float(confidence),
            "x1": min(xs),
            "x2": max(xs),
            "center_y": (min(ys) + max(ys)) / 2,
            "height": max(1.0, max(ys) - min(ys)),
        })

    lines: list[list[dict]] = []
    for word in sorted(words, key=lambda item: item["center_y"]):
        for line in lines:
            line_center = sum(item["center_y"] for item in line) / len(line)
            line_height = max(item["height"] for item in line)
            tolerance = max(line_height, word["height"]) * 0.55
            if abs(word["center_y"] - line_center) <= tolerance:
                line.append(word)
                break
        else:
            lines.append([word])

    candidates = []
    for line in lines:
        ordered = sorted(line, key=lambda item: item["x1"])
        candidates.append({
            "text": "".join(item["text"] for item in ordered),
            "confidence": sum(item["confidence"] for item in ordered) / len(ordered),
        })
    return candidates

class ModelRegistry:
    def __init__(self, plate_path: Path, component_path: Path, model_dir: Path, threshold: float, component_threshold: float):
        self.plate_path, self.component_path, self.model_dir = plate_path, component_path, model_dir
        self.threshold, self.component_threshold = threshold, component_threshold
        self.plate = None; self.component = None; self.reader = None; self.violations: dict[str, Any] = {}; self.failed: list[str] = []; self.warnings: list[str] = []
    def load(self):
        try:
            from ultralytics import YOLO
            if self.plate_path.exists(): self.plate = YOLO(str(self.plate_path))
            else: self.warnings.append("License-plate model file is missing.")
            if self.component_path.exists(): self.component = YOLO(str(self.component_path))
            else: self.warnings.append("Parking component model file is missing.")
            for path in self.model_dir.glob("*.pt"):
                if path.resolve() in {self.plate_path.resolve(), self.component_path.resolve()}: continue
                try: self.violations[path.name] = YOLO(str(path))
                except Exception: self.failed.append(path.name)
        except Exception as exc: self.warnings.append(f"Model loading unavailable: {type(exc).__name__}")
        try:
            import easyocr
            self.reader = easyocr.Reader(["en"], gpu=False)
        except Exception as exc: self.warnings.append(f"OCR loading unavailable: {type(exc).__name__}")
    def detect(self, model, image: Image.Image) -> list[Detection]:
        detections = []
        result = model.predict(image, conf=self.threshold, verbose=False)[0]
        names = result.names
        for box in result.boxes:
            cls = int(box.cls[0]); conf = float(box.conf[0]); x1,y1,x2,y2 = map(float, box.xyxy[0])
            x1=max(0,min(image.width,int(x1))); y1=max(0,min(image.height,int(y1))); x2=max(0,min(image.width,int(x2))); y2=max(0,min(image.height,int(y2)))
            if x2 <= x1 or y2 <= y1: continue
            detections.append(Detection(class_id=cls, class_name=str(names.get(cls, cls) if isinstance(names,dict) else names[cls]), confidence=conf,
                bounding_box=Box(x1=x1,y1=y1,x2=x2,y2=y2), image_width=image.width,image_height=image.height))
        return detections
    def detect_components(self, image: Image.Image) -> list[ComponentObservation]:
        if self.component is None:
            return []
        import numpy as np

        result = self.component.predict(
            image,
            conf=self.component_threshold,
            verbose=False,
            retina_masks=True,
        )[0]
        names = result.names
        mask_data = result.masks.data.cpu().numpy() if result.masks is not None else None
        observations: list[ComponentObservation] = []
        for index, box in enumerate(result.boxes):
            class_id = int(box.cls[0]); confidence = float(box.conf[0]); x1, y1, x2, y2 = map(float, box.xyxy[0])
            x1=max(0,min(image.width,int(x1))); y1=max(0,min(image.height,int(y1))); x2=max(0,min(image.width,int(x2))); y2=max(0,min(image.height,int(y2)))
            if x2 <= x1 or y2 <= y1:
                continue
            class_name = str(names.get(class_id, class_id) if isinstance(names, dict) else names[class_id])
            detection = Detection(
                class_id=class_id,
                class_name=class_name,
                confidence=confidence,
                bounding_box=Box(x1=x1, y1=y1, x2=x2, y2=y2),
                image_width=image.width,
                image_height=image.height,
            )
            mask = None
            if mask_data is not None and index < len(mask_data):
                mask = mask_data[index] > 0.5
                if mask.shape != (image.height, image.width):
                    mask_image = Image.fromarray(mask.astype(np.uint8) * 255)
                    mask = np.array(mask_image.resize(image.size, Image.Resampling.NEAREST)) > 0
            observations.append(ComponentObservation(detection=detection, mask=mask))
        return observations
    def ocr(self, crop: Image.Image):
        if not self.reader: return None, None, []
        import cv2
        import numpy as np
        scale = max(2, min(4, 320 // max(crop.width, 1)))
        gray = np.array(crop.convert("L").resize((crop.width*scale, crop.height*scale)))
        gray = cv2.bilateralFilter(gray, 7, 35, 35)
        variants = [np.array(crop), gray, cv2.equalizeHist(gray), cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)[1]]
        candidates=[]
        for variant in variants:
            results = self.reader.readtext(variant, allowlist="ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789", detail=1, paragraph=False)
            for box, text, conf in results:
                cleaned = normalize_ocr(str(text))
                if cleaned: candidates.append({"text": cleaned, "confidence": float(conf)})
            candidates.extend(line_candidates(results))
        text, confidence = select_ocr_candidate(candidates)
        return text, confidence, candidates
