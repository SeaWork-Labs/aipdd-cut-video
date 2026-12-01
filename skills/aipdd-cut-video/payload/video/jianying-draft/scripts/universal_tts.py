"""
universal_tts.py — 配音统一走 model-invoker 底座（AIPDD 语音合成）。

历史版本会扫描本机剪映目录抓取 device_id/iid、逆向 wss://sami.bytedance.com 内部
端点、并允许用 JY_TTS_INSECURE_SSL 关闭 TLS 校验——这些都属于不安全通道，已下线：
  - 不再读取/抓取任何本机剪映凭证文件；
  - 不再逆向第三方内部端点；
  - 不再提供关闭证书校验的开关。

现在的后端：
  1. 首选 model-invoker（全包唯一模型底座）：
     node model-invoker/scripts/invoke.js --platform aipdd --type audio --model <TTS> --input <文本>
     拿到返回 JSON 的 url 后下载到本地文件；
  2. edge-tts 仅作用户明确选择时的免费备选。
"""

import asyncio
import json
import os
import shutil
import subprocess
import urllib.request
from pathlib import Path
from typing import Optional, Tuple

# model-invoker 客户端脚本（相对包根定位：.../video/jianying-draft/scripts/universal_tts.py → 上三级为根）
_ROOT = Path(__file__).resolve().parents[3]
INVOKE_JS = _ROOT / "model-invoker" / "scripts" / "invoke.js"

# AIPDD 语音合成默认模型；具体以 AIPDD GET /v1/models 为准，可用 JY_TTS_MODEL 覆盖
DEFAULT_TTS_MODEL = os.getenv("JY_TTS_MODEL", "ap-indextts-2")

# 供上层锁定/识别的后端标识
BACKEND_MODEL_INVOKER = "model-invoker"
BACKEND_EDGE = "edge"


def _download(url: str, output_file: str, timeout: int = 180) -> str:
    """把配音结果 URL 下载到本地文件（走默认证书校验，绝不关闭 TLS）。"""
    req = urllib.request.Request(url, headers={"User-Agent": "aipdd-cut-video/1.0"})
    with urllib.request.urlopen(req, timeout=timeout) as resp, open(output_file, "wb") as f:
        shutil.copyfileobj(resp, f)
    return output_file


async def _run_model_invoker_tts(
    text: str, output_file: str, model: str, audio_url: Optional[str] = None
) -> Tuple[bool, str]:
    node = shutil.which("node")
    if node is None:
        return False, "未找到 node，无法调用 model-invoker"
    if not INVOKE_JS.exists():
        return False, f"找不到 model-invoker 客户端脚本：{INVOKE_JS}"

    # AIPDD 语音合成端点实测必填参考人声 URL（audio 字段）；
    # 无参考音频时降级 NewAPI IndexTTS 云通道，避免拿必填错误白跑
    platform = "aipdd" if audio_url else "newapi"
    cmd = [
        node, str(INVOKE_JS),
        "--platform", platform,
        "--type", "audio",
        "--model", model,
        "--input", text,
    ]
    if audio_url:
        cmd += ["--audio-url", audio_url]

    def _call():
        return subprocess.run(cmd, capture_output=True, text=True, timeout=900)

    try:
        r = await asyncio.to_thread(_call)
    except subprocess.TimeoutExpired:
        return False, "model-invoker 调用超时（>900s）"
    except Exception as e:  # noqa: BLE001
        return False, f"model-invoker 调用异常：{e}"

    if r.returncode != 0:
        tail = (r.stderr or r.stdout or "").strip().splitlines()
        return False, "invoke.js 失败：" + (tail[-1] if tail else f"exit {r.returncode}")

    # invoke.js 末行输出单行 JSON
    try:
        out = json.loads((r.stdout or "").strip().splitlines()[-1])
    except Exception as e:  # noqa: BLE001
        return False, f"无法解析 invoke.js 输出：{e}"

    url = out.get("url") or (out.get("data") or {}).get("url")
    if not url:
        return False, f"配音结果缺少 url 字段：{json.dumps(out, ensure_ascii=False)[:200]}"

    try:
        await asyncio.to_thread(_download, url, output_file)
    except Exception as e:  # noqa: BLE001
        return False, f"下载配音音频失败：{e}"

    if not (os.path.exists(output_file) and os.path.getsize(output_file) > 0):
        return False, "下载得到空音频文件"
    return True, output_file


