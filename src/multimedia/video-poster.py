#!/usr/bin/env python3
# Example: ./video-poster PeriodFrequencyDemo.mp4 01:00 -o period-frequency-demo-poster.jpg
from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path


def parse_timestamp_seconds(value: str) -> float:
    text = value.strip()
    if re.fullmatch(r"\d+(?:\.\d+)?", text):
        return float(text)

    parts = text.split(":")
    if len(parts) not in (2, 3):
        raise ValueError(f"Invalid timestamp format: {value}")

    try:
        if len(parts) == 2:
            minutes = int(parts[0])
            seconds = float(parts[1])
            hours = 0
        else:
            hours = int(parts[0])
            minutes = int(parts[1])
            seconds = float(parts[2])
    except ValueError as exc:
        raise ValueError(f"Invalid timestamp format: {value}") from exc

    if minutes < 0 or seconds < 0 or hours < 0:
        raise ValueError(f"Timestamp must be non-negative: {value}")

    return hours * 3600 + minutes * 60 + seconds


def get_media_duration(media_path: Path) -> float | None:
    if shutil.which("ffprobe") is None:
        return None

    proc = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration",
            "-of",
            "json",
            str(media_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if proc.returncode != 0:
        return None

    try:
        data = json.loads(proc.stdout)
        duration_raw = data.get("format", {}).get("duration")
        return float(duration_raw) if duration_raw is not None else None
    except (ValueError, TypeError, json.JSONDecodeError):
        return None


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Extract a poster JPG frame from a video at a given timestamp."
    )
    parser.add_argument("input_video", type=Path, help="Source video file")
    parser.add_argument(
        "timestamp",
        nargs="?",
        default="00:02",
        help="Timestamp in MM:SS, HH:MM:SS, or seconds (default: 00:02)",
    )
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output .jpg file path (default: <stem>-poster.jpg)",
    )
    parser.add_argument(
        "-q",
        "--quality",
        type=int,
        default=2,
        help="JPEG quality scale -q:v (default: 2)",
    )
    return parser.parse_args()


def main() -> int:
    args = parse_args()

    if shutil.which("ffmpeg") is None:
        print("Error: ffmpeg not found in PATH.", file=sys.stderr)
        return 1

    input_path = args.input_video.resolve()
    if not input_path.is_file():
        print(f"Error: file not found: {input_path}", file=sys.stderr)
        return 1

    try:
        target_seconds = parse_timestamp_seconds(args.timestamp)
    except ValueError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    duration = get_media_duration(input_path)
    if duration is not None and target_seconds > duration:
        print(
            f"Error: timestamp ({args.timestamp} / {target_seconds:.2f}s) exceeds "
            f"video duration ({duration:.2f}s).",
            file=sys.stderr,
        )
        return 1

    output_path = (
        args.output.resolve()
        if args.output
        else input_path.with_name(f"{input_path.stem}-poster.jpg")
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)

    proc = subprocess.run(
        [
            "ffmpeg",
            "-y",
            "-ss",
            args.timestamp,
            "-i",
            str(input_path),
            "-frames:v",
            "1",
            "-q:v",
            str(args.quality),
            str(output_path),
        ],
        check=False,
    )
    if proc.returncode != 0:
        if not output_path.is_file() or output_path.stat().st_size == 0:
            print(
                f"Error: failed to extract poster at {args.timestamp} "
                "(timestamp may exceed the end of the video).",
                file=sys.stderr,
            )
        return proc.returncode

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
