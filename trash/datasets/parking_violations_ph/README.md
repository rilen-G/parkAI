# Philippine parking-violation photo candidates

This directory contains real Philippine street and parking photographs sourced
from Wikimedia Commons for an educational computer-vision project.

## Important: review before annotation

The values in `sources.csv` are **candidate tags**, not ground-truth labels.
Wikimedia categories identify useful scenes, but they do not prove that a
vehicle commits a violation. Open every photo and mark it accepted or rejected
in the `review_status` column before annotation.

Suggested annotation objects:

- `vehicle`
- `no_parking_sign`
- `sidewalk`
- `pedestrian_lane`

The project intentionally does not include a `vehicle_over_parking_line`
violation. Marked parking bays are not common enough in the intended Philippine
deployment setting to justify that rule. Parking-lot photos remain useful as
normal-parking negatives and general vehicle context.

Keep a scene even when no violation is present. These negative examples teach
the model not to flag every vehicle near a sidewalk, sign, or crossing.

## Rebuild or expand the photo set

From the repository root:

```powershell
python dataset_tools/fetch_ph_parking_photos.py --max-images 200
```

The downloader stores images at a maximum width of 1600 pixels and records the
creator, license, attribution page, source category, and original file URL in
`sources.csv`. Check the license in the manifest before redistributing images.

## Splitting the annotated dataset

Split by source scene or photo sequence, not randomly by individual image.
Near-duplicate photographs from the same street must remain in one of train,
validation, or test. A reasonable starting split is 70% / 20% / 10%.

Do not train directly on `raw/images`. First place reviewed images and their
annotations into your annotation tool's export structure.

For the Grounded SAM 2 YOLO-segmentation export, run:

```powershell
python dataset_tools/prepare_yolo_seg_dataset.py `
  --manifest datasets/parking_violations_ph/sources.csv `
  --images-dir PATH_TO_IMAGES `
  --labels-dir PATH_TO_LABELS `
  --output-dir PATH_TO_YOLO_DATASET
```

The command validates every polygon, groups numbered Wikimedia photo
sequences, balances actual class instances, writes `data.yaml`, and produces
`split_manifest.csv` plus `split_report.json`. A split is not acceptable if an
evaluation partition has no examples of one of the four component classes.
