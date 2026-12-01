#!/usr/bin/env python3
"""aladin-drama-edit :: edit_review.py

成片自检 + 风格模板沉淀 + 发布交接闭环（AI 短剧创作闭环第 4 步「收口」）。
纯标准库，离线可用，不依赖云端/数字人，不要求本机装 ffmpeg。

它在「产出剪辑工程（edit_timeline / edit_ffmpeg / edit_report）」之后、
「交给 aladin-drama-publish 发布」之前，做三件事：

  1) 成片自检（edit_selfcheck.md）
     校验时间线连续性、配音/字幕/BGM 覆盖、转场时长、占位素材是否替换——
     把"渲染后才发现缺素材/配音被截断"的风险提前挡在交付前（→ 可靠性 → 转化）。

  2) 风格模板沉淀（edit_presets.json，可选 --accept）
     把本次工程的转场风格/时长/BGM/字幕配置存成可复用模板；
     同题材多次剪辑越用越顺手，下次直接套用（→ 复用黏性）。

  3) 发布交接（publish_handoff.json，可选 --handoff）
     预填下游 aladin-drama-publish 需要的发布参数（分辨率/时长/题材钩子/
     建议平台/标签），一键交接，避免用户重新手抄（→ 闭环不断 → 跨技能转化）。

输入:
  --timeline   edit_timeline.json (必需)
  --presets    edit_presets.json (可选, 风格模板库；--accept 时写入)
  --accept     把当前工程配置存为风格模板（需配合 --preset-name）
  --preset-name  模板名（--accept 时必需）
  --handoff    生成 publish_handoff.json，交接下游发布工坊
  --out        输出目录

输出:
  <out>/edit_selfcheck.md      成片自检清单（红/黄/绿）
  <out>/edit_presets.json      风格模板库（仅 --accept 时写入）
  <out>/publish_handoff.json   发布交接包（仅 --handoff 时写入）
"""
import argparse
import json
import os
import sys
from datetime import datetime, timezone

FMT = "[edit_review] %s\n"

# 默认下游发布建议（交接用，用户可覆盖）
DEFAULT_HANDOFF_PLATFORMS = ["抖音", "小红书", "视频号"]
DEFAULT_HANDOFF_TAGS = ["AI短剧", "竖屏短视频", "短剧剪辑", "成片", "9:16"]


def load_timeline(path):
    if not os.path.isfile(path):
        sys.stderr.write(FMT % ("ERROR: timeline 不存在: %s" % path))
        sys.exit(2)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def load_presets(path):
    if not path or not os.path.isfile(path):
        return []
    try:
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except Exception:
        return []


def save_presets(path, presets):
    d = os.path.dirname(path)
    if d:
        os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(presets, f, ensure_ascii=False, indent=2)


