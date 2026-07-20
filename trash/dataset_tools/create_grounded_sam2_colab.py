"""Build the parkAI Grounded SAM 2 Colab notebook and accepted-image bundle."""

from __future__ import annotations

import csv
import json
import zipfile
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
DATASET = ROOT / "datasets" / "parking_violations_ph"
NOTEBOOK = DATASET / "parkai_grounded_sam2_colab.ipynb"
BUNDLE = DATASET / "parking_violations_ph_colab.zip"
SPLIT_SCRIPT = ROOT / "dataset_tools" / "prepare_yolo_seg_dataset.py"
TRAIN_SCRIPT = ROOT / "dataset_tools" / "train_component_segmentation.py"


def markdown(source: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": source.splitlines(keepends=True)}


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.splitlines(keepends=True),
    }


def build_notebook() -> None:
    cells = [
        markdown(
            """# parkAI Philippine parking-scene auto-annotation\n
This notebook uses **Grounding DINO** to find target objects from text and
**SAM 2.1** to create segmentation masks. It exports COCO JSON, YOLO
segmentation labels, and review overlays for these scene components:

1. `vehicle`
2. `no_parking_sign`
3. `sidewalk`
4. `pedestrian_lane`

The three final violations are inferred later from spatial relationships. Auto
labels are drafts: inspect the overlays before training. Use a **GPU runtime**
(`Runtime` → `Change runtime type` → `T4 GPU`).
"""
        ),
        code(
            """# Install model and export dependencies.
%pip install -q -U "transformers>=4.57,<6" accelerate opencv-python-headless pycocotools
"""
        ),
        code(
            """# Upload parking_violations_ph_colab.zip when prompted.
from google.colab import files
from pathlib import Path
import zipfile

uploaded = files.upload()
zip_name = next((name for name in uploaded if name.endswith('.zip')), None)
assert zip_name, "Upload parking_violations_ph_colab.zip"

WORK = Path('/content/parkai_dataset')
WORK.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(zip_name) as archive:
    archive.extractall(WORK)
print('Extracted to', WORK)
"""
        ),
        code(
            """# Configuration: tiny checkpoints fit comfortably on a free Colab T4.
import csv, json, math, os, shutil
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np
import torch
from PIL import Image, ImageDraw
from torchvision.ops import nms
from transformers import (
    AutoModelForZeroShotObjectDetection,
    AutoProcessor,
    Sam2Model,
    Sam2Processor,
)

DINO_MODEL = 'IDEA-Research/grounding-dino-tiny'
SAM2_MODEL = 'facebook/sam2.1-hiera-tiny'
BOX_THRESHOLD = 0.24
TEXT_THRESHOLD = 0.20
NMS_THRESHOLD = 0.55
MAX_DETECTIONS_PER_IMAGE = 40
MAX_IMAGES = None  # Set to 5 for a quick smoke test.

PROMPT_TO_CLASS = {
    'car': 'vehicle',
    'van': 'vehicle',
    'truck': 'vehicle',
    'bus': 'vehicle',
    'motorcycle': 'vehicle',
    'motorized tricycle': 'vehicle',
    'jeepney': 'vehicle',
    'no parking sign': 'no_parking_sign',
    'sidewalk': 'sidewalk',
    'pedestrian crossing': 'pedestrian_lane',
    'zebra crossing': 'pedestrian_lane',
}
CLASS_NAMES = ['vehicle', 'no_parking_sign', 'sidewalk', 'pedestrian_lane']
CLASS_TO_ID = {name: index for index, name in enumerate(CLASS_NAMES)}

IMAGE_DIR = WORK / 'images'
MANIFEST = WORK / 'sources.csv'
OUT = Path('/content/parkai_grounded_sam2_output')
LABEL_DIR = OUT / 'labels'
OVERLAY_DIR = OUT / 'overlays'
LABEL_DIR.mkdir(parents=True, exist_ok=True)
OVERLAY_DIR.mkdir(parents=True, exist_ok=True)

with MANIFEST.open(encoding='utf-8-sig', newline='') as handle:
    manifest = [row for row in csv.DictReader(handle) if row['review_status'] == 'accepted']
if MAX_IMAGES:
    manifest = manifest[:MAX_IMAGES]
print(f'{len(manifest)} visually accepted images queued')
print('device:', 'cuda' if torch.cuda.is_available() else 'cpu')
"""
        ),
        code(
            """# Load Grounding DINO and SAM 2.1.
device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
# Grounding DINO's deformable-attention grid sampling is not FP16-safe in
# Transformers on a Colab T4. Keep DINO in FP32 and use FP16 only for SAM 2.
dino_dtype = torch.float32
sam_dtype = torch.float16 if device.type == 'cuda' else torch.float32

dino_processor = AutoProcessor.from_pretrained(DINO_MODEL)
dino_model = AutoModelForZeroShotObjectDetection.from_pretrained(
    DINO_MODEL, torch_dtype=dino_dtype
).to(device).eval()

sam_processor = Sam2Processor.from_pretrained(SAM2_MODEL)
sam_model = Sam2Model.from_pretrained(SAM2_MODEL, torch_dtype=sam_dtype).to(device).eval()
print('Models loaded')
"""
        ),
        code(
            """# Detection, segmentation, deduplication, and export helpers.
def canonical_label(label):
    value = str(label).lower().strip().rstrip('.')
    return PROMPT_TO_CLASS.get(value)


def grounded_boxes(image):
    prompts = [list(PROMPT_TO_CLASS)]
    inputs = dino_processor(images=image, text=prompts, return_tensors='pt').to(device)
    inputs['pixel_values'] = inputs['pixel_values'].to(dtype=dino_dtype)
    with torch.inference_mode():
        outputs = dino_model(**inputs)
    result = dino_processor.post_process_grounded_object_detection(
        outputs,
        inputs.input_ids,
        threshold=BOX_THRESHOLD,
        text_threshold=TEXT_THRESHOLD,
        target_sizes=[image.size[::-1]],
    )[0]
    raw_labels = result.get('text_labels', result.get('labels', []))
    grouped = defaultdict(list)
    for box, score, raw_label in zip(result['boxes'].cpu(), result['scores'].cpu(), raw_labels):
        label = canonical_label(raw_label)
        if label:
            grouped[label].append((box, float(score)))

    kept = []
    for label, items in grouped.items():
        boxes = torch.stack([item[0] for item in items])
        scores = torch.tensor([item[1] for item in items])
        for index in nms(boxes, scores, NMS_THRESHOLD).tolist():
            kept.append((boxes[index], float(scores[index]), label))
    return sorted(kept, key=lambda item: item[1], reverse=True)[:MAX_DETECTIONS_PER_IMAGE]


def sam_masks(image, detections):
    if not detections:
        return []
    input_boxes = [[item[0].tolist() for item in detections]]
    inputs = sam_processor(images=image, input_boxes=input_boxes, return_tensors='pt').to(device)
    inputs['pixel_values'] = inputs['pixel_values'].to(dtype=sam_dtype)
    with torch.inference_mode():
        outputs = sam_model(**inputs, multimask_output=False)
    masks = sam_processor.post_process_masks(outputs.pred_masks.cpu(), inputs['original_sizes'])[0]
    if masks.ndim == 4:
        masks = masks[:, 0]
    return [(mask.numpy() > 0) for mask in masks]


def mask_polygon(mask):
    binary = mask.astype(np.uint8)
    contours, _ = cv2.findContours(binary, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not contours:
        return None
    contour = max(contours, key=cv2.contourArea)
    if cv2.contourArea(contour) < 20:
        return None
    epsilon = max(1.0, 0.002 * cv2.arcLength(contour, True))
    contour = cv2.approxPolyDP(contour, epsilon, True).reshape(-1, 2)
    return contour if len(contour) >= 3 else None


COLORS = {
    'vehicle': (31, 119, 180),
    'no_parking_sign': (214, 39, 40),
    'sidewalk': (44, 160, 44),
    'pedestrian_lane': (148, 103, 189),
}


def draw_overlay(image, records):
    base = np.array(image).copy()
    overlay = base.copy()
    for record in records:
        mask = record['mask']
        color = COLORS[record['class_name']]
        overlay[mask] = color
    blended = cv2.addWeighted(base, 0.68, overlay, 0.32, 0)
    result = Image.fromarray(blended)
    draw = ImageDraw.Draw(result)
    for record in records:
        x1, y1, x2, y2 = record['bbox']
        color = COLORS[record['class_name']]
        draw.rectangle((x1, y1, x2, y2), outline=color, width=4)
        draw.text((x1 + 3, max(2, y1 - 14)), f"{record['class_name']} {record['score']:.2f}", fill=color)
    return result
"""
        ),
        code(
            """# Run auto-annotation and export COCO + YOLO segmentation data.
coco = {
    'info': {'description': 'parkAI Philippine scene components; Grounded SAM 2 draft labels'},
    'licenses': [],
    'categories': [{'id': i + 1, 'name': name} for i, name in enumerate(CLASS_NAMES)],
    'images': [],
    'annotations': [],
}
annotation_id = 1
summary = defaultdict(int)

for image_id, row in enumerate(manifest, start=1):
    image_path = IMAGE_DIR / Path(row['local_file']).name
    image = Image.open(image_path).convert('RGB')
    width, height = image.size
    detections = grounded_boxes(image)
    masks = sam_masks(image, detections)
    records = []
    yolo_lines = []

    for detection, mask in zip(detections, masks):
        box, score, class_name = detection
        polygon = mask_polygon(mask)
        if polygon is None:
            continue
        x1, y1, x2, y2 = [float(value) for value in box.tolist()]
        flat_polygon = polygon.astype(float).reshape(-1).tolist()
        normalized = []
        for x, y in polygon:
            normalized.extend((float(x) / width, float(y) / height))
        yolo_lines.append(
            str(CLASS_TO_ID[class_name]) + ' ' + ' '.join(f'{value:.6f}' for value in normalized)
        )
        area = float(mask.sum())
        coco['annotations'].append({
            'id': annotation_id,
            'image_id': image_id,
            'category_id': CLASS_TO_ID[class_name] + 1,
            'bbox': [x1, y1, x2 - x1, y2 - y1],
            'area': area,
            'segmentation': [flat_polygon],
            'iscrowd': 0,
            'score': score,
        })
        annotation_id += 1
        summary[class_name] += 1
        records.append({
            'class_name': class_name,
            'score': score,
            'bbox': (x1, y1, x2, y2),
            'mask': mask,
        })

    coco['images'].append({
        'id': image_id,
        'file_name': image_path.name,
        'width': width,
        'height': height,
        'source_page': row['source_page'],
        'license': row['license'],
    })
    (LABEL_DIR / f'{image_path.stem}.txt').write_text('\\n'.join(yolo_lines), encoding='utf-8')
    draw_overlay(image, records).save(OVERLAY_DIR / image_path.name, quality=90)
    print(f'[{image_id:03d}/{len(manifest):03d}] {image_path.name}: {len(records)} masks')

(OUT / 'coco_instances.json').write_text(json.dumps(coco, indent=2), encoding='utf-8')
(OUT / 'classes.txt').write_text('\\n'.join(CLASS_NAMES) + '\\n', encoding='utf-8')
shutil.copy2(MANIFEST, OUT / 'sources.csv')
print('Annotation totals:', dict(summary))
print('Output:', OUT)
"""
        ),
        code(
            """# Preview a sample of overlays before accepting the auto-labels.
import matplotlib.pyplot as plt

samples = sorted(OVERLAY_DIR.glob('*'))[:12]
fig, axes = plt.subplots(3, 4, figsize=(18, 12))
for axis, path in zip(axes.flat, samples):
    axis.imshow(Image.open(path))
    axis.set_title(path.name[:35], fontsize=8)
    axis.axis('off')
for axis in axes.flat[len(samples):]:
    axis.axis('off')
plt.tight_layout()
"""
        ),
        code(
            """# Verify, package, and download all draft labels and overlays.
import zipfile
from google.colab import files

archive = shutil.make_archive('/content/parkai_grounded_sam2_output', 'zip', OUT)
with zipfile.ZipFile(archive) as zipped:
    archive_names = zipped.namelist()

coco_check = json.loads((OUT / 'coco_instances.json').read_text(encoding='utf-8'))
print('COCO images:', len(coco_check['images']))
print('COCO annotations:', len(coco_check['annotations']))
print('YOLO labels:', sum(name.startswith('labels/') and name.endswith('.txt') for name in archive_names))
print('Overlays:', sum(name.startswith('overlays/') and not name.endswith('/') for name in archive_names))
print('Archive files:', len([name for name in archive_names if not name.endswith('/')]))
print('Starting native Colab download:', archive)
files.download(archive)
"""
        ),
        markdown(
            """## Prepare and train the component segmenter

Review the overlays and correct obvious mask errors before treating the model
metrics as final. The next cells keep each photo sequence in one split, verify
all polygons, train YOLO11n-seg, evaluate the held-out test set, and save the
dataset, model, metrics, and training plots to **My Drive**.
"""
        ),
        code(
            """# Mount Google Drive for durable training artifacts.
from google.colab import drive
drive.mount('/content/drive')
"""
        ),
        code(
            """# Build leakage-resistant 70/20/10 train/validation/test splits.
%run /content/parkai_dataset/tools/prepare_yolo_seg_dataset.py --manifest /content/parkai_dataset/sources.csv --images-dir /content/parkai_dataset/images --labels-dir /content/parkai_grounded_sam2_output/labels --output-dir /content/parkai_yolo_dataset --seed 42

dataset_archive = shutil.make_archive('/content/parkai_yolo_dataset', 'zip', '/content/parkai_yolo_dataset')
shutil.copy2(dataset_archive, '/content/drive/MyDrive/parkai_yolo_dataset.zip')
print('Dataset archive copied to MyDrive')
"""
        ),
        code(
            """# Train a small segmentation model and evaluate the held-out test set.
%pip -q install "ultralytics>=8.3,<9"
%run /content/parkai_dataset/tools/train_component_segmentation.py --data /content/parkai_yolo_dataset/data.yaml --epochs 40 --image-size 640 --batch 8 --patience 10 --device 0 --project /content/parkai_training --run-name component_seg_v1 --export /content/drive/MyDrive/parkai_component_seg.pt

training_archive = shutil.make_archive('/content/parkai_component_training', 'zip', '/content/parkai_training/component_seg_v1')
shutil.copy2(training_archive, '/content/drive/MyDrive/parkai_component_training.zip')
print('Training artifacts copied to MyDrive')
"""
        ),
    ]

    notebook = {
        "cells": cells,
        "metadata": {
            "accelerator": "GPU",
            "colab": {"gpuType": "T4", "provenance": []},
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 0,
    }
    NOTEBOOK.write_text(json.dumps(notebook, indent=2), encoding="utf-8")


def build_bundle() -> int:
    with (DATASET / "sources.csv").open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    accepted = [row for row in rows if row["review_status"] == "accepted"]
    with zipfile.ZipFile(BUNDLE, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        archive.write(DATASET / "sources.csv", "sources.csv")
        archive.write(SPLIT_SCRIPT, "tools/prepare_yolo_seg_dataset.py")
        archive.write(TRAIN_SCRIPT, "tools/train_component_segmentation.py")
        for row in accepted:
            source = DATASET / row["local_file"]
            archive.write(source, f"images/{source.name}")
    return len(accepted)


if __name__ == "__main__":
    build_notebook()
    count = build_bundle()
    print(f"Created {NOTEBOOK}")
    print(f"Created {BUNDLE} with {count} accepted images")
