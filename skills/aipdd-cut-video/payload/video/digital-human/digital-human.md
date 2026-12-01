---
skill_id: digital_human
name: 数字人口播视频（AIPDD）
displayName: 数字人口播视频（AIPDD）
version: 1.0.0
description: 数字人口播视频技能包（视频技能包子技能）：两种场景由用户选择其一——对口型配音（音频技能包 text-to-speech 生成口播音频 + LatentSync 对口型）与数字人口播生成（minimax h3）；口播文字稿由文案技能包 douyin-copywriter 生成（抖音视频文案提取、语音转写）、copywrite-rewrite 仿写（基于参考文案二创）；口播音频由音频技能包 text-to-speech 生成（IndexTTS）；模型算力统一由公共底座 model-invoker 提供，禁止自建模型配置。触发场景：数字人、数字人口播、对口型配音、口播视频、数字人视频、口播文案、抖音文案、文案仿写、语音转写。
---

# Digital Human（数字人口播视频）

本目录即视频技能包的**数字人口播子技能包**，**本文件统筹本技能包内所有子技能**；口播文字稿由 [文案技能包](../../copywriting/copywriting.md) 提供（[douyin-copywriter](../../copywriting/douyin-copywriter/douyin-copywriter.md) 提取 / [copywrite-rewrite](../../copywriting/copywrite-rewrite/copywrite-rewrite.md) 改写）、口播音频由 [音频技能包](../../audio/audio.md) 的 [text-to-speech](../../audio/text-to-speech/text-to-speech.md) 生成、模型算力由公共底座 [model-invoker](../../model-invoker/model-invoker.md) 提供（均位于整个 视频剪辑AI助手技能包根目录，即本目录上三级）。

| 子技能包 | 文档 | 职责 |
|---|---|---|
| 场景1：对口型配音 | [lip-sync](lip-sync/lip-sync.md) | 口播文字稿 + 已有视频 + 参考人声音频 → [text-to-speech](../../audio/text-to-speech/text-to-speech.md) 口播音频 → LatentSync 对口型视频 |
| 场景2：数字人口播生成 | [avatar-video](avatar-video/avatar-video.md) | 参考人声音频 + 角色图 + 场景图 + 口播文字稿 → minimax h3 口播视频 |
| 文案（文案技能包） | [douyin-copywriter](../../copywriting/douyin-copywriter/douyin-copywriter.md) / [copywrite-rewrite](../../copywriting/copywrite-rewrite/copywrite-rewrite.md) | 为两种场景生成/改写口播文字稿（抖音视频文案提取、语音转写、爆款文案仿写） |
| 口播音频（音频技能包） | [text-to-speech](../../audio/text-to-speech/text-to-speech.md) | 口播文字稿 → IndexTTS 口播音频（声音克隆） |
| 模型算力 | [model-invoker](../../model-invoker/model-invoker.md) | 所有模型调用/配置/密钥的唯一通道（AIPDD 第一优先、NewAPI、FunASR 等），位于整个技能包根目录，禁止本技能包内自建模型配置 |

**两种场景由用户选择其一**；口播文字稿由 [douyin-copywriter](../../copywriting/douyin-copywriter/douyin-copywriter.md) 生成、[copywrite-rewrite](../../copywriting/copywrite-rewrite/copywrite-rewrite.md) 仿写，口播音频由 [text-to-speech](../../audio/text-to-speech/text-to-speech.md) 生成（均位于整个技能包根目录，全技能包通用）；模型算力由 [model-invoker](../../model-invoker/model-invoker.md) 提供——配置、密钥、调用约定一律以 model-invoker 为唯一权威。

## 执行流程

### 第1步：获取口播文案

- 用户**已有文案** → 直接使用。
- 用户**没有文案** → 提供抖音链接/视频 ID，用 [douyin-copywriter](../../copywriting/douyin-copywriter/douyin-copywriter.md) 提取口播文案（API 字幕优先，无字幕时原声直链转写兜底）；提供音频 URL/平台文件 ID 可转写为文字稿。

### 第2步：询问是否 AI 仿写/改写（必须询问，不得跳过）

- 用户**需要** → 用 [copywrite-rewrite](../../copywriting/copywrite-rewrite/copywrite-rewrite.md) 基于参考文案（第1步提取的文案或用户提供的文案）仿写新口播文字稿。
- 用户**不需要** → 直接使用第1步获取的文案原文。

### 第3步：询问用户选择哪种生成方式（用户未指定时必须询问，不得替用户决定）

- 用户已有现成视频素材 → 推荐场景1（对口型配音）。
- 用户只有角色图 / 场景图 → 推荐场景2（数字人口播生成）。

### 第4步：补齐要素并生成

- 场景1：口播文字稿 + 原始视频 + 参考人声音频（补齐视频与音频，口播音频由 [text-to-speech](../../audio/text-to-speech/text-to-speech.md) 生成，按 [lip-sync](lip-sync/lip-sync.md) 执行）。
- 场景2：口播文字稿 + 参考人声音频 + 参考角色图 + 参考场景图（补齐音频与图片，按 [avatar-video](avatar-video/avatar-video.md) 执行）。
- 缺少要素时向用户索要对应素材（音频/视频/图片均为 HTTPS URL）。

### 第5步：汇总报告

完成后报告：使用的方式、模型/后端、生成结果 URL。

## 通用约定

- 所有模型调用通过 model-invoker 执行：`node model-invoker/scripts/invoke.js ...`，命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上三级）为工作目录。
- 参考音频/视频/图片必须为 HTTPS URL（model-invoker 约定）。
- 视频/音频生成是异步任务，轮询等待完成，完成前不声称成功。
- 模型名以用户 NewAPI 平台实际提供的模型名为准（本技能包默认 `indextts` / `latentsync` / `minimax-h3`，如平台模型名不同，使用用户确认的实际模型名）。
- 语音转写（FunASR）统一走 model-invoker 的 curl 流程（见底座文档「FunASR 转写与字幕（curl 流程）」）；douyin-copywriter（文案技能包）使用 Python 采集脚本时不包含任何模型调用；文案仿写（chat）统一走 model-invoker 的 `--platform aipdd --type chat`（AIPDD 不可用时降级 `--platform newapi`）；口播音频统一走 model-invoker 的 `--platform aipdd --type audio`（AIPDD 无语音合成时降级 `--platform newapi` IndexTTS，见 [text-to-speech](../../audio/text-to-speech/text-to-speech.md)）。
- 用户指定模型时必须用指定模型；未指定时先询问用户，不静默选择收费模型。
- 上游报错保留原始错误信息，不自动换模型重试。
