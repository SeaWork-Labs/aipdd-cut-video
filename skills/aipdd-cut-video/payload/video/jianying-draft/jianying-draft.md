---
skill_id: jianying_draft
name: JianYing Draft（剪映草稿）
displayName: 剪映草稿（自动成片工程）
version: 1.0.0
description: 视频剪辑AI助手（AIPDD）视频技能包·剪映草稿子技能：把长视频、解说稿、字幕/SRT 或故事板 JSON 自动生成剪映专业版草稿（draft），支持片段选取与时间轴编排、字幕、配音（TTS）、BGM、滤镜特效、草稿检查与修复、导出（Windows 自动导出）。核心脚本基于本地 pyJianYingDraft 库（含 vendor），不依赖剪映 API。配音默认统一走 model-invoker（IndexTTS），故事板生成走 model-invoker NewAPI chat（movie_commentary 提示词），本地媒体处理统一走 ffmpeg-tool。触发场景：剪映、剪映草稿、草稿生成、剪映工程、解说视频、电影解说、长视频解说、故事板、字幕配音、解说稿成片、剪映自动剪辑。
---

# JianYing Draft（剪映草稿）

视频剪辑AI助手（AIPDD）**视频技能包·剪映草稿子技能**：把长视频、解说稿、字幕/SRT 或故事板 JSON 自动生成**剪映专业版草稿**（draft 工程文件），支持片段选取与时间轴编排、字幕、配音（TTS）、BGM、滤镜特效，并可检查/修复已有草稿。所有脚本基于本地 [pyJianYingDraft](scripts/vendor/pyJianYingDraft) 库（已内置 vendor 目录），**不依赖剪映官方 API**。

与双底座的分工：

| 能力 | 通道 |
|---|---|
| 配音（口播音频生成） | 默认统一走 [model-invoker](../../model-invoker/model-invoker.md)（IndexTTS 等，`--type audio` 生成音频文件后作为素材加入草稿）；builder `--tts` 内置的 edge-tts 为免费本地备选（用户明确选择时使用） |
| 故事板生成（解说稿/长视频 → storyboard JSON） | [model-invoker](../../model-invoker/model-invoker.md) NewAPI `chat` 通道，提示词参考 [movie_commentary 提示词](prompts/movie_commentary.md) |
| 本地媒体处理（转码/截取/拼接/字幕烧录等） | 统一走 [ffmpeg-tool](../../ffmpeg-tool/ffmpeg-tool.md) 底座；草稿脚本内部依赖 FFmpeg/FFprobe/MediaInfo 用于素材探测与归一化 |

## 环境前置

- **Windows 10/11 + 剪映专业版**为主要支持环境；**macOS 草稿生成实验性**（自动导出仅 Windows）。
- Python 3.10+；FFmpeg/FFprobe 加入 `PATH`；MediaInfo 已安装（`pip install pymediainfo` 可能不含原生库）。
- 安装依赖：`pip install -r video/jianying-draft/requirements.txt`（edge-tts 仅在用户选择免费备选配音时使用；uiautomation 仅 Windows）。
- 环境检查：`python video/jianying-draft/scripts/api_validator.py --json`。
- 草稿目录自动探测（macOS 读取 `~/Library/Containers/com.lemon.lvpro/...`，Windows 读取 `%LOCALAPPDATA%\JianyingPro\User Data`），可用环境变量 `JY_PROJECTS_ROOT` 覆盖；`JY_SKILL_ROOT` 仅在脚本无法自动定位技能根目录时设置。

## 默认工作流

1. **环境检查**：`python video/jianying-draft/scripts/api_validator.py --json`；未配置过环境时先读 [安装说明](references/installation.md)。
2. **任务判断**：
   - 解说/长视频摘要 → 按 [解说叙事剪辑工作流](references/narrated-editing-workflow.md) 执行（素材深读 → 结构设计 → 写 storyboard JSON → 验证 → dry-run → 生成 → 验收）。
   - 已有故事板 JSON → 验证、dry-run 后生成草稿。
   - 通用草稿编辑/修复 → 只读 `rules/` 下相关规则（[core](rules/core.md) 保存与导出安全、[media](rules/media.md) 素材放置与时间、[text](rules/text.md) 字幕与文字、[audio-voice](rules/audio-voice.md) 配音与 BGM、[effects](rules/effects.md) 滤镜转场特效、[cli](rules/cli.md) 机器可读输出协议）。
