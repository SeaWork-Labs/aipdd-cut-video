---
skill_id: text_to_speech
name: Text to Speech（文案转音频）
displayName: 文案转音频（口播音频制作）
version: 1.0.0
description: 视频剪辑AI助手（AIPDD）音频技能包·文案转音频子技能：基于 model-invoker 底座，用语音合成（AIPDD 优先，其次 NewAPI IndexTTS 音色克隆）将口播文字稿（可来自 douyin-copywriter 提取、copywrite-rewrite 改写或用户直接提供）合成为口播音频，支持参考人声音频克隆。为对口型配音、数字人口播等视频技能提供音频素材。所有模型调用统一走 model-invoker，禁止自建模型配置。触发场景：文案转音频、文字转语音、口播音频、TTS、语音合成、生成口播音频、文字配音、声音克隆。
---

# Text to Speech（文案转音频）

音频技能包的**文案转音频子技能**：输入口播文字稿 + 可选参考人声音频，经 [model-invoker](../../model-invoker/model-invoker.md) 语音合成通道（**AIPDD 优先，模型 `ap-indextts-2`**，不可用时降级 NewAPI IndexTTS 音色克隆）生成口播音频（HTTPS URL）。文字稿可来自 [douyin-copywriter](../../copywriting/douyin-copywriter/douyin-copywriter.md) 提取或 [copywrite-rewrite](../../copywriting/copywrite-rewrite/copywrite-rewrite.md) 改写；生成的音频供 [对口型配音](../../video/digital-human/lip-sync/lip-sync.md)、[数字人口播生成](../../video/digital-human/avatar-video/avatar-video.md) 等视频技能使用。

## 输入

| 素材 | 形式 |
|---|---|
| 口播文字稿 | 文本（直接提供，或先用 [douyin-copywriter](../../copywriting/douyin-copywriter/douyin-copywriter.md) 提取 / [copywrite-rewrite](../../copywriting/copywrite-rewrite/copywrite-rewrite.md) 改写） |
| 参考人声音频 | HTTPS URL（声音克隆；**AIPDD 网关实测必填**，无参考音频时走 NewAPI/edge-tts 备选链路） |

## 制作卡：付费合成前必须确认

合成（TTS 调用）是付费操作；规划、脚本准备与方案确认不收费。**每次付费合成前，先向用户展示制作卡并取得明确批准，批准一次即可，不重复确认**：

- 准确的已批准文案（或已批准片段、版本数；每个版本都是独立付费请求）
- 模型名（或候选区间）、参考人声音频 URL（如有）
- 语言、格式、语速/音量等已设置的参数
- 预计的付费请求数量

**任何变化都产生新制作卡，需要重新批准**：文案、片段、版本数量、参考音频、模型、语言或其他控制项变更后，不得沿用旧批准直接合成。

- 不自行添加额外钩子、备选演绎或 A/B 版本；用户要求的每个版本都是独立付费请求，其准确文本和数量必须出现在制作卡中。
- 较长文案只在自然句子或小节边界处分段（单次合成的 `--input` 不超过平台限制），分段合成属于同一批准内的执行拆分，不算新版本。
- 合成参数（语速/音量等）默认中性值，用户或交付目的地另有要求时再调整。

## 流程

基于参考人声音频 + 口播文字稿生成口播音频（声音克隆 TTS）：

```bash
node model-invoker/scripts/invoke.js --platform aipdd --type audio \
  --input "口播文字稿全文" \
  --model "ap-indextts-2" \
  --audio-url "https://example.com/参考人声音频.wav"
```

- AIPDD 语音合成模型为 `ap-indextts-2`（音色克隆：`--input` 文本 + `--audio-url` 参考人声均为网关必填）；无参考人声音频或 AIPDD 不可用时，改用 `--platform newapi`（IndexTTS 音色克隆，模型名以 NewAPI 平台 `/v1/models` 或用户确认为准），或经用户同意后用本地 edge-tts 免费合成；具体模型名以 AIPDD `GET /v1/models` 为准。

- 命令以**整个技能包根目录**（视频剪辑AI助手根 SKILL.md 所在目录，即本目录上三级）为工作目录执行。
- 文字稿较长时，先从用户提供的文件读取全文，再填入 `--input`。
- 结果 JSON 中的 `url` 字段即口播音频地址，可直接作为对口型配音等下游技能的输入。

## 任务恢复与防重复付费

- 记录返回的任务标识（如 taskId/url）；`invoke.js` 会内置轮询该任务直到终态并返回 `url`，任务排队或运行中都不是再次提交的理由。
- 任务标识丢失时，按时间窗口、输入内容等事实匹配候选任务，不因无法匹配而重复创建新合成请求。
- 只有传输或任务创建导致原始结果确实未知时，才可重放同一请求（参数必须逐字段完全一致）；任何字段变化都属于新的付费执行，需要新制作卡与批准。
- 已知任务、轮询缓慢、授权问题或终态失败，都不允许自动创建替代请求。
- 上游报错保留原始错误信息，不自动换模型重试，不虚构扣费或退款结果。

## 输出

- 口播音频 URL（`--type audio` 结果）。
- 向用户报告：状态、使用的模型/后端、结果 URL；返回实际时长时与目标时长对比并报告偏差。
- 交付物仅为音频：不包括视频、字幕、数字人、口型同步或发布；完整视频需求转交对应视频技能。

## 注意事项

- 音频参考必须为 HTTPS URL。
- 音频合成是异步任务：`invoke.js` 自动轮询等待完成（进程未退出前不要另起请求），完成前不声称成功。
- 降级 NewAPI 通道时，模型名以用户 NewAPI 平台实际提供的模型名为准（如与默认不同，使用用户确认的实际模型名）。
- 用户指定模型时必须用指定模型；未指定时先询问用户，不静默选择收费模型。
- 上游报错保留原始错误信息，不自动换模型重试；任务失败只报告实际返回的错误事实。
