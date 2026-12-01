#!/usr/bin/env python3
"""Download a public YouTube video plus metadata with yt-dlp."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

SHANGHAI = ZoneInfo("Asia/Shanghai")
URL_RE = re.compile(r"https?://[^\s<>\"']+")


def have_bin(name: str) -> bool:
    return shutil.which(name) is not None


def run(cmd: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(cmd, check=True, text=True, capture_output=True)


def extract_urls(text: str) -> list[str]:
    seen: set[str] = set()
    out: list[str] = []
    for match in URL_RE.findall(text or ""):
        cleaned = match.rstrip(").,;]}>")
        if cleaned not in seen:
            seen.add(cleaned)
            out.append(cleaned)
    return out


def as_shanghai(value: Any) -> str | None:
    if value in (None, "", 0):
        return None
    try:
        if isinstance(value, (int, float)):
            dt = datetime.fromtimestamp(int(value), tz=timezone.utc)
        else:
            text = str(value)
            if text.endswith("Z"):
                dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
            else:
                dt = datetime.fromisoformat(text)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(SHANGHAI).strftime("%Y-%m-%d %H:%M:%S Asia/Shanghai")
    except (OSError, ValueError, TypeError):
        return str(value)


def format_duration(seconds: Any) -> str | None:
    try:
        total = int(float(seconds))
    except (TypeError, ValueError):
        return None
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours}:{minutes:02d}:{secs:02d} ({total}s)"
    return f"{minutes}:{secs:02d} ({total}s)"


def write_metadata_md(info: dict[str, Any], out_file: Path) -> None:
    description = info.get("description") or ""
    links = extract_urls(description)
    # timestamp is unix time. upload_date is often YYYYMMDD, which is not a timestamp.
    upload = as_shanghai(info.get("timestamp"))
    if not upload and info.get("upload_date"):
        raw = str(info["upload_date"])
        if len(raw) == 8 and raw.isdigit():
            upload = f"{raw[0:4]}-{raw[4:6]}-{raw[6:8]} (upload_date, date only)"
        else:
            upload = as_shanghai(raw)
    lines = [
        f"# {info.get('title') or 'Untitled'}",
        "",
        f"- 视频 ID：{info.get('id') or ''}",
        f"- 页面：{info.get('webpage_url') or info.get('original_url') or ''}",
        f"- 频道：{info.get('channel') or info.get('uploader') or ''}",
        f"- 频道 URL：{info.get('channel_url') or info.get('uploader_url') or ''}",
        f"- 上传时间：{upload or '未知'}",
        f"- 时长：{format_duration(info.get('duration')) or '未知'}",
        f"- 简介抓取时的播放次数：{info.get('view_count') if info.get('view_count') is not None else '未知'}",
        f"- 简介抓取时的点赞：{info.get('like_count') if info.get('like_count') is not None else '未知'}",
        f"- 元数据写出时间：{datetime.now(SHANGHAI).strftime('%Y-%m-%d %H:%M:%S Asia/Shanghai')}",
        "",
        "## 简介",
        "",
        description.strip() or "（无简介）",
        "",
        "## 简介中的链接",
        "",
    ]
    if links:
        lines.extend(f"- {url}" for url in links)
    else:
        lines.append("- （未从简介中解析到链接）")
    lines.append("")
    out_file.write_text("\n".join(lines), encoding="utf-8")


def find_video_file(out_dir: Path) -> Path | None:
    for name in ("video.mp4", "video.webm", "video.mkv", "video.mov"):
        candidate = out_dir / name
        if candidate.exists():
            return candidate
    matches = [p for p in out_dir.iterdir() if p.suffix.lower() in {".mp4", ".webm", ".mkv", ".mov"} and p.is_file()]
    return matches[0] if matches else None


def download(url: str, out_dir: Path) -> Path:
    if not have_bin("yt-dlp") and not have_bin("python3"):
        raise SystemExit("找不到 yt-dlp。请先 pip install -r requirements.txt")
    out_dir.mkdir(parents=True, exist_ok=True)
    template = str(out_dir / "video.%(ext)s")
    cmd = [
        sys.executable,
        "-m",
        "yt_dlp",
        "--no-playlist",
        "--no-overwrites",
        "-f",
        "bv*[height<=1080]+ba/b[height<=1080]/b",
        "--merge-output-format",
        "mp4",
        "--write-info-json",
        "--write-thumbnail",
        "--convert-thumbnails",
        "jpg",
        "-o",
        template,
        url,
    ]
    try:
        proc = run(cmd)
        if proc.stdout:
            sys.stdout.write(proc.stdout)
        if proc.stderr:
            sys.stderr.write(proc.stderr)
    except subprocess.CalledProcessError as exc:
        sys.stderr.write(exc.stderr or exc.stdout or str(exc))
        raise SystemExit(f"yt-dlp 下载失败，退出码 {exc.returncode}") from exc

    info_path = out_dir / "video.info.json"
    if not info_path.exists():
        candidates = list(out_dir.glob("*.info.json"))
        if candidates:
            info_path = candidates[0]
    if not info_path.exists():
        raise SystemExit("下载完成，但没有找到 yt-dlp 的 info.json")

    info = json.loads(info_path.read_text(encoding="utf-8"))
    metadata_json = out_dir / "metadata.json"
    metadata_json.write_text(json.dumps(info, ensure_ascii=False, indent=2), encoding="utf-8")
    write_metadata_md(info, out_dir / "metadata.md")

    video = find_video_file(out_dir)
    if video is None:
        raise SystemExit("下载完成，但没有找到视频文件")
    if video.name != "video.mp4" and video.suffix.lower() == ".mp4":
        target = out_dir / "video.mp4"
        if not target.exists():
            video.rename(target)
            video = target
    print(f"已下载：{video}")
    print(f"元数据：{out_dir / 'metadata.md'}")
    return video


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="下载公开 YouTube 视频和元数据")
    parser.add_argument("url", help="公开视频 URL")
    parser.add_argument("--out-dir", required=True, type=Path, help="输出目录，例如 runs/my-topic")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    if not have_bin("ffmpeg"):
        print("警告：未在 PATH 中找到 ffmpeg，后续转写和抽帧会失败。", file=sys.stderr)
    download(args.url, args.out_dir)


if __name__ == "__main__":
    main()
