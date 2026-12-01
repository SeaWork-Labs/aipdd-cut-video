import fs from "node:fs/promises";
import path from "node:path";
import { fileURLToPath } from "node:url";

const text = await readStdin();
let input;
try { input = JSON.parse(text); } catch { fail("stdin must contain valid JSON"); }
const platform = input.platform || "newapi";
if (!["newapi", "aipdd"].includes(platform)) fail("platform must be newapi or aipdd");
if (!input.baseUrl || !input.apiKey) fail("baseUrl and apiKey are required");

const stateDir = process.env.OPENCLAW_STATE_DIR || process.env.OPENCLAW_HOME;
const target = process.env.NEWAPI_CONFIG || (stateDir ? path.join(stateDir, "skills", "model-invoker", "config.json") : path.resolve(path.dirname(fileURLToPath(import.meta.url)), "..", "config.json"));

// Read existing config, update only the target platform section
let config = {};
try { config = JSON.parse(await fs.readFile(target, "utf8")); } catch (error) {}
config[platform] = {
  baseUrl: String(input.baseUrl).replace(/\/$/, ""),
  apiKey: String(input.apiKey),
  pollSeconds: Number(input.pollSeconds || (platform === "aipdd" ? 5 : 10)),
  timeoutSeconds: Number(input.timeoutSeconds || 900)
};

await fs.mkdir(path.dirname(target), { recursive: true });
await fs.writeFile(target, `${JSON.stringify(config, null, 2)}\n`, { encoding: "utf8", mode: 0o600 });
// 收紧含密钥的配置文件的权限为 0600（owner 读写），已存在时也纠正；失败不阻断保存
try { await fs.chmod(target, 0o600); } catch {}
console.log(JSON.stringify({ success: true, configPath: target, platform, message: `configuration saved for ${platform}` }));

async function readStdin() { const chunks = []; for await (const chunk of process.stdin) chunks.push(chunk); return Buffer.concat(chunks).toString("utf8"); }
function fail(message) { console.error(JSON.stringify({ success: false, error: message })); process.exit(1); }
