import io
import json
import logging
import time
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from PIL import Image, ImageDraw, ImageEnhance, ImageOps, UnidentifiedImageError

from .auth import require_user
from .config import settings
from .schemas import HealthResponse, ParkingViolation, PlateResult, Processing, ProcessResponse, VehicleResult, ViolationResult
from .services.exif import extract_metadata
from .services.models import ModelRegistry, is_plausible_plate, select_closest_plate
from .services.parking_violations import PARKING_VIOLATIONS, selected_violations
from .services.ph_plate import process_philippine_plate
from .services.persistence import persist_supabase, save_record

log = logging.getLogger(__name__)
registry = ModelRegistry(
    settings.model_path,
    settings.threshold,
    settings.ocr_model,
    settings.vehicle_model_path,
    settings.vehicle_threshold,
    settings.motorcycle_threshold,
)
for folder in ("uploads", "plate_crops", "annotated", "records"):
    (settings.data_dir / folder).mkdir(parents=True, exist_ok=True)


@asynccontextmanager
async def lifespan(app: FastAPI):
    registry.load()
    yield


app = FastAPI(title="parkAI API", version="2.0.0", lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=[settings.frontend_origin], allow_credentials=False, allow_methods=["GET", "POST"], allow_headers=["*"])
app.mount("/files/uploads", StaticFiles(directory=settings.data_dir / "uploads"), name="uploads")
app.mount("/files/plate-crops", StaticFiles(directory=settings.data_dir / "plate_crops"), name="crops")
app.mount("/files/annotated", StaticFiles(directory=settings.data_dir / "annotated"), name="annotated")


def error(status: int, code: str, message: str):
    return JSONResponse(status_code=status, content={"detail": {"code": code, "message": message}})


@app.exception_handler(RequestValidationError)
async def validation_error(_, exc):
    return error(422, "invalid_request", "Select a JPEG or PNG image and use valid parking-violation choices.")


@app.exception_handler(HTTPException)
async def http_error(_, exc):
    if isinstance(exc.detail, dict):
        return JSONResponse(status_code=exc.status_code, content={"detail": exc.detail})
    return error(exc.status_code, "request_error", str(exc.detail))


@app.get("/api/health", response_model=HealthResponse)
def health():
    return HealthResponse(
        status="ok" if registry.plate else "degraded",
        plate_model_found=settings.model_path.exists(),
        plate_model_loaded=registry.plate is not None,
        vehicle_model_found=settings.vehicle_model_path.exists(),
        vehicle_model_loaded=registry.vehicle is not None,
        ocr_available=registry.reader is not None,
        supabase_enabled=settings.enable_supabase,
        violation_model_count=0,
        warnings=registry.warnings,
    )


@app.get("/api/parking-violations", response_model=list[ParkingViolation])
def parking_violations():
    """Return grounded choices for a human reviewer, never model findings."""
    return list(PARKING_VIOLATIONS)


def parse_violation_codes(value: str) -> list[str]:
    try:
        parsed = json.loads(value)
    except json.JSONDecodeError as exc:
        raise HTTPException(422, {"code": "invalid_violations", "message": "Parking-violation choices must be valid JSON."}) from exc
    if not isinstance(parsed, list) or not all(isinstance(code, str) for code in parsed):
        raise HTTPException(422, {"code": "invalid_violations", "message": "Parking-violation choices must be a list of codes."})
    try:
        return [item.code for item in selected_violations(parsed)]
    except ValueError as exc:
        raise HTTPException(422, {"code": "invalid_violations", "message": str(exc)}) from exc


