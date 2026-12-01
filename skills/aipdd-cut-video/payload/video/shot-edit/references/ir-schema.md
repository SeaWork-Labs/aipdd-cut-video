# shot-edit · 时间线结构（ir-schema）

> 渐进式披露：当你要对接上游 gen/sub/voice 数据、或排错 Step 1 时读这篇。
> 这是本工坊的中间表示（IR）契约，由 `edit_timeline.py` 产出 `edit_timeline.json`。

## 顶层字段

| 字段 | 类型 | 说明 |
|------|------|------|
| `project` | string | 项目名（用于输出文件前缀） |
| `resolution` | string | 输出分辨率，默认 `1080x1920` |
| `ratio` | string | 画面比例，默认 `9:16` |
| `total_duration` | number | 所有片段时长之和（秒） |
| `clip_count` | number | 片段数 |
| `has_subtitles` | bool | 是否挂载字幕 |
| `has_audio` | bool | 是否挂载配音 |
| `has_bgm` | bool | 是否挂载 BGM |
| `clips` | array | 片段列表（见下） |

## clips[] 元素

| 字段 | 类型 | 说明 |
|------|------|------|
| `index` | number | 片段序号（从 1 开始，按 shot 升序） |
| `start` | number | 在时间线上的起始秒（累计计算） |
| `duration` | number | 片段时长（秒） |
| `source_placeholder` | string | 视频素材占位路径（用户替换为真实文件） |
| `prompt` | string | 原 prompts 中的分镜描述（仅展示/注释用） |
| `transition` | object\|null | 与下一段的转场；末段为 null |
| `transition.type` | string | xfade 类型：fade / slideleft / circlecrop ... |
| `transition.duration` | number | 转场时长（秒） |
| `subtitle_track` | array | 字幕轨；提供 --subs 时含 `{source, burn:true}` |
| `audio_track` | array | 配音轨；来自 --audio 清单 |
| `audio_track[].source` | string | 配音文件路径 |
| `audio_track[].start` | number | 配音在片段内起始秒 |
| `audio_track[].duration` | number | 配音时长 |
| `bgm` | string\|null | BGM 路径（仅首段挂，用于生成脚本） |

## 上游数据契约（衔接 aladin 短剧系列）

- **prompts.json（来自 `aladin-drama-gen` 的 `_prompts.json`）**
  读取字段：`project` / `resolution` / `ratio` / `shots[]`(或 `clips[]`)。
  每个 shot 支持：`shot`(序号) / `duration` / `prompt` / `source_placeholder` / `transition` / `transition_duration`。
  缺失 `source_placeholder` 时自动补 `assets/shot_XX.mp4` 占位。

- **字幕（来自 `aladin-drama-sub`）**
  `--subs` 接 `.srt` / `.ass` 路径；时间线 `subtitle_track` 记录并交由 `subtitles` 滤镜烧录。

- **配音（来自 `aladin-drama-voice`）**
  `--audio` 接配音清单 JSON（list 或 dict，键为 shot 号）；对齐到 `audio_track`。

- **BGM（用户自备）**
  `--music` 接路径；生成脚本以 0.3 音量叠加。

## 示例片段

```json
{
  "index": 1,
  "start": 0.0,
  "duration": 3.0,
  "source_placeholder": "assets/shot_01.mp4",
  "prompt": "主角在雨夜街头回头",
  "transition": {"type": "fade", "duration": 0.5},
  "subtitle_track": [{"source": "assets/subs.srt", "burn": true}],
  "audio_track": [{"source": "assets/voice_01.wav", "start": 0.0, "duration": 3.0}],
  "bgm": null
}
```
