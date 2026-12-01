from __future__ import annotations

import argparse
import json
import os
import re
import sys
from datetime import datetime
from typing import Any

from storyboard_validator import load_and_validate


def _subtitle_chunks(text: str) -> list[str]:
    return [s.strip() for s in re.split(r"[，。！？；：,.!?]+", text) if s.strip()]


def _lazy_runtime():
    from utils.env_setup import setup_env
    setup_env()
    from jy_wrapper import JyProject, draft
    return JyProject, draft


def build_movie_commentary(
    video_path: str,
    storyboard_path: str,
    project_name: str,
    bgm_path: str | None = None,
    tts: bool = False,
    speaker: str = "zh_male_huoli",
    overwrite: bool = False,
) -> dict[str, Any]:
    validation = load_and_validate(storyboard_path, video_path)
    if not validation["ok"]:
        raise ValueError("Invalid storyboard: " + "; ".join(validation["errors"]))
    JyProject, draft = _lazy_runtime()
    project = JyProject(project_name, overwrite=overwrite)
    cursor_us = 0
    built: list[dict[str, Any]] = []

    for index, scene in enumerate(validation["scenes"]):
        source_start_us = int(scene["start"] * 1_000_000)
        planned_duration_us = int(scene["duration"] * 1_000_000)
        mode = scene["mode"]
        text = scene["text"] if mode == "narration" else ""
        effective_duration_us = planned_duration_us
        narration_duration_us = 0

        if text and tts:
            narration_end_us = project.add_narrated_subtitles(
                text,
                speaker=speaker,
                start_time=cursor_us,
                track_name="Subtitles",
            )
            narration_duration_us = max(0, narration_end_us - cursor_us)
            effective_duration_us = max(planned_duration_us, narration_duration_us)
        elif text:
            chunks = _subtitle_chunks(text)
            if chunks:
                chunk_duration = max(100_000, planned_duration_us // len(chunks))
                local_cursor = cursor_us
                for chunk in chunks:
                    remaining = cursor_us + planned_duration_us - local_cursor
                    if remaining <= 0:
                        break
                    project.add_text_simple(
                        chunk,
                        start_time=local_cursor,
                        duration=min(chunk_duration, remaining),
                        track_name="Subtitles",
                        clip_settings=draft.ClipSettings(transform_y=-0.8),
                    )
                    local_cursor += chunk_duration

        segment = project.add_media_safe(
            video_path,
            start_time=cursor_us,
            duration=effective_duration_us,
            track_name="MainVideo",
            source_start=source_start_us,
        )
        if segment is None:
            raise RuntimeError(f"Failed to add source clip for scene {index}")

        built.append({
            "index": index,
            "source_start": scene["start"],
            "planned_duration": scene["duration"],
            "timeline_start": cursor_us / 1_000_000,
            "timeline_duration": effective_duration_us / 1_000_000,
            "narration_duration": narration_duration_us / 1_000_000,
            "mode": mode,
        })
        cursor_us += effective_duration_us

    if bgm_path:
        if not os.path.isfile(bgm_path):
            raise FileNotFoundError(f"BGM not found: {bgm_path}")
        project.add_audio_safe(bgm_path, 0, cursor_us, "BGM")

    save_result = project.save()
    return {
        "ok": True,
        "project": project_name,
        "draft_root": project.root,
        "draft_path": project.draft_dir,
        "timeline_duration": cursor_us / 1_000_000,
        "tts": tts,
        "speaker": speaker if tts else None,
        "scenes": built,
        "warnings": validation["warnings"],
        "save_result": save_result,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build a JianYing narrated commentary draft")
    parser.add_argument("--video", required=True, help="Source video path")
    parser.add_argument("--json", required=True, help="Storyboard JSON path")
    parser.add_argument("--name", help="Draft name")
    parser.add_argument("--bgm", help="Optional local BGM path")
    parser.add_argument("--tts", action="store_true", help="Generate narration audio and aligned subtitles")
    parser.add_argument("--speaker", default="zh_male_huoli", help="TTS speaker ID")
    parser.add_argument("--overwrite", action="store_true", help="Allow replacement/repair of an existing draft")
    parser.add_argument("--dry-run", action="store_true", help="Validate and print the planned timeline without writing a draft")
    args = parser.parse_args()

    for label, path in (("video", args.video), ("storyboard", args.json)):
        if not os.path.isfile(path):
            print(json.dumps({"ok": False, "error": f"{label} not found: {path}"}, ensure_ascii=False))
            return 2
    validation = load_and_validate(args.json, args.video)
    if args.dry_run or not validation["ok"]:
        print(json.dumps(validation, ensure_ascii=False, indent=2))
        return 0 if validation["ok"] else 2

    project_name = args.name or f"Narrated_Edit_{datetime.now():%Y%m%d_%H%M%S}"
    try:
        result = build_movie_commentary(
            os.path.abspath(args.video),
            os.path.abspath(args.json),
            project_name,
            os.path.abspath(args.bgm) if args.bgm else None,
            args.tts,
            args.speaker,
            args.overwrite,
        )
    except Exception as exc:
        print(json.dumps({"ok": False, "error": str(exc)}, ensure_ascii=False, indent=2))
        return 1
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
