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
    component_model_path: Path = ROOT / os.getenv("PARKING_COMPONENT_MODEL_PATH", "models/parkai_component_seg.pt")
    model_dir: Path = ROOT / "models"
    data_dir: Path = ROOT / "data"
    frontend_origin: str = os.getenv("FRONTEND_ORIGIN", "http://localhost:5173")
    threshold: float = float(os.getenv("PLATE_CONFIDENCE_THRESHOLD", "0.25"))
    component_threshold: float = float(os.getenv("PARKING_COMPONENT_CONFIDENCE_THRESHOLD", "0.25"))
    sidewalk_overlap_threshold: float = float(os.getenv("SIDEWALK_OVERLAP_THRESHOLD", "0.12"))
    pedestrian_lane_distance_threshold: float = float(os.getenv("PEDESTRIAN_LANE_DISTANCE_THRESHOLD", "0.08"))
    no_parking_sign_distance_threshold: float = float(os.getenv("NO_PARKING_SIGN_DISTANCE_THRESHOLD", "0.35"))
    crop_padding: int = int(os.getenv("PLATE_CROP_PADDING", "12"))
    max_upload_bytes: int = int(os.getenv("MAX_UPLOAD_SIZE_MB", "15")) * 1024 * 1024
    enable_supabase: bool = os.getenv("ENABLE_SUPABASE", "false").lower() == "true"
    supabase_url: str = os.getenv("SUPABASE_URL", "")
    supabase_key: str = os.getenv("SUPABASE_SERVICE_ROLE_KEY", "")
    supabase_bucket: str = os.getenv("SUPABASE_BUCKET", "parking-evidence")

settings = Settings()
