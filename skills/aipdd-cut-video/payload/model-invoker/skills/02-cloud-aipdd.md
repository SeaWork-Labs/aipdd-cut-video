---
name: cloud-aipdd
displayName: AIPDD闲置算力调用
description: 通过 AIPDD 闲置算力平台调用全模态模型：文本对话（/v1/chat/completions）、图片生成（/v1/images/generations）、图生图/图片编辑（/v1/images/edits）、视频生成（/v1/videos）、语音合成 TTS（/v1/audio/speech）、语音识别转写 ASR（/v1/audio/transcriptions）、决策模型（/v1/systemone）、向量嵌入（/v1/embeddings）。文字模型兼容 OpenAI 接口协议，模型可用性以 GET /v1/models 为准。当用户需要使用 AIPDD 闲置算力进行 AI 对话、文生图、图生图、图片编辑、文生视频、图生视频、文字转语音、语音转文字、向量检索、决策推理时使用本技能。触发词：AIPDD、闲置算力、ap-deepseek、ap-glm、ap-qwen、ap-minimax、ap-agnes、ap-image、ap-jimeng、ap-ltx、ap-indextts、ap-funasr、语音合成、文字转语音、TTS、语音识别、转写、ASR、向量、嵌入、embedding、决策模型、systemone、图片编辑、闲置GPU、算力变现。
---

# AIPDD 闲置算力调用

## 适用场景

用户需要通过 AIPDD 闲置算力平台调用八类模型能力（对话 / 文生图 / 图生图 / 图片编辑 / 文生视频 / 图生视频 / 语音合成 / 语音转写 / 决策 / 向量），是本技能包的**默认第一优先模型网关**。

> **AIPDD 与 AIworkin 同一体系**：AIPDD（aipdd.work）与 AIworkin 是同一平台的不同入口，账号体系互通，API Key 完全通用。用户在任一平台注册获取的 `sk-xxxx` 密钥均可直接使用，无需分别配置。

> **首次使用引导（拿到 API Key）**：请用户先到 **app.aipdd.work** 完成注册，登录后进入「**全局设置 → API Key 管理**」生成一枚 API Key（形如 `sk-xxxx`）。用户把 Key 发到对话里即可，本技能会自动保存到 [../config.json](../config.json) 并在后续调用中直接复用，无需重复提供。

## 网关端点总览

所有能力基于同一 BaseURL `https://api.aipdd.work`，按能力选端点：

| 能力 | 端点 | invoke.js `--type` | 模型可用性 |
|---|---|---|---|
| 文本模型（对话/生成） | `/v1/chat/completions` | `chat` | OpenAI 协议 |
| 图片生成 | `/v1/images/generations` | `image` | 同步/异步 |
| 图生图 / 图片编辑 | `/v1/images/edits` | `edit` | 同步 |
| 视频生成 | `/v1/videos` | `video` | 异步轮询 |
| 音频模型（语音合成 TTS） | `/v1/audio/speech` | `audio` | `ap-indextts-2` |
| 语音识别 / 转写 / ASR | `/v1/audio/transcriptions` | `transcribe` | `ap-funasr` |
| 决策模型 | `/v1/systemone` | `systemone` | 平台维护决策模型（当前账号未开放，默认走 `chat`） |
| 向量模型（嵌入） | `/v1/embeddings` | `embeddings` | `ap-qwen3-embedding:0.6b` |

> **模型可用性随账号套餐变化**：上表端点均可达（已鉴权验证）；具体模型开放度以 `GET /v1/models`（同 `Authorization: Bearer <apiKey>`）返回为准，调用前先取权威清单，禁止推荐清单外模型。

## 配置

AIPDD 配置存储在 [../config.json](../config.json) 的 `aipdd` 节点：

| 配置项 | 用途 |
|---|---|
| `aipdd.baseUrl` | AIPDD 平台地址（固定 `https://api.aipdd.work`） |
| `aipdd.apiKey` | API Key（格式 `sk-xxxx`，禁止回显到对话、日志或报告中） |
| `aipdd.pollSeconds` | 异步任务轮询间隔（默认 5 秒） |
| `aipdd.timeoutSeconds` | 异步任务超时（默认 900 秒） |

鉴权方式：`Authorization: Bearer sk-xxxx` 或 `X-API-Key: sk-xxxx`。

