---
name: cloud-funasr
displayName: FunASR音频转写
description: 通过 AIPDD 共享算力平台调用 FunASR 进行音频转写与字幕生成，支持情绪标签、说话人分离、多语言识别。当用户需要音频转文字、生成字幕、语音转写、会议记录、访谈转写、课程字幕时使用本技能。触发词：FunASR、音频转写、语音转文字、字幕生成、SRT、VTT、会议记录、说话人分离、情绪标签。
---

# FunASR 音频转写

## 适用场景

用户需要将音频文件转写为文字，或生成字幕文件（SRT/VTT），支持情绪标签、说话人分离和多语言识别。

> 本技能适用于 **URL 音频 + 共享算力任务**（带 diarization/情绪/字幕文件）的复杂转写；若只是把**本地音频文件**快速转文字，可直接走 `node scripts/invoke.js --platform aipdd --type transcribe --model "ap-funasr" --file <音频路径>`（对应 `/v1/audio/transcriptions`）。

## 配置

FunASR 使用 AIPDD 共享任务接口，鉴权与 AIPDD 平台共用，配置存储在 [../config.json](../config.json) 的 `aipdd` 节点：

| 配置项 | 用途 |
|---|---|
| `aipdd.baseUrl` | 平台地址（固定 `https://api.aipdd.work`） |
| `aipdd.apiKey` | API Key（`sk-xxxx`，禁止回显） |

鉴权方式：`Authorization: Bearer sk-xxxx` 或 `X-API-Key: sk-xxxx`。

### 凭证自动保存

FunASR 与 AIPDD 共用同一 API Key。用户在对话中提供 AIPDD API Key 后，**立即自动保存到 config.json**，下次直接复用：

1. 用户提供 apiKey 后，立即通过 `echo '{"platform":"aipdd","baseUrl":"https://api.aipdd.work","apiKey":"..."}' | node scripts/configure.js` 写入
2. 回复"已保存到 config.json，下次直接使用"
3. 下次调用直接从 config.json 读取，不再向用户索要

凭证值本身不写入记忆，仅保存到 config.json。详见 [02-cloud-aipdd](02-cloud-aipdd.md) 的凭证自动保存章节。

## 能力码

| 能力码 | 说明 | 默认输出 |
|---|---|---|
| `aipdd_funasr_transcribe` | 通用音频转写，支持情绪/事件标签和说话人分离 | JSON |
| `aipdd_funasr_subtitle` | 音频转写 + 字幕文件生成，支持情绪/事件标签和说话人分离 | JSON、SRT、VTT |

## 工作流程

1. **获取可用能力**（可选）：查询当前在线能力，以返回的 `params`、`pricingConfig` 为准
2. **创建任务**：提交音频 URL 和转写参数
3. **轮询状态**：按 `pollAfterMs` 间隔轮询，直到 `resultReady=true` 或终态
4. **获取结果**：`resultReady=true` 后调用结果接口
5. **反馈结果**：整理转写文本、分段、说话人信息反馈用户

## 1. 获取可用能力（可选）

```bash
curl -s -X GET \
  'https://api.aipdd.work/shared-tasks/scripts?enabled=true&status=ONLINE&adapterCode=funasr_python&endpointType=audio-transcriptions' \
  -H 'Authorization: Bearer <api-key>'
```

或通过 NewAPI 统一能力目录：

```bash
curl -s -X GET \
  'https://api.aipdd.work/v1/capabilities?adapterCode=funasr_python&endpointType=audio-transcriptions' \
  -H 'Authorization: Bearer sk-xxxx'
```

关键返回字段：`code`（任务能力码）、`taskKind`（`speech_to_text` 或 `subtitle_generation`）、`params`（可用参数定义）、`pricingConfig`（价格配置）。

## 2. 创建任务

```bash
curl -s -X POST 'https://api.aipdd.work/shared-tasks/tasks' \
  -H 'Authorization: Bearer <api-key>' \
  -H 'Content-Type: application/json' \
  -d '{
    "requestId": "funasr-<时间戳>-<序号>",
    "taskName": "<任务名称>",
    "taskTypeCode": "aipdd_funasr_transcribe",
    "input": {
      "audio": "https://example.com/audio.wav",
      "language": "auto",
      "outputFormats": ["json"],
      "enableEmotionLabels": true,
      "enableSpeakerDiarization": true,
      "maxDurationSeconds": 3600
    }
  }'
```

### input 参数

| 字段 | 必填 | 默认值 | 说明 |
|---|---|---|---|
| `audio` | 是 | 无 | 音频文件 URL 或平台文件 ID。URL 需可由服务端访问。支持 `audio/*`。上限 1 GiB、最长 3600 秒 |
| `language` | 否 | `auto` | 语言提示：`auto`、`zh`、`en`、`ja`、`ko`、`yue` |
| `outputFormats` | 否 | 转写 `["json"]`，字幕 `["json","srt","vtt"]` | 输出格式：`json`、`srt`、`vtt` |
| `enableEmotionLabels` | 否 | `true` | 是否保留情绪/事件标签 |
| `enableSpeakerDiarization` | 否 | `true` | 是否启用说话人分离 |
| `maxDurationSeconds` | 否 | `3600` | 运行时安全上限，不作为计费依据 |

