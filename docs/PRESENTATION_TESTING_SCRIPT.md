# parkAI Prototype Testing Flow and Presentation Script

> For the live presentation, use [DEMO_SCRIPT_QUICK.md](<DEMO_SCRIPT_QUICK.md>). This document is the detailed backup for preparation, technical questions, limitations, and evaluation planning.

## 1. The one-sentence explanation

parkAI is a phone-first, human-in-the-loop parking evidence prototype: it verifies the signed-in user, extracts vehicle and license-plate evidence from a photograph, lets the reviewer record an observed parking rule, preserves available image metadata, and stores the result in the user's private history.

The most important boundary is that parkAI does **not** automatically decide whether a parking violation occurred. The model finds vehicle and plate evidence; the human reviewer chooses the applicable rule and remains responsible for confirming the scene, distance, sign coverage, local ordinance, and any enforcement decision.

## 2. What the presentation should prove

The demonstration should establish five things:

1. The system accepts only a valid, authenticated user and a valid image.
2. The image-processing pipeline does more than raw OCR: it checks the scene, filters and ranks plate candidates, validates OCR conservatively, and returns a cautious evidence state.
3. The parking-rule selection is traceable human input grounded in RA 4136, Sections 46 and 52, not a fabricated model prediction.
4. Results can be reopened from owner-specific private history.
5. Negative, incomplete, and unavailable evidence is communicated honestly instead of being presented as certainty.

## 3. Recommended live-demo length

Use a 10- to 12-minute main demonstration:

| Segment | Time |
|---|---:|
| Problem, scope, and system boundary | 1 minute |
| Sign-in and readiness | 1 minute |
| Input validation and rule guidance | 1.5 minutes |
| Successful scan and pipeline explanation | 3 minutes |
| Result interpretation | 2 minutes |
| History and ownership | 1.5 minutes |
| Negative state and limitations | 2 minutes |

Keep optional technical tests and the second-account privacy proof ready for questions after the main demonstration.

## 4. Pre-presentation preparation

### 4.1 Prepare the test accounts

- Create one pre-confirmed primary account. Do not depend on email delivery during the presentation.
- Prepare a second confirmed account if you want to demonstrate cross-user history isolation.
- Use demo-only credentials and do not show the password on a recording or slide.
- Sign in once before presentation day to confirm that the session, project URL, and publishable key are correct.

### 4.2 Prepare a controlled image set

Use consented or synthetic evidence. Rename the files clearly so the correct image can be selected quickly.

| Suggested filename | Required content | Expected state |
|---|---|---|
| `01-clear-confirmed.jpg` | Sharp, front-facing supported plate in `LLLNNNN` or `LLLNNN` form | Plate confirmed |
| `02-blurred-possible.jpg` | Visible plate region, but text is distant, blurred, angled, or partially occluded | Possible plate region |
| `03-vehicle-no-plate.jpg` | Clear car, motorcycle, bus, or truck with no usable plate | Vehicle detected, but no plate found |
| `04-no-supported-vehicle.jpg` | Scene without a detectable car, motorcycle, bus, or truck | No supported vehicle detected |
| `05-gps-exif.jpg` | Consented image that retains GPS and capture EXIF | Coordinates and map available |
| `06-no-exif.png` | Screenshot or stripped image | No EXIF, but scan still completes |
| `07-invalid.gif` | Small GIF or renamed unsupported file | Client/backend rejection |

Do not use an image for the first time during the live presentation. Run every prepared image once on the presentation laptop and record the actual outcome. A model result can vary with crop, compression, angle, lighting, and model/runtime versions.

### 4.3 Prepare fallbacks

- Keep screenshots of all four result states.
- Keep a short screen recording of the confirmed scan and History flow.
- Keep a copy of the expected health response.
- Avoid deliberately stopping services during the main demo. Show an offline-state screenshot unless the panel specifically asks for live failure recovery.
- Close unrelated browser tabs, notifications, terminals containing secrets, and any real user history.

### 4.4 Run the current verification commands

Backend terminal:

