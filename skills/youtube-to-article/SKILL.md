---
name: youtube-to-article
description: Use when the user gives a public YouTube URL and wants it broken down into a reviewable long-form Chinese article. Run the local download, transcription, and frame-extraction pipeline, verify names and numbers against official sources, and draft a paste-ready article for human review. Never auto-publish. Never use source-video frames as article images.
---

# YouTube 视频拆解为待审长文

## 何时使用

用户给出一条公开 YouTube 链接，并要求拆解视频、写成中文长文、跑一遍这套流程，或「先出待审稿、不要直接发布」时使用。

## 硬性限制

- 不要自动发布，也不要代用户发到知乎、公众号、X 或其他平台。
- 不要把原视频、音频、缩略图或场景帧提交到 git，也不要把它们当作文章配图。
- 不要把完整转写原样写入正文。
- 不要发明数字、引语或来源。没有核对到的，就标明未核实，或写成「视频中的说法」。
- 不要写利用步骤、payload、攻击流程，也不要协助破解、盗版或绕过访问限制。
- 用户如果还没指定标题立意，先按用户已给的角度起草；没有角度时，先给出 2–3 个标题选项和一句立意，再写正文。

## 步骤

1. 确认输入：视频 URL、文章立意或标题角度、目标形态（默认可粘贴到知乎或公众号的中文长文，而不是 Page，也不是一条短帖）。
2. 在仓库根目录运行本机流水线（需要 Python 3.10+、FFmpeg、`pip install -r requirements.txt`）：

```bash
python scripts/run_pipeline.py "https://www.youtube.com/watch?v=VIDEO_ID" --out-dir runs/topic-slug
```

3. 阅读 `metadata.md`、`transcript.md` 和 `frames-index.md`。用片头卡片和屏幕文字校正集数、标题等转写错误；口播和画面冲突时，以画面和官方简介为准。
4. 从视频简介收集官方链接（仓库、博客、文档、论文）。只打开官方源或该项目自己公布的页面，核对本名、版本、许可证、硬件门槛、star/日期和关键数字。把取数日期写进笔记。
5. 按用户立意写待审稿，不要写成项目导览清单，除非用户明确要求那样写。建议结构：
   - 开篇用一件读者能上手的事，而不是复述标题党问题
   - 需要拆清的概念或容易被混为一谈的对象，单独成节
   - 给出可执行的步骤或可粘贴的指令模板
   - 其余材料只作边界提醒
   - 文末来源列表，数字标注取数日期和时区
6. 交稿时同时给出：推荐标题、1–2 个备选标题、一句封面文案、大约字数，以及发表前可删的校对说明（例如转写与画面不一致之处）。
7. 停下来。把稿交给用户审阅。只有用户明确要求修改时才改；只有用户审过并亲自要求发布时，才进入发布流程。

## 转写与模型的注意点

- 先抽出 16 kHz 单声道 WAV，再送给 faster-whisper。不要依赖「直接打开 MP4」；部分 PyAV 版本会因 `metadata_errors` 参数失败。
- 若某个视频理解接口因地区或其他原因不可用，不要用代理或绕过限制的方式重试，改走本机转写和抽帧。
- 默认模型用 `medium`。专有名词必须对照官方拼写，不能只信转写。

## 交稿检查

- [ ] 标题和立意符合用户要求
- [ ] 关键数字有来源和取数日期
- [ ] 视频口播中未核实的报价或市场规模，没有被写成已确认事实
- [ ] 没有使用原视频截帧当配图
- [ ] 没有整段粘贴转写
- [ ] 没有自动发布
- [ ] 来源链接指向实际打开过的官方页面
