# parkAI — Application and Research Documentation

**Document status:** Aligned with the implementation on 26 July 2026  
**Application type:** Phone-first Progressive Web App (PWA)  
**Primary domain:** Private license-plate and parking-context review  
**Intended audience:** Developers, evaluators, thesis or capstone researchers, panelists, and future maintainers

> This document separates implemented behavior from recommended research methods. It can support a project manuscript, but measured results must come from a documented experiment and must not be invented from application behavior.

## 1. Executive summary

parkAI is a private, account-based parking-review application. A signed-in user selects a JPEG or PNG parking-scene image, records any parking rules they personally observed, and sends the image to a FastAPI backend. The backend independently checks for supported road vehicles and possible license-plate regions, filters implausible plate geometry, runs OCR on the strongest crop, validates the text against the configured Philippine plate formats, preserves available EXIF metadata, and stores the result in the user's private Supabase history.

The system deliberately separates automated evidence from human judgment:

- The models assist with vehicle, plate-region, and plate-text review.
- The user—not a model—records observed parking-rule selections.
- A plate detector percentage is a **Detector match**, not proof of a readable registration number.
- A plate is **confirmed** only when supported, unambiguous OCR passes the configured validation rules.
- The application is a review and record-keeping aid, not an automated enforcement or legal-decision system.

## 2. Problem statement

Manual review of parking-scene photographs can be difficult to organize. Images, plate observations, location metadata, and reviewer notes may be stored separately or lost after the initial review. A useful field tool should bring these items into one traceable record while avoiding claims that exceed the available evidence.

parkAI addresses this problem by combining:

1. authenticated private ownership;
2. image and metadata preservation;
3. vehicle and plate-region assistance;
4. conservative OCR validation;
5. reviewer-recorded parking-rule context; and
6. searchable, reopenable scan history.

## 3. Project objectives

### 3.1 General objective

Develop and evaluate a phone-first application that assists a signed-in user in reviewing a parking-scene image, extracting supported license-plate evidence, recording observed parking-rule context, and securely reopening the result later.

### 3.2 Specific objectives

- Accept and validate common phone image formats.
- Detect supported vehicle classes without making a universal “no vehicle” claim.
- Detect and geometrically filter possible plate regions.
- Extract plate text and conservatively validate selected Philippine plate layouts.
- Preserve capture time, camera data, dimensions, and GPS coordinates when available.
- Let the human reviewer record applicable choices grounded in Sections 46 and 52 of Republic Act No. 4136.
- Store each result under the verified user's identity.
- Restrict database rows and private evidence files to their owner.
- Present clear confirmed, possible, vehicle-without-plate, and no-supported-vehicle outcomes.
- Maintain a phone-shaped, accessible, installable PWA experience on mobile and desktop.

## 4. Scope and boundaries

### In scope

- Email/password account creation and sign-in through Supabase Auth.
- JPEG/JPG and PNG input up to 15 MB by default.
- Vehicle assistance for COCO `car`, `motorcycle`, `bus`, and `truck`.
- Dedicated license-plate-region detection using `models/license_plate.pt`.
- OCR using the configured Fast Plate OCR model.
- Confirmation of the configured `LLLNNNN` and `LLLNNN` plate layouts.
- EXIF capture time, camera, orientation, dimensions, and complete GPS coordinates when present.
- Human selection of nine national parking-rule choices from RA 4136, Sections 46 and 52.
- Per-user private history using Supabase Postgres, Row Level Security, and private Storage.
- A phone-first React PWA with Scan, History, and Settings views.

### Out of scope

- Automated parking-violation classification.
- Final legal or enforcement decisions.
- Exhaustive support for every historical, diplomatic, government, vanity, temporary, or special Philippine plate series.
- Guaranteed recognition of jeepneys, tricycles, or vehicle types outside the configured COCO classes.
- Offline image inference or an offline upload queue.
- Automatic interpretation of municipal ordinances, signage coverage, or measured road distances.
- Face detection, driver identification, vehicle ownership lookup, or government-registry integration.

## 5. Users and primary use cases

| User or actor | Responsibility |
|---|---|
| Reviewer | Signs in, selects a scene image, records personally observed rule choices, reviews the result, and reopens history. |
| React PWA | Validates common client-side constraints, presents status and evidence, reads private history, and requests signed image URLs. |
| FastAPI service | Verifies the access token, processes the image, builds structured results, and performs server-side persistence. |
| Supabase Auth | Creates and maintains the user's email/password session. |
| Supabase Postgres | Stores structured detection records under a required `user_id`. |
| Supabase Storage | Stores private originals, annotations, and crops below an owner-prefixed path. |
| Human evaluator or researcher | Measures model and usability outcomes using a controlled protocol and labeled ground truth. |

## 6. System architecture