def selfcheck(tl):
    """返回 (checks, verdict)。checks: list of (level, title, detail)。"""
    checks = []
    clips = tl.get("clips", []) or []
    n = len(clips)

    # 1) 总时长
    total = float(tl.get("total_duration", 0.0))
    if total <= 0:
        checks.append(("red", "总时长异常", "total_duration <= 0，时间线可能为空或未正确生成。"))
    else:
        checks.append(("green", "总时长正常", "%.2fs / %d 个片段。" % (total, n)))

    # 2) 时间线连续性（按 start 排序后，start 应等于累计时长）
    sorted_clips = sorted(clips, key=lambda c: float(c.get("start", 0.0)))
    cursor = 0.0
    gap_found = False
    for c in sorted_clips:
        start = float(c.get("start", 0.0))
        dur = float(c.get("duration", 0.0))
        if abs(start - cursor) > 0.05:
            gap_found = True
            checks.append(("red", "时间线不连续",
                            "片段 #%s 起始 %.2fs 与累计 %.2fs 偏差过大，存在缺口/重叠。"
                            % (c.get("index"), start, cursor)))
            break
        cursor += dur
    if not gap_found and n > 0:
        checks.append(("green", "时间线连续", "各片段首尾相接，无缺口/重叠。"))

    # 3) 分辨率/比例
    res = tl.get("resolution", "")
    ratio = tl.get("ratio", "")
    if res and ratio:
        checks.append(("green", "画幅已锁定", "%s / %s。" % (res, ratio)))
    else:
        checks.append(("yellow", "画幅缺失", "resolution/ratio 为空，渲染脚本可能缺少 scale 参数。"))

    # 4) 配音覆盖（配音时长不应超出片段时长）
    for c in clips:
        for a in (c.get("audio_track") or []):
            adur = float(a.get("duration", 0.0))
            cdur = float(c.get("duration", 0.0))
            if adur > cdur + 0.05:
                checks.append(("yellow", "配音超出片段",
                                "片段 #%s 配音 %.2fs 超出片段时长 %.2fs，多余部分会被截断。"
                                % (c.get("index"), adur, cdur)))

    # 5) 字幕/BGM 文件存在性（只警告，不阻塞）
    for c in clips:
        for s in (c.get("subtitle_track") or []):
            src = s.get("source", "")
            if src and not os.path.isfile(src):
                checks.append(("yellow", "字幕文件缺失",
                                "片段 #%s 字幕 `%s` 不存在，烧录会失败，请替换真实字幕。"
                                % (c.get("index"), src)))
        bgm = c.get("bgm")
        if bgm and not os.path.isfile(bgm):
            checks.append(("yellow", "BGM 文件缺失",
                            "片段 #%s BGM `%s` 不存在，请替换真实 BGM。" % (c.get("index"), bgm)))

    # 6) 转场时长合理性（转场不应 >= 片段时长）
    for c in clips:
        tr = c.get("transition")
        if tr:
            td = float(tr.get("duration", 0.0))
            cdur = float(c.get("duration", 0.0))
            if td >= cdur:
                checks.append(("yellow", "转场过长",
                                "片段 #%s 转场 %.2fs >= 片段时长 %.2fs，转场会吞掉整个片段。"
                                % (c.get("index"), td, cdur)))

    # 7) 占位素材是否替换（多个片段共用同一占位 = 可能漏替换）
    phs = [c.get("source_placeholder", "") for c in clips]
    dup = set([x for x in phs if phs.count(x) > 1])
    default_like = [p for p in phs if p.startswith("assets/shot_")]
    if dup:
        checks.append(("yellow", "占位素材重复",
                        "检测到重复占位 %s，可能忘记替换真实素材。" % (", ".join(sorted(dup)))))
    elif default_like and len(set(default_like)) == len(default_like):
        # 全部还是默认占位，提示替换
        checks.append(("yellow", "占位未替换",
                        "片段素材仍是默认占位（assets/shot_XX.mp4），渲染前需替换为真实视频。"))

    # 8) 完整性总结
    has_sub = tl.get("has_subtitles")
    has_aud = tl.get("has_audio")
    has_bgm = tl.get("has_bgm")
    checks.append(("green", "轨状态汇总",
                    "字幕:%s 配音:%s BGM:%s（渲染前请确认对应文件已就位）。"
                    % ("已挂载" if has_sub else "未提供",
                       "已挂载" if has_aud else "未提供",
                       "已挂载" if has_bgm else "未提供")))

    # 判定总结论
    levels = [c[0] for c in checks]
    if "red" in levels:
        verdict = "red"
    elif "yellow" in levels:
        verdict = "yellow"
    else:
        verdict = "green"
    return checks, verdict


def build_selfcheck_md(tl, checks, verdict, suggestion=None):
    project = tl.get("project", "aladin_drama")
    total = float(tl.get("total_duration", 0.0))
    n = len(tl.get("clips", []) or [])
    verdict_cn = {"red": "⛔ 需修复后渲染", "yellow": "⚠️ 渲染前请确认", "green": "✅ 可直接渲染"}[verdict]

    rows = []
    for lvl, title, detail in checks:
        icon = {"red": "⛔", "yellow": "⚠️", "green": "✅"}[lvl]
        rows.append("| %s %s | %s |" % (icon, title, detail))

    sugg_block = ""
    if suggestion:
        sugg_block = (
            "\n## 推荐风格模板\n\n"
            "- 名称：`%s`\n"
            "- 转场：%s（平均 %.2fs）\n"
            "- 字幕：%s · 配音：%s · BGM：%s\n"
            "- 画幅：%s / %s\n\n"
            "> 用 `--presets` 指向 `edit_presets.json` 即可在下次编辑时套用。\n"
            % (suggestion.get("name"),
               "/".join(suggestion.get("transitions", [])) or "fade",
               float(suggestion.get("avg_transition_duration", 0.5)),
               "是" if suggestion.get("has_subtitles") else "否",
               "是" if suggestion.get("has_audio") else "否",
               "是" if suggestion.get("has_bgm") else "否",
               suggestion.get("resolution", "1080x1920"),
               suggestion.get("ratio", "9:16"))
        )

    return (
        "# 成片自检 · %s\n\n"
        "总时长 %.2fs · 片段数 %d · 结论：**%s**\n\n"
        "## 检查项\n\n"
        "| 检查 | 说明 |\n"
        "|------|------|\n"
        "%s\n"
        "%s\n"
        "> 由 aladin-drama-edit (edit_review.py) 生成 · 离线自检 · 不依赖云端/数字人。\n"
        % (project, total, n, verdict_cn, "\n".join(rows), sugg_block)
    )


