# youtube-to-article-agent

把一条公开的 YouTube 视频，拆成一篇可审阅的中文长文。

这套流程来自一次完整实跑：在本机下载视频、抽出音轨做转写、按镜头变化抽帧核对画面，再对照官方来源校正专有名词和数字，最后写出待审稿。它不会自动发到知乎、公众号或 X。发布与否，由人审完后自己决定。

## 它做什么

1. 用 [yt-dlp](https://github.com/yt-dlp/yt-dlp) 下载公开视频，并保存元数据和简介里的链接。
2. 先用 FFmpeg 抽出 16 kHz 单声道 WAV，再用官方 [faster-whisper](https://github.com/SYSTRAN/faster-whisper) 转写。不要把 MP4 直接丢给转写器：部分 PyAV 版本会在打开视频容器时失败。
3. 按场景变化抽出关键帧，只用于校对片头卡片、标题和屏幕文字，**不要**当作文章配图。
4. 用视频简介、官方仓库、官方博客或文档核对专有名词、版本、星标和报价。转写里的英文专有名词经常会听错。
5. 按给定立意写出可粘贴的待审长文，文末列出源链接和取数日期。

## 它不做什么

- 不自动发布，不代发到任何平台。
- 不把原视频、截帧或完整逐字稿提交到 git（默认已忽略 `runs/` 和常见媒体文件）。
- 不把原视频截帧当作文章配图（版权风险）。
- 不把完整转写原样铺进正文。
- 不为未核实的价格、榜单或市场数字背书；视频口播里的数字，若未独立核对，应标明来源并写成「视频说法」，不要写成已确认事实。
- 不写利用步骤、攻击 payload，也不提供破解、盗版或绕过访问限制的用法。

## 环境

- Python 3.10 或更高
- [FFmpeg](https://ffmpeg.org/)（建议 6.1 或更高）
- 本仓库的 Python 依赖：

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

另需本机已安装 `ffmpeg`，并确保 `yt-dlp` 可用（上面的 `requirements.txt` 会安装 Python 包版本）。

首次转写会下载 Whisper 模型权重，需要联网，也需要足够磁盘空间。默认模型是 `medium`。

## 快速开始

```bash
python scripts/run_pipeline.py "https://www.youtube.com/watch?v=VIDEO_ID" --out-dir runs/my-topic
```

常用参数：

```bash
python scripts/run_pipeline.py "URL" \
  --out-dir runs/my-topic \
  --language zh \
  --whisper-model medium \
  --scene-threshold 0.3
```

跑完后，工作目录里会有：

| 文件 | 用途 |
| --- | --- |
| `metadata.json` / `metadata.md` | 标题、频道、上传时间、简介、简介中的链接 |
| `video.mp4` / `audio.wav` | 本地素材，不要提交到 git |
| `transcript.md` / `transcript.txt` | 带时间戳的转写，专有名词需再核对 |
| `frames/`、`frames-index.md` | 场景帧和索引，只作校对，不作配图 |

接下来不要直接发表转写。打开 `skills/youtube-to-article/SKILL.md`，用 `examples/` 里的模板写待审长文，并对照官方源改掉转写错误。

也可以分步执行：

```bash
python scripts/download.py "URL" --out-dir runs/my-topic
python scripts/transcribe.py --video runs/my-topic/video.mp4 --out-dir runs/my-topic
python scripts/extract_frames.py --video runs/my-topic/video.mp4 --out-dir runs/my-topic
```

## Agent 技能

`skills/youtube-to-article/SKILL.md` 是给编码 Agent 或内容 Agent 用的技能说明，格式与 [Agent Skills](https://agentskills.io/specification) 兼容。把该目录加进你的技能搜索路径后，只要用户给出公开视频链接并要求写长文，就应按技能里的步骤走：先出本机拆解包，再核对官方源，再交待审稿，最后停下来等人审阅。

## 合规提醒

- 只处理你有权下载的公开视频，并遵守 YouTube 服务条款和当地法律。
- 文章应标明这是对公开视频和公开资料的拆读，不是官方译本。
- 文中的 GitHub star、版本、榜单和报价必须写取数日期，并链接到你实际打开的页面。
- 人和 Agent 都可以写初稿，但发表前必须由人审阅。

## 许可

MIT License。见 [LICENSE](LICENSE)。