```powershell
cd backend
.\.venv\Scripts\python.exe --version
.\.venv\Scripts\python.exe -m pip check
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Frontend verification terminal:

```powershell
cd frontend
npm.cmd run typecheck
npm.cmd run build
npm.cmd run dev
```

Readiness check:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/api/health | ConvertTo-Json
```

For the main scan, confirm all of these are true:

- `plate_model_loaded`
- `vehicle_model_loaded`
- `ocr_available`
- `supabase_enabled`
- no unexpected health warnings

`supabase_enabled` only proves that configuration is enabled. It does not itself prove that the remote database, policies, or Storage bucket are reachable, so History must also be tested.

### 4.5 Verification recorded on 1 August 2026

The following checks were run against the current workspace:

- Python 3.12.13
- Node.js 24.12.0 and npm 11.6.2
- Python dependency check: no broken requirements
- Backend tests: 27 passed
- Backend warning: one Starlette/FastAPI TestClient deprecation warning; no failing test
- Frontend TypeScript check: passed
- Production Vite/PWA build: passed
- PWA generation: passed with 36 precache entries
- Runtime health: plate model loaded, vehicle model loaded, OCR available, Supabase enabled, and no model-loading warnings

These results verify implementation consistency and build readiness. They are not measurements of detection accuracy, OCR accuracy, usability, or production security.

## 5. Main testing flow

## Phase A: Account and service readiness

### Test A1: Sign in

**Action:** Open the app and sign in using the prepared account.

**Expected result:** The Scan view opens and the user's initial appears in the header. Settings should show the same display name and email.

**What this proves:** Supabase restored or created a valid session. The frontend keeps that session, refreshes it when required, and uses its access token for protected processing.

**Implementation logic:** The browser does not send a user ID as trusted input. `POST /api/process-image` receives a bearer token; the FastAPI authentication dependency asks Supabase Auth to resolve the user and derives the owner ID from the verified response.

**Pass condition:** A valid user reaches the application. An invalid password or expired token does not allow a scan.

### Test A2: Readiness state

**Action:** Point to the header status.

**Expected result:** It changes from **Checking** to **Ready** when the plate model, vehicle model, and OCR are loaded. If only part of the pipeline is available, it says **Limited**. If the API cannot be reached, it says **Offline**.

**What this proves:** The UI distinguishes startup, partial capability, and connectivity failure instead of presenting one ambiguous status.

**Pass condition:** The status agrees with `/api/health`.

## Phase B: Input and reviewer-guidance validation

### Test B1: Unsupported file

**Action:** Select `07-invalid.gif` before the valid test image.

**Expected result:** The app says to use JPEG, JPG, or PNG, clears any stale preview, and does not enable Scan.

**What this proves:** Basic validation occurs in the browser for immediate feedback. The backend independently checks both the MIME type and extension, rejects empty or corrupt images, and enforces the 15 MB limit.

**Pass condition:** No API processing result or history record is created.

Do not spend time generating a 15 MB file during the live demo. Include the oversized case in the test matrix and show its error screenshot if asked.

### Test B2: Select the clear image

**Action:** Select `01-clear-confirmed.jpg`.

**Expected result:** The image preview appears and the parking-rule checklist becomes visible.

**What this proves:** The interface uses progressive disclosure: parking context is requested only after there is an evidence image.

### Test B3: Open a rule example

**Action:** Select **View example** for the prepared scenario, explain the illustration and identification tips, close it, and select the rule.

**Expected result:** The guide shows what the rule means, how to identify it, what may not count, and the exact RA 4136 subsection. The checkbox records the reviewer's choice.

**What this proves:** The rule catalog and guide are separate from the vision pipeline. The application helps a human make a traceable selection but does not claim a model discovered the violation.

**Pass condition:** The intended rule is selected once and appears in the completed result.

## Phase C: Confirmed scan

### Test C1: Start processing

**Action:** Press **Scan** once.

**Expected result:** The button changes to a busy state. Image replacement, checklist editing, navigation, and duplicate submission are blocked during processing.

**What this proves:** The frontend state machine protects one request from conflicting user actions and accidental duplicate history rows.

### Test C2: Explain the internal pipeline while waiting