```mermaid
flowchart LR
    U["Signed-in reviewer"] --> PWA["React + Vite PWA"]
    PWA --> AUTH["Supabase Auth"]
    PWA -->|Bearer access token + image + reviewer choices| API["FastAPI backend"]
    API -->|verify token| AUTH
    API --> VEH["YOLO26n vehicle check"]
    API --> PLATE["Dedicated plate detector"]
    PLATE --> OCR["Fast Plate OCR"]
    OCR --> VALIDATE["Philippine format validation"]
    API --> EXIF["Pillow EXIF extraction"]
    VEH --> RESULT["Structured result"]
    VALIDATE --> RESULT
    EXIF --> RESULT
    RESULT --> DB["Supabase Postgres detections"]
    RESULT --> STORAGE["Private Supabase Storage"]
    RESULT --> LOCAL["Local diagnostic JSON and images"]
    DB -->|RLS owner filter| PWA
    STORAGE -->|short-lived signed URLs| PWA
```

### Trust boundary

The browser never supplies a trusted owner ID. The FastAPI dependency verifies the bearer token with Supabase Auth and derives the user ID from the verified user object. The service-role credential stays in the backend environment and is never exposed through Vite.

## 7. Technology stack

| Layer | Technology | Purpose |
|---|---|---|
| Frontend | React 18 + TypeScript | Component-based phone interface |
| Build and PWA | Vite 6 + `vite-plugin-pwa` | Development, production bundle, manifest, and service worker |
| UI | Lucide React, Fredoka, Nunito | Icons and bundled typography |
| Maps | Leaflet + React Leaflet | Read-only in-app coordinate preview and OpenStreetMap link |
| Client data | `@supabase/supabase-js` 2.110.4 | Auth, PostgREST history reads, and signed Storage URLs |
| API | FastAPI + Pydantic | Authenticated HTTP processing and response validation |
| Image processing | Pillow | Validation, EXIF, orientation correction, crop, contrast, and annotations |
| Detection | Ultralytics | Plate and supported-vehicle inference |
| OCR | Fast Plate OCR + ONNX Runtime | Plate-text candidates and character confidence |
| Database | Supabase Postgres | Owner-aware structured history |
| Object storage | Supabase Storage | Private evidence images |
| Tests | Pytest, FastAPI TestClient, TypeScript compiler, Vite build | Backend, API, typing, and bundle verification |

## 8. Repository map

```text
.
├── APP_DOCUMENTATION.md       # This implementation and research reference
├── PRODUCT.md                 # Product purpose, users, principles, and privacy promise
├── DESIGN.md                  # Visual and interaction system
├── README.md                  # Quick project overview and setup
├── requirements.md            # Formal implementation requirements
├── frontend/
│   ├── public/
│   │   └── parkai-icon.svg    # PWA and browser icon
│   ├── src/
│   │   ├── components/        # Auth, scan, result, history, map, navigation, settings
│   │   ├── services/          # API, Supabase, and history clients
│   │   ├── types/             # Detection and history contracts
│   │   ├── App.tsx            # Session, navigation, scan orchestration, readiness states
│   │   └── styles.css         # Phone shell, tokens, responsive states, and motion
│   └── vite.config.ts         # Vite proxy and PWA configuration
├── backend/
│   ├── app/
│   │   ├── main.py            # API routes and image-processing workflow
│   │   ├── auth.py            # Supabase bearer-token verification
│   │   ├── config.py          # Environment-backed settings
│   │   ├── schemas.py         # Pydantic contracts
│   │   └── services/          # Models, OCR rules, EXIF, violations, persistence
│   └── tests/                 # API, metadata, model-selection, and OCR-validation tests
├── models/
│   ├── license_plate.pt       # Dedicated plate detector
│   └── yolo26n.pt             # COCO vehicle-scene detector
└── supabase/
    └── schema.sql             # Table, index, RLS, grants, bucket settings, Storage policy
```

## 9. Core application journeys

### 9.1 Account access

1. The app restores a stored Supabase session.
2. If startup takes too long or restoration fails, the sign-in screen remains usable and explains the recovery action.
3. Sign-up requires a display name, valid email, and password of at least eight characters.
4. If email confirmation is enabled and no session is returned, the app preserves the email, clears the password, switches to Sign in, and asks the user to confirm the email.
5. Settings shows the current display identity and supports a failure-aware sign-out action.

### 9.2 New scan

1. The signed-in reviewer selects a JPEG or PNG image.
2. The client rejects unsupported formats and images over 15 MB.
3. The reviewer selects zero or more parking rules they personally observed.
4. The app prevents image, checklist, account, and top-level navigation changes during inference.
5. The app sends the file, selected rule codes, and bearer token to the backend.
6. A scanner-style progress state announces OCR and persistence work.
7. The completed result scrolls into view.
8. The original scan action is disabled after completion to prevent accidental duplicate records.
9. **Scan another image** clears the prior result and returns to the capture area.

