import fs from "node:fs/promises";
import path from "node:path";
import { readFileSync } from "node:fs";

const args = parseArgs(process.argv.slice(2));
const type = args.type;
const platform = args.platform || "newapi";
const TYPES = ["image", "video", "audio", "chat", "edit", "embeddings", "systemone", "transcribe"];
if (!TYPES.includes(type)) fail("type must be one of: " + TYPES.join(", "));
if (!["newapi", "aipdd"].includes(platform)) fail("platform must be newapi or aipdd");
const AIPDD_ONLY_TYPES = ["systemone", "transcribe"]; // 这两个端点为 AIPDD 私有；embeddings 是 OpenAI 兼容标准端点，允许降级 newapi
if (AIPDD_ONLY_TYPES.includes(type) && platform !== "aipdd") fail(`--type ${type} 仅支持 --platform aipdd`);

const config = await loadConfig();
const plat = config[platform] || {};
let baseUrl = String(plat.baseUrl || "").replace(/\/$/, "");
if (!baseUrl) {
  const envKey = platform === "newapi" ? "NEWAPI_BASE_URL" : "AIPDD_BASE_URL";
  baseUrl = process.env[envKey] || "";
}
if (!baseUrl) fail(`missing base URL for platform: ${platform}`);
if (!/\/v\d+$/.test(baseUrl)) baseUrl = baseUrl + "/v1";
const apiKey = plat.apiKey || (platform === "newapi" ? process.env.NEWAPI_API_KEY : process.env.AIPDD_API_KEY) || "";
if (!apiKey) fail(`missing API key for platform: ${platform}`);

const REQUEST_TIMEOUT_SEC = (() => { const n = Number(args.request_timeout); return Number.isFinite(n) && n > 0 ? n : 120; })();
const seedance = type === "video" && isSeedance(args);
if (seedance) baseUrl = baseUrl.replace(/\/v\d+$/, "");
const body = buildBody(type, args, platform);
const endpoint = seedance ? "/api/v3/contents/generations/tasks" : endpointFor(type);
const initial = await request(baseUrl + endpoint, apiKey, body);
// --poll-seconds / --timeout-seconds 命令行优先，其次 config 节点，最后默认值
const pollSec = Number(args.poll_seconds ?? plat.pollSeconds ?? (platform === "aipdd" ? 5 : 10));
const timeoutSec = Number(args.timeout_seconds ?? plat.timeoutSeconds ?? 900);
const result = await waitForResult(initial, type, baseUrl, apiKey, Number.isFinite(pollSec) && pollSec > 0 ? pollSec : 10, Number.isFinite(timeoutSec) && timeoutSec > 0 ? timeoutSec : 900, seedance);
console.log(JSON.stringify(result));

function parseArgs(values) {
  const output = {};
  for (let index = 0; index < values.length; index += 1) {
    const value = values[index];
    if (!value.startsWith("--")) continue;
    const key = value.slice(2).replaceAll("-", "_");
    output[key] = values[index + 1]?.startsWith("--") ? true : values[index + 1] ?? true;
    if (output[key] !== true) index += 1;
  }
  return output;
}

async function loadConfig() {
  const configPath = defaultConfigPath("model-invoker");
  let raw;
  try {
    raw = await fs.readFile(configPath, "utf8");
  } catch {
    return {}; // 文件不存在属正常（可用环境变量兼底）
  }
  try { return JSON.parse(raw); }
  catch (error) { fail("config.json 解析失败（请检查是否含注释/尾逗号等非法 JSON）：" + error.message); }
}

function defaultConfigPath(skillName) {
  const stateDir = process.env.OPENCLAW_STATE_DIR || process.env.OPENCLAW_HOME;
  return stateDir ? stateDir + "/skills/" + skillName + "/config.json" : new URL("../config.json", import.meta.url);
}

