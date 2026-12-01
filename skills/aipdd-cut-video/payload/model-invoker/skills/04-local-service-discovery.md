---
name: local-service-discovery
displayName: 本地服务发现
description: 自动发现本地 ComfyUI/Ollama 服务的安装目录与启动信息，并自动更新 config.json 的 startup 配置。当 config.json 的 working_dir 未填写、服务自动启动失败疑似路径问题、或用户要求自动配置本地服务路径时使用本技能。触发词：服务发现、定位安装目录、ComfyUI 在哪、Ollama 在哪、配置路径、发现工作流、扫描工作流。
---

# 服务发现与配置

## 使用场景

- config.json 的 `services.comfyui.startup.working_dir` 未填写
- 服务自动启动失败（疑似路径问题）
- 用户要求自动定位并配置本地服务
- 用户要求发现/登记 ComfyUI 工作流

## 工作流程

1. **定位** ComfyUI 安装目录（按优先级尝试四种方法）
2. **验证** 候选目录有效性
3. **更新** config.json 的 working_dir
4. **发现工作流** 扫描工作流文件并登记到 config.json（可选步骤）
5. **反馈** 结果；多个候选时让用户选择

## 1. 定位 ComfyUI 安装目录（按优先级）

### 方法 A：端口占用反查（服务在运行，最可靠）

端口从 config.json 的 `services.comfyui.port` 读取（默认 8188）：

```bash
lsof -i :<端口>            # 找到监听进程 PID
lsof -a -p <PID> -d cwd    # 查看该进程工作目录
```

输出中的 `cwd` 即为 ComfyUI 安装目录。

### 方法 B：进程命令行查找

```bash
ps aux | grep -iE "comfy|main\.py" | grep -v grep
```

从启动命令中提取工作路径（如 `cd xxx && python main.py`）。

### 方法 C：常见路径探测（服务未运行时）

按顺序检查以下目录是否包含 `main.py` 与 `models/checkpoints`：

- macOS：`~/ComfyUI`、`~/Documents/ComfyUI`、`~/Downloads/ComfyUI`、`~/Desktop/ComfyUI`、`/Applications/ComfyUI`、`/opt/ComfyUI`
- Windows：`C:\ComfyUI`、`D:\ComfyUI`、`%USERPROFILE%\ComfyUI`
- 兜底搜索（限定深度避免过慢）：

```bash
find ~ -maxdepth 3 -type d -name "ComfyUI" 2>/dev/null
```

### 方法 D：询问用户

以上方法均未找到时，直接询问用户 ComfyUI 安装位置，不要擅自放弃或猜测；用户表示未安装 ComfyUI 时，返回主技能走"客户端推荐"流程（[09-local-client-recommend](09-local-client-recommend.md)）。

## 2. 验证候选目录

```bash
ls <候选目录>/main.py
ls <候选目录>/models/checkpoints
```

两者都存在才算有效；`models/checkpoints` 为空目录也有效（可能尚未下载模型）。

## 3. 更新 config.json

用 python3 更新（保留 `_说明` 与其他所有配置，只替换目标字段）：

```bash
python3 - <<'EOF'
import json

path = "../config.json"  # 技能包根目录下的 config.json
cfg = json.load(open(path, encoding="utf-8"))
cfg["services"]["comfyui"]["startup"]["working_dir"] = "<发现的目录>"
json.dump(cfg, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("已更新 working_dir:", cfg["services"]["comfyui"]["startup"]["working_dir"])
EOF
```

补充发现（可选）：
- `which ollama` 无结果时，同样通过端口占用反查 ollama 二进制路径（端口从 config.json 的 `services.ollama.port` 读取），更新 `services.ollama.startup.command`
- 若发现多个有效候选目录，用 AskUserQuestion 让用户选择后再写入

## 4. 发现 ComfyUI 工作流

目标：扫描工作流文件，提取元信息，登记到 config.json 的 `workflows` 数组，供后续调用选择。**用户每保存一个新工作流，都重新执行本流程更新登记。**

### 发现来源（按优先级）

1. **API 方式（服务在线时）**：`GET http://<host>:<port>/api/userdata?dir=workflows` 返回用户工作流列表（`dir` 须用查询参数传递）。API 异常/404 时自动降级到文件系统扫描
2. **文件系统扫描（服务离线时）**：
   - 用户工作流：`<working_dir>/user/default/workflows/*.json`
   - 模板：`<working_dir>/templates/*.json`

### 提取元信息

读取每个工作流 JSON，提取：

- `name`：`title` 字段，无则取文件名（去扩展名）
- `nodes`：节点类型列表（ui 格式取 `nodes[].type`；api 格式取 `prompt[].class_type`）
- `format`：顶层含 `prompt` 字段为 `api` 格式（可直接提交）；含 `nodes`/`links` 字段为 `ui` 格式（提交前需转换，见主技能 [../reference.md](../reference.md)）
- `source`：`user` 或 `template`
- `purpose`：按节点组合推断用途（见下方规则）
- `main_model`：主模型文件名（checkpoint/UNET），提取不到则 `null`

