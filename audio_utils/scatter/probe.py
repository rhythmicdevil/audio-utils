"""Audio file probing via ffprobe."""

from __future__ import annotations

import json
import subprocess
from dataclasses import dataclass
from pathlib import Path


class ClipError(Exception):
    pass


@dataclass(frozen=True)
class AudioInfo:
    duration: float
    sample_rate: int
    channels: int


def probe_audio(path: Path) -> AudioInfo:
    if not path.is_file():
        raise ClipError(f"Clip file not found: {path}")

    command = [
        "ffprobe",
        "-v",
        "quiet",
        "-print_format",
        "json",
        "-show_streams",
        "-show_format",
        str(path),
    ]
    result = subprocess.run(command, capture_output=True, text=True, check=False)
    if result.returncode != 0:
        raise ClipError(f"ffprobe failed for {path}:\n{result.stderr.strip()}")

    try:
        payload = json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        raise ClipError(f"Could not parse ffprobe output for {path}: {exc}") from exc

    try:
        stream = next(
            s for s in payload.get("streams", []) if s.get("codec_type") == "audio"
        )
    except StopIteration:
        raise ClipError(f"No audio stream found in: {path}") from None

    format_info = payload.get("format", {})
    duration = float(format_info.get("duration", stream.get("duration", 0)) or 0)
    if duration <= 0:
        raise ClipError(f"Could not determine a valid duration for: {path}")

    return AudioInfo(
        duration=duration,
        sample_rate=int(stream.get("sample_rate", 0) or 0),
        channels=int(stream.get("channels", 0) or 0),
    )
