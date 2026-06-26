#!/usr/bin/env python3
import glob
import os
import subprocess
import sys
from pathlib import Path


def download_playlist(url, temp_dir):
    """Downloads audio tracks from a YouTube playlist."""
    output_template = temp_dir / "%(playlist_index)03d_%(title)s.%(ext)s"

    # Dynamically find the isolated yt-dlp binary within the current virtualenv
    ytdlp_bin = Path(sys.executable).parent / "yt-dlp"

    # Fallback to system-wide binary if running outside a venv
    if not ytdlp_bin.exists():
        ytdlp_bin = Path("yt-dlp")

    cmd = [
        os.fspath(ytdlp_bin),
        "--cookies-from-browser",
        "chrome",
        "--extract-audio",
        "--audio-format",
        "best",
        "--audio-quality",
        "0",
        "--output",
        str(output_template),
        url,
    ]

    print("🎵 Downloading playlist segments...")
    subprocess.run(cmd, check=True)


def merge_audio_files(temp_dir, output_path):
    """Merges audio files found in the temp directory."""
    files = sorted(glob.glob(str(temp_dir / "[0-9]*_*.m4a")))
    ext = "m4a"
    if not files:
        files = sorted(glob.glob(str(temp_dir / "[0-9]*_*.opus")))
        ext = "opus"
    if not files:
        raise FileNotFoundError("No audio files found to merge.")

    # Adjust output extension to match source format (avoids transcoding errors)
    output_path = output_path.with_suffix(f".{ext}")

    list_file = temp_dir / "files_to_merge.txt"
    with open(list_file, "w") as f:
        for file in files:
            f.write(f"file '{file}'\n")

    print("🔄 Merging files...")
    merge_cmd = [
        "ffmpeg",
        "-f",
        "concat",
        "-safe",
        "0",
        "-i",
        str(list_file),
        "-c",
        "copy",  # stream copy — works because container matches
        str(output_path),
    ]
    subprocess.run(merge_cmd, check=True)
    print(f"✅ Success! Saved as {output_path}")


def main():
    # Check if URL is provided
    if len(sys.argv) < 2:
        print("❌ Error: Please provide a YouTube Playlist URL.", file=sys.stderr)
        sys.exit(1)

    url = sys.argv[1]
    temp_dir = Path("~/Downloads/temp_playlist_files").expanduser()
    output_file = Path("~/Downloads/playlist_complete").expanduser()

    temp_dir.mkdir(exist_ok=True)

    try:
        # 1. Download
        download_playlist(url, temp_dir)
        # 2. Fusion
        merge_audio_files(temp_dir, output_file)
    except Exception as e:
        print(f"❌ Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        print(f"📂 Temporary files preserved in: {temp_dir.resolve()}")


if __name__ == "__main__":
    main()
