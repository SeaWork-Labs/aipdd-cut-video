---
skill_id: whiteboard_animation
name: Whiteboard Animation（白板手绘动画）
displayName: 白板手绘动画（SRT 字幕转动画）
version: 1.0.0
description: 视频剪辑AI助手（AIPDD）视频技能包·白板手绘动画子技能：把 SRT 字幕做成暖米黄纸张底的白板手绘动画——读字幕→输出配图策略→确认后经 model-invoker 调用 FLUX、Seedream 等文生图模型生成统一风格线稿（极简手绘、无文字、#F5EBD7 纸底）→按字幕叙事语义像素级标注分区（annotation.json：sequence/startMs/protectedRegions）→预览台调整→stream 连续笔迹渲染 MP4（起笔 ink→添彩 color，笔尖沿骨架/网格连续滑行落墨）→多幕合并。每步完成都须用户确认。触发场景：白板动画、白板视频、手绘视频、SRT 动画、字幕转动画、手绘动画、流式笔迹、白板手绘、SRT 白板。
---

# Whiteboard Animation（白板手绘动画）

视频剪辑AI助手（AIPDD）**视频技能包·白板手绘动画子技能**：把 SRT 字幕转成白板手绘动画——**编排**沿用分区遮罩揭示（按叙事顺序逐区域揭示、未开始区域完全隐藏、重叠用 `protectedRegions` 保护）；**画法**用流式笔迹（每区域在自己的允许掩码内，笔尖沿骨架/网格连续滑行落墨：起笔 ink → 添彩 color，权重 2:1），所有区域共享一张持久画布，已画完的区域保留。所有面向用户的说明、分镜、配置和界面文字必须使用中文。

## 与双底座的分工

| 能力 | 通道 |
|---|---|
| 线稿图生成（文生图） | **统一走 [model-invoker](../../model-invoker/model-invoker.md)**：`node model-invoker/scripts/invoke.js --platform aipdd --type image --prompt "<统一视觉规范+场景描述>" --model "<模型名>" --ratio "16:9"`；模型名以所选平台实际为准（AIPDD 如 ap-image-2.0，NewAPI 如 flux.1-dev、seedream-4.0；AIPDD 不可用时降级 `--platform newapi`） |
| 本地渲染（白板动画 MP4） | 本子技能脚本（stream_render/render_stream_whiteboard，依赖 opencv/numpy/av，由 [prepare_env.py](scripts/prepare_env.py) 建 `.venv` 隔离） |
| 多幕合并/素材处理 | 统一走 [ffmpeg-tool](../../ffmpeg-tool/ffmpeg-tool.md) 底座或本子技能 [merge_scenes.py](scripts/merge_scenes.py) |

## 默认实现参数

| 项目 | 默认要求 |
|---|---|
| 纸张背景 | 生成图使用暖米黄旧纸色 `#F5EBD7`；渲染时从原图距四角内缩取样染底，禁止纯白 |
| 画法 | 每区域 stream 连续笔迹：起笔 `ink`（铺线稿）→ 添彩 `color`（还原原色）；权重 ink:color = 2:1 |
| 笔迹路径 | `--ink-path grid`（网格，默认，稳）或 `skeleton`（骨架追踪，线稿清晰的插画更贴合） |
| 上色风格 | `--color-fill contour-wipe`（轮廓扫描，默认）或 `brush`（沿轨迹刷） |
| 未绘制区域 | 允许掩码 = 矩形 `region` 扣除「后续区域 + protectedRegions」；未开始区域完全隐藏 |
| 时长来源 | 每图 `sceneDurationMs` 来自该幕字幕时间跨度（建议 25–35 秒/幕） |
| 编辑框 | 预览台默认显示全部编号编辑框；编辑框不属于动画画面内容 |

## 统一出图视觉规范（强制，写入出图提示词）

- 极简手绘插图、纯素描草图风格（类似 Notion 克制涂鸦美学）；构图简洁、背景干净、大量留白、系列内线条/人物/配色一致。
- 米色纸张背景 `#F5EBD7`、深灰色草图线条；仅可用红/橙/蓝作少量概念性点缀；禁其它强调色、高饱和、复杂纹理。
- 人物/对象以简洁轮廓 + 少量线条 + 留白表达，强调关系/变化/核心概念。
- **绝对禁止**：场景源图中的任何文字/字母/数字/字体/标签；写实感、摄影细节、3D 效果、绘画质感；复杂场景、密集背景、高饱和画面。

## 工作流程（每步完成后必须停止并等待用户明确确认）

