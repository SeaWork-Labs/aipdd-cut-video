---
skill_id: shot_edit
name: Shot Edit（分镜剪辑）
displayName: 分镜剪辑（多片段时间线成片）
version: 1.1.0
description: 视频剪辑AI助手（AIPDD）视频技能包·分镜剪辑子技能：按分镜脚本（每 shot 时长/顺序）把已生成的视频片段 + 字幕 + 配音 + BGM 编排成可一键渲染的离线剪辑工程——分镜表 → 时间线 JSON 编排（clips[] 精确排布、9:16 竖屏 1080x1920）、FFmpeg 工程生成（mac/linux .sh + win .bat，concat+scale+xfade 转场+subtitles 字幕烧录+amix 配音混音+BGM）、剪辑看板 HTML、成片自检（红/黄/绿渲染前排雷）、风格模板沉淀（复用）、发布交接包（直喂下游）。短剧成片是典型场景，同样适用于 MV/宣传片/口播合集等按分镜组织多镜头的成片。脚本仅 Python 标准库、离线可用、只生成命令文本不渲染。触发场景：分镜、分镜剪辑、分镜脚本、分镜表、按分镜成片、多片段成片、短剧成片、AI 短剧、剪辑工程、时间线编排、转场、字幕烧录、配音混音、竖屏 9:16、成片自检、渲染自检、风格模板、发布交接。
---

# Shot Edit（分镜剪辑）

视频剪辑AI助手（AIPDD）**视频技能包·分镜剪辑子技能**：**分镜剪辑 = 按分镜脚本组织多片段成片**——把分镜表（每 shot 的时长/顺序）翻译成时间线，将已生成的视频片段 + 字幕 + 配音 + BGM 编排成**可一键渲染的离线剪辑工程**：时间线 JSON → FFmpeg 工程脚本（`.sh`/`.bat`）→ 剪辑看板 HTML → 成片自检 → 风格模板沉淀 → 发布交接包，把"渲染前才发现缺素材/配音被截断"挡在交付前。短剧成片是其典型应用场景，同样适用于 MV、宣传片、口播合集等一切按分镜组织多镜头的成片。

核心脚本仅用 **Python 标准库**、离线可用、**不要求本机装 ffmpeg**（只生成命令文本，渲染由用户/执行层完成）。

与双底座的分工：

| 能力 | 通道 |
|---|---|
| 剪辑工程编排（时间线/转场/字幕烧录/混音命令生成） | 本子技能脚本（edit_timeline/edit_ffmpeg/edit_report/edit_review） |
| 实际渲染执行/本地媒体处理 | 统一走 [ffmpeg-tool](../../ffmpeg-tool/ffmpeg-tool.md) 底座或用户本机 FFmpeg 运行生成的 `ffmpeg_run.sh` |
| 上游素材（视频片段/字幕文本/配音音频） | 由 [model-invoker](../../model-invoker/model-invoker.md) 等技能生成后消费（生视频/配音 AIPDD 优先，转写走 FunASR curl 流程），本子技能只编排不生成 |

## 输入输出

**输入（任选组合）**：
- `--prompts`：prompts.json（每 shot 时长/顺序，必需；示例见 [sample_prompts.json](assets/sample_prompts.json)）
- `--subs`：字幕文件 `.srt`/`.ass`（可选，占位路径即可）
- `--audio`：配音清单 JSON（可选，含每 shot 配音路径/起止）
- `--music`：BGM 路径（可选）
- `--out`：输出目录（统一写入）

**输出（位于 `--out`）**：`edit_timeline.json`（时间线中间表示：clips[] + total_duration + 1080x1920/9:16）、`ffmpeg_run.sh`（mac/linux 一键渲染脚本）、`ffmpeg_run.bat`（win）、`edit_board.html`（自包含剪辑看板，内联 CSS/JS）、`edit_manifest.md`（成片清单与替换素材说明）、`edit_selfcheck.md`（成片自检红/黄/绿）、`edit_presets.json`（风格模板库，`--accept` 时写入）、`publish_handoff.json`（发布交接包，`--handoff` 时写入）。

## 工作流

所有命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上两级）为工作目录执行：

### Step 1：构建时间线

```bash
python video/shot-edit/scripts/edit_timeline.py \
  --prompts video/shot-edit/assets/sample_prompts.json \
  --out ./build
```

