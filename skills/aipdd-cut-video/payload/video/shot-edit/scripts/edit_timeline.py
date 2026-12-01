#!/usr/bin/env python3
"""aladin-drama-edit :: edit_timeline.py

把 aladin-drama-gen 产出的 _prompts.json (每 shot 时长/顺序) 编排成
可一键渲染的剪辑时间线 JSON。纯标准库，离线可用，不要求本机装 ffmpeg。

输入:
  --prompts  prompts.json (必需, 结构对齐 gen 工坊 _prompts.json)
  --subs     .srt/.ass 字幕文件 (可选, 占位路径即可)
  --audio    配音清单 JSON (可选)
  --music    BGM 路径 (可选)
  --out      输出目录

输出:
  <out>/edit_timeline.json
    {
      "project": ...,
      "resolution": "1080x1920",
      "ratio": "9:16",
      "total_duration": ...,
      "clips": [
        {
          "index": 1,
          "start": 0.0,
          "duration": 3.0,
          "source_placeholder": "assets/shot_01.mp4",
          "prompt": "...",
          "transition": {"type": "fade", "duration": 0.5},
          "subtitle_track": [...],
          "audio_track": [...],
          "bgm": null
        }, ...
      ]
    }
"""
import argparse
import json
import os
import sys


# 默认竖屏参数
DEFAULT_RESOLUTION = "1080x1920"
DEFAULT_RATIO = "9:16"
DEFAULT_TRANSITION = "fade"
DEFAULT_TRANSITION_DUR = 0.5


def load_prompts(path):
    """读取 prompts.json。允许文件缺失时给出明确错误。"""
    if not os.path.isfile(path):
        sys.stderr.write("[edit_timeline] ERROR: prompts 文件不存在: %s\n" % path)
        sys.exit(2)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_audio_map(path):
    """读取配音清单 JSON: {shot_id: {path, start, duration}} 或 list。"""
    if not path:
        return {}
    if not os.path.isfile(path):
        sys.stderr.write("[edit_timeline] WARN: audio 清单不存在, 跳过配音轨: %s\n" % path)
        return {}
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    if isinstance(data, list):
        # 列表形式: [{shot, path, start, duration}, ...]
        return {str(item.get("shot")): item for item in data}
    if isinstance(data, dict):
        return data
    return {}


def build_timeline(prompts, subs, audio_map, music):
    resolution = prompts.get("resolution") or DEFAULT_RESOLUTION
    ratio = prompts.get("ratio") or DEFAULT_RATIO
    project = prompts.get("project") or "aladin_drama"
    shots = prompts.get("shots") or prompts.get("clips") or []
    if not shots:
        sys.stderr.write("[edit_timeline] ERROR: prompts 中未找到 shots/clips 列表\n")
        sys.exit(3)

    # 按 shot 顺序号排序, 保证时间线顺序稳定
    def shot_raw(s):
        return s.get("shot") or s.get("index") or s.get("order") or 0

    def shot_key(s):
        raw = shot_raw(s)
        # 统一成可比较的元组，避免 int/str 混合类型导致 sorted() 抛 TypeError
        try:
            return (0, float(raw), "")
        except (TypeError, ValueError):
            return (1, 0.0, str(raw))
    shots = sorted(shots, key=shot_key)

    clips = []
    cursor = 0.0
    n = len(shots)
    for i, sh in enumerate(shots):
        dur = float(sh.get("duration") or 3.0)
        idx = i + 1
        # 转场: 除最后一段外, 默认接一个淡入淡出衔接
        transition = None
        if i < n - 1:
            transition = {
                "type": sh.get("transition") or DEFAULT_TRANSITION,
                "duration": float(sh.get("transition_duration") or DEFAULT_TRANSITION_DUR),
            }
        # 字幕轨: 若提供 --subs, 则该 clip 关联整份字幕(烧录时按时间轴对齐)
        subtitle_track = []
        if subs:
            subtitle_track = [{"source": subs, "burn": True}]
        # 配音轨: 来自 audio_map
        audio_track = []
        key = str(shot_raw(sh))
        a = audio_map.get(key) or audio_map.get(str(idx))
        if a:
            audio_track.append({
                "source": a.get("path") or a.get("source") or "",
                "start": a.get("start", 0.0),
                "duration": a.get("duration", dur),
            })
        clip = {
            "index": idx,
            "start": round(cursor, 3),
            "duration": dur,
            "source_placeholder": sh.get("source_placeholder")
            or sh.get("source")
            or ("assets/shot_%02d.mp4" % idx),
            "prompt": sh.get("prompt") or sh.get("desc") or "",
            "transition": transition,
            "subtitle_track": subtitle_track,
            "audio_track": audio_track,
            "bgm": music if (i == 0 and music) else None,
        }
        clips.append(clip)
        cursor += dur

    timeline = {
        "project": project,
        "resolution": resolution,
        "ratio": ratio,
        "total_duration": round(cursor, 3),
        "clip_count": n,
        "has_subtitles": bool(subs),
        "has_audio": bool(audio_map),
        "has_bgm": bool(music),
        "clips": clips,
    }
    return timeline


def main():
    ap = argparse.ArgumentParser(
        description="aladin-drama-edit :: 生成剪辑时间线 JSON"
    )
    ap.add_argument("--prompts", required=True, help="prompts.json 路径(来自 aladin-drama-gen)")
    ap.add_argument("--subs", default=None, help="字幕文件 .srt/.ass (可选)")
    ap.add_argument("--audio", dest="audio", default=None, help="配音清单 JSON (可选)")
    ap.add_argument("--music", default=None, help="BGM 路径 (可选)")
    ap.add_argument("--out", required=True, help="输出目录")
    args = ap.parse_args()

    prompts = load_prompts(args.prompts)
    audio_map = load_audio_map(args.audio)
    timeline = build_timeline(prompts, args.subs, audio_map, args.music)

    os.makedirs(args.out, exist_ok=True)
    out_path = os.path.join(args.out, "edit_timeline.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(timeline, f, ensure_ascii=False, indent=2)

    sys.stderr.write(
        "[edit_timeline] OK: %d clips, total=%.2fs -> %s\n"
        % (timeline["clip_count"], timeline["total_duration"], out_path)
    )


if __name__ == "__main__":
    main()
