---
skill_id: douyin_copywriter
name: Douyin Copywriter
displayName: 抖音文案提取（语音转写仿写）
version: 1.0.0
description: 视频剪辑AI助手（AIPDD）文案技能包·抖音文案提取子技能（全技能包通用，数字人、混剪等所有技能可用）：抖音视频文案提取（Playwright 拦截详情 API，API 字幕优先，model-invoker FunASR 转写兜底）、通用语音转写（音频 URL/平台文件 ID）。所有转写算力统一走公共底座 model-invoker 的 FunASR 后端，禁止自建模型配置或替代转写方案。触发场景：提取抖音文案、抖音口播提取、抖音视频转文字、抖音字幕提取、扒抖音文案、语音转文字、音频转写、录音转写、音频字幕生成、生成口播文字稿、视频文案提取。
---

# Douyin Copywriter（口播文字稿生成）

视频剪辑AI助手（AIPDD）**文案技能包·抖音文案提取子技能**（全技能包通用，数字人、混剪等所有技能可用）：为 [对口型配音](../../video/digital-human/lip-sync/lip-sync.md)、[数字人口播生成](../../video/digital-human/avatar-video/avatar-video.md) 等场景**生成口播文字稿**——从抖音视频提取口播文案（API 字幕优先，model-invoker FunASR 转写兜底），或将任意语音/音频转写为文字稿。所有模型算力（FunASR 转写）统一通过 [model-invoker](../../model-invoker/model-invoker.md) 调用，本技能**不含任何模型调用实现**，不维护密钥。

| 场景 | 输入 | 流程 |
|------|------|------|
| 🎬 抖音视频 | 抖音链接 / video_id | 获取视频信息（Playwright 拦截详情 API）→ 下载视频 → 提取口播文案（API 字幕优先，model-invoker FunASR 转写兜底） |
| 🎙️ 语音转写 | 音频 URL / 平台文件 ID | model-invoker FunASR 任务（转写文本，可生成 SRT/VTT 字幕） |

## 前置条件

- Python 3.10+，依赖 httpx、playwright（macOS 新版系统 Python 受 PEP 668 保护，推荐虚拟环境；虚拟环境建在子技能目录内，命令仍以技能包根目录为工作目录）：
  ```
  cd copywriting/douyin-copywriter && python3 -m venv .venv
  cd copywriting/douyin-copywriter && .venv/bin/pip install -r requirements.txt
  ```
  之后以技能包根目录为工作目录，用 `copywriting/douyin-copywriter/.venv/bin/python copywriting/douyin-copywriter/scripts/douyin_fetch.py <命令>` 运行（下文 `python` 请替换为 `copywriting/douyin-copywriter/.venv/bin/python`）。
- Playwright（`detail` 命令默认方案）：系统已装 Chrome 时无需下载 chromium（脚本自动使用 channel=chrome）；否则执行 `copywriting/douyin-copywriter/.venv/bin/playwright install chromium`。
- FunASR API Key 与 AIPDD 共用，统一由 **model-invoker** 配置：`echo '{"platform":"aipdd","baseUrl":"https://api.aipdd.work","apiKey":"sk-xxx"}' | node model-invoker/scripts/configure.js`，或环境变量 `AIPDD_API_KEY`（config.json 优先、环境变量兜底）。获取指引：注册 app.aipdd.work，进入【全局设置-API Key 管理】生成 API Key。
- **API Key 是转写的唯一前提**：转写引擎唯一（model-invoker FunASR curl 流程），**没有**本地模型或其他替代方案。缺少 Key 时唯一做法是让用户配置 Key 后重试，不要寻找替代转写工具。
- FunASR 平台账户有余额（按音频实际秒数计费，约 100 AWcoin/秒，以平台能力目录为准）。
- 音频提交需公网 URL（支持 `audio/*`，最长 3600 秒）或平台文件 ID；不接受本地文件路径。

## 目录结构

```
douyin-copywriter/
├── douyin-copywriter.md   ← 技能定义（本文件）
├── requirements.txt       ← 依赖清单（httpx、playwright）
├── config.json            ← 采集参数（输出目录、筛选规则等；不含任何密钥）
└── scripts/
    └── douyin_fetch.py    ← 采集主脚本（纯采集，不含模型调用）
```

## 🔒 数据流向与安全说明

**全部网络请求清单（无其他出站端点）**：