产出 `edit_timeline.json`（clips[] 精确排布 + total_duration + 1080x1920 / 9:16）。`--prompts` 即分镜表（每 shot 时长/顺序），由用户提供，示例见 [sample_prompts.json](assets/sample_prompts.json)。

### Step 2：生成 FFmpeg 工程

```bash
python video/shot-edit/scripts/edit_ffmpeg.py \
  --timeline ./build/edit_timeline.json \
  --subs "./assets/placeholder_subs.srt" \
  --audio "./assets/placeholder_audio.json" \
  --music "./assets/placeholder_bgm.mp3" \
  --out ./build
```

`--subs`/`--audio`/`--music` 均为可选，不提供则跳过对应滤镜（仅 concat + scale + 转场）；路径用占位即可，用户替换真实素材后脚本可直接跑。产出 `ffmpeg_run.sh`(mac/linux) + `ffmpeg_run.bat`(win)。

### Step 3：生成剪辑看板 + 清单

```bash
python video/shot-edit/scripts/edit_report.py \
  --timeline ./build/edit_timeline.json \
  --out ./build
```

产出 `edit_board.html`（时间线可视化 + 片段清单）+ `edit_manifest.md`。

### Step 4：成片自检 + 风格模板 + 发布交接（闭环收口）

```bash
python video/shot-edit/scripts/edit_review.py \
  --timeline ./build/edit_timeline.json \
  --presets ./build/edit_presets.json \
  --accept --preset-name "ep01_悬疑" \
  --handoff --out ./build
```

1. **成片自检**（`edit_selfcheck.md`，红/黄/绿）：校验时间线连续性、配音/字幕/BGM 覆盖、转场时长合理性、占位素材是否替换——把渲染后才发现的风险提前挡在交付前。
2. **风格模板沉淀**（`edit_presets.json`，需 `--accept`）：把转场风格/时长/BGM/字幕配置存为可复用模板，同题材一键套用；模板库仅保留最近 12 个。
3. **发布交接**（`publish_handoff.json`，需 `--handoff`）：预填下游发布所需参数（分辨率/时长/题材钩子/建议平台/标签），一键交接。

> 不传 `--accept`/`--handoff` 时仍产出自检报告；传 `--presets` 但不 `--accept` 时在自检报告里推荐最近一次沉淀的模板。

## 关键规则

- 生成的 FFmpeg 脚本是**离线工程**：不依赖云端/数字人、不花钱；所有素材路径为占位，用户自备。
- **只生成命令不渲染**：脚本产出命令文本，渲染由用户执行或走 ffmpeg-tool；不声称已渲染成片。
- **不编造素材**：source_placeholder 仅占位，不生成不存在的视频/音频字节。
- **自检不阻塞**：自检只产出报告、不修改工程，黄/红项由用户决定处理。
- 素材版权由用户自备，本子技能不校验版权合规。
- 素材不足/缺文件时先询问用户，不自行补素材路径。

## 复用资源

| 文件 | 用途 |
|---|---|
| [usage-examples.md](references/usage-examples.md) | 完整场景（纯片段成片/加字幕烧录/配音混音+BGM/多转场/闭环自检模板交接）+ 最佳实践 + FAQ |
| [ffmpeg-recipes.md](references/ffmpeg-recipes.md) | concat / xfade 转场 / subtitles 字幕烧录 / amix 配音混音配方与参数说明 |
| [ir-schema.md](references/ir-schema.md) | 时间线结构（clips[]/subtitle_track/audio_track/bgm/total_duration）字段级契约 |
| [closed-loop-playbook.md](references/closed-loop-playbook.md) | 闭环操作手册：自检红黄绿解读、模板沉淀复用、交接包喂给发布工坊 |

## 注意事项

- 本子技能面向"分镜脚本 → 成片工程"编排（分镜表由用户提供：每 shot 时长/顺序，即 prompts.json）；生成片段/字幕文本/配音音频属于其它技能职责（model-invoker 生视频（AIPDD 优先）、FunASR curl 转写、text-to-speech 配音）。
- 实际渲染成片后如需进一步本地处理（转码/加水印/切片等），统一走 [ffmpeg-tool](../../ffmpeg-tool/ffmpeg-tool.md) 底座。
