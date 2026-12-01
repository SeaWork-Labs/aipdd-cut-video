# 视频剪辑AI助手（AIPDD）

**通用视频剪辑技能包**，根目录 [SKILL.md](SKILL.md) 是全局唯一索引，统筹三大技能包与双底座：

| 技能包 | 文档 | 子技能 | 方式 |
|---|---|---|---|
| 文案技能包 | [copywriting](copywriting/copywriting.md) | 抖音文案提取、文案改写 | 抖音文案提取 + 语音转写 + 爆款文案仿写 |
| 音频技能包 | [audio](audio/audio.md) | 文案转音频 | IndexTTS 口播音频（声音克隆） |
| 视频技能包 | [video](video/video.md) | 视频混剪、数字人口播、探店美食剪辑、口播剪辑、营销种草视频、自动剪辑专家、短视频剪辑工厂 | 本地混剪 / 对口型配音 / minimax h3 数字人 / 探店成片 / 种草成片 / 自动剪辑方案 / 爆款规划 |
| 模型算力底座 | [model-invoker](model-invoker/model-invoker.md) | — | AIPDD（第一优先）/ NewAPI / 本地 ComfyUI / FunASR 唯一通道 |
| 本地媒体处理底座 | [ffmpeg-tool](ffmpeg-tool/ffmpeg-tool.md) | — | 截取/拼接/转码/字幕/水印/音频/切片 唯一通道 |

- **模型调用**统一走 [model-invoker](model-invoker/model-invoker.md)（`node model-invoker/scripts/invoke.js ...`），通道优先级 **AIPDD → NewAPI → 本地 ComfyUI → 宿主内置 → ImageGen**（AIPDD 已配置且具备能力时一律先用 AIPDD；语音转写走 FunASR curl 流程），配置与调用规则以其为唯一权威；本技能包不维护任何模型配置。
- **本地媒体处理**统一走 [ffmpeg-tool](ffmpeg-tool/ffmpeg-tool.md)（`python ffmpeg-tool/scripts/video_auto_editor.py ...`），子技能不自写 FFmpeg 调用。

## 部署

复制**整个目录**到 OpenClaw 的 workspace/skills 下即可；`model-invoker` 与 `ffmpeg-tool` 是位于技能包根目录的**公共底座**，三大技能包（文案/音频/视频）均依赖它们，**不能单独部署任一技能包**。模型后端配置（AIPDD/NewAPI 地址与密钥、FunASR 与 AIPDD 共用密钥）通过 model-invoker 的 `scripts/configure.js` 完成（见 [model-invoker 配置](model-invoker/model-invoker.md#0-服务配置)），不要在本技能包内配置密钥。

douyin-copywriter 为 Python 采集脚本，额外需要 Python 3.10+ 及依赖（httpx、playwright），见其技能文档的「前置条件」；ffmpeg-tool 需要本机 FFmpeg 与 Python 依赖（openai-whisper、moviepy、pillow），见 [ffmpeg-tool 前置条件](ffmpeg-tool/ffmpeg-tool.md#前置条件)。

## 使用

1. **文案需求**（提取抖音文案、语音转文字、仿写文案）→ 用 [文案技能包](copywriting/copywriting.md)。
2. **音频需求**（文案转口播音频、文字转语音）→ 用 [音频技能包](audio/audio.md)。
3. **视频需求**：
   - 混剪（多段素材拼一条、裁剪、转场、字幕、BGM）→ 用 [视频混剪](video/video-mix-edit/video-mix-edit.md)。
   - 数字人（对口型、数字人口播）→ 用 [数字人口播](video/digital-human/digital-human.md) 按「执行流程」逐步走（文案 → 口播音频 → 视频）。
   - 探店/美食 → [探店美食剪辑](video/shop-exploration/shop-exploration.md)；口播精剪 → [口播剪辑](video/koubo-edit/koubo-edit.md)。
   - 营销种草/带货 → [营销种草视频](video/marketing-promo/marketing-promo.md)。
   - 自动剪辑方案 → [自动剪辑专家](video/auto-editor/auto-editor.md)；爆款规划/复盘 → [短视频剪辑工厂](video/video-factory/video-factory.md)。
4. 所有命令以本目录（根 SKILL.md 所在目录）为工作目录执行。
