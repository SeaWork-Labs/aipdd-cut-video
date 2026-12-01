---
skill_id: avatar_video
name: Avatar Video
displayName: 数字人口播生成（数字人场景2）
version: 1.0.0
description: 数字人口播视频·场景2（数字人口播生成）：输入参考人声音频、参考角色图、参考场景图、口播文字稿，用 minimax h3 一步生成口播视频。口播文字稿可由 douyin-copywriter 生成、copywrite-rewrite 仿写。模型调用统一走 model-invoker。触发场景：数字人口播、数字人视频、形象视频、数字人生成、AI 主播视频、虚拟人、数字人带货、AI 主播。
---

# Avatar Video（数字人口播生成）

数字人口播视频的**场景2**（视频技能包·数字人口播子技能包）。所有模型调用通过 [model-invoker](../../../model-invoker/model-invoker.md) 执行，配置与调用规则以 model-invoker 为准。

## 输入

| 素材 | 形式 |
|---|---|
| 参考人声音频 | HTTPS URL（声音克隆） |
| 参考角色图 | HTTPS URL（人物形象） |
| 参考场景图 | HTTPS URL（画面背景/场景） |
| 口播文字稿 | 文本（直接提供，或先用 [douyin-copywriter](../../../copywriting/douyin-copywriter/douyin-copywriter.md) 生成 / [copywrite-rewrite](../../../copywriting/copywrite-rewrite/copywrite-rewrite.md) 仿写；如需口播音频可用 [text-to-speech](../../../audio/text-to-speech/text-to-speech.md) 生成） |

## 流程

一步调用 minimax h3 生成口播视频（多参考图 + 音频克隆 + 文字稿驱动）：

```bash
node model-invoker/scripts/invoke.js --platform aipdd --type video \
  --prompt "口播文字稿全文" \
  --model "ap-minimax-h3" \
  --images "https://example.com/参考角色图.png,https://example.com/参考场景图.png" \
  --audio-url "https://example.com/参考人声音频.wav"
```

- AIPDD 不可用时降级 `--platform newapi --model "minimax-h3"`；平台与模型名以所选平台实际为准（AIPDD 对应 `ap-minimax-h3`）。

- 命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上三级）为工作目录执行。
- 多参考图也可用重复 `--image` 参数（`--image A --image B`）；是否接受多图取决于所选模型（minimax h3 支持）。
- 文字稿较长时，先从用户提供的文件读取全文，再填入 `--prompt`。
- 如模型支持，可加 `--duration`、`--ratio`（如 `16:9`）等参数，视平台实际而定。

## 输出

- 口播视频 URL（`--type video` 结果）。
- 向用户报告：状态、使用的模型/后端、结果 URL。

## 注意事项

- 音频/图片参考必须为 HTTPS URL。
- 视频生成是异步任务，轮询等待完成，完成前不声称成功。
- 模型名以用户 NewAPI 平台实际提供的模型名为准（默认 `minimax-h3`，如平台模型名不同，使用用户确认的实际模型名）。
- 用户指定模型时必须用指定模型；未指定时先询问用户。
- 上游报错保留原始错误信息，不自动换模型重试。
