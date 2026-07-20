"""Transparent spatial rules that turn component masks into draft violations."""

from __future__ import annotations

from dataclasses import dataclass
from math import hypot
from typing import Any

from ..schemas import Box, Detection, ViolationFinding


@dataclass
class ComponentObservation:
    detection: Detection
    mask: Any | None = None


def _canonical(name: str) -> str:
    return name.lower().strip().replace("-", "_").replace(" ", "_")


def _area(box: Box) -> float:
    return float(max(0, box.x2 - box.x1) * max(0, box.y2 - box.y1))


def _box_overlap_over_vehicle(vehicle: Box, context: Box) -> float:
    width = max(0, min(vehicle.x2, context.x2) - max(vehicle.x1, context.x1))
    height = max(0, min(vehicle.y2, context.y2) - max(vehicle.y1, context.y1))
    return (width * height) / max(1.0, _area(vehicle))


def _mask_overlap_over_vehicle(vehicle: ComponentObservation, context: ComponentObservation) -> float:
    if vehicle.mask is None or context.mask is None:
        return _box_overlap_over_vehicle(vehicle.detection.bounding_box, context.detection.bounding_box)
    try:
        import numpy as np

        vehicle_mask = np.asarray(vehicle.mask, dtype=bool)
        context_mask = np.asarray(context.mask, dtype=bool)
        if vehicle_mask.shape != context_mask.shape or vehicle_mask.size == 0:
            return _box_overlap_over_vehicle(vehicle.detection.bounding_box, context.detection.bounding_box)
        return float(np.logical_and(vehicle_mask, context_mask).sum()) / max(1.0, float(vehicle_mask.sum()))
    except (TypeError, ValueError):
        return _box_overlap_over_vehicle(vehicle.detection.bounding_box, context.detection.bounding_box)


def _normalized_box_gap(first: Detection, second: Detection) -> float:
    a, b = first.bounding_box, second.bounding_box
    dx = max(a.x1 - b.x2, b.x1 - a.x2, 0)
    dy = max(a.y1 - b.y2, b.y1 - a.y2, 0)
    diagonal = hypot(max(first.image_width, 1), max(first.image_height, 1))
    return hypot(dx, dy) / diagonal


def _normalized_center_distance(first: Detection, second: Detection) -> float:
    a, b = first.bounding_box, second.bounding_box
    ax, ay = (a.x1 + a.x2) / 2, (a.y1 + a.y2) / 2
    bx, by = (b.x1 + b.x2) / 2, (b.y1 + b.y2) / 2
    diagonal = hypot(max(first.image_width, 1), max(first.image_height, 1))
    return hypot(ax - bx, ay - by) / diagonal


def _confidence(vehicle: Detection, evidence: Detection, spatial_strength: float) -> float:
    model_strength = min(vehicle.confidence, evidence.confidence)
    return round(max(0.0, min(1.0, model_strength * (0.55 + 0.45 * spatial_strength))), 4)


def infer_violations(
    observations: list[ComponentObservation],
    *,
    sidewalk_overlap_threshold: float = 0.12,
    pedestrian_lane_distance_threshold: float = 0.08,
    no_parking_sign_distance_threshold: float = 0.35,
) -> list[ViolationFinding]:
    """Infer one best finding of each type per vehicle from model evidence.

    These rules intentionally describe *spatial evidence*. A single still image
    cannot prove that a vehicle is stationary, so every result remains a draft
    finding for human review.
    """
    by_class: dict[str, list[ComponentObservation]] = {}
    for observation in observations:
        by_class.setdefault(_canonical(observation.detection.class_name), []).append(observation)

    vehicles = by_class.get("vehicle", [])
    sidewalks = by_class.get("sidewalk", [])
    signs = by_class.get("no_parking_sign", [])
    lanes = by_class.get("pedestrian_lane", [])
    findings: list[ViolationFinding] = []

    for vehicle in vehicles:
        if sidewalks:
            evidence, overlap = max(
                ((item, _mask_overlap_over_vehicle(vehicle, item)) for item in sidewalks),
                key=lambda pair: pair[1],
            )
            if overlap >= sidewalk_overlap_threshold:
                strength = min(1.0, overlap / max(sidewalk_overlap_threshold, 1e-6))
                findings.append(ViolationFinding(
                    violation_type="sidewalk_parking",
                    label="Vehicle parked on a sidewalk",
                    confidence=_confidence(vehicle.detection, evidence.detection, strength),
                    spatial_score=round(overlap, 4),
                    vehicle=vehicle.detection,
                    evidence=evidence.detection,
                    reason=f"{overlap:.0%} of the vehicle mask overlaps the detected sidewalk.",
                ))

        if lanes:
            evidence, gap = min(
                ((item, _normalized_box_gap(vehicle.detection, item.detection)) for item in lanes),
                key=lambda pair: pair[1],
            )
            if gap <= pedestrian_lane_distance_threshold:
                strength = 1.0 - gap / max(pedestrian_lane_distance_threshold, 1e-6)
                findings.append(ViolationFinding(
                    violation_type="pedestrian_lane_parking",
                    label="Vehicle parked beside a pedestrian lane",
                    confidence=_confidence(vehicle.detection, evidence.detection, strength),
                    spatial_score=round(gap, 4),
                    vehicle=vehicle.detection,
                    evidence=evidence.detection,
                    reason=f"Vehicle-to-pedestrian-lane gap is {gap:.1%} of the image diagonal.",
                ))

        if signs:
            evidence, distance = min(
                ((item, _normalized_center_distance(vehicle.detection, item.detection)) for item in signs),
                key=lambda pair: pair[1],
            )
            sign_center_y = (evidence.detection.bounding_box.y1 + evidence.detection.bounding_box.y2) / 2
            if distance <= no_parking_sign_distance_threshold and sign_center_y <= vehicle.detection.bounding_box.y2:
                strength = 1.0 - distance / max(no_parking_sign_distance_threshold, 1e-6)
                findings.append(ViolationFinding(
                    violation_type="no_parking_zone",
                    label="Vehicle in a no-parking zone",
                    confidence=_confidence(vehicle.detection, evidence.detection, strength),
                    spatial_score=round(distance, 4),
                    vehicle=vehicle.detection,
                    evidence=evidence.detection,
                    reason=f"A no-parking sign is {distance:.1%} of the image diagonal from the vehicle.",
                ))

    return sorted(findings, key=lambda finding: finding.confidence, reverse=True)
