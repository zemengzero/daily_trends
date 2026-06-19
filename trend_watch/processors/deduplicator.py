"""去重模块。

按标题相似度和话题名称去重。
"""

import logging
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


def deduplicate(items: list[dict], similarity_threshold: float = 0.85) -> list[dict]:
    """基于标题相似度去重，保留第一条。"""
    if not items:
        return []

    unique = []
    for item in items:
        title = item.get("title", "")
        is_dup = False
        for existing in unique:
            existing_title = existing.get("title", "")
            if _similarity(title, existing_title) >= similarity_threshold:
                # 合并互动数据
                _merge_engagement(existing, item)
                is_dup = True
                break
        if not is_dup:
            unique.append(item.copy())

    logger.info("去重: %d → %d 条 (阈值=%.2f)", len(items), len(unique), similarity_threshold)
    return unique


def _similarity(a: str, b: str) -> float:
    """计算两个字符串的相似度。"""
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a, b).ratio()


def _merge_engagement(target: dict, source: dict) -> None:
    """合并互动数据：取最大值。"""
    for field in ("likes", "comments", "shares", "heat"):
        t_val = target.get(field)
        s_val = source.get(field)
        if t_val is None:
            target[field] = s_val
        elif s_val is not None:
            target[field] = max(t_val, s_val)
