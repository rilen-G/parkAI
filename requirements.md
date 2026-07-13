# Parking Violation Detection PWA — Implementation Requirements

## 1. Project Context

The repository is empty except for one trained YOLO model:

```text
license_plate.pt
```

There is no existing frontend, backend, database schema, configuration, test suite, documentation, or project structure. Implement the application from scratch.

The project owner will handle:

- Git initialization and configuration
- Branches, commits, pushes, and pull requests
- GitHub configuration
- Version-control decisions
- Deployment and hosting configuration

Do not perform Git or deployment operations.

## 2. Project Objective

Build a simple, mobile-friendly Progressive Web App where one user can:

1. Take a photo using a phone camera or select an image.
2. Upload the image to the application.
3. Run the existing YOLO model `license_plate.pt`.
4. Detect and crop the vehicle license plate.
5. Run OCR on the plate crop.
6. Extract EXIF metadata from the original image.
7. Convert EXIF GPS coordinates to decimal latitude and longitude.
8. Display the photo location on an interactive map.
9. Run parking-violation YOLO models when such models are added later.
10. Display the original image, annotated image, plate result, OCR result, metadata, map, and violation status.
11. Save results locally by default.
12. Optionally save images and structured results to Supabase when configured.

The application must run locally before any deployment work is considered.

## 3. Current and Future Model Availability

The repository initially contains only:

```text
license_plate.pt
```

The project owner will add parking-violation YOLO model files later as they are trained. Possible future filenames include:

```text
sidewalk_violation.pt
crosswalk_violation.pt
double_parking.pt
no_parking.pt
```

These future filenames are examples of user-supplied trained models. They do not exist at the start of implementation, are not required for the first local version, and must not be generated, copied, downloaded, mocked, or replaced with placeholder model files by Codex.

Therefore:

- The application must run successfully with only `license_plate.pt`.
- Do not fabricate, simulate, or hard-code parking-violation detections.
- Do not classify a vehicle as legally or illegally parked without a real trained violation model result.
- Clearly state in the UI when no violation models are configured.
- Automatically recognize supported future `.pt` files after the project owner manually adds them to the `models/` directory.
- Do not require a major rewrite when future models are added.
- A missing future violation model must never prevent license-plate detection, OCR, EXIF extraction, mapping, or local startup.

## 4. Scope Restrictions

Keep the implementation simple.

Do not add:

- Authentication
- User accounts
- Multiple roles
- Organization or tenant support
- Docker or Docker Compose
- Redis, Celery, queues, or background workers
- IndexedDB
- Offline upload queues
- Reviewer workflows
- GitHub Actions
- Deployment configuration
- Analytics systems
- Microservices
- Message brokers
- Unnecessary abstractions

Use a synchronous request-response flow:

```text
Frontend upload
    ↓
FastAPI backend
    ↓
YOLO + OCR + EXIF processing
    ↓
Local or optional Supabase persistence
    ↓
JSON response
    ↓
Frontend results
```

## 5. Required Technology

### Frontend

Use:

- React
- TypeScript
- Vite
- A Vite-compatible PWA plugin
- Leaflet
- React Leaflet
- OpenStreetMap tiles
- Standard CSS or CSS modules

Do not add a large UI framework unless clearly necessary.

### Backend

Use:

- Python 3.11 or a compatible modern Python version
- FastAPI
- Uvicorn
- Ultralytics YOLO
- EasyOCR
- Pillow
- OpenCV
- NumPy
- `python-multipart`
- `python-dotenv` or Pydantic settings
- `supabase-py` for optional Supabase integration
- Pytest

Use CPU inference by default. Use CUDA only when PyTorch confirms CUDA is available.

## 6. Required Repository Structure

Create a structure similar to:

