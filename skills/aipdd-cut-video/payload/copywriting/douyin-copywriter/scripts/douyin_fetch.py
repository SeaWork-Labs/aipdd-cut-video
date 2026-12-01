#!/usr/bin/env python3
"""
抖音视频采集技能（数字人技能包子技能 douyin-copywriter）

场景：抖音视频采集（video_id 支持纯数字/完整链接/v.douyin.com 短链接）
  python scripts/douyin_fetch.py detail <video_id|链接> [--keyword 关键字]   # 默认方案：Playwright 拦截详情 API → 下载+API字幕提取+保存
  python scripts/douyin_fetch.py process <detail.json> [--keyword 关键字]     # 处理已保存的详情 JSON（detail 命令/Chrome MCP 拦截）

文案提取策略：API 字幕优先；无字幕时输出原声音频直链（music.play_url），
转写（FunASR）统一由 model-invoker 提供（curl 流程，见 model-invoker.md「FunASR 转写与字幕（curl 流程）」），本脚本不含任何模型调用。

产物结构:
  output_dir/关键字/
    ├── yyyy-MM-dd 关键字.mp4
    └── yyyy-MM-dd 关键字.txt
"""

import asyncio
import json
import os
import re
import sys
import time
import uuid
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

# ============================================================
# 配置模块
# ============================================================

SCRIPT_DIR = Path(__file__).resolve().parent
# 技能包根目录（脚本位于 scripts/ 子目录，配置在根目录）
SKILL_ROOT = SCRIPT_DIR.parent
CONFIG_PATH = SKILL_ROOT / "config.json"

DEFAULT_CONFIG = {
    "output_dir": "",
    "filter": {
        "rules": {
            "min_digg": 20000,
            "min_comment": 5000,
            "min_share": 5000,
            "logic": "digg AND (comment OR share)",
        },
        "process_count": 1,
        "candidates": [],
    },
    "browser": {
        "wait_timeout": 10,
        "api_pattern": "aweme/v1/web/aweme/detail/",
    },
    "download": {
        "timeout": 90,
        "chunk_size": 65536,
    },
    "subtitle": {
        "method": "api_first",
        "max_length": 0,
    },
}


def load_config() -> dict:
    """加载配置文件，缺失字段用默认值补全"""
    config = json.loads(json.dumps(DEFAULT_CONFIG))  # 深拷贝
    if CONFIG_PATH.exists():
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            user_config = json.load(f)
        _deep_merge(config, user_config)
    return config


def _deep_merge(base: dict, override: dict):
    """递归合并字典，override 的值覆盖 base"""
    for key, value in override.items():
        if key in base and isinstance(base[key], dict) and isinstance(value, dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value


def get_output_dir(config: dict, keyword: str = "") -> str:
    """获取输出目录，按搜索关键字分组；keyword 为空时使用日期目录名"""
    output_base = config.get("output_dir", "").strip()
    if not output_base:
        output_base = os.path.join(os.path.expanduser("~"), "抖音下载")

    if keyword:
        group_dir = os.path.join(output_base, sanitize_filename(keyword))
    else:
        group_dir = os.path.join(output_base, date.today().strftime("%Y-%m-%d"))

    os.makedirs(group_dir, exist_ok=True)
    return group_dir


def get_video_filename(keyword: str, video_info: dict) -> str:
    """生成视频和文案文件名前缀：yyyy-MM-dd 关键字"""
    create_time = video_info.get("create_time", 0)
    if create_time:
        if create_time > 1e12:
            create_time = create_time // 1000
        from datetime import datetime
        date_str = datetime.fromtimestamp(create_time).strftime("%Y-%m-%d")
    else:
        date_str = date.today().strftime("%Y-%m-%d")
    return f"{date_str} {keyword}"


# ============================================================
# 工具函数
# ============================================================


def extract_keyword(desc: str) -> str:
    """从标题提取关键字作为文件名前缀：去#标签，去emoji，取前12字"""
    text = re.sub(r"#\S+", "", desc).strip()
    text = re.sub(r"[\U00010000-\U0010ffff]", "", text)
    keyword = text[:12].strip()
    if keyword and keyword[-1] in "的了是在和与":
        keyword = keyword[:-1]
    return keyword or "视频"


def sanitize_filename(name: str) -> str:
    """清理文件名，移除不合法字符"""
    name = re.sub(r'[\\/:*?"<>|]', "_", name)
    name = re.sub(r"\s+", " ", name).strip()
    return name


def format_stats(stats: dict) -> str:
    """格式化互动数据"""
    return (
        f"👍{stats.get('digg_count', 0):,} "
        f"💬{stats.get('comment_count', 0):,} "
        f"⭐{stats.get('collect_count', 0):,} "
        f"🔗{stats.get('share_count', 0):,}"
    )


async def resolve_video_id(input_str: str) -> str:
    """
    从用户输入解析 video_id，支持：
    - 纯数字 ID（如 7659806220995317046）
    - 完整链接（douyin.com/video/xxx 或 iesdouyin.com/share/video/xxx）
    - 抖音短链接（v.douyin.com/xxx，自动请求解析重定向）
    解析失败返回空字符串。
    """
    import httpx

    text = input_str.strip()
    if text.isdigit():
        return text

    # 从混合文本（可能含中文描述）中提取 URL
    url_match = re.search(r"https?://[^\s]+", text)
    if url_match:
        text = url_match.group(0).rstrip(".,;!?）)】]》")

    m = re.search(r"/(?:share/)?video/(\d+)", text)
    if m:
        return m.group(1)

    if "v.douyin.com" in text:
        url = text if text.startswith("http") else f"https://{text}"
        try:
            async with httpx.AsyncClient(timeout=15, follow_redirects=True) as client:
                resp = await client.get(url, headers={
                    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) "
                                  "AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
                })
                final_url = str(resp.url)
            m2 = re.search(r"/(?:share/)?video/(\d+)", final_url)
            if m2:
                print(f"  ✅ 短链接解析成功: video_id={m2.group(1)}")
                return m2.group(1)
            print(f"  ⚠️ 短链接解析后未找到 video_id: {final_url[:100]}")
        except Exception as e:
            print(f"  ⚠️ 短链接解析失败: {e}")
    else:
        print(f"  ⚠️ 无法识别的输入: {input_str[:50]}")
    return ""


