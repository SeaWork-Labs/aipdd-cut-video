#!/usr/bin/env python3
"""Free TTS router for Hyperframes Video Studio."""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request
import wave
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parents[1]
CACHE_DIR = BASE_DIR / ".cache"
AUDIO_DIR = CACHE_DIR / "audio"
LOCAL_NPM_BIN = CACHE_DIR / "npm" / "node_modules" / ".bin"
# 统一走 model-invoker（scripts/ -> knowledge-video -> video -> 包根）
INVOKE_JS = Path(__file__).resolve().parents[3] / "model-invoker" / "scripts" / "invoke.js"
DEFAULT_TTS_MODEL = os.environ.get("JY_TTS_MODEL", "ap-indextts-2")
_CJK_RE = re.compile(r"[\u4e00-\u9fff\u3040-\u30ff\uc7a0-\uc7ff]")


def _print(payload: dict) -> None:
    print(json.dumps(payload, indent=2, sort_keys=True))


def _read_json(path: Path) -> dict:
    with path.expanduser().open("r", encoding="utf-8") as handle:
        return json.load(handle)


def _wav_duration(path: Path) -> float | None:
    try:
        with wave.open(str(path), "rb") as handle:
            frames = handle.getnframes()
            rate = handle.getframerate()
            return frames / float(rate)
    except Exception:
        return None


def _probe_duration(path: Path) -> float | None:
    ffprobe = _which("ffprobe")
    if not ffprobe:
        return _wav_duration(path)
    command = [
        ffprobe,
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(path),
    ]
    try:
        output = subprocess.check_output(command, text=True).strip()
        return float(output)
    except Exception:
        return _wav_duration(path)


def _split_mixed_text(text: str, max_len: int) -> list[str]:
    """Split narration into readable chunks; CJK is split by punctuation/length."""
    sentences = [s.strip() for s in re.split(r"(?<=[。！？；?!;.])|\n+", text) if s.strip()]
    if not sentences:
        sentences = [text.strip()]
    chunks: list[str] = []
    for sentence in sentences:
        while len(sentence) > max_len:
            cut = -1
            for mark in ("，", "、", ",", " "):
                pos = sentence.rfind(mark, 0, max_len + 1)
                if pos > 0:
                    cut = pos
                    break
            cut = cut if cut > 0 else max_len
            chunks.append(sentence[:cut].strip(" ，,"))
            sentence = sentence[cut:].strip(" ，,")
        if sentence:
            chunks.append(sentence)
    return [c for c in chunks if c]


def _subtitle_chunks(text: str, duration: float) -> list[dict]:
    if _CJK_RE.search(text):
        chunks = _split_mixed_text(text, max_len=18)
    else:
        words = text.split()
        if not words:
            return []
        chunks = [" ".join(words[i : i + 7]) for i in range(0, len(words), 7)]
    if not chunks:
        return []
    step = duration / len(chunks)
    subtitles = []
    for index, chunk in enumerate(chunks):
        start = round(index * step, 3)
        end = round(min(duration, (index + 1) * step), 3)
        subtitles.append({"start": start, "end": end, "text": chunk})
    return subtitles


def _estimated_duration(text: str) -> float:
    # 中英混排：汉字按 ~4.5 字/秒，纯外语文本按空格分词 ~2.6 词/秒
    cjk = len(_CJK_RE.findall(text))
    if cjk:
        return max(1.5, round(cjk / 4.5, 3))
    words = max(1, len(text.split()))
    return max(1.5, round(words / 2.6, 3))


def _piper_available() -> str | None:
    return _which("piper") or _which("piper-tts")


def _which(name: str) -> str | None:
    candidates = []
    if sys.platform == "win32":
        candidates.append(LOCAL_NPM_BIN / f"{name}.cmd")
    candidates.extend(
        [
            LOCAL_NPM_BIN / name,
            BASE_DIR / ".venv" / ("Scripts" if sys.platform == "win32" else "bin") / name,
            Path(sys.executable).with_name(name),
        ]
    )
    for candidate in candidates:
        if candidate.exists():
            return str(candidate)
    return shutil.which(name)


def _python_module_available(name: str) -> bool:
    try:
        __import__(name)
        return True
    except Exception:
        return False


def _edge_available() -> bool:
    return _which("edge-tts") is not None or _python_module_available("edge_tts")


