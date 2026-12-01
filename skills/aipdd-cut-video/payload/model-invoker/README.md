# Model Invoker（多模型聚合调用底座）

多模型聚合调用底座。以 AIPDD 闲置算力平台为**默认第一优先模型网关**（同一 BaseURL 提供文本/图片/视频/语音合成/语音转写/决策/向量八类能力），并聚合 NewAPI 中转服务、本地 ComfyUI、本地 Ollama、FunASR 共享算力，统一路由调度，通道优先级 **AIPDD → NewAPI → 本地 ComfyUI → 宿主内置 → ImageGen**。

> **底座定位**：本目录是 aipdd-cut-video 技能包的公共模型底座（技能包根目录 `model-invoker/`），技能包内三大技能包（文案/音频/视频）的所有子技能需要调用任何大模型能力时统一以本底座为准；全部命令从技能包根目录执行（`node model-invoker/scripts/invoke.js ...`）。

## 能力总览

| 平台 | 能力 |
|---|---|
| NewAPI | 文生图、图生图、文生视频、图生视频、语音合成、AI 对话 |
| AIPDD 闲置算力（默认网关） | AI 对话（兼容 OpenAI）、图片生成、图片编辑、视频生成、语音合成 TTS（ap-indextts-2）、语音转写 ASR（ap-funasr）、决策模型（/v1/systemone）、向量嵌入（/v1/embeddings）；模型以 GET /v1/models 为准 |
| 本地 ComfyUI | 文生图、图生图、图像编辑、视频生成（工作流） |
| 本地 Ollama | 文本生成、多轮对话、代码、翻译、嵌入 |
| FunASR | 音频转写、字幕生成（SRT/VTT）、说话人分离、情绪标签 |

## 安装

在 aipdd-cut-video 技能包中本底座位于技能包根目录 `model-invoker/`。**首次使用 AIPDD 网关**：到 **app.aipdd.work** 注册，登录后进入「**全局设置 → API Key 管理**」生成 API Key（`sk-xxxx`），发到对话里即可自动保存到 config.json 后续复用；独立部署时复制整个目录到 OpenClaw 的 workspace/skills 下即可使用。

## 配置

### 云平台配置

通过 `scripts/configure.js` 标准输入写入（不要把密钥放在命令行参数中）：

```bash
# 配置 NewAPI（技能包根目录执行）
echo '{"platform":"newapi","baseUrl":"https://your-newapi.example.com","apiKey":"sk-xxx"}' | node model-invoker/scripts/configure.js

# 配置 AIPDD（用户尚无 API Key 时，引导其到 app.aipdd.work 注册并在「全局设置 → API Key 管理」生成后配置）
echo '{"platform":"aipdd","baseUrl":"https://api.aipdd.work","apiKey":"sk-xxx"}' | node model-invoker/scripts/configure.js
```

也支持环境变量：

```
NEWAPI_BASE_URL=https://your-newapi.example.com
NEWAPI_API_KEY=your-api-key
AIPDD_API_KEY=your-aipdd-key
```

### 本地服务配置

本地 ComfyUI/Ollama 的地址、端口、启动参数在 `config.json` 的 `services` 节点配置。端口变化时只需修改 `port` 字段。`working_dir` 未填写时，技能会自动调用服务发现子技能定位。

## 平台说明

**AIPDD 与 AIworkin 同一体系**：AIPDD（aipdd.work）与 AIworkin 是同一平台的不同入口，账号体系互通，API Key 完全通用。用户在任一平台注册获取的 `sk-xxxx` 密钥均可直接使用，无需分别配置。

## 调用示例

```bash
# NewAPI 文生图（技能包根目录执行）
node model-invoker/scripts/invoke.js --platform newapi --type image --prompt "提示词" --model "模型名"

# NewAPI 视频生成（Seedance 官方协议）
node model-invoker/scripts/invoke.js --platform newapi --type video --prompt "提示词" --model "AP Seedance-2.5 标准版" --seedance

# AIPDD AI 对话（AIPDD 为第一优先通道）
node model-invoker/scripts/invoke.js --platform aipdd --type chat --input "对话内容" --model "ap-glm-5.3"

# AIPDD 图片生成
node model-invoker/scripts/invoke.js --platform aipdd --type image --prompt "提示词" --model "ap-image-2.0"

# AIPDD 图片编辑（/v1/images/edits，优先用 /v1/models 清单内的 ap-qwen-image-edit）
node model-invoker/scripts/invoke.js --platform aipdd --type edit --prompt "编辑提示词" --model "ap-qwen-image-edit" --image "/path/to/image.png"

# AIPDD 视频生成（LTX 2.5 文生视频）
node model-invoker/scripts/invoke.js --platform aipdd --type video --prompt "提示词" --model "ap-ltx-2.5" --variant t2v --duration 5

# AIPDD 视频生成（MiniMax H3）
node model-invoker/scripts/invoke.js --platform aipdd --type video --prompt "提示词" --model "ap-minimax-h3" --duration-seconds 10 --video-resolution 768p

# AIPDD 语音合成 TTS（/v1/audio/speech，ap-indextts-2）
node model-invoker/scripts/invoke.js --platform aipdd --type audio --input "口播文字稿" --model "ap-indextts-2" --audio-url "https://example.com/参考人声.wav"

# AIPDD 语音转写 ASR（/v1/audio/transcriptions，本地音频文件）
node model-invoker/scripts/invoke.js --platform aipdd --type transcribe --model "ap-funasr" --file "/path/to/audio.wav" --language "zh"

# AIPDD 向量嵌入（/v1/embeddings，素材语义检索/去重；--output 把全量向量落盘，stdout 只回摘要；路径建议在已被 .gitignore 忽略的 outputs/ 下）
node model-invoker/scripts/invoke.js --platform aipdd --type embeddings --model "ap-qwen3-embedding:0.6b" --input "清晨海岸空镜" --output outputs/emb.json

# AIPDD 决策模型（/v1/systemone；当前账号未开放决策模型时，选段/高光等判定改走 --type chat）
node model-invoker/scripts/invoke.js --platform aipdd --type systemone --query "从前3秒钩子角度选出最佳片段时间段" --model "<平台已发布的决策模型名>"
```

不要把真实 API Key 写入随包分发的仓库：`model-invoker/config.json` 已被根目录 `.gitignore` 排除，**发布/分发技能包前请清空或删除该文件中的 `apiKey`，只随包提供 `config.example.json`**，收件人首次使用时按引导自行配置；`configure.js` 保存时会自动将 config.json 权限收紧为 `0600`。模型名称、接口字段和异步任务格式以实际平台文档（及 `GET /v1/models`）为准。

## 运行时参数

- `--request-timeout <秒>`：单个 HTTP 请求（创建任务/轮询/上传）的超时，默认 120；非数字或 ≤0 会回落为 120。仅约束单次请求，不影响 `poll-seconds`/`timeout-seconds` 控制的异步任务总轮询窗口；文件上传（edit/transcribe）会自动放宽到至少 300 秒。弱网或大文件可调大。
