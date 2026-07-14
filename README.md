# ParkSight

ParkSight is a phone-first PWA for scanning license plates and returning to a private history of past scans. Every person signs in with a Supabase email/password account. The FastAPI backend verifies that session before processing an image, and every database row and stored evidence file is namespaced to the verified user.

The interface intentionally stays phone-sized on desktop: a centered 430 px app shell with persistent `Scan`, `History`, and `Settings` navigation. Fredoka gives headings a friendly voice while Nunito keeps forms and evidence details easy to read.

## What the app does

- Creates and signs in Supabase email/password accounts.
- Captures or selects JPEG and PNG images up to 15 MB.
- Runs the supplied YOLO license-plate detector and EasyOCR.
- Preserves EXIF metadata and maps complete GPS coordinates.
- Saves originals, annotations, plate crops, and structured results to a private Supabase history.
- Lets the signed-in owner reopen past results from the History tab.
- Keeps optional parking-violation results honest: no result is shown unless a real model exists and runs.

## Repository structure

- `frontend/` — React, TypeScript, Vite, PWA, Supabase Auth, Leaflet UI
- `backend/` — FastAPI, authenticated image processing, inference, EXIF, OCR, persistence, tests
- `models/` — supplied plate model and future user-supplied violation models
- `data/` — local processing files and JSON records
- `supabase/schema.sql` — owner-aware detection table, grants, RLS, and private storage policy

## Prerequisites

- Python 3.11 or newer
- Node.js 20 or newer and npm
- A Supabase project with email/password Auth enabled
- Enough disk and memory for PyTorch, Ultralytics, and EasyOCR model data

## Configuration

The backend reads the repository-root `.env`:

```dotenv
BACKEND_HOST=127.0.0.1
BACKEND_PORT=8000
FRONTEND_ORIGIN=http://localhost:5173
LICENSE_PLATE_MODEL_PATH=models/license_plate.pt
PLATE_CONFIDENCE_THRESHOLD=0.25
PLATE_CROP_PADDING=12
MAX_UPLOAD_SIZE_MB=15
ENABLE_SUPABASE=true
SUPABASE_URL=https://your-project-ref.supabase.co
SUPABASE_SERVICE_ROLE_KEY=your_server_only_service_role_key
SUPABASE_BUCKET=parking-evidence
```

The frontend reads `frontend/.env.local`. Copy `frontend/.env.example` and provide the project URL and a publishable key:

```dotenv
VITE_SUPABASE_URL=https://your-project-ref.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=sb_publishable_your_key
VITE_SUPABASE_BUCKET=parking-evidence
```

The publishable key is designed for browser use. Never put the service-role key in `frontend/` or in any `VITE_` variable.

## Supabase setup

Run `supabase/schema.sql` against the project and create the private `parking-evidence` bucket if it does not already exist. The schema:

- requires `detections.user_id` to reference `auth.users`;
- indexes history by owner and processing time;
- grants signed-in users read access only;
- filters rows with `(select auth.uid()) = user_id`;
- allows signed URLs only for files whose first path segment matches the current user ID.

The backend stores evidence as:

```text
<user-id>/<record-id>/<filename>
```

This repository's connected project was reset before the account/history rollout, so it started with zero detection rows, zero evidence objects, and zero users.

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

If PowerShell execution policy blocks `npm.ps1`, use `npm.cmd`.

Open:

- App: `http://localhost:5173`
- Health: `http://localhost:8000/api/health`
- API docs: `http://localhost:8000/docs`

## Account and scan flow

1. Create an account or sign in.
2. Confirm the email first if the Supabase project requires email confirmation.
3. Take a photo or choose one from the phone library.
4. Select **Scan this photo**. The frontend includes the Supabase access token in the request.
5. The backend resolves that token to a verified user, processes the image, and saves evidence under that user's ID.
6. Open **History** to revisit the result using short-lived signed image URLs.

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

For a real-model smoke test, start both services, create an account, confirm `/api/health` reports the plate model as loaded, and scan a clear JPEG containing a visible plate. Confirm the new record appears only in that account's History tab.

## Local processing files

- Originals: `data/uploads/`
- Crops: `data/plate_crops/`
- Annotated images: `data/annotated/`
- JSON records: `data/records/`

These files support local processing and troubleshooting. Account history is read from Supabase, protected by RLS and private Storage policies.

## Add parking-violation models

Copy genuine user-trained `.pt` files into `models/` and restart the backend. Any `.pt` other than `license_plate.pt` is treated as an optional violation model and reported by filename. A malformed optional model becomes a warning and cannot disable plate processing.

## Troubleshooting

- **Account screen reports missing configuration:** create `frontend/.env.local` from the example and restart Vite.
- **Sign-up does not immediately sign in:** check the email inbox and Supabase Auth redirect settings; hosted projects normally require email confirmation.
- **Scan returns 401:** the browser session expired; sign out and sign in again.
- **History is empty after a scan:** inspect the scan warnings and backend logs for a secure-history persistence error.
- **CORS:** `FRONTEND_ORIGIN` must exactly match the Vite origin.
- **EasyOCR:** first initialization may download recognition data and can take time.
- **Leaflet:** OpenStreetMap tiles require internet access; the rest of the record still works without tiles.