Use this exact sequence:

1. The frontend sends the image, selected rule codes, and bearer token as multipart data.
2. The backend verifies the token and rejects unknown rule codes.
3. It validates MIME type, extension, size, and decodability.
4. Pillow extracts available EXIF, applies orientation, and converts the working image to RGB.
5. The general YOLO vehicle model checks only car, motorcycle, bus, and truck. Its failure does not disable plate scanning.
6. The dedicated plate model proposes candidate regions.
7. Candidate boxes are clamped to the image and rejected if they have invalid area or implausible geometry.
8. In the current configuration, accepted plate aspect ratios range from 1.0 to 7.0.
9. Remaining candidates are ranked using 55% detector confidence, 30% plate-like shape, and 15% visible area. This prevents a very large but weak rectangle from automatically winning.
10. The best candidate is padded within image bounds and contrast-enhanced.
11. OCR evaluates four crop variants: RGB, increased contrast, increased sharpness, and automatic contrast.
12. OCR text is normalized, then checked against the supported `LLLNNNN` and `LLLNNN` formats.
13. Confirmation normally requires at least 0.50 OCR confidence, no ambiguity, and no more than two conservative position-aware corrections.
14. The backend creates an annotated scene, an optional plate crop, a structured result, a local diagnostic record, and a private Supabase history record when remote persistence succeeds.

The current model thresholds are 0.25 for plate candidates, 0.25 for car/bus/truck, and 0.15 for motorcycle. These are configurable prototype thresholds and should be tuned on a separate labeled validation set, not on the final test images.

## Phase D: Interpret the completed result

### Test D1: Original evidence and timing

**Action:** Point to the original photograph, processing time, and shortened record ID.

**Expected result:** The original evidence remains the primary image. The completed scan has a unique UUID and measured backend processing time.

**Explanation:** The record ID ties the database row and related evidence objects together. Processing time is useful operational evidence but must be reported with the laptop specifications, warm-up state, and number of trials.

### Test D2: Plate state

**Action:** Point to **Plate confirmed**, the recognized text, detector match, OCR confidence, and crop.

**Expected result:** Confirmation appears only when a plausible detector region and supported, unambiguous OCR result agree.

**Explanation:** Detector match and OCR confidence are different signals. Detector match is the model's score for the region; it is not proof that the displayed characters are correct. OCR confidence is derived from character probabilities. A valid-looking string is still constrained by supported format, ambiguity, confidence, and correction rules.

### Test D3: Human-recorded rule

**Action:** Point to **Recorded violations**.

**Expected result:** The exact choice made before scanning appears in the result.

**Explanation:** Say "recorded by the reviewer," never "detected by the AI." Measurements, local ordinances, sign coverage, and final legal decisions remain outside the model.

### Test D4: Metadata and location

**Action:** Show capture time, camera, dimensions, and location.

**Expected result:** If the file contains complete GPS EXIF, decimal latitude and longitude and a read-only map appear. Without GPS, the UI says that no GPS coordinates are available.

**Explanation:** Missing EXIF is a data-availability outcome, not a failed scan. Screenshots, social-media downloads, and messaging apps often strip metadata.

## Phase E: History and privacy

### Test E1: Reopen the result

**Action:** Open **History**, locate the newest item, and open it.

**Expected result:** The item shows its timestamp, evidence thumbnail, and confirmed plate text when available. Opening it reuses the same result layout.

**What this proves:** The database query is newest-first and currently limited to 100 records. Private evidence paths are exchanged for one-hour signed URLs before display.

### Test E2: Explain ownership

Use this explanation:

> Every detection row has a required user ID, but that ID is not trusted from the browser. The backend derives it from the verified access token. Database Row Level Security permits an authenticated user to select only rows where `auth.uid()` equals `user_id`. Storage objects begin with the verified owner's ID, and the Storage policy applies the same ownership check.

### Optional Test E3: Cross-user isolation

**Action:** Sign out, sign in as the second account, and open History.

**Expected result:** The first account's scan is absent.

**Pass condition:** Direct database history reads and signed Storage URL generation do not expose another user's evidence.

