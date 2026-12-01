---
skill_id: video_mix_edit
name: video-mix-edit
displayName: 通用视频混剪（多素材一条成片）
version: 1.0.0
description: "视频剪辑AI助手（AIPDD）技能包·视频混剪技能：用户给 2 条及以上视频素材 + 用大白话说要求（顺序、每段保留前 N 秒 / 掐头去尾、转场特效、去气口、字幕、BGM、结尾 CTA），把它剪成一条视频。支持横竖混比例自动统一、xfade 转场、自动字幕（本地 Whisper / model-invoker FunASR curl）、可选 BGM。不含促销花字。本地媒体处理统一走 ffmpeg-tool 底座，模型能力走 model-invoker 底座。触发场景：混剪、拼接视频、合并视频、把这几段拼成一条、按我的要求剪视频、掐头去尾、转场特效、去气口、视频加字幕、视频加BGM。"
---
# video-mix-edit — 通用视频混剪
把 2 条及以上视频素材，按用户的自然语言要求，混剪成一条视频。
## 工作流（Agent 必须遵循）
用户给素材 + 要求后，**不要直接跑**，按下面四步走：
1. **解析需求** —— 从用户的话里拆出：
   - `segments`：每条素材的文件路径、拼接顺序
   - 每条是否需要 `trim`（保留前 N 秒 → `{"end": N}`；掐头 → `{"start": N}`；取区间 → `{"start": a, "end": b}`）
   - 转场：`transition`（xfade 类型）+ 是否每段不同
   - `resolution`：竖屏 9:16 / 横屏 16:9 / 不指定就用 `auto`（沿用首段）
   - 去气口：`strip_silence` 是否开（默认关）
   - 字幕：默认开；用户说"不要字幕"才 `enabled: false`
   - BGM：用户给了音频文件才加，否则不加
   - CTA：用户要结尾购买引导才加
2. **写 plan.json** —— 按下方字段契约，把需求翻译成结构化计划。
3. **先确认再跑** —— 视频重编码成本高，把"剪辑计划"用简洁列表列给用户确认（特别确认比例、转场、trim 区间、输出路径）。用户说"直接剪"或确认后才执行。
4. **执行并交付** —— 按「调用方式」用 ffmpeg-tool 底座逐步执行，交付成品路径，并提醒：字幕需逐句人工修正繁体/错字。
## 调用方式

本地媒体处理统一由 [ffmpeg-tool](../../ffmpeg-tool/ffmpeg-tool.md) 底座执行（脚本 `ffmpeg-tool/scripts/video_auto_editor.py`），命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上两级）为工作目录执行：

```bash
# 按 plan.json 拆解的步骤依次执行（示例）

# 1. 每段素材裁剪（trim：保留前 N 秒 → -d N；掐头去尾 → -s + -e）
python ffmpeg-tool/scripts/video_auto_editor.py trim clip1.mp4 -s 00:00:01 -e 00:00:04 -o seg1.mp4

# 2. 拼接（concat：转场/去气口等无法直接拼接的先用补充命令处理）
python ffmpeg-tool/scripts/video_auto_editor.py concat "seg1.mp4,seg2.mp4" -o joined.mp4

# 3. 字幕：本地 Whisper 生成 SRT（或 model-invoker FunASR curl 转写取字幕文件）
python ffmpeg-tool/scripts/video_auto_editor.py subtitle joined.mp4 --model base --lang zh

# 4. 字幕烧录 + 画幅统一（burn / convert）
python ffmpeg-tool/scripts/video_auto_editor.py burn joined.mp4 -s joined.srt -o final.mp4

# 5. BGM 混合（用户给了才加）
python ffmpeg-tool/scripts/video_auto_editor.py replace-audio final.mp4 bgm.mp3 -o final_bgm.mp4 --mix
```

**补充 FFmpeg 命令**（ffmpeg-tool 脚本未内置，按需直接执行，同样以根目录为工作目录）：

- **xfade 转场**：两段拼接时 `-filter_complex "[0:v][1:v]xfade=transition=fade:duration=0.5:offset=..."`，支持 fade/beat/slideleft/slideright/slideup/slidedown/fadeblack/fadewhite/circlecrop/rectcrop/smoothleft/smoothright/wipeleft/wiperight 等。
- **去气口**：`silencedetect` 找出静音区间后逐段 `trim` 拼接。
- **结尾 CTA**：ASS 叠加文字（红字居中，出现于最后 N 秒），或剪映/CapCut 字幕层处理。

`plan.json` 与素材放同一目录即可（相对路径基于 plan.json 所在目录解析）。输出路径 `output` 可写绝对路径。
## plan.json 字段契约
```jsonc
{
  "segments": [                 // 必填，≥2 条素材，按数组顺序拼接
    { "file": "clip1.mp4",
      "trim": { "end": 3 },     // 可选：保留前 3 秒（掐头去尾用 start+end）
      "strip_silence": false,   // 该段是否去静音气口（默认跟随全局）
      "transition": "slideup",  // 该段与前一段的转场类型
      "transition_duration": 0.5 // 转场时长（秒）；beat 模式忽略此值用 0.2
    },
    { "file": "clip2.mp4" }
  ],
  "resolution": "auto",         // auto 沿用首段；支持 9:16 / 16:9 / 1:1 / 4:3
  "crop_mode": "cover",         // cover=填满裁切不留黑边(默认)；letterbox=黑边补齐
  "strip_silence": false,       // 全局默认去气口（默认关，节奏紧可开）
  "silence_noise_db": -35,      // 静音判定阈值
  "silence_min_dur": 0.3,       // 静音最短时长（秒）
  "transition": "fade",         // 全局默认转场（段级可覆盖）
  "subtitle": {                 // 口播字幕；默认开
    "enabled": true,
    "language": "zh",
    "model": "base"
  },
  "cta": {                      // 可选：结尾引导文案（ASS 叠加，不含促销花字）
    "text": "点击下方小黄车 立即抢购",
    "duration": 3.0, "color": "red", "size": 72
  },
  "bgm": { "file": "bgm.mp3", "volume": 0.5 },  // 可选：提供了才加
  "output": "final.mp4"
}
```
## 转场类型（transition）
xfade 支持：`fade`(淡入淡出) / `beat`(卡点=短 fade 0.2s) / `slideleft` `slideright`
`slideup` `slidedown`(滑动) / `fadeblack` `fadewhite`(闪黑/闪白) / `circlecrop`
`rectcrop` `smoothleft` `smoothright` `wipeleft` `wiperight` 等。
## 每段精确裁剪（trim）
- `{"end": 3}` —— 只保留前 3 秒（最常见：开篇钩子）
- `{"start": 2}` —— 掐掉前 2 秒
- `{"start": 1, "end": 8}` —— 只取第 1~8 秒
- 不写 `trim` 则整段使用
## 结尾 CTA（cta，可选）
- 视频末尾居中红字，出现于最后 `duration` 秒
- 默认文案"点击下方小黄车 立即抢购"，可改
- 注意：本 skill **不含促销花字叠加**（不做"限时特惠 ¥99"那类飘字）
## 重要提醒
⚠️ Whisper base 中文转录**必有繁体 + 错字**，口播字幕交付前必须逐句人工修正（也可用 model-invoker FunASR curl 转写的字幕结果，专名同样需人工核对）。
脚本只负责生成与烧录，不修正语义错误。