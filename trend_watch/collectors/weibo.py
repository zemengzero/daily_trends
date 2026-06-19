"""微博热搜采集模块。

从微博公开热搜页面采集实时热搜数据。
"""

import logging
import re
import time
from datetime import datetime, timezone, timedelta
from typing import Any

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

WEIBO_URL = "https://s.weibo.com/top/summary/"
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


def _parse_heat(raw: str) -> int | None:
    """从热度字符串解析数值。"""
    if not raw:
        return None
    numbers = re.findall(r"\d+", raw)
    if not numbers:
        return None
    return int("".join(numbers))


def collect_weibo_hot(
    config: dict[str, Any],
    tz: timezone | None = None,
) -> list[dict]:
    """采集微博热搜，返回统一格式的数据列表。"""
    if tz is None:
        tz = timezone(timedelta(hours=8))  # CST

    url = config.get("url", WEIBO_URL)
    interval = config.get("request_interval_seconds", 5)

    logger.info("开始采集微博热搜: %s", url)

    try:
        response = requests.get(url, headers=HEADERS, timeout=15)
        response.encoding = "utf-8"
        if response.status_code != 200:
            logger.error("微博请求失败，状态码: %d", response.status_code)
            return []
    except requests.RequestException as e:
        logger.error("微博请求异常: %s", e)
        return []

    soup = BeautifulSoup(response.text, "lxml")
    collected_at = datetime.now(tz).isoformat()

    items = []
    # 解析热搜列表
    for tr in soup.select("#pl_top_realtimehot table tbody tr"):
        try:
            td_topic = tr.select_one("td.td-02")
            if not td_topic:
                continue

            link = td_topic.select_one("a")
            if not link:
                continue

            title = link.get_text(strip=True)
            href = link.get("href", "")
            full_url = f"https://s.weibo.com{href}" if href.startswith("/") else href

            rank_elem = tr.select_one("td.td-01")
            rank_text = rank_elem.get_text(strip=True) if rank_elem else ""
            try:
                rank = int(rank_text)
            except (ValueError, TypeError):
                rank = None

            heat_span = td_topic.select_one("span")
            heat_text = heat_span.get_text(strip=True) if heat_span else ""
            heat = _parse_heat(heat_text)

            items.append({
                "source": "weibo_hot",
                "platform": "weibo",
                "keyword": title,
                "title": title,
                "content": "",
                "rank": rank,
                "heat": heat,
                "likes": None,
                "comments": None,
                "shares": None,
                "url": full_url,
                "collected_at": collected_at,
            })
        except Exception as e:
            logger.warning("解析微博热搜条目时出错: %s", e)
            continue

    # 遵守请求间隔
    time.sleep(interval)

    logger.info("微博热搜采集完成，共 %d 条", len(items))
    return items
