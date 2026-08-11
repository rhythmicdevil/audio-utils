from __future__ import annotations

import random
from collections import Counter
from pathlib import Path

from audio_utils.scatter.placement import PlaceableClip, plan_placements


def _clip(name: str, weight: float, duration: float) -> PlaceableClip:
    return PlaceableClip(path=Path(name), weight=weight, duration=duration)


def test_placements_never_overlap_and_are_sorted() -> None:
    clips = [_clip("a.wav", 1, 3.0), _clip("b.wav", 2, 5.0), _clip("c.wav", 1, 1.5)]
    placements = plan_placements(
        clips, gap_min_seconds=1.0, gap_max_seconds=4.0, final_length_seconds=120.0,
        rng=random.Random(42),
    )

    assert len(placements) > 1
    for earlier, later in zip(placements, placements[1:]):
        assert earlier.start_seconds + earlier.duration_seconds <= later.start_seconds


def test_all_placements_fit_within_final_length() -> None:
    clips = [_clip("a.wav", 1, 3.0), _clip("b.wav", 2, 5.0)]
    final_length = 60.0
    placements = plan_placements(
        clips, gap_min_seconds=0.5, gap_max_seconds=2.0, final_length_seconds=final_length,
        rng=random.Random(7),
    )

    assert placements
    for placement in placements:
        assert placement.start_seconds + placement.duration_seconds <= final_length


def test_clip_longer_than_final_length_yields_empty() -> None:
    clips = [_clip("long.wav", 1, 100.0)]
    placements = plan_placements(
        clips, gap_min_seconds=0.0, gap_max_seconds=1.0, final_length_seconds=10.0,
        rng=random.Random(1),
    )

    assert placements == []


def test_zero_gap_produces_back_to_back_non_overlapping_placements() -> None:
    clips = [_clip("a.wav", 1, 2.0)]
    placements = plan_placements(
        clips, gap_min_seconds=0.0, gap_max_seconds=0.0, final_length_seconds=10.0,
        rng=random.Random(3),
    )

    assert len(placements) == 5
    expected_starts = [0.0, 2.0, 4.0, 6.0, 8.0]
    assert [p.start_seconds for p in placements] == expected_starts


def test_weighted_selection_matches_seeded_sequence() -> None:
    clips = [_clip("common.wav", 9, 1.0), _clip("rare.wav", 1, 1.0)]
    placements = plan_placements(
        clips, gap_min_seconds=0.0, gap_max_seconds=0.0, final_length_seconds=200.0,
        rng=random.Random(1234),
    )

    counts = Counter(p.clip_path.name for p in placements)
    assert counts["common.wav"] > counts["rare.wav"]
    assert counts == Counter({"common.wav": 178, "rare.wav": 22})
