#!/usr/bin/env python3
"""aladin-drama-edit :: edit_report.py

从 edit_timeline.json 产出:
  - edit_board.html  自包含剪辑工程看板(时间线可视化 + 片段清单, 内联 CSS/JS)
  - edit_manifest.md 成片清单与替换素材说明
纯标准库, 离线可用。

输入:
  --timeline  edit_timeline.json
  --out       输出目录
"""
import argparse
import html
import json
import os
import sys

FMT = "[edit_report] %s\n"


def load_timeline(path):
    if not os.path.isfile(path):
        sys.stderr.write(FMT % ("ERROR: timeline 不存在: %s" % path))
        sys.exit(2)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def build_html(tl):
    clips = tl.get("clips", [])
    total = float(tl.get("total_duration", 0.0))
    total = total if total > 0 else 1.0
    res = tl.get("resolution", "1080x1920")
    ratio = tl.get("ratio", "9:16")
    project = tl.get("project", "aladin_drama")

    rows = []
    track_html = []
    for c in clips:
        dur = float(c.get("duration", 0.0))
        left = (float(c.get("start", 0.0)) / total) * 100.0
        width = (dur / total) * 100.0
        tr = c.get("transition") or {}
        tr_txt = "%s %.2fs" % (tr.get("type", "-"), float(tr.get("duration", 0.0))) if tr else "无"
        sub_txt = "是" if c.get("subtitle_track") else "否"
        aud_txt = "是" if c.get("audio_track") else "否"
        bgm_txt = "是" if c.get("bgm") else "否"
        color = "clip-%d" % ((c.get("index", 1) - 1) % 5)
        track_html.append(
            '<div class="clip %s" style="left:%.3f%%;width:%.3f%%" '
            'title="shot %s: %s">#%s</div>'
            % (color, left, width, c.get("index"), html.escape(str(c.get("prompt", ""))), c.get("index"))
        )
        rows.append(
            "<tr><td>%s</td><td>%.2fs</td><td>%.2fs</td><td>%s</td>"
            "<td>%s</td><td>%s</td><td>%s</td><td>%s</td></tr>"
            % (
                c.get("index"),
                float(c.get("start", 0.0)),
                dur,
                html.escape(str(c.get("source_placeholder", ""))),
                tr_txt,
                sub_txt,
                aud_txt,
                bgm_txt,
            )
        )

    subs_state = "已挂载" if tl.get("has_subtitles") else "未提供"
    aud_state = "已挂载" if tl.get("has_audio") else "未提供"
    bgm_state = "已挂载" if tl.get("has_bgm") else "未提供"

    return """<!DOCTYPE html>
<html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>剪辑工程看板 · {project}</title>
<style>
*{{box-sizing:border-box}}
body{{font-family:-apple-system,"PingFang SC",Segoe UI,sans-serif;margin:0;background:#0f1115;color:#e6e6e6;padding:24px}}
h1{{font-size:20px;margin:0 0 4px}} .meta{{color:#9aa;font-size:13px;margin-bottom:20px}}
.card{{background:#181b22;border:1px solid #2a2f3a;border-radius:10px;padding:18px;margin-bottom:18px}}
.timeline{{position:relative;height:54px;background:#0a0c10;border-radius:8px;overflow:hidden;margin:10px 0 4px}}
.clip{{position:absolute;top:6px;bottom:6px;border-radius:6px;display:flex;align-items:center;justify-content:center;
font-size:12px;color:#fff;opacity:.9;border:1px solid rgba(255,255,255,.25)}}
.clip-0{{background:#3b82f6}} .clip-1{{background:#10b981}} .clip-2{{background:#f59e0b}}
.clip-3{{background:#ef4444}} .clip-4{{background:#8b5cf6}}
.axis{{display:flex;justify-content:space-between;font-size:11px;color:#778;margin-top:2px}}
table{{width:100%;border-collapse:collapse;font-size:13px}}
th,td{{text-align:left;padding:8px 10px;border-bottom:1px solid #232833}}
th{{color:#9aa;font-weight:600}}
.tag{{display:inline-block;padding:2px 8px;border-radius:999px;font-size:12px;margin-right:6px}}
.t-sub{{background:#1e3a5f;color:#7cc4ff}} .t-aud{{background:#143d2b;color:#7ee0a8}} .t-bgm{{background:#3d2f14;color:#ffd27c}}
footer{{color:#667;font-size:12px;margin-top:8px}}
</style></head>
<body>
<h1>🎬 剪辑工程看板 · {project}</h1>
<div class="meta">分辨率 {res} · 比例 {ratio} · 总时长 {total}s · 片段数 {n}</div>

<div class="card">
  <div style="font-size:14px;margin-bottom:6px">时间线</div>
  <div class="timeline">{track}</div>
  <div class="axis"><span>0s</span><span>{total}s</span></div>
</div>

<div class="card">
  <div style="font-size:14px;margin-bottom:6px">轨状态</div>
  <span class="tag t-sub">字幕 {subs_state}</span>
  <span class="tag t-aud">配音 {aud_state}</span>
  <span class="tag t-bgm">BGM {bgm_state}</span>
</div>

<div class="card">
  <div style="font-size:14px;margin-bottom:6px">片段清单</div>
  <table>
    <tr><th>#</th><th>start</th><th>时长</th><th>素材占位</th><th>转场</th><th>字幕</th><th>配音</th><th>BGM</th></tr>
    {rows}
  </table>
</div>

<footer>由 aladin-drama-edit (edit_report.py) 生成 · 离线看板 · 替换占位素材后运行 ffmpeg_run.sh / .bat 渲染成片</footer>
</body></html>
""".format(
        project=html.escape(project),
        res=html.escape(res),
        ratio=html.escape(ratio),
        total=round(float(tl.get("total_duration", 0.0)), 2),
        n=len(clips),
        track="".join(track_html),
        subs_state=subs_state,
        aud_state=aud_state,
        bgm_state=bgm_state,
        rows="".join(rows),
    )