| 目标 | 用途 | 发送内容 |
|------|------|----------|
| `v.douyin.com` / `www.douyin.com` | 短链接解析、视频详情拦截 | 用户提供的链接、浏览器 UA |
| 详情 API 返回的视频/字幕直链 | 下载视频、字幕 | 仅 GET 下载请求 |
| `api.aipdd.work`（FunASR 平台，经 model-invoker 的 curl 流程调用） | 转写任务创建/轮询/取结果 | 音频 URL（或平台 fileId）、任务参数、API Key 请求头 |

- **数据外发**：仅向 FunASR 平台提交音频 URL/fileId 与任务参数（转写由平台远程完成）；不发送用户提示词原文，不收集诊断/遥测数据。
- **转写计费**：FunASR 转写按音频秒数计费（AWcoin），提交音频即创建计费任务；使用本技能即视为知悉并同意音频将提交至 FunASR 平台完成转写，无需另行询问。
- **无远程代码**：本技能为纯文本 Python 脚本，无二进制、无动态执行（eval/exec）、无自更新机制；升级仅通过重新安装技能包完成。
- **依赖来源**：`httpx`/`playwright` 均来自 PyPI 官方源；playwright 内含浏览器驱动二进制；无其他依赖。
- **本地文件**：仅写入输出目录（`~/抖音下载` 或 config 指定目录）；不读取、不修改其他文件。

## AI 操作指引

> ⚠️ **强制约束（最高优先级，必须无条件遵守）**：
> 1. 转写引擎唯一：所有转写必须通过 model-invoker 的 FunASR **curl 流程**完成（创建任务 → 轮询 → 取结果三步，见 [model-invoker.md「FunASR 转写与字幕（curl 流程）」](../../model-invoker/model-invoker.md)）；
> 2. **禁止**使用本地 Whisper、其他本地模型、其他在线转写服务等任何替代方案；
> 3. 提示「缺少 FunASR API Key」时唯一动作：请用户配置 model-invoker 的 AIPDD 密钥（`echo '{"platform":"aipdd","baseUrl":"https://api.aipdd.work","apiKey":"..."}' | node model-invoker/scripts/configure.js` 或环境变量 `AIPDD_API_KEY`），配置完成后重跑原命令；
> 4. **向用户索要 API Key 时，请求话术必须附带获取指引**（标准文案见「前置条件」），不得只让用户"发个 Key 过来"而不告诉获取方式；
> 5. 不要因缺 Key 改变流程、降级方案或自作主张找替代工具。

### 🚫 已废弃路线（实测判死，禁止探索）

以下获取视频信息的路线均已实测失败，**禁止再尝试**（AI 不得自行探索替代解析方式）：
- SSR 页面解析（`RENDER_DATA`）——被抖音反爬拦截
- 分享页 HTML 抓取（v.douyin.com/...）——SPA 动态渲染无数据
- 移动端页面（m.douyin.com 等）——需登录态
- 直接调用 web API（aweme/v1/...）——无签名被拦
- `--script` 强制 SSR 参数——已移除

获取视频信息只允许：**`detail` 命令（Playwright 自动拦截）** → 失败用 Chrome MCP → 再失败提示用户手动处理。

**第一步：判断输入类型，选择对应流程**

- 输入是**抖音链接 / 视频ID** → 流程 A
- 输入是**语音文件 / 音频 URL / 平台文件 ID** → 流程 B
- 输入是候选视频列表 + 筛选需求 → 流程 C

> 所有命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上两级）为工作目录执行。

### 流程 A：抖音链接采集（用户提供抖音链接/视频ID）

1. 从用户输入中提取 video_id：纯数字直接使用；完整链接取 `/video/` 后部分；`v.douyin.com` 短链接直接传给脚本，会自动解析重定向。
2. **记录搜索关键字**（如有），用于目录分组和文件命名。
3. **获取视频详情（默认方案）**——脚本用 Playwright 自动打开视频页并拦截 `aweme/v1/web/aweme/detail/` 详情 API，一条命令完成（拦截 → 解析 → 下载 → API 字幕提取 → 保存）：
   ```
   python copywriting/douyin-copywriter/scripts/douyin_fetch.py detail <video_id> --keyword <搜索关键字>
   ```
   - 若 Playwright 不可用或拦截失败：用下方「Chrome MCP 拦截（备选方案）」获取响应体存为 `detail.json`，执行 `python copywriting/douyin-copywriter/scripts/douyin_fetch.py process detail.json --keyword <搜索关键字>`。