```text
project-root/
├── frontend/
│   ├── public/
│   │   ├── icons/
│   │   └── manifest.webmanifest
│   ├── src/
│   │   ├── components/
│   │   │   ├── ImageUploader.tsx
│   │   │   ├── ProcessingIndicator.tsx
│   │   │   ├── PlateResult.tsx
│   │   │   ├── MetadataResult.tsx
│   │   │   ├── ViolationResult.tsx
│   │   │   └── LocationMap.tsx
│   │   ├── services/
│   │   │   └── api.ts
│   │   ├── types/
│   │   │   └── detection.ts
│   │   ├── App.tsx
│   │   ├── main.tsx
│   │   └── styles.css
│   ├── package.json
│   ├── tsconfig.json
│   └── vite.config.ts
├── backend/
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── schemas.py
│   │   ├── services/
│   │   │   ├── image_processor.py
│   │   │   ├── plate_detector.py
│   │   │   ├── ocr_service.py
│   │   │   ├── exif_service.py
│   │   │   ├── violation_detector.py
│   │   │   ├── annotation_service.py
│   │   │   └── persistence_service.py
│   │   └── utils/
│   │       └── files.py
│   ├── tests/
│   │   ├── test_exif_service.py
│   │   ├── test_ocr_cleanup.py
│   │   └── test_api.py
│   └── requirements.txt
├── models/
│   ├── license_plate.pt
│   ├── sidewalk_violation.pt      # optional; added by project owner later
│   ├── crosswalk_violation.pt     # optional; added by project owner later
│   ├── double_parking.pt          # optional; added by project owner later
│   ├── no_parking.pt              # optional; added by project owner later
│   └── README.md
├── data/
│   ├── uploads/
│   ├── plate_crops/
│   ├── annotated/
│   └── records/
├── supabase/
│   └── schema.sql
├── .env.example
├── .gitignore
├── README.md
└── requirements.md
```

Move the existing root-level `license_plate.pt` to `models/license_plate.pt` after updating configuration and documentation. Do not modify the model contents.

## 7. Frontend Requirements

Create a single-page interface containing:

1. Application title
2. Camera or image upload control
3. Selected-image preview
4. File name
5. Process button
6. Reset button
7. Processing indicator
8. Original image result
9. Annotated image result
10. Detected plate crop
11. Plate text
12. Detection confidence
13. OCR confidence
14. EXIF metadata
15. GPS coordinates
16. Interactive map
17. Parking-violation model status
18. Friendly errors and warnings

Use phone-compatible image capture:

```html
<input
  type="file"
  accept="image/jpeg,image/png"
  capture="environment"
/>
```

Accept JPEG, JPG, and PNG. Default maximum upload size: 15 MB.

Support these states:

- No image selected
- Image selected
- Processing
- Completed
- Backend unavailable
- Unsupported file type
- File too large
- Corrupt image
- Plate detected
- No plate detected
- Plate detected but OCR failed
- No EXIF metadata
- EXIF available but GPS missing
- GPS available
- No violation models configured
- Processing failed

Do not display an empty map when coordinates are unavailable.

## 8. Backend API Requirements

Create:

```text
GET /api/health
POST /api/process-image
```

### Health Endpoint

`GET /api/health` must report:

- API status
- Whether the plate model exists
- Whether it loaded successfully
- Whether EasyOCR loaded successfully
- Whether Supabase is enabled
- Number of configured violation models

Example:

```json
{
  "status": "ok",
  "plate_model_found": true,
  "plate_model_loaded": true,
  "ocr_available": true,
  "supabase_enabled": false,
  "violation_model_count": 0
}
```

### Process Image Endpoint

`POST /api/process-image` must:

- Accept one multipart image upload.
- Validate the image.
- Extract EXIF metadata.
- Correct orientation.
- Run plate detection.
- Crop the primary plate.
- Run OCR.
- Run any available future violation models.
- Create an annotated image.
- Save results locally or optionally to Supabase.
- Return one structured JSON response.

Use synchronous processing only.

## 9. Image Validation and Handling

For every upload:

1. Validate MIME type.
2. Validate extension.
3. Validate size.
4. Confirm the file can be decoded as an image.
5. Generate a UUID.
6. Use safe generated filenames.
7. Preserve the original image.
8. Read EXIF before re-encoding.
9. Correct EXIF orientation before inference.
10. Avoid unnecessary recompression.
11. Prevent path traversal.
12. Clean temporary files when appropriate.

Save local files under:

```text
data/uploads/
data/plate_crops/
data/annotated/
data/records/
```

## 10. EXIF Metadata Requirements

Attempt to extract:

- `DateTimeOriginal`
- `DateTimeDigitized`
- `DateTime`
- GPS latitude
- GPS longitude
- GPS latitude reference
- GPS longitude reference
- Camera make
- Camera model
- Orientation
- Image width
- Image height

Convert GPS degree-minute-second coordinates to signed decimal values.

Correctly handle:

- North and south latitude
- East and west longitude
- Rational EXIF values
- Missing EXIF
- Missing GPS
- Partial GPS data
- Malformed EXIF values

Do not crash when EXIF is unavailable. Return only JSON-serializable values.

Example:

```json
{
  "captured_at": "2026-07-11T15:42:10",
  "latitude": 14.5995,
  "longitude": 120.9842,
  "gps_available": true,
  "camera_make": "Apple",
  "camera_model": "iPhone",
  "orientation": 1,
  "image_width": 4032,
  "image_height": 3024
}
```

When GPS is unavailable:

```json
{
  "latitude": null,
  "longitude": null,
  "gps_available": false
}
```

## 11. License Plate Detection Requirements

Use `models/license_plate.pt` and make the path configurable:

```text
LICENSE_PLATE_MODEL_PATH=models/license_plate.pt
```

Load the model once during application startup. Do not reload it per request.

Use a configurable confidence threshold:

```text
PLATE_CONFIDENCE_THRESHOLD=0.25
```

Run inference on the orientation-corrected image.

Do not assume a numeric class ID without inspecting model metadata.

For every detection, return:

- Class ID
- Class name
- Confidence
- Bounding box
- Image dimensions

Clamp bounding boxes to image boundaries.

If multiple plates are found:

- Preserve all detections.
- Use the highest-confidence valid detection as the primary OCR target.

If no plate is found, return a successful structured result:

```json
{
  "found": false,
  "detections": []
}
```

“No plate found” is not a server error.

## 12. Plate Crop and Preprocessing Requirements

Crop the primary plate with small configurable padding.

Create only the OCR variants that are useful:

- Original crop
- Grayscale crop
- Contrast-enhanced crop
- Upscaled crop
- Optional thresholded crop

Keep the pipeline restrained. Save the selected crop under `data/plate_crops/`.

## 13. OCR Requirements

Use EasyOCR and load its reader once during startup.

Use English characters and CPU by default.

Run OCR on one or more crop variants and select the best reasonable result.

Return:

- Raw OCR text
- Cleaned OCR text
- OCR confidence
- Optional OCR candidates

Normalization must:

- Convert to uppercase.
- Remove spaces and punctuation from the cleaned value.
- Keep only alphanumeric characters in the cleaned value.
- Preserve raw OCR text separately.
- Never invent characters.
- Avoid strict plate-format validation in the first version.

Example:

```json
{
  "raw_text": "ABC 1234",
  "clean_text": "ABC1234",
  "confidence": 0.87
}
```

If OCR fails, return null or empty OCR values with a warning. Do not fail the entire request.

## 14. Parking-Violation Model Support

Use the shared `models/` directory for all YOLO model files.

At initial implementation time, only this file exists:

```text
models/license_plate.pt
```

The project owner will manually add trained parking-violation models later. Expected examples are:

```text
models/sidewalk_violation.pt
models/crosswalk_violation.pt
models/double_parking.pt
models/no_parking.pt
```

The example violation files are optional and may be added one at a time. Codex must not create empty `.pt` files, placeholder weights, fake models, downloaded substitutes, or simulated inference results.

