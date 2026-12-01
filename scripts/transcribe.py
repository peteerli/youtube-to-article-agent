#!/usr/bin/env python3
"""Extract a WAV track, then transcribe it with faster-whisper."""

from __future__ import annotations

import argparse
import shutil
import subprocess
import sys
from pathlib import Path


def have_bin(name: str) -> bool:
    return shutil.which(name) is not None


def extract_wav(video: Path, wav: Path) -> None:
    if not have_bin("ffmpeg"):
        raise SystemExit("找不到 ffmpeg。请先安装 FFmpeg 并确保它在 PATH 中。")
    wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        "ffmpeg",
        "-hide_banner",
        "-y",
        "-i",
        str(video),
        "-ac",
        "1",
        "-ar",
        "16000",
        "-vn",
        str(wav),
    ]
    proc = subprocess.run(cmd, text=True, capture_output=True)
    if proc.returncode != 0:
        sys.stderr.write(proc.stderr or proc.stdout)
        raise SystemExit(f"抽取 WAV 失败，退出码 {proc.returncode}")


def format_timestamp(seconds: float) -> str:
    total = max(0, int(seconds))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        return f"{hours:02d}:{minutes:02d}:{secs:02d}"
    return f"{minutes:02d}:{secs:02d}"


def transcribe(wav: Path, out_dir: Path, model_name: str, language: str | None) -> None:
    try:
        from faster_whisper import WhisperModel
    except ImportError as exc:
        raise SystemExit("找不到 faster-whisper。请先运行：pip install -r requirements.txt") from exc

    # Always transcribe the pre-extracted WAV. Some PyAV versions fail when
    # faster-whisper opens an MP4 with metadata_errors="ignore".
    model = WhisperModel(model_name, device="cpu", compute_type="int8")
    kwargs = {"vad_filter": True}
    if language and language != "auto":
        kwargs["language"] = language
    segments, info = model.transcribe(str(wav), **kwargs)

    md_lines = [
        "# Transcript",
        "",
        f"- 模型：faster-whisper `{model_name}`，device=cpu，compute_type=int8，vad_filter=true",
        f"- 检测语言：{getattr(info, 'language', language or 'unknown')}（probability={getattr(info, 'language_probability', 'n/a')}）",
        "- 注意：专有名词、数字和集数常会转写错，必须对照画面和官方资料校对。",
        "",
    ]
    txt_lines: list[str] = []
    for segment in segments:
        start = format_timestamp(segment.start)
        end = format_timestamp(segment.end)
        text = (segment.text or "").strip()
        if not text:
            continue
        md_lines.append(f"- [{start}–{end}] {text}")
        txt_lines.append(f"[{start}–{end}] {text}")

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "transcript.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    (out_dir / "transcript.txt").write_text("\n".join(txt_lines) + "\n", encoding="utf-8")
    print(f"转写完成：{out_dir / 'transcript.md'}")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="抽出音轨并用 faster-whisper 转写")
    parser.add_argument("--video", type=Path, help="视频文件，默认与 --out-dir 下的 video.mp4")
    parser.add_argument("--wav", type=Path, help="已有 WAV 时可跳过抽取")
    parser.add_argument("--out-dir", required=True, type=Path)
    parser.add_argument("--whisper-model", default="medium")
    parser.add_argument("--language", default="auto", help="语言代码，或 auto")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    wav = args.wav or (out_dir / "audio.wav")
    if args.wav and args.wav.exists():
        wav = args.wav
    else:
        video = args.video or (out_dir / "video.mp4")
        if not video.exists():
            raise SystemExit(f"找不到视频文件：{video}")
        extract_wav(video, wav)
        print(f"已抽出音轨：{wav}")
    language = None if args.language == "auto" else args.language
    transcribe(wav, out_dir, args.whisper_model, language)


if __name__ == "__main__":
    main()
