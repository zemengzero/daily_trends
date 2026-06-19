"""数据标准化模块。

统一字段格式、时间格式、平台标识。
"""

import logging
from datetime import datetime, timezone, timedelta
from typing import Any

logger = logging.getLogger(__name__)


# 平台标识映射
PLATFORM_MAP = {
    "weibo": "微博",
    "xiaohongshu": "小红书",
    "baidu": "百度",
    "douyin": "抖音",
}


def normalize_items(items: list[dict], tz: timezone | None = None) -> list[dict]:
    """标准化数据字段。"""
    if tz is None:
        tz = timezone(timedelta(hours=8))

    normalized = []
    for item in items:
        try:
            n = _normalize_one(item, tz)
            normalized.append(n)
        except Exception as e:
            logger.debug("标准化失败: %s", e)
            continue

    logger.info("数据标准化: %d 条", len(normalized))
    return normalized


def _normalize_one(item: dict, tz: timezone) -> dict:
    """标准化单条数据。"""
    title = (item.get("title") or "").strip()
    platform_raw = (item.get("platform") or "unknown").lower()
    platform_display = PLATFORM_MAP.get(platform_raw, item.get("platform", "unknown"))

    collected_at = item.get("collected_at", "")
    date_str = ""
    if collected_at:
        try:
            dt = datetime.fromisoformat(collected_at)
            date_str = dt.strftime("%Y-%m-%d")
        except (ValueError, TypeError):
            date_str = datetime.now(tz).strftime("%Y-%m-%d")
    else:
        date_str = datetime.now(tz).strftime("%Y-%m-%d")

    return {
        "source": item.get("source", ""),
        "platform": platform_display,
        "platform_raw": platform_raw,
        "keyword": item.get("keyword", ""),
        "title": title,
        "content": (item.get("content") or "").strip(),
        "rank": item.get("rank"),
        "heat": item.get("heat"),
        "likes": item.get("likes"),
        "comments": item.get("comments"),
        "shares": item.get("shares"),
        "url": item.get("url", ""),
        "collected_at": collected_at,
        "date": date_str,
    }
