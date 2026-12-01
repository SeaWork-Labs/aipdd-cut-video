---
name: local-model-selector
displayName: 本地模型选择
description: 根据用户需求判断应使用哪个本地 AI 模型实现（Ollama 文本模型或 ComfyUI 图像模型），基于实际已安装模型列表进行关键词匹配；存在多个候选时列出选项让用户选择，无候选时给出安装建议。当用户未指定具体模型、询问用哪个模型、或不确定模型选择时使用本技能。触发词：用哪个模型、选模型、模型选择、不确定模型、推荐模型。
---

# 模型选择

## 工作流程

1. **获取实际模型列表**：只允许从实际安装的模型中匹配
2. **判断需求类型**：确定从哪个服务选模型
3. **关键词匹配**：按规则筛选候选
4. **决策**：唯一候选直接用 / 多候选让用户选 / 无候选给建议

## 1. 获取实际模型列表

```bash
# Ollama 文本模型
curl -s http://127.0.0.1:11434/api/tags

# ComfyUI 图像模型（checkpoint）
curl -s http://127.0.0.1:8188/object_info/CheckpointLoaderSimple
```

**禁止推荐列表中不存在的模型**；服务离线时执行主技能"服务检测"章节的诊断流程。

## 2. 需求类型判断

| 需求特征 | 服务 | 模型类型 |
|---|---|---|
| 对话、写作、总结、翻译、分析、代码、推理、嵌入 | Ollama | 文本模型 |
| 文生图、图生图、重绘、风格迁移 | ComfyUI | 图像模型 |

## 3. 关键词匹配规则

### Ollama 文本模型（匹配模型名）

| 需求类型 | 匹配关键词 |
|---|---|
| 通用对话/问答 | 无特殊关键词，通用模型均可，优先选较新/参数较大的 |
| 代码生成/编程辅助 | coder、code、codex |
| 数学/逻辑推理 | math、r1、reasoning、deepseek |
| 中文任务 | qwen、glm、yi、chatglm |
| 视觉/图像理解 | vision、vl、llava |
| 嵌入/向量化 | embed、bge、mxbai |
| 翻译 | 通用多语言模型 |

模型名无法判断用途时，用 `/api/show` 查看其描述与参数确认。

### ComfyUI 图像模型（匹配模型文件名）

| 需求类型 | 匹配关键词 |
|---|---|
| 写实人像/照片 | realistic、photoreal、realvis、juggernaut |
| 动漫/二次元 | anime、anything、animagine、counterfeit、meina |
| 3D/游戏/概念设计 | 3d、game、arcane、concept |
| 通用艺术创作 | dreamshaper、sd-xl、sdxl 基础模型 |
| 图生图/重绘 | 优先与源图风格匹配的模型，无法判断时用通用模型 |

## 4. 决策规则

- **唯一候选**：直接确定该模型，向用户说明选择理由，进入执行
- **多个候选**：列出全部候选（模型名 + 一句特点说明），用 AskUserQuestion 让用户选择；选项超过 4 个时按相关性排序取前 4 个展示，并在描述中说明其余候选
- **无候选**：反馈缺少适合的模型，给出安装建议（Ollama：`ollama pull <模型名>`；ComfyUI：下载 checkpoint 放入 `models/checkpoints`），询问用户是否安装后重试，或调整需求

## 5. 确认后执行

用户确认模型后，返回主技能 [../model-invoker.md](../model-invoker.md) 对应服务章节执行调用。
