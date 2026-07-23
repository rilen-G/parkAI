import json
from fractions import Fraction
from pathlib import Path
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from app.auth import require_user
from app.main import app
from app.services.exif import dms_to_decimal, extract_metadata
from app.services.models import ModelRegistry, select_closest_plate
from app.services.parking_violations import PARKING_VIOLATIONS, selected_violations
from app.services.persistence import save_record
from app.schemas import Box, Detection


@pytest.fixture(autouse=True)
def authenticated_request():
    app.dependency_overrides[require_user] = lambda: SimpleNamespace(id="00000000-0000-0000-0000-000000000001")
    yield
    app.dependency_overrides.clear()


def test_gps_dms():
    assert round(dms_to_decimal((14, 35, Fraction(582, 10)), "N"), 4) == 14.5995


def test_south_and_west():
    assert dms_to_decimal((14, 30, 0), "S") == -14.5
    assert dms_to_decimal((120, 30, 0), "W") == -120.5


def test_missing_or_malformed_exif():
    assert not extract_metadata(Image.new("RGB", (10, 20))).gps_available
    image = Image.new("RGB", (4, 5))
    image.getexif = lambda: (_ for _ in ()).throw(ValueError())
    assert extract_metadata(image).gps_available is False


def test_catalog_is_grounded_in_ra_4136_section_46():
    assert len(PARKING_VIOLATIONS) == 8
    assert all(item.legal_basis.startswith("RA 4136, Sec. 46") for item in PARKING_VIOLATIONS)
    assert selected_violations(["crosswalk", "double_parking"])[0].label == "Parked on a crosswalk"
    with pytest.raises(ValueError):
        selected_violations(["invented_rule"])


def test_catalog_endpoint_and_health():
    with TestClient(app) as client:
        health = client.get("/api/health").json()
        assert health["violation_model_count"] == 0
        assert health["vehicle_model_found"] is True
        response = client.get("/api/parking-violations")
    assert response.status_code == 200
    assert response.json()[0]["code"] == "intersection"


def test_unsupported_and_missing_upload():
    with TestClient(app) as client:
        assert client.post("/api/process-image", files={"image": ("a.gif", b"GIF89a", "image/gif")}).status_code == 415
        assert client.post("/api/process-image").status_code == 422


def test_invalid_violation_code_is_rejected():
    with TestClient(app) as client:
        response = client.post("/api/process-image", data={"violations": '["invented_rule"]'}, files={"image": ("a.gif", b"GIF89a", "image/gif")})
    assert response.status_code == 422
    assert response.json()["detail"]["code"] == "invalid_violations"


def test_stronger_plate_candidate_is_not_displaced_by_a_larger_weak_box():
    def detection(box, confidence):
        return Detection(class_id=0, class_name="plate", confidence=confidence, bounding_box=Box(x1=box[0], y1=box[1], x2=box[2], y2=box[3]), image_width=1000, image_height=800)
    assert select_closest_plate([detection((10, 10, 90, 40), .99), detection((200, 200, 430, 280), .6)]).confidence == .99


def test_vehicle_detection_requests_only_supported_coco_classes(tmp_path):
    class FakeVehicleModel:
        def __init__(self):
            self.options = None

        def predict(self, image, **options):
            self.options = options
            return [SimpleNamespace(names={}, boxes=[])]

    registry = ModelRegistry(tmp_path / "plate.pt", .25, vehicle_path=tmp_path / "vehicle.pt")
    registry.vehicle = FakeVehicleModel()
    assert registry.detect_vehicles(Image.new("RGB", (20, 20))) == []
    assert registry.vehicle.options["classes"] == [2, 3, 5, 7]
    assert registry.vehicle.options["conf"] == .25


def test_local_json(tmp_path: Path):
    target = tmp_path / "record.json"
    save_record(target, {"id": "x"})
    assert json.loads(target.read_text())["id"] == "x"
