"""微博热搜采集模块。

通过微博公开 API 采集实时热搜数据。
"""

import logging
import time
from datetime import datetime, timezone, timedelta
from typing import Any

import requests

logger = logging.getLogger(__name__)

# 微博热搜公开 API
WEIBO_API_URL = "https://weibo.com/ajax/side/hotSearch"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "application/json, text/plain, */*",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
    "Referer": "https://s.weibo.com/top/summary/",
}


def collect_weibo_hot(
    config: dict[str, Any],
    tz: timezone | None = None,
) -> list[dict]:
    """采集微博热搜，返回统一格式的数据列表。"""
    if tz is None:
        tz = timezone(timedelta(hours=8))  # CST

    url = config.get("url", WEIBO_API_URL)
    interval = config.get("request_interval_seconds", 5)

    logger.info("开始采集微博热搜: %s", url)

    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        if response.status_code != 200:
            logger.error("微博 API 请求失败，状态码: %d", response.status_code)
            return []
    except requests.RequestException as e:
        logger.error("微博 API 请求异常: %s", e)
        return []

    try:
        data = response.json()
    except ValueError as e:
        logger.error("微博 API JSON 解析失败: %s", e)
        return []

    if data.get("ok") != 1 or "data" not in data:
        logger.error("微博 API 返回异常: %s", str(data)[:200])
        return []

    collected_at = datetime.now(tz).isoformat()
    items = []

    realtime = data["data"].get("realtime", [])
    for entry in realtime:
        try:
            word = entry.get("word", "").strip()
            if not word:
                continue

            # 解包 #话题# 格式
            title = word
            if word.startswith("#") and word.endswith("#"):
                title = word[1:-1]

            items.append({
                "source": "weibo_hot",
                "platform": "weibo",
                "keyword": title,
                "title": title,
                "content": entry.get("note", ""),
                "rank": entry.get("realpos"),
                "heat": entry.get("num"),
                "likes": None,
                "comments": None,
                "shares": None,
                "url": f"https://s.weibo.com/weibo?q={word}",
                "collected_at": collected_at,
            })
        except Exception as e:
            logger.warning("解析微博热搜条目时出错: %s", e)
            continue

    # 遵守请求间隔
    time.sleep(interval)

    logger.info("微博热搜采集完成，共 %d 条", len(items))
    return items