### 9.3 History

1. The client queries at most 100 rows, newest first.
2. Supabase RLS restricts the query to the signed-in owner.
3. Private evidence paths are exchanged for one-hour signed URLs.
4. A skeleton state communicates loading.
5. Empty history teaches the next action and links back to Scan.
6. A failure state preserves navigation and provides **Try again**.
7. Selecting a row reuses the same result renderer used by a new scan.

### 9.4 Settings

- Displays the signed-in name and email.
- Signs out through Supabase Auth.
- Disables repeat sign-out attempts while the request is active.
- Shows a recovery message if sign-out fails.

## 10. Backend processing pipeline

### 10.1 Request and image validation

- Endpoint: `POST /api/process-image`
- Authentication: required `Authorization: Bearer <access-token>`
- Multipart fields:
  - `image`: required JPEG/JPG or PNG
  - `violations`: JSON array of known violation codes, default `[]`
- Both declared MIME type and file extension must agree.
- Empty, corrupt, unsupported, and oversized uploads receive specific safe errors.
- The backend reads only the configured maximum plus one byte to detect an oversized upload.
- Pillow verifies the source before processing it.
- EXIF orientation is applied before inference, and the working image is converted to RGB.

### 10.2 Metadata

The backend attempts to retain:

- original capture time;
- camera make and model;
- orientation;
- original width and height;
- complete decimal latitude and longitude; and
- a small safe EXIF subset.

Missing or malformed EXIF is a valid state. Metadata failure does not make the whole scan fail.

### 10.3 Supported-vehicle check

`models/yolo26n.pt` runs independently of the plate detector and requests only COCO class IDs:

- `2` — car
- `3` — motorcycle
- `5` — bus
- `7` — truck

Vehicle-model failure adds a warning but does not disable plate detection or OCR. A detected plate also takes precedence over a vehicle-model miss.

### 10.4 Plate candidate filtering and ranking

`models/license_plate.pt` proposes regions. Each box is clamped to the image boundary. Invalid or zero-area boxes are discarded.

A candidate must satisfy the configured aspect-ratio range:

```text
MIN_PLATE_ASPECT_RATIO = 1.2
MAX_PLATE_ASPECT_RATIO = 7.0
```

Plausible candidates are ranked using:

```text
candidate score =
    detector confidence × 0.55
  + plate-shape score   × 0.30
  + visible-area score  × 0.15
```

The shape term favors a plate-like ratio around 3.2. The area term is capped so a large weak rectangle does not automatically displace a smaller, high-confidence plate.

### 10.5 Crop and OCR

- The strongest plausible box is expanded with bounded padding.
- Crop contrast is increased before saving.
- OCR evaluates the RGB crop plus contrast-enhanced, sharpened, and auto-contrast variants.
- OCR candidates are normalized to uppercase alphanumeric text.
- Valid exact candidates are preferred over candidates that need corrections.
- If no candidate validates, the strongest available read can remain as unverified raw text.

### 10.6 Philippine plate validation

Default accepted templates:

| Internal pattern | Template | Intended coverage |
|---|---|---|
| `four_wheeled_modern` | `LLLNNNN` | Selected modern four-wheel private format |
| `motorcycle_or_legacy_private` | `LLLNNN` | Selected motorcycle or legacy private format |

Default confirmation rules:

- minimum OCR confidence: `0.50`;
- maximum position-aware corrections: `2`;
- separators such as spaces, dots, and hyphens may be normalized;
- unsupported symbols are rejected;
- ambiguous equal-scoring interpretations are rejected;
- unsupported lengths are rejected; and
- a two-letter/four-digit read is not silently reinterpreted as a three-letter/three-digit plate.

Examples of conservative position-aware substitutions include `0 ↔ O`, `1 ↔ I`, `5 ↔ S`, and `8 ↔ B`. Every applied correction records its zero-based position, original character, replacement, and expected character type.

### 10.7 Annotation and persistence

The backend saves:

- the original upload;
- an annotated scene;
- a plate crop when present;
- a structured local JSON record; and
- private Supabase objects and a `detections` row when Supabase persistence succeeds.

Supabase Storage paths use:

```text
<verified-user-id>/<record-id>/<filename>
```

If secure history persistence fails, the image-processing response can still complete with a diagnostic warning. For that reason, the live result UI says **Processing complete** instead of making an unconditional “saved” claim. A result reopened from History says **Saved in your history**.

## 11. Result semantics

