---
skill_id: video
name: 视频技能包（AIPDD）
displayName: 视频技能包（AIPDD）
version: 2.4.0
description: 视频剪辑AI助手（AIPDD）视频技能包：视频成片全链路——混剪（video-mix-edit：2 条及以上素材按自然语言要求拼成一条）、数字人口播（digital-human：对口型配音 IndexTTS+LatentSync / 数字人口播生成 minimax h3）、探店美食剪辑（shop-exploration）、口播剪辑（koubo-edit）、营销种草视频（marketing-promo：A-roll/B-roll 30-180 秒种草成片）、自动剪辑专家（auto-editor：一键成片/长转短/批量混剪方案知识库）、短视频剪辑工厂（video-factory：综艺喜剧深读/爆款规划）、剪映草稿（jianying-draft：长视频/解说稿/故事板 → 剪映专业版草稿）、分镜剪辑（shot-edit：分镜脚本/多片段 → 时间线编排 + FFmpeg 工程 + 成片自检）、解说短视频创作（knowledge-video：16 模板视觉代码视频）、白板手绘动画（whiteboard-animation：SRT 字幕 → 白板手绘动画）、微课/课件视频自动成片（microlesson：PPT/图文素材 → AI 配音字幕视频 + 版本感知剪映草稿）、AI 短剧 Agent（drama-agent：引导下载部署开源 aipdd-drama-agent 短剧产线，Windows exe / macOS Apple 芯片 aarch64.dmg / macOS Intel x64.dmg 按系统匹配，SeaWork 等 MCP 客户端接入）。文案由文案技能包提供、口播音频由音频技能包提供，模型算力统一由 model-invoker 底座提供、本地媒体处理统一由 ffmpeg-tool 底座提供。触发场景：混剪、拼接视频、剪视频、数字人、对口型、口播剪辑、探店剪辑、美食视频、营销种草、带货短视频、自动剪辑、长转短、爆款、批量混剪、剪映、剪映草稿、解说视频、故事板、短剧剪辑、短剧成片、短剧自动化、DramaClaw、aipdd-drama-agent、MCP 接入、SeaWork、剧本到成片、分镜、分镜剪辑、分镜脚本、剪辑工程、知识科普、白板动画、手绘视频、微课、课件视频、录课、PPT 转视频。
---

# 视频技能包（Video）

本目录为 视频剪辑AI助手（AIPDD）的**视频技能包**，本文件统筹本技能包内所有子技能：

| 子技能 | 文档 | 职责 | 触发词 |
|---|---|---|---|
| 视频混剪 | [video-mix-edit](video-mix-edit/video-mix-edit.md) | 2 条及以上素材按自然语言要求混剪成一条（trim 裁剪、xfade 转场、去气口、字幕、BGM、结尾 CTA），本地 ffmpeg-tool 执行 | 混剪 / 拼接 / 合并 / 把这几段剪成一条 / 掐头去尾 / 转场 |
| 数字人口播 | [digital-human](digital-human/digital-human.md) | 两种场景：场景1 对口型配音（IndexTTS + LatentSync）、场景2 数字人口播生成（minimax h3） | 数字人 / 口播视频 / 对口型 / 口播文案 |
| └ 对口型配音（场景1） | [lip-sync](digital-human/lip-sync/lip-sync.md) | 口播文字稿 + 原始视频 + 参考人声音频 → 对口型视频 | 对口型 / 配音 / 口型同步 / 换口播 |
| └ 数字人口播生成（场景2） | [avatar-video](digital-human/avatar-video/avatar-video.md) | 参考人声音频 + 角色图 + 场景图 + 口播文字稿 → 口播视频 | 数字人口播 / 数字人生成 / 形象视频 |
| 探店美食剪辑 | [shop-exploration](shop-exploration/shop-exploration.md) | 探店素材 → 有节奏/有食欲/有转化力的短视频（机位清单、节奏公式、美食特效调色、配乐、字幕、多平台输出） | 探店 / 美食视频 / 探店剪辑 / 种草视频 / 美食调色 |
| 口播剪辑 | [koubo-edit](koubo-edit/koubo-edit.md) | 竖版口播原片 → 抖音风格成片（画面校正、语义剪辑、变速、动画包装、字幕、配乐、自检） | 口播剪辑 / 说话视频 / vlog / 去气口 / 口播字幕 |
| 营销种草视频 | [marketing-promo](marketing-promo/marketing-promo.md) | A-roll 叙事 + B-roll 插入 → 30-180 秒种草成片（转写→AI 选段脚本→本地剪辑→质量校验） | 营销种草 / 产品种草 / 带货短视频 / A-roll / B-roll |
| 自动剪辑专家 | [auto-editor](auto-editor/auto-editor.md) | 自动剪辑方案知识库：平台一键成片、工具自动重构、AI 长转短、批量混剪矩阵、工作流 SOP、版权合规 | 自动剪辑 / 一键成片 / 长转短 / 批量混剪 / 矩阵分发 |
| 短视频剪辑工厂 | [video-factory](video-factory/video-factory.md) | 高留存短视频规划：综艺/喜剧深读路线、爆款规划/复盘路线、0-2 秒钩子、留存分预测与修片循环 | 爆款 / 高完播 / 复盘 / 优化节奏 / 综艺剪辑 / 喜剧剪辑 |
| 剪映草稿 | [jianying-draft](jianying-draft/jianying-draft.md) | 长视频/解说稿/字幕/故事板 JSON → 剪映专业版草稿（片段编排、字幕、TTS 配音、BGM、草稿检查/修复、导出）；基于本地 pyJianYingDraft 库 | 剪映 / 剪映草稿 / 草稿生成 / 解说视频 / 电影解说 / 故事板 / 字幕配音 |
| 分镜剪辑 | [shot-edit](shot-edit/shot-edit.md) | 分镜脚本（每 shot 时长/顺序）+ 字幕 + 配音 + BGM → 时间线编排 + FFmpeg 工程（sh/bat）+ 剪辑看板 + 成片自检 + 风格模板 + 发布交接；纯标准库离线 | 分镜 / 分镜剪辑 / 分镜脚本 / 分镜表 / 短剧成片 / AI 短剧 / 剪辑工程 / 时间线 / 转场 / 字幕烧录 / 配音混音 / 竖屏 9:16 |
| 解说短视频创作 | [knowledge-video](knowledge-video/knowledge-video.md) | 16 模板视觉代码视频：brief/素材 → HTML 项目（可渲染）+ 逐帧文案 + TTS 配音 + 环境审计；渲染依赖 Hyperframes（可选） | 解说视频 / 知识科普 / 产品宣传视频 / 数据报告 / 模板视频 / 文字视频 / 社交卡片 |
| 白板手绘动画 | [whiteboard-animation](whiteboard-animation/whiteboard-animation.md) | SRT 字幕 → 暖米黄纸底白板手绘动画（文生图线稿 + 分区遮罩标注 + stream 连续笔迹渲染 + 多幕合并） | 白板动画 / 手绘视频 / SRT 动画 / 字幕转动画 / 流式笔迹 |
| 微课/课件视频 | [microlesson](microlesson/microlesson.md) | PPT/图文素材 → AI 配音+字幕 1920x1080 视频 + 版本感知剪映草稿（v5.9/v10.9/v11.2 兼容，纯标准库） | 微课 / 课件视频 / 录课 / PPT 转视频 / 图文转视频 / 自动成片 |
| AI 短剧 Agent | [drama-agent](drama-agent/drama-agent.md) | 引导下载部署开源 aipdd-drama-agent（短剧产线 + MCP）：按 OS/CPU 匹配安装包（Windows exe / macOS Apple 芯片 aarch64.dmg / macOS Intel x64.dmg），接入 SeaWork / Claude Code / Cursor / Codex 实现短剧创作自动化 | 短剧自动化 / DramaClaw / MCP 接入 / SeaWork 接入 / 剧本到成片 / 画布 |

