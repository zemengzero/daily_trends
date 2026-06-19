"""关键词匹配模块。

将数据与关键词池进行匹配，标记匹配到的关键词。
"""

import logging
from typing import Any

from trend_watch.utils.text_utils import extract_keywords

logger = logging.getLogger(__name__)


def match_keywords(items: list[dict], keywords: list[str]) -> list[dict]:
    """为每条数据匹配关键词，并添加 matched_keywords 字段。"""
    matched_count = 0
    for item in items:
        title = item.get("title", "")
        content = item.get("content", "")
        text = f"{title} {content}"
        matched = extract_keywords(text, keywords)
        item["matched_keywords"] = matched
        if matched:
            matched_count += 1

    logger.info("关键词匹配: %d/%d 条命中关键词", matched_count, len(items))
    return items


def filter_by_keywords(items: list[dict], keywords: list[str]) -> list[dict]:
    """只保留匹配到关键词的数据条。"""
    filtered = [item for item in items if item.get("matched_keywords")]
    logger.info("关键词过滤: %d → %d 条", len(items), len(filtered))
    return filtered
