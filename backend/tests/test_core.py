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
from app.services.violation_rules import ComponentObservation, infer_violations
from app.schemas import Box, Detection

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
    previous_component, previous_violations = registry.component, registry.violations
    registry.component=None; registry.violations={}
    try:
        with TestClient(app) as client: assert client.get("/api/health").json()["violation_model_count"]==0
    finally:
        registry.component, registry.violations = previous_component, previous_violations
def test_local_json(tmp_path):
    target=tmp_path/"record.json"; save_record(target,{"id":"x"}); assert json.loads(target.read_text())["id"]=="x"


def observation(name, box, confidence=.9, mask=None):
    return ComponentObservation(
        Detection(
            class_id={"vehicle":0,"no_parking_sign":1,"sidewalk":2,"pedestrian_lane":3}[name],
            class_name=name,
            confidence=confidence,
            bounding_box=Box(x1=box[0],y1=box[1],x2=box[2],y2=box[3]),
            image_width=100,
            image_height=100,
        ),
        mask,
    )


def test_sidewalk_rule_uses_vehicle_mask_overlap():
    import numpy as np
    vehicle_mask=np.zeros((100,100),dtype=bool); vehicle_mask[40:80,30:70]=True
    sidewalk_mask=np.zeros((100,100),dtype=bool); sidewalk_mask[65:90,0:100]=True
    findings=infer_violations([
        observation("vehicle",(30,40,70,80),mask=vehicle_mask),
        observation("sidewalk",(0,65,100,90),mask=sidewalk_mask),
    ])
    assert [item.violation_type for item in findings] == ["sidewalk_parking"]
    assert findings[0].spatial_score == .375


def test_pedestrian_lane_rule_uses_normalized_gap():
    findings=infer_violations([
        observation("vehicle",(10,40,40,80)),
        observation("pedestrian_lane",(45,50,80,75)),
    ])
    assert [item.violation_type for item in findings] == ["pedestrian_lane_parking"]


def test_no_parking_rule_requires_nearby_sign():
    near=infer_violations([
        observation("vehicle",(35,50,80,95)),
        observation("no_parking_sign",(40,25,55,45)),
    ])
    far=infer_violations([
        observation("vehicle",(70,70,95,95)),
        observation("no_parking_sign",(0,0,10,10)),
    ],no_parking_sign_distance_threshold=.2)
    assert [item.violation_type for item in near] == ["no_parking_zone"]
    assert far == []


def test_vehicle_without_context_has_no_violation():
    assert infer_violations([observation("vehicle",(20,20,70,80))]) == []
