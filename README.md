# parkAI

parkAI is a phone-first parking-review app. It uses `models/yolo26n.pt` to check whether a supported road vehicle is visible and `models/license_plate.pt` to propose license-plate regions. It rejects geometrically implausible plate candidates, ranks the remainder, and runs OCR on the strongest crop. It does not run a parking-violation detector.

For the complete architecture, API and data reference, demonstration runbook, verification record, limitations, and suggested research methodology, see [APP_DOCUMENTATION.md](APP_DOCUMENTATION.md).

## Review flow

1. Sign in and select a JPEG or PNG parking-scene photo.
2. Record every parking violation you observed from the in-app checklist.
3. Select **Scan**. parkAI checks the scene, detects and reads the plate, preserves image metadata, and saves the photo, detections, plate crop, OCR result, and reviewer entries to private history.

Plate results use three states:

- **Plate confirmed**: detector and supported Philippine plate OCR agree.
- **Possible plate region**: the detector found a plate-like region, but OCR could not verify it.
- **Vehicle detected, but no plate found**: a supported COCO vehicle is visible, but no plate candidate passed the detector and geometry checks.
- **No supported vehicle detected**: neither the vehicle model nor the plate pipeline found a supported target.

The vehicle check recognizes COCO `car`, `motorcycle`, `bus`, and `truck` classes. It can miss jeepneys, tricycles, unusual viewpoints, or heavily occluded vehicles, so the no-vehicle state is deliberately phrased as **No supported vehicle detected**. A plate detection overrides a vehicle-model miss.

Plate-detector percentages describe only the model's match for a candidate region. They are labeled **Detector match** in the interface and are not presented as proof that readable plate text exists.

The checklist is grounded in Sections 46 and 52 of the Philippine Land Transportation and Traffic Code (Republic Act No. 4136): parking in an intersection or crosswalk; within six metres of an intersection; near a fire-station driveway or fire hydrant; in front of a private driveway; double parking; parking where an official sign prohibits it; and parking on a sidewalk, path, or alley not intended for vehicular traffic or parking. Each saved selection includes its exact subsection and source link. Reviewer entries are not automated findings or final enforcement decisions; confirm the scene and applicable local ordinance first.

## Project structure

- `frontend/` — React/Vite mobile interface and Supabase history client
- `backend/` — FastAPI plate detection, metadata, grounded checklist, and persistence
- `models/` — dedicated plate and vehicle detector weights
- `data/` — local processing files and records
- `supabase/schema.sql` — owner-aware history and private storage policies
- `trash/` — retired violation-model weights, training data/tools, and spatial-rule code retained for reference

## Configuration

The backend uses the repository-root `.env`:

```dotenv
FRONTEND_ORIGIN=http://localhost:5173
LICENSE_PLATE_MODEL_PATH=models/license_plate.pt
PLATE_CONFIDENCE_THRESHOLD=0.25
VEHICLE_MODEL_PATH=models/yolo26n.pt
VEHICLE_CONFIDENCE_THRESHOLD=0.25
MOTORCYCLE_CONFIDENCE_THRESHOLD=0.15
MIN_PLATE_ASPECT_RATIO=1.0
MAX_PLATE_ASPECT_RATIO=7.0
PLATE_OCR_MODEL=cct-s-v2-global-model
MIN_OCR_CONFIDENCE=0.50
MAX_OCR_CORRECTIONS=2
PLATE_CROP_PADDING=12
MAX_UPLOAD_SIZE_MB=15
ENABLE_SUPABASE=true
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your_server_only_service_role_key
SUPABASE_BUCKET=parking-evidence
```

The plate-detector threshold is only the first gate. Candidate ranking also considers plate-like proportions and visible area. Tune both model thresholds and the plate aspect-ratio bounds against a labeled validation set rather than changing them from a single example.

Vehicle detection is failure-tolerant: a missing or malformed `yolo26n.pt` produces a health warning but does not disable plate detection or OCR. YOLO26 requires Ultralytics 8.4 or newer.

The frontend uses `frontend/.env.local`:

```dotenv
VITE_SUPABASE_URL=https://your-project-ref.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=sb_publishable_your_key
VITE_SUPABASE_BUCKET=parking-evidence
VITE_API_BASE_URL=
```

## Run and verify

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

```powershell
cd frontend
npm install
npm run dev
npm run typecheck
npm run build
```

## Sources

- [Republic Act No. 4136, Sections 46 and 52 — Parking and sidewalk rules](https://lawphil.net/statutes/repacts/ra1964/ra_4136_1964.html)
- [LTO Driving Fundamentals — Road and Traffic Rules](https://www.lto.gov.ph/wp-content/uploads/2023/09/RO102_CDE_Road_and_Traffic_Rules_Rules-on-the-road.pdf)

Local governments may impose additional, location-specific parking rules and penalties; those are not inferred or quoted as national rules by this app.
