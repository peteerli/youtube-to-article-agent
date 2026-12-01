#!/usr/bin/env python3
"""Extract scene-change frames for visual fact-checking, not for article art."""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path


SHOWINFO_RE = re.compile(r"pts_time:\s*([0-9.]+)")


def have_bin(name: str) -> bool:
    return shutil.which(name) is not None


def format_mmss(seconds: float) -> str:
    total = max(0, int(round(float(seconds))))
    minutes, secs = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:02d}{minutes:02d}{secs:02d}"
    return f"{minutes:02d}{secs:02d}"


def display_ts(seconds: float) -> str:
    total = max(0, int(round(float(seconds))))
    minutes, secs = divmod(total, 60)
    hours, minutes = divmod(minutes, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def unique_name(frames_dir: Path, stamp: str, used: dict[str, int]) -> str:
    used[stamp] += 1
    if used[stamp] == 1:
        return f"frame-{stamp}.jpg"
    return f"frame-{stamp}-{used[stamp]}.jpg"


def extract_one(video: Path, dest: Path, seconds: float) -> None:
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-y",
        "-ss",
        f"{seconds:.3f}",
        "-i",
        str(video),
        "-frames:v",
        "1",
        str(dest),
    ]
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode != 0 or not dest.exists():
        sys.stderr.write(proc.stderr or proc.stdout)
        raise SystemExit(f"抽帧失败：{dest}")


def extract_scene_times(video: Path, threshold: float) -> list[float]:
    # showinfo is printed to stderr. We only need timestamps, not the images from this pass.
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-i",
        str(video),
        "-vf",
        f"select='gt(scene,{threshold})',showinfo",
        "-f",
        "null",
        "-",
    ]
    proc = subprocess.run(cmd, text=True, capture_output=True)
    # ffmpeg returns 0 even when some frames are dropped; parse whatever we got.
    times = [float(match) for match in SHOWINFO_RE.findall(proc.stderr or "")]
    # Always include the opening frame for title cards.
    if not times or times[0] > 0.15:
        times = [0.0] + times
    # Deduplicate near-identical timestamps.
    cleaned: list[float] = []
    for value in times:
        if not cleaned or abs(value - cleaned[-1]) >= 0.2:
            cleaned.append(value)
    return cleaned


def write_index(out_dir: Path, rows: list[tuple[str, float, Path]]) -> None:
    lines = [
        "# 场景帧索引",
        "",
        "这些帧只用于校对片头卡片、标题和屏幕文字，不要当作文章配图，也不要提交到 git。",
        "",
        "| 文件 | 时间 | 大小 |",
        "| --- | --- | --- |",
    ]
    for name, seconds, path in rows:
        size = path.stat().st_size if path.exists() else 0
        lines.append(f"| `{name}` | {display_ts(seconds)} | {size} bytes |")
    lines.append("")
    (out_dir / "frames-index.md").write_text("\n".join(lines), encoding="utf-8")


def extract_frames(video: Path, out_dir: Path, threshold: float) -> None:
    if not have_bin("ffmpeg"):
        raise SystemExit("找不到 ffmpeg。请先安装 FFmpeg 并确保它在 PATH 中。")
    frames_dir = out_dir / "frames"
    if frames_dir.exists():
        for old in frames_dir.glob("frame-*.jpg"):
            old.unlink()
    frames_dir.mkdir(parents=True, exist_ok=True)
    times = extract_scene_times(video, threshold)
    used: dict[str, int] = defaultdict(int)
    rows: list[tuple[str, float, Path]] = []
    for seconds in times:
        stamp = format_mmss(seconds)
        name = unique_name(frames_dir, stamp, used)
        dest = frames_dir / name
        extract_one(video, dest, seconds)
        rows.append((name, seconds, dest))
    write_index(out_dir, rows)
    print(f"已抽出 {len(rows)} 帧：{frames_dir}")
    print(f"索引：{out_dir / 'frames-index.md'}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="按场景变化抽帧，仅供校对")
    parser.add_argument("--video", type=Path, help="默认使用 --out-dir/video.mp4")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--scene-threshold", type=float, default=0.3)
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    video = args.video or (args.out_dir / "video.mp4")
    if not video.exists():
        raise SystemExit(f"找不到视频文件：{video}")
    extract_frames(video, args.out_dir, args.scene_threshold)


if __name__ == "__main__":
    main()
