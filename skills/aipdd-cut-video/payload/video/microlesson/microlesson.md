---
skill_id: microlesson
name: Microlesson（微课/课件视频自动成片）
displayName: 微课/课件视频自动成片
version: 1.0.0
description: 视频剪辑AI助手（AIPDD）视频技能包·微课/课件视频自动成片子技能：自动分析准备好的素材（PPT 课件、图片、文稿、视频任意组合）剪辑成带 AI 配音与字幕的 1920x1080 视频，并生成可在剪映专业版继续编辑的工程——PPT 页面渲染高清 PNG（PowerPoint COM）、逐片段旁白配音、画面+配音单段合成、绝对时间轴 SRT 字幕、版本感知剪映草稿（jy_draft：自动探测剪映 v5.9/v10.9/v11.2，基于真实 v11.2 模板纯标准库写出兼容草稿，不依赖 pyJianYingDraft）、ffmpeg 直接合成 MP4（与剪映版本无关）。触发场景：微课、课件视频、录课、精品课、PPT 转视频、图文转视频、自动成片、素材自动剪辑、带配音字幕的视频、课件讲解视频。
---

# Microlesson（微课/课件视频自动成片）

视频剪辑AI助手（AIPDD）**视频技能包·微课/课件视频自动成片子技能**：自动分析准备好的所有素材（PPT 课件、图片、文稿、视频等任意组合），自动剪辑成**带 AI 配音与字幕的 1920x1080 视频**，并同时交付：① 可直接播放的 MP4（ffmpeg 合成，**与剪映版本无关**，没装剪映也能导出）② 可在剪映专业版继续编辑的草稿工程（**版本感知**：自动探测 v5.9/v10.9/v11.2 并写出兼容草稿，基于真实 v11.2 模板、纯标准库、不依赖 pyJianYingDraft）。

与 [jianying-draft](../jianying-draft/jianying-draft.md) 的互补关系：jianying-draft 基于 pyJianYingDraft 库操作剪映草稿（故事板→草稿）；本子技能面向**图文素材 → 自动成片**（微课/录课场景），草稿生成走版本感知的 jy_draft（不依赖 pyJianYingDraft），两类草稿产物可互相打开编辑。

## 与双底座的分工

| 能力 | 通道 |
|---|---|
| AI 配音 | **默认统一走 [model-invoker](../../model-invoker/model-invoker.md)**（`--type audio`，AIPDD 优先、其次 IndexTTS；生成口播音频后作为片段配音）；edge-tts（`zh-CN-XiaoxiaoNeural` 等）为免费备选（用户明确选择时） |
| 字幕生成 | 按片段时长累计生成绝对时间轴 SRT（脚本内实现）；转写类能力统一走 model-invoker FunASR（curl 流程） |
| MP4 合成/单段合成/字幕烧录 | ffmpeg（脚本内实现，使用 `imageio-ffmpeg` 静态版或系统 FFmpeg）；其它本地媒体处理统一走 [ffmpeg-tool](../../ffmpeg-tool/ffmpeg-tool.md) 底座 |
| 剪映草稿生成 | 本子技能 jy_draft（版本感知，纯标准库） |

## 前置依赖

- **Windows 为主**（剪映草稿路径与 PowerPoint COM 依赖 Windows）；MP4 导出本身不依赖剪映。
- 剪映专业版 v5.9/v10.9/v11.2 任一版本（自动探测；没装也能导出 MP4，只是无草稿）。
- Python 3.10+；`pip install edge-tts pywin32 python-pptx requests`（配音/PPT 渲染/草稿箱）。
- ffmpeg 在 PATH（推荐 `imageio-ffmpeg` 完整静态版）。
- Microsoft PowerPoint 或 WPS（PPT 渲染为高清 PNG；素材不含 PPT 可跳过）。

## 核心流程

