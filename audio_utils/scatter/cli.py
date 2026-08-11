from __future__ import annotations

import argparse
import sys
from pathlib import Path

from audio_utils.scatter.config import ConfigError, load_config
from audio_utils.scatter.pipeline import RenderError, run_and_report
from audio_utils.scatter.probe import ClipError

DEFAULT_CONFIG_PATH = Path("config.json")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="audio-scatter",
        description="Generate an audio file by scattering weighted clips across a silent timeline.",
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=None,
        help="Path to the JSON configuration file (default: ./config.json)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    config_path = args.config if args.config is not None else DEFAULT_CONFIG_PATH

    try:
        config = load_config(config_path)
    except ConfigError as exc:
        print(f"ERROR\n{exc}", file=sys.stderr)
        return 1

    try:
        run_and_report(config)
    except ClipError as exc:
        print(f"ERROR\n{exc}", file=sys.stderr)
        return 2
    except RenderError as exc:
        print(f"ERROR\n{exc}", file=sys.stderr)
        return 4
    except OSError as exc:
        print(f"ERROR\n{exc}", file=sys.stderr)
        return 4

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
