#!/usr/bin/env python3
"""aladin-drama-edit :: edit_ffmpeg.py

从 edit_timeline.json 生成可一键渲染的 FFmpeg 工程:
  - ffmpeg_run.sh  (mac / linux)
  - ffmpeg_run.bat (windows)
纯标准库, 离线可跑; 本脚本只生成命令文本, 不要求本机装 ffmpeg。

工程包含: concat 片段 / scale 9:16 / 转场(xfade) / 字幕烧录(subtitles) /
          配音混音(amix) / 加 BGM / 输出 mp4。
所有素材路径均为占位变量, 用户替换真实路径并确保本机有 ffmpeg 即可运行。

输入:
  --timeline  edit_timeline.json (来自 edit_timeline.py)
  --subs      .srt/.ass (可选; 与 timeline 中 has_subtitles 同时生效)
  --audio     配音清单 JSON (可选, 仅用于标记)
  --music     BGM 路径 (可选)
  --out       输出目录
"""
import argparse
import json
import os
import shlex
import sys

FMT = "[edit_ffmpeg] %s\n"


def load_timeline(path):
    if not os.path.isfile(path):
        sys.stderr.write(FMT % ("ERROR: timeline 不存在: %s" % path))
        sys.exit(2)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_video_chain(clips, resolution):
    """生成视频 filtergraph: scale -> xfade 链 -> (subtitles)。"""
    try:
        w, h = resolution.lower().split("x")
        w, h = int(w), int(h)
    except Exception:
        w, h = 1080, 1920

    n = len(clips)
    scale_parts = []
    vs_labels = []
    for i in range(n):
        lbl = "vs%d" % i
        scale_parts.append(
            "[%d:v]scale=%d:%d:force_original_aspect_ratio=decrease,"
            "pad=%d:%d:(ow-iw)/2:(oh-ih)/2,setsar=1[%s]"
            % (i, w, h, w, h, lbl)
        )
        vs_labels.append("[" + lbl + "]")

    xfade_parts = []
    cum_dur = 0.0      # 已参与转场的片段时长累加
    cum_overlap = 0.0  # 已发生的各转场时长累加(每次 xfade 使时间线缩短 tdur)
    prev = vs_labels[0]
    last_label = prev
    for i in range(1, n):
        tr = clips[i - 1].get("transition") or {"type": "fade", "duration": 0.5}
        ttype = tr.get("type", "fade")
        tdur = float(tr.get("duration", 0.5))
        cum_dur += float(clips[i - 1].get("duration", 0.0))
        cum_overlap += tdur
        # offset 相对累积流起点：前面所有片段时长 - 前面所有转场重叠时长
        offset = max(0.0, cum_dur - cum_overlap)
        out_lbl = "x%d" % (i - 1)
        xfade_parts.append(
            "%s%sxfade=transition=%s:duration=%.3f:offset=%.3f[%s]"
            % (prev, vs_labels[i], ttype, tdur, offset, out_lbl)
        )
        prev = "[" + out_lbl + "]"
        last_label = prev

    parts = scale_parts + xfade_parts
    return parts, last_label


def collect_narration(clips):
    """从时间线各 clip 的 audio_track 提取配音文件与全局起始时间(秒)。

    返回 [{'source': path, 'start': abs_start}, ...]，供后续作为独立 -i 输入接入混音。
    """
    narr = []
    for c in clips:
        base = float(c.get("start", 0.0) or 0.0)
        for a in (c.get("audio_track") or []):
            src = a.get("source")
            if src:
                start = base + float(a.get("start", 0.0) or 0.0)
                narr.append({"source": src, "start": start})
    return narr


def build_audio_chain(clips, has_audio, music, n, narration):
    """生成音频 filtergraph。

    输入索引布局: 0..n-1 为片段(各自原生音轨), n..n+len(narration)-1 为配音文件,
    最后一个为 BGM(若提供)。返回 (parts, audio_out_label, bgm_index or None)。
    """
    parts = []
    streams = []
    bgm_idx = None
    has_clip_audio = bool(has_audio) or any(c.get("audio_track") for c in clips)

    # 1) 片段原生音轨混音
    if has_clip_audio:
        ins = "".join("[%d:a]" % i for i in range(n))
        parts.append("%samix=inputs=%d:duration=longest:dropout_transition=0[ca]" % (ins, n))
        streams.append("[ca]")

    # 2) 配音文件: 按各自全局起始时间 adelay 对齐
    for j, narr in enumerate(narration):
        idx = n + j
        ms = int(round(narr["start"] * 1000))
        lbl = "nar%d" % j
        parts.append("[%d:a]adelay=%d|%d[%s]" % (idx, ms, ms, lbl))
        streams.append("[%s]" % lbl)

    # 3) BGM
    if music:
        bgm_idx = n + len(narration)
        parts.append("[%d:a]volume=0.3[bgm]" % bgm_idx)
        streams.append("[bgm]")

    if not streams:
        # 无任何音频: 退回首片段音轨(用户可按需改为 anullsrc)
        return parts, "[0:a]", bgm_idx
    if len(streams) == 1:
        return parts, streams[0], bgm_idx
    ins = "".join(streams)
    parts.append("%samix=inputs=%d:duration=longest[aout]" % (ins, len(streams)))
    return parts, "[aout]", bgm_idx


def esc_sub(path):
    """为 subtitles 滤镜转义路径中的冒号与反斜杠。"""
    return path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")


