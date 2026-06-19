"""小红书 & 抖音趋势内容搜索采集模块。

通过公开搜索引擎发现各平台上的趋势内容，
不直接爬取平台本身，仅采集搜索引擎可索引的公开页面信息。
"""

import logging
import re
import time
from datetime import datetime, timezone, timedelta
from typing import Any

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}

# 搜索查询模板：针对各平台的热门关键词
SEARCH_QUERIES = {
    "xiaohongshu": [
        "site:xiaohongshu.com 热门 趋势",
        "site:xiaohongshu.com AI副业",
        "site:xiaohongshu.com 赚钱 副业",
        "site:xiaohongshu.com 推荐 好物",
        "site:xiaohongshu.com 平替 避雷",
        "site:xiaohongshu.com 普通人 副业",
        "site:xiaohongshu.com 小红书变现",
    ],
    "douyin": [
        "site:douyin.com 热门 趋势",
        "site:douyin.com AI副业",
        "site:douyin.com 赚钱 副业",
        "site:douyin.com 推荐 好物",
        "site:douyin.com 创业 项目",
        "site:douyin.com 自媒体 变现",
    ],
}


def collect_platform_trending(
    platform: str,
    keywords: list[str] | None = None,
    max_results: int = 30,
    tz: timezone | None = None,
) -> list[dict]:
    """通过搜索引擎采集指定平台上的趋势内容。

    Args:
        platform: 平台标识 (xiaohongshu / douyin)
        keywords: 额外的搜索关键词列表
        max_results: 最大结果数
        tz: 时区

    Returns:
        统一格式的数据列表
    """
    if tz is None:
        tz = timezone(timedelta(hours=8))

    queries = SEARCH_QUERIES.get(platform, [])
    if keywords:
        # 用自定义关键词扩展搜索
        for kw in keywords[:5]:
            queries.append(f"site:{platform}.com {kw}")

    collected_at = datetime.now(tz).isoformat()
    all_items = []
    seen_titles = set()

    for query in queries[:5]:  # 限制查询数量，避免请求过多
        if len(all_items) >= max_results:
            break

        items = _search_bing(query, platform, collected_at)
        for item in items:
            title_key = item["title"][:30]
            if title_key not in seen_titles:
                seen_titles.add(title_key)
                all_items.append(item)

        time.sleep(2)  # 请求间隔

    logger.info(
        "%s 搜索采集完成: %d 条 (来自 %d 个查询)",
        platform, len(all_items), min(len(queries), 5),
    )
    return all_items[:max_results]


def _search_bing(query: str, platform: str, collected_at: str) -> list[dict]:
    """使用 Bing 搜索采集公开内容。"""
    items = []
    url = f"https://www.bing.com/search?q={requests.utils.quote(query)}&count=10"

    try:
        resp = requests.get(url, headers=HEADERS, timeout=15)
        if resp.status_code != 200:
            logger.debug("Bing 搜索返回 %d: %s", resp.status_code, query)
            return items
    except requests.RequestException as e:
        logger.debug("Bing 搜索异常: %s", e)
        return items

    soup = BeautifulSoup(resp.text, "lxml")

    # Bing 搜索结果结构
    for result in soup.select("li.b_algo"):
        try:
            title_elem = result.select_one("h2 a")
            if not title_elem:
                continue

            title = title_elem.get_text(strip=True)
            href = title_elem.get("href", "")
            snippet_elem = result.select_one(".b_caption p")
            content = snippet_elem.get_text(strip=True) if snippet_elem else ""

            items.append({
                "source": f"{platform}_search",
                "platform": platform,
                "keyword": title,
                "title": title,
                "content": content,
                "rank": None,
                "heat": _estimate_heat(title, content),
                "likes": None,
                "comments": None,
                "shares": None,
                "url": href,
                "collected_at": collected_at,
            })
        except Exception as e:
            logger.debug("解析搜索结果出错: %s", e)
            continue

    return items


def _estimate_heat(title: str, content: str) -> int:
    """根据标题和内容估算热度值。"""
    text = f"{title} {content}"
    # 简单启发式：基于关键词丰富度和文本长度
    hot_keywords = ["热门", "爆", "推荐", "趋势", "必看", "火", "热门话题"]
    score = len(text)
    for kw in hot_keywords:
        if kw in text:
            score += 100
    return score
