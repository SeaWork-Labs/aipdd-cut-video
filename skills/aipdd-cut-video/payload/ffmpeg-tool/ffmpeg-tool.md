---
skill_id: ffmpeg_tool
name: FFmpeg Tool（本地媒体处理底座）
displayName: 本地媒体处理底座（FFmpeg）
version: 1.0.0
description: 视频剪辑AI助手（AIPDD）技能包的本地媒体处理底座（与 model-invoker 模型底座同级的第二个公共底座）：基于 FFmpeg 的本地视频/音频处理工具，覆盖视频截取（trim）、Whisper 本地字幕生成与字幕烧录（subtitle/burn）、视频拼接（concat）、格式转换/缩放（convert）、片头片尾/水印（intro_outro/watermark）、音频提取/替换混合（audio/replace-audio）、直播切片（slice）、JSON 工作流编排（workflow）。技能包内三大技能包（文案 copywriting / 音频 audio / 视频 video）的所有子技能（video-mix-edit、marketing-promo、koubo-edit、video-factory、digital-human 等）需要任何本地媒体处理时，统一以本技能为准，禁止各自另写 FFmpeg 调用；模型类能力（转写/生成）仍统一走 model-invoker。触发场景：截取视频、拼接视频、视频转码、格式转换、加字幕、烧录字幕、加水印、提取音频、替换音频、直播切片、批量处理视频。
---

# FFmpeg Tool（本地媒体处理底座）

**视频剪辑AI助手（AIPDD）技能包的本地媒体处理调用层**：技能包内三大技能包（文案 copywriting / 音频 audio / 视频 video）的所有子技能（混剪 video-mix-edit、营销种草 marketing-promo、口播剪辑 koubo-edit、剪辑工厂 video-factory、数字人口播 digital-human 等）需要**任何**本地视频/音频处理时，一律使用本技能的脚本（`scripts/video_auto_editor.py`），不各自维护 FFmpeg 调用。

与 [model-invoker](../model-invoker/model-invoker.md) 的分工：

| 底座 | 职责 | 后端 |
|---|---|---|
| **model-invoker** | 模型算力：生图/生视频/TTS/ASR 转写/AI 对话 | AIPDD（第一优先） / NewAPI / 本地 ComfyUI / FunASR |
| **ffmpeg-tool**（本技能） | 本地媒体处理：截取/拼接/转码/字幕/水印/音频/切片 | 本地 FFmpeg + Whisper（本地转写可选） |

- 本地素材先由 ffmpeg-tool 处理（提取音频、切片、转码等），需要 AI 能力的环节（转写、生成）再交 model-invoker。
- 转写分工：**默认**转写走 model-invoker 的 FunASR curl 流程（音频需公网 URL）；本技能 `subtitle` 命令提供**本地 Whisper** 生成 SRT 字幕，作为用户自选的本地转写方案（model-invoker 约定：FunASR 为默认，本地 Whisper 等替代方案由用户选择）。

## 前置条件

- FFmpeg：加入系统 `PATH`（验证 `ffmpeg -version`），需要 libx264、libass 等常用组件。
- Python 3.8+，依赖：`pip install openai-whisper moviepy pillow`（可选 `openpyxl`）。
- 所有命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上一级）为工作目录执行。

## 命令一览

```bash
# 环境检查
python ffmpeg-tool/scripts/video_auto_editor.py check

# 查看视频信息
python ffmpeg-tool/scripts/video_auto_editor.py info input.mp4

# 截取片段（-s 起始 / -e 结束 / -d 时长）
python ffmpeg-tool/scripts/video_auto_editor.py trim input.mp4 -s 00:05:00 -e 00:10:00 -o clip.mp4

# 本地 Whisper 生成 SRT 字幕（--model tiny/base/small/medium/large，--lang zh）
python ffmpeg-tool/scripts/video_auto_editor.py subtitle input.mp4 --model base --lang zh

# 字幕烧录（SRT 硬编码进画面）
python ffmpeg-tool/scripts/video_auto_editor.py burn input.mp4 -s input.srt -o output.mp4 --font-size 28

# 拼接视频（逗号分隔列表）
python ffmpeg-tool/scripts/video_auto_editor.py concat "video1.mp4,video2.mp4" -o merged.mp4

# 格式转换/分辨率缩放（-r 1920x1080 / -b 5M / --crf）
python ffmpeg-tool/scripts/video_auto_editor.py convert input.mp4 -o output.mp4 -r 1920x1080

# 添加图片水印（-p 位置 top-left/top-right/bottom-left/bottom-right/center）
python ffmpeg-tool/scripts/video_auto_editor.py watermark input.mp4 logo.png -o output.mp4

# 提取音频（-f mp3/wav/aac/flac）
python ffmpeg-tool/scripts/video_auto_editor.py audio input.mp4 -f mp3

# 替换/混合音频（--mix 与原音混合，--volume 新音量倍率）
python ffmpeg-tool/scripts/video_auto_editor.py replace-audio video.mp4 audio.mp3 -o output.mp4 --mix

# 直播切片（-d 每段秒数）
python ffmpeg-tool/scripts/video_auto_editor.py slice input.mp4 -d 300 -o ./clips/

# JSON 工作流（批量多步骤）
python ffmpeg-tool/scripts/video_auto_editor.py workflow config.json
```

## JSON 工作流

`workflow` 命令按 JSON 配置批量执行多步骤流水线，各步骤输出自动串联为下一步输入：

```json
{
  "input": "input_video.mp4",
  "output": "output/final.mp4",
  "work_dir": "output",
  "steps": [
    {"action": "trim", "params": {"start": "00:05:00", "end": "00:10:00"}},
    {"action": "subtitle", "params": {"model": "base"}},
    {"action": "burn_subtitle", "params": {"font_size": 28}},
    {"action": "convert", "params": {"resolution": "1920x1080", "bitrate": "5M"}},
    {"action": "watermark", "params": {"image": "logo.png", "position": "top-right"}},
    {"action": "extract_audio", "params": {"format": "mp3"}}
  ]
}
```

支持动作：`trim`、`subtitle`、`burn_subtitle`、`concat`、`convert`、`intro_outro`、`watermark`、`extract_audio`、`replace_audio`、`live_slice`、`info`。

## 超出脚本能力的处理方式

脚本覆盖基础媒体操作；以下能力脚本未内置，由子技能文档在需要时给出 FFmpeg 命令（同样以本底座为约定，命令按需执行）：

- **转场特效**（xfade 系列：fade/beat/slide/wipe 等）
- **去气口/静音裁剪**（silencedetect + trim）
- **变速**（setpts/atempo）、**画幅裁剪适配**（crop/cover/letterbox）
- **文字叠加**（ASS 字幕样式、片尾 CTA 文字）

## 安全说明

- 脚本仅操作本地文件，不联网、不上传数据；Whisper 为本地模型，音频数据不出本机。
- 所有 FFmpeg 命令只作用于用户指定的文件路径，不涉及系统级操作。
- 输入文件需来源可信，避免处理恶意构造的媒体文件。
