# shot-edit · 使用示例（usage-examples）

> 渐进式披露：当你要具体落地、或想看完整场景时再读这一篇。

## 场景 1：纯片段成片（无字幕/配音/BGM）

适合已经生成好视频片段、只想按 prompts 顺序拼成 9:16 竖屏成片。

```bash
PY="C:/Users/adam/.workbuddy/binaries/python/versions/3.13.12/python.exe"
SKILL="<本技能目录>"

# 1) 时间线
"$PY" "$SKILL/scripts/edit_timeline.py" --prompts "$SKILL/assets/sample_prompts.json" --out ./build
# 2) FFmpeg 工程
"$PY" "$SKILL/scripts/edit_ffmpeg.py" --timeline ./build/edit_timeline.json --out ./build
# 3) 看板 + 清单
"$PY" "$SKILL/scripts/edit_report.py" --timeline ./build/edit_timeline.json --out ./build
```

产物：`edit_timeline.json` + `ffmpeg_run.sh` / `ffmpeg_run.bat` + `edit_board.html` + `edit_manifest.md`。
把 `ffmpeg_run.*` 里的 `SRC0/SRC1/...` 占位改成真实 mp4，跑脚本即得 `__final.mp4`。

## 场景 2：加字幕烧录（衔接 aladin-drama-sub）

字幕来自 `aladin-drama-sub` 的 `.srt` / `.ass` 产物。

```bash
"$PY" "$SKILL/scripts/edit_timeline.py" \
  --prompts ./gen_prompts.json --subs ./subs/ep01.srt --out ./build
"$PY" "$SKILL/scripts/edit_ffmpeg.py" \
  --timeline ./build/edit_timeline.json --subs ./subs/ep01.srt --out ./build
```

生成的脚本会用 `subtitles='...'` 滤镜把字幕**烧录**进画面（硬字幕，任意播放器可见）。

## 场景 3：配音混音 + BGM（衔接 aladin-drama-voice）

配音清单 JSON 形如：

```json
[
  {"shot": 1, "path": "./voice/shot01.wav", "start": 0.0, "duration": 3.0},
  {"shot": 2, "path": "./voice/shot02.wav", "start": 0.0, "duration": 4.0}
]
```

```bash
"$PY" "$SKILL/scripts/edit_timeline.py" \
  --prompts ./gen_prompts.json --audio ./voice/manifest.json --music ./bgm/loop.mp3 --out ./build
"$PY" "$SKILL/scripts/edit_ffmpeg.py" \
  --timeline ./build/edit_timeline.json --audio ./voice/manifest.json --music ./bgm/loop.mp3 --out ./build
```

脚本用 `amix` 把各片段配音混流，再叠加 0.3 音量的 BGM。

## 场景 4：多转场风格

在 prompts 的每 shot 可指定 `transition`（fade / slideleft / circlecrop / wipeleft 等）与 `transition_duration`。
`edit_timeline.py` 会把首段之后的每段接一个 xfade 转场写入时间线，`edit_ffmpeg.py` 据此生成 filtergraph。

```json
{"shot": 1, "duration": 3.0, "transition": "slideleft", "transition_duration": 0.6, "source_placeholder": "assets/shot_01.mp4"}
```

## 场景 5：闭环——自检 + 风格模板 + 发布交接（推荐每次都跑）

剪完工程后跑一次自检，把"渲染失败才发现问题"挡在交付前，并把可复用资产沉淀下来、一键交接下游发布工坊：

```bash
# 4) 成片自检 + 风格模板沉淀 + 发布交接
"$PY" "$SKILL/scripts/edit_review.py" \
  --timeline ./build/edit_timeline.json \
  --presets ./build/edit_presets.json \
  --accept --preset-name "ep01_悬疑" \
  --handoff --out ./build
```

- `edit_selfcheck.md`：红/黄/绿自检报告（必出，渲染前必看）。
- `edit_presets.json`：仅 `--accept` 时写入，把本次转场/BGM/字幕配置存为模板，同题材下次一键套用。
- `publish_handoff.json`：仅 `--handoff` 时写入，预填下游发布工坊所需参数，直接喂 `aladin-drama-publish`。

> 不传 `--accept` / `--handoff` 也照样产出自检报告；想看推荐模板就传 `--presets`（不 `--accept`）。

## 最佳实践

- prompts 顺序用 `shot` 字段控制，`edit_timeline.py` 会按 `shot` 升序排布。
- 所有素材路径用占位，拿到脚本后再替换——便于团队复用同一工程模板。
- 渲染前 `ffmpeg -version` 确认已安装；本技能**不要求装 ffmpeg** 来生成工程，只渲染时需要。

## FAQ

**Q：不装 ffmpeg 能跑吗？** 能生成全部工程文本（timeline/json/html/md/sh/bat），但渲染成片需本机 ffmpeg。
**Q：字幕烧录后还能改字吗？** 硬字幕已合成像素；如需软字幕请改用 `subtitles` 之外的封装字幕方案（超出本款范围）。
**Q：数字人/云端？** 否。本款纯本地离线工程，不依赖数字人，不花钱。

**Q：自检报黄/红要紧吗？** 黄项是"渲染前请确认"（如占位未替换、字幕文件缺失），补上即可；红项是"需修复后渲染"（如时间线不连续），必须回 Step 1 重排。自检只出报告、不改工程。

**Q：风格模板有什么用？** 把顺手的转场/BGM/字幕配置存成 `edit_presets.json`，同题材多集一键套用，越剪越省事；库自动只留最近 12 个。

**Q：发布交接包怎么用？** `publish_handoff.json` 预填了分辨率/时长/标题钩子/平台/标签，直接喂给 `aladin-drama-publish`，不用手抄参数，闭环不断。