### 凭证自动保存

用户在对话中提供 AIPDD API Key 后，**立即自动保存到 config.json**，下次直接复用、不再每次索要：

1. 用户提供 apiKey 后，立即通过 `echo '{"platform":"aipdd","baseUrl":"https://api.aipdd.work","apiKey":"..."}' | node scripts/configure.js` 写入
2. 回复"已保存到 config.json，下次直接使用"
3. 下次调用直接从 config.json 读取，不再向用户索要

凭证值本身不写入记忆，仅保存到 config.json。用户提及 AIworkin 的 API Key 时同样保存到 `aipdd` 节点，两者通用。

## 模型清单

### 文字模型（兼容 OpenAI 接口协议）

端点：`https://api.aipdd.work/v1/chat/completions`

当前 Key `GET /v1/models` 已返回的文本模型（更多模型随套餐开放，以 `/v1/models` 为准）：

| 模型 | 说明 |
|---|---|
| `ap-chat-3.8-flash` | 通用快速对话 |
| `ap-deepseek-v4-flash` | DeepSeek 快速版，通用对话 |
| `ap-deepseek-v4-pro` | DeepSeek 专业版，深度推理 |
| `ap-glm-5.2` | 智谱 GLM 5.2 |
| `ap-glm-5.3` | 智谱 GLM 5.3 |
| `ap-glm-5.3-flash` | 智谱 GLM 5.3 快速版 |
| `ap-qwen3.8-max` | 通义千问 3.8 Max |

> 其他套餐可能提供 `ap-doubao`、`ap-kimi`、`ap-minimax-m3` 等，调用前先从 `/v1/models` 确认存在再用。

### 图片生成模型

端点：`https://api.aipdd.work/v1/images/generations`

| 模型 | 说明 |
|---|---|
| `ap-image-2.0` | 通用图片 2.0 |
| `ap-image-flare-2.5` | 图片 Flare 2.5 |
| `ap-image-sunburst-2.5` | 图片 Sunburst 2.5 |
| `ap-nano-2.1` | 轻量图片 Nano 2.1 |
| `ap-qwen-image-2.1` | 通义千问图片 2.1 |
| `ap-qwen-image-edit` | 通义千问图片编辑 |

> `ap-agnes-image-2.1-flash`（Agnes 图片 2.1 快速版，`--size` 必填 1K/2K/3K/4K）**未在当前 `GET /v1/models` 清单中列出**，仅部分套餐开放；调用前必须先确认存在，否则改用上行清单内模型。

### 视频生成模型

端点：`https://api.aipdd.work/v1/videos`

| 模型 | 说明 |
|---|---|
| `ap-ltx-2.5` | LTX 视频 2.5（t2v 文生 / i2v 图生，1–20 秒） |
| `ap-minimax-h3` | MiniMax H3 视频生成（1–15 秒，480p/768p/1080p） |

> `ap-agnes-video-2.5` / `ap-agnes-video-2.5-flash`（Agnes 视频 2.5，4–12 秒，720P/960P/2K，Flash 仅 720P）**未在当前 `GET /v1/models` 清单中列出**，仅部分套餐开放；调用前必须先确认存在，否则改用清单内模型。

### 音频合成模型（TTS）

端点：`https://api.aipdd.work/v1/audio/speech`，模型 `ap-indextts-2`（音色克隆：必填 `input` 文本 + `audio` 参考人声 URL，由 `--audio-url` 映射）。

### 语音识别 / 转写模型（ASR）

端点：`https://api.aipdd.work/v1/audio/transcriptions`，模型 `ap-funasr`。需带说话人分离/情绪标签/字幕文件的复杂场景走 shared-tasks 流程（见 [03-cloud-funasr](03-cloud-funasr.md)）。

### 决策模型 / 向量模型

- 决策模型：`https://api.aipdd.work/v1/systemone`（仅接受平台维护的 `ap-` 前缀决策模型，用于选段/高光/分流等快速判定）
- 向量模型：`https://api.aipdd.work/v1/embeddings`，模型 `ap-qwen3-embedding:0.6b`（输出 1024 维，用于素材语义检索/去重/文案相似参考）

## 调用方式

### 文字模型（AI 对话）

