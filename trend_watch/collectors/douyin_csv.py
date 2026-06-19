"""抖音 CSV 数据导入模块。"""

import csv
import logging
import os
from datetime import datetime, timezone, timedelta
from typing import Any

logger = logging.getLogger(__name__)


def load_douyin_csv(
    config: dict[str, Any],
    tz: timezone | None = None,
) -> list[dict]:
    """读取抖音手动观察 CSV 文件。"""
    if tz is None:
        tz = timezone(timedelta(hours=8))

    file_path = config.get("path", "data/manual_uploads/douyin.csv")

    if not os.path.exists(file_path):
        logger.warning("抖音 CSV 文件不存在: %s", file_path)
        return []

    logger.info("读取抖音 CSV: %s", file_path)
    items = []

    try:
        with open(file_path, "r", encoding="utf-8-sig") as f:
            reader = csv.DictReader(f)
            for row in reader:
                item = {
                    "source": row.get("source", "manual_douyin"),
                    "platform": row.get("platform", "douyin"),
                    "keyword": row.get("keyword", ""),
                    "title": row.get("title", ""),
                    "content": row.get("content", ""),
                    "rank": None,
                    "heat": None,
                    "likes": _parse_int(row.get("likes")),
                    "comments": _parse_int(row.get("comments")),
                    "shares": _parse_int(row.get("shares")),
                    "url": row.get("url", ""),
                    "collected_at": row.get("collected_at", datetime.now(tz).isoformat()),
                }
                items.append(item)
    except Exception as e:
        logger.error("读取抖音 CSV 出错: %s", e)
        return []

    logger.info("抖音 CSV 读取完成，共 %d 条", len(items))
    return items


def _parse_int(value: str | None) -> int | None:
    """安全解析整数。"""
    if value is None:
        return None
    value = str(value).strip()
    if not value:
        return None
    try:
        return int(float(value))
    except (ValueError, TypeError):
        return None
