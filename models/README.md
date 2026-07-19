# Models

`license_plate.pt` is the dedicated plate detector.

`parkai_component_seg.pt` is the dedicated parking-scene segmenter trained on
`vehicle`, `no_parking_sign`, `sidewalk`, and `pedestrian_lane`. The backend
uses its masks with the spatial rules in
`backend/app/services/violation_rules.py`. Never add placeholder weights.

The included checkpoint is a course-project prototype, not an enforcement
model. On the 13-image held-out test split its overall mask precision was
0.279, recall was 0.189, mAP50 was 0.198, and mAP50-95 was 0.113. The test
split contained only one pedestrian-lane instance and that class scored zero,
so pedestrian-lane findings are especially uncertain. See
`parkai_component_seg.metrics.json` for the exported evaluation summary and
keep every finding review-required.