This is the strongest live privacy test, but use it only if both accounts and the test data have been prepared in advance.

## Phase F: Negative evidence state

### Test F1: Possible plate region

**Action:** Return to Scan and process `02-blurred-possible.jpg` without changing services.

**Expected result:** The UI says **Possible plate region** and labels any OCR text as unverified.

**What this proves:** The app does not convert every detector hit into a confirmed plate. Low confidence, unsupported format, excessive corrections, ambiguity, or unreadable OCR prevents confirmation.

This is the best negative state for a live presentation because it demonstrates the main safety safeguard without stopping the backend.

### Optional Test F2: Vehicle without plate

**Expected result:** If the supported vehicle model succeeds but no plausible plate passes, the result instructs the user to take a closer, sharper photograph with the full plate visible.

### Optional Test F3: No supported vehicle

**Expected result:** The result says **No supported vehicle detected**, not "No vehicle." Explain that the configured COCO classes do not cover every Philippine vehicle type and that unusual viewpoints or occlusion may also cause misses.

## 6. Four-state result matrix

| Internal result | Required evidence | Meaning to present | What must not be claimed |
|---|---|---|---|
| `confirmed` | Plausible plate region plus supported, unambiguous OCR | The configured pipeline confirmed a supported plate string | The owner, violation, or legal guilt is confirmed |
| `possible` | Plausible plate region but OCR is unreadable, invalid, low-confidence, over-corrected, or ambiguous | A plate-like region exists, but text is not verified | The raw OCR is the actual plate |
| `none` plus supported vehicle | Car, motorcycle, bus, or truck found; no plausible plate | Vehicle context exists; retry with better plate visibility | The vehicle has no plate |
| `none` plus no supported vehicle | Vehicle check ran and found no supported COCO class; no plate found | No supported target was detected | No vehicle exists in the scene |

## 7. Test matrix for the written report

| ID | Area | Test | Expected result |
|---|---|---|---|
| AUTH-01 | Auth | Correct email/password | Session opens and identity appears |
| AUTH-02 | Auth | Wrong password | Safe error; no application access |
| AUTH-03 | Auth/API | Missing or expired bearer token | 401 sign-in/session error |
| FILE-01 | Upload | Valid JPEG | Preview and checklist appear |
| FILE-02 | Upload | Valid PNG | Preview and checklist appear |
| FILE-03 | Upload | GIF or mismatched MIME/extension | Rejected; no scan record |
| FILE-04 | Upload | Empty/corrupt file | Safe backend error |
| FILE-05 | Upload | More than 15 MB | Rejected before inference |
| PLATE-01 | Vision | Clear `LLLNNNN` plate | Confirmed when confidence and validation pass |
| PLATE-02 | Vision | Clear `LLLNNN` plate | Confirmed when confidence and validation pass |
| PLATE-03 | Vision | Blurred or angled plate | Possible or none; never forced confirmation |
| PLATE-04 | Validation | Unsupported plate format | Not confirmed |
| PLATE-05 | Validation | Ambiguous OCR substitutions | Not confirmed |
| VEH-01 | Vehicle | Clear car, bus, truck | Supported vehicle evidence available |
| VEH-02 | Vehicle | Motorcycle near lower threshold | Motorcycle can pass at 0.15 without lowering other vehicle thresholds |
| VEH-03 | Vehicle | Jeepney/tricycle or unusual target | May show no supported vehicle; limitation stated |
| RULE-01 | Reviewer input | Select one or more valid rules | Exact catalog entries persist |
| RULE-02 | API | Submit an unknown rule code | 422 invalid-violations error |
| META-01 | EXIF | Complete GPS EXIF | Decimal coordinates and map appear |
| META-02 | EXIF | Missing/malformed EXIF | Scan completes with unavailable metadata |
| HIST-01 | History | Complete scan then refresh | Newest row appears |
| HIST-02 | History | Open saved row | Result renderer opens stored evidence |
| HIST-03 | Privacy | Sign in as a second account | First account's row is absent |
| FAIL-01 | Resilience | Vehicle model unavailable | Plate scan continues with limited warning state |
| FAIL-02 | Resilience | Backend unavailable | Offline guidance; no false completion |
| FAIL-03 | Persistence | Supabase save fails | Processing may complete, but item does not appear in History |
| PWA-01 | Build | Production build | Manifest and service worker generated |
| PWA-02 | Offline | Disconnect after shell is loaded | Shell may load; scanning and history network work remain unavailable |
| A11Y-01 | Accessibility | Keyboard-only navigation | Visible focus and usable controls |
| A11Y-02 | Accessibility | Reduced-motion preference | Smooth scrolling and nonessential transitions are reduced |
| RESP-01 | Responsive | 320 px phone width | No horizontal overflow; controls remain usable |
| RESP-02 | Responsive | Desktop width | Centered phone shell remains at about 430 px |