Implement model discovery so that:

1. `models/license_plate.pt` is always treated as the dedicated license-plate model.
2. Other supported `.pt` files in `models/` are treated as optional parking-violation models.
3. The application still starts and works when none of the optional violation models are present.
4. Newly added violation models are discovered on the next backend restart.
5. Missing optional models produce a clear status message rather than a startup failure.
6. A malformed or unloadable optional model is reported as a warning without disabling the plate-detection workflow.
7. Each successfully loaded violation model is loaded once during startup, not once per request.

When no violation models exist, return:

```json
{
  "available": false,
  "models_loaded": [],
  "detections": [],
  "message": "No parking-violation models are currently configured. Add trained .pt files to the models directory when they become available."
}
```

The frontend must display this message clearly.

When one or more future models are present:

1. Run every successfully loaded violation model against the original orientation-corrected image.
2. Return the model filename, detected class, confidence, and bounding box.
3. Keep detections grouped by model so results remain traceable.
4. Draw valid detections on the annotated image.
5. Report which optional models loaded successfully and which failed.
6. Avoid requiring code changes for each new `.pt` file unless a model requires genuinely model-specific preprocessing or decision logic.

Do not claim that a parking violation was detected unless a real user-supplied violation model produced that result.

## 15. Annotated Image Requirements

Create an annotated copy of the uploaded image.

Draw:

- All plate boxes
- The primary plate box
- Plate detection confidence
- OCR text when available
- Future violation boxes
- Future violation labels and confidence

Do not modify the original image.

Save annotated images under `data/annotated/`.

## 16. API Response Schema

Return a response similar to:

```json
{
  "id": "generated-uuid",
  "status": "completed",
  "original_image_url": "/files/uploads/generated-name.jpg",
  "annotated_image_url": "/files/annotated/generated-name.jpg",
  "plate": {
    "found": true,
    "raw_text": "ABC 1234",
    "clean_text": "ABC1234",
    "ocr_confidence": 0.87,
    "detection_confidence": 0.94,
    "bounding_box": {
      "x1": 420,
      "y1": 310,
      "x2": 670,
      "y2": 405
    },
    "crop_url": "/files/plate-crops/generated-name.jpg",
    "detections": []
  },
  "metadata": {
    "captured_at": "2026-07-11T15:42:10",
    "latitude": 14.5995,
    "longitude": 120.9842,
    "gps_available": true,
    "camera_make": "Apple",
    "camera_model": "iPhone"
  },
  "violations": {
    "available": false,
    "models_loaded": [],
    "detections": [],
    "message": "No parking-violation models are currently configured."
  },
  "processing": {
    "plate_model": "license_plate.pt",
    "device": "cpu",
    "processing_time_ms": 1250
  },
  "warnings": []
}
```

Use typed Pydantic models.

## 17. Local Static File Serving

Serve generated files in local mode through safe FastAPI static routes:

```text
/files/uploads/
/files/plate-crops/
/files/annotated/
```

Only approved directories may be served. Prevent path traversal.

## 18. Map Requirements

Use React Leaflet with OpenStreetMap.

When coordinates exist:

- Center the map on the coordinates.
- Place one marker at the location.
- Use a street-level zoom such as 17.
- Show latitude and longitude next to the map.
- Provide an external-map link using the coordinates.
- Include OpenStreetMap attribution.

Example:

```tsx
<MapContainer
  center={[latitude, longitude]}
  zoom={17}
  scrollWheelZoom
>
  <TileLayer
    attribution="&copy; OpenStreetMap contributors"
    url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png"
  />
  <Marker position={[latitude, longitude]} />
</MapContainer>
```

Ensure Leaflet CSS and marker assets work with Vite.

When GPS is missing, hide the map and show a clear message.

## 19. PWA Requirements

Configure the frontend as an installable PWA with:

- Web app manifest
- Application name
- Short name
- Theme color
- Background color
- Mobile viewport
- Basic icons
- Generated service worker through the Vite PWA plugin

