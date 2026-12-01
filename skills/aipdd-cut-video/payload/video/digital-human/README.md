# digital-human（数字人口播视频）

**数字人口播视频子技能包**，根目录 [digital-human.md](digital-human.md) 统筹所有子技能：

| 子技能包 | 目录 | 方式 |
|---|---|---|
| 场景1：对口型配音 | [lip-sync](lip-sync/lip-sync.md) | IndexTTS 生成口播音频 + LatentSync 对口型 |
| 场景2：数字人口播生成 | [avatar-video](avatar-video/avatar-video.md) | minimax h3 一步生成口播视频 |
| 文案生成（文案技能包，全技能包通用） | [douyin-copywriter](../../copywriting/douyin-copywriter/douyin-copywriter.md) | 为两种场景生成口播文字稿（抖音文案提取 + 语音转写） |
| 文案仿写（文案技能包，全技能包通用） | [copywrite-rewrite](../../copywriting/copywrite-rewrite/copywrite-rewrite.md) | 基于参考文案仿写新口播文字稿（NewAPI chat 通道） |
| 口播音频（音频技能包） | [text-to-speech](../../audio/text-to-speech/text-to-speech.md) | 口播文字稿 → IndexTTS 口播音频（声音克隆） |
| 模型算力 | [model-invoker](../../model-invoker/model-invoker.md) | 所有模型调用/配置/密钥的唯一通道（位于整个 视频剪辑AI助手技能包根目录） |

所有模型调用统一走 [model-invoker](../../model-invoker/model-invoker.md)，配置与调用规则以 model-invoker 为唯一权威；本技能包不维护任何模型配置。

## 部署

本目录是**数字人口播子技能包**，不能单独部署：文案/音频/模型底座（[douyin-copywriter](../../copywriting/douyin-copywriter/douyin-copywriter.md)、[text-to-speech](../../audio/text-to-speech/text-to-speech.md)、[model-invoker](../../model-invoker/model-invoker.md)）均位于**整个 视频剪辑AI助手技能包根目录**（本目录上三级）。部署时应复制整个 视频剪辑AI助手技能包（含三大技能包与 model-invoker）到 OpenClaw 的 workspace/skills 下。模型后端配置（AIPDD/NewAPI 地址与密钥，FunASR 与 AIPDD 共用密钥）通过 model-invoker 的 `scripts/configure.js` 完成，不要在本技能包内配置密钥。

douyin-copywriter 为 Python 采集脚本，额外需要 Python 3.10+ 及依赖（httpx、playwright），见其技能文档的「前置条件」。

## 使用

1. **获取文案**：用户没有文案时，提供抖音链接/视频 ID 由 [douyin-copywriter](../../copywriting/douyin-copywriter/douyin-copywriter.md) 提取口播文案（无字幕时语音转写兜底），或提供音频 URL 转写。
2. **询问是否 AI 仿写/改写**（必须询问）：需要 → [copywrite-rewrite](../../copywriting/copywrite-rewrite/copywrite-rewrite.md) 仿写新文案；不需要 → 用提取的文案原文。
3. **选择生成方式**：用户选择场景1（对口型配音）或场景2（数字人口播生成）；未指定时先询问。
4. **补齐要素生成**：按所选场景补齐素材（均为 HTTPS URL），经 model-invoker 生成口播视频。