async def _run_edge_tts(text: str, output_file: str, voice: str = "zh-CN-YunxiNeural") -> Tuple[bool, str]:
    """edge-tts 免费备选（用户明确选择时）。"""
    try:
        import edge_tts

        actual_path = output_file
        if output_file.endswith(".ogg"):
            actual_path = output_file + ".mp3"
        communicate = edge_tts.Communicate(text, voice)
        await communicate.save(actual_path)
        return True, actual_path
    except Exception as e:  # noqa: BLE001
        return False, f"Edge-TTS Error: {e}"


async def generate_voice_with_meta(
    text: str,
    output_path: str,
    speaker: str = "zh_male_huoli",
    *,
    backend: Optional[str] = None,
    allow_fallback: bool = True,
    sami_retries: int = 2,
    model: Optional[str] = None,
    audio_url: Optional[str] = None,
) -> Tuple[Optional[str], Optional[str]]:
    """
    生成配音，返回 (audio_path, backend_used)。

    backend: None | "model-invoker" | "edge"（历史值 "sami" 归一为 model-invoker）。
    allow_fallback: 首选后端失败时是否降级到 edge-tts。
    sami_retries: model-invoker 的重试次数（沿用旧参数名，避免破坏调用方）。
    """
    force_edge = backend == BACKEND_EDGE
    locked_mi = backend in (BACKEND_MODEL_INVOKER, "sami", "aipdd", "indextts")
    tts_model = model or DEFAULT_TTS_MODEL

    # 主路径：model-invoker（AIPDD 语音合成）
    if not force_edge:
        retries = max(1, int(sami_retries))
        last_err = ""
        for i in range(retries):
            ok, res = await _run_model_invoker_tts(text, output_path, tts_model, audio_url)
            if ok:
                print(f"[+] model-invoker 配音成功（{tts_model}）：{res}", flush=True)
                return res, BACKEND_MODEL_INVOKER
            last_err = res
            print(f"[!] model-invoker 配音失败（{i + 1}/{retries}）：{last_err}", flush=True)
            if i + 1 < retries:
                await asyncio.sleep(0.5)
        if locked_mi or not allow_fallback:
            return None, None

    # 免费备选：edge-tts
    voice = "zh-CN-YunxiNeural" if "male" in speaker else "zh-CN-XiaoxiaoNeural"
    ok_edge, res_edge = await _run_edge_tts(text, output_path, voice)
    if ok_edge:
        print(f"[+] Edge-TTS（免费备选）成功：{res_edge}", flush=True)
        return res_edge, BACKEND_EDGE
    return None, None


async def generate_voice(
    text: str,
    output_path: str,
    speaker: str = "zh_male_huoli",
    *,
    backend: Optional[str] = None,
    allow_fallback: bool = True,
    sami_retries: int = 2,
    model: Optional[str] = None,
    audio_url: Optional[str] = None,
) -> Optional[str]:
    path, _backend_used = await generate_voice_with_meta(
        text,
        output_path,
        speaker,
        backend=backend,
        allow_fallback=allow_fallback,
        sami_retries=sami_retries,
        model=model,
        audio_url=audio_url,
    )
    return path


if __name__ == "__main__":
    # CLI：必须显式提供文本与输出文件，避免直接运行时误触发付费合成
    import argparse

    parser = argparse.ArgumentParser(description="TTS via model-invoker (AIPDD first, edge-tts fallback)")
    parser.add_argument("--text", required=True, help="待合成文本")
    parser.add_argument("--output", required=True, help="输出音频文件路径")
    parser.add_argument("--speaker", default="zh_male_huoli", help="兼容旧接口的音色名（model-invoker 通道不使用）")
    parser.add_argument("--backend", choices=["model-invoker", "edge"], default=None, help="指定后端，缺省自动选择")
    parser.add_argument("--model", default=None, help="覆盖 TTS 模型名（默认 JY_TTS_MODEL/ap-indextts-2）")
    parser.add_argument("--audio-url", default=None, help="参考人声音频 URL（声音克隆，可选）")
    a = parser.parse_args()
    result_path = asyncio.run(
        generate_voice(
            a.text,
            a.output,
            a.speaker,
            backend=a.backend,
            model=a.model,
            audio_url=a.audio_url,
        )
    )
    print(result_path)
    raise SystemExit(0 if result_path else 1)
