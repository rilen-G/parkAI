# parkAI

parkAI is a phone-first PWA for scanning license plates and returning to a private history of past scans. Every person signs in with a Supabase email/password account. The FastAPI backend verifies that session before processing an image, and every database row and stored evidence file is namespaced to the verified user.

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
- An ngrok account and agent when connecting the Vercel frontend to a backend running on a local computer

## Configuration

The backend reads the repository-root `.env`:

```dotenv
BACKEND_HOST=127.0.0.1
BACKEND_PORT=8000
# Use http://localhost:5173 for local-only development.
# Use the exact Vercel origin, without a trailing slash, for the hosted frontend.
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

The local frontend reads `frontend/.env.local`. Create the file and provide the project URL and a publishable key:

```dotenv
VITE_SUPABASE_URL=https://your-project-ref.supabase.co
VITE_SUPABASE_PUBLISHABLE_KEY=sb_publishable_your_key
VITE_SUPABASE_BUCKET=parking-evidence
# Leave empty locally so Vite proxies /api and /files to FastAPI on port 8000.
VITE_API_BASE_URL=
```

The publishable key is designed for browser use. Never put the service-role key in `frontend/` or in any `VITE_` variable.

`VITE_API_BASE_URL` is a build-time frontend setting:

- Local Vite development: leave it empty. The proxy in `frontend/vite.config.ts` forwards `/api` and `/files` to `http://127.0.0.1:8000`.
- Vercel production: set it in the Vercel project settings to the HTTPS ngrok development domain, without a trailing slash, then redeploy.
- Changing `frontend/.env.local` does not change the Vercel environment.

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

## Vercel frontend with a local backend through ngrok

This demo deployment keeps the frontend on Vercel while FastAPI, the detection model, and ngrok run on the local desktop:

```text
Vercel frontend -> ngrok HTTPS development domain -> 127.0.0.1:8000 -> FastAPI
```

### 1. Configure the backend origin

Set `FRONTEND_ORIGIN` in the repository-root `.env` to the exact production Vercel origin. Do not include a trailing slash:

```dotenv
FRONTEND_ORIGIN=https://your-project.vercel.app
```

The browser `Origin` header does not contain a trailing slash, and FastAPI's CORS check requires an exact match. Restart FastAPI after changing this value.

### 2. Start FastAPI

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Confirm that `http://127.0.0.1:8000/api/health` responds before starting the tunnel.

### 3. Start ngrok

Authenticate the agent once using the token from the ngrok dashboard:

```powershell
ngrok config add-authtoken YOUR_NGROK_TOKEN
```

Expose FastAPI:

```powershell
ngrok http 8000
```

The ngrok free plan assigns one persistent development domain to the account. Stopping ngrok takes the endpoint offline, but starting it again with the same authenticated account normally reuses that domain.

Verify the public endpoint, replacing the example domain with the assigned one:

```text
https://your-assigned-domain.ngrok-free.dev/api/health
```

### 4. Configure and redeploy Vercel

In the Vercel project, add this Production environment variable without a trailing slash:

```dotenv
VITE_API_BASE_URL=https://your-assigned-domain.ngrok-free.dev
```

Redeploy the frontend after adding or changing the value because Vite embeds `VITE_` variables during the build. Recommended Vercel build settings are:

- Production branch: `main`
- Root directory: `frontend`
- Framework: Vite
- Build command: `npm run build`
- Output directory: `dist`

The frontend adds the ngrok browser-warning bypass header to API requests and converts backend-relative `/files/...` results into URLs on the configured backend origin.

### 5. Start the demo after a shutdown

Start FastAPI and ngrok again. No Vercel or local environment changes are needed as long as the assigned ngrok development domain remains the same. The hosted frontend will report the backend as offline whenever either local process or the desktop's internet connection is unavailable.

If a newly deployed version does not appear, hard-refresh the browser. For an installed or cached PWA, unregister its service worker or clear the site's stored data before reloading.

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
- **Hosted frontend reports offline:** confirm both FastAPI and ngrok are running, then open the public ngrok `/api/health` endpoint.
- **Vercel still calls `/api` on Vercel:** set `VITE_API_BASE_URL` in Vercel and redeploy; changing only `frontend/.env.local` is insufficient.
- **CORS:** `FRONTEND_ORIGIN` must exactly match the browser origin (`http://localhost:5173` locally or the production Vercel origin), with no trailing slash.
- **Old PWA remains offline after a redeploy:** hard-refresh, unregister the service worker, or clear the site's stored data.
- **EasyOCR:** first initialization may download recognition data and can take time.
- **Leaflet:** OpenStreetMap tiles require internet access; the rest of the record still works without tiles.
