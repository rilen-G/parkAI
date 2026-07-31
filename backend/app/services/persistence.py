import json
import mimetypes
from pathlib import Path


def storage_object_path(user_id: str, record_id: str, kind: str, path: Path) -> str:
    """Keep original, annotated, and crop assets in distinct object keys."""
    return f"{user_id}/{record_id}/{kind}/{path.name}"


def save_record(path: Path, data: dict):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")

def persist_supabase(settings, record: dict, files: dict[str, Path], warnings: list[str], user_id: str):
    if not settings.enable_supabase:
        return
    try:
        from supabase import create_client

        client = create_client(settings.supabase_url, settings.supabase_key)
        paths = {}
        for kind, path in files.items():
            remote = storage_object_path(user_id, record["id"], kind, path)
            content_type = mimetypes.guess_type(path.name)[0] or "application/octet-stream"
            client.storage.from_(settings.supabase_bucket).upload(
                remote,
                path.read_bytes(),
                {"content-type": content_type, "upsert": "true"},
            )
            paths[kind] = remote
        client.table("detections").insert(
            {
                "id": record["id"],
                "user_id": user_id,
                "original_image_path": paths.get("original", record["original_image_url"]),
                "annotated_image_path": paths.get("annotated"),
                "plate_crop_path": paths.get("crop"),
                "plate_text_raw": record["plate"].get("raw_text"),
                "plate_text_clean": record["plate"].get("clean_text"),
                "plate_detection_confidence": record["plate"].get("detection_confidence"),
                "ocr_confidence": record["plate"].get("ocr_confidence"),
                "captured_at": record["metadata"].get("captured_at"),
                "latitude": record["metadata"].get("latitude"),
                "longitude": record["metadata"].get("longitude"),
                "exif_metadata": record["metadata"],
                "violations": record["violations"],
                "model_results": {
                    **record["processing"],
                    "vehicle": record["vehicle"],
                },
                "warnings": record["warnings"],
            }
        ).execute()
    except Exception as exc:
        warnings.append(f"Secure history save failed: {type(exc).__name__}")