**依赖关系**：口播文字稿由 [文案技能包](../copywriting/copywriting.md) 提供（[douyin-copywriter](../copywriting/douyin-copywriter/douyin-copywriter.md) 提取 / [copywrite-rewrite](../copywriting/copywrite-rewrite/copywrite-rewrite.md) 改写）；口播音频由 [音频技能包](../audio/audio.md) 提供（[text-to-speech](../audio/text-to-speech/text-to-speech.md) 文案转音频）；模型算力统一由 [model-invoker](../model-invoker/model-invoker.md) 底座提供、本地媒体处理统一由 [ffmpeg-tool](../ffmpeg-tool/ffmpeg-tool.md) 底座提供，禁止技能内自建模型配置与自写 FFmpeg 调用。

## 技能选择指引

1. **混剪需求**（多段素材拼一条、裁剪、转场、字幕、BGM）→ 用 [video-mix-edit](video-mix-edit/video-mix-edit.md)。
2. **数字人口播需求**（对口型、数字人口播）→ 用 [digital-human](digital-human/digital-human.md)，按其中「执行流程」逐步走。
3. **探店/美食类** → [shop-exploration](shop-exploration/shop-exploration.md)；**口播原片精剪** → [koubo-edit](koubo-edit/koubo-edit.md)。
4. **营销种草/带货**（A-roll/B-roll 素材）→ [marketing-promo](marketing-promo/marketing-promo.md)。
5. **自动剪辑方案**（一键成片/长转短/批量混剪/平台工具选型）→ [auto-editor](auto-editor/auto-editor.md)。
6. **爆款规划/复盘/综艺喜剧二创** → [video-factory](video-factory/video-factory.md)。
7. **剪映草稿需求**（生成剪映工程/解说视频草稿、草稿检查修复、字幕配音草稿）→ [jianying-draft](jianying-draft/jianying-draft.md)。
8. **分镜剪辑需求**（分镜脚本/多片段编排成片、时间线/转场/字幕烧录/混音工程、成片自检/模板/发布交接）→ [shot-edit](shot-edit/shot-edit.md)。
9. **解说短视频创作**（产品宣传/数据报告/知识科普等模板视频）→ [knowledge-video](knowledge-video/knowledge-video.md)；**SRT 字幕转白板手绘动画** → [whiteboard-animation](whiteboard-animation/whiteboard-animation.md)。
10. **微课/课件视频**（PPT/图文素材自动成片 + 配音字幕 + 剪映草稿）→ [microlesson](microlesson/microlesson.md)。
11. **短剧创作自动化**（整条剧本→分镜→生成→合成产线、外部 Agent/MCP 驱动、需要下载部署 aipdd-drama-agent 桌面版）→ [drama-agent](drama-agent/drama-agent.md)。
12. 需要文案/音频素材时，先经 [文案技能包](../copywriting/copywriting.md) / [音频技能包](../audio/audio.md) 准备。

## 通用约定

- 所有命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上一级）为工作目录执行。
- 模型调用统一走 [model-invoker](../model-invoker/model-invoker.md)：`node model-invoker/scripts/invoke.js ...`（通道优先级 AIPDD → NewAPI → 本地 ComfyUI → 宿主内置 → ImageGen；语音转写走 FunASR curl 流程）；本地媒体处理统一走 [ffmpeg-tool](../ffmpeg-tool/ffmpeg-tool.md)：`python ffmpeg-tool/scripts/video_auto_editor.py ...`。
- 参考音频/视频/图片必须为 HTTPS URL；异步任务轮询等待完成，完成前不声称成功。