def check_dependencies() -> bool:
    """检查运行时依赖（httpx），缺失时打印安装指引"""
    try:
        import httpx  # noqa: F401
        return True
    except ImportError:
        print("❌ 缺少依赖 httpx，脚本无法运行")
        print("   推荐使用虚拟环境安装：")
        print("     python3 -m venv .venv")
        print(f"     .venv/bin/pip install -r {SKILL_ROOT / 'requirements.txt'}")
        print("     .venv/bin/python scripts/douyin_fetch.py <命令>")
        print("   若系统 Python 未受 PEP 668 保护，也可直接：pip3 install httpx")
        return False


def ssr_guide(vid: str) -> None:
    """SSR 页面解析已被抖音反爬拦截，引导使用默认方案（detail 命令）"""
    print("⚠️ SSR 页面解析已被抖音反爬拦截，本命令不再支持该方案")
    print("   请改用默认方案 Playwright 自动拦截详情 API（无需 Chrome MCP）：")
    print(f"   python scripts/douyin_fetch.py detail {vid} [--keyword 搜索关键字]")
    print("   若 Playwright 不可用，用 Chrome MCP 拦截 aweme/v1/web/aweme/detail/ 后执行：")
    print("   python scripts/douyin_fetch.py process detail.json")


# ============================================================
# 浏览器模块 (Chrome MCP 交互)
# ============================================================

# 本脚本设计为被 AI 通过 Chrome MCP 调用：
# AI 负责操作浏览器（打开页面、拦截API、获取数据），脚本负责本地处理。
# parse_aweme_api_response() 接收 AI 从 MCP 拿到的 API 响应数据并解析为结构化信息。


def parse_aweme_api_response(api_data: dict) -> dict:
    """
    解析抖音 aweme/v1/web/aweme/detail/ API 的响应数据。
    参数 api_data 是从 Chrome DevTools 网络请求中拦截到的 JSON 响应体。
    """
    aweme = (
        api_data.get("aweme_detail")
        or (api_data.get("aweme_list", [{}])[0] if "aweme_list" in api_data else None)
        or (api_data.get("item_list", [{}])[0] if "item_list" in api_data else None)
        or {}
    )

    stats = aweme.get("statistics", {})
    video_info = aweme.get("video", {})
    play_addr = video_info.get("play_addr", {}) or video_info.get("download_addr", {})
    urls = play_addr.get("url_list", []) or video_info.get("url_list", [])

    subtitle_infos = aweme.get("subtitle_infos", [])
    if not subtitle_infos:
        subtitle_infos = video_info.get("subtitle", {}).get("subtitleInfos", [])

    # 原声音频直链：music.title 含“原声”时（如“@作者创作的原声”），
    # play_url 是 douyinstatic.com 的无防盗链 mp3，可直接提交 FunASR（视频直链有防盗链会被拒）
    music = aweme.get("music", {}) or {}
    music_audio_url = ""
    if "原声" in str(music.get("title", "") or ""):
        music_urls = (music.get("play_url", {}) or {}).get("url_list", [])
        if music_urls:
            music_audio_url = music_urls[0]

    best_url = _find_best_video_url(urls)

    return {
        "desc": aweme.get("desc", ""),
        "author": aweme.get("author", {}).get("nickname", ""),
        "stats": {
            "digg_count": stats.get("digg_count", 0),
            "comment_count": stats.get("comment_count", 0),
            "collect_count": stats.get("collect_count", 0),
            "share_count": stats.get("share_count", 0),
        },
        "duration": video_info.get("duration", 0) // 1000,
        "video_url": best_url,
        "all_video_urls": urls,
        "subtitle_infos": subtitle_infos,
        "music_audio_url": music_audio_url,
        "aweme_id": aweme.get("aweme_id", ""),
        "author_id": aweme.get("author", {}).get("uid", ""),
        "create_time": aweme.get("create_time", 0),
    }