def render_script(tl, subs, music, shell):
    clips = tl.get("clips", [])
    n = len(clips)
    resolution = tl.get("resolution", "1080x1920")
    project = tl.get("project", "aladin_drama")
    outname = "%s_final.mp4" % project
    has_sub = bool(subs) and tl.get("has_subtitles", False)
    has_audio = tl.get("has_audio", False)
    narration = collect_narration(clips)

    video_parts, vlast = build_video_chain(clips, resolution)
    audio_parts, alast, bgm_idx = build_audio_chain(clips, has_audio, music, n, narration)

    if has_sub:
        video_parts.append("%ssubtitles='%s'[vout]" % (vlast, esc_sub(subs)))
        vlast_label = "[vout]"
    else:
        vlast_label = vlast

    filter_complex = ";".join(video_parts + audio_parts)

    if shell == "sh":
        L = []
        L.append("#!/usr/bin/env bash")
        L.append("# aladin-drama-edit 生成的一键渲染脚本 (mac / linux)")
        L.append("# 用法: bash ffmpeg_run.sh   (需本机已安装 ffmpeg)")
        L.append("set -e")
        L.append("")
        L.append("# ===== 占位素材路径: 替换为你的真实文件 =====")
        for i, c in enumerate(clips):
            L.append('SRC%d=%s' % (i, shlex.quote(str(c.get("source_placeholder", "assets/shot_%02d.mp4" % (i + 1))))))
        for j, narr in enumerate(narration):
            L.append('NARR%d=%s' % (j, shlex.quote(str(narr["source"]))))
        if music:
            L.append('BGM=%s' % shlex.quote(str(music)))
        L.append('OUT=%s' % shlex.quote(str(outname)))
        L.append("")
        L.append("# ===== ffmpeg 调用 (字幕由 subtitles 滤镜按路径读取, 无需额外 -i) =====")
        inputs = " ".join(['-i "$SRC%d"' % i for i in range(n)])
        for j in range(len(narration)):
            inputs += ' -i "$NARR%d"' % j
        if music:
            inputs += ' -i "$BGM"'
        L.append("ffmpeg -y \\")
        L.append("  %s \\" % inputs)
        L.append('  -filter_complex "%s" \\' % filter_complex)
        L.append("  -map '%s' -map '%s' \\" % (vlast_label, alast))
        L.append("  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p \\")
        L.append("  -c:a aac -b:a 192k -movflags +faststart \"$OUT\"")
        L.append("")
        L.append('echo "DONE -> $OUT"')
        return "\n".join(L) + "\n"
    else:
        L = []
        L.append("@echo off")
        L.append("REM aladin-drama-edit 生成的一键渲染脚本 (windows)")
        L.append("REM 用法: ffmpeg_run.bat   (需本机已安装 ffmpeg 并在 PATH)")
        L.append("setlocal enabledelayedexpansion")
        L.append("")
        L.append("REM ===== 占位素材路径: 替换为你的真实文件 =====")
        for i, c in enumerate(clips):
            L.append('set "SRC%d=%s"' % (i, c.get("source_placeholder", "assets/shot_%02d.mp4" % (i + 1))))
        for j, narr in enumerate(narration):
            L.append('set "NARR%d=%s"' % (j, narr["source"]))
        if music:
            L.append('set "BGM=%s"' % music)
        L.append('set "OUT=%s"' % outname)
        L.append("")
        L.append("REM ===== ffmpeg 调用 (字幕由 subtitles 滤镜按路径读取, 无需额外 -i) =====")
        # 注: .bat 里变量展开写成 %NAME%; 本行不经 Python % 格式化，直接写单 % 即可
        inputs = " ".join(['-i "%%SRC%d%%"' % i for i in range(n)])
        for j in range(len(narration)):
            inputs += ' -i "%%NARR%d%%"' % j
        if music:
            inputs += ' -i "%BGM%"'
        L.append("ffmpeg -y ^")
        L.append("  %s ^" % inputs)
        L.append('  -filter_complex "%s" ^' % filter_complex)
        L.append('  -map "%s" -map "%s" ^' % (vlast_label, alast))
        L.append("  -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p ^")
        L.append('  -c:a aac -b:a 192k -movflags +faststart "%OUT%"')
        L.append("")
        L.append("echo DONE -^> %OUT%")
        L.append("endlocal")
        return "\n".join(L) + "\n"


def main():
    ap = argparse.ArgumentParser(description="aladin-drama-edit :: 生成 FFmpeg 工程")
    ap.add_argument("--timeline", required=True, help="edit_timeline.json")
    ap.add_argument("--subs", default=None, help="字幕文件 .srt/.ass (可选)")
    ap.add_argument("--audio", default=None, help="配音清单 JSON (可选, 仅用于标记)")
    ap.add_argument("--music", default=None, help="BGM 路径 (可选)")
    ap.add_argument("--out", required=True, help="输出目录")
    args = ap.parse_args()

    tl = load_timeline(args.timeline)
    os.makedirs(args.out, exist_ok=True)

    sh = render_script(tl, args.subs, args.music, "sh")
    bat = render_script(tl, args.subs, args.music, "bat")

    sh_path = os.path.join(args.out, "ffmpeg_run.sh")
    bat_path = os.path.join(args.out, "ffmpeg_run.bat")
    with open(sh_path, "w", encoding="utf-8", newline="\n") as f:
        f.write(sh)
    with open(bat_path, "w", encoding="utf-8", newline="\r\n") as f:
        f.write(bat)

    sys.stderr.write(FMT % ("OK: 生成 %s + %s" % (sh_path, bat_path)))


if __name__ == "__main__":
    main()