**禁止**传入 `durationSeconds`、`numFrames`、`frameRate`、`startTime`、`endTime`，这些字段不在 FunASR 白名单内，会被拒绝。

### 创建成功响应

响应包裹为 `{ code, message, data }`，关键字段：

| 字段 | 说明 |
|---|---|
| `data.id` | 平台任务 ID，后续查询使用 |
| `data.status` | 创建后通常为 `QUEUED` |
| `data.input._inputMedia.audio.durationSeconds` | 平台预处理得到的可信音频时长，计费依据 |
| `data.billingStatus` | 计费状态（`frozen` 表示费用已冻结） |
| `data.costAwcoin` | 冻结/消耗的 AWcoin |
| `data.resultReady` | 是否可获取结果 |
| `data.pollAfterMs` | 建议下次轮询间隔（毫秒） |

## 3. 轮询任务状态

```bash
curl -s -X GET \
  'https://api.aipdd.work/shared-tasks/tasks/<taskId>' \
  -H 'Authorization: Bearer <api-key>'
```

常见状态：

| 状态 | 说明 |
|---|---|
| `QUEUED` | 已排队，等待调度 |
| `ASSIGNED` | 已分配给设备 |
| `RUNNING` | 执行中 |
| `RETRY_WAIT` | 执行失败后等待重试 |
| `SUCCESS` | 执行成功 |
| `FAILED` | 执行失败 |
| `CANCELED` | 用户取消 |
| `EXPIRED` | 调度或执行租约超时 |

轮询策略：
1. 创建后读取 `pollAfterMs`
2. 按 `pollAfterMs` 调用状态接口
3. `resultReady=true` 时调用结果接口
4. `FAILED`、`CANCELED`、`EXPIRED` 时停止轮询

## 4. 获取任务结果

只有 `resultReady=true` 后才调用：

```bash
curl -s -X GET \
  'https://api.aipdd.work/shared-tasks/tasks/<taskId>/result' \
  -H 'Authorization: Bearer <api-key>'
```

### 结果字段

| 字段 | 说明 |
|---|---|
| `output.text` | 完整转写文本 |
| `output.durationSeconds` | 实际音频时长（秒） |
| `output.segments` | 分段转写结果 |
| `segments[].startMs` / `endMs` | 分段起止时间（毫秒） |
| `segments[].text` | 当前分段文本 |
| `segments[].language` | 分段语言 |
| `segments[].emotion` | 情绪标签（开启时返回） |
| `segments[].events` | 事件标签（开启时返回） |
| `segments[].speaker` | 说话人标签（开启时返回） |
| `output.speakers` | 说话人标签列表 |
| `output.files` | JSON/SRT/VTT 文件 ID 汇总 |
| `objectRefs` | 产物对象引用（含 URL） |
| `downloadRefs` | 下载引用（优先使用 `downloadUrl` 下载文件） |

## 5. 取消任务

```bash
curl -s -X POST \
  'https://api.aipdd.work/shared-tasks/tasks/<taskId>/cancel' \
  -H 'Authorization: Bearer <api-key>'
```

终态任务不可取消。取消后未结算的冻结费用会退款。

## 计费说明

FunASR 按平台预处理得到的可信音频实际秒数计费：

```
计费秒数 = max(minSeconds, ceil(durationSeconds))
冻结金额 = 单价 AWcoin/秒 * 计费秒数
```

不要硬编码价格，以能力列表返回的 `pricingConfig.chargeConfig` 为准。任务成功后消费冻结金额；失败/取消/过期时按规则退回。

## 错误处理

| 场景 | 处理方式 |
|---|---|
| 未鉴权或 token 失效 | 返回 401，检查 apiKey |
| 缺少 `taskTypeCode` | 创建请求非法，补全能力码 |
| 缺少 `input.audio` | 必填参数缺失，提示用户提供音频 URL |
| 音频 URL 不可访问 | 平台预处理下载失败，确认 URL 可由服务端访问 |
| 音频 MIME 不符合 `audio/*` | 确认文件类型 |
| 传入 `durationSeconds` 等禁用字段 | 删除这些字段，让平台从音频解析时长 |
| 无法解析音频时长 | 确认 URL 可下载、内容为音频、文件未损坏，优先 WAV/MP3 |
| 余额不足 | 冻结 AWcoin 失败，提示用户充值 |
| 结果未就绪 | `resultReady=false` 时不要请求结果接口 |
| 结果校验失败 | 缺少产物时任务标记失败并退款 |

## 接入建议

- 不要硬编码参数上限，优先使用能力列表返回的 `params`
- 只发送 `params` 中声明的输入字段，不要透传视频类字段
- `requestId` 由调用方稳定生成，同用户内唯一即可，重试时复用
- 下载结果文件优先使用 `downloadRefs`，展示文本使用 `output.text` 和 `output.segments`
- 字幕场景优先调用 `aipdd_funasr_subtitle`，保留默认 `outputFormats`
- 通用转写只需结构化文本时调用 `aipdd_funasr_transcribe`

## 更新后

返回主技能 [../model-invoker.md](../model-invoker.md) 继续执行。
