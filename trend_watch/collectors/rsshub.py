"""RSS Hub 采集模块。

通过本地 RSS Hub 实例采集多平台中文趋势数据。
RSS Hub 默认运行在 http://localhost:1200。

已验证可用的中文趋势路由（无需认证）：
- /baidu/top          百度热搜
- /huxiu/article      虎嗅科技商业文章
- /36kr/newsflashes    36氪快讯
- /gelonghui/hot-article  格隆汇热门
- /cls/telegraph      财联社电报
- /juejin/category/backend  掘金技术

需要 Cookie 配置的路由（可选）：
- /xiaohongshu/user/:id/notes  小红书用户笔记
- /douyin/user/:id             抖音用户视频
"""

import logging
import re
from datetime import datetime, timezone, timedelta
from typing import Any

import requests

logger = logging.getLogger(__name__)

# RSS Hub 本地地址
RSSHUB_BASE = "http://localhost:1200"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json",
}

# 已验证可用的趋势路由（无需 Cookie）
DEFAULT_ROUTES = {
    "baidu_top": {
        "url": "/baidu/top",
        "platform": "baidu",
        "source": "rsshub_baidu",
        "label": "百度热搜",
    },
    "huxiu": {
        "url": "/huxiu/article",
        "platform": "huxiu",
        "source": "rsshub_huxiu",
        "label": "虎嗅",
    },
    "36kr": {
        "url": "/36kr/newsflashes",
        "platform": "36kr",
        "source": "rsshub_36kr",
        "label": "36氪快讯",
    },
    "gelonghui": {
        "url": "/gelonghui/hot-article",
        "platform": "gelonghui",
        "source": "rsshub_gelonghui",
        "label": "格隆汇",
    },
    "cls": {
        "url": "/cls/telegraph",
        "platform": "cls",
        "source": "rsshub_cls",
        "label": "财联社",
    },
    "juejin": {
        "url": "/juejin/category/backend",
        "platform": "juejin",
        "source": "rsshub_juejin",
        "label": "掘金",
    },
}


def fetch_rsshub_route(
    route_config: dict,
    tz: timezone | None = None,
) -> list[dict]:
    """从 RSS Hub 单条路由获取数据。

    Args:
        route_config: 路由配置，包含 url, platform, source 字段
        tz: 时区

    Returns:
        统一格式的数据列表
    """
    if tz is None:
        tz = timezone(timedelta(hours=8))

    url = f"{RSSHUB_BASE}{route_config['url']}"
    platform = route_config["platform"]
    source = route_config["source"]
    collected_at = datetime.now(tz).isoformat()

    try:
        resp = requests.get(
            f"{url}?format=json",
            headers=HEADERS,
            timeout=20,
        )
        if resp.status_code != 200:
            logger.debug("%s 返回 %d", route_config.get("label", url), resp.status_code)
            return []
    except requests.RequestException as e:
        logger.debug("%s 请求失败: %s", route_config.get("label", url), str(e)[:100])
        return []

    try:
        data = resp.json()
    except ValueError:
        logger.debug("%s JSON 解析失败", route_config.get("label", url))
        return []

    items = []
    for entry in data.get("items", []):
        title = entry.get("title", "").strip()
        if not title:
            continue

        content = _strip_html(
            entry.get("content_html", entry.get("description", entry.get("summary", "")))
        )

        items.append({
            "source": source,
            "platform": platform,
            "keyword": title,
            "title": title,
            "content": content[:500] if content else "",
            "rank": None,
            "heat": _estimate_heat(title, content),
            "likes": None,
            "comments": None,
            "shares": None,
            "url": entry.get("url", ""),
            "collected_at": collected_at,
        })

    logger.info("%s: %d 条", route_config.get("label", url), len(items))
    return items


