# parkAI

parkAI is a phone-first parking-review app. It uses `models/license_plate.pt` to locate license plates, then runs OCR on the detected crop. It does not run a parking-violation detector.

## Review flow

1. Sign in and select a JPEG or PNG parking-scene photo.
2. Record every parking violation you observed from the in-app checklist.
3. Save the review. parkAI detects and reads the plate, preserves image metadata, and saves the photo, plate crop, OCR result, and reviewer entries to private history.

The checklist is grounded in Section 46 of the Philippine Land Transportation and Traffic Code (Republic Act No. 4136): parking in an intersection or crosswalk; within six metres of an intersection; near a fire-station driveway or fire hydrant; in front of a private driveway; double parking; and parking where an official sign prohibits it. Each saved selection includes its exact subsection and source link. Reviewer entries are not automated findings or final enforcement decisions; confirm the scene and applicable local ordinance first.

## Project structure

- `frontend/` — React/Vite mobile interface and Supabase history client
- `backend/` — FastAPI plate detection, metadata, grounded checklist, and persistence
- `models/` — the single plate detector
- `data/` — local processing files and records
- `supabase/schema.sql` — owner-aware history and private storage policies
- `trash/` — retired violation-model weights, training data/tools, and spatial-rule code retained for reference

## Configuration

The backend uses the repository-root `.env`:

```dotenv
FRONTEND_ORIGIN=http://localhost:5173
LICENSE_PLATE_MODEL_PATH=models/license_plate.pt
PLATE_CONFIDENCE_THRESHOLD=0.25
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

- [Republic Act No. 4136, Section 46 — Parking prohibited in specified places](https://lawphil.net/statutes/repacts/ra1964/ra_4136_1964.html)
- [LTO Driving Fundamentals — Road and Traffic Rules](https://www.lto.gov.ph/wp-content/uploads/2023/09/RO102_CDE_Road_and_Traffic_Rules_Rules-on-the-road.pdf)

Local governments may impose additional, location-specific parking rules and penalties; those are not inferred or quoted as national rules by this app.
