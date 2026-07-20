"""Build leakage-resistant YOLO segmentation splits from parkAI draft labels."""

from __future__ import annotations

import argparse
import csv
import json
import random
import re
import shutil
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, field
from pathlib import Path


CLASS_NAMES = ("vehicle", "no_parking_sign", "sidewalk", "pedestrian_lane")
SPLIT_RATIOS = {"train": 0.70, "val": 0.20, "test": 0.10}


@dataclass
class SceneGroup:
    name: str
    rows: list[dict[str, str]] = field(default_factory=list)
    tags: Counter[str] = field(default_factory=Counter)
    instances: Counter[int] = field(default_factory=Counter)

    @property
    def size(self) -> int:
        return len(self.rows)


def scene_group(row: dict[str, str]) -> str:
    """Collapse numbered photos from the same Wikimedia sequence."""
    value = row.get("commons_title") or Path(row["local_file"]).stem
    value = unicodedata.normalize("NFKD", value).encode("ascii", "ignore").decode()
    value = re.sub(r"^file:", "", value, flags=re.IGNORECASE)
    value = re.sub(r"\.(?:jpe?g|png)$", "", value, flags=re.IGNORECASE)
    value = re.sub(r"[_\W]+", " ", value.lower()).strip()
    tokens = value.split()
    while len(tokens) > 2 and re.fullmatch(r"\d{1,4}", tokens[-1]):
        tokens.pop()
    return "-".join(tokens) or Path(row["local_file"]).stem.lower()


def row_tags(row: dict[str, str]) -> set[str]:
    return {tag.strip() for tag in row.get("candidate_tags", "").split(";") if tag.strip()}


def load_groups(manifest_path: Path) -> list[SceneGroup]:
    groups: dict[str, SceneGroup] = {}
    with manifest_path.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            if row.get("review_status") != "accepted":
                continue
            key = scene_group(row)
            group = groups.setdefault(key, SceneGroup(key))
            group.rows.append(row)
            group.tags.update(row_tags(row))
    if not groups:
        raise ValueError("The manifest has no accepted images.")
    return list(groups.values())


def assign_groups(groups: list[SceneGroup], seed: int) -> dict[str, list[SceneGroup]]:
    """Greedily balance image and candidate-tag counts without scene leakage."""
    rng = random.Random(seed)
    shuffled = list(groups)
    rng.shuffle(shuffled)
    shuffled.sort(key=lambda group: group.size, reverse=True)

    total_images = sum(group.size for group in shuffled)
    total_tags: Counter[str] = Counter()
    total_instances: Counter[int] = Counter()
    for group in shuffled:
        total_tags.update(group.tags)
        total_instances.update(group.instances)

    assigned: dict[str, list[SceneGroup]] = {name: [] for name in SPLIT_RATIOS}
    counts = Counter({name: 0 for name in SPLIT_RATIOS})
    split_tags: dict[str, Counter[str]] = {name: Counter() for name in SPLIT_RATIOS}
    split_instances: dict[str, Counter[int]] = {name: Counter() for name in SPLIT_RATIOS}

    for group in shuffled:
        scores: dict[str, float] = {}
        for split, ratio in SPLIT_RATIOS.items():
            image_target = max(1.0, total_images * ratio)
            next_images = counts[split] + group.size
            image_error = abs(next_images - image_target) / image_target
            overflow = max(0.0, next_images - image_target) / image_target
            tag_error = 0.0
            for tag, total in total_tags.items():
                target = max(1.0, total * ratio)
                tag_error += abs(split_tags[split][tag] + group.tags[tag] - target) / target
            tag_error /= max(1, len(total_tags))
            instance_error = 0.0
            for class_id, total in total_instances.items():
                target = max(1.0, total * ratio)
                instance_error += abs(
                    split_instances[split][class_id] + group.instances[class_id] - target
                ) / target
            instance_error /= max(1, len(total_instances))
            scores[split] = image_error + (overflow * 2.5) + (tag_error * 0.25) + (instance_error * 0.65)
        selected = min(SPLIT_RATIOS, key=lambda split: (scores[split], counts[split]))
        assigned[selected].append(group)
        counts[selected] += group.size
        split_tags[selected].update(group.tags)
        split_instances[selected].update(group.instances)

    # A tiny source set can make a greedy split empty. Move the smallest train
    # scene so all three evaluation paths remain executable.
    for split in ("val", "test"):
        if not assigned[split] and len(assigned["train"]) > 1:
            moved = min(assigned["train"], key=lambda group: group.size)
            assigned["train"].remove(moved)
            assigned[split].append(moved)

    # Sparse classes still need at least one ground-truth instance in each
    # evaluation partition. Move the smallest viable train scene when needed.
    for split in ("val", "test"):
        present = sum((group.instances for group in assigned[split]), Counter())
        train_present = sum((group.instances for group in assigned["train"]), Counter())
        for class_id in range(len(CLASS_NAMES)):
            if present[class_id] or not train_present[class_id]:
                continue
            candidates = [
                group for group in assigned["train"]
                if group.instances[class_id]
                and train_present[class_id] > group.instances[class_id]
            ]
            if not candidates:
                continue
            moved = min(candidates, key=lambda group: (group.size, sum(group.instances.values())))
            assigned["train"].remove(moved)
            assigned[split].append(moved)
            present.update(moved.instances)
            train_present.subtract(moved.instances)
    return assigned