def _find_best_video_url(urls: list) -> str:
    """找到最佳视频URL（优先选含音频的混合流）"""
    if not urls:
        return ""
    priority_keywords = ["ve", "audio", "playwm", "play_addr", "douyinvod"]
    for kw in priority_keywords:
        for u in urls:
            if kw in u.lower():
                return u
    return urls[0]


async def get_video_info_via_script(video_id: str, config: dict) -> dict:
    """
    备用方案：当没有 MCP 环境时，用 Python 脚本直接获取视频信息（需 httpx）。
    返回与 parse_aweme_api_response 相同格式的字典。
    """
    import httpx

    url = f"https://www.douyin.com/video/{video_id}"
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.douyin.com/",
        "Accept-Language": "zh-CN,zh;q=0.9",
    }

    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True) as client:
            resp = await client.get(url, headers=headers)
            html = resp.text

        match = re.search(r'<script id="RENDER_DATA"[^>]*>([^<]+)</script>', html)
        if match:
            import urllib.parse
            raw_data = urllib.parse.unquote(match.group(1))
            ssr_data = json.loads(raw_data)

            for key, value in ssr_data.items():
                if isinstance(value, dict):
                    for item in [value] + list(value.values()):
                        if isinstance(item, dict) and "aweme_detail" in item:
                            return parse_aweme_api_response(item)
                        if isinstance(item, dict) and "awemeId" in item:
                            stats = item.get("statistics", {})
                            video_info = item.get("video", {})
                            play_addr = video_info.get("playAddr", {})
                            urls = play_addr.get("urlList", []) if isinstance(play_addr, dict) else []
                            return {
                                "desc": item.get("desc", ""),
                                "author": item.get("author", {}).get("nickname", ""),
                                "stats": {
                                    "digg_count": stats.get("diggCount", 0),
                                    "comment_count": stats.get("commentCount", 0),
                                    "collect_count": stats.get("collectCount", 0),
                                    "share_count": stats.get("shareCount", 0),
                                },
                                "duration": (video_info.get("duration", 0) or 0) // 1000,
                                "video_url": _find_best_video_url(urls),
                                "all_video_urls": urls,
                                "subtitle_infos": item.get("subtitleInfos", []),
                                "aweme_id": item.get("awemeId", ""),
                                "author_id": item.get("author", {}).get("uid", ""),
                                "create_time": item.get("createTime", 0),
                            }

        print("⚠️ 未能从页面提取到视频数据（SSR 数据解析失败）")
        print("   请改用 Chrome MCP 兜底：打开 https://www.douyin.com/video/<video_id> 后，")
        print("   拦截 aweme/v1/web/aweme/detail/ 网络请求，将响应体交给 parse_aweme_api_response() 解析")
        return {}

    except Exception as e:
        print(f"❌ 获取视频信息失败: {e}")
        return {}


# ============================================================
# 下载模块
# ============================================================


async def download_video(video_url: str, out_file: str, config: dict) -> bool:
    """下载视频文件到指定路径"""
    import httpx

    timeout = config.get("download", {}).get("timeout", 90)
    chunk_size = config.get("download", {}).get("chunk_size", 65536)
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.douyin.com/",
    }

    tmp_file = out_file + ".part"
    try:
        async with httpx.AsyncClient(timeout=timeout) as client:
            async with client.stream("GET", video_url, headers=headers, follow_redirects=True) as resp:
                resp.raise_for_status()
                total = int(resp.headers.get("content-length", 0))

                downloaded = 0
                with open(tmp_file, "wb") as f:
                    async for chunk in resp.aiter_bytes(chunk_size=chunk_size):
                        f.write(chunk)
                        downloaded += len(chunk)
                        if total > 0:
                            pct = downloaded * 100 // total
                            mb = downloaded / 1024 / 1024
                            print(f"\r  下载: {pct}% ({mb:.1f}MB)", end="", flush=True)
                print()

        size = os.path.getsize(tmp_file)
        if size == 0:
            raise RuntimeError("下载内容为空")
        os.replace(tmp_file, out_file)  # 下载完整后才原子改名，避免残留半截文件被当作已下载
        print(f"  下载完成: {size / 1024 / 1024:.1f}MB → {out_file}")
        return True

    except Exception as e:
        print(f"  ❌ 下载失败: {e}")
        try:
            if os.path.exists(tmp_file):
                os.remove(tmp_file)
        except OSError:
            pass
        return False