兼容 OpenAI 接口协议，通过 `scripts/invoke.js` 调用：

```bash
node scripts/invoke.js --platform aipdd --type chat --input "对话内容" --model "ap-glm-5.3"
```

也可直接 curl：

```bash
curl -s -X POST https://api.aipdd.work/v1/chat/completions \
  -H "Authorization: Bearer <api-key>" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "ap-glm-5.3",
    "messages": [{"role": "user", "content": "你好"}],
    "stream": false
  }'
```

### 图片生成

通过 `scripts/invoke.js` 调用：

```bash
node scripts/invoke.js --platform aipdd --type image --prompt "提示词" --model "ap-image-2.0"

# Agnes 图片（未在当前 /v1/models 清单时不可用，先确认再调；必填 --size：1K/2K/3K/4K；可选 --ratio：1:1/3:4/4:3/16:9/9:16/2:3/3:2/21:9）
node scripts/invoke.js --platform aipdd --type image --prompt "提示词" --model "ap-agnes-image-2.1-flash" --size 2K --ratio "16:9"

# Agnes 参考图生图（URL 或图片 Data URI；多图用 --images）
node scripts/invoke.js --platform aipdd --type image --prompt "保持人物一致" --model "ap-agnes-image-2.1-flash" --size 1K --image "https://参考图URL"
```

也可直接 curl（Agnes 返回的图片地址位于 `data[].url`，同步返回）：

```bash
curl -s -X POST https://api.aipdd.work/v1/images/generations \
  -H "Authorization: Bearer <api-key>" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "ap-image-2.0",
    "prompt": "提示词"
  }'
```

### 图片编辑（`POST /v1/images/edits`）

编辑为同步任务，成功直接返回 `data[].url`，脚本自动提取。`--image` 提供本地文件路径时自动以 `multipart/form-data` 上传（1–8 张，PNG/JPEG/WebP，整个请求最大 64 MB）；提供 URL 时自动走 JSON 兼容模式。**优先用 `GET /v1/models` 清单内的编辑模型（如 `ap-qwen-image-edit`）**。

```bash
# 本地图片文件编辑（清单内可用模型）
node scripts/invoke.js --platform aipdd --type edit --prompt "把背景换成海边" --model "ap-qwen-image-edit" --image "/path/to/photo.png"

# 多张本地文件（逗号分隔）
node scripts/invoke.js --platform aipdd --type edit --prompt "把背景换成海边" --model "ap-qwen-image-edit" --image "/path/a.png,/path/b.png"

# URL 参考图编辑（JSON 模式）
node scripts/invoke.js --platform aipdd --type edit --prompt "把背景换成海边" --model "ap-qwen-image-edit" --image "https://参考图URL"
```

必填 `--model`、`--prompt`、`--image`；`--size`（1K/2K/3K/4K）仅部分模型（如 ap-agnes-image-2.1-flash）必填；可选 `--ratio`（同图片生成）、`--n`（只能 1）、`--response-format`（url/b64_json）。

> `ap-agnes-image-2.1-flash`、`ap-jimeng-image-4.0` 等需先用 `GET /v1/models` 确认已开放（当前测试账号未列出），否则改用清单内编辑模型。

### 视频生成（异步）

视频生成是异步任务：创建后轮询 `GET /v1/videos/{task_id}`，`completed` 时从 `metadata.url` 获取视频，`failed` 时读取 `error`。通过 `scripts/invoke.js` 调用（脚本自动轮询），也可直接 curl。

#### LTX 2.5（ap-ltx-2.5）

- 必填 `variant`：`t2v` 文生视频（不传图片）或 `i2v` 图生视频（必须传单张 `image`）；两种模式均需 `prompt`
- 时长用 `--duration`（1–20 秒整数，默认 5）；`seed` 可选，支持 0
- **没有 ratio 参数**，不要传 `--ratio`

```bash
# 文生视频
node scripts/invoke.js --platform aipdd --type video --prompt "镜头缓慢掠过清晨的海岸" --model "ap-ltx-2.5" --variant t2v --duration 5

# 单图生视频
node scripts/invoke.js --platform aipdd --type video --prompt "镜头缓慢推近" --model "ap-ltx-2.5" --variant i2v --image "https://example.com/image.png" --duration 7
```

也可直接 curl 创建后手动轮询：

