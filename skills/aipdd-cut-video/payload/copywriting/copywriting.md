---
skill_id: copywriting
name: 文案技能包（AIPDD）
displayName: 文案技能包（AIPDD）
version: 1.1.0
description: 视频剪辑AI助手（AIPDD）文案技能包：覆盖口播文字稿全链路——抖音文案提取（douyin-copywriter：抖音视频文案提取、语音转写、字幕生成）与文案改写（copywrite-rewrite：基于参考文案仿写新口播文字稿）。全技能包通用，供音频技能包（文案转音频）、视频技能包（数字人/混剪/口播剪辑/探店/种草等）使用；模型算力统一由 model-invoker 底座提供，禁止自建模型配置。触发场景：提取抖音文案、抖音转文字、语音转写、音频转写、仿写文案、文案二创、改写口播稿、生成口播文字稿、视频文案提取、口播文案。
---

# 文案技能包（Copywriting）

本目录为 视频剪辑AI助手（AIPDD）的**文案技能包**，本文件统筹本技能包内所有子技能：

| 子技能 | 文档 | 职责 | 触发词 |
|---|---|---|---|
| 抖音文案提取 | [douyin-copywriter](douyin-copywriter/douyin-copywriter.md) | 抖音视频文案提取（API 字幕优先，model-invoker FunASR curl 转写兜底）、通用语音转写（音频 URL/平台文件 ID） | 提取抖音文案 / 抖音转文字 / 语音转文字 / 音频转写 |
| 文案改写 | [copywrite-rewrite](copywrite-rewrite/copywrite-rewrite.md) | 基于参考文案仿写新口播文字稿（保留爆款结构与风格，AIPDD chat 通道，不可用时降级 NewAPI） | 仿写文案 / 文案二创 / 改写口播稿 / 模仿文案风格 |

**文案技能为全技能包通用能力**：不限于数字人场景，混剪等任何技能需要口播文字稿/抖音文案/语音转写/文案仿写时均可直接调用。生成的文字稿可流入 [音频技能包](../audio/audio.md)（文案转音频）或 [视频技能包](../video/video.md)（数字人口播/混剪/种草等）。

## 工作流

1. 用户给抖音链接/视频 ID → 用 [douyin-copywriter](douyin-copywriter/douyin-copywriter.md) 提取口播文案；用户给音频 URL/平台文件 ID → 直接转写为文字稿。
2. 询问是否需要仿写/改写（必须询问，不得跳过）→ 需要则用 [copywrite-rewrite](copywrite-rewrite/copywrite-rewrite.md) 仿写新文案。
3. 文案交付后，按需进入 [音频技能包](../audio/audio.md)（转口播音频）或 [视频技能包](../video/video.md)（数字人口播/混剪）继续制作。

## 通用约定

- 所有命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上一级）为工作目录执行。
- 转写算力统一走 [model-invoker](../model-invoker/model-invoker.md) 的 FunASR curl 流程（见底座文档「FunASR 转写与字幕（curl 流程）」）；仿写统一走 AIPDD `chat` 通道（AIPDD 不可用时降级 NewAPI），禁止自建模型配置。