# ============================================================
# 字幕/文案提取模块（API 字幕优先；无字幕时输出原声直链供 model-invoker 转写）
# ============================================================


async def extract_subtitle_from_api(subtitle_infos: list) -> str:
    """
    方案一：从抖音 API 返回的 subtitle_infos 中提取字幕。

    subtitle_infos 格式示例:
    [
      {
        "LanguageCodeName": "zh",
        "Url": "https://...",
        "Format": "vtt",
        "SourceType": 1
      }
    ]
    返回字幕纯文本，失败返回空字符串。
    """
    if not subtitle_infos:
        return ""

    import httpx

    zh_subtitle = None
    any_subtitle = None

    for info in subtitle_infos:
        url = info.get("Url", "") or info.get("url", "")
        lang = info.get("LanguageCodeName", "") or info.get("languageCodeName", "")
        fmt = info.get("Format", "") or info.get("format", "vtt")

        if not url:
            continue

        if "zh" in lang.lower() or "cn" in lang.lower() or "chinese" in lang.lower():
            zh_subtitle = url
            break
        any_subtitle = url

    subtitle_url = zh_subtitle or any_subtitle
    if not subtitle_url:
        return ""

    try:
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(subtitle_url)
            content = resp.text
        return _parse_subtitle_content(content)

    except Exception as e:
        print(f"  ⚠️ API字幕下载失败: {e}")
        return ""


def _parse_subtitle_content(content: str) -> str:
    """解析 VTT 或 SRT 字幕文件，返回纯文本"""
    lines = content.strip().split("\n")
    text_lines = []

    for line in lines:
        line = line.strip()
        if not line:
            continue
        if line.startswith("WEBVTT") or line.startswith("NOTE"):
            continue
        if re.match(r"^\d{2}:\d{2}:\d{2}[\.,]\d{3}\s*-->\s*\d{2}:\d{2}:\d{2}[\.,]\d{3}", line):
            continue
        if re.match(r"^\d+$", line):
            continue
        if line.startswith("<") and not re.search(r"[\u4e00-\u9fff]", line):
            continue

        clean = re.sub(r"<[^>]+>", "", line).strip()
        if clean and len(clean) > 1:
            text_lines.append(clean)

    return "\n".join(text_lines)


async def extract_transcript(video_info: dict, config: dict = None) -> tuple:
    """
    文案提取（API 字幕优先）：
    API 字幕提取成功直接返回文本；无字幕时返回空串，由调用方输出原声音频直链
    （video_info.music_audio_url），转写统一走 model-invoker 的 FunASR 后端。

    返回 (text, source)；失败时 text 为空串。
    """
    if config is None:
        config = load_config()

    method = config.get("subtitle", {}).get("method", "api_first")
    max_length = config.get("subtitle", {}).get("max_length", 0)

    if method == "api_first":
        subtitle_infos = video_info.get("subtitle_infos", [])
        if subtitle_infos:
            print("  📝 尝试 API 字幕提取...")
            text = await extract_subtitle_from_api(subtitle_infos)
            if text and len(text) > 10:
                print(f"  ✅ API 字幕提取成功 ({len(text)}字)")
                return text[:max_length] if max_length > 0 else text, "API字幕"
            print("  ⚠️ API 字幕内容为空或太短，需要转写兜底")

    return "", "API字幕"


def hint_transcribe(video_info: dict) -> None:
    """无 API 字幕时提示转写兜底方式（转写统一走 model-invoker 的 FunASR curl 流程）"""
    print("  ⚠️ 无 API 字幕，需要转写兜底（model-invoker FunASR curl 流程）：")
    music_url = video_info.get("music_audio_url", "")
    if music_url:
        print(f"     🎙️ 原声音频直链（可直接提交转写）: {music_url}")
        print('     创建任务：curl -s -X POST https://api.aipdd.work/shared-tasks/tasks \\')
        print('       -H "Authorization: Bearer <aipdd.apiKey>" -H "Content-Type: application/json" \\')
        print('       -d \'{"requestId":"funasr-<时间戳>-<序号>","taskName":"抖音口播","taskTypeCode":"aipdd_funasr_transcribe","input":{"audio":"<上述直链>","language":"auto","outputFormats":["json"]}}\'，随后轮询 /shared-tasks/tasks/<taskId> 至 resultReady=true，再取 /result 的 output.text')
    else:
        print("     ⚠️ 视频无原声直链（可能使用他人 BGM），需用户提供公网音频 URL 后转写")