## 8. How the project is logically structured

### Frontend responsibilities

- `App.tsx` is the workflow coordinator. It owns session, service health, selected image, busy state, result state, active tab, and history refresh state.
- `components/` contains focused presentation units for authentication, image upload, rule guidance, result sections, history, metadata/map, navigation, and settings.
- `services/api.ts` owns backend HTTP behavior, timeouts, bearer headers, error parsing, and backend file URL normalization.
- `services/history.ts` owns the RLS-backed history query, signed Storage URLs, and conversion of stored rows back into result objects.
- `services/supabase.ts` owns the browser client and persistent/refreshable session configuration.
- shared TypeScript types keep the frontend aligned with the structured API response.

This separation made the same result display reusable for both a new scan and a historical record. It also keeps authentication and persistence logic out of visual components.

### Backend responsibilities

- `main.py` orchestrates the request: validation, metadata, model calls, result construction, annotation, and persistence.
- `auth.py` verifies the bearer token and establishes the trust boundary.
- `config.py` centralizes thresholds, paths, upload limits, and service configuration.
- `schemas.py` defines the API contract with Pydantic.
- `services/models.py` isolates YOLO loading, supported-vehicle filtering, candidate geometry/ranking, OCR variants, and OCR candidate selection.
- `services/ph_plate.py` isolates normalization, supported formats, corrections, ambiguity handling, and confirmation rules.
- `services/exif.py` isolates metadata extraction and fails safely when metadata is missing or malformed.
- `services/parking_violations.py` contains the fixed, legally sourced reviewer catalog and performs no inference.
- `services/persistence.py` separates local diagnostics from Supabase object and row storage.
- `supabase/schema.sql` defines the owner-indexed table, RLS policy, grants, private bucket restrictions, and owner-prefixed Storage reads.

### Why the independent model design matters

The vehicle model and plate model answer different questions:

- The vehicle model asks whether one of four supported road-vehicle classes is visible.
- The plate model asks whether a plate-like region is visible.
- OCR asks what text may be in the selected region.
- The format validator asks whether that OCR output is safe to confirm under the project's selected Philippine formats.

Because these responsibilities are separate, a vehicle-model failure does not disable plate detection. A plate hit can also override a vehicle-model miss. This is deliberate failure isolation and helps avoid treating a general COCO model as the final authority on Philippine road scenes.

### Why the human rule catalog is separate

No spatial-rule or violation model participates in the request. The health response explicitly reports a violation model count of zero. The reviewer chooses from nine fixed RA 4136 Sections 46 and 52 entries, and the backend rejects codes that are not in the catalog. This keeps the stored rule traceable and prevents the UI from implying automated legal judgment.

## 9. Limitations to state openly

### Model and research limitations

1. There is no documented, consented, scene-grouped validation dataset in the repository, so no defensible precision, recall, exact-match accuracy, character error rate, or false-confirmation rate can currently be claimed.
2. The plate-detector training provenance, hyperparameters, label quality, and license need fuller documentation.
3. Thresholds are configured values, not proven universal optima. Do not tune them using the final test set.
4. Only `LLLNNNN` and `LLLNNN` layouts are confirmed. Government, diplomatic, vanity, temporary, special, and many historical layouts are outside the current scope.
5. OCR remains sensitive to blur, glare, darkness, oblique angle, low resolution, dirt, occlusion, and stylized characters.
6. Conservative correction reduces false confirmation but can reject a real plate. The system prioritizes caution over recall.
7. Detector and OCR confidence values are model signals, not calibrated probabilities of real-world correctness.
8. OCR confirmation currently assumes the recognizer normally supplies character confidence. The validator does not automatically reject a format-valid read solely because confidence is absent; this edge case should be hardened before high-stakes use.