function buildBody(kind, input, platform = "newapi") {
  // 将“裸 flag”传入的布尔 true 归一为 undefined（避免向网关发送 model:true/prompt:true 等脏数据）
  const clean = v => (v === true ? undefined : v);
  input = { ...input, model: clean(input.model), prompt: clean(input.prompt), input: clean(input.input), query: clean(input.query), text: clean(input.text), file: clean(input.file), audio: clean(input.audio), audio_url: clean(input.audio_url), image: clean(input.image) };
  // 统一必填校验（各 type 提前本地报错，不拿上游 400 当错误提示）
  if (["image", "video", "audio", "chat", "edit"].includes(kind) && !input.model) fail(`--type ${kind} 需要 --model`);
  if (kind === "chat" && !(input.input || input.prompt)) fail("--type chat 需要 --input 或 --prompt");
  if (["image", "video", "edit"].includes(kind) && !input.prompt) fail(`--type ${kind} 需要 --prompt`);
  if (kind === "audio" && !(input.input || input.prompt)) fail("--type audio 需要 --input（待合成文本）");
  // AIPDD /v1/audio/speech 实测必填 audio（参考人声 URL，IndexTTS 音色克隆）；无参考音频时走 NewAPI/本地通道
  if (kind === "audio" && platform === "aipdd" && !input.audio_url) fail("--platform aipdd --type audio 需要 --audio-url（参考人声音频 URL，网关实测必填）；无参考音频请改用 --platform newapi 或本地 edge-tts");
  if (kind === "edit" && !(input.image || input.images)) fail("--type edit 需要 --image 或 --images（参考图本地路径或 URL）");
  if (kind === "chat") return { model: input.model, messages: [{ role: "user", content: input.input || input.prompt || "" }] };
  if (kind === "embeddings") return buildEmbeddingsBody(input);
  if (kind === "systemone") return buildSystemOneBody(input);
  if (kind === "transcribe") return buildTranscribeBody(input);
  if (kind === "edit") return buildEditBody(input);
  if (kind === "video" && isSeedance(input)) return buildSeedanceBody(input);
  if (kind === "video" && isAgnesVideo(input)) return buildAgnesVideoBody(input);
  const body = { model: input.model, prompt: input.prompt, input: input.input };
  if (kind === "audio" && platform === "aipdd") body.audio = input.audio_url;
  if (input.image) body.image = input.image;
  if (input.variant) body.variant = input.variant;
  if (input.audio_url) body.audio_url = input.audio_url;
  if (input.video_url) body.video_url = input.video_url;
  if (input.size) body.size = input.size;
  if (input.duration_seconds) body.duration_seconds = Number(input.duration_seconds);
  else if (input.duration) body.durationSeconds = Number(input.duration);
  if (input.video_resolution) body.video_resolution = input.video_resolution;
  if (input.ratio) body.ratio = input.ratio;
  if (input.image_urls) body.image_urls = toArray(input.image_urls);
  if (input.audio_urls) body.audio_urls = toArray(input.audio_urls);
  if (input.first_frame) body.first_frame = input.first_frame;
  if (input.last_frame) body.last_frame = input.last_frame;
  if (input.seed !== undefined) body.seed = Number(input.seed);
  if (input.n !== undefined) body.n = Number(input.n);
  if (input.response_format) body.response_format = input.response_format;
  if (!body.model) delete body.model;
  if (!body.prompt) delete body.prompt;
  if (!body.input) delete body.input;
  return body;
}

function isSeedance(input) {
  return input.seedance === true || /seedance/i.test(String(input.model || ""));
}