| State | Conditions | User-facing meaning |
|---|---|---|
| `confirmed` | Plausible plate region plus valid, unambiguous OCR | A supported plate format was read with the configured checks. |
| `possible` | Plausible detector region but OCR is unreadable, low-confidence, invalid, or ambiguous | The region may contain a plate, but readable plate text is not confirmed. |
| `none` + vehicle detected | Supported vehicle evidence exists but no plausible plate region passed | Try a closer and sharper image with the full plate visible. |
| `none` + no supported vehicle | Vehicle check succeeded but found none of the four configured classes, and no plate was found | No supported vehicle was detected; this is not proof that no vehicle exists. |
| `none` + vehicle service unavailable | Plate was not found and the vehicle model could not provide a scene result | Plate review completed with limited vehicle evidence. |

## 12. Human-recorded parking-rule catalog

The checklist is grounded in [Republic Act No. 4136, Sections 46 and 52](https://lawphil.net/statutes/repacts/ra1964/ra_4136_1964.html).

| Code | Label | Legal basis | Required reviewer caution |
|---|---|---|---|
| `intersection` | Parked within an intersection | Sec. 46(a) | Confirm the vehicle is inside the intersection. |
| `crosswalk` | Parked on a crosswalk | Sec. 46(b) | Confirm the marked pedestrian crossing. |
| `near_intersection` | Parked too close to an intersection | Sec. 46(c) | Verify the six-metre distance. |
| `fire_station_driveway` | Blocked a fire-station driveway | Sec. 46(d) | Verify the four-metre distance. |
| `fire_hydrant` | Parked near a fire hydrant | Sec. 46(e) | Verify the four-metre distance. |
| `private_driveway` | Blocked a private driveway | Sec. 46(f) | Confirm the driveway boundary. |
| `double_parking` | Double parked | Sec. 46(g) | Confirm the curbside vehicle and roadway-side position. |
| `no_parking_sign` | Parked where an official sign prohibits parking | Sec. 46(h) | Confirm the official sign and its coverage. |
| `sidewalk` | Parked on a sidewalk/curb | Sec. 52 | Confirm the area is not intended for vehicle traffic or parking. |

These are reviewer entries, not model predictions. Local governments may have additional rules and penalties that the application does not infer.

## 13. API reference

### `GET /api/health`

Public readiness endpoint. Important response fields:

| Field | Meaning |
|---|---|
| `status` | `ok` or `degraded` backend state |
| `plate_model_found` | Plate weight exists at the configured path |
| `plate_model_loaded` | Plate model is available for inference |
| `vehicle_model_found` | Vehicle weight exists |
| `vehicle_model_loaded` | Vehicle model is available |
| `ocr_available` | OCR reader is available |
| `supabase_enabled` | Backend persistence/auth integration is enabled |
| `warnings` | Model or service initialization warnings |

The frontend presents **Checking**, **Ready**, **Limited**, or **Offline** rather than treating any HTTP health response as fully ready.

### `GET /api/parking-violations`

Returns the grounded reviewer-selectable catalog. This endpoint performs no inference.

### `POST /api/process-image`

Authenticated multipart endpoint. Main response groups:

| Group | Important contents |
|---|---|
| `plate` | detection state, raw/clean text, validation, confidences, box, crop, candidates |
| `vehicle` | availability, status, confidence, and supporting detections |
| `metadata` | EXIF, dimensions, capture time, and coordinates |
| `violations` | selected reviewer entries and review reminder |
| `processing` | model names, device, and processing time |
| `warnings` | non-fatal model, OCR, or persistence diagnostics |

## 14. Data model

`public.detections` contains:

| Column | Purpose |
|---|---|
| `id` | Scan UUID and primary key |
| `user_id` | Required owner reference to `auth.users`; cascades on user deletion |
| `original_image_path` | Private original object path |
| `annotated_image_path` | Private annotation path |
| `plate_crop_path` | Private plate crop path |
| `plate_text_raw` | Best unverified OCR text |
| `plate_text_clean` | Confirmed normalized plate text |
| `plate_detection_confidence` | Detector match for the selected region |
| `ocr_confidence` | OCR confidence after normalization |
| `captured_at` | EXIF capture time when available |
| `latitude`, `longitude` | Complete GPS coordinates when available |
| `exif_metadata` | Structured metadata JSON |
| `violations` | Reviewer-selected rule JSON |
| `model_results` | Processing and vehicle result JSON |
| `warnings` | Diagnostic warning JSON |
| `processed_at` | Server-side history timestamp |

An index on `(user_id, processed_at desc)` supports newest-first owner history.

## 15. Security and privacy design

### Implemented controls

- Every detection row requires `user_id`.
- The backend derives ownership from a verified access token.
- The frontend receives a publishable key, never the service-role key.
- The `anon` role has no application-table access.
- The `authenticated` role has only the history read required by the UI.
- RLS uses `(select auth.uid()) = user_id`.
- Storage reads require the configured private bucket and a first folder segment equal to `auth.uid()`.
- Evidence is exposed through short-lived signed URLs rather than public object URLs.
- CORS accepts the configured frontend origin.
- The browser never sends a trusted owner identifier.

### Privacy considerations for research

License plates, timestamps, precise GPS coordinates, and scene images can identify or track people and vehicles. A research protocol should therefore:

- obtain appropriate consent or institutional approval;
- collect only the minimum evidence required;
- avoid publishing raw plates, faces, addresses, or exact GPS coordinates;
- use coded participant or scene identifiers;
- define retention and deletion periods;
- separate a research dataset from live user history;
- encrypt backups and restrict dataset access;
- report aggregate metrics; and
- never use production records as research data without explicit authorization.

### Current operational security note

A read-only Supabase security advisor check on 26 July 2026 reported that leaked-password protection was disabled. Enable Supabase Auth leaked-password protection before a production release. The same check returned no database performance advisories. This setting is operational and is not changed by the repository.

## 16. UX, accessibility, and motion

### Interface design

- Maximum app width: 430 px.
- Desktop: centered phone shell.
- Small phones: edge-to-edge shell.
- Persistent bottom navigation: Scan, History, Settings.
- Minimum target size: 44 px for primary interactive controls.
- Fredoka is reserved for the brand and headings.
- Nunito is used for body, forms, controls, metadata, and evidence values.
- Cobalt represents focus and action; lime is reserved for the camera cue and personal avatar.

### Motion system

Motion is state-based and uses approximately 120–240 ms transitions:

- tab content softly enters after navigation;
- selected media crossfades into the capture frame;
- the checklist reveals only after a photo is selected;
- buttons provide a small press response;
- the processing indicator moves a scan line through the scanner mark;
- result content and confidence meters reveal on completion;
- history uses a restrained loading skeleton; and
- errors and notices appear with a short directional fade.

There is no orchestrated page-load sequence. `prefers-reduced-motion: reduce` shortens transitions to effectively instant, limits iteration, and disables smooth scrolling in JavaScript-controlled flows.

### Accessibility features

- Semantic headings, landmarks, labels, status regions, and alerts.
- Visible keyboard focus.
- Text or icons accompany semantic colors.
- Disabled and busy states prevent conflicting operations.
- Auth mode uses an accessible pressed-button group.
- Maps are non-interactive previews inside the app, preventing scroll trapping; a 44 px link opens the full map.
- Images have descriptive or intentionally decorative alternative text.
- Empty and error states include a concrete next action.

## 17. Configuration

### Backend `.env`

| Variable | Purpose | Typical/default value |
|---|---|---|
| `FRONTEND_ORIGIN` | Allowed CORS origin | `http://localhost:5173` |
| `LICENSE_PLATE_MODEL_PATH` | Dedicated plate weights | `models/license_plate.pt` |
| `PLATE_CONFIDENCE_THRESHOLD` | Initial plate detector gate | `0.25` |
| `VEHICLE_MODEL_PATH` | Vehicle weights | `models/yolo26n.pt` |
| `VEHICLE_CONFIDENCE_THRESHOLD` | Vehicle detector gate | `0.25` |
| `MIN_PLATE_ASPECT_RATIO` | Minimum plausible plate ratio | `1.2` |
| `MAX_PLATE_ASPECT_RATIO` | Maximum plausible plate ratio | `7.0` |
| `PLATE_OCR_MODEL` | Fast Plate OCR model | `cct-s-v2-global-model` |
| `MIN_OCR_CONFIDENCE` | OCR confirmation gate | `0.50` |
| `MAX_OCR_CORRECTIONS` | Correction ceiling | `2` |
| `PLATE_CROP_PADDING` | Crop expansion in pixels | `12` |
| `MAX_UPLOAD_SIZE_MB` | Server upload ceiling | `15` |
| `ENABLE_SUPABASE` | Enable auth and secure persistence | `true` for the complete app |
| `SUPABASE_URL` | Supabase project URL | secret-managed configuration |
| `SUPABASE_SERVICE_ROLE_KEY` | Backend-only privileged credential | never expose to Vite |
| `SUPABASE_BUCKET` | Private evidence bucket | `parking-evidence` |

### Frontend `frontend/.env.local`

| Variable | Purpose |
|---|---|
| `VITE_SUPABASE_URL` | Public Supabase project URL |
| `VITE_SUPABASE_PUBLISHABLE_KEY` | Browser-safe publishable key |
| `VITE_SUPABASE_BUCKET` | Evidence bucket name |
| `VITE_API_BASE_URL` | Optional deployed backend base URL; blank uses the Vite proxy locally |

## 18. Local setup and operation

### Backend

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

If a copied virtual environment points to a Python installation that no longer exists, delete and recreate that virtual environment with an installed Python interpreter. Virtual environments are not portable across machines or removed base interpreters.

For the verified demonstration workstation, `backend/.venv` was rebuilt cleanly with Python 3.12.13 and the declared `requirements.txt`; it should still be recreated after moving the repository to another computer.

### Frontend

```powershell
cd frontend
npm install
npm run dev
```

On Windows systems that block `npm.ps1`, use:

```powershell
npm.cmd run dev
npm.cmd run typecheck
npm.cmd run build
```

## 19. Demonstration runbook

### 19.1 Pre-demonstration checklist

- [ ] Use Node.js 22 or later for current Supabase JavaScript compatibility ([Supabase runtime support notice](https://supabase.com/changelog/45715-deprecation-notice-dropping-support-for-node-js-20)).
- [ ] Confirm the backend Python interpreter and virtual environment work.
- [ ] Confirm both model files exist.
- [ ] Confirm backend and frontend environment files are configured.
- [ ] Confirm the Supabase project is active.
- [ ] Apply and review `supabase/schema.sql`.
- [ ] Confirm the `parking-evidence` bucket is private.
- [ ] Prepare a pre-confirmed demo account; do not depend on email delivery during the presentation.
- [ ] Prepare JPEG or PNG images under 15 MB for each expected result state.
- [ ] Avoid using a real person's plate or precise location without permission.
- [ ] Run backend tests, frontend type checking, and the production build.
- [ ] Open `http://127.0.0.1:8000/api/health` and confirm the required fields are available.
- [ ] Start the backend before the frontend.
- [ ] Confirm the top status reads **Ready** or understand which limited feature is expected.

### 19.2 Recommended demonstration image set

| Image | Expected purpose |
|---|---|
| Clear supported Philippine plate | Demonstrate `confirmed` |
| Vehicle with distant or blurred plate | Demonstrate `possible` |
| Supported car/motorcycle/bus/truck with no readable plate | Demonstrate vehicle-without-plate guidance |
| Scene without a supported COCO vehicle class | Demonstrate cautious “No supported vehicle detected” wording |
| Image with GPS EXIF, used with consent | Demonstrate coordinates and map |
| Image without EXIF | Demonstrate valid missing-metadata state |

### 19.3 Presentation sequence

1. Sign in with the prepared account.
2. Point out the scan-service readiness label.
3. Select a clear image.
4. Select one reviewer-observed parking rule and explain that this is human input.
5. Press **Scan** once.
6. Explain the scanner progress state.
7. Review the original image, plate state, detector match, OCR confidence, recorded rule, metadata, and location.
8. Press **History** and reopen the scan.
9. Explain owner-only database and Storage access.
10. Return to Scan and demonstrate one non-confirmed state.
11. End in Settings and identify the signed-in owner.

### 19.4 Recovery guide

| Visible state | Likely cause | Recovery |
|---|---|---|
| Account setup missing | Frontend Supabase variables absent | Configure `frontend/.env.local` and restart Vite. |
| Offline | Backend cannot be reached | Start FastAPI, confirm `VITE_API_BASE_URL` or the Vite proxy, then reload. |
| Limited | One or more model/OCR components unavailable | Read the warning, verify model paths and installed packages. |
| Parking checklist unavailable | Catalog endpoint failed | Restore backend connectivity; plate scanning can still run without selections. |
| Session expired | Access token rejected | Sign out and sign in again. |
| History is taking a break | RLS, grants, network, bucket, or signed URL failure | Check connection, Supabase status, schema grants/policies, and Storage bucket. |
| Possible plate region | Detector found a region but OCR did not confirm it | Use a closer, sharper, unobstructed image. |
| No supported vehicle detected | No configured COCO class and no plate result | Use an image containing a visible car, motorcycle, bus, or truck; remember unsupported vehicle types may be present. |

## 20. Verification record

Verification performed on 26 July 2026:

| Check | Result |
|---|---|
| Frontend TypeScript project check | Passed |
| Production Vite/PWA build | Passed |
| PWA service-worker generation | Passed; 35 precache entries |
| Backend project environment | Clean Python 3.12.13 virtual environment; all declared imports succeeded |
| Backend dependency integrity | `pip check` reported no broken requirements |
| Backend Pytest suite | 24 passed |
| Backend warning | One TestClient deprecation warning from the current Starlette/httpx combination; no test failure |
| Mobile auth layout | Verified at 390 × 844 |
| Narrow layout and form scrolling | Verified at 320 × 568 with no horizontal overflow |
| Desktop phone shell | Verified at 1440 × 900; centered 430 px shell |
| Auth mode semantics | Verified pressed-button group and required fields |
| Offline scan guidance | Verified |
| History recovery state | Verified |
| Settings identity view | Verified |
| Connected database metadata | `public.detections` reported RLS enabled |
| Supabase performance advisors | No advisories reported |

### Demo-readiness fixes in this pass

- Prevented account startup from remaining indefinitely on **Opening parkAI**.
- Distinguished service **Checking**, **Ready**, **Limited**, and **Offline** states.
- Added bounded, actionable API timeout and network messages.
- Prevented image changes during inference.
- Locked account and top-level navigation during inference and cleared scan state when the signed-in user changes.
- Prevented rapid duplicate submissions and repeat scanning of an already completed result.
- Prevented checklist edits after a result was saved.
- Cleared a stale valid preview when an invalid replacement file is chosen.
- Removed the inaccurate unconditional “Saved to your history” claim from live results.
- Moved programmatic scrolling to the actual scroll container and respected reduced motion.
- Prevented stale history requests from overwriting newer refreshes.
- Added safe rendering for invalid history timestamps.
- Added sign-out error and busy states.
- Prevented the embedded map from trapping phone scroll gestures.
- Added PWA/browser icon metadata.
- Added restrained state transitions, result feedback, scanner progress, and loading skeletons.

## 21. Recommended research design

### 21.1 Possible research title

> **parkAI: A Privacy-Aware Mobile Progressive Web Application for Conservative Philippine License-Plate Recognition and Reviewer-Grounded Parking Context**

### 21.2 Suggested research questions

1. How accurately does parkAI confirm supported Philippine plate text under varied real-world capture conditions?
2. How much do geometric candidate filtering and conservative OCR validation reduce false confirmations?
3. How do distance, angle, lighting, blur, obstruction, and plate size affect end-to-end exact-match accuracy?
4. What is the processing-time distribution on the intended demonstration hardware?
5. Can target users complete sign-in, scan, review, and history-retrieval tasks effectively and with acceptable perceived usability?

### 21.3 Example hypotheses

- **H1:** Geometry filtering plus OCR-format validation produces higher plate-confirmation precision than detector-only acceptance.
- **H2:** Exact-match accuracy decreases as plate pixel height decreases or capture angle increases.
- **H3:** Users can complete the core scan-to-history journey with a high task-completion rate and without confusing detector match for confirmed plate text.

These are proposals. Accept or reject them only using collected data.

### 21.4 Dataset protocol

- Define the target population of scenes and plate formats before collection.
- Obtain consent or use appropriately licensed, non-sensitive images.
- Keep original source images and verified annotations.
- Include:
  - supported plates;
  - unreadable or partly occluded plates;
  - vehicles without visible plates;
  - hard negatives such as signs, storefront text, windows, and banners;
  - scenes with no supported vehicle class; and
  - varied lighting, weather, angle, distance, blur, and camera quality.
- Split by **scene or source**, never by near-duplicate frames, to prevent leakage.
- Keep a final test set untouched until model and threshold decisions are complete.
- Record dataset provenance, inclusion criteria, exclusions, labeling rules, and annotator agreement.
- Do not use application screenshots as model-training images.

The repository does not currently contain enough retained training provenance to support claims about dataset size, label distribution, annotator agreement, or training hyperparameters. Add those records before making model-development claims in a paper.

### 21.5 Operational definitions and metrics

| Construct | Operational definition | Suggested metric |
|---|---|---|
| Plate-region detection | Predicted plate box overlaps the labeled box at a defined IoU | Precision, recall, mAP@0.5, mAP@0.5:0.95 |
| Confirmed plate | Valid, unambiguous OCR output after configured checks | Confirmation precision and recall |
| Exact plate recognition | Final text exactly matches ground truth | Exact-match accuracy |
| Character recognition | Difference between predicted and true characters | Character error rate using edit distance |
| False confirmation | App confirms text for a wrong plate or a no-plate scene | False-confirmation rate |
| Candidate filtering value | Difference before and after geometry checks | Precision/recall delta |
| Processing efficiency | Request start to structured response | Median, p90, p95 latency |
| Task effectiveness | Participant completes defined journey | Task-completion rate |
| Task efficiency | Time or actions required for completion | Median task time, error count |
| Perceived usability | Standardized participant response | System Usability Scale or another declared instrument |

Core formulas:

```text
Precision = TP / (TP + FP)
Recall = TP / (TP + FN)
F1 = 2 × (Precision × Recall) / (Precision + Recall)
Exact-match accuracy = exact plate strings / evaluated readable plates
False-confirmation rate = false confirmed outputs / evaluated non-confirmable scenes
```

### 21.6 Suggested ablation study

Compare the same held-out scenes under:

1. detector confidence only;
2. detector confidence plus aspect-ratio filtering;
3. candidate ranking with confidence, shape, and area;
4. ranking plus OCR confidence;
5. the full pipeline with format validation, correction limits, and ambiguity rejection.

This shows which safeguards contribute to precision instead of attributing all improvement to one model.

### 21.7 Usability evaluation

Recommended representative tasks:

1. sign in;
2. select a valid image;
3. reject or recover from an invalid image;
4. record one observed rule;
5. interpret confirmed versus possible plate evidence;
6. locate capture metadata;
7. reopen the scan from History; and
8. sign out.

Record:

- completion or failure;
- completion time;
- wrong actions and recoveries;
- requests for help;
- interpretation errors;
- participant comments; and
- post-task usability scores.

Do not include live passwords, real private history, or unconsented plates in recordings or appendices.

### 21.8 Threats to validity

| Threat | Mitigation |
|---|---|
| Near-duplicate scene leakage | Split by scene/source group. |
| Unrepresentative plate formats | State supported formats and sample distribution. |
| Small or convenience sample | Report uncertainty and avoid population-wide claims. |
| Threshold tuning on the test set | Use separate validation and final test sets. |
| Reviewer bias in rule selection | Provide explicit labeling criteria and agreement checks. |
| Hardware-dependent latency | Report hardware, software versions, warm-up, and run count. |
| OCR correction inflating apparent accuracy | Report raw OCR and corrected exact-match results separately. |
| Unsupported vehicle categories | Report class coverage and category-specific failures. |
| Missing EXIF | Treat as a data-availability outcome, not a system failure. |
| Legal overgeneralization | Limit claims to the cited national provisions and acknowledge local ordinances. |

## 22. Results-table templates

### Plate and OCR evaluation

| Condition | Images | Detection precision | Detection recall | Exact match | CER | False confirmations | Median latency |
|---|---:|---:|---:|---:|---:|---:|---:|
| Overall |  |  |  |  |  |  |  |
| Daylight |  |  |  |  |  |  |  |
| Low light |  |  |  |  |  |  |  |
| Oblique angle |  |  |  |  |  |  |  |
| Blurred |  |  |  |  |  |  |  |
| Hard negatives |  |  |  | N/A | N/A |  |  |

### Usability evaluation

| Task | Participants | Completion rate | Median time | Median errors | Main observation |
|---|---:|---:|---:|---:|---|
| Sign in |  |  |  |  |  |
| Complete a scan |  |  |  |  |  |
| Interpret result state |  |  |  |  |  |
| Reopen from History |  |  |  |  |  |
| Sign out |  |  |  |  |  |

## 23. Suggested paper structure

1. **Introduction**
   - background;
   - problem statement;
   - objectives;
   - scope and limitations; and
   - significance.
2. **Review of Related Literature and Systems**
   - license-plate detection;
   - OCR validation;
   - mobile evidence systems;
   - privacy and access control; and
   - human-in-the-loop review.
3. **Methodology**
   - research design;
   - dataset and participants;
   - system architecture;
   - algorithms and thresholds;
   - evaluation metrics;
   - usability protocol; and
   - ethical safeguards.
4. **System Implementation**
   - frontend;
   - API;
   - models and validation;
   - data model;
   - security; and
   - PWA behavior.
5. **Results and Discussion**
   - detection and OCR results;
   - error analysis;
   - ablation results;
   - latency;
   - usability; and
   - limitations.
6. **Conclusion and Recommendations**
   - findings;
   - supported claims;
   - deployment cautions; and
   - future work.

## 24. Known limitations and future work

- Build a documented, consented, scene-grouped validation dataset.
- Record plate-detector training provenance, hyperparameters, label quality, and license.
- Add hard negatives and evaluate false confirmations before changing thresholds.
- Expand plate-format support only with authoritative requirements and labeled examples.
- Consider specific jeepney and tricycle coverage rather than describing COCO absence as vehicle absence.
- Add rate limiting and structured operational monitoring before public exposure.
- Add end-to-end browser tests using isolated test accounts and test data.
- Add a documented retention and deletion workflow for evidence.
- Review Ultralytics licensing before distribution or commercial use.
- Enable leaked-password protection in Supabase Auth.
- Re-run Supabase security and performance advisors after database changes.
- Test on physical Android and iOS devices, including camera selection, safe areas, reduced motion, large text, weak networks, and PWA installation.

## 25. Primary references

- [Republic Act No. 4136 — Land Transportation and Traffic Code](https://lawphil.net/statutes/repacts/ra1964/ra_4136_1964.html)
- [LTO Driving Fundamentals — Road and Traffic Rules](https://www.lto.gov.ph/wp-content/uploads/2023/09/RO102_CDE_Road_and_Traffic_Rules_Rules-on-the-road.pdf)
- [Supabase Row Level Security](https://supabase.com/docs/guides/database/postgres/row-level-security)
- [Supabase Storage access control](https://supabase.com/docs/guides/storage/security/access-control)
- [Supabase password security](https://supabase.com/docs/guides/auth/password-security)
- [Ultralytics licensing](https://www.ultralytics.com/license)

When writing the research paper, add peer-reviewed sources for automatic license-plate recognition, OCR evaluation, mobile usability, privacy, and human-in-the-loop decision support. Use one consistent citation style and distinguish literature claims from this project's measured results.