def save_transcript_to_file(
    filepath: str,
    vid: str,
    desc: str,
    author: str,
    stats: dict,
    transcript_text: str,
    source: str = "unknown",
) -> str:
    """保存文案到指定文件路径，返回文件路径（语音转写场景可传空元信息）"""
    lines = []
    if vid:
        lines.append(f"视频ID: {vid}")
    if desc:
        lines.append(f"标题: {desc}")
    if author:
        lines.append(f"作者: {author}")
    if stats:
        lines.append(f"互动: {format_stats(stats)}")
    lines.append(f"文案来源: {source}")
    lines.append("=" * 50)
    lines.append("【口播文案】")
    lines.append("")
    lines.append(transcript_text)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))

    return filepath


# ============================================================
# 筛选模块
# ============================================================


def filter_candidates(config: dict) -> list:
    """根据筛选规则过滤候选视频列表"""
    rules = config.get("filter", {}).get("rules", {})
    min_digg = rules.get("min_digg", 0)
    min_comment = rules.get("min_comment", 0)
    min_share = rules.get("min_share", 0)

    candidates = config.get("filter", {}).get("candidates", [])

    if not candidates:
        print("⚠️ 配置文件中没有候选视频列表（filter.candidates）")
        print("   请在 config.json 中添加候选视频，或直接使用 download 模式指定 video_id")
        return []

    print("=" * 60)
    print(f"筛选规则：点赞≥{min_digg:,} AND (评论≥{min_comment:,} OR 分享≥{min_share:,})")
    print("=" * 60)

    passed = []
    for item in candidates:
        def _pick(key, idx, default):
            if isinstance(item, dict):
                return item.get(key, default)
            if isinstance(item, (list, tuple)):
                return item[idx] if len(item) > idx else default
            return default
        vid = _pick("video_id", 0, "")
        desc = _pick("desc", 1, "")
        author = _pick("author", 2, "")
        digg = _pick("digg_count", 3, 0)
        comment = _pick("comment_count", 4, 0)
        collect = _pick("collect_count", 5, 0)
        share = _pick("share_count", 6, 0)

        ok = digg >= min_digg and (comment >= min_comment or share >= min_share)
        status = "✅" if ok else ("⚠️" if digg >= min_digg else "❌")

        print(f"{status} [{vid}] {desc[:40]}")
        print(f"   作者: {author}  👍{digg:,}  💬{comment:,}  ⭐{collect:,}  🔗{share:,}")

        if ok:
            passed.append({"video_id": vid, "desc": desc, "author": author})

    return passed


# ============================================================
# 主流程
# ============================================================


async def process_video(vid: str, config: dict, output_dir: str = None, keyword: str = "") -> dict:
    """
    完整处理一个视频：获取信息 → 下载 → 提取文案（API字幕优先；无字幕时提示转写兜底）→ 保存。

    返回处理结果字典。
    """
    if keyword and output_dir is None:
        output_dir = get_output_dir(config, keyword=keyword)
    elif output_dir is None:
        output_dir = get_output_dir(config)
    else:
        os.makedirs(output_dir, exist_ok=True)  # 调用方传入的 --output-dir 可能不存在，需先建目录

    print(f"\n{'='*60}")
    print(f"处理视频: {vid}")
    print(f"{'='*60}")

    print("📡 获取视频信息...")
    video_info = await get_video_info_via_script(vid, config)

    if not video_info or not video_info.get("desc"):
        print("❌ 无法获取视频信息")
        return {"success": False, "error": "无法获取视频信息"}

    desc = video_info["desc"]
    author = video_info["author"]
    stats = video_info["stats"]
    duration = video_info.get("duration", 0)
    video_url = video_info.get("video_url", "")

    if not keyword:
        keyword = extract_keyword(desc)

    file_prefix = get_video_filename(keyword, video_info)
    safe_prefix = sanitize_filename(file_prefix)

    print(f"  搜索关键字: {keyword}")
    print(f"  文件前缀: {safe_prefix}")
    print(f"  标题: {desc[:60]}")
    print(f"  作者: {author}")
    print(f"  时长: {duration}秒")
    print(f"  互动: {format_stats(stats)}")
    print(f"  字幕轨: {len(video_info.get('subtitle_infos', []))}个")

    result = {
        "success": True,
        "video_id": vid,
        "keyword": keyword,
        "desc": desc,
        "author": author,
        "stats": stats,
        "duration": duration,
    }

    # 下载视频
    mp4_file = None
    if video_url:
        mp4_file = os.path.join(output_dir, f"{safe_prefix}.mp4")

        if os.path.exists(mp4_file) and os.path.getsize(mp4_file) > 0:
            print(f"  ⏭️  视频已存在，跳过下载: {mp4_file}")
        else:
            print("📥 下载视频...")
            ok = await download_video(video_url, mp4_file, config)
            if not ok:
                mp4_file = None
                print("  ⚠️ 视频下载失败，继续尝试提取文案")
    else:
        print("  ⚠️ 未获取到视频下载URL")

    # 提取文案（API字幕优先；无字幕时提示用 model-invoker 转写兜底）
    print("\n📝 提取文案...")
    transcript, source = await extract_transcript(video_info, config)

    if transcript:
        wenan_file = os.path.join(output_dir, f"{safe_prefix}.txt")
        save_transcript_to_file(wenan_file, vid, desc, author, stats, transcript, source)
        print(f"  ✅ 文案已保存: {wenan_file} ({len(transcript)}字)")
        result["transcript_file"] = wenan_file
        result["transcript_text"] = transcript
        result["transcript_source"] = source
    else:
        hint_transcribe(video_info)

    if mp4_file:
        result["video_file"] = mp4_file

    print(f"\n✅ 完成: {safe_prefix}")
    return result


