---
name: cloud-newapi
displayName: NewAPI平台调用
description: 通过用户自建的 NewAPI 中转服务地址和密钥调用多模态模型，支持文生图、图生图、文生视频、图生视频、语音合成以及 AI 对话。当用户需要通过 NewAPI 生成图片、视频、音频或进行多轮对话时使用本技能。触发词：NewAPI、中转服务、文生图、图生图、文生视频、图生视频、语音合成、AI对话、多轮对话、Seedance。
---

# NewAPI 平台调用

## 适用场景

用户已有自建 NewAPI 中转服务，需要调用文生图、图生图、文生视频、图生视频、语音合成或 AI 对话功能。

## 配置

NewAPI 配置存储在 [../config.json](../config.json) 的 `newapi` 节点：

| 配置项 | 用途 |
|---|---|
| `newapi.baseUrl` | NewAPI 服务地址（如 `https://your-newapi.example.com`） |
| `newapi.apiKey` | API Key（禁止回显到对话、日志或报告中） |
| `newapi.pollSeconds` | 异步任务轮询间隔（默认 10 秒） |
| `newapi.timeoutSeconds` | 异步任务超时（默认 900 秒） |

配置通过 `node scripts/configure.js` 标准输入写入，不要把密钥放在命令行参数中。也支持环境变量 `NEWAPI_BASE_URL`、`NEWAPI_API_KEY`。

### 凭证自动保存

用户在对话中提供 API Key（和 baseUrl）后，**立即自动保存到 config.json**，下次直接复用、不再每次索要：

1. 用户提供 baseUrl 和 apiKey 后，立即通过 `echo '{"platform":"newapi","baseUrl":"...","apiKey":"..."}' | node scripts/configure.js` 写入
2. 回复"已保存到 config.json，下次直接使用"
3. 下次调用直接从 config.json 读取，不再向用户索要

凭证值本身不写入记忆，仅保存到 config.json。

## 调用规则

- 用户明确指定模型时必须使用指定模型
- 用户没有指定模型时，先询问用户选择哪个模型，不要静默选择收费模型
- 图生图、图生视频、音频参考需要使用 HTTPS URL 地址
- 视频和音频生成是异步任务，需要轮询等待完成，不能在任务未完成时声称成功
- 生成结果需要报告状态、使用的模型和结果 URL
- 上游服务失败时保留原始错误信息，不要自动换模型重试

## 使用脚本

通过 `scripts/invoke.js` 统一调用：

```bash
# 文生图
node scripts/invoke.js --platform newapi --type image --prompt "提示词" --model "模型名"

# 图生图
node scripts/invoke.js --platform newapi --type image --prompt "提示词" --model "模型名" --image "https://参考图URL"

# 文生视频
node scripts/invoke.js --platform newapi --type video --prompt "提示词" --model "模型名" --duration 5 --ratio "16:9"

# 图生视频
node scripts/invoke.js --platform newapi --type video --prompt "提示词" --model "模型名" --video-url "https://参考图URL"

# 语音合成
node scripts/invoke.js --platform newapi --type audio --input "文本内容" --model "模型名"

# AI 对话
node scripts/invoke.js --platform newapi --type chat --input "对话内容" --model "模型名"
```

可选参数：`--image`、`--images`、`--audio-url`、`--video-url`、`--size`、`--duration`、`--ratio`、`--resolution`、`--generate-audio`、`--watermark`、`--output-format`、`--seedance`、`--poll-seconds`、`--timeout-seconds`。

## 端点映射

| 类型 | 端点 |
|---|---|
| 图片生成 | `/v1/images/generations` |
| 视频生成 | `/v1/videos` |
| 视频生成（Seedance） | `/api/v3/contents/generations/tasks`（官方协议，见下节） |
| 语音合成 | `/v1/audio/speech` |
| AI 对话 | `/v1/chat/completions` |

脚本自动在 baseUrl 后补 `/v1`（若未包含）。脚本只输出 JSON 格式结果，将 JSON 中的 `status`、`url`、`error` 字段转换为简洁的中文回复给用户。

## 异步任务轮询

视频和音频为异步任务，脚本内部自动轮询：

1. 提交任务获取 `taskId`
2. 按 `pollSeconds` 间隔轮询状态接口
3. 状态为 `succeeded`/`completed` 时提取结果 URL
4. 状态为 `failed`/`error`/`cancelled` 时报错
5. 超过 `timeoutSeconds` 时报超时

