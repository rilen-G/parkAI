# Models

`license_plate.pt` is the only project-trained detector used by parkAI. It detects license-plate regions in uploaded parking-scene photos; the crop is then passed to the configured OCR recognizer.

The app intentionally does not infer parking violations. A human reviewer records applicable Philippine parking rules in the app before the scan is saved.