# ============================================================
# 子命令入口
# ============================================================


async def cmd_filter(config: dict, args: list):
    """筛选+下载模式"""
    if not args:
        print("⚠️ SSR 页面解析已被抖音反爬拦截，filter 模式不再可用")
        print("   请对候选视频逐个使用默认方案（Playwright 自动拦截）：")
        print("   python scripts/douyin_fetch.py detail <video_id> --keyword <搜索关键字>")
        return

    i = 0
    keyword = ""
    while i < len(args):
        if args[i] == "--min-digg" and i + 1 < len(args):
            config["filter"]["rules"]["min_digg"] = int(args[i + 1])
            i += 2
        elif args[i] == "--min-comment" and i + 1 < len(args):
            config["filter"]["rules"]["min_comment"] = int(args[i + 1])
            i += 2
        elif args[i] == "--min-share" and i + 1 < len(args):
            config["filter"]["rules"]["min_share"] = int(args[i + 1])
            i += 2
        elif args[i] == "--keyword" and i + 1 < len(args):
            keyword = args[i + 1]
            i += 2
        else:
            i += 1

    output_dir = get_output_dir(config, keyword=keyword) if keyword else get_output_dir(config)
    passed = filter_candidates(config)

    if not passed:
        print("\n无满足条件的候选视频")
        return

    process_count = config.get("filter", {}).get("process_count", 1)
    to_process = passed[:process_count]

    print(f"\n将处理 {len(to_process)} 个视频 → 输出目录: {output_dir}")
    results = []
    for item in to_process:
        result = await process_video(item["video_id"], config, output_dir=output_dir, keyword=keyword)
        results.append(result)

    return results


async def cmd_download(config: dict, args: list):
    """已停用：SSR 解析被反爬拦截，统一使用 detail 命令"""
    if not args:
        print("用法: python scripts/douyin_fetch.py download <video_id|抖音链接>")
        return

    vid = await resolve_video_id(args[0])
    if not vid:
        print("❌ 无法解析视频 ID：请提供纯数字 video_id、完整链接或 v.douyin.com 短链接")
        return
    ssr_guide(vid)


async def cmd_transcript(config: dict, args: list):
    """已停用：统一使用 detail 命令（拦截+下载+文案提取一条命令完成）"""
    if not args:
        print("用法: python scripts/douyin_fetch.py transcript <video_id|抖音链接>")
        return

    vid = await resolve_video_id(args[0])
    if not vid:
        print("❌ 无法解析视频 ID：请提供纯数字 video_id、完整链接或 v.douyin.com 短链接")
        return
    ssr_guide(vid)


async def cmd_info(config: dict, args: list):
    """已停用：统一使用 detail 命令（拦截后输出视频信息）"""
    if not args:
        print("用法: python scripts/douyin_fetch.py info <video_id|抖音链接>")
        return

    vid = await resolve_video_id(args[0])
    if not vid:
        print("❌ 无法解析视频 ID：请提供纯数字 video_id、完整链接或 v.douyin.com 短链接")
        return
    ssr_guide(vid)


def _playwright_intercept(vid: str) -> list:
    """在线程中执行 Playwright 拦截详情 API（sync API 不能跑在 asyncio 循环里，用 to_thread 调用）"""
    from playwright.sync_api import sync_playwright

    captured = []
    with sync_playwright() as p:
        try:
            browser = p.chromium.launch(headless=True, channel="chrome")
            print("   ✅ 已启动系统 Chrome")
        except Exception:
            browser = p.chromium.launch(headless=True)
            print("   ✅ 已启动 Playwright Chromium")
        page = browser.new_page(
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0.0.0 Safari/537.36",
            viewport={"width": 1280, "height": 800},
        )

        def on_response(resp):
            if "aweme/v1/web/aweme/detail/" in resp.url:
                try:
                    j = resp.json()
                    if isinstance(j, dict) and j.get("aweme_detail"):
                        captured.append(j)
                except Exception:
                    pass

        page.on("response", on_response)
        # 拦截到的可能是推荐视频而非目标，用 vid 优先匹配（回退到第一个）
        page.goto(f"https://www.douyin.com/video/{vid}", timeout=30000, wait_until="domcontentloaded")
        for _ in range(15):
            page.wait_for_timeout(2500)
            if captured:
                break
            # 未捕获时点击推荐视频触发 SPA 详情请求，再返回
            try:
                page.locator("a[href*='/video/']").first.click(timeout=3000)
                page.wait_for_timeout(2500)
                if captured:
                    break
                page.go_back()
                page.wait_for_timeout(2000)
            except Exception:
                pass
        browser.close()
    return captured