```bash
# 创建
curl -s -X POST https://api.aipdd.work/v1/videos \
  -H "Authorization: Bearer <api-key>" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "ap-ltx-2.5",
    "variant": "t2v",
    "prompt": "镜头缓慢掠过清晨的海岸",
    "durationSeconds": 5
  }'

# 轮询状态
curl -s https://api.aipdd.work/v1/videos/<taskId> \
  -H "Authorization: Bearer <api-key>"
```

#### MiniMax H3（ap-minimax-h3）

- 必填 `--duration-seconds`（1–15 整数秒）和 `--video-resolution`（`480p`/`768p`/`1080p`）；参考图生视频、图片与音频参考生视频在 1080p 时最长 10 秒，其他组合最长 15 秒
- `--ratio` 可选（`16:9`/`9:16`/`1:1`，默认 16:9）；文生视频不支持 1080p；图片与音频参考生视频、图片配音、首尾帧生视频不支持 1:1
- 参考图用 `--image-urls`（1–9 个，逗号分隔）、参考音频用 `--audio-urls`（1–3 个）、首尾帧用 `--first-frame` + `--last-frame`（同时必填）；`--seed` 仅参考图生视频、图片与音频参考生视频生效
- 图片配音场景不传 `prompt`，各提供 1 张图片与 1 段音频
- 禁止使用 `duration`、`resolution`、`images`、单值 `audio` 等旧字段

```bash
# 文生视频
node scripts/invoke.js --platform aipdd --type video --prompt "电影感航拍镜头" --model "ap-minimax-h3" --duration-seconds 10 --video-resolution 768p --ratio "16:9"

# 参考图生视频
node scripts/invoke.js --platform aipdd --type video --prompt "让图中人物转身微笑" --model "ap-minimax-h3" --duration-seconds 5 --video-resolution 1080p --image-urls "https://example.com/a.png,https://example.com/b.png"

# 首尾帧生视频
node scripts/invoke.js --platform aipdd --type video --prompt "从首帧过渡到尾帧" --model "ap-minimax-h3" --duration-seconds 5 --video-resolution 768p --first-frame "https://example.com/first.png" --last-frame "https://example.com/last.png"
```

也可直接 curl 创建后手动轮询：

```bash
# 创建
curl -s -X POST https://api.aipdd.work/v1/videos \
  -H "Authorization: Bearer <api-key>" \
  -H "Content-Type: application/json" \
  -d '{
    "model": "ap-minimax-h3",
    "prompt": "电影感航拍镜头",
    "duration_seconds": 10,
    "video_resolution": "768p",
    "ratio": "16:9"
  }'

# 轮询状态
curl -s https://api.aipdd.work/v1/videos/<taskId> \
  -H "Authorization: Bearer <api-key>"
```

#### Agnes 视频（ap-agnes-video-2.5 / ap-agnes-video-2.5-flash，未在当前清单，先经 `GET /v1/models` 确认）

- `--mode` 三种模式：`text_to_video`（默认，不得带参考素材）、`first_last_frame_to_video`（至少 `--first-frame`，可加 `--last-frame`）、`reference_to_video`（至少参考素材之一，不得带首尾帧）
- 时长 `--duration-seconds` 4–12 秒（默认 5）；分辨率 `--video-resolution` `720P`/`960P`/`2K`（Flash 仅 720P；注意是大写 P，与 H3 的 480p/768p/1080p 不同）
- 参考素材：`--images`（普通版最多 8 张 / Flash 最多 5 张）、`--audios`（最多 3 段）、`--videos`（仅普通版最多 3 段）；单值 `--image`/`--audio-url`/`--video-url` 会自动转为对应数组
- 视频参考素材如需精确片段，可用 JSON 数组直传 `--videos '[{"url":"https://v.mp4","start_seconds":2}]'`

```bash
# 文生视频
node scripts/invoke.js --platform aipdd --type video --prompt "提示词" --model "ap-agnes-video-2.5" --duration-seconds 8 --video-resolution 720P --ratio "16:9"

# 首尾帧生视频
node scripts/invoke.js --platform aipdd --type video --prompt "提示词" --model "ap-agnes-video-2.5" --mode first_last_frame_to_video --first-frame "https://首帧URL" --last-frame "https://尾帧URL"

# 参考图 + 参考音频生视频
node scripts/invoke.js --platform aipdd --type video --prompt "提示词" --model "ap-agnes-video-2.5" --mode reference_to_video --images "https://a.png,https://b.png" --audios "https://音轨.mp3"
```

