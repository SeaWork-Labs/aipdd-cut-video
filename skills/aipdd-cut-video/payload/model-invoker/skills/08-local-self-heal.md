---
name: local-self-heal
displayName: 本地服务自愈修复
description: 本地 AI 服务调用失败时自动排查与修复：收集证据、分类诊断、按优先级尝试修复、验证成功后升级技能包沉淀经验。当 ComfyUI/Ollama 调用报错、服务异常、请求失败、跑不通、长时间无响应时使用本技能。触发词：自愈、报错、调用失败、跑不通、异常、无响应、服务异常、排查修复。
---

# 自愈与技能升级

## 触发条件

任何 ComfyUI/Ollama 调用失败、报错、异常、长时间无响应时触发。**先自愈，自愈不了才求助用户。**

## 自愈流程

1. **收集证据**：错误消息、HTTP 状态码、启动日志末尾（config.json 的 `log_file`）、任务历史（`/history/<id>` 的 `status.messages`）
2. **分类诊断**：按下方"故障排查表"匹配错误类别；无匹配时按"通用排查"处理
3. **尝试修复**：按表中顺序执行修复动作；**每步修复后重跑原请求验证**
4. **验证成功**：重跑原请求成功 → 进入"技能升级"
5. **验证失败**：尝试表中下一个方案；全部失败才向用户反馈（附证据、已尝试方案、手动建议）

### 通用排查（无匹配类别时）

1. 对照 [../reference.md](../reference.md) 校验请求格式（端点、参数、节点名）
2. 用 `object_info` 核对节点/模型是否存在
3. 查看服务日志尾部（config 的 `log_file`）找根因
4. 以上无效时反馈用户

## 故障排查表

| 错误类别 | 症状 | 自愈动作（按顺序） |
|---|---|---|
| 连接失败 | curl 超时/拒绝连接 | 1. 自动启动服务（[05-local-service-autostart](05-local-service-autostart.md)）→ 2. 重试 → 3. 查端口占用与日志 |
| 参数错误 | HTTP 400，节点/输入名错误 | 1. 用 object_info 校验 class_type 与输入名 → 2. 修正后重试 |
| 端点错误 | HTTP 404 | 对照 [../reference.md](../reference.md) 校验端点路径 → 修正重试 |
| 模型不存在 | Ollama 报 model not found | 列 /api/tags 选实际模型名重试 |
| checkpoint 不存在 | ComfyUI 执行报错 | 列 object_info/CheckpointLoaderSimple 修正 ckpt_name |
| 显存不足 | CUDA out of memory | 1. 降分辨率/steps/batch_size 后重试 → 2. 查 /system_stats 显存占用 → 3. 建议关闭其他显存占用程序 |
| 队列卡死 | 任务长时间无进展 | 1. POST /interrupt 中断 → 2. POST /queue 清空（clear:true）→ 3. 重新提交 |
| 节点/插件缺失 | class_type not found | 1. object_info 确认缺失 → 2. 换标准模板或提示安装插件 |
| 配置路径错误 | 启动即失败，日志报路径错误 | 1. [04-local-service-discovery](04-local-service-discovery.md) 重新发现 → 2. 更新 config.json → 3. 重启服务 |
| Python 环境问题 | 启动即退出 | 1. 试 python3 → 2. 试 venv（source venv/bin/activate）→ 3. 更新 config.command |

## 安全边界

- **禁止**执行删除类命令（rm、删除模型/文件），一律先征询用户
- 重启服务（kill 进程）仅在前述方案无效且用户同意时执行
- 自动启动服务、中断任务、清空队列属于安全动作，可直接执行

## 技能升级（沉淀经验）

修复验证成功后，把本次经验写回技能包（这是本技能的最终目标）：

1. **更新知识库**：把"现象 → 根因 → 方案（已验证）→ 适用边界"追加或更新到 [../reference.md](../reference.md) 的"常见故障排查"表；已有同类行则合并更新，不重复
2. **更新配置**：若需要新配置项（默认参数、启动参数调整等），同步更新 [../config.json](../config.json)
3. **更新主技能**：若错误处理表缺少该现象，同步补一行到 [../model-invoker.md](../model-invoker.md) 错误处理表
4. **告知用户**：说明本次自愈过程（什么错、怎么修、验证结果、升级了什么），保持透明

## 升级记录格式

写入 [../reference.md](../reference.md) 的格式：

| 现象 | 根因 | 方案（已验证） | 适用边界 |

一行一条；边界指该方案适用/不适用的情况（如"仅限单 GPU 环境"）。

## 更新后

返回主技能 [../model-invoker.md](../model-invoker.md) 继续执行。
