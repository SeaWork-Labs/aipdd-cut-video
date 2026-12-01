---
name: local-service-autostart
displayName: 本地服务自动启动
description: 当用户请求本地 AI 服务（ComfyUI/Ollama）但服务未启动时，读取 config.json 中的启动参数自动启动服务，并轮询健康检查确认服务就绪；启动失败时读取日志诊断并反馈。当服务离线、端口无响应、需要自动拉起本地服务时使用本技能。触发词：启动服务、开启 Ollama、启动 ComfyUI、把服务跑起来、服务离线、端口无响应、自动拉起。
---

# 服务自动启动

## 触发条件

- **被动触发**：用户提出需求 → 服务检测离线 → 自动启动
- **主动触发（一句话启动）**：用户直接说"启动服务"、"开启 Ollama"、"把服务跑起来"等 → 直接启动指定服务或全部服务，无需先有生成需求

## 主动启动流程

用户一句话启动时：

1. **解析目标**：用户点名了哪个服务就启动哪个（如"启动 ComfyUI"）；未点名则启动 config.json 中登记的全部服务（依次启动，互不影响）
2. **逐个执行**：对每个目标服务执行下方工作流程（先检测在线则跳过）
3. **汇总反馈**：输出启动结果表（服务名、状态、耗时），格式：

| 服务 | 状态 | 说明 |
|---|---|---|
| Ollama (11434) | ✅ 已启动 | 就绪耗时 3 秒 |
| ComfyUI (8188) | ⚠️ 已在线 | 检测时已运行，无需启动 |

## 工作流程

1. **读取配置**：读取技能包根目录 [../config.json](../config.json) 的 `services` 节点，获取目标服务的 `host`、`port`、`health_path`、`startup.command`、`startup.working_dir`、`startup.log_file`
2. **启动前检查**：目标端口（`services.<服务>.port`）是否已被占用（`lsof -i :<端口>`）；已被占用则说明服务可能已在运行但健康检查异常，进入"启动失败诊断"
3. **启动服务**：按配置后台运行启动命令
4. **等待就绪**：每 2-3 秒执行一次健康检查，最多等待 60 秒
5. **反馈结果**：就绪 → 返回主技能继续执行；失败 → 读日志诊断并反馈

## 启动命令模板

```bash
# Ollama（后台运行，日志写入 config 的 log_file）
nohup ollama serve > /tmp/ollama.log 2>&1 &

# ComfyUI（后台运行，先进入 config 的 working_dir）
cd <working_dir> && nohup python main.py > /tmp/comfyui.log 2>&1 &
```

执行方式：使用终端后台运行（is_background=true），避免阻塞；日志路径以 config.json 的 `log_file` 为准。

## 等待就绪

```bash
# 每 2-3 秒重试，最多 60 秒；地址按 http://<host>:<port> 从 config.json 拼接
curl -s -m 3 http://127.0.0.1:8188/system_stats   # ComfyUI，端口以 services.comfyui.port 为准
curl -s -m 3 http://127.0.0.1:11434/api/tags       # Ollama，端口以 services.ollama.port 为准
```

地址与路径从 config.json 读取，不要硬编码。

## 启动失败诊断

按顺序排查，将结论反馈用户：

1. **读取日志**：查看 config 中 `log_file` 末尾错误行
2. **常见原因与处理**：
   - `working_dir` 未填写或路径错误 → 调用"服务发现"子技能 [04-local-service-discovery](04-local-service-discovery.md) 自动定位并更新配置后重试
   - python 环境不对 → 尝试 `python3`，ComfyUI 常见需激活虚拟环境（`source venv/bin/activate`）
   - 端口被占用 → 查看占用进程；可能服务已启动但监听其他地址
   - 显卡/显存或依赖错误 → 以日志为准反馈用户
3. **给出手动启动命令**：告知用户可自行在终端执行 `command` 启动并观察输出

## 启动后确认

服务就绪后，返回主技能 [../model-invoker.md](../model-invoker.md) 继续执行用户需求。