@app.post("/api/process-image", response_model=ProcessResponse)
async def process_image(
    image: UploadFile = File(...),
    violations: str = Form("[]"),
    user=Depends(require_user),
):
    started = time.perf_counter()
    violation_codes = parse_violation_codes(violations)
    allowed = {"image/jpeg": {".jpg", ".jpeg"}, "image/png": {".png"}}
    suffix = Path(image.filename or "").suffix.lower()
    if image.content_type not in allowed or suffix not in allowed.get(image.content_type, set()):
        raise HTTPException(415, {"code": "unsupported_file_type", "message": "Use a JPEG, JPG, or PNG image."})
    raw = await image.read(settings.max_upload_bytes + 1)
    if not raw:
        raise HTTPException(400, {"code": "empty_upload", "message": "The selected file is empty."})
    if len(raw) > settings.max_upload_bytes:
        raise HTTPException(413, {"code": "file_too_large", "message": "The image exceeds the 15 MB upload limit."})
    try:
        source = Image.open(io.BytesIO(raw))
        source.verify()
        source = Image.open(io.BytesIO(raw))
    except (UnidentifiedImageError, OSError) as exc:
        raise HTTPException(400, {"code": "corrupt_image", "message": "This file could not be decoded as an image."}) from exc

    metadata = extract_metadata(source)
    corrected = ImageOps.exif_transpose(source).convert("RGB")
    record_id = str(uuid.uuid4())
    ext = ".jpg" if image.content_type == "image/jpeg" else ".png"
    filename = f"{record_id}{ext}"
    original_path = settings.data_dir / "uploads" / filename
    original_path.write_bytes(raw)

    warnings: list[str] = []
    vehicle_detections = []
    vehicle_check_succeeded = False
    if registry.vehicle:
        try:
            vehicle_detections = registry.detect_vehicles(corrected)
            vehicle_check_succeeded = True
        except Exception as exc:
            log.exception("Vehicle inference failed")
            warnings.append(f"Vehicle detection failed: {type(exc).__name__}; plate scanning continued.")
    else:
        warnings.append("Vehicle detection is unavailable; plate scanning continued.")

    detections = []
    if registry.plate:
        try:
            detections = registry.detect(registry.plate, corrected)
        except Exception as exc:
            log.exception("Plate inference failed")
            warnings.append(f"Plate detection failed: {type(exc).__name__}")
    else:
        warnings.append("License-plate model is unavailable; image metadata was still preserved.")

    primary = select_closest_plate(
        detections,
        settings.min_plate_aspect_ratio,
        settings.max_plate_aspect_ratio,
    )
    crop_path = None
    crop_url = None
    raw_text = None
    ocr_confidence = None
    ocr_candidates = []
    plate_validation = process_philippine_plate(None)
    if primary:
        box = primary.bounding_box
        padding = settings.crop_padding
        crop = corrected.crop((max(0, box.x1 - padding), max(0, box.y1 - padding), min(corrected.width, box.x2 + padding), min(corrected.height, box.y2 + padding)))
        crop = ImageEnhance.Contrast(crop).enhance(1.15)
        crop_path = settings.data_dir / "plate_crops" / f"{record_id}.jpg"
        crop.save(crop_path, quality=94)
        crop_url = f"/files/plate-crops/{record_id}.jpg"
        try:
            raw_text, ocr_confidence, ocr_candidates = registry.ocr(crop)
            plate_validation = process_philippine_plate(
                raw_text,
                ocr_confidence,
                min_ocr_confidence=settings.min_ocr_confidence,
                max_corrections=settings.max_ocr_corrections,
            )
        except Exception as exc:
            log.exception("OCR failed")
            warnings.append(f"Plate detected, but OCR failed: {type(exc).__name__}")
        if not raw_text:
            warnings.append("A plate was detected, but no readable text was returned by OCR.")
        elif not plate_validation.is_valid or plate_validation.is_ambiguous:
            warnings.append(f"OCR text was not confirmed as a supported Philippine plate ({plate_validation.rejection_reason}).")
    elif detections:
        warnings.append("Detector candidates were rejected because their shape did not resemble a license plate.")
    elif vehicle_check_succeeded and not vehicle_detections:
        warnings.append("No supported vehicle or license plate was detected in this image.")
    else:
        warnings.append("No license plate was detected in this image.")

    annotated = corrected.copy()
    draw = ImageDraw.Draw(annotated)
    for detection in vehicle_detections:
        box = detection.bounding_box
        draw.rectangle((box.x1, box.y1, box.x2, box.y2), outline=(25, 126, 96), width=3)
        draw.text(
            (box.x1, max(0, box.y1 - 18)),
            f"{detection.class_name.title()} {detection.confidence:.0%}",
            fill=(8, 35, 55),
            stroke_width=2,
            stroke_fill="white",
        )
    for detection in detections:
        box = detection.bounding_box
        plausible = is_plausible_plate(
            detection,
            settings.min_plate_aspect_ratio,
            settings.max_plate_aspect_ratio,
        )
        width = 5 if detection is primary else 3
        outline = (22, 94, 156) if plausible else (180, 83, 9)
        draw.rectangle((box.x1, box.y1, box.x2, box.y2), outline=outline, width=width)
        label = f"{'Plate candidate' if plausible else 'Rejected shape'} {detection.confidence:.0%}"
        if detection is primary and plate_validation.final_text:
            label += f" - {plate_validation.final_text}"
        draw.text((box.x1, max(0, box.y1 - 18)), label, fill=(8, 35, 55), stroke_width=2, stroke_fill="white")
    annotated_path = settings.data_dir / "annotated" / f"{record_id}.jpg"
    annotated.save(annotated_path, quality=92)

    selected = selected_violations(violation_codes)
    detection_state = (
        "confirmed"
        if primary and plate_validation.is_valid and not plate_validation.is_ambiguous
        else "possible"
        if primary
        else "none"
    )
    plate = PlateResult(
        found=bool(primary),
        detection_state=detection_state,
        raw_text=raw_text,
        clean_text=plate_validation.final_text,
        normalized_text=plate_validation.normalized_text,
        matched_pattern=plate_validation.matched_pattern,
        is_valid=plate_validation.is_valid,
        was_corrected=plate_validation.was_corrected,
        is_ambiguous=plate_validation.is_ambiguous,
        correction_count=plate_validation.correction_count,
        corrections=plate_validation.corrections,
        validation_status=plate_validation.rejection_reason,
        ocr_confidence=plate_validation.ocr_confidence,
        detection_confidence=primary.confidence if primary else None,
        bounding_box=primary.bounding_box if primary else None,
        crop_url=crop_url,
        detections=detections,
        ocr_candidates=ocr_candidates,
    )
    vehicle = VehicleResult(
        available=vehicle_check_succeeded,
        found=bool(vehicle_detections),
        status="detected" if vehicle_detections else "not_detected" if vehicle_check_succeeded else "unavailable",
        model=settings.vehicle_model_path.name,
        confidence=max((item.confidence for item in vehicle_detections), default=None),
        detections=vehicle_detections,
    )
    violation_result = ViolationResult(selected=selected)
    result = ProcessResponse(
        id=record_id,
        original_image_url=f"/files/uploads/{filename}",
        annotated_image_url=f"/files/annotated/{record_id}.jpg",
        plate=plate,
        vehicle=vehicle,
        metadata=metadata,
        violations=violation_result,
        processing=Processing(
            plate_model=settings.model_path.name,
            vehicle_model=settings.vehicle_model_path.name,
            device="cpu",
            processing_time_ms=int((time.perf_counter() - started) * 1000),
        ),
        warnings=warnings,
    )
    payload = result.model_dump()
    payload["created_at"] = datetime.now(timezone.utc).isoformat()
    files = {"original": original_path, "annotated": annotated_path}
    if crop_path:
        files["crop"] = crop_path
    persist_supabase(settings, payload, files, warnings, str(user.id))
    payload["warnings"] = warnings
    save_record(settings.data_dir / "records" / f"{record_id}.json", payload)
    return ProcessResponse(**payload)