### Vehicle and scene limitations

1. Vehicle assistance covers only COCO car, motorcycle, bus, and truck classes.
2. Jeepneys, tricycles, unusual vehicle designs, severe occlusion, small objects, and unusual viewpoints may be missed.
3. A negative vehicle result is not proof that the image contains no vehicle.
4. The app processes a still image; it does not use multiple frames, depth, or physical distance measurements.

### Legal and product limitations

1. Parking violations are not automatically detected.
2. The catalog covers nine national provisions from RA 4136 Sections 46 and 52; it does not interpret every municipal ordinance, penalty, sign schedule, or enforcement exception.
3. Four- and six-metre conditions cannot be reliably established from an ordinary single photograph; the reviewer must verify distance on site.
4. The prototype does not identify a driver, look up a registered owner, issue a citation, or make a final enforcement decision.

### Metadata limitations

1. EXIF may be missing, malformed, inaccurate, edited, or stripped.
2. GPS proves only what the file metadata states; it is not tamper-proof evidence that the vehicle was photographed at that location.
3. The embedded map needs map tiles from OpenStreetMap; processing metadata itself does not require the map to render.

### Persistence, privacy, and security limitations

1. Supabase persistence is failure-tolerant: processing can finish even if secure history save fails. The live UI says **Processing complete**, and History must be checked before saying the record was saved.
2. General persistence warnings are stored diagnostically but are not prominently displayed in the current result UI.
3. Storage upload and database insertion are not one atomic transaction. A partial failure can leave orphaned or incomplete evidence objects that need cleanup.
4. The backend also keeps local diagnostic originals, annotations, crops, and JSON. Its current `/files/...` static routes do not require authentication. Keep the prototype backend local or behind trusted access; protect or remove those routes before public deployment.
5. There is no user-facing evidence deletion or documented retention workflow.
6. History is limited to the newest 100 rows and has no pagination.
7. Historical rows reconstruct the main display but do not preserve every live-only OCR detail, such as candidate lists, correction provenance, pattern name, or bounding box.
8. The connected Supabase project's Auth settings, RLS, Storage policies, and security advisors must be rechecked before every public demonstration. An earlier project note reported leaked-password protection disabled, but current remote state was not verified by the local test suite.
9. There is no rate limiting, structured operational monitoring, or full end-to-end browser test suite.
10. Plates, photos, timestamps, and exact GPS coordinates are personal or tracking-sensitive evidence. Use consented demo data, define retention, and avoid publishing raw evidence.

### Deployment and PWA limitations

1. The service worker caches the application shell and assets, not inference requests or an offline upload queue.
2. Scanning requires the FastAPI backend. Authentication, history, and private evidence require Supabase connectivity.
3. Physical Android and iOS camera selection, safe areas, large text, weak networks, and installation behavior still require device testing.
4. CPU inference time is hardware-dependent. The frontend permits up to 180 seconds for processing; actual latency should be measured after warm-up on the target device.
5. Ultralytics licensing should be reviewed before distribution or commercial use.

## 10. Full presentation script

### Opening: 0:00-1:00

> Good day. This prototype is parkAI, a phone-first parking evidence and license-plate review application. Its purpose is to turn one parking-scene photograph into a structured, traceable record that the signed-in user can review later.
>
> I want to clarify the system boundary first. parkAI does not automatically accuse a vehicle of a parking violation. The computer-vision pipeline detects supported vehicle and plate evidence. The parking rule is selected by the human reviewer from a catalog grounded in Sections 46 and 52 of Republic Act No. 4136. That design avoids presenting a legal judgment as if it came from the model.

### Sign-in and readiness: 1:00-2:00

