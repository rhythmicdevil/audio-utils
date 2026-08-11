"""Builds and runs the ffmpeg command that renders a placement list to audio."""

from __future__ import annotations

import subprocess
from pathlib import Path

from audio_utils.scatter.placement import Placement

_CHANNEL_LAYOUTS = {1: "mono", 2: "stereo"}


def build_ffmpeg_command(
    placements: list[Placement],
    final_length_seconds: float,
    output_path: Path,
    sample_rate: int,
    channels: int,
) -> list[str]:
    channel_layout = _CHANNEL_LAYOUTS[channels]

    input_args = ["-f", "lavfi", "-i", f"anullsrc=r={sample_rate}:cl={channel_layout}"]
    filter_parts = [f"[0:a]atrim=duration={final_length_seconds}[base]"]
    mix_labels = ["[base]"]

    for index, placement in enumerate(placements, start=1):
        input_args += ["-i", str(placement.clip_path)]
        delay_ms = round(placement.start_seconds * 1000)
        label = f"a{index}"
        filter_parts.append(
            f"[{index}:a]aformat=sample_rates={sample_rate}:channel_layouts={channel_layout},"
            f"adelay={delay_ms}:all=1[{label}]"
        )
        mix_labels.append(f"[{label}]")

    filter_parts.append(
        f"{''.join(mix_labels)}amix=inputs={len(mix_labels)}:duration=longest:normalize=0[mixout]"
    )

    return [
        "ffmpeg",
        "-y",
        *input_args,
        "-filter_complex",
        ";".join(filter_parts),
        "-map",
        "[mixout]",
        "-t",
        str(final_length_seconds),
        str(output_path),
    ]


def run_render(command: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(command, capture_output=True, text=True, check=False)
