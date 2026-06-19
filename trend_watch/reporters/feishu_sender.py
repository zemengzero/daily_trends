"""飞书机器人推送模块（第二阶段启用）。"""

import json
import logging
import os
from typing import Any

import requests

logger = logging.getLogger(__name__)


def send_to_feishu(report: str, date_str: str, config: dict[str, Any]) -> bool:
    """通过飞书 Webhook 发送日报摘要。"""
    feishu_config = config.get("delivery", {}).get("feishu", {})
    if not feishu_config.get("enabled", False):
        logger.info("飞书推送未启用")
        return False

    webhook_url = feishu_config.get("webhook_url", "")
    if not webhook_url:
        logger.warning("飞书 Webhook URL 未配置")
        return False

    # 飞书消息有长度限制，发送摘要
    lines = report.split("\n")
    summary_lines = []
    in_table = False
    for line in lines:
        if line.startswith("## "):
            in_table = len(summary_lines) > 0
        if len(summary_lines) >= 50:
            break
        summary_lines.append(line)

    summary = "\n".join(summary_lines)

    payload = {
        "msg_type": "interactive",
        "card": {
            "header": {
                "title": {"tag": "plain_text", "content": f"中国市场风向日报 - {date_str}"},
                "template": "blue",
            },
            "elements": [
                {
                    "tag": "markdown",
                    "content": summary[:3000],  # 飞书限制
                },
                {
                    "tag": "note",
                    "elements": [
                        {"tag": "plain_text", "content": f"自动生成于 {date_str} | China Trend Watch"}
                    ],
                },
            ],
        },
    }

    try:
        resp = requests.post(webhook_url, json=payload, timeout=15)
        if resp.status_code == 200:
            result = resp.json()
            if result.get("code") == 0:
                logger.info("飞书推送成功")
                return True
            else:
                logger.warning("飞书推送返回错误: %s", result)
        else:
            logger.warning("飞书推送失败，状态码: %d", resp.status_code)
        return False
    except Exception as e:
        logger.error("飞书推送异常: %s", e)
        return False
