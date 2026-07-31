from dataclasses import dataclass
from pathlib import Path
import os
from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")
ROOT = Path(__file__).resolve().parents[2]

@dataclass(frozen=True)
class Settings:
    root: Path = ROOT
    model_path: Path = ROOT / os.getenv("LICENSE_PLATE_MODEL_PATH", "models/license_plate.pt")
    vehicle_model_path: Path = ROOT / os.getenv("VEHICLE_MODEL_PATH", "models/yolo26n.pt")
    data_dir: Path = ROOT / "data"
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
    threshold: float = float(os.getenv("PLATE_CONFIDENCE_THRESHOLD", "0.25"))
    vehicle_threshold: float = float(os.getenv("VEHICLE_CONFIDENCE_THRESHOLD", "0.25"))
    motorcycle_threshold: float = float(os.getenv("MOTORCYCLE_CONFIDENCE_THRESHOLD", "0.15"))
    min_plate_aspect_ratio: float = float(os.getenv("MIN_PLATE_ASPECT_RATIO", "1.0"))
    max_plate_aspect_ratio: float = float(os.getenv("MAX_PLATE_ASPECT_RATIO", "7.0"))
    crop_padding: int = int(os.getenv("PLATE_CROP_PADDING", "12"))
    ocr_model: str = os.getenv("PLATE_OCR_MODEL", "cct-s-v2-global-model")
    min_ocr_confidence: float = float(os.getenv("MIN_OCR_CONFIDENCE", "0.50"))
    max_ocr_corrections: int = int(os.getenv("MAX_OCR_CORRECTIONS", "2"))
    max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "15")) * 1024 * 1024
    enable_supabase: bool = os.getenv("ENABLE_SUPABASE", "false").lower() == "true"
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    supabase_bucket: str = os.getenv("SUPABASE_BUCKET", "parking-evidence")

settings = Settings()