def derive_preset(tl, name):
    clips = tl.get("clips", []) or []
    transitions = []
    tdurs = []
    for c in clips:
        tr = c.get("transition")
        if tr:
            transitions.append(tr.get("type", "fade"))
            tdurs.append(float(tr.get("duration", 0.5)))
    avg_td = (sum(tdurs) / len(tdurs)) if tdurs else 0.5
    return {
        "name": name,
        "saved_at": datetime.now(timezone.utc).isoformat(),
        "transitions": sorted(set(transitions)) or ["fade"],
        "avg_transition_duration": round(avg_td, 2),
        "has_subtitles": bool(tl.get("has_subtitles")),
        "has_audio": bool(tl.get("has_audio")),
        "has_bgm": bool(tl.get("has_bgm")),
        "resolution": tl.get("resolution", "1080x1920"),
        "ratio": tl.get("ratio", "9:16"),
    }


def build_handoff(tl):
    project = tl.get("project", "aladin_drama")
    # 尝试从 project 名解析集数（如 ep01 / 第1集 / ep_1）
    episode = 1
    import re
    m = re.search(r"(?:ep|第|e)?_?0*(\d+)", str(project), re.IGNORECASE)
    if m:
        episode = int(m.group(1))
    return {
        "project": project,
        "episode": episode,
        "resolution": tl.get("resolution", "1080x1920"),
        "ratio": tl.get("ratio", "9:16"),
        "total_duration": round(float(tl.get("total_duration", 0.0)), 2),
        "clip_count": len(tl.get("clips", []) or []),
        "has_subtitles": bool(tl.get("has_subtitles")),
        "has_audio": bool(tl.get("has_audio")),
        "has_bgm": bool(tl.get("has_bgm")),
        "suggested_title_hook": "%s · 第%d集" % (project, episode),
        "suggested_platforms": DEFAULT_HANDOFF_PLATFORMS,
        "suggested_tags": DEFAULT_HANDOFF_TAGS,
        "downstream": "aladin-drama-publish",
        "note": "本交接包由 aladin-drama-edit 生成，可直接喂给 aladin-drama-publish 的发布计划，避免重新手抄参数。",
    }


def main():
    ap = argparse.ArgumentParser(description="aladin-drama-edit :: 成片自检 + 风格沉淀 + 发布交接")
    ap.add_argument("--timeline", required=True, help="edit_timeline.json")
    ap.add_argument("--presets", default=None, help="edit_presets.json (风格模板库)")
    ap.add_argument("--accept", action="store_true", help="把当前工程配置存为风格模板")
    ap.add_argument("--preset-name", default=None, help="模板名（--accept 时必需）")
    ap.add_argument("--handoff", action="store_true", help="生成 publish_handoff.json")
    ap.add_argument("--out", required=True, help="输出目录")
    args = ap.parse_args()

    tl = load_timeline(args.timeline)
    os.makedirs(args.out, exist_ok=True)

    # 1) 自检
    checks, verdict = selfcheck(tl)
    md_path = os.path.join(args.out, "edit_selfcheck.md")
    suggestion = None
    if args.presets and not args.accept:
        presets = load_presets(args.presets)
        if presets:
            suggestion = presets[-1]
    with open(md_path, "w", encoding="utf-8") as f:
        f.write(build_selfcheck_md(tl, checks, verdict, suggestion))
    sys.stderr.write(FMT % ("OK: 自检完成 判定=%s -> %s" % (verdict, md_path)))

    # 2) 风格模板沉淀
    if args.accept:
        if not args.preset_name:
            sys.stderr.write(FMT % ("ERROR: --accept 需要 --preset-name"))
            sys.exit(4)
        presets = load_presets(args.presets) if args.presets else []
        preset = derive_preset(tl, args.preset_name)
        presets.append(preset)
        # 仅保留最近 12 个，避免无限增长
        presets = presets[-12:]
        out_presets = args.presets or os.path.join(args.out, "edit_presets.json")
        save_presets(out_presets, presets)
        sys.stderr.write(FMT % ("OK: 已存风格模板 '%s' -> %s" % (args.preset_name, out_presets)))

    # 3) 发布交接
    if args.handoff:
        handoff = build_handoff(tl)
        ho_path = os.path.join(args.out, "publish_handoff.json")
        with open(ho_path, "w", encoding="utf-8") as f:
            json.dump(handoff, f, ensure_ascii=False, indent=2)
        sys.stderr.write(FMT % ("OK: 发布交接包 -> %s" % ho_path))


if __name__ == "__main__":
    main()
