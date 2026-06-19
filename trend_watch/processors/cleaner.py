"""数据清洗模块。

去除空值、广告噪音、无效数据。
"""

import logging
import re
from typing import Any

logger = logging.getLogger(__name__)


# 广告/营销黑名单关键词
AD_NOISE_PATTERNS = [
    r"独家爆料",
    r"点击领取",
    r"免费领取",
    r"加微信",
    r"加V",
    r"扫码",
    r"限时优惠",
    r"满减",
    r"大促",
    r"白菜价",
    r"清仓",
]


def clean_items(items: list[dict]) -> list[dict]:
    """清洗原始数据列表。"""
    cleaned = []

    for item in items:
        # 去除空标题
        title = (item.get("title") or "").strip()
        if not title:
            continue

        # 去除纯数字/符号标题
        if re.match(r"^[\d\s\.\-\+\=]+$", title):
            continue

        # 去除广告噪音
        if _is_ad_noise(title):
            logger.debug("过滤广告噪音: %s", title)
            continue

        cleaned.append(item)

    logger.info("数据清洗: %d → %d 条", len(items), len(cleaned))
    return cleaned


def _is_ad_noise(text: str) -> bool:
    """判断是否为广告/噪音内容。"""
    for pattern in AD_NOISE_PATTERNS:
        if re.search(pattern, text):
            return True
    return False