脚本已内置此逻辑，无需手动轮询。

## Seedance 官方协议

Seedance 视频生成走独立的官方协议入口，与通用视频端点不同：

| 操作 | 端点 |
|---|---|
| 创建任务 | `POST /api/v3/contents/generations/tasks` |
| 查询任务 | `GET /api/v3/contents/generations/tasks/{task_id}` |

创建成功只返回 `{"id":"task_xxx"}`；查询必须使用上面的官方路径，**不要**拿该 id 去查 `/v1/videos/{task_id}`。脚本通过 `--seedance` 标志开启，或模型名包含 `seedance` 时自动识别（自动去掉 baseUrl 的 `/v1` 版本段）。

### 模型清单

| 模型 | 可用分辨率（`--resolution`） |
|---|---|
| `AP Seedance-2.0 VIP` | 480p / 720p / 1080p / 4k |
| `AP Seedance-2.0 标准版` | 480p / 720p |
| `AP Seedance-2.0 轻量版` | 480p / 720p |
| `AP Seedance-2.0 高性价比版` | 1080p / 4k |
| `AP Seedance-2.5 标准版` | 480p / 720p / 1080p |

### 调用示例

```bash
# 文生视频（2.5 标准版，自动时长）
node scripts/invoke.js --platform newapi --type video --model "AP Seedance-2.5 标准版" --prompt "提示词" --seedance

# 指定时长 10 秒、21:9、720p、生成音频
node scripts/invoke.js --platform newapi --type video --model "AP Seedance-2.5 标准版" --prompt "提示词" --seedance --duration 10 --ratio "21:9" --resolution 720p --generate-audio

# 参考图 + 参考视频（2.0 标准版，正数秒时长）
node scripts/invoke.js --platform newapi --type video --model "AP Seedance-2.0 标准版" --prompt "提示词" --seedance --image "https://参考图URL" --video-url "https://参考视频URL" --duration 5

# 首尾帧生视频（--first-frame 与 --last-frame 必须同时提供）
node scripts/invoke.js --platform newapi --type video --model "AP Seedance-2.5 标准版" --prompt "提示词" --seedance --first-frame "https://首帧URL" --last-frame "https://尾帧URL"
```

参考素材参数 `--image`/`--images`、`--video-url`、`--audio-url`、`--first-frame`/`--last-frame` 会自动组装为 `content` 数组并标注角色（reference_image / reference_video / reference_audio / first_frame / last_frame）；高级用法可用 `--content '<JSON 数组>'` 直接传递完整 content。

### 2.0 与 2.5 差异

| 参数 | Seedance 2.0 | Seedance 2.5 |
|---|---|---|
| `--ratio` | 16:9 / 9:16 / 1:1 / 4:3 / 3:4 | 另支持 21:9、adaptive（默认 adaptive；首尾帧/edit/extend 必须 adaptive） |
| `--duration` | 正数秒，默认 5 | `-1`（自动）或 4–30，默认 -1；可用 `--duration auto`；edit 必须 -1 |
| `--generate-audio` | 默认 false | 默认 true |
| `--seed` | 支持 | 不支持 |
| 仅本版可用 | `service_tier` | `priority`、`omni_reference_task_type`（reference/edit/extend）、`character_id`（单角色，不能与参考素材同传） |

### 注意事项

- `prompt` 与 `content` 至少提供一个；2.0 与 2.5 的默认值、比例、时长、禁用字段不同，不要混用
- 首尾帧不能与参考媒体（参考图/参考视频/参考音频）混用；`last_frame` 必须搭配 `first_frame`
- 2.5 的 content 最多 50 项（图片 30、视频 10、音频 10）
- 普通 2.5 模型不支持 frames/fps 变体、camera_fixed、draft、service_tier 等字段

## 错误处理

| 现象 | 处理方式 |
|---|---|
| 缺少 baseUrl 或 apiKey | 提示用户通过 `node scripts/configure.js` 配置 |
| HTTP 错误 | 保留原始错误信息反馈用户，不自动换模型重试 |
| 任务超时 | 告知用户任务超时，建议检查上游服务或增加 timeout |
| 异步任务失败 | 保留上游返回的错误信息反馈用户 |

## 更新后

返回主技能 [../model-invoker.md](../model-invoker.md) 继续执行。
