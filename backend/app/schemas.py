from typing import Any, Literal

from pydantic import BaseModel, Field


class Box(BaseModel):
    x1: int
    y1: int
    x2: int
    y2: int


class Detection(BaseModel):
    class_id: int
    class_name: str
    confidence: float
    bounding_box: Box
    image_width: int
    image_height: int


class Metadata(BaseModel):
    captured_at: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    gps_available: bool = False
    camera_make: str | None = None
    camera_model: str | None = None
    orientation: int | None = None
    image_width: int | None = None
    image_height: int | None = None
    exif: dict[str, Any] = Field(default_factory=dict)


class PlateResult(BaseModel):
    found: bool = False
    detection_state: Literal["confirmed", "possible", "none"] = "none"
    raw_text: str | None = None
    clean_text: str | None = None
    normalized_text: str = ""
    matched_pattern: str | None = None
    is_valid: bool = False
    was_corrected: bool = False
    is_ambiguous: bool = False
    correction_count: int = 0
    corrections: list[dict[str, Any]] = Field(default_factory=list)
    validation_status: str | None = None
    ocr_confidence: float | None = None
    detection_confidence: float | None = None
    bounding_box: Box | None = None
    crop_url: str | None = None
    detections: list[Detection] = Field(default_factory=list)
    ocr_candidates: list[dict[str, Any]] = Field(default_factory=list)


class VehicleResult(BaseModel):
    available: bool = False
    found: bool = False
    status: Literal["detected", "not_detected", "unavailable"] = "unavailable"
    model: str = "yolo26n.pt"
    confidence: float | None = None
    detections: list[Detection] = Field(default_factory=list)


class ParkingViolation(BaseModel):
    code: str
    label: str
    description: str
    legal_basis: str
    source_name: str
    source_url: str
    scope: str


class ViolationResult(BaseModel):
    selected: list[ParkingViolation] = Field(default_factory=list)
    review_required: bool = True
    message: str = "Selected by the reviewer. Confirm the facts and applicable local ordinance before enforcement."


class Processing(BaseModel):
    plate_model: str = "license_plate.pt"
    vehicle_model: str = "yolo26n.pt"
    device: str = "cpu"
    processing_time_ms: int


class ProcessResponse(BaseModel):
    id: str
    status: str = "completed"
    original_image_url: str
    annotated_image_url: str
    plate: PlateResult
    vehicle: VehicleResult
    metadata: Metadata
    violations: ViolationResult
    processing: Processing
    warnings: list[str] = Field(default_factory=list)


class HealthResponse(BaseModel):
    status: str
    plate_model_found: bool
    plate_model_loaded: bool
    vehicle_model_found: bool = False
    vehicle_model_loaded: bool = False
    ocr_available: bool = False
    supabase_enabled: bool
    violation_model_count: int = 0
    warnings: list[str] = Field(default_factory=list)


class ErrorDetail(BaseModel):
    code: str
    message: str