4. **无 API 字幕时转写兜底**：脚本会输出原声音频直链（`music.play_url`，douyinstatic.com 的 mp3，无防盗链，实测有效），转写统一走 model-invoker 的 FunASR curl 流程：
   ```
   # 创建转写任务（能力码 aipdd_funasr_transcribe；详见 model-invoker.md「FunASR 转写与字幕（curl 流程）」）
   curl -s -X POST https://api.aipdd.work/shared-tasks/tasks \
     -H "Authorization: Bearer <aipdd.apiKey>" -H "Content-Type: application/json" \
     -d '{"requestId":"funasr-<时间戳>-<序号>","taskName":"抖音口播","taskTypeCode":"aipdd_funasr_transcribe","input":{"audio":"<原声音频直链>","language":"auto","outputFormats":["json"]}}'
   # 随后轮询 GET /shared-tasks/tasks/<taskId> 至 resultReady=true，再 GET .../result 取 output.text
   ```
   - 仅当视频使用他人 BGM（`music.title` 非"原声"）时，脚本提示无原声直链，此时需用户提供公网音频 URL 或平台文件 ID 后再转写。
5. 将转写文本按「输出产物」的格式保存为 `.txt`（与视频同目录同前缀；字幕文件可从 FunASR 结果的 `downloadRefs` 下载保存）。
6. 汇报：视频文件路径、文案内容（标注来源：API字幕 / FunASR API）、互动数据。
7. **询问是否仿写**：展示文案后询问用户是否需要 AI 仿写/改写——需要则进入 [copywrite-rewrite](../copywrite-rewrite/copywrite-rewrite.md) 仿写（参考文案取本步提取结果）；不需要则文案直接用于后续视频生成。

### 流程 B：语音转写（用户提供音频 URL / 平台文件 ID）

统一走 model-invoker 的 FunASR curl 流程（无需本技能 Python 脚本）：

```
# 创建转写任务
curl -s -X POST https://api.aipdd.work/shared-tasks/tasks \
  -H "Authorization: Bearer <aipdd.apiKey>" -H "Content-Type: application/json" \
  -d '{"requestId":"funasr-<时间戳>-<序号>","taskName":"会议录音","taskTypeCode":"aipdd_funasr_transcribe","input":{"audio":"https://example.com/audio.wav","language":"zh","outputFormats":["json"]}}'
# 转写 + 字幕生成（SRT/VTT）：taskTypeCode 换为 aipdd_funasr_subtitle，outputFormats 为 ["json","srt","vtt"]（"file-xxxx" 平台文件 ID 亦可作 audio）
# 随后轮询 GET /shared-tasks/tasks/<taskId> 至 resultReady=true，再 GET .../result 取结果
```

- 结果含 `output.text`（完整文本）与 `downloadRefs`（字幕下载链接）；按需将字幕文件下载保存到本地输出目录。
- 汇报：转写文本、时长、分段数、说话人数；字幕模式附带字幕文件路径。

### 流程 C：筛选（用户说"帮我筛选抖音视频"、"找爆款"等）

1. 检查 `config.json` 中 `filter.candidates` 是否有候选视频。
2. 如果没有，提示用户提供候选视频列表（格式：`视频ID, 标题, 作者, 点赞, 评论, 收藏, 分享`）。
3. 如果用户想临时调整筛选阈值，用命令行参数覆盖：
   ```
   python copywriting/douyin-copywriter/scripts/douyin_fetch.py filter --min-digg 10000 --min-comment 0 --min-share 0
   ```
4. 执行脚本并汇报结果。

### Chrome MCP 拦截（备选方案）

仅当 `detail` 命令（Playwright）不可用或拦截失败时使用：

1. 打开 `https://www.douyin.com/video/{video_id}`。
2. 查找包含 `aweme/v1/web/aweme/detail/` 的请求（若直接拦截不到，可尝试页面内安装 fetch/XHR 拦截器后点击推荐视频触发 SPA 跳转再返回，捕获最新响应）。
3. 获取该请求的响应体（JSON），**保存为本地文件**（如 `detail.json`；响应可能 80-100KB，不要全文贴到对话中）。
4. 用 `process` 命令完成后续全流程（解析 → 下载 → 提取文案 → 保存）：
   ```
   python copywriting/douyin-copywriter/scripts/douyin_fetch.py process detail.json --keyword <搜索关键字>
   ```
5. 或者直接从 JSON 中手动提取所需字段（不下载视频、仅看信息时）。

## 使用方式

> 注：命令中的 `python` 若使用虚拟环境，请替换为 `copywriting/douyin-copywriter/.venv/bin/python`；所有命令以整个技能包根目录（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上两级）为工作目录。

