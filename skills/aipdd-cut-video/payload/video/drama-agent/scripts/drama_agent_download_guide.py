#!/usr/bin/env python3
"""aipdd-drama-agent 下载引导脚本（仅标准库，离线安全，不做任何下载/执行动作）。

用途：探测当前操作系统与 CPU 架构，查询 GitHub 最新 Release，输出应下载的
安装包对应关系与直链，供 Agent 呈现给用户确认。

- Windows            → x64-setup.exe
- macOS Apple 芯片    → aarch64.dmg（arm64）
- macOS Intel 芯片    → x64.dmg（x86_64）
- Linux              → 无桌面安装包，引导走 Docker 源码部署

安全红线：本脚本只探测环境 + 查询 GitHub API 拼接下载地址，绝不自动下载、
绝不静默执行安装程序；下载与安装必须由用户在当次对话中明确确认后另行执行。

用法：
  python drama_agent_download_guide.py                 # 人类可读输出
  python drama_agent_download_guide.py --json          # JSON 输出（供 Agent 解析）
  python drama_agent_download_guide.py --tag v2.3.1    # 指定版本而非 latest
"""

from __future__ import annotations

import argparse
import json
import platform
import re
import subprocess
import sys
import urllib.request

REPO = "liujh0729-jpg/aipdd-drama-agent"
API_URL = f"https://api.github.com/repos/{REPO}/releases/latest"
RELEASES_PAGE = f"https://github.com/{REPO}/releases"


def detect_os() -> str:
    s = sys.platform.lower()
    if s.startswith("win") or "cygwin" in s or "msys" in s:
        return "windows"
    if s == "darwin":
        return "macos"
    if s.startswith("linux"):
        return "linux"
    return "unknown"


def detect_arch(os_name: str) -> str:
    m = (platform.machine() or "").lower()
    if m in ("arm64", "aarch64"):
        return "arm64"
    if m in ("x86_64", "amd64"):
        # macOS 上 Python 可能运行在 Rosetta 下，machine() 会误报 x86_64，用 sysctl 校准真实硬件
        if os_name == "macos":
            try:
                out = subprocess.run(
                    ["sysctl", "-n", "hw.optional.arm64"],
                    capture_output=True, text=True, timeout=5,
                ).strip()
                if out == "1":
                    return "arm64"
            except Exception:
                pass
            return "x86_64"
        return "x86_64"
    return m or "unknown"


def fetch_latest(tag: str | None = None) -> dict:
    url = API_URL if not tag else (
        f"https://api.github.com/repos/{REPO}/releases/tags/{tag}"
    )
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "aipdd-cut-video-skill/drama-agent",
    })
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.load(resp)


def pick_release(release: dict, os_name: str, arch: str) -> dict:
    """按 OS + 架构挑选资产；macOS 只取 dmg，Windows 只取 exe。"""
    assets = release.get("assets", [])

    def find(pattern: str) -> dict | None:
        for a in assets:
            if re.search(pattern, a["name"], re.I):
                return a
        return None

    if os_name == "windows":
        a = find(r"_x64.*\.exe$") or find(r"\.exe$")
    elif os_name == "macos":
        a = find(r"_aarch64\.dmg$") if arch == "arm64" else find(r"_x64\.dmg$")
    else:
        a = None
    return a or {}


def main() -> int:
    p = argparse.ArgumentParser(description="aipdd-drama-agent 下载引导")
    p.add_argument("--json", action="store_true", help="JSON 输出")
    p.add_argument("--tag", help="指定 Release 版本号（默认取 latest）")
    args = p.parse_args()

    os_name, arch = detect_os(), detect_arch(detect_os())
    result = {
        "repo": REPO,
        "os": os_name,
        "arch": arch,
        "chip_label": (
            "Apple 芯片（M 系列，arm64）" if (os_name == "macos" and arch == "arm64")
            else "Intel 芯片（x86_64）" if (os_name == "macos" and arch == "x86_64")
            else "Windows x64" if os_name == "windows"
            else "Linux"
        ),
        "release_tag": None,
        "asset": None,
        "fallback_page": RELEASES_PAGE,
        "error": None,
    }

    if os_name == "linux":
        result["error"] = "Linux 无桌面安装包，请走 Docker 源码部署：git clone 后 docker compose up -d --build"
    else:
        try:
            release = fetch_latest(args.tag)
            result["release_tag"] = release.get("tag_name")
            a = pick_release(release, os_name, arch)
            if a:
                result["asset"] = {
                    "name": a["name"],
                    "size_mb": round(a.get("size", 0) / 1e6),
                    "url": a.get("browser_download_url"),
                    "sha256": (a.get("digest") or "").replace("sha256:", ""),
                }
            else:
                result["error"] = f"最新 Release {result['release_tag']} 中未找到匹配 {os_name}/{arch} 的安装包"
        except Exception as e:  # 网络失败时降级为手动指引
            result["error"] = f"查询 GitHub API 失败（{e}），请手动访问 Release 页面：{RELEASES_PAGE}"

    if args.json:
        print(json.dumps(result, ensure_ascii=False, indent=2))
    else:
        print(f"系统：{result['os']}  架构：{arch}（{result['chip_label']}）")
        if result["asset"]:
            a = result["asset"]
            print(f"最新版本：{result['release_tag']}")
            print(f"应下载：{a['name']}（约 {a['size_mb']} MB）")
            print(f"直链：{a['url']}")
            if a["sha256"]:
                print(f"SHA256 校验：{a['sha256']}")
        if result["error"]:
            print(f"提示：{result['error']}")
        print(f"Release 总览页：{RELEASES_PAGE}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