#### purpose 推断规则（按优先级匹配）

| 节点特征 | 用途 |
|---|---|
| `LoadImage` + 修复类（`InpaintModelConditioning`、`SetLatentNoiseMask`） | 局部重绘/修复 |
| `LoadImage` + `VAEEncode` | 图生图 |
| `ControlNetLoader` / `ControlNetApply*` | ControlNet 控制（边缘/姿态/深度等） |
| `IPAdapter*` | 图像风格参考 |
| `LoraLoader` | LoRA 定制 |
| `UpscaleModelLoader` / `ImageUpscaleWithModel` | 超分放大 |
| `EmptyLatentImage` + `KSampler` | 文生图 |
| 其他含 `KSampler`（且无图生图/重绘标签） | 采样生成 |
| 含 `DualCLIPLoader` / `UNETLoader`（flux 关键词） | FLUX 系列生成 |

多条命中时组合描述，如"图生图 + LoRA 定制"；无命中时写"未知用途"。

#### main_model 提取规则

- `CheckpointLoaderSimple` / `CheckpointLoader`：ui 格式取 `widgets_values[0]`；api 格式取 `inputs.ckpt_name`
- `UNETLoader`：`inputs.unet_name`
- 多个模型加载节点时取第一个；提取不到则 `null`

### 更新 config.json（合并去重）

```bash
python3 - <<'EOF'
import json, os

path = "../config.json"  # 技能包根目录
cfg = json.load(open(path, encoding="utf-8"))
found = []
wf_dir = os.path.expanduser("<working_dir>/user/default/workflows")
for f in sorted(os.listdir(wf_dir)):
    if not f.endswith(".json"):
        continue
    try:
        data = json.load(open(os.path.join(wf_dir, f), encoding="utf-8"))
    except Exception:
        continue
    is_api = "prompt" in data
    node_types = ([v.get("class_type") for v in data["prompt"].values()]
                  if is_api else [n.get("type") for n in data.get("nodes", [])])
    tags = []
    if any(t in node_types for t in ("InpaintModelConditioning", "SetLatentNoiseMask")):
        tags.append("局部重绘/修复")
    elif "LoadImage" in node_types and "VAEEncode" in node_types:
        tags.append("图生图")
    if any("ControlNet" in t for t in node_types):
        tags.append("ControlNet控制")
    if any(t.startswith("IPAdapter") for t in node_types):
        tags.append("图像风格参考")
    if "LoraLoader" in node_types:
        tags.append("LoRA定制")
    if any(t in ("UpscaleModelLoader", "ImageUpscaleWithModel") for t in node_types):
        tags.append("超分放大")
    if "EmptyLatentImage" in node_types and "KSampler" in node_types:
        tags.append("文生图")
    elif "KSampler" in node_types and not any(t in tags for t in ("图生图", "局部重绘/修复")):
        tags.append("采样生成")
    if any("UNETLoader" == t or "DualCLIPLoader" == t for t in node_types):
        tags.append("FLUX生成")
    main_model = None
    nodes_iter = (data["prompt"].values() if is_api else data.get("nodes", []))
    for n in nodes_iter:
        t = n.get("class_type", n.get("type"))
        if t in ("CheckpointLoaderSimple", "CheckpointLoader"):
            if is_api:
                main_model = n["inputs"].get("ckpt_name")
            else:
                vals = n.get("widgets_values") or []
                main_model = vals[0] if vals else n.get("inputs", {}).get("ckpt_name")
            break
        if t == "UNETLoader" and not is_api:
            main_model = n.get("inputs", {}).get("unet_name")
            break
    found.append({
        "name": data.get("title", f[:-5]),
        "file": f,
        "path": os.path.join(wf_dir, f),
        "source": "user",
        "format": "api" if is_api else "ui",
        "nodes": node_types,
        "purpose": " + ".join(tags) if tags else "未知用途",
        "main_model": main_model,
    })
cfg["workflows"] = [w for w in cfg.get("workflows", []) if w["file"] in {x["file"] for x in found}] + found
json.dump(cfg, open(path, "w", encoding="utf-8"), ensure_ascii=False, indent=2)
for w in found:
    print(f"- {w['name']}: {w['purpose']} | 主模型: {w['main_model']}")
print(f"发现 {len(found)} 个工作流，config.workflows 现有 {len(cfg['workflows'])} 条")
EOF
```

API 方式发现时同理写入（file 取文件名，path 可为空）。

### 登记结果反馈

告知用户：发现的工作流名称、各自用途（`purpose`）、主模型（`main_model`）、登记数量。无工作流时如实说明目录为空。

## 5. 验证与反馈

1. 重新读取 config.json 确认字段已更新
2. 如条件允许，触发一次"服务自动启动"子技能验证路径可用
3. 向用户反馈：发现的目录、更新了哪些配置、发现的工作流、验证结果

## 更新后

返回主技能 [../model-invoker.md](../model-invoker.md) 继续执行；后续自动启动将直接使用新配置。
