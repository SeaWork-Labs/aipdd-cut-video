from __future__ import annotations

import argparse
import json
import os
import re
from pathlib import Path
from typing import Any


def parse_seconds(value: Any) -> float:
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        seconds = float(value)
    elif isinstance(value, str):
        raw = value.strip()
        if re.fullmatch(r"\d+(?:\.\d+)?", raw):
            seconds = float(raw)
        else:
            parts = raw.split(":")
            if len(parts) not in (2, 3):
                raise ValueError(f"invalid timestamp: {value!r}")
            try:
                nums = [float(p) for p in parts]
            except ValueError as exc:
                raise ValueError(f"invalid timestamp: {value!r}") from exc
            seconds = nums[0] * 60 + nums[1] if len(nums) == 2 else nums[0] * 3600 + nums[1] * 60 + nums[2]
    else:
        raise ValueError(f"invalid timestamp type: {type(value).__name__}")
    if seconds < 0:
        raise ValueError("timestamp cannot be negative")
    return seconds


def probe_duration(video_path: str | None) -> float | None:
    if not video_path:
        return None
    try:
        import subprocess
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", video_path],
            capture_output=True,
            text=True,
            timeout=20,
            check=False,
        )
        if result.returncode == 0 and result.stdout.strip():
            return float(result.stdout.strip())
    except Exception:
        return None
    return None


def validate_storyboard(data: Any, video_duration: float | None = None) -> dict[str, Any]:
    errors: list[str] = []
    warnings: list[str] = []
    normalized: list[dict[str, Any]] = []
    if not isinstance(data, list) or not data:
        return {"ok": False, "errors": ["storyboard must be a non-empty JSON array"], "warnings": [], "scenes": []}

    seen_ranges: dict[tuple[float, float], int] = {}
    final_duration = 0.0
    for index, raw in enumerate(data):
        label = f"scene[{index}]"
        if not isinstance(raw, dict):
            errors.append(f"{label}: must be an object")
            continue
        try:
            start = parse_seconds(raw.get("start"))
        except Exception as exc:
            errors.append(f"{label}.start: {exc}")
            continue
        try:
            duration = float(raw.get("duration"))
            if duration <= 0:
                raise ValueError("must be greater than 0")
        except Exception as exc:
            errors.append(f"{label}.duration: {exc}")
            continue
        text = str(raw.get("text", "")).strip()
        mode = str(raw.get("mode") or ("narration" if text else "original")).strip().lower()
        if mode not in {"narration", "original"}:
            errors.append(f"{label}.mode: expected 'narration' or 'original'")
        if mode == "original" and text:
            warnings.append(f"{label}: original mode should have empty text; text will be ignored")
        if mode == "narration" and not text:
            warnings.append(f"{label}: narration mode has empty text")
        if duration < 0.5:
            warnings.append(f"{label}: clip is shorter than 0.5s")
        if duration > 15:
            warnings.append(f"{label}: clip is longer than 15s")
        if text and len(text) / max(duration, 0.1) > 8:
            warnings.append(f"{label}: narration may be too dense for the planned duration")
        if video_duration is not None and start + duration > video_duration + 0.05:
            errors.append(f"{label}: source range ends at {start + duration:.3f}s, beyond video duration {video_duration:.3f}s")
        key = (round(start, 3), round(duration, 3))
        seen_ranges[key] = seen_ranges.get(key, 0) + 1
        normalized.append({
            "start": start,
            "duration": duration,
            "text": text,
            "mode": mode,
            "note": str(raw.get("note", "")).strip(),
        })
        final_duration += duration

    for (start, duration), count in seen_ranges.items():
        if count > 1:
            warnings.append(f"source range {start:.3f}s + {duration:.3f}s is repeated {count} times")
    return {"ok": not errors, "errors": errors, "warnings": warnings, "scenes": normalized, "timeline_duration": final_duration}


def load_and_validate(path: str, video_path: str | None = None) -> dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return validate_storyboard(data, probe_duration(video_path))


def main() -> int:
    parser = argparse.ArgumentParser(description="Validate JianYing commentary storyboard JSON")
    parser.add_argument("storyboard")
    parser.add_argument("--video")
    parser.add_argument("--normalized-output")
    args = parser.parse_args()
    if not os.path.isfile(args.storyboard):
        print(json.dumps({"ok": False, "errors": [f"storyboard not found: {args.storyboard}"]}, ensure_ascii=False))
        return 2
    if args.video and not os.path.isfile(args.video):
        print(json.dumps({"ok": False, "errors": [f"video not found: {args.video}"]}, ensure_ascii=False))
        return 2
    try:
        result = load_and_validate(args.storyboard, args.video)
    except Exception as exc:
        print(json.dumps({"ok": False, "errors": [str(exc)]}, ensure_ascii=False))
        return 2
    if args.normalized_output and result["ok"]:
        Path(args.normalized_output).write_text(json.dumps(result["scenes"], ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
