---
skill_id: lip_sync
name: Lip Sync Dubbing
displayName: 对口型配音（数字人场景1）
version: 1.0.0
description: 数字人口播视频·场景1（对口型配音）：输入口播文字稿、原始视频、参考人声音频，先用音频技能包 text-to-speech 基于参考人声音频与文字稿生成口播音频（IndexTTS），再用 LatentSync 将口播音频与原始视频合成为对口型视频。口播文字稿可由 douyin-copywriter 生成、copywrite-rewrite 仿写。模型调用统一走 model-invoker。触发场景：对口型、对口型配音、口型同步、视频配音、口播配音、替换口播、换口播、视频换声、AI 配音视频、口型驱动。
---

# Lip Sync Dubbing（对口型配音）

数字人口播视频的**场景1**（视频技能包·数字人口播子技能包）。所有模型调用通过 [model-invoker](../../../model-invoker/model-invoker.md) 执行，配置与调用规则以 model-invoker 为准。

## 输入

| 素材 | 形式 |
|---|---|
| 口播文字稿 | 文本（直接提供，或先用 [douyin-copywriter](../../../copywriting/douyin-copywriter/douyin-copywriter.md) 生成 / [copywrite-rewrite](../../../copywriting/copywrite-rewrite/copywrite-rewrite.md) 仿写） |
| 原始视频 | HTTPS URL |
| 参考人声音频 | HTTPS URL（用于声音克隆） |

## 流程

### 步骤1：生成口播音频（经音频技能包）

调用 [音频技能包](../../../audio/audio.md) 的 [text-to-speech](../../../audio/text-to-speech/text-to-speech.md) 子技能：基于参考人声音频 + 口播文字稿生成口播音频（IndexTTS 声音克隆 TTS），命令与参数见该子技能文档（`node model-invoker/scripts/invoke.js --platform aipdd --type audio ...`，AIPDD 无语音合成时用 `--platform newapi`）。

- 文字稿较长时，先从用户提供的文件读取全文，再填入 `--input`。
- 结果 JSON 中的 `url` 字段即口播音频地址，作为步骤2的输入。

### 步骤2：LatentSync 生成对口型视频

用口播音频 + 原始视频合成对口型视频：

```bash
node model-invoker/scripts/invoke.js --platform newapi --type video \
  --model "latentsync" \
  --video-url "https://example.com/原始视频.mp4" \
  --audio-url "https://example.com/口播音频.mp3"
```

LatentSync 当前仅 NewAPI 提供（AIPDD 视频模型清单无此模型），故走 `--platform newapi`，不降级选择。

`--audio-url` 填入步骤1生成的口播音频 URL（不是参考人声音频）。如模型支持，可加 `--duration`、`--ratio` 等参数，视平台实际而定。

## 输出

- 对口型视频 URL（`--type video` 结果）。
- 向用户报告：状态、使用的模型/后端、结果 URL。

## 注意事项

- 音频/视频参考必须为 HTTPS URL。
- 视频生成是异步任务，轮询等待完成，完成前不声称成功。
- 模型名以用户 NewAPI 平台实际提供的模型名为准（默认 `indextts` / `latentsync`，如平台模型名不同，使用用户确认的实际模型名）。
- 用户指定模型时必须用指定模型；未指定时先询问用户。
- 上游报错保留原始错误信息，不自动换模型重试。
