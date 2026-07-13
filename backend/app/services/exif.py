from datetime import datetime
from fractions import Fraction
from PIL import ExifTags, Image
from ..schemas import Metadata

def _number(value) -> float:
    if isinstance(value, Fraction): return float(value)
    if hasattr(value, "numerator") and hasattr(value, "denominator"): return value.numerator / value.denominator
    return float(value)

def dms_to_decimal(dms, ref: str) -> float:
    degrees, minutes, seconds = (_number(v) for v in dms)
    result = degrees + minutes / 60 + seconds / 3600
    return -result if str(ref).upper() in {"S", "W"} else result

def extract_metadata(image: Image.Image) -> Metadata:
    try:
        raw = image.getexif()
        if not raw: return Metadata(image_width=image.width, image_height=image.height)
        named = {ExifTags.TAGS.get(k, str(k)): v for k, v in raw.items()}
        gps_ifd = raw.get_ifd(ExifTags.IFD.GPSInfo) if hasattr(ExifTags, "IFD") else {}
        gps = {ExifTags.GPSTAGS.get(k, str(k)): v for k, v in gps_ifd.items()}
        lat = dms_to_decimal(gps["GPSLatitude"], gps.get("GPSLatitudeRef", "N")) if gps.get("GPSLatitude") else None
        lon = dms_to_decimal(gps["GPSLongitude"], gps.get("GPSLongitudeRef", "E")) if gps.get("GPSLongitude") else None
        captured = named.get("DateTimeOriginal") or named.get("DateTimeDigitized") or named.get("DateTime")
        if captured:
            try: captured = datetime.strptime(str(captured), "%Y:%m:%d %H:%M:%S").isoformat()
            except ValueError: captured = str(captured)
        safe = {k: str(v) for k, v in named.items() if k in {"DateTimeOriginal","DateTimeDigitized","DateTime","Make","Model","Orientation"}}
        return Metadata(captured_at=captured, latitude=lat, longitude=lon, gps_available=lat is not None and lon is not None,
            camera_make=str(named.get("Make", "")).strip() or None, camera_model=str(named.get("Model", "")).strip() or None,
            orientation=int(named["Orientation"]) if named.get("Orientation") else None, image_width=image.width, image_height=image.height, exif=safe)
    except Exception:
        return Metadata(image_width=image.width, image_height=image.height)