> I am signing in with a prepared demonstration account. The account matters because every processing request is authenticated, and every saved detection is assigned to the user verified from the access token.
>
> The status at the top begins as Checking. Ready means the dedicated plate model, the supported-vehicle model, and OCR are all loaded. Limited means the system can continue with reduced capability, and Offline means the frontend cannot reach the backend.

Point to **Ready**.

> Notice that the browser never supplies an owner ID that the server simply trusts. The backend resolves the bearer token with Supabase Auth and derives ownership from that verified user.

### Input validation: 2:00-2:30

Select the GIF.

> First I will show a simple negative test. The app accepts only JPEG or PNG images, and the maximum size is 15 megabytes. This GIF is rejected before processing. The backend repeats the validation, including MIME type, extension, file size, image decoding, and corruption checks, because client-side checks alone are not a security boundary.

### Select the main image and rule: 2:30-3:30

Select the clear image and open one rule guide.

> I will now choose a clear, consented parking-scene image. Once the image is selected, the reviewer checklist appears. For each rule, the prototype provides an illustration, identification guidance, a caution about what may not count, and the exact national-law subsection.
>
> I am selecting this rule because it is my observation for the demonstration. The selection is human input. The AI will not generate or confirm this legal conclusion.

### Run the pipeline: 3:30-5:30

Press **Scan** once.

> During processing, the app locks the image, checklist, navigation, and scan action. That prevents conflicting changes and duplicate records.
>
> Internally, the frontend sends the image, reviewer choices, and authenticated session token to FastAPI. The backend validates the request, extracts available EXIF, corrects image orientation, and converts the working image to RGB.
>
> It then runs two independent object-detection roles. The general YOLO model checks only car, motorcycle, bus, and truck for scene context. The dedicated plate model proposes plate regions. Keeping these separate means that a vehicle-model failure does not stop plate scanning, and a valid plate candidate can override a general vehicle-model miss.
>
> Plate boxes must have plausible geometry. The remaining candidates are ranked using detector confidence, plate-like shape, and visible area. The strongest crop is padded, contrast-enhanced, and evaluated through four OCR image variants.
>
> Finally, the OCR text is normalized and checked conservatively against the selected Philippine formats: three letters followed by four digits, or three letters followed by three digits. The default minimum OCR confidence is 50 percent, ambiguity is rejected, and at most two position-aware character corrections are allowed.

### Explain the result: 5:30-7:30

> The result remains evidence-oriented. The original image is shown first, followed by the plate state. In this case, Plate confirmed means the detector found a plausible region and OCR returned a supported, unambiguous result under the configured checks.
>
> Detector match and OCR confidence must not be confused. Detector match only describes how strongly the object detector matched this region. It is not proof that every character is correct. OCR confidence is a separate signal based on character recognition.
>
> Here is the rule I selected earlier. The correct wording is recorded by the reviewer, not detected by the model.
>
> The metadata section preserves capture time, camera information, dimensions, and full GPS coordinates when the source file contains them. Missing EXIF is treated as a valid unavailable state, because many screenshots and messaging applications strip this information.

### History and security: 7:30-9:00

Open History, then open the newest row.

> The newest record now appears in History. The structured result is stored in Postgres, while the original, annotated image, and plate crop are stored in a private bucket.
>
> Privacy is enforced at two layers. Database Row Level Security allows a user to select only rows whose user ID matches `auth.uid()`. Storage paths begin with the verified user's ID, and the Storage policy enforces the same first-folder ownership rule. The browser receives short-lived signed URLs instead of permanent public Supabase object URLs.
>
> This saved view reuses the same result renderer as the live scan, which reduces differences between what the user first sees and what they later reopen.

### Negative state: 9:00-10:30

Return to Scan and process the prepared blurred image.

> The second image demonstrates why the system has more than a success-or-failure answer. The detector can find a plate-like region while OCR remains unreadable, low-confidence, unsupported, or ambiguous. In that case the interface says Possible plate region and does not present the raw OCR as confirmed text.
>
> Other cautious states distinguish a supported vehicle with no plate from a scene where no supported vehicle class was detected. The latter wording is deliberate because jeepneys, tricycles, unusual views, and occluded vehicles may fall outside the configured model coverage.

