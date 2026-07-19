from typing import Any
from pydantic import BaseModel, Field

class Box(BaseModel):
    x1: int; y1: int; x2: int; y2: int
class Detection(BaseModel):
    class_id: int; class_name: str; confidence: float; bounding_box: Box
    image_width: int; image_height: int
class Metadata(BaseModel):
    captured_at: str | None = None
    latitude: float | None = None; longitude: float | None = None
    gps_available: bool = False
    camera_make: str | None = None; camera_model: str | None = None
    orientation: int | None = None; image_width: int | None = None; image_height: int | None = None
    exif: dict[str, Any] = Field(default_factory=dict)
class PlateResult(BaseModel):
    found: bool = False
    raw_text: str | None = None; clean_text: str | None = None
    ocr_confidence: float | None = None; detection_confidence: float | None = None
    bounding_box: Box | None = None; crop_url: str | None = None
    detections: list[Detection] = Field(default_factory=list)
    ocr_candidates: list[dict[str, Any]] = Field(default_factory=list)


class ViolationFinding(BaseModel):
    violation_type: str
    label: str
    confidence: float
    spatial_score: float
    vehicle: Detection
    evidence: Detection
    reason: str


class ViolationResult(BaseModel):
    available: bool = False
    model_name: str | None = None
    models_loaded: list[str] = Field(default_factory=list)
    models_failed: list[str] = Field(default_factory=list)
    components: list[Detection] = Field(default_factory=list)
    findings: list[ViolationFinding] = Field(default_factory=list)
    detections: list[dict[str, Any]] = Field(default_factory=list)
    review_required: bool = True
    message: str
class Processing(BaseModel):
    plate_model: str = "license_plate.pt"; component_model: str | None = None; device: str = "cpu"; processing_time_ms: int
class ProcessResponse(BaseModel):
    id: str; status: str = "completed"; original_image_url: str; annotated_image_url: str
    plate: PlateResult; metadata: Metadata; violations: ViolationResult; processing: Processing
    warnings: list[str] = Field(default_factory=list)
class HealthResponse(BaseModel):
    status: str; plate_model_found: bool; plate_model_loaded: bool; ocr_available: bool
    component_model_found: bool = False; component_model_loaded: bool = False
    supabase_enabled: bool; violation_model_count: int; warnings: list[str] = Field(default_factory=list)
class ErrorDetail(BaseModel):
    code: str; message: str