1. **读字幕、出策略（不生成图片）**：`python video/whiteboard-animation/scripts/parse_srt.py <字幕.srt> --target-sec 30 --min-sec 25 --max-sec 35` 解析为字幕条并建议分镜；输出配图策略（场景编号/核心表达/画面主体/字幕区间/sceneDurationMs）。→ 等确认。
2. **生成线稿**：经 model-invoker 文生图逐幕生成 16:9 暖米黄纸底线稿（提示词完整包含统一视觉规范）；下载保存为 `assets/whiteboard/<项目名>/scene-0N-<名称>.png`。→ 展示线稿等确认。
3. **标注 + 打开预览台**：先读字幕再看图、获取原图像素宽高，按"场景铺垫 → 关键人物/物体 → 动作冲突或变化 → 反应/结果"语义顺序标注，创建 `<图片名>.annotation.json`；创建完成后**立即**用默认浏览器打开 [preview.html](assets/preview.html) 并载入标注所在目录。→ 等确认。
4. **区域预览图**：`python video/whiteboard-animation/scripts/render_annotation_preview.py <图片> <标注> <输出>` 出编号/方向检查图，核对分区与叙事顺序一致、区域都在画布内、重叠主体用 protectedRegions 保护。→ 等确认。
5. **预览台调整并保存**：拖区域四边改 region、改名称/方向/开始结束（ms）与字幕、拖模块列表调顺序（自动重排 sequence）、按播放看揭示；保存写回 `.annotation.json`（含每区域 `subtitle`，`sceneDurationMs` 对齐到最后区域结束 +0.5s）。→ 等确认。
6. **命令行渲染成片**：`<ENV_PY> video/whiteboard-animation/scripts/render_stream_whiteboard.py <图片> <标注> <输出mp4> [手部素材png] [--ink-path grid|skeleton] [--color-fill contour-wipe|brush] [--total-ms <毫秒>]` 逐幕出全清 MP4，抽查开场/重叠中段/结尾三时间点。第 4 个参数可省略：默认取 `assets/drawing-hand.png`，该素材不存在或无法读取时脚本自动改用程序化笔尖（无需任何手部图片）。→ 等确认。
7. **多幕合并**（仅多幕）：`python video/whiteboard-animation/scripts/merge_scenes.py --inputs 幕1.mp4 幕2.mp4 --output final.mp4` 按顺序合并。→ 等最终确认。

环境准备（首次或缺依赖）：`python video/whiteboard-animation/scripts/prepare_env.py --check` 探测、`python video/whiteboard-animation/scripts/prepare_env.py` 建 `.venv` 并装 opencv-python/numpy/av。

## 标注与渲染规范（必须执行）

- **标注依据**：先读字幕再查看原图；缺任一项先索取，不得臆测。`sequence`/`startMs`/`label` 反映字幕事件先后，非画面位置顺序。
- **坐标**：原图坐标系整数像素 `x`/`y`/`width`/`height`，原点左上角；`canvas.width/height` 必须等于原图像素尺寸；禁止百分比/估算坐标。
- **模块字段**：`sequence`（从 1 连续）、`narrativeRole`（中文叙事作用）、`subtitle`（对应字幕文本）、`region`、`reveal`（direction/startMs/durationMs/maskPaddingPx/protectedRegions）、`handPath`。
- **时序**：同一幕各区域 `startMs` 依次进行（下一区域 = 上一区域 startMs+durationMs + 可选 100–300ms 呼吸）；区域内按 ink:color=2:1 切段；全部画完自动补到 sceneDurationMs，结尾至少停留 0.5 秒完整原图。
- **遮罩不变量**：在时间 t，模块仅显示其 reveal.startMs ≤ t 之后且不超过当前作画进度的像素；允许掩码 = 矩形 region 扣除全部后续模块 region 与 protectedRegions。
- `direction`/`handPath` 仅供预览台矩形代理演示；成片笔迹由 stream 自动生成，无需精调。

## 质量检查

- 首帧干净暖米黄纸底，无提前露线；canvas 与像素尺寸一致、region 整数像素且在画布内。
- sequence/startMs 与字幕事件一致；开场/重叠中段/全部完成后三时间点检查：未绘制模块不可见、保护区不漏出、最终帧完整。
- 笔尖贴近正在推进的笔迹；所有模块结束后停留 ≥ 0.5 秒完整原图；多幕合并后顺序/时长/字幕分镜一致。
- 需修改时先在预览台调整标注再渲染，不凭空反复出片。

## 注意事项

- 所有命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上两级）为工作目录执行；渲染类脚本用 `.venv` 解释器。
- 确认关卡：不得把"未回复""此前笼统授权""用户没有反对"视为确认；用户要求修改上一步时只重做该步，完成后再次等待确认。
- 唯一连带动作：标注 JSON 创建完成后必须立即自动打开预览台并载入目录，无需为该动作另行等确认。
- 用户明确说明笔杆文字是其标识并要求保留时，可自备含标识的手部素材 PNG 作为第 4 个参数传入；否则不传该参数（按无文字画面处理，缺素材时自动程序化笔尖）。
