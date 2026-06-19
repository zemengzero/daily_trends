"""Notion 数据库写入模块（第二阶段启用）。"""

import json
import logging
import os
from typing import Any

import requests

logger = logging.getLogger(__name__)


def export_to_notion(
    topic_features: list[dict],
    date_str: str,
    config: dict[str, Any],
) -> bool:
    """将 Top 10 话题写入 Notion 数据库。"""
    notion_config = config.get("delivery", {}).get("notion", {})
    if not notion_config.get("enabled", False):
        logger.info("Notion 导出未启用")
        return False

    api_key = os.environ.get(notion_config.get("api_key_env", "NOTION_API_KEY"), "")
    database_id = notion_config.get("database_id", "")

    if not api_key or not database_id:
        logger.warning("Notion 配置不完整，跳过导出")
        return False

    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Notion-Version": "2022-06-28",
    }

    top_topics = sorted(
        topic_features,
        key=lambda x: x.get("trend_score", 0),
        reverse=True,
    )[:10]

    success_count = 0
    for t in top_topics:
        properties = {
            "Name": {"title": [{"text": {"content": t.get("topic", "")}}]},
            "Date": {"date": {"start": date_str}},
            "Trend Score": {"number": t.get("trend_score", 0)},
            "Business Level": {
                "select": {"name": t.get("business_level", "低")}
            },
            "Topic Type": {
                "select": {"name": t.get("topic_type", "未分类")}
            },
            "Platforms": {
                "rich_text": [
                    {"text": {"content": ", ".join(t.get("platforms", []))}}
                ]
            },
        }

        try:
            resp = requests.post(
                "https://api.notion.com/v1/pages",
                headers=headers,
                json={"parent": {"database_id": database_id}, "properties": properties},
                timeout=15,
            )
            if resp.status_code == 200:
                success_count += 1
            else:
                logger.warning("Notion 写入失败: %s", resp.text[:200])
        except Exception as e:
            logger.error("Notion 请求异常: %s", e)

    logger.info("Notion 导出完成: %d/%d 条", success_count, len(top_topics))
    return success_count > 0