3. **故事板生成（可选）**：长视频/解说稿 → 用 model-invoker NewAPI `chat` 按 [movie_commentary 提示词](prompts/movie_commentary.md) 生成 storyboard JSON（结构参考 [storyboard.example.json](references/storyboard.example.json)）；**不虚构时间戳**，无法从素材确认的时间点先询问用户。
4. **验证与 dry-run**：
   ```bash
   python video/jianying-draft/scripts/storyboard_validator.py storyboard.json --video input.mp4
   python video/jianying-draft/scripts/movie_commentary_builder.py --video input.mp4 --json storyboard.json --name Commentary_Project --dry-run
   ```
   修复错误后再生成草稿；解说过长/区间重复/片段过短的警告需人工复核。
5. **生成草稿**（以技能包根目录为工作目录）：
   ```bash
   # 仅字幕（原声场景保留原音）
   python video/jianying-draft/scripts/movie_commentary_builder.py --video input.mp4 --json storyboard.json --name Commentary_Project
   # 配音 + 对齐字幕（默认配音策略见上表）
   python video/jianying-draft/scripts/movie_commentary_builder.py --video input.mp4 --json storyboard.json --name Commentary_Project --tts --speaker zh_male_huoli
   # 可选 BGM
   ... --bgm background_music.mp3
   ```
   - `mode: "original"`（`text` 留空）保留原声（对话/反应/揭秘/笑点）；`mode: "narration"` 用于压缩铺垫、解释因果、衔接时间、去死空。
   - 草稿名默认唯一；`--overwrite` 仅经用户明确批准后使用。
   - 故事板条目按最终时间轴顺序排列，素材区间不重叠（刻意重复除外）。
6. **验收检查**（每次生成后必做）：`python video/jianying-draft/scripts/draft_inspector.py summary --name Commentary_Project --json`
   - 草稿存在且可在剪映打开；主视频轨道包含全部计划片段且顺序正确；原声场景不含生成配音；解说与字幕同时间轴位置起播；解说不重叠进下一场景；无意外重复片段；BGM 在独立音频轨且不压解说；总时长符合目标范围。
7. **导出**：Windows 可用 [auto_exporter.py](scripts/auto_exporter.py) 自动导出；macOS 用户手动在剪映导出。**不声称已导出或画面正确**——必须检查导出文件。

## 硬规则

- 不虚构素材时间戳；时间戳须来自素材/字幕/转写或用户确认。
- 保持时间顺序，除非用户要求倒叙/钩子前置/蒙太奇结构。
- 每个保留片段必须有叙事/情绪/证据/节奏功能。
- 原声强于解说时保留原声；解说长度超过片段时长时警告并改写/加长，不静默重叠。
- 不打包/复制用户的剪映缓存、会员素材、本地草稿、签名媒体 URL、账号数据、机器专属路径。
- 云端素材默认禁用：`JY_ALLOW_CLOUD_RESOLVE=1` 才启用动态解析，且仅当用户有权使用该素材时。

## 常用脚本

| 脚本 | 用途 |
|---|---|
| [movie_commentary_builder.py](scripts/movie_commentary_builder.py) | 故事板 JSON → 解说/原声混合草稿（字幕/TTS/BGM） |
| [storyboard_validator.py](scripts/storyboard_validator.py) | 校验时间戳/重叠/时长/结构 |
| [jy_wrapper.py](scripts/jy_wrapper.py) | 通用草稿 API（Python 库） |
| [draft_inspector.py](scripts/draft_inspector.py) | 检查/汇总草稿 |
| [auto_exporter.py](scripts/auto_exporter.py) | Windows 自动导出 |
| [asset_search.py](scripts/asset_search.py) | 搜索特效/转场元数据（`data/*.csv`） |
| [api_validator.py](scripts/api_validator.py) | 环境诊断 |

## 注意事项

- 所有命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上两级）为工作目录执行；脚本内部自动解析技能根目录，路径含空格时使用绝对路径。
- 配音默认走 model-invoker 统一底座（`node model-invoker/scripts/invoke.js --platform aipdd --type audio ...`，AIPDD 无语音合成时用 `--platform newapi` IndexTTS），生成音频文件后由 builder 加入草稿；edge-tts 备选仅在用户明确选择时使用，不绕过 model-invoker 默认通道。
- 参考素材为本地路径（剪映草稿操作本地工程，与 model-invoker 的 HTTPS URL 约定无关）。