def collect_xiaohongshu(
    config: dict[str, Any],
    tz: timezone | None = None,
) -> list[dict]:
    """采集小红书数据（通过 RSS Hub 用户路由，需要 Cookie）。"""
    if tz is None:
        tz = timezone(timedelta(hours=8))

    user_ids = config.get("user_ids", [])
    if not user_ids:
        logger.info("小红书 RSS Hub 未配置 user_ids，跳过")
        return []

    collected_at = datetime.now(tz).isoformat()
    all_items = []
    seen = set()

    for uid in user_ids[:5]:
        url = f"{RSSHUB_BASE}/xiaohongshu/user/{uid}/notes?format=json"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            if resp.status_code != 200:
                logger.debug("小红书用户 %s: %d", uid, resp.status_code)
                continue

            data = resp.json()
            for entry in data.get("items", []):
                title = entry.get("title", "").strip()
                if not title or title in seen:
                    continue
                seen.add(title)

                all_items.append({
                    "source": "rsshub_xiaohongshu",
                    "platform": "xiaohongshu",
                    "keyword": title,
                    "title": title,
                    "content": _strip_html(entry.get("content_html", entry.get("description", "")))[:500],
                    "rank": None,
                    "heat": _estimate_heat(title, entry.get("description", "")),
                    "likes": None,
                    "comments": None,
                    "shares": None,
                    "url": entry.get("url", ""),
                    "collected_at": collected_at,
                })
        except Exception as e:
            logger.debug("小红书 RSS Hub 异常: %s", str(e)[:100])

    logger.info("小红书(RSSHub): %d 条", len(all_items))
    return all_items[:config.get("max_results", 30)]


def collect_douyin(
    config: dict[str, Any],
    tz: timezone | None = None,
) -> list[dict]:
    """采集抖音数据（通过 RSS Hub 用户路由，需要 Cookie）。"""
    if tz is None:
        tz = timezone(timedelta(hours=8))

    user_ids = config.get("user_ids", [])
    if not user_ids:
        logger.info("抖音 RSS Hub 未配置 user_ids，跳过")
        return []

    collected_at = datetime.now(tz).isoformat()
    all_items = []
    seen = set()

    for uid in user_ids[:5]:
        url = f"{RSSHUB_BASE}/douyin/user/{uid}?format=json"
        try:
            resp = requests.get(url, headers=HEADERS, timeout=20)
            if resp.status_code != 200:
                logger.debug("抖音用户 %s: %d", uid, resp.status_code)
                continue

            data = resp.json()
            for entry in data.get("items", []):
                title = entry.get("title", "").strip()
                if not title or title in seen:
                    continue
                seen.add(title)

                all_items.append({
                    "source": "rsshub_douyin",
                    "platform": "douyin",
                    "keyword": title,
                    "title": title,
                    "content": _strip_html(entry.get("content_html", entry.get("description", "")))[:500],
                    "rank": None,
                    "heat": _estimate_heat(title, entry.get("description", "")),
                    "likes": None,
                    "comments": None,
                    "shares": None,
                    "url": entry.get("url", ""),
                    "collected_at": collected_at,
                })
        except Exception as e:
            logger.debug("抖音 RSS Hub 异常: %s", str(e)[:100])

    logger.info("抖音(RSSHub): %d 条", len(all_items))
    return all_items[:config.get("max_results", 30)]


def collect_rsshub_default(
    enabled_routes: list[str] | None = None,
    tz: timezone | None = None,
) -> list[dict]:
    """从 RSS Hub 默认已验证路由批量采集。

    Args:
        enabled_routes: 启用的路由名称列表，None 表示全部启用
        tz: 时区

    Returns:
        所有路由采集结果的合并列表
    """
    all_items = []

    for route_name, route_config in DEFAULT_ROUTES.items():
        if enabled_routes is not None and route_name not in enabled_routes:
            continue
        try:
            items = fetch_rsshub_route(route_config, tz)
            all_items.extend(items)
        except Exception as e:
            logger.error("%s 采集异常: %s", route_config.get("label", route_name), e)

    logger.info("RSS Hub 默认路由总计: %d 条", len(all_items))
    return all_items


def _strip_html(html: str) -> str:
    """去除 HTML 标签。"""
    if not html:
        return ""
    return re.sub(r"<[^>]+>", "", html).strip()


def _estimate_heat(title: str, content: str) -> int:
    """估算热度值。"""
    text = f"{title} {content}"
    hot_signals = ["热门", "爆", "推荐", "趋势", "火", "精选", "热搜", "涨停", "涨", "跌停"]
    score = min(len(text), 500)
    for kw in hot_signals:
        if kw in text:
            score += 200
    return score
