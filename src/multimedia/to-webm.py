#!/usr/bin/env python3
# Example: ./to-webm PeriodFrequencyDemo.mp4 -o period-frequency-demo.webm
from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Convert a video to WebM (VP9, no audio, 1280px width, 24fps)."
    )
    parser.add_argument("input_video", type=Path, help="Source video file")
    parser.add_argument(
        "-o",
        "--output",
        type=Path,
        help="Output .webm file path (default: <stem>.webm)",
    )
    parser.add_argument(
        "--crf",
        type=int,
        default=32,
        help="libvpx-vp9 CRF value (default: 32)",
    )
    parser.add_argument(
        "--width",
        type=int,
        default=1280,
        help="Target width in pixels (default: 1280)",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=24,
        help="Target frame rate in fps (default: 24)",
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

    output_path = (
        args.output.resolve() if args.output else input_path.with_suffix(".webm")
    )
    output_path.parent.mkdir(parents=True, exist_ok=True)

    subprocess.run(
        [
            "ffmpeg",
            "-i",
            str(input_path),
            "-c:v",
            "libvpx-vp9",
            "-crf",
            str(args.crf),
            "-b:v",
            "0",
            "-vf",
            f"scale={args.width}:-2,fps={args.fps}",
            "-an",
            "-row-mt",
            "1",
            str(output_path),
        ],
        check=True,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
