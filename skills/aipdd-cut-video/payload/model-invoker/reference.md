# 多模型聚合调用 — 详细 API 参考

本文件是 [model-invoker.md](model-invoker.md) 的补充参考，仅在需要进阶用法时读取。

## 常见故障排查（自愈知识库）

由 [08-local-self-heal](skills/08-local-self-heal.md) 与 [10-cloud-self-heal](skills/10-cloud-self-heal.md) 子技能共同维护：每次自愈成功后追加或更新已验证方案，**一行一条，同类合并不重复**。

| 现象 | 根因 | 方案（已验证） | 适用边界 |
|---|---|---|---|
| curl 连接拒绝/超时 | 服务未启动 | 调用 service-autostart 自动启动并轮询就绪 | 所有环境 |
| HTTP 400 | 节点 class_type 或输入名错误 | object_info 校验后修正 | 所有环境 |
| Ollama 报 model not found | 模型名不存在 | /api/tags 确认实际模型名后重试 | 所有环境 |
| ComfyUI 执行报错提示 checkpoint 不存在 | ckpt_name 错误 | object_info/CheckpointLoaderSimple 确认后修正 | 所有环境 |
| CUDA out of memory | 显存不足 | 降低分辨率/steps/batch_size 重试 | 单 GPU 环境 |
| 任务长时间无进展 | 队列卡死 | POST /interrupt 中断后重提；无效则 POST /queue 清空 | 所有环境 |
| class_type not found | 节点/插件缺失 | 换标准模板或安装插件 | 自定义工作流场景 |
| 启动即退出报路径错误 | working_dir 配置错误 | service-discovery 重新发现并更新 config | 所有环境 |
| 启动即退出报 python 错误 | python 环境不对 | 试 python3 或激活 venv 后更新 config.command | 所有环境 |
| 云平台 401 鉴权失败 | apiKey 错误或过期 | 检查 config.json 对应平台的 apiKey，通过 configure.js 重新写入 | 所有环境 |
| 云平台 429 限流 | 请求频率超限 | 等待 10 秒重试，降低频率，检查平台配额 | 所有环境 |
| 云平台模型不存在 | 模型名拼写错误或已下线 | 对照子技能模型清单核对，列出可用模型让用户选择 | 所有环境 |
| 云平台异步任务超时 | 上游服务慢或不可达 | 增大 timeoutSeconds 或检查上游服务状态 | 所有环境 |
| 云平台网络不可达 | 本机网络/代理拦截或 baseUrl 拼写错误 | 检查本机网络连通性与代理，检查 config.json baseUrl | 所有环境 |
| FunASR 音频不可访问 | URL 不可公网访问或非 audio MIME | curl -I 确认 URL 可达，确认 Content-Type 为 audio/* | FunASR |
| FunASR 计费失败 | 余额不足或传入禁用字段 | 确认未传 durationSeconds 等，检查平台余额 | FunASR |

## Ollama API（端口 11434）

基础地址：`http://127.0.0.1:11434`（端口以 config.json 的 `services.ollama.port` 为准）

### 模型管理

| 操作 | 方法与路径 | 请求体 | 说明 |
|---|---|---|---|
| 列出模型 | `GET /api/tags` | - | 返回 `models` 数组（name、size、parameter_size 等） |
| 模型信息 | `POST /api/show` | `{"model": "..."}` | 详情、模板、参数 |
| 拷贝模型 | `POST /api/copy` | `{"source": "...", "destination": "..."}` | 复制 |
| 删除模型 | `DELETE /api/delete` | `{"model": "..."}` | 删除模型 |
| 拉取模型 | `POST /api/pull` | `{"model": "llama3.2", "stream": false}` | 下载模型，可耗时较长 |
| 已加载模型 | `GET /api/ps` | - | 当前内存中的模型 |

### 文本生成（/api/generate）

常用参数：

| 参数 | 类型 | 说明 |
|---|---|---|
| `model` | string | 必填，模型名 |
| `prompt` | string | 必填，提示词 |
| `system` | string | 系统提示词 |
| `template` | string | 自定义提示模板 |
| `context` | array | 前次响应的 `context`，用于多轮续接 |
| `stream` | bool | 默认 true；AI 调用建议 false |
| `options` | object | `temperature`、`num_predict`、`top_p` 等推理参数 |
| `format` | string | `"json"` 强制 JSON 输出 |

响应（stream=false）：`{"model": "...", "response": "...", "done": true, "context": [...]}`

多轮续接示例：

```bash
curl -s -X POST http://127.0.0.1:11434/api/generate -H "Content-Type: application/json" -d '{
  "model": "<model>",
  "prompt": "<下一轮问题>",
  "context": <上一轮响应中的 context 数组>,
  "stream": false
}'
```

### 对话（/api/chat）

```bash
curl -s -X POST http://127.0.0.1:11434/api/chat -H "Content-Type: application/json" -d '{
  "model": "<model>",
  "messages": [
    {"role": "system", "content": "你是助手"},
    {"role": "user", "content": "你好"},
    {"role": "assistant", "content": "你好！"},
    {"role": "user", "content": "介绍一下自己"}
  ],
  "stream": false,
  "options": {"temperature": 0.7}
}'
```

响应：`{"message": {"role": "assistant", "content": "..."}, "done": true}`

### 嵌入（/api/embeddings）

```bash
curl -s -X POST http://127.0.0.1:11434/api/embeddings -H "Content-Type: application/json" -d '{
  "model": "<model>",
  "prompt": "<文本>"
}'
```

返回 `{"embedding": [0.1, 0.2, ...]}`。

### 版本信息

```bash
curl -s http://127.0.0.1:11434/api/version
```

### 注意事项

- 默认监听 `127.0.0.1:11434`；若需局域网访问需设置 `OLLAMA_HOST=0.0.0.0`
- 首轮推理需加载模型到内存，可能较慢（`/api/ps` 可确认加载状态）
- 拉取模型命令：`ollama pull <model>`

## ComfyUI API（端口 8188）

基础地址：`http://127.0.0.1:8188`（端口以 config.json 的 `services.comfyui.port` 为准）

### 常用端点

| 端点 | 说明 |
|---|---|
| `GET /system_stats` | 系统状态、设备信息、VRAM |
| `GET /object_info` | 全部节点定义（输入类型、默认值） |
| `GET /object_info/<节点类型>` | 单个节点定义 |
| `GET /queue` | 当前队列（running + pending） |
| `POST /prompt` | 提交任务，返回 `{"prompt_id": "..."}` |
| `POST /interrupt` | 中断当前任务 |
| `POST /queue` | 清空队列（body 含 `clear: true`） |
| `GET /history/<prompt_id>` | 查询任务状态与输出 |
| `GET /view` | 获取图片（filename/subfolder/type 参数） |
| `POST /upload/image` | 上传图片（图生图输入） |
| `WS /ws?clientId=<id>` | WebSocket 实时消息 |
| `GET /api/userdata?dir=<目录>` | 用户数据目录（自定义节点配置等；`dir` 为查询参数） |

### 提交任务通用格式

```json
{
  "prompt": {
    "<节点ID>": {
      "class_type": "<节点类名>",
      "inputs": {
        "<输入名>": "<值或链接>"
      }
    }
  },
  "client_id": "<客户端标识，需与 WebSocket 一致>"
}
```

节点链接格式：`["<来源节点ID>", <输出索引>]`

### 工作流文件格式转换（ui → api）

ComfyUI 前端保存的工作流是 `nodes`/`links` 结构（ui 格式），`/prompt` 接口需要 `class_type`/`inputs` 结构（api 格式）。用内联 python 转换：

```python
import json

wf = json.load(open("<工作流.json>", encoding="utf-8"))
links = {l[0]: l for l in wf["links"]}  # link_id -> [id, from_node, from_slot, to_node, to_slot, type]
prompt = {}
for node in wf["nodes"]:
    inputs = {}
    for key, val in node.get("inputs", {}).items():
        if isinstance(val, dict) and val.get("link") is not None and val["link"] in links:
            link = links[val["link"]]
            inputs[key] = [str(link[1]), link[2]]  # [来源节点ID, 输出槽位]
        else:
            inputs[key] = val.get("value", "") if isinstance(val, dict) else val
    prompt[str(node["id"])] = {"class_type": node["type"], "inputs": inputs}

json.dump({"prompt": prompt, "client_id": "local-ai-client"},
          open("<转换后.json>", "w", encoding="utf-8"), ensure_ascii=False, indent=2)
```

转换后校验：每个节点必须有正确的 `class_type`；文本输入在 ui 格式中位于 `widgets_values`，需按节点定义（`GET /object_info/<type>`）的输入顺序映射，脚本自动映射不到时手动补充提示词、模型名等关键输入。

### 查询任务结果

`GET /history/<prompt_id>` 响应结构：

```json
{
  "<prompt_id>": {
    "status": {
      "status_str": "success" | "error",
      "completed": true,
      "messages": [["execution_error", {"exception_message": "...", ...}]]
    },
    "outputs": {
      "9": {
        "images": [
          {"filename": "local-ai_00001_.png", "subfolder": "", "type": "output"}
        ]
      }
    }
  }
}
```

错误排查：优先读取 `status.messages` 中 `execution_error` 的 `exception_message`。

### 图生图工作流模板

在文生图基础上将 `EmptyLatentImage`（节点 5）替换为 `LoadImage` + `VAEEncode`：

```json
{
  "prompt": {
    "1": {"class_type": "CheckpointLoaderSimple", "inputs": {"ckpt_name": "<模型>"}},
    "2": {"class_type": "LoadImage", "inputs": {"image": "<已上传图片文件名>"}},
    "3": {"class_type": "VAEEncode", "inputs": {"pixels": ["2", 0], "vae": ["1", 2]}},
    "4": {"class_type": "CLIPTextEncode", "inputs": {"text": "<正向提示词>", "clip": ["1", 1]}},
    "6": {"class_type": "CLIPTextEncode", "inputs": {"text": "<负向提示词>", "clip": ["1", 1]}},
    "7": {"class_type": "KSampler", "inputs": {"seed": 42, "steps": 20, "cfg": 8, "sampler_name": "euler", "scheduler": "normal", "denoise": 0.6, "model": ["1", 0], "positive": ["4", 0], "negative": ["6", 0], "latent_image": ["3", 0]}},
    "8": {"class_type": "VAEDecode", "inputs": {"samples": ["7", 0], "vae": ["1", 2]}},
    "9": {"class_type": "SaveImage", "inputs": {"filename_prefix": "local-ai-img2img", "images": ["8", 0]}}
  },
  "client_id": "local-ai-client"
}
```

注意：图生图时 `denoise`（重绘幅度）建议 0.3-0.8，越低越接近原图。

### 上传图片（图生图前置步骤）

```bash
curl -s -X POST http://127.0.0.1:8188/upload/image \
  -F "image=@<本地图片路径>" \
  -F "overwrite=true"
```

返回 `{"name": "<上传后的文件名>", "subfolder": "", "type": "input"}`。

### WebSocket 实时进度

协议消息类型：`status`（队列变化）、`progress`（当前任务进度）、`executing`（执行节点变化）、`executed`（节点输出）。

```python
# 使用 Python 监听进度（需 pip install websockets）
import asyncio, json, websockets

async def listen(client_id):
    async with websockets.connect(f"ws://127.0.0.1:8188/ws?clientId={client_id}") as ws:
        while True:
            msg = json.loads(await ws.recv())
            if msg["type"] == "progress":
                d = msg["data"]
                print(f"进度: {d['value']}/{d['max']}")
            elif msg["type"] == "executed" and "images" in str(msg):
                print("生成完成:", msg)

asyncio.run(listen("local-ai-client"))
```

### LoRA 与额外节点（可选）

- `LoraLoader`：`{"class_type": "LoraLoader", "inputs": {"model": ["1", 0], "clip": ["1", 1], "lora_name": "<lora文件名>", "strength_model": 0.8, "strength_clip": 0.8}}`，需先通过 `GET /object_info/LoraLoader` 确认可用 LoRA 列表
- `ControlNetLoader`、`CLIPVisionLoader` 等高级节点同理：先查 `object_info` 获取可用文件名

### 注意事项

- 默认仅监听 `127.0.0.1:8188`；局域网访问需 `--listen 0.0.0.0` 启动
- 提交工作流 JSON 前，务必通过 `object_info` 校验节点类名与输入名，避免 400 错误
- `client_id` 需在提交任务与 WebSocket 连接间保持一致才能收到对应消息

## AIPDD / FunASR 进阶参考

AIPDD 闲置算力平台的详细模型清单、端点说明、调用示例见子技能 [02-cloud-aipdd](skills/02-cloud-aipdd.md)。

FunASR 音频转写的详细任务参数、计费规则、错误处理见子技能 [03-cloud-funasr](skills/03-cloud-funasr.md)。