function buildSeedanceBody(input) {
  const refs = [];
  if (input.video_url) refs.push({ type: "video_url", video_url: { url: input.video_url }, role: "reference_video" });
  if (input.audio_url) refs.push({ type: "audio_url", audio_url: { url: input.audio_url }, role: "reference_audio" });
  if (input.first_frame) refs.push({ type: "image_url", image_url: { url: input.first_frame }, role: "first_frame" });
  if (input.last_frame) refs.push({ type: "image_url", image_url: { url: input.last_frame }, role: "last_frame" });
  const body = { model: input.model, prompt: input.prompt };
  if (input.duration !== undefined && input.duration !== true) {
    const duration = String(input.duration).toLowerCase() === "auto" ? -1 : Number(input.duration);
    if (!Number.isNaN(duration)) body.duration = duration;
  } else if (input.duration === true) {
    fail("--duration 需要提供时长值（秒）或 'auto'");
  }
  if (input.ratio) body.ratio = input.ratio;
  if (input.resolution) body.resolution = input.resolution;
  if (input.generate_audio) body.generate_audio = true;
  if (input.watermark) body.watermark = true;
  if (input.output_format) body.output_format = input.output_format;
  if (input.seed !== undefined) body.seed = Number(input.seed);
  if (input.character_id) body.character_id = Number(input.character_id);
  if (input.omni_reference_task_type) body.omni_reference_task_type = input.omni_reference_task_type;
  if (input.images) body.images = toArray(input.images);
  if (input.content) {
    if (typeof input.content === "string") {
      try { body.content = JSON.parse(input.content); } catch {
        fail("JSON 格式错误: " + input.content);
      }
    } else {
      body.content = input.content;
    }
  }
  if (input.image) {
    if (refs.length) refs.unshift({ type: "image_url", image_url: { url: input.image }, role: "reference_image" });
    else body.image = input.image;
  }
  if (refs.length) body.content = refs;
  return body;
}

function isAgnesVideo(input) {
  return /^ap-agnes-video/i.test(String(input.model || ""));
}

function buildAgnesVideoBody(input) {
  const body = { model: input.model, prompt: input.prompt };
  if (input.mode) body.mode = input.mode;
  if (input.duration_seconds) body.duration_seconds = Number(input.duration_seconds);
  else if (input.duration) body.duration_seconds = Number(input.duration);
  if (input.video_resolution) body.video_resolution = input.video_resolution;
  if (input.ratio) body.ratio = input.ratio;
  if (input.aspect_ratio) body.aspect_ratio = input.aspect_ratio;
  if (input.first_frame) body.first_frame = input.first_frame;
  if (input.last_frame) body.last_frame = input.last_frame;
  if (input.images) body.images = toArray(input.images);
  else if (input.image) body.images = toArray(input.image);
  if (input.audios) body.audios = toArray(input.audios);
  else if (input.audio_url) body.audios = toArray(input.audio_url);
  if (input.videos) body.videos = toArray(input.videos);
  else if (input.video_url) body.videos = toArray(input.video_url);
  return body;
}

