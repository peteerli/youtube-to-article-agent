#!/usr/bin/env python3
"""Run download, transcription, and frame extraction for one public video."""

from __future__ import annotations

import argparse
import importlib.util
import sys
from pathlib import Path


ROOT = Path(__file__).resolve().parent


def load(name: str):
    path = ROOT / f"{name}.py"
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise SystemExit(f"无法加载 {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="下载公开 YouTube 视频，转写并抽帧，写出待审长文所需的拆解包"
    )
    parser.add_argument("url", help="公开视频 URL")
    parser.add_argument("--out-dir", required=True, type=Path, help="输出目录，例如 runs/my-topic")
    parser.add_argument("--language", default="auto", help="转写语言，或 auto")
    parser.add_argument("--whisper-model", default="medium")
    parser.add_argument("--scene-threshold", type=float, default=0.3)
    parser.add_argument("--skip-download", action="store_true", help="已有视频时跳过下载")
    parser.add_argument("--skip-transcribe", action="store_true")
    parser.add_argument("--skip-frames", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    out_dir = args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)

    download = load("download")
    transcribe = load("transcribe")
    extract_frames = load("extract_frames")

    video = out_dir / "video.mp4"
    if args.skip_download:
        if not video.exists():
            found = download.find_video_file(out_dir)
            if found is None:
                raise SystemExit(f"--skip-download 已指定，但 {out_dir} 里没有视频")
            video = found
    else:
        video = download.download(args.url, out_dir)

    if not args.skip_transcribe:
        wav = out_dir / "audio.wav"
        transcribe.extract_wav(video, wav)
        language = None if args.language == "auto" else args.language
        transcribe.transcribe(wav, out_dir, args.whisper_model, language)

    if not args.skip_frames:
        extract_frames.extract_frames(video, out_dir, args.scene_threshold)

    print("")
    print("拆解包已准备好。下一步：")
    print(f"  1. 阅读 {out_dir / 'metadata.md'}、{out_dir / 'transcript.md'} 和 {out_dir / 'frames-index.md'}")
    print("  2. 对照官方源校正专有名词和数字")
    print("  3. 按 skills/youtube-to-article/SKILL.md 与 examples/ 中的模板写待审长文")
    print("  4. 不要自动发布，也不要把原视频截帧当作配图")


if __name__ == "__main__":
    main()