async def cmd_detail(config: dict, args: list):
    """
    默认方案：用 Playwright 打开视频页并拦截 aweme/v1/web/aweme/detail/ 详情 API（无需 Chrome MCP），
    拦截成功 → 保存 detail.json → 自动衔接 process 完成下载+文案提取+保存；无字幕时提示转写兜底。
    用法: python scripts/douyin_fetch.py detail <video_id|链接> [--keyword 关键字] [--output-dir DIR]
    """
    if not args:
        print("用法: python scripts/douyin_fetch.py detail <video_id|链接> [--keyword 关键字] [--output-dir DIR]")
        return

    vid = await resolve_video_id(args[0])
    if not vid:
        print("❌ 无法解析视频 ID：请提供纯数字 video_id、完整链接或 v.douyin.com 短链接")
        return

    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("❌ 缺少 playwright，无法自动拦截详情 API")
        print("   安装：.venv/bin/pip install playwright")
        print("   （系统已装 Chrome 时无需下载 chromium，脚本自动使用 channel=chrome；否则执行 .venv/bin/playwright install chromium）")
        return

    detail_file = "detail.json"
    print(f"\n🌐 打开抖音视频页并拦截详情 API: {vid}")
    print("   （Playwright 默认方案，请耐心等待页面加载；可能需要几秒到几十秒）")
    captured = []
    try:
        captured = await asyncio.to_thread(_playwright_intercept, vid)
    except Exception as e:
        print(f"❌ Playwright 执行失败: {e}")
        print("   备选：用 Chrome MCP 拦截 aweme/v1/web/aweme/detail/ 响应体，保存为 detail.json 后执行 process 命令")
        return

    if not captured:
        print("❌ 未能拦截到详情 API（可能需要登录/验证）")
        print("   备选：用 Chrome MCP 拦截 aweme/v1/web/aweme/detail/ 响应体，保存为 detail.json 后执行 process 命令")
        return

    match = next((c for c in captured if str(((c.get("aweme_detail") or {}).get("aweme_id")) or "")== str(vid)), captured[0])
    with open(detail_file, "w", encoding="utf-8") as f:
        json.dump(match, f, ensure_ascii=False)
    print(f"   ✅ 已拦截详情 API 并保存: {os.path.abspath(detail_file)}")

    # 自动衔接 process 完成全流程
    process_args = [detail_file]
    for flag in ("--keyword", "--output-dir"):
        if flag in args:
            idx = args.index(flag)
            if idx + 1 < len(args):
                process_args += [flag, args[idx + 1]]
    return await cmd_process(config, process_args)


