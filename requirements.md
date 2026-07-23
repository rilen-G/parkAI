# parkAI implementation requirements

## 1. Objective

Build a phone-first PWA where every person has an account, can scan a license-plate image, and can return to their own private scan history. The visual experience must remain primarily mobile even on desktop.

## 2. Required stack

### Frontend

- React 18 and TypeScript
- Vite and `vite-plugin-pwa`
- Supabase JavaScript client for email/password Auth, RLS-backed history reads, and signed Storage URLs
- Lucide icons
- Leaflet and React Leaflet for complete GPS coordinates
- Bundled Fredoka and Nunito fonts through `@fontsource`

### Backend

- FastAPI and Pydantic
- Pillow for validation, EXIF, crop, and annotation work
- Ultralytics for YOLO inference
- Fast Plate OCR with ONNX Runtime for plate text
- Supabase Python client for access-token verification and server-side persistence

### Data

- Supabase Auth for accounts
- Postgres `public.detections` for structured scan history
- Private Supabase Storage bucket for originals, annotations, and crops
- Local JSON and image files for processing fallback and troubleshooting

## 3. Account requirements

- The unauthenticated app must show sign-in and create-account modes.
- Sign-up requires a display name, valid email, and password of at least eight characters.
- The UI must explain that email confirmation may be required.
- Sessions must persist and refresh through the Supabase client.
- The Settings view must show the current identity and support sign out.
- User metadata may be used for display only, never authorization.

## 4. Authorization requirements

- `POST /api/process-image` requires `Authorization: Bearer <access-token>`.
- The backend must resolve the token with Supabase Auth and derive the owner ID from the verified user.
- The client must never submit an owner ID as trusted input.
- Invalid or missing sessions return a safe 401 response.
- The Supabase service-role key stays server-side and is never exposed through Vite.

## 5. Scan requirements

- Accept JPEG/JPG and PNG only.
- Reject empty, corrupt, mismatched, or oversized images.
- Maximum upload size is 15 MB by default.
- Apply EXIF orientation before inference.
- Preserve capture time, camera data, dimensions, and complete GPS coordinates when present.
- Run the supplied `models/license_plate.pt` detector once per request.
- Run `models/yolo26n.pt` independently and restrict its COCO output to car, motorcycle, bus, and truck.
- Vehicle-model failure must not disable plate detection or OCR.
- Reject detector boxes outside configurable plate aspect-ratio bounds.
- Rank plausible plate candidates using detector confidence, plate-like shape, and visible area, crop the strongest candidate with bounded padding, and run OCR.
- Confirm only configured Philippine plate layouts (`LLLNNNN` and `LLLNNN` by default) after confidence checks and conservative position-aware corrections.
- Normalize recognized text to uppercase alphanumeric characters.
- Return `confirmed`, `possible`, or `none` detection state plus confidence, crop, annotations, warnings, and processing time.
- A valid image with no detected plate is a completed scan, not an API failure. Distinguish a detected supported vehicle without a plate from a scene with no supported vehicle detection.

## 6. History requirements

- Every saved row must have a non-null `user_id` referencing `auth.users(id)` with cascade deletion.
- Evidence object names must begin with `<user-id>/<record-id>/`.
- History is ordered newest first and limited to a practical initial page.
- Each row shows a thumbnail, processing date, and plate text when readable.
- Selecting a row reopens the full result view.
- The empty state must route back to Scan.
- Stored images must be loaded with short-lived signed URLs from a private bucket.

## 7. Database security requirements

- Enable RLS on every exposed application table.
- Revoke application-table access from `anon`.
- Grant `authenticated` only the operations required by the UI.
- The detection SELECT policy must use `(select auth.uid()) = user_id`.
- Index `(user_id, processed_at desc)` for owner history lookup.
- The Storage SELECT policy must require both the configured bucket and a first folder segment equal to `auth.uid()`.
- Public and signed-in roles must not execute unrelated `SECURITY DEFINER` helpers.

## 8. Mobile interface requirements

- Keep the app at a maximum width of 430 px, including on desktop.
- Use an edge-to-edge shell below 480 px.
- Provide persistent `Scan`, `History`, and `Settings` bottom navigation inspired by the supplied phone screenshot.
- Respect device safe areas.
- Use at least 44 × 44 px touch targets.
- Use Fredoka for characterful headings and Nunito for body and control text.
- Use the focus-corner scanner motif as the single signature visual.
- Support visible keyboard focus and reduced motion.

## 9. Result requirements

- Show the original parking photo as the primary evidence image.
- Show recognized plate text, raw OCR when present, detector-match confidence, and OCR confidence.
- Present detector-only matches as `Possible plate region`; only supported, unambiguous OCR may show `Plate confirmed`.
- Explain both the vehicle-without-plate and no-supported-vehicle states with concrete retry instructions.
- Keep EXIF and map details progressively disclosed.
- Retain processing and persistence warnings in saved diagnostic data without showing a general review-note notification in the result UI.
- Reuse the same detail renderer for live and historical scans.

## 10. Vehicle scene-check requirements

- Keep `models/license_plate.pt` as the dedicated supplied plate model.
- Load the pretrained `models/yolo26n.pt` separately from the plate detector.
- Return vehicle availability, status, strongest confidence, and supporting detections.
- Persist vehicle results so live and historical result rendering agree.
- Use `No supported vehicle detected`, because the COCO classes do not cover every Philippine vehicle type.
- A plate detection takes precedence over a negative vehicle result.
- Do not infer parking violations. The human reviewer remains the source of recorded violation choices.

## 11. API requirements

### `GET /api/health`

Return service state, plate-model availability, vehicle-model availability, OCR availability, Supabase state, optional model count, and warnings. The health endpoint remains public so the client can show service readiness.

### `POST /api/process-image`

Require a verified session and a multipart `image` field. Return the structured detection result and safe, actionable errors.

## 12. PWA requirements

- Installable manifest and app icon
- Standalone display mode
- Cached application shell and bundled font assets
- No claim of offline inference or offline upload queue
- Backend connectivity remains required for processing

## 13. Testing requirements

- OCR normalization and candidate selection
- GPS conversion and malformed/missing EXIF
- Health endpoint
- Missing and unsupported upload handling under an authenticated dependency override
- Vehicle-model filtering and failure-tolerant empty state
- Spatial parking-rule positive and negative cases
- Scene-group split integrity and class coverage
- Local JSON persistence
- Frontend TypeScript type check
- Production frontend build
- Supabase schema, RLS, advisor, and empty-data verification after migration

## 14. Completion criteria

- The connected database begins with no legacy detection rows, evidence objects, or users.
- A person can create an account or sign in.
- An authenticated scan is assigned to the verified user and saved below an owner-prefixed storage path.
- Another account cannot query the row or sign its evidence paths.
- History can reopen the full result.
- The interface remains phone-sized on desktop and edge-to-edge on a phone.
- Documentation matches the implemented account, history, typography, and security architecture.
