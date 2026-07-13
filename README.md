# ParkSight

ParkSight is a mobile-first local PWA for capturing parking evidence. It validates a JPEG or PNG, runs the supplied YOLO license-plate detector, crops the primary plate, uses EasyOCR, preserves EXIF metadata, converts GPS coordinates, displays a Leaflet map when coordinates exist, produces an annotated image, and stores a JSON evidence record.

Only `models/license_plate.pt` is supplied initially. Parking-violation results remain unavailable until the project owner adds genuine trained `.pt` files. The app never fabricates violation results.

## Repository structure

- `frontend/` — React, TypeScript, Vite, PWA, Leaflet UI
- `backend/` — FastAPI, inference, EXIF, OCR, persistence, tests
- `models/` — supplied plate model and future user-supplied violation models
- `data/` — local originals, plate crops, annotations, and JSON records
- `supabase/schema.sql` — optional persistence table

## Prerequisites

- Python 3.11 (a compatible current Python 3 release may also work)
- Node.js 20 or newer and npm
- Enough disk and memory for PyTorch, Ultralytics, and EasyOCR model data

## Configure

Copy `.env.example` to `.env`. Defaults use `127.0.0.1:8000`, allow the Vite origin `http://localhost:5173`, limit uploads to 15 MB, and keep Supabase disabled. Do not put service-role credentials in frontend environment files.

## Windows PowerShell setup

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

In another terminal:

```powershell
cd frontend
npm install
npm run dev
```

If PowerShell execution policy blocks `npm.ps1`, use `npm.cmd install` and `npm.cmd run dev`.

## macOS and Linux setup

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Then run `npm install` and `npm run dev` inside `frontend/`.

Open:

- App: `http://localhost:5173`
- Health: `http://localhost:8000/api/health`
- API docs: `http://localhost:8000/docs`

The PWA shell can be installed by a supporting browser. Processing still requires the backend; there is no offline upload queue or offline inference.

## Verify and test

```powershell
cd backend
pytest
```

```powershell
cd frontend
npm run typecheck
npm run build
```

For a real-model smoke test, start the backend, open `/api/health`, confirm `plate_model_found` and `plate_model_loaded` are true, then submit a clear JPEG containing a visible license plate through the app or `/docs`. Confirm the response includes detections, a crop when found, OCR fields, original and annotated URLs, and a matching JSON file in `data/records/`. A photo with no plate must return a successful completed record with `plate.found: false`.

## Local files

- Originals: `data/uploads/`
- Crops: `data/plate_crops/`
- Annotated images: `data/annotated/`
- Records: `data/records/`

Generated data is ignored by Git while `.gitkeep` preserves the folders.

## Add parking-violation models

Copy real user-trained `.pt` files into `models/` and restart the backend. Any `.pt` other than `license_plate.pt` is treated as an optional violation model, loaded once, run against the corrected original image, and reported by filename. A malformed optional model becomes a warning and cannot disable plate processing.

## Optional Supabase

Run `supabase/schema.sql`, create the configured Storage bucket (default `parking-evidence`), and set `ENABLE_SUPABASE=true`, `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, and `SUPABASE_BUCKET` in the backend `.env`. The service-role key stays server-side. Local persistence remains the fallback if Supabase fails.

## Troubleshooting

- **PyTorch / Ultralytics:** install a PyTorch build appropriate for the machine before the remaining requirements if resolver or platform errors occur. CPU is the default; this project does not force CUDA.
- **EasyOCR:** its first initialization may download recognition data and can be slow. Verify network access and writable user cache. OCR failure does not discard plate detections.
- **OpenCV:** the backend uses `opencv-python-headless` to avoid desktop GUI dependencies.
- **Leaflet:** the map appears only when complete GPS coordinates exist. Tile display requires internet access to OpenStreetMap.
- **CORS:** ensure `FRONTEND_ORIGIN` exactly matches the Vite origin, including scheme and port.
- **Model loading:** confirm `models/license_plate.pt` exists and inspect `/api/health`. Technical errors are logged on the backend while the UI receives safe messages.

Git configuration, version-control operations, GitHub setup, and deployment are handled separately by the project owner.
