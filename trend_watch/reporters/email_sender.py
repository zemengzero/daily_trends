"""邮件发送模块（第二阶段启用）。"""

import logging
import smtplib
import os
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import Any

logger = logging.getLogger(__name__)


def send_email(report: str, date_str: str, config: dict[str, Any]) -> bool:
    """发送日报到指定邮箱。"""
    email_config = config.get("delivery", {}).get("email", {})
    if not email_config.get("enabled", False):
        logger.info("邮件发送未启用")
        return False

    smtp_host = email_config.get("smtp_host", "smtp.gmail.com")
    smtp_port = email_config.get("smtp_port", 587)
    to_email = email_config.get("to", "")
    smtp_user = os.environ.get("SMTP_USER", "")
    smtp_password = os.environ.get("SMTP_PASSWORD", "")

    if not to_email or not smtp_user or not smtp_password:
        logger.warning("邮件配置不完整，跳过发送")
        return False

    msg = MIMEMultipart("alternative")
    msg["Subject"] = f"中国市场风向日报 - {date_str}"
    msg["From"] = smtp_user
    msg["To"] = to_email

    # 尝试将 Markdown 作为 HTML 发送
    html_content = _md_to_html(report)
    msg.attach(MIMEText(html_content, "html", "utf-8"))

    try:
        with smtplib.SMTP(smtp_host, smtp_port, timeout=30) as server:
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.send_message(msg)
        logger.info("邮件发送成功: %s", to_email)
        return True
    except Exception as e:
        logger.error("邮件发送失败: %s", e)
        return False


def _md_to_html(md_text: str) -> str:
    """简单 Markdown 转 HTML。"""
    html = md_text
    # 替换标题
    for i in range(4, 0, -1):
        prefix = "#" * i + " "
        html = html.replace(f"\n{prefix}", f"\n<h{i}>") + f"</h{i}>"
    # 替换粗体
    while "**" in html:
        html = html.replace("**", "<strong>", 1)
        html = html.replace("**", "</strong>", 1)
    # 换行
    html = html.replace("\n\n", "</p><p>")
    html = f"<html><body><p>{html}</p></body></html>"
    return html