def build_manifest(tl):
    clips = tl.get("clips", [])
    project = tl.get("project", "aladin_drama")
    outname = "%s_final.mp4" % project
    lines = []
    lines.append("# 成片清单 · %s" % project)
    lines.append("")
    lines.append("- 分辨率: %s" % tl.get("resolution", "1080x1920"))
    lines.append("- 比例: %s" % tl.get("ratio", "9:16"))
    lines.append("- 总时长: %.2fs" % float(tl.get("total_duration", 0.0)))
    lines.append("- 片段数: %d" % len(clips))
    lines.append("- 字幕: %s" % ("已挂载" if tl.get("has_subtitles") else "未提供"))
    lines.append("- 配音: %s" % ("已挂载" if tl.get("has_audio") else "未提供"))
    lines.append("- BGM: %s" % ("已挂载" if tl.get("has_bgm") else "未提供"))
    lines.append("")
    lines.append("## 需替换的占位素材")
    for c in clips:
        lines.append("- shot %s -> `%s`" % (c.get("index"), c.get("source_placeholder", "")))
    if tl.get("has_bgm"):
        lines.append("- BGM -> 在 ffmpeg_run 脚本中替换 BGM 变量")
    lines.append("")
    lines.append("## 渲染步骤")
    lines.append("1. 把上方占位路径替换为真实视频/音频文件")
    lines.append("2. 确保本机已安装 ffmpeg (https://ffmpeg.org)")
    lines.append("3. mac/linux: `bash ffmpeg_run.sh`  |  windows: `ffmpeg_run.bat`")
    lines.append("4. 产物: `%s`" % outname)
    lines.append("")
    lines.append("> 本工程为离线 FFmpeg 脚本, 不依赖云端/数字人, 不花钱。")
    return "\n".join(lines) + "\n"


def main():
    ap = argparse.ArgumentParser(description="aladin-drama-edit :: 生成剪辑看板 + 清单")
    ap.add_argument("--timeline", required=True, help="edit_timeline.json")
    ap.add_argument("--out", required=True, help="输出目录")
    args = ap.parse_args()

    tl = load_timeline(args.timeline)
    os.makedirs(args.out, exist_ok=True)

    html_path = os.path.join(args.out, "edit_board.html")
    md_path = os.path.join(args.out, "edit_manifest.md")
    with open(html_path, "w", encoding="utf-8") as f:
        f.write(build_html(tl))
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(build_manifest(tl))

    sys.stderr.write(FMT % ("OK: 生成 %s + %s" % (html_path, md_path)))


if __name__ == "__main__":
    main()
