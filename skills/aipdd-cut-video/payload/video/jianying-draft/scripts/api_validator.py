from __future__ import annotations

import argparse
import importlib.util
import json
import os
import shutil
import subprocess
import sys
from typing import Any


def command_ok(command: list[str]) -> bool:
    try:
        return subprocess.run(command, capture_output=True, timeout=8, check=False).returncode == 0
    except Exception:
        return False


def module_ok(name: str) -> bool:
    return importlib.util.find_spec(name) is not None


def main() -> int:
    parser = argparse.ArgumentParser(description="Check JianYing Skill runtime")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--write-test", action="store_true", help="Create a small text-only draft")
    args = parser.parse_args()

    checks: dict[str, Any] = {
        "python": sys.version.split()[0],
        "python_supported": sys.version_info >= (3, 10),
        "ffprobe": command_ok(["ffprobe", "-version"]),
        "ffmpeg": command_ok(["ffmpeg", "-version"]),
        "pymediainfo": module_ok("pymediainfo"),
        "edge_tts": module_ok("edge_tts"),
        "requests": module_ok("requests"),
        "node": command_ok(["node", "--version"]),
        "write_test": None,
    }
    errors: list[str] = []
    if not checks["python_supported"]:
        errors.append("Python 3.10+ is required")
    if not checks["pymediainfo"]:
        errors.append("pymediainfo is not installed")
    # 字幕/音频能力强依赖 ffmpeg/ffprobe，缺失必须计入失败（不再只当 informational）
    if not checks["ffmpeg"]:
        errors.append("ffmpeg is not installed or not in PATH")
    if not checks["ffprobe"]:
        errors.append("ffprobe is not installed or not in PATH")

    try:
        current_dir = os.path.dirname(os.path.abspath(__file__))
        if current_dir not in sys.path:
            sys.path.insert(0, current_dir)
        from jy_wrapper import JyProject
        checks["jy_wrapper_import"] = True
        if args.write_test:
            project = JyProject("JY_Skill_Write_Test", overwrite=True)
            project.add_text_simple("JianYing Skill diagnostic", "0s", "1s")
            project.save()
            checks["write_test"] = {"ok": True, "draft_path": project.draft_dir}
    except Exception as exc:
        checks["jy_wrapper_import"] = False
        errors.append(f"jy_wrapper: {exc}")
        if args.write_test:
            checks["write_test"] = {"ok": False, "error": str(exc)}

    result = {"ok": not errors, "errors": errors, "checks": checks}
    print(json.dumps(result, ensure_ascii=False, indent=2) if args.json else result)
    return 0 if result["ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
