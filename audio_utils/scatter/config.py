"""Configuration loading for the scatter tool."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path


class ConfigError(Exception):
    pass


@dataclass(frozen=True)
class ClipSpec:
    path: Path
    weight: float


@dataclass(frozen=True)
class Config:
    clips: list[ClipSpec]
    gap_min_seconds: float
    gap_max_seconds: float
    final_length_seconds: float
    output_path: Path
    sample_rate: int = 44100
    channels: int = 2


def _resolve_path(base_dir: Path, raw: str) -> Path:
    path = Path(raw).expanduser()
    return path if path.is_absolute() else (base_dir / path)


def _require_positive_number(value: object, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{field} must be a positive number, got {value!r}")
    if value <= 0:
        raise ConfigError(f"{field} must be a positive number, got {value!r}")
    return float(value)


def _require_non_negative_number(value: object, field: str) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ConfigError(f"{field} must be a non-negative number, got {value!r}")
    if value < 0:
        raise ConfigError(f"{field} must be a non-negative number, got {value!r}")
    return float(value)


def _require_non_empty_string(value: object, field: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ConfigError(f"{field} must be a non-empty string")
    return value


def load_config(path: Path) -> Config:
    if not path.is_file():
        raise ConfigError(f"Configuration file not found: {path}")

    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as exc:
        raise ConfigError(f"Failed to parse configuration file: {exc}") from exc

    if not isinstance(raw, dict):
        raise ConfigError("Configuration file must contain a JSON object")

    base_dir = path.resolve().parent

    raw_clips = raw.get("clips")
    if not isinstance(raw_clips, list) or not raw_clips:
        raise ConfigError("clips must be a non-empty list")

    clips: list[ClipSpec] = []
    for index, entry in enumerate(raw_clips):
        if not isinstance(entry, dict):
            raise ConfigError(f"clips[{index}] must be an object")
        raw_path = entry.get("path")
        clip_path_str = _require_non_empty_string(raw_path, f"clips[{index}].path")
        weight = _require_positive_number(entry.get("weight"), f"clips[{index}].weight")
        clips.append(ClipSpec(path=_resolve_path(base_dir, clip_path_str), weight=weight))

    raw_gap = raw.get("gap_seconds")
    if not isinstance(raw_gap, dict):
        raise ConfigError("gap_seconds must be an object with min and max fields")
    gap_min = _require_non_negative_number(raw_gap.get("min"), "gap_seconds.min")
    gap_max = _require_non_negative_number(raw_gap.get("max"), "gap_seconds.max")
    if gap_max < gap_min:
        raise ConfigError("gap_seconds.max must be >= gap_seconds.min")

    final_length_seconds = _require_positive_number(
        raw.get("final_length_seconds"), "final_length_seconds"
    )

    output_path_str = _require_non_empty_string(raw.get("output_path"), "output_path")
    output_path = _resolve_path(base_dir, output_path_str)

    sample_rate_value = raw.get("sample_rate", 44100)
    if not isinstance(sample_rate_value, int) or isinstance(sample_rate_value, bool) or sample_rate_value <= 0:
        raise ConfigError(f"sample_rate must be a positive integer, got {sample_rate_value!r}")

    channels_value = raw.get("channels", 2)
    if channels_value not in (1, 2):
        raise ConfigError(f"channels must be 1 or 2, got {channels_value!r}")

    return Config(
        clips=clips,
        gap_min_seconds=gap_min,
        gap_max_seconds=gap_max,
        final_length_seconds=final_length_seconds,
        output_path=output_path,
        sample_rate=sample_rate_value,
        channels=channels_value,
    )
