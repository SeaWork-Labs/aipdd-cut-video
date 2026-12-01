---
skill_id: audio
name: 音频技能包（AIPDD）
displayName: 音频技能包（AIPDD）
version: 1.1.0
description: 视频剪辑AI助手（AIPDD）音频技能包：口播音频制作——文案转音频（text-to-speech：基于 model-invoker 底座用语音合成（AIPDD 优先，其次 NewAPI IndexTTS）将口播文字稿合成为口播音频，支持参考人声音频克隆），为视频技能包（对口型配音、数字人口播、口播剪辑、种草等）提供音频素材，文案来源覆盖 douyin-copywriter 提取、copywrite-rewrite 改写或用户直接提供。模型算力统一由 model-invoker 底座提供，禁止自建模型配置。触发场景：文案转音频、文字转语音、口播音频、TTS、语音合成、生成口播音频、声音克隆、AI 配音、文字配音、解说配音。
---

# 音频技能包（Audio）

本目录为 视频剪辑AI助手（AIPDD）的**音频技能包**，本文件统筹本技能包内所有子技能：

| 子技能 | 文档 | 职责 | 触发词 |
|---|---|---|---|
| 文案转音频 | [text-to-speech](text-to-speech/text-to-speech.md) | 口播文字稿 → IndexTTS 口播音频（可选参考人声音频克隆），供对口型配音/数字人口播使用 | 文案转音频 / 文字转语音 / 口播音频 / TTS / 语音合成 |

**依赖关系**：文字稿可来自 [文案技能包](../copywriting/copywriting.md)（douyin-copywriter 提取 / copywrite-rewrite 改写）或用户直接提供；生成的音频供 [视频技能包](../video/video.md) 的 [对口型配音](../video/digital-human/lip-sync/lip-sync.md)、[数字人口播生成](../video/digital-human/avatar-video/avatar-video.md) 等使用。模型算力统一由 [model-invoker](../model-invoker/model-invoker.md) 底座提供，禁止自建模型配置。

## 通用约定

- 所有命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上一级）为工作目录执行。
- 音频生成是异步任务，轮询等待完成，完成前不声称成功；上游报错保留原始错误信息，不自动换模型重试。
