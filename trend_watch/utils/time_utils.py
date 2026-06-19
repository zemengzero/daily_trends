"""时间工具函数。"""

from datetime import datetime, date, timedelta
from zoneinfo import ZoneInfo


def now_iso(timezone: str = "Asia/Shanghai") -> str:
    """返回当前 ISO 时间字符串。"""
    return datetime.now(ZoneInfo(timezone)).isoformat()


def today_str(timezone: str = "Asia/Shanghai") -> str:
    """返回当天日期字符串 YYYY-MM-DD。"""
    return datetime.now(ZoneInfo(timezone)).strftime("%Y-%m-%d")


def this_week_str(timezone: str = "Asia/Shanghai") -> str:
    """返回本周标识 2026-W25。"""
    now = datetime.now(ZoneInfo(timezone))
    return f"{now.year}-W{now.isocalendar()[1]:02d}"


def recent_dates(days: int, timezone: str = "Asia/Shanghai") -> list[str]:
    """返回最近 N 天的日期字符串列表（含今天）。"""
    today = date.today()
    return [(today - timedelta(days=i)).strftime("%Y-%m-%d") for i in range(days)]
