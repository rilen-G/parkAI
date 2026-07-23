# Models

`license_plate.pt` is the only project-trained detector used by parkAI. It proposes license-plate regions in uploaded parking-scene photos. The backend rejects candidates outside the configured aspect-ratio bounds, ranks plausible regions using detector confidence, plate-like shape, and visible area, and passes the strongest crop to OCR.

Detector confidence is not end-to-end plate certainty. A candidate is only **confirmed** when OCR returns a supported, unambiguous Philippine plate. Detector-only matches remain **possible**.

## False-positive hardening

Runtime geometry and OCR validation reduce obvious mistakes, but model-level false positives must be addressed in a later trained release. The next training set should include labeled hard negatives such as:

- no-parking and parking signs;
- road signs and storefront text;
- windows, banners, and other rectangular objects;
- parking scenes containing no visible plate.

Evaluate the replacement model on a scene-level validation split containing both plates and no-plate images. Select `PLATE_CONFIDENCE_THRESHOLD` from the resulting precision/recall curve and retain the hard-negative set as a regression suite. Do not retrain from screenshots of the interface; use the original source photos and verified labels.

The app intentionally does not infer parking violations. A human reviewer records applicable Philippine parking rules in the app before the scan is saved.