async def cmd_process(config: dict, args: list):
    """
    处理详情 JSON（detail 命令/Chrome MCP 拦截的响应体）：
    解析 JSON → 下载视频 → 提取文案（API字幕优先；无字幕时提示转写兜底）→ 保存
    用法: python scripts/douyin_fetch.py process <detail.json> [--keyword 关键字] [--output-dir DIR]
    """
    if not args:
        print("用法: python scripts/douyin_fetch.py process <detail.json> [--keyword 关键字] [--output-dir DIR]")
        print("      detail.json 为 detail 命令或 Chrome MCP 拦截 aweme/v1/web/aweme/detail/ 得到的响应体文件")
        return

    json_path = args[0]
    if not os.path.exists(json_path):
        print(f"❌ JSON 文件不存在: {json_path}")
        return

    keyword = ""
    output_dir = None
    i = 1
    while i < len(args):
        if args[i] == "--keyword" and i + 1 < len(args):
            keyword = args[i + 1]
            i += 2
        elif args[i] == "--output-dir" and i + 1 < len(args):
            output_dir = args[i + 1]
            i += 2
        else:
            i += 1

    try:
        with open(json_path, "r", encoding="utf-8") as f:
            api_data = json.load(f)
    except Exception as e:
        print(f"❌ JSON 解析失败: {e}")
        return

    video_info = parse_aweme_api_response(api_data)
    if not video_info or not video_info.get("desc"):
        print("❌ JSON 中未找到有效 aweme_detail 数据，请确认是 aweme/v1/web/aweme/detail/ 的响应体")
        return

    desc = video_info["desc"]
    author = video_info["author"]
    stats = video_info["stats"]
    video_url = video_info.get("video_url", "")

    if not keyword:
        keyword = extract_keyword(desc)
    if output_dir is None:
        output_dir = get_output_dir(config, keyword=keyword)
    else:
        os.makedirs(output_dir, exist_ok=True)  # 用户传入的 --output-dir 可能不存在

    print(f"\n{'='*60}")
    print(f"处理浏览器详情 JSON: {os.path.basename(json_path)}")
    print(f"{'='*60}")
    print(f"  标题: {desc[:60]}")
    print(f"  作者: {author}")
    print(f"  互动: {format_stats(stats)}")
    print(f"  字幕轨: {len(video_info.get('subtitle_infos') or [])}个")
    print(f"  原声音频: {'有' if video_info.get('music_audio_url') else '无'}")
    print(f"  视频URL: {'有' if video_url else '无'}")

    file_prefix = sanitize_filename(get_video_filename(keyword, video_info))
    result = {"success": True, "video_id": video_info.get("aweme_id", ""), "keyword": keyword,
              "desc": desc, "author": author, "stats": stats}

    # 下载视频
    mp4_file = None
    if video_url:
        mp4_file = os.path.join(output_dir, f"{file_prefix}.mp4")
        if os.path.exists(mp4_file) and os.path.getsize(mp4_file) > 0:
            print(f"  ⏭️  视频已存在，跳过下载: {mp4_file}")
        else:
            print("📥 下载视频...")
            ok = await download_video(video_url, mp4_file, config)
            if not ok:
                mp4_file = None
                print("  ⚠️ 视频下载失败，继续尝试提取文案")
    else:
        print("  ⚠️ JSON 中无视频下载 URL")

    # 提取文案（API字幕优先；无字幕时提示用 model-invoker 转写兜底）
    print("\n📝 提取文案...")
    transcript, source = await extract_transcript(video_info, config)

    if transcript:
        wenan_file = os.path.join(output_dir, f"{file_prefix}.txt")
        save_transcript_to_file(wenan_file, result["video_id"], desc, author, stats, transcript, source)
        print(f"  ✅ 文案已保存: {wenan_file} ({len(transcript)}字)")
        result["transcript_file"] = wenan_file
        result["transcript_text"] = transcript
        result["transcript_source"] = source
    else:
        hint_transcribe(video_info)

    if mp4_file:
        result["video_file"] = mp4_file
    print(f"\n✅ 完成: {file_prefix}")
    return result


def print_usage():
    print("""
抖音视频采集技能（douyin-copywriter）

场景一：抖音视频
  python scripts/douyin_fetch.py filter [--min-digg N] [--min-comment N] [--min-share N] [--keyword 关键字]
      从配置文件的候选列表中筛选高互动视频（SSR 已弃用，逐个视频请用 detail 命令）

  python scripts/douyin_fetch.py detail <video_id|链接> [--keyword 关键字] [--output-dir DIR]
      默认方案：Playwright 自动打开视频页并拦截 aweme/v1/web/aweme/detail/ 详情 API（无需 Chrome MCP），
      自动衔接 process 完成 解析 → 下载 → 提取文案（API字幕优先）→ 保存；无字幕时提示转写兜底

  python scripts/douyin_fetch.py process <detail.json> [--keyword 关键字] [--output-dir DIR]
      处理已保存的详情 JSON（detail 命令或 Chrome MCP 拦截的响应体）：解析 → 下载 → 提取文案 → 保存

  python scripts/douyin_fetch.py download/transcript/info <video_id|链接>
      SSR 页面解析已被抖音反爬拦截，这些命令已停用并引导改用 detail 命令

输出结构:
  output_dir/关键字/
    ├── yyyy-MM-dd 关键字.mp4
    └── yyyy-MM-dd 关键字.txt

转写（FunASR）: 统一由 model-invoker 提供（curl 流程，见 model-invoker.md「FunASR 转写与字幕（curl 流程）」），
本脚本不含任何模型调用；API Key 配置见 model-invoker（echo '{"platform":"aipdd","baseUrl":"https://api.aipdd.work","apiKey":"..."}' | node model-invoker/scripts/configure.js 或环境变量 AIPDD_API_KEY）
配置文件: config.json（技能包根目录）
""")


async def main():
    if len(sys.argv) < 2:
        print_usage()
        return 0

    if not check_dependencies():
        return 1

    config = load_config()
    command = sys.argv[1].lower()
    args = sys.argv[2:]

    commands = {
        "filter": cmd_filter,
        "download": cmd_download,
        "transcript": cmd_transcript,
        "info": cmd_info,
        "detail": cmd_detail,
        "process": cmd_process,
    }

    if command not in commands:
        print(f"未知命令: {command}")
        print_usage()
        return 2

    result = await commands[command](config, args)
    # 实际抓取类命令：返回带 success 的 dict 或 None（早期失败），据此输出退出码，供上层按退出码判断是否继续
    if command in ("detail", "process"):
        if isinstance(result, dict):
            return 0 if result.get("success") else 1
        if result is None or result is False:
            return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
