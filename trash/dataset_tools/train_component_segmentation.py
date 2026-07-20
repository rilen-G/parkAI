"""Train and evaluate the parkAI component segmentation model with Ultralytics."""

from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path


def number(value):
    try:
        return float(value)
    except (TypeError, ValueError):
        return str(value)


def train(args: argparse.Namespace) -> dict:
    from ultralytics import YOLO

    data_yaml = args.data.resolve()
    if not data_yaml.is_file():
        raise FileNotFoundError(data_yaml)
    model = YOLO(args.base_model)
    model.train(
        data=str(data_yaml),
        epochs=args.epochs,
        imgsz=args.image_size,
        batch=args.batch,
        patience=args.patience,
        device=args.device,
        workers=args.workers,
        project=str(args.project.resolve()),
        name=args.run_name,
        exist_ok=True,
        seed=args.seed,
        deterministic=True,
        cache=False,
        plots=True,
        verbose=True,
    )
    best_path = Path(model.trainer.best)
    if not best_path.is_file():
        raise FileNotFoundError(f"Training did not produce best.pt at {best_path}")

    best_model = YOLO(str(best_path))
    metrics = best_model.val(
        data=str(data_yaml),
        split="test",
        imgsz=args.image_size,
        batch=args.batch,
        device=args.device,
        plots=True,
    )
    args.export.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(best_path, args.export)
    summary = {
        "base_model": args.base_model,
        "best_model": str(best_path),
        "exported_model": str(args.export.resolve()),
        "epochs_requested": args.epochs,
        "image_size": args.image_size,
        "seed": args.seed,
        "test_metrics": {key: number(value) for key, value in metrics.results_dict.items()},
    }
    summary_path = args.export.with_suffix(".metrics.json")
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True, help="YOLO data.yaml")
    parser.add_argument("--base-model", default="yolo11n-seg.pt")
    parser.add_argument("--epochs", type=int, default=40)
    parser.add_argument("--image-size", type=int, default=640)
    parser.add_argument("--batch", type=int, default=8)
    parser.add_argument("--patience", type=int, default=10)
    parser.add_argument("--device", default="0")
    parser.add_argument("--workers", type=int, default=2)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--project", type=Path, default=Path("runs/segment"))
    parser.add_argument("--run-name", default="parkai_components")
    parser.add_argument("--export", type=Path, required=True)
    return parser.parse_args()


def main() -> None:
    summary = train(parse_args())
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
