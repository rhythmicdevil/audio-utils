"""Pure placement algorithm: decides where clips land on the output timeline."""

from __future__ import annotations

import random
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class PlaceableClip:
    path: Path
    weight: float
    duration: float


@dataclass(frozen=True)
class Placement:
    clip_path: Path
    start_seconds: float
    duration_seconds: float


def plan_placements(
    clips: list[PlaceableClip],
    gap_min_seconds: float,
    gap_max_seconds: float,
    final_length_seconds: float,
    rng: random.Random,
) -> list[Placement]:
    weights = [clip.weight for clip in clips]
    placements: list[Placement] = []
    current_time = 0.0

    while True:
        gap = rng.uniform(gap_min_seconds, gap_max_seconds)
        placement_time = current_time + gap
        chosen = rng.choices(clips, weights=weights, k=1)[0]

        if placement_time + chosen.duration > final_length_seconds:
            break

        placements.append(
            Placement(
                clip_path=chosen.path,
                start_seconds=placement_time,
                duration_seconds=chosen.duration,
            )
        )
        current_time = placement_time + chosen.duration

    return placements