function buildEditBody(input) {
  const images = toArray(input.image || input.images || "");
  if (input.n !== undefined && Number(input.n) !== 1) fail("n 只能是 1");
  if (images.length && images.every(item => /^https?:\/\//i.test(item))) {
    const payload = {
      model: input.model,
      prompt: input.prompt,
      size: input.size,
      ratio: input.ratio,
      response_format: input.response_format
    };
    if (input.n !== undefined) payload.n = Number(input.n);
    payload.image = images.length === 1 ? images[0] : images;
    return { method: "json", payload };
  }
  const payload = new FormData();
  const fields = { model: input.model, prompt: input.prompt, size: input.size, ratio: input.ratio, response_format: input.response_format };
  for (const [key, value] of Object.entries(fields)) {
    if (value !== undefined) payload.append(key, value);
  }
  if (input.n !== undefined) payload.append("n", String(Number(input.n)));
  for (const path of images) {
    let data;
    try {
      data = readFileSync(path);
    } catch (error) {
      fail("文件不存在或不可读: " + path);
    }
    payload.append("image", new Blob([data]), path.split(/[\\/]/).pop());
  }
  return { method: "form", payload };
}

function toArray(value) {
  if (Array.isArray(value)) return value;
  if (typeof value === "string" && value.startsWith("[")) {
    try { return JSON.parse(value); } catch {
      fail("JSON 格式错误: " + value);
    }
  }
  return String(value).split(",").map(item => item.trim()).filter(Boolean);
}

function endpointFor(kind) {
  return { image: "/images/generations", edit: "/images/edits", video: "/videos", audio: "/audio/speech", chat: "/chat/completions", embeddings: "/embeddings", systemone: "/systemone", transcribe: "/audio/transcriptions" }[kind];
}

function buildEmbeddingsBody(input) {
  if (!input.model || input.model === true) fail("--type embeddings 需要 --model（以 GET /v1/models 为准）");
  const body = { model: input.model };
  const text = input.input ?? input.prompt ?? input.text;
  if (text === undefined || text === true) fail("向量模型需要 --input 提供文本（单条字符串或 JSON 数组）");
  body.input = normalizeEmbeddingInput(text);
  if (input.encoding_format) body.encoding_format = input.encoding_format;
  if (input.dimensions) body.dimensions = Number(input.dimensions);
  return body;
}

// 仅当确实形如 JSON 数组（[ 后紧跟引号或嵌套数组）时才解析，否则按普通字符串处理，避免 [开场]/[00:03 钩子] 等镜头描述被误判
function normalizeEmbeddingInput(text) {
  if (Array.isArray(text)) return text;
  const s = String(text);
  if (/^\s*\[\s*["[]/.test(s)) {
    try { return JSON.parse(s); } catch { fail("--input 形似 JSON 数组但解析失败（请传合法的 JSON 数组字符串）: " + s.slice(0, 120)); }
  }
  return s;
}

function buildSystemOneBody(input) {
  if (!input.model || input.model === true) fail("--type systemone 需要 --model（平台维护的决策模型名，以 GET /v1/models 为准）");
  const body = { model: input.model };
  const q = input.query ?? input.input ?? input.prompt;
  if (q === undefined || q === true) fail("决策模型需要 --query（或 --input）提供决策输入");
  body.query = String(q);
  if (input.context !== undefined && input.context !== true) body.context = String(input.context);
  return body;
}

function buildTranscribeBody(input) {
  if (!input.model || input.model === true) fail("--type transcribe 需要 --model（如 ap-funasr）");
  const filePath = input.file || input.audio;
  if (!filePath || filePath === true) fail("语音转写需要 --file 本地音频路径");
  if (/^https?:\/\//i.test(String(filePath))) fail("transcribe 仅接受本地音频文件；公网音频 URL（含说话人分离/情绪/字幕）请走 shared-tasks FunASR 流程（见 skills/03-cloud-funasr.md）");
  const payload = new FormData();
  payload.append("model", input.model);
  let data;
  try { data = readFileSync(filePath); } catch (error) { fail("音频文件不存在或不可读: " + filePath); }
  payload.append("file", new Blob([data]), String(filePath).split(/[\\/]/).pop());
  if (input.language) payload.append("language", input.language);
  if (input.response_format) payload.append("response_format", input.response_format);
  if (input.temperature) payload.append("temperature", String(input.temperature));
  return { method: "form", payload };
}

async function request(url, key, body) {
  const useForm = body?.method === "form";
  const payload = body?.method ? body.payload : body;
  // form 上传（如 64MB 图片/音频）弱网下预留更长超时
  const timeoutMs = (useForm ? Math.max(REQUEST_TIMEOUT_SEC, 300) : REQUEST_TIMEOUT_SEC) * 1000;
  let response;
  try {
    response = await fetch(url, {
      method: "POST",
      headers: {
        "authorization": "Bearer " + key,
        ...(useForm ? {} : { "content-type": "application/json" })
      },
      body: useForm ? payload : JSON.stringify(payload),
      signal: AbortSignal.timeout(timeoutMs)
    });
  } catch (e) { fail("network error: " + (e?.name || "Error") + ": " + (e?.message || String(e))); }
  const text = await response.text();
  let data;
  try { data = JSON.parse(text); } catch { data = { raw: text }; }
  if (!response.ok) { const msg = extractError(data, text); fail("HTTP error: " + response.status + (msg ? " | " + msg : "")); }
  return data;
}

async function waitForResult(initial, kind, baseUrl, key, pollSeconds, timeoutSeconds, seedance) {
  const SYNC_TYPES = ["chat", "embeddings", "systemone", "transcribe"];
  if (SYNC_TYPES.includes(kind)) return summarizeResult(kind, initial);
  const taskId = initial.id || initial.task_id || initial.data?.id || initial.data?.task_id;
  const immediateUrl = findUrl(initial);
  if (immediateUrl) return { success: true, status: "completed", type: kind, url: immediateUrl, data: initial };
  if (!taskId) return { success: true, status: "completed", type: kind, data: initial };
  const path = seedance
    ? "/api/v3/contents/generations/tasks/" + taskId
    : kind === "video" ? "/videos/" + taskId
    : kind === "audio" ? "/audio/speech/" + taskId
    : (kind === "image" || kind === "edit") ? "/images/generations/" + taskId
    : null;
  if (!path) return { success: true, status: "completed", type: kind, data: initial };
  const deadline = Date.now() + timeoutSeconds * 1000;
  while (Date.now() < deadline) {
    await new Promise(resolve => setTimeout(resolve, pollSeconds * 1000));
    let data;
    try {
      data = await get(baseUrl + path, key);
    } catch (e) {
      // 4xx 视为永久错误（鉴权/任务不存在）直接终止；网络抖动/超时/5xx 保留到下个轮询周期重试
      if (e.status && e.status >= 400 && e.status < 500) fail(String(e.message));
      continue;
    }
    const status = String(data.status || data.data?.status || "").toLowerCase();
    if (["failed", "error", "cancelled"].includes(status)) fail("task failed: " + (extractError(data) || status));
    const url = findUrl(data);
    if (url || ["succeeded", "completed"].includes(status)) return { success: true, status: status || "completed", type: kind, taskId, url, data };
  }
  fail("task timed out");
}

// 同步类型直接返回；embeddings 默认只回摘要（数量/维度/前 8 维预览），--output 时把全量向量落盘，避免巨量浮点数涌入上下文
function summarizeResult(kind, initial) {
  if (kind !== "embeddings") return { success: true, status: "completed", type: kind, data: initial };
  // 非 OpenAI 标准结构（无 data[]）时原样透传，不静默丢弃数据
  if (!Array.isArray(initial?.data)) return { success: true, status: "completed", type: kind, data: initial };
  const vectors = initial.data.map(d => Array.isArray(d?.embedding) ? d.embedding : null);
  if (!vectors.some(Boolean)) fail("无法解析 embeddings 返回结构（未找到 data[].embedding）");
  const first = vectors.find(Boolean);
  const summary = { success: true, status: "completed", type: "embeddings", model: initial?.model ?? null, count: vectors.filter(Boolean).length, dimensions: first ? first.length : null };
  if (initial?.usage) summary.usage = initial.usage;
  if (args.output === true) fail("--output 需要提供文件路径");
  if (args.output) {
    summary.file = String(args.output);
    return fs.mkdir(path.dirname(summary.file), { recursive: true })
      .then(() => fs.writeFile(summary.file, JSON.stringify({ model: summary.model, embeddings: vectors }), "utf8"))
      .then(() => summary)
      .catch(e => fail("写入 --output 失败: " + (e?.message || e)));
  }
  summary.embeddings_preview = vectors.map(v => v ? v.slice(0, 8) : null);
  return summary;
}

function extractError(data, text) {
  const m = data?.error?.message || data?.message || data?.msg || (data && data.raw ? String(data.raw) : "") || text || "";
  return String(m).replace(/\s+/g, " ").trim().slice(0, 300);
}

async function get(url, key) {
  let response;
  try {
    response = await fetch(url, { headers: { "authorization": "Bearer " + key }, signal: AbortSignal.timeout(REQUEST_TIMEOUT_SEC * 1000) });
  } catch (e) { throw new Error("network: " + (e?.name || "Error") + " " + (e?.message || String(e))); }
  const text = await response.text();
  let data;
  try { data = JSON.parse(text); } catch { data = { raw: text }; }
  if (!response.ok) { const msg = extractError(data, text); const err = new Error("HTTP error: " + response.status + (msg ? " | " + msg : "")); err.status = response.status; throw err; }
  return data;
}

function findUrl(value) {
  const candidates = [value.url, value.data?.url, value.data?.metadata?.url, value.data?.result?.url, value.data?.[0]?.url, value.output?.[0], value.metadata?.url, value.metadata?.urls?.[0], value.choices?.[0]?.message?.content];
  for (const item of candidates) {
    if (typeof item === "string" && item.startsWith("http")) return item;
  }
  return null;
}

function fail(message) { console.error(JSON.stringify({ success: false, error: message })); process.exit(1); }