def validate_label(path: Path) -> Counter[int]:
    counts: Counter[int] = Counter()
    for line_number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        fields = line.split()
        if len(fields) < 7 or (len(fields) - 1) % 2:
            raise ValueError(f"Invalid segmentation row in {path}:{line_number}")
        class_id = int(fields[0])
        if not 0 <= class_id < len(CLASS_NAMES):
            raise ValueError(f"Unknown class {class_id} in {path}:{line_number}")
        coordinates = [float(value) for value in fields[1:]]
        if any(value < 0 or value > 1 for value in coordinates):
            raise ValueError(f"Out-of-range coordinate in {path}:{line_number}")
        counts[class_id] += 1
    return counts


def build_dataset(
    manifest: Path,
    images_dir: Path,
    labels_dir: Path,
    output_dir: Path,
    seed: int,
) -> dict:
    groups = load_groups(manifest)
    for group in groups:
        for row in group.rows:
            image_name = Path(row["local_file"]).name
            label_path = labels_dir / f"{Path(image_name).stem}.txt"
            if not label_path.is_file():
                raise FileNotFoundError(label_path)
            group.instances.update(validate_label(label_path))
    assigned = assign_groups(groups, seed)
    if output_dir.exists():
        shutil.rmtree(output_dir)

    summary: dict[str, dict] = {}
    split_rows: list[dict[str, str]] = []
    seen_groups: set[str] = set()
    for split, split_groups in assigned.items():
        image_target = output_dir / "images" / split
        label_target = output_dir / "labels" / split
        image_target.mkdir(parents=True, exist_ok=True)
        label_target.mkdir(parents=True, exist_ok=True)
        class_counts: Counter[int] = Counter()
        image_count = 0
        for group in split_groups:
            if group.name in seen_groups:
                raise AssertionError(f"Scene leakage detected for {group.name}")
            seen_groups.add(group.name)
            for row in group.rows:
                image_name = Path(row["local_file"]).name
                image_path = images_dir / image_name
                label_path = labels_dir / f"{Path(image_name).stem}.txt"
                if not image_path.is_file():
                    raise FileNotFoundError(image_path)
                if not label_path.is_file():
                    raise FileNotFoundError(label_path)
                class_counts.update(validate_label(label_path))
                shutil.copy2(image_path, image_target / image_name)
                shutil.copy2(label_path, label_target / label_path.name)
                image_count += 1
                split_rows.append({
                    "split": split,
                    "scene_group": group.name,
                    "local_file": image_name,
                    "candidate_tags": row.get("candidate_tags", ""),
                    "source_page": row.get("source_page", ""),
                })
        summary[split] = {
            "images": image_count,
            "scene_groups": len(split_groups),
            "instances": {CLASS_NAMES[index]: class_counts[index] for index in range(len(CLASS_NAMES))},
        }

    if sum(item["images"] for item in summary.values()) != sum(group.size for group in groups):
        raise AssertionError("Not every accepted image was assigned exactly once.")

    yaml_lines = [
        f"path: {output_dir.resolve().as_posix()}",
        "train: images/train",
        "val: images/val",
        "test: images/test",
        "names:",
        *[f"  {index}: {name}" for index, name in enumerate(CLASS_NAMES)],
        "",
    ]
    (output_dir / "data.yaml").write_text("\n".join(yaml_lines), encoding="utf-8")
    with (output_dir / "split_manifest.csv").open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=split_rows[0].keys())
        writer.writeheader()
        writer.writerows(split_rows)
    report = {
        "seed": seed,
        "ratios": SPLIT_RATIOS,
        "classes": list(CLASS_NAMES),
        "splits": summary,
    }
    (output_dir / "split_report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--images-dir", type=Path, required=True)
    parser.add_argument("--labels-dir", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--seed", type=int, default=42)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    report = build_dataset(args.manifest, args.images_dir, args.labels_dir, args.output_dir, args.seed)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
