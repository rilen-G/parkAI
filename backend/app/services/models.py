import re
from pathlib import Path
from typing import Any
from PIL import Image
from ..schemas import Box, Detection

def normalize_ocr(text: str | None) -> str:
    return re.sub(r"[^A-Z0-9]", "", (text or "").upper())

def select_ocr_candidate(candidates: list[dict]) -> tuple[str | None, float | None]:
    valid = [item for item in candidates if len(normalize_ocr(item.get("text"))) >= 3]
    if not valid:
        return None, None
    best = max(valid, key=lambda item: (float(item.get("confidence", 0)) * min(len(normalize_ocr(item.get("text"))), 10), len(normalize_ocr(item.get("text")))))
    return str(best["text"]), float(best["confidence"])

class ModelRegistry:
    def __init__(self, plate_path: Path, model_dir: Path, threshold: float):
        self.plate_path, self.model_dir, self.threshold = plate_path, model_dir, threshold
        self.plate = None; self.reader = None; self.violations: dict[str, Any] = {}; self.failed: list[str] = []; self.warnings: list[str] = []
    def load(self):
        try:
            from ultralytics import YOLO
            if self.plate_path.exists(): self.plate = YOLO(str(self.plate_path))
            else: self.warnings.append("License-plate model file is missing.")
            for path in self.model_dir.glob("*.pt"):
                if path.resolve() == self.plate_path.resolve(): continue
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
            if len(results) > 1:
                ordered = sorted(results, key=lambda item: min(point[0] for point in item[0]))
                combined = normalize_ocr("".join(str(item[1]) for item in ordered))
                if combined:
                    confidence = sum(float(item[2]) for item in ordered) / len(ordered)
                    candidates.append({"text": combined, "confidence": confidence})
        text, confidence = select_ocr_candidate(candidates)
        return text, confidence, candidates
