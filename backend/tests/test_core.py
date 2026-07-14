import io, json
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace
import pytest
from PIL import Image
from fastapi.testclient import TestClient
from app.main import app, registry
from app.auth import require_user
from app.services.exif import dms_to_decimal, extract_metadata
from app.services.models import line_candidates, normalize_ocr, select_ocr_candidate
from app.services.persistence import save_record

@pytest.fixture(autouse=True)
def authenticated_request():
    app.dependency_overrides[require_user] = lambda: SimpleNamespace(id="00000000-0000-0000-0000-000000000001")
    yield
    app.dependency_overrides.clear()

def test_gps_dms():
    assert round(dms_to_decimal((14,35,Fraction(582,10)),"N"),4)==14.5995
def test_south(): assert dms_to_decimal((14,30,0),"S")==-14.5
def test_west(): assert dms_to_decimal((120,30,0),"W")==-120.5
def test_missing_exif():
    m=extract_metadata(Image.new("RGB",(10,20))); assert not m.gps_available and m.image_width==10
def test_malformed_exif(monkeypatch):
    image=Image.new("RGB",(4,5)); monkeypatch.setattr(image,"getexif",lambda: (_ for _ in ()).throw(ValueError()))
    assert extract_metadata(image).gps_available is False
def test_normalization(): assert normalize_ocr(" ab-c 12.3 ")=="ABC123"
def test_ocr_candidate_prefers_complete_plate():
    text, confidence = select_ocr_candidate([{"text":"AB", "confidence":.99}, {"text":"ABC123", "confidence":.82}])
    assert text == "ABC123" and confidence == .82
def test_ocr_candidate_rejects_short_noise(): assert select_ocr_candidate([{"text":"I", "confidence":.99}]) == (None, None)
def test_ocr_candidate_rejects_joined_vehicle_badge_and_plate():
    text, confidence = select_ocr_candidate([{"text":"VER", "confidence":.99}, {"text":"NEG8510", "confidence":.9}, {"text":"VERNEG8510", "confidence":.95}])
    assert text == "NEG8510" and confidence == .9
def test_ocr_candidate_prefers_plate_style_over_label():
    text, _ = select_ocr_candidate([{"text":"CHEVY", "confidence":.99}, {"text":"ABC123", "confidence":.8}])
    assert text == "ABC123"
def test_line_candidates_does_not_join_different_rows():
    results = [
        ([[0, 0], [30, 0], [30, 12], [0, 12]], "VER", .99),
        ([[5, 30], [35, 30], [35, 45], [5, 45]], "NEG", .9),
        ([[42, 30], [90, 30], [90, 45], [42, 45]], "8510", .9),
    ]
    assert line_candidates(results) == [{"text":"VER", "confidence":.99}, {"text":"NEG8510", "confidence":.9}]
def test_health():
    with TestClient(app) as client: assert client.get("/api/health").status_code==200
def test_unsupported():
    with TestClient(app) as client: assert client.post("/api/process-image",files={"image":("a.gif",b"GIF89a","image/gif")}).status_code==415
def test_missing_upload():
    with TestClient(app) as client: assert client.post("/api/process-image").json()["detail"]["code"]=="missing_upload"
def test_no_violation_models():
    registry.violations={}
    with TestClient(app) as client: assert client.get("/api/health").json()["violation_model_count"]==0
def test_local_json(tmp_path):
    target=tmp_path/"record.json"; save_record(target,{"id":"x"}); assert json.loads(target.read_text())["id"]=="x"
