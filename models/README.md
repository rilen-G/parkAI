# Models

parkAI loads two independent detectors:

- `license_plate.pt` is the project-trained plate detector. The backend rejects candidates outside configured aspect-ratio bounds, ranks plausible regions using confidence, plate-like shape, and visible area, and passes the strongest crop to OCR.
- `yolo26n.pt` is the official Ultralytics YOLO26n COCO detector. In parkAI it is restricted to class IDs 2, 3, 5, and 7: car, motorcycle, bus, and truck.

The vehicle detector distinguishes a supported vehicle with no detected plate from a scene where no supported vehicle is found. It does not prove that a scene contains no vehicle and does not infer parking violations. A missing or failed vehicle model never disables the plate pipeline.

Detector confidence is not end-to-end plate certainty. A plate candidate is only **confirmed** when OCR returns a supported, unambiguous Philippine plate. Detector-only matches remain **possible**.

## False-positive hardening

Runtime geometry and OCR validation reduce obvious mistakes, but model-level false positives must be addressed in a later trained release. The next training set should include labeled hard negatives such as:

- no-parking and parking signs;
- road signs and storefront text;
- windows, banners, and other rectangular objects;
- parking scenes containing no visible plate.

Evaluate the replacement model on a scene-level validation split containing both plates and no-plate images. Select `PLATE_CONFIDENCE_THRESHOLD` from the resulting precision/recall curve and retain the hard-negative set as a regression suite. Do not retrain from screenshots of the interface; use the original source photos and verified labels.

The checked-in `yolo26n.pt` is sourced from the [Ultralytics v8.4.0 assets release](https://github.com/ultralytics/assets/releases/tag/v8.4.0). Review the [Ultralytics licensing options](https://www.ultralytics.com/license) before distribution or commercial deployment.

The app intentionally does not infer parking violations. A human reviewer records applicable Philippine parking rules in the app before the scan is saved.
