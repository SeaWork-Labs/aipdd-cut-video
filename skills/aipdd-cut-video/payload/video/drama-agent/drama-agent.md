---
name: AI 短剧 Agent（drama-agent）
description: 引导用户下载并部署开源 AI 短剧创作系统 aipdd-drama-agent（DramaClaw 社区版 fork，内置画布 + Agent + MCP），实现短剧/视频创作全流程自动化：剧本→角色→分镜→首帧→生视频→配音→合成→导出→剪映/CapCut 草稿，以及视频复刻、混剪、白板动画、科普讲解、对口型、换人、去水印等 122 个 MCP 工具。按操作系统自动匹配安装包：Windows → exe；macOS Apple 芯片 → arm64(aarch64) dmg；macOS Intel → x86 dmg。装好后引导 SeaWork / Claude Code / Cursor / Codex 等 MCP 客户端接入本地实例。触发场景：短剧、AI 短剧制作、短剧自动化、DramaClaw、aipdd-drama-agent、MCP 接入、SeaWork 接入、画布、剧本到成片、一键成片系统、下载 exe、dmg 安装。
---

# AI 短剧 Agent（aipdd-drama-agent 下载与 MCP 接入引导）

本子技能负责把开源项目 **[aipdd-drama-agent](https://github.com/liujh0729-jpg/aipdd-drama-agent)** 引导到用户机器上跑起来，并让 SeaWork 等 MCP 客户端接入它，实现视频/短剧创作自动化。

## 项目速览（用于判断是否匹配用户需求）

- **定位**：DramaClaw 的自包含多许可开源 fork，"从剧本到成片"的工业化短剧产线，单机即可运行（CE 社区版无需 PostgreSQL/Redis）。
- **能力**：导入、角色、剧本、分镜、首帧、视频、音频、合成、导出、剪映/CapCut 剪辑草稿；工具页批量处理（视频复刻 / 混剪短视频 / 白板动画 / 科普讲解 / 渠道短视频 / 一句话生成短视频 / 公众号文章 / 人声复刻 / 对口型 / 换人 / 去水印 / 抖音文案提取）；画布生图/编辑/生视频/音频；环境自动安装与自愈；**共 122 个 MCP 工具**。
- **模型**：默认走 AIPDD 官方网关（粘贴 DC key 即用，无需模型映射），也可切 Custom / LocalAPI（NewAPI、本机 ComfyUI）。
- **MCP 桥**：`novelvideo.chat.aipdd_drama_mcp` / `dramaclaw_mcp` 是 REST API（`:8780`）之上的 stdio 薄桥，任何会说 MCP 的客户端均可接入。
- **与技能包内其他子技能的分工**：需要"整条短剧产线 / 画布 / 由外部 Agent 驱动生成自动化"→ 用本技能；单点本地剪辑/文案/TTS 仍走 [video.md](../video.md) 既有子技能与 model-invoker / ffmpeg-tool 底座。

## 安装包匹配规则（核心）

| 用户系统 | 判定 | 应下载资产（以最新 Release 实际名单为准） |
|---|---|---|
| Windows | 默认 x64 | `*_{ver}_x64-setup.exe` |
| macOS · Apple 芯片（M1/M2/M3/M4） | `arm64` | `*_{ver}_aarch64.dmg` |
| macOS · Intel 芯片 | `x86_64` | `*_{ver}_x64.dmg` |
| Linux | — | 无桌面安装包，引导 Docker 源码部署（`git clone` → `docker compose up -d --build`，UI `:8080`、API `:8780`） |

> 版本资产命名可能随上游迭代变化，**禁止写死版本号与链接**，一律通过脚本实时查询最新 Release 获取直链、大小与 SHA256。

## 执行流程

### 第 1 步：探测系统并给出下载方案

```bash
python video/drama-agent/scripts/drama_agent_download_guide.py --json
```

脚本只做两件事：探测 OS/CPU 架构（macOS 用 `sysctl hw.optional.arm64` 校准 Rosetta 误报）+ 查询 GitHub 最新 Release 拼接匹配资产直链。**它不下载、不执行任何安装程序**。

**红线（必须遵守）**：
- 安装包属于下载网络资源，**严禁 Agent 自行 curl/wget 下载或静默安装**。把脚本输出的直链、版本、大小、SHA256 呈现给用户，由用户**自行点击下载**，或在当次对话中**明确点名要求**代为下载时才可执行下载，且下载后仅放置到用户指定目录、不代为运行安装。
- 严禁生成任何测试性的模型调用（本项目连的是按量计费网关，一次都不许）；配置密钥后写完即用。
- 网络失败时降级：把 Release 页面 `https://github.com/liujh0729-jpg/aipdd-drama-agent/releases` 给用户即可。

### 第 2 步：安装与首次启动（用户操作，Agent 口头指引）

- **Windows**：运行 `..._x64-setup.exe`，按向导安装后启动桌面端。
- **macOS**：打开 `.dmg`，把应用拖入「应用程序」；首次启动如被 Gatekeeper 拦截，在「系统设置 → 隐私与安全性」点"仍要打开"。Apple 芯片用户务必核对下载的是 `aarch64.dmg`（Intel 机器装 arm 包会无法运行，反之 Rosetta 兼容差、性能损耗）。
- 安装包约 750 MB–1.3 GB，提前告知用户体积与耗时。
- 桌面端启动后在本机提供 REST API（默认 `http://localhost:8780`）与 UI；在「设置 → 模型与渠道 → 官方」粘贴 DC key（或按 AIPDD 官网指引获取）保存即用。密钥由用户自己在界面里输入，**Agent 不索要、不回显、不写入任何文件**。

### 第 3 步：MCP 客户端（SeaWork 等）接入

优先级：**站内自动生成 > 手工配置**。

1. **推荐路径**：打开实例 UI 的「**MCP → 本地 Agent 工具**」页面，选择客户端（SeaWork / Claude Code / Cursor / Codex），一键把 MCP 条目写入对应客户端配置。桌面版（exe/dmg）条目使用随包 Python（`sys.executable -m novelvideo.chat.aipdd_drama_mcp`），令牌与项目号走条目 `env`，无需另装 Docker/uv；Docker 部署则走 `docker exec -i <容器> python -m ...`。
2. **手工配置模板**（通用 stdio MCP 条目，其他客户端同理）：

```json
{
  "mcpServers": {
    "aipdd-drama": {
      "command": "<桌面端随包 Python 或本机 python3>",
      "args": ["-m", "novelvideo.chat.aipdd_drama_mcp"],
      "env": {
        "DRAMACLAW_API_URL": "http://localhost:8780",
        "DRAMACLAW_CE_OWNER": "1"
      }
    }
  }
}
```

鉴权两种模式（与上游文档一致）：
- **CE 本机模式**：`DRAMACLAW_CE_OWNER=1` 即可，免令牌，但目标**必须是回环地址**（localhost/127.0.0.1）；
- **令牌模式**：`DRAMACLAW_AGENT_TOKEN=st-…`（在「设置 → API 密钥」生成），设置后优先于 owner 模式；远程访问推荐令牌模式。可选 `DRAMACLAW_PROJECT_ID` 指定默认项目。
- ⚠️ `DRAMACLAW_CE_OWNER_ALLOW_REMOTE=1` 是无令牌远程 owner 的危险开关，默认绝不建议开启。

### 第 4 步：验证与使用

- 客户端里执行其 MCP 列表命令（如 `claude mcp list`）确认 `connected`；SeaWork 中直接询问可用工具，应能看到 `aipdd_drama_*` 系列。
- 典型端到端流程（Agent 驱动）：`aipdd_drama_start_ingest`（导入剧本）→ 角色/剧本/分镜生成 → 首帧图 → 批量生视频 → 配音/合成 → 导出 + 剪映草稿；环境缺依赖时先 `aipdd_drama_env_setup`，调用失败用 `aipdd_drama_self_heal`（`diagnose` 只诊断，`repair` 仅白名单修复）。
- **费用提醒**：MCP 工具背后的图像/视频/音频生成走计费网关。接入完成后首次驱动生成前，先向用户说明将触发的生成任务与预估费用，获确认再执行；这符合本技能包"严禁测试性生成调用"的全局红线。

## 常见问答（Agent 口径）

| 用户问题 | 回答要点 |
|---|---|
| 怎么知道我的 Mac 是不是 Apple 芯片？ | 苹果菜单 →「关于本机」：显示 Apple Mx 即 arm64/aarch64 包；Intel 即 x64 包；或直接跑第 1 步脚本自动判定 |
| 桌面版和 Docker 版选哪个？ | 普通创作者选桌面版（exe/dmg，装完即用）；开发者/服务器选 Docker（文档见仓库 `docs/zh/getting-started/`） |
| 装完怎么接入 SeaWork？ | 实例 UI「MCP → 本地 Agent 工具」一键写入，或按第 3 步模板手工配置 |
| Linux 没有安装包？ | 是，走 Docker：clone 仓库 → `docker compose up -d --build` → 浏览器 `localhost:8080` |

## 红线汇总

1. 只**引导**下载，不代替用户下载/安装，除非用户在当次对话中明确要求；下载后也不静默运行安装程序。
2. 不写死版本号与 URL，实时查最新 Release；提供 SHA256 供用户校验。
3. 不索要、不回显、不存储用户 DC key / `st-…` 令牌；密钥只由用户输入到实例界面或本机 MCP 配置。
4. 严禁任何形式的测试性生成调用；真实生成任务执行前先报预计费用并获确认。
5. 本子技能不替代 model-invoker / ffmpeg-tool 底座：与本技能包其他子技能协同，各走各的通道。