The service worker may cache only the application shell and static frontend assets.

Do not implement IndexedDB, offline image processing, offline upload queues, or background sync. The backend must be online to process images.

## 20. Local Persistence Requirements

Local persistence is the default.

When Supabase is disabled:

- Save originals under `data/uploads/`.
- Save crops under `data/plate_crops/`.
- Save annotated images under `data/annotated/`.
- Save one JSON record per image under `data/records/`.
- Return local image URLs.

Each JSON record must include:

- Record ID
- File paths
- Plate detections
- OCR result
- EXIF metadata
- Violation-model status
- Processing information
- Warnings
- Creation timestamp

## 21. Optional Supabase Integration

Supabase must be optional. The app must run fully without Supabase credentials.

Use:

```text
ENABLE_SUPABASE=false
```

When disabled, use local files and JSON records and do not fail startup.

When enabled:

- Connect only from the backend.
- Never expose a service-role key in frontend code.
- Upload original image, plate crop, and annotated image.
- Insert one detection record.
- Return usable image URLs.
- Handle failures gracefully.

Use:

```text
ENABLE_SUPABASE=false
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
SUPABASE_BUCKET=parking-evidence
```

A Supabase failure must not erase successful model results.

Create `supabase/schema.sql`:

```sql
create table if not exists detections (
    id uuid primary key,
    original_image_path text not null,
    annotated_image_path text,
    plate_crop_path text,
    plate_text_raw text,
    plate_text_clean text,
    plate_detection_confidence real,
    ocr_confidence real,
    captured_at text,
    latitude double precision,
    longitude double precision,
    exif_metadata jsonb default '{}'::jsonb,
    violations jsonb default '{}'::jsonb,
    model_results jsonb default '{}'::jsonb,
    warnings jsonb default '[]'::jsonb,
    processed_at timestamptz default now()
);
```

Do not add authentication, role, organization, or reviewer tables.

## 22. Configuration Requirements

Create `.env.example`:

```text
BACKEND_HOST=127.0.0.1
BACKEND_PORT=8000
FRONTEND_ORIGIN=http://localhost:5173

LICENSE_PLATE_MODEL_PATH=models/license_plate.pt
PLATE_CONFIDENCE_THRESHOLD=0.25
PLATE_CROP_PADDING=12
MAX_UPLOAD_SIZE_MB=15

ENABLE_SUPABASE=false
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
SUPABASE_BUCKET=parking-evidence
```

Use sensible defaults and do not commit real secrets.

## 23. CORS Requirements

Configure FastAPI CORS for:

```text
http://localhost:5173
```

Make the allowed origin configurable. Do not use unrestricted CORS by default.

## 24. Error Handling Requirements

Return consistent structured errors for:

- Unsupported file type
- Empty upload
- File too large
- Corrupt image
- Missing model file
- Model loading failure
- OCR loading failure
- No plate detected
- OCR failure
- EXIF parsing failure
- Supabase failure
- Unexpected processing failure

Do not expose stack traces to the frontend. Log technical details on the backend.

## 25. Testing Requirements

Add backend tests for at least:

- GPS DMS-to-decimal conversion
- South latitude conversion
- West longitude conversion
- Missing EXIF
- Malformed EXIF
- OCR normalization
- Unsupported file type
- Missing upload
- Health endpoint
- No violation models configured
- Local JSON persistence

Mock YOLO and EasyOCR where appropriate. Do not require real model inference in every automated test.

Add a manual smoke-test procedure for the real `license_plate.pt` model.

Frontend verification must include:

- TypeScript type checking
- Production build
- Basic API error handling
- Missing GPS state
- No violation models state

## 26. Documentation Requirements

Create a complete `README.md` containing:

1. Project purpose
2. Current capabilities
3. Initial limitation that only `license_plate.pt` exists and that the project owner will add trained violation models later
4. Repository structure
5. Prerequisites
6. Python requirements
7. Node.js requirements
8. Windows PowerShell setup
9. macOS/Linux setup
10. Backend installation
11. Frontend installation
12. Environment configuration
13. Local run commands
14. Health endpoint verification
15. Test-image processing
16. Local file locations
17. Optional Supabase setup
18. Adding future user-supplied violation models to the `models/` directory
19. Troubleshooting for PyTorch, Ultralytics, EasyOCR, OpenCV, Leaflet, and CORS
20. A statement that Git and deployment are handled separately by the project owner

Document Windows backend commands similar to:

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Document frontend commands:

```powershell
cd frontend
npm install
npm run dev
```

Document these URLs:

```text
http://localhost:5173
http://localhost:8000/api/health
http://localhost:8000/docs
```

## 27. Git and Deployment Restrictions

Do not:

- Run `git init`
- Create branches
- Create commits
- Push code
- Open pull requests
- Change Git history
- Configure remotes
- Configure GitHub Actions
- Deploy the frontend
- Deploy the backend
- Configure hosting providers
- Add Docker solely for deployment

It is acceptable to create `.gitignore`.

Exclude from Git:

- Python virtual environments
- `node_modules`
- Environment files
- Cache files
- Generated uploads
- Generated crops
- Generated annotated images
- Generated JSON records
- Temporary files

Do not exclude source code, documentation, `models/license_plate.pt`, or future user-supplied violation `.pt` files unless the project owner explicitly decides otherwise.

## 28. Local Completion Criteria

The implementation is complete only when:

- The starting repository contained only `license_plate.pt`.
- The required folder structure exists.
- The model is at `models/license_plate.pt`.
- The backend starts without Supabase.
- The frontend starts locally.
- `GET /api/health` succeeds.
- The frontend reaches the backend.
- A JPEG or PNG can be selected or captured.
- The preview appears.
- The image can be submitted.
- The plate model loads once.
- YOLO inference runs.
- Plate detections are returned.
- The primary plate is cropped.
- EasyOCR runs.
- OCR does not invent characters.
- EXIF is extracted when available.
- GPS conversion is correct.
- The map appears when coordinates exist.
- The map stays hidden when coordinates are absent.
- The annotated image appears.
- The app clearly reports that no violation models are configured when the project owner has not added any yet.
- The app automatically discovers future user-supplied violation `.pt` files in `models/` after a backend restart.
- Local JSON is saved.
- Generated images are saved.
- Backend tests pass.
- Frontend type checking passes.
- Frontend production build succeeds.
- The README contains reproducible local instructions.
- No Git operations were performed.
- No deployment operations were performed.

## 29. Codex Execution Instructions

Implement the software directly.

Follow this sequence:

1. Confirm the repository contains only `license_plate.pt`.
2. Create the folder structure.
3. Move the model to `models/license_plate.pt`.
4. Implement backend configuration.
5. Implement FastAPI startup and health endpoint.
6. Implement image validation.
7. Implement EXIF extraction.
8. Implement YOLO plate detection.
9. Implement plate cropping.
10. Implement EasyOCR.
11. Implement optional violation-model discovery in `models/`, excluding `license_plate.pt` from the violation-model list.
12. Implement annotated-image creation.
13. Implement local persistence.
14. Implement optional Supabase persistence.
15. Implement static file serving.
16. Implement the React frontend.
17. Implement the Leaflet map.
18. Configure the PWA.
19. Add tests.
20. Write the README.
21. Install dependencies where the environment permits.
22. Run backend tests.
23. Run frontend type checking.
24. Run the frontend production build.
25. Smoke-test the backend.
26. Fix errors discovered during testing.
27. Report files created, files modified, commands run, test results, build results, and remaining limitations.

Do not stop after writing a plan. Make the code changes.

Do not perform Git operations.

Do not deploy the application.

Do not claim that parking violations are detected until the project owner supplies actual trained parking-violation `.pt` files and those files load and produce detections successfully.