1. **分析素材**：扫描全部素材——PPT 用 `python-pptx` 读取每页文本/图片数，排除 Lorem ipsum/通用模板尾页，默认前 N 页或用户指定页码范围；图片/文稿按指定顺序与停留时长组织；视频直接接入时间轴。
2. **渲染课件图片（仅含 PPT 时）**：`win32com.client` 调用 PowerPoint COM 导出每页 1920x1080 PNG（**必须 Visible=True**，否则报错）。
3. **撰写/加载旁白**：每片段一段与画面一致的中文旁白，Python 列表形式写在脚本头部。
4. **AI 配音**：默认 model-invoker（AIPDD 优先，其次 IndexTTS 等）；edge-tts 免费备选。
5. **合成单段视频**：每片段 = 画面（PNG/图片/视频）+ 对应配音，画面停留 `max(最低时长, 配音时长 + 0.5s)`。
6. **生成字幕 SRT**：按导入视频时长 + 各片段时长累计，绝对时间轴 SRT（微软雅黑白字黑边）。
7. **生成剪映草稿（版本感知）**：`jy_draft.export_draft()` 先 `detect_jianying_version()` 探测本机剪映版本（扫描 `AppData\Local\JianyingPro\Apps\*` 或环境变量 `JY_VERSION`，回退 11.2.0）；基于 [draft_template_v11.json](references/draft_template_v11.json) 真实骨架写出 v10.9/v11.2 兼容工程（draft_content.json + draft_info.json + draft_meta_info.json + draft_settings + key_value.json）；纯标准库，不依赖 pyJianYingDraft。
8. **导出 MP4（主交付物）**：ffmpeg 拼接/合成各片段并烧录 SRT，输出 1920x1080、H.264+AAC、30fps；**完全不调用剪映**，任何版本（甚至没装）都能稳定产出。

## 使用方法

1. 复制 [build_microlesson.py](references/build_microlesson.py) 到项目工作目录（完整可运行示例：含真实旁白与页范围，可扩展为图片/文稿/视频混合素材）。脚本**不再写死任何绝对盘符**，所有路径/旁白/音色均可参数化。
2. 准备素材：把课件渲染为 `slides/slide_NN.png`（工作流第 2 步），旁白可用 `--slides-json` 传入外部 JSON（`[{"narration":..,"min_dur":..}, ...]`），或直接改脚本内示例 `SLIDES`。
3. 运行（用 CLI 覆盖默认值，默认工作目录为 `./microlesson_work`、素材目录为当前目录）：
   `python build_microlesson.py --title "我的微课" --import-video 素材/导入.mp4 --slides-json 素材/旁白.json [--voice zh-CN-XiaoxiaoNeural] [--ffmpeg /path/to/ffmpeg]`
   先跑 `--help` 查看全部参数；缺 ffmpeg/导入视频/幻灯片 PNG 时会给出明确报错而非直接崩溃。
4. 产出：`<outdir>/<主题>_成片.mp4`、`slides/slide_NN.png`、`tts_NN.mp3`、`clip_NN.mp4`、`subtitles.srt`、剪映草稿目录。

## 关键坑点

- **MP4 导出与剪映版本无关**：全程由 ffmpeg 完成，不调用剪映——全版本兼容的根基。
- **草稿兼容但非自动导出**：v10.9/v11.2 关闭 headless 自动导出；脚本只生成**可编辑草稿**，最终点"导出"需用户在剪映 GUI 手动操作（或直接用 ffmpeg MP4），两种产物时间轴一致。
- 草稿模板来自真实 v11.2 静态骨架，仅动态填充视频/字幕片段，保证 schema 100% 对齐，避免版本错配导致"草稿损坏/无法打开"。
- **PNG 不能直接做草稿片段**：先把每页渲染成带配音的 MP4，再作为 video 片段导入草稿。
- **SRT 路径不能带 Windows 盘符**：ffmpeg `subtitles` filter 用 `:` 作分隔符，`I:\...` 会被解析错；用工作目录相对路径 `subtitles=subtitles.srt`。
- PowerPoint COM 必须 `Visible=True`；版本探测失败默认按 11.2.0 写草稿（旧版打开提示升级，同样可用）。

## 注意事项

- 所有命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上两级）为工作目录执行。
- 旁白内容必须与画面一致，不虚构素材内容；素材分析结果先向用户汇报再进入生成。
- 配音默认走 model-invoker 统一底座；用户指定音色/模型时按指定执行。