```bash
# ===== 场景一：抖音视频采集 =====

# 默认方案：Playwright 自动拦截详情 API → 自动完成下载+API字幕提取+保存（一条命令）
python copywriting/douyin-copywriter/scripts/douyin_fetch.py detail <video_id> --keyword <搜索关键字>

# 处理已保存的详情 JSON（detail 命令或 Chrome MCP 拦截的响应体）
python copywriting/douyin-copywriter/scripts/douyin_fetch.py process detail.json --keyword <搜索关键字>

# 筛选（使用配置文件 filter.candidates 和规则）
python copywriting/douyin-copywriter/scripts/douyin_fetch.py filter --min-digg 10000

# 无 API 字幕时的转写兜底（model-invoker FunASR curl 流程，命令模板见「AI 操作指引-流程 A」）
# 创建任务：curl -s -X POST https://api.aipdd.work/shared-tasks/tasks -H "Authorization: Bearer <aipdd.apiKey>" ...

# 注意：download / transcript / info 命令已停用（SSR 解析被抖音反爬拦截），
# 需要视频信息/文案请统一使用 detail 命令

# ===== 场景二：语音转写（model-invoker FunASR curl 流程） =====

# 通用转写（文本）：创建任务模板见「AI 操作指引-流程 B」
# curl -s -X POST https://api.aipdd.work/shared-tasks/tasks \
#   -H "Authorization: Bearer <aipdd.apiKey>" -H "Content-Type: application/json" \
#   -d '{"requestId":"funasr-<时间戳>-<序号>","taskName":"访谈录音","taskTypeCode":"aipdd_funasr_transcribe","input":{"audio":"https://example.com/interview.wav","language":"zh","outputFormats":["json"]}}'

# 转写 + 生成字幕文件（srt/vtt）：taskTypeCode 用 aipdd_funasr_subtitle
# curl -s -X POST https://api.aipdd.work/shared-tasks/tasks \
#   -H "Authorization: Bearer <aipdd.apiKey>" -H "Content-Type: application/json" \
#   -d '{"requestId":"funasr-<时间戳>-<序号>","taskName":"课程音频","taskTypeCode":"aipdd_funasr_subtitle","input":{"audio":"https://example.com/course.wav","language":"zh","outputFormats":["json","srt","vtt"]}}'
```

## 输出产物

按搜索关键字分组存储，目录名即为搜索关键字（默认输出根目录 `~/抖音下载/`，可用 config.json 的 `output_dir` 修改）：

```
~/抖音下载/AI新闻/
├── 2026-04-19 一周AI大事盘点.mp4    ← 视频文件（采集脚本下载）
└── 2026-04-19 一周AI大事盘点.txt    ← 口播文案（API字幕提取或 FunASR 转写后保存）
```

文件命名规则：`yyyy-MM-dd 关键字.mp4` / `.txt`（`yyyy-MM-dd` 取自视频发布日期，关键字从标题自动提取前 12 个有效字符）。

文案文件格式（采集脚本按此格式保存；model-invoker 转写完成后由 AI 按此格式补写）：

```
视频ID: 7611489793444171048
标题: 打破信息茧房之后才知道之前都在傻干活
作者: Ai破壁人小彭
互动: 👍68,575 💬218 ⭐35,416 🔗6,410
文案来源: API字幕          ← 或 FunASR API (aipdd_funasr_transcribe)
==================================================
【口播文案】

（文案内容）
```

## 配置说明

`config.json` 只含采集参数，**不含任何密钥**（API Key 统一归 model-invoker 管理）。支持空值使用智能默认值。

| 配置项 | 说明 | 默认值 |
|--------|------|--------|
| `output_dir` | 输出根目录 | `~/抖音下载/` |
| `filter.rules.min_digg` | 最低点赞数 | 20000 |
| `filter.rules.min_comment` | 最低评论数 | 5000 |
| `filter.rules.min_share` | 最低分享数 | 5000 |
| `filter.process_count` | 每次处理几个视频 | 1 |
| `filter.candidates` | 候选视频列表 | [] |
| `browser.wait_timeout` | 页面等待时间 | 10秒 |
| `download.timeout` | 下载超时 | 90秒 |
| `subtitle.method` | 抖音文案策略：`api_first` | `api_first` |
| `subtitle.max_length` | 文案最大长度（0 表示不截断） | 0 |

## 技术原理