def _run_piper(text: str, output: Path, voice: str | None, piper_bin: str) -> dict:
    if output.suffix.lower() != ".wav":
        output = output.with_suffix(".wav")
    model = voice
    if not model:
        return {
            "status": "dependency_missing",
            "message": "Piper is installed, but a Piper model path is required as voice for fully local TTS.",
            "provider": "piper",
        }

    command = [piper_bin, "--model", model, "--output_file", str(output)]
    try:
        subprocess.run(command, input=text, text=True, check=True, capture_output=True)
    except subprocess.CalledProcessError as exc:
        return {
            "status": "tts_failed",
            "provider": "piper",
            "message": "Piper failed to generate audio.",
            "stderr": exc.stderr[-2000:],
        }

    duration = _probe_duration(output) or _estimated_duration(text)
    return {
        "status": "ok",
        "provider": "piper",
        "audio_path": str(output.resolve()),
        "duration_seconds": round(duration, 3),
        "subtitles": _subtitle_chunks(text, duration),
    }


async def _run_edge_tts(text: str, output: Path, voice: str | None) -> dict:
    selected_voice = voice or "en-US-JennyNeural"
    subtitle_path = output.with_suffix(".srt")
    cli = _which("edge-tts")
    if cli:
        command = [
            cli,
            "--voice",
            selected_voice,
            "--text",
            text,
            "--write-media",
            str(output),
            "--write-subtitles",
            str(subtitle_path),
        ]
        try:
            subprocess.run(command, check=True, capture_output=True, text=True)
        except subprocess.CalledProcessError as exc:
            return {
                "status": "tts_failed",
                "provider": "edge-tts",
                "message": "edge-tts failed to generate audio.",
                "stderr": exc.stderr[-2000:],
            }
    else:
        try:
            import edge_tts  # type: ignore
        except Exception:
            return {
                "status": "dependency_missing",
                "provider": "edge-tts",
                "message": "edge-tts is not installed. Install with: python3 -m pip install --user edge-tts",
            }

        communicate = edge_tts.Communicate(text, selected_voice)
        try:
            await communicate.save(str(output))
        except Exception as exc:
            return {"status": "tts_failed", "provider": "edge-tts", "message": str(exc)}
        subtitle_path.write_text("", encoding="utf-8")

    duration = _probe_duration(output) or _estimated_duration(text)
    return {
        "status": "ok",
        "provider": "edge-tts",
        "audio_path": str(output.resolve()),
        "duration_seconds": round(duration, 3),
        "subtitle_path": str(subtitle_path.resolve()),
        "subtitles": _subtitle_chunks(text, duration),
    }


def _edge_output_path(output: Path) -> Path:
    if output.suffix.lower() in ("", ".wav"):
        return output.with_suffix(".mp3")
    return output


def _edge_missing() -> dict:
    if not _edge_available():
        return {
            "status": "dependency_missing",
            "provider": "edge-tts",
            "message": "edge-tts is not installed. Install with: python3 -m pip install --user edge-tts. If pip is externally managed, use a virtualenv.",
            "install_hints": [
                "python3 -m venv .cache/venv",
                ".cache/venv/bin/python -m pip install edge-tts",
                "python3 -m pip install --user edge-tts"
            ],
        }
    return {"status": "ok"}


def _invoker_missing(provider: str) -> dict:
    return {
        "status": "dependency_missing",
        "provider": provider,
        "message": (
            "model-invoker is unavailable: " + str(INVOKE_JS) + ". "
            "Configure it via model-invoker/scripts/configure.js, or use provider piper/edge-tts for free local TTS."
        ),
    }