### 语音合成 TTS（异步）

端点 `/v1/audio/speech`，`--type audio`；`--input` 为待合成文本，`--audio-url` 为参考人声音频 URL（映射到网关必填的 `audio` 字段，IndexTTS 音色克隆，**网关实测必填**；无参考音频时请改用 `--platform newapi` 或本地 edge-tts）。付费合成前按音频技能规则先出制作卡。

```bash
node scripts/invoke.js --platform aipdd --type audio --input "口播文字稿" --model "ap-indextts-2" --audio-url "https://example.com/参考人声.wav"
```

### 语音识别 / 转写 ASR

本地音频文件同步转写走 `/v1/audio/transcriptions`（`--type transcribe --file`）：

```bash
node scripts/invoke.js --platform aipdd --type transcribe --model "ap-funasr" --file "/path/to/audio.wav" --language "zh"
```

> 返回：同步，`{success, status, type:"transcribe", data}`；转写文本在 `data.text`（whisper 兼容格式，可用 `--response-format text|json` 控制）。

公网音频 URL、需要说话人分离/情绪标签/字幕文件时，走 shared-tasks FunASR curl 流程（见 [03-cloud-funasr](03-cloud-funasr.md)）。

### 决策模型（同步）

端点 `/v1/systemone`，`--type systemone`，`--query` 传决策输入；仅接受平台维护的 `ap-` 前缀决策模型名。**当前测试账号 `/v1/models` 未列出任何已发布决策模型（实测返回“决策模型不存在或未发布”），因此默认回退用 `--type chat` 做选段/高光等判定**，仅当平台确认已开放某决策模型名时再用 systemone。

```bash
# 仅当平台已开放决策模型时才用；否则走 --type chat
node scripts/invoke.js --platform aipdd --type systemone --query "从以下片段时间轴中选出最适合做前3秒钩子的一段并给出理由" --model "<平台已发布的决策模型名>"
```

### 向量模型 / 嵌入（同步）

端点 `/v1/embeddings`，`--type embeddings`，`--input` 单条文本或 JSON 数组。用于素材语义检索、去重、找相似文案参考。

```bash
# 单条
node scripts/invoke.js --platform aipdd --type embeddings --model "ap-qwen3-embedding:0.6b" --input "清晨海岸空镜"
# 批量（JSON 数组）
node scripts/invoke.js --platform aipdd --type embeddings --model "ap-qwen3-embedding:0.6b" --input '["镜头一描述","镜头二描述"]'
```

> 返回：默认只回摘要 `{count, dimensions, embeddings_preview（前8维）, usage}`，**不回全量向量**；需要完整向量时加 `--output outputs/emb.json`（返回会多一个 `file` 字段，全量向量落盘到该文件）。若上游返回非 `data[].embedding` 结构则原样透传。

## 调用规则

- 用户明确指定模型时必须使用指定模型
- 用户没有指定模型时，先询问用户选择哪个模型，不要静默选择收费模型
- 视频生成是异步任务，需要轮询等待完成，不能在任务未完成时声称成功
- 生成结果需要报告状态、使用的模型和结果 URL
- 上游服务失败时保留原始错误信息，不要自动换模型重试
- API Key 禁止回显到对话、日志或报告中

## 错误处理

| 现象 | 处理方式 |
|---|---|
| 缺少 apiKey | 引导用户到 app.aipdd.work 注册，在「全局设置 → API Key 管理」生成 API Key |
| 401 鉴权失败 | 检查 apiKey 是否正确或已过期 |
| 模型不存在 | 对照 `GET /v1/models` 清单列出可用模型让用户重新选择 |
| 决策模型 400 “仅接受平台维护模型/不存在或未发布” | systemone 需传平台维护的 `ap-` 前缀决策模型名，先向用户确认模型名 |
| 视频任务失败 | 保留上游错误信息反馈用户 |
| 任务超时 | 告知用户任务超时，建议重试或检查上游服务 |

## 更新后

返回主技能 [../model-invoker.md](../model-invoker.md) 继续执行。