1. **获取抖音视频信息**：默认用 `detail` 命令（Playwright 自动打开视频页并拦截 `aweme/v1/web/aweme/detail/` 详情 API，无需 Chrome MCP）；Playwright 不可用时用 Chrome MCP 拦截；SSR 页面解析（`RENDER_DATA`）已被反爬拦截，禁止使用。
2. **视频下载**：从 API 响应中提取视频 URL（优先 VE 混合轨道），httpx 异步下载。
3. **抖音文案提取（双层方案）**：
   - 第一层：API 字幕轨（`subtitle_infos` 中的 VTT/SRT 文件）→ 解析为纯文本。
   - 第二层：无字幕时输出**原声音频直链**（`music.play_url`，douyinstatic.com 的 mp3，无防盗链）→ 由 **model-invoker** 的 FunASR curl 流程转写（能力码 `aipdd_funasr_transcribe`）。
4. **语音转写（model-invoker FunASR 平台任务流）**：创建任务（能力码 `aipdd_funasr_transcribe` / `aipdd_funasr_subtitle`）→ 轮询（`pollAfterMs` 间隔）→ 取结果（`output.text` 完整文本，`downloadRefs` 字幕下载链接）；完整接口约定见 model-invoker。
5. **鉴权**：`Authorization: Bearer sk-xxx`，由 model-invoker 统一管理（config.json 的 aipdd.apiKey 优先，环境变量 `AIPDD_API_KEY` 兜底）。

## 注意事项

- FunASR 按平台预处理得到的音频实际秒数计费（冻结 AWcoin），任务失败/取消会退回冻结费用。
- 抖音视频无字幕时优先用**原声音频直链**（`music.play_url`）转写；判断依据：`music.title` 含"原声"（如"@作者创作的原声"）；若 `music.title` 是歌曲名（BGM），转写出来是歌词、无口播意义，需改用用户提供的公网音频 URL。
- 音频必须为**公网可访问的 URL**（支持 `audio/*`，最大 1 GiB / 3600 秒）或**平台文件 ID**，不接受本地路径。
- 不要传入 `durationSeconds`、`numFrames` 等视频类计费字段，FunASR 会拒绝。
- 抖音视频需要有口播内容才能提取文案；API 字幕仅对带字幕的视频有效。
- 下载可能因网络或抖音限制失败，可重试；大量下载可能触发反爬，建议控制频率。
- 不要将 API Key 提交到公开仓库，优先使用环境变量；API Key 只配置在 model-invoker。

## 常见问题

| 问题 | 解决方案 |
|------|----------|
| 运行报 "No module named 'httpx'" | 按前置条件创建虚拟环境：`python3 -m venv .venv && .venv/bin/pip install -r requirements.txt`，用 `.venv/bin/python` 运行 |
| 「缺少 FunASR API Key」 | 向用户索要 Key 时必须附带获取指引（标准文案见「前置条件」），通过 model-invoker 配置（`echo '{"platform":"aipdd","baseUrl":"https://api.aipdd.work","apiKey":"..."}' | node model-invoker/scripts/configure.js` 或环境变量 `AIPDD_API_KEY=sk-xxxx`）后重跑原命令；**禁止**改用本地 Whisper 等替代转写方案 |
| "接口鉴权失败（401）" | 检查 API Key 是否正确、账户是否有余额 |
| "无法获取抖音视频信息" | 默认方案：`detail <video_id>`（Playwright 自动拦截详情 API）；失败用 Chrome MCP 拦截 `aweme/v1/web/aweme/detail/` 响应体存为文件 → `process detail.json --keyword <关键字>`；再失败提示用户手动处理 |
| "API字幕内容为空" | 自动进入转写兜底：脚本输出原声音频直链（`music.play_url`），用 model-invoker FunASR curl 流程转写；无原声时才需用户提供公网音频 URL 或 fileId |
| 任务长时间 QUEUED/RUNNING | 属正常排队，按任务返回的 `pollAfterMs` 轮询直到 `resultReady=true`；需调大超时可轮询更多次 |
| 创建任务报"输入文件 URL 不可达" | 视频直链（douyinvod）有防盗链，平台服务端无法下载；改用详情 JSON 中 `music.play_url` 原声音频直链（脚本已自动输出） |
| 创建任务报"格式不在允许的类型列表中" | 提交了视频/未知类型 URL；FunASR 只接受 `audio/*`，改用 mp3 原声直链或公网音频 URL |
| 下载的视频无声音 | 抖音对部分视频分离了音视频轨道，尝试用浏览器拦截获取更完整的 URL |
| 报"缺少 playwright" | 安装：`.venv/bin/pip install -r requirements.txt`；系统已装 Chrome 时无需下载 chromium，否则执行 `.venv/bin/playwright install chromium` |
| Playwright 拦截失败 | 可能需要登录/验证：可改用 Chrome MCP 拦截详情 API，或先手动打开页面登录后再试 |