### Limitations and close: 10:30-12:00

> The prototype currently has important limitations. It confirms only two selected plate layouts. It does not measure parking distances, interpret every local ordinance, identify an owner, or make an enforcement decision. OCR remains sensitive to lighting, blur, viewing angle, plate damage, and resolution.
>
> The current automated tests validate core logic, API behavior, metadata conversion, candidate ranking, rule validation, and storage paths. They do not establish real-world model accuracy. A defensible evaluation still requires a consented, scene-grouped dataset, labeled ground truth, precision and recall, exact-match accuracy, character error rate, false-confirmation rate, latency trials, and usability testing.
>
> In summary, the value of parkAI is not that it claims certainty from one image. Its value is the structured combination of authenticated ownership, cautious plate evidence, human-recorded legal context, available metadata, and private review history, with explicit states for uncertainty.

## 11. Likely panel questions and concise answers

### "How does the AI detect the parking violation?"

It does not. The reviewer selects an observed rule. The AI detects supported vehicle and plate evidence. The separation is deliberate because a still image cannot reliably prove all distances, sign coverage, exceptions, or local ordinances.

### "Why use two YOLO models?"

They have separate responsibilities. The general model supplies vehicle-scene context for four supported COCO classes; the dedicated model proposes plate regions. Separating them allows failure isolation and more accurate result wording.

### "What makes a plate confirmed?"

A geometrically plausible detector candidate must survive ranking, OCR must return a supported `LLLNNNN` or `LLLNNN` interpretation, the result must not be ambiguous, and the configured confidence/correction checks must pass.

### "Is 90% detector match equal to 90% correct plate text?"

No. Detector match is a region-detection score. OCR confidence is separate, and neither should be treated as a fully calibrated real-world probability without validation data.

### "What happens if the vehicle model fails?"

Plate scanning and OCR continue. The response records reduced vehicle availability rather than failing the whole request.

### "How is user privacy protected?"

The server verifies the bearer token and derives the owner. Postgres RLS filters rows by `auth.uid()`, the private Storage policy checks the owner prefix, and the browser uses short-lived signed URLs. For public deployment, the prototype's unauthenticated local diagnostic file routes must also be protected or removed.

### "Can it work offline?"

Only the cached interface shell may load. Inference requires FastAPI, and authentication/history/private evidence require Supabase. There is no offline processing or upload queue.

### "What accuracy did you achieve?"

The current repository does not contain a sufficient labeled, scene-grouped validation dataset, so it would be misleading to claim a real-world accuracy percentage. The correct next step is to report detection precision/recall, OCR exact match and character error rate, false confirmations, condition-specific results, and latency on a held-out dataset.

### "Why limit the plate formats?"

The validator is deliberately conservative. Supporting only documented target formats reduces false confirmation. Additional formats should be added only with authoritative rules and labeled examples.

### "What happens if saving fails?"

Image processing may still complete, and a local diagnostic record is written, but the result may not appear in private History. That is why the live screen says Processing complete rather than Saved. A production version should surface persistence status clearly and make file upload plus database insertion recoverable and consistent.

## 12. Final go/no-go checklist

Proceed with the live demonstration only when all mandatory items pass:

- [ ] Prepared account signs in without waiting for email confirmation.
- [ ] `/api/health` shows both models and OCR loaded with no unexpected warning.
- [ ] The prepared confirmed image actually produces the expected state on this laptop.
- [ ] The selected rule appears in the result.
- [ ] The new scan appears in History after refresh.
- [ ] The saved image and crop load from their signed URLs.
- [ ] The prepared possible-state image produces a non-confirmed state consistently.
- [ ] No real personal plate, face, address, credential, or precise unconsented GPS location will be displayed.
- [ ] Screenshots or a recording are available if connectivity or inference fails.
- [ ] The presenter uses "reviewer-recorded violation," "detector match," and "supported vehicle" consistently.

If the confirmed image, History persistence, or account access is unstable, do not improvise with unknown data during the presentation. Use the prepared recording, explain the verified test results, and demonstrate only the stable portions live.
