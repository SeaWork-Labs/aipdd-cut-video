---
name: local-workflow-planner
displayName: 本地工作流规划
description: 当用户想用本地 AI 解决某个具体任务（出图、修图、放大、视频生成等）但不确定用什么大模型、有没有现成工作流、自己电脑能否跑得动时，帮助分析模型方案与可用工作流，询问显卡/内存/硬盘后进行硬件可行性评估，用户确认方案后下载工作流并登记。当用户问"这个需求怎么做/有没有现成工作流/我的电脑跑得动吗/帮我下载工作流"时使用本技能。触发词：工作流规划、有没有现成工作流、电脑跑得动吗、硬件评估、下载工作流、模型方案。
---

# 工作流方案规划

## 使用场景

- 用户提出具体图像/视频任务，不确定用什么模型或工作流
- 用户想确认自己的电脑能否运行某类模型
- 用户确认方案后需要下载并登记工作流

## 工作流程

1. **分析任务**：判断任务类型，给出候选模型方案
2. **研究工作流**：本地已登记 → 服务内查询 → 线上社区
3. **硬件评估**：询问显卡/内存/硬盘，判定能否运行及运行参数
4. **确认方案**：与用户确认模型 + 工作流 + 运行参数
5. **下载登记**：下载工作流文件，登记到 config.json 并反馈

## 1. 分析任务与模型方案

| 任务类型 | 推荐模型方向 | 显存需求参考 |
|---|---|---|
| 通用文生图 | SD 1.5 系 / SDXL 系 | 4GB+ / 8GB+ |
| 动漫/二次元 | Anime 系（anime、anything 等） | 4GB+ |
| 写实照片/人像 | realistic 系（juggernaut、realvis 等） | 8GB+ |
| 图生图/重绘 | 与源图风格匹配的底模 | 4GB+ |
| 局部修复/去水印 | SD 1.5/SDXL + 修复工作流 | 6GB+ |
| 超分放大 | Upscale 放大模型 | 4GB+ |
| ControlNet 控制 | 底模 + ControlNet 节点 | 8GB+ |
| LoRA 定制 | 底模 + LoRA 文件 | 4GB+ |
| FLUX 生成 | FLUX.1-dev / FLUX.1-schnell | 12GB+（fp8 量化 8GB+） |
| 视频生成 | Wan / AnimateDiff 等 | 16GB+（量化可降低） |

只给方向，不承诺已安装；最终模型名仍由"模型选择"子技能按实际已安装列表确认。

## 2. 研究工作流（按优先级）

1. **本地登记表**：查 config.json 的 `workflows` 数组，是否已有用途匹配的工作流
2. **服务在线查询**：`GET /api/userdata?dir=workflows`（`dir` 为查询参数，见主技能 [../reference.md](../reference.md)）
3. **本地模板**：`<working_dir>/templates/*.json`（ComfyUI 自带官方模板）
4. **线上社区**（本地无匹配时）：
   - ComfyUI 官方示例：GitHub `ComfyUI/ComfyUI` 的 templates/examples
   - 社区站点：Civitai、OpenArt、comfyworkflows.com、Reddit r/comfyui
   - 检索词：`<任务类型> comfyui workflow`

下载前检查工作流是否依赖自定义节点；缺节点时提示用户先安装对应节点包，否则运行会报错。

## 3. 硬件评估

### 必问三项（用户未主动提供时逐项询问）

1. **显卡型号**（决定显存大小与算力）
2. **内存大小**
3. **硬盘剩余空间**

### 判定参考

| 配置 | 可运行范围 |
|---|---|
| 4GB 显存 | SD 1.5 系（建议 `--lowvram`） |
| 6-8GB 显存 | SDXL 系（`--medvram` / `--lowvram`） |
| 12GB+ 显存 | SDXL 流畅、FLUX fp8 量化 |
| 16GB+ 显存 | FLUX 全精度、入门视频生成 |
| 内存 8GB | 最低要求，仅 SD 1.5 |
| 内存 16GB | 推荐，SDXL 及以上 |
| 内存 32GB | 视频生成/大型模型流畅 |
| 硬盘 | 单模型 2-15GB，建议预留 50GB+ |

### 结论输出

明确给出三选一结论并附理由与建议：

- **能跑**：给出推荐运行参数
- **降级可跑**：量化模型（fp8/GGUF）、追加 `--lowvram`/`--medvram` 启动参数（改 config.json 的 `startup.command`）、降低分辨率/步数
- **跑不动**：说明瓶颈（显存/内存/硬盘），给出升级建议或改用线上方案

## 4. 确认方案

用 AskUserQuestion 与用户确认：候选模型、工作流来源、运行参数。**用户确认后才允许下载。**

## 5. 下载与登记

- 下载目标：`<working_dir>/user/default/workflows/`（用户工作流）或 `<working_dir>/templates/`（模板）

```bash
curl -L -o <目标路径>/<文件名>.json "<工作流 URL>"
```

- 下载后调用"服务发现"子技能的"发现 ComfyUI 工作流"流程，提取元信息登记到 config.json 的 `workflows` 数组
- 缺少模型文件时，按"模型选择"子技能的建议将模型放入 `models/checkpoints`
- 反馈：下载位置、工作流用途、登记结果

## 更新后

返回主技能 [../model-invoker.md](../model-invoker.md) 继续执行用户需求。
