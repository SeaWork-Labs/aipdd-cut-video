---
skill_id: copywrite_rewrite
name: Copywrite Rewrite
displayName: 文案改写（爆款仿写）
version: 1.0.0
description: 视频剪辑AI助手（AIPDD）文案技能包·文案改写子技能（全技能包通用，数字人、混剪等所有技能可用）：基于参考文案仿写出新口播文字稿（保留爆款结构与口语化风格），参考文案可直接提供或来自 douyin-copywriter 提取的抖音口播文案，仿写结果供数字人场景及通用文案需求使用。所有模型调用统一走 model-invoker 的 chat 通道（AIPDD 优先，不可用时降级 NewAPI），禁止自建模型配置或替代方案。触发场景：仿写文案、爆款文案仿写、改写口播稿、模仿抖音文案风格、文案二创、生成口播文字稿、改写文案、文章仿写。
---

# Copywrite Rewrite（文案仿写）

视频剪辑AI助手（AIPDD）**文案技能包·文案改写子技能**（全技能包通用，数字人、混剪等所有技能可用）：基于参考文案仿写出新的口播文字稿，为 [对口型配音](../../video/digital-human/lip-sync/lip-sync.md)、[数字人口播生成](../../video/digital-human/avatar-video/avatar-video.md) 等场景提供文案。参考文案可直接提供，或来自 [douyin-copywriter](../douyin-copywriter/douyin-copywriter.md) 提取的抖音口播文案。所有模型算力统一通过 [model-invoker](../../model-invoker/model-invoker.md) 调用（AIPDD `chat` 通道，不可用时降级 NewAPI），本技能**不含任何模型调用实现**，不维护密钥。

## 输入

| 输入 | 说明 |
|---|---|
| 参考文案 | 文本（直接提供，或从 douyin-copywriter 输出文件读取，支持多条） |
| 仿写要求 | 主题/卖点、风格倾向、数量、字数限制（可选；未提供时默认：保持参考文案风格、仿写 1 条、不限字数） |

## 流程

### 步骤1：准备参考文案

- 用户直接提供参考文案文本。
- 参考文案来自 douyin-copywriter 时，从其输出文件读取：`~/抖音下载/<搜索关键字>/*.txt`（口播文案部分）。
- 参考文案支持多条，越多风格还原越准；将多条文案依次填入「仿写提示词模板」。
- **可选**：参考文案较多（如 douyin-copywriter 批量提取）需要择优/去重时，可用 model-invoker 向量嵌入计算与目标主题的相似度，挑最贴近的若干条作为仿写基准（建议配 `--output outputs/emb.json` 把全量向量落盘、stdout 只回摘要，相似度基于落盘向量自行计算）：`node model-invoker/scripts/invoke.js --platform aipdd --type embeddings --model "ap-qwen3-embedding:0.6b" --input '[...]' --output outputs/emb.json`。
- 用户未提供仿写要求时，按默认要求执行：保持参考文案风格、仿写 1 条、不限字数。

### 步骤2：构造仿写提示词

按以下模板将参考文案与仿写要求填入：

```
你是资深短视频口播文案写手。请基于参考文案，仿写 1 条新口播文案。
要求：
- 保留参考文案的爆款结构（钩子 → 痛点 → 解决方案 → 行动号召）与口语化、情绪化风格
- 主题/卖点：<用户提供的主题/卖点>
- 风格倾向：<可选>
- 字数限制：<可选>

参考文案：
【参考文案1】
<文案内容>

【参考文案2】
<文案内容>
```

### 步骤3：调用 model-invoker 生成

```bash
node model-invoker/scripts/invoke.js --platform aipdd --type chat \
  --input "<仿写提示词全文>" \
  --model "<模型名>"
```

- 命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上两级）为工作目录执行。
- 提示词较长时，先写入本地文件再读取全文填入 `--input`。
- 模型名：用户指定时必须用指定模型；未指定时先询问用户，不静默选择收费模型。

### 步骤4：输出与迭代

- 将生成结果整理为口播文字稿（去掉模型说明性文字，保留文案正文）。
- 用户可要求调整语气/长度/数量/卖点后重新调用；多轮迭代时在模板中补充上轮文案的不足点。

## 输出

- 新口播文字稿（文本）。
- 向用户报告：使用的模型/后端、仿写依据（参考文案来源）。

## 注意事项

- 模型调用统一走 model-invoker AIPDD `chat` 通道（AIPDD 不可用时降级 `--platform newapi`），不自行调用其他对话服务。
- 用户指定模型时必须用指定模型；未指定时先询问用户，不静默选择收费模型。
- 上游报错保留原始错误信息，不自动换模型重试。
- 参考文案仅用于本次仿写，不写入任何配置文件。
- 仿写结果是否直接用于场景1/2，由用户确认后再进入视频生成流程。
