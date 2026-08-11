"""Glues config, probing, placement, and rendering together."""

from __future__ import annotations

import random
import sys
from collections import Counter
from pathlib import Path

from audio_utils.scatter.config import ClipSpec, Config
from audio_utils.scatter.placement import PlaceableClip, Placement, plan_placements
from audio_utils.scatter.probe import AudioInfo, probe_audio
from audio_utils.scatter.render import build_ffmpeg_command, run_render


class RenderError(Exception):
    pass


def resolve_clips(clip_specs: list[ClipSpec]) -> list[PlaceableClip]:
    cache: dict[Path, AudioInfo] = {}
    resolved: list[PlaceableClip] = []

    for spec in clip_specs:
        info = cache.get(spec.path)
        if info is None:
            info = probe_audio(spec.path)
            cache[spec.path] = info
        resolved.append(PlaceableClip(path=spec.path, weight=spec.weight, duration=info.duration))

    return resolved


def print_summary(placements: list[Placement], config: Config) -> None:
    counts = Counter(placement.clip_path.name for placement in placements)

    print()
    print("Audio Scatter Summary")
    print()
    print(f"Clips placed: {len(placements)}")
    print(f"Output: {config.output_path}")
    print(f"Total length: {config.final_length_seconds:.2f}s")

    if counts:
        print()
        print("Clip usage:")
        for name, count in counts.most_common():
            print(f"  {name}: {count}")


def run_and_report(config: Config) -> list[Placement]:
    resolved = resolve_clips(config.clips)
    placements = plan_placements(
        resolved,
        config.gap_min_seconds,
        config.gap_max_seconds,
        config.final_length_seconds,
        rng=random.Random(),
    )

    if not placements:
        print("WARNING: no clips were placed; output will be silence.", file=sys.stderr)

    command = build_ffmpeg_command(
        placements,
        config.final_length_seconds,
        config.output_path,
        config.sample_rate,
        config.channels,
    )

    config.output_path.parent.mkdir(parents=True, exist_ok=True)
    result = run_render(command)
    if result.returncode != 0:
        raise RenderError(f"ffmpeg failed:\n{result.stderr.strip()}")

    print_summary(placements, config)
    return placements
