"""Command-line interface: faceless-reel-kit {assemble,sync-check,qc}."""

from __future__ import annotations

import argparse
import json
import shlex
import sys

from . import __version__
from .core import ReelKitError, assemble, load_config, qc, sync_check


def _print_json(data: dict) -> None:
    print(json.dumps(data, indent=2, ensure_ascii=False))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="faceless-reel-kit",
        description="Assemble and QC faceless short vertical videos "
                    "(narration + images + big keyword typography).",
    )
    parser.add_argument("--version", action="version", version=__version__)
    sub = parser.add_subparsers(dest="command", required=True)

    p_asm = sub.add_parser("assemble", help="Build the reel MP4 from a JSON config")
    p_asm.add_argument("config", help="Path to reel config JSON")
    p_asm.add_argument("-o", "--output", default="reel.mp4", help="Output MP4 path")
    p_asm.add_argument(
        "--dry-run", action="store_true",
        help="Print the FFmpeg command instead of running it",
    )

    p_sync = sub.add_parser(
        "sync-check",
        help="Compare storyboard beat times with narration speech timings",
    )
    p_sync.add_argument("config", help="Path to reel config JSON")
    p_sync.add_argument("--model", default="base",
                        help="faster-whisper model size (tiny/base/small/...)")
    p_sync.add_argument("--tolerance", type=float, default=0.6,
                        help="Allowed drift in seconds (default 0.6)")

    p_qc = sub.add_parser("qc", help="QC-check a finished MP4")
    p_qc.add_argument("video", help="Path to the MP4 to check")
    p_qc.add_argument("--width", type=int, default=1080)
    p_qc.add_argument("--height", type=int, default=1920)

    args = parser.parse_args(argv)
    try:
        if args.command == "assemble":
            config = load_config(args.config)
            cmd = assemble(config, args.output, dry_run=args.dry_run)
            if args.dry_run:
                print(shlex.join(cmd))
            else:
                print(f"Wrote {args.output}")
            return 0
        if args.command == "sync-check":
            config = load_config(args.config)
            report = sync_check(config, model_size=args.model,
                                tolerance=args.tolerance)
            _print_json(report)
            return 0 if report.get("passed", report.get("available") is False) else 1
        if args.command == "qc":
            report = qc(args.video, expect_width=args.width,
                        expect_height=args.height)
            _print_json(report)
            return 0 if report["passed"] else 1
    except ReelKitError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