def _run_invoker_tts(platform: str, text: str, output: Path, model: str, audio_url: str | None) -> dict:
    """Synthesize speech through model-invoker (invoke.js handles auth, polling and errors)."""
    if not INVOKE_JS.exists():
        return _invoker_missing(platform)
    command = [
        "node",
        str(INVOKE_JS),
        "--platform",
        platform,
        "--type",
        "audio",
        "--model",
        model,
        "--input",
        text,
    ]
    if audio_url:
        command.extend(["--audio-url", str(audio_url)])
    try:
        proc = subprocess.run(command, capture_output=True, text=True, timeout=900)
    except FileNotFoundError:
        return {
            "status": "dependency_missing",
            "provider": platform,
            "message": "node runtime not found; model-invoker requires Node.js.",
        }
    except subprocess.TimeoutExpired:
        return {"status": "tts_failed", "provider": platform, "message": "model-invoker TTS timed out."}

    if proc.returncode != 0:
        detail = ""
        try:
            err = json.loads(proc.stderr.strip().splitlines()[-1])
            detail = str(err.get("message") or err.get("error") or "")
        except Exception:
            detail = (proc.stderr or proc.stdout or "").strip()[-400:]
        unconfigured = "missing base URL" in detail or "missing API key" in detail
        return {
            "status": "dependency_missing" if unconfigured else "tts_failed",
            "provider": platform,
            "message": detail or "model-invoker invocation failed.",
        }

    try:
        payload = json.loads(proc.stdout.strip().splitlines()[-1])
    except Exception:
        return {"status": "tts_failed", "provider": platform, "message": "model-invoker returned unparsable output."}
    data_node = payload.get("data") if isinstance(payload.get("data"), dict) else {}
    url = payload.get("url") or data_node.get("url") or data_node.get("audio_url")
    if not url:
        return {
            "status": "tts_failed",
            "provider": platform,
            "message": "model-invoker returned no audio URL.",
            "response": payload,
        }
    try:
        with urllib.request.urlopen(url, timeout=180) as response:
            output.write_bytes(response.read())
    except Exception as exc:
        return {"status": "tts_failed", "provider": platform, "message": f"Failed to download audio: {exc}"}
    if output.stat().st_size == 0:
        return {"status": "tts_failed", "provider": platform, "message": "Downloaded audio file is empty."}
    duration = _probe_duration(output) or _estimated_duration(text)
    return {
        "status": "ok",
        "provider": platform,
        "audio_path": str(output.resolve()),
        "duration_seconds": round(duration, 3),
        "subtitles": _subtitle_chunks(text, duration),
    }


def synthesize(request: dict) -> dict:
    text = str(request.get("text", "")).strip()
    if not text:
        return {"status": "invalid_request", "message": "Missing non-empty text."}

    provider = request.get("provider", "auto")
    voice = request.get("voice")
    output = Path(request.get("output") or AUDIO_DIR / "voice.mp3").expanduser()
    if not output.is_absolute():
        output = (BASE_DIR / output).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    cloud_providers = ("auto", "aipdd", "newapi", "indextts")
    last_failure: dict | None = None
    if provider in cloud_providers:
        model = str(request.get("model") or os.environ.get("JY_TTS_MODEL") or DEFAULT_TTS_MODEL)
        explicit = provider in ("aipdd", "newapi", "indextts")
        # AIPDD 语音合成端点实测必填参考人声（audio 字段）：auto 无 audio_url 时只试 newapi 路由
        if provider == "auto":
            platforms = ["aipdd", "newapi"] if request.get("audio_url") else ["newapi"]
        else:
            platforms = ["newapi"] if provider == "indextts" else [provider]
        for platform in platforms:
            result = _run_invoker_tts(platform, text, output, model, request.get("audio_url"))
            if result["status"] == "ok":
                if voice:
                    result["requested_voice"] = voice
                return result
            last_failure = result
            if explicit:
                return result
            # auto: 云端失败（含未配置）时降级本地免费通道

    if provider in ("auto", "piper"):
        piper_bin = _piper_available()
        if piper_bin:
            result = _run_piper(text, output, voice, piper_bin)
            if result["status"] == "ok" or provider == "piper":
                return result

    if provider in ("auto", "edge-tts"):
        missing = _edge_missing()
        if missing["status"] != "ok":
            if provider == "edge-tts":
                return missing
            # auto: 本地通道也不可用，继续落到末尾兜底（携带云端失败详情）
        else:
            edge_output = _edge_output_path(output)
            return asyncio.run(_run_edge_tts(text, edge_output, voice))

    if last_failure and last_failure.get("status") == "tts_failed":
        return last_failure
    return {
        "status": "dependency_missing",
        "message": "No TTS provider is available. Configure model-invoker (node model-invoker/scripts/configure.js), install Piper for fully local TTS, or install edge-tts for free keyless TTS.",
        "providers_checked": ["aipdd", "newapi", "piper", "edge-tts"],
        "last_cloud_failure": last_failure,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate narration and subtitle timing.")
    parser.add_argument("--input-json", required=True)
    args = parser.parse_args()

    result = synthesize(_read_json(Path(args.input_json)))
    _print(result)
    return 0 if result.get("status") == "ok" else 2


if __name__ == "__main__":
    sys.exit(main())
