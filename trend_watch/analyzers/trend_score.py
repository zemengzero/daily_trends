"""趋势分计算模块。

根据文档中的公式：
趋势分 = 当前热度 × 0.30 + 排名上升速度 × 0.30 + 连续出现天数 × 0.15 + 跨平台出现次数 × 0.15 + 商业化潜力 × 0.10
"""

import logging
import math
from collections import defaultdict
from datetime import date, timedelta
from typing import Any

logger = logging.getLogger(__name__)

# 默认权重（可从 config 覆盖）
DEFAULT_WEIGHTS = {
    "heat": 0.30,
    "rank_growth": 0.30,
    "active_days": 0.15,
    "cross_platform": 0.15,
    "business": 0.10,
}


def build_topic_features(
    items: list[dict],
    recent_items: list[dict],
    today_str: str,
) -> list[dict]:
    """从原始数据构建话题特征表。

    Args:
        items: 今天的数据
        recent_items: 最近 7 天的历史数据（含今天）
        today_str: 今天日期字符串 YYYY-MM-DD

    Returns:
        话题特征列表，每个话题包含各项指标
    """
    # 按话题聚合当天数据
    today_topics = _aggregate_by_topic(items)

    # 按话题聚合历史数据
    history_topics = _aggregate_history(recent_items)

    features = []
    for topic, today_data in today_topics.items():
        feat = _calculate_features(topic, today_data, history_topics, today_str)
        features.append(feat)

    # 按热度降序排列
    features.sort(key=lambda x: x.get("total_heat", 0), reverse=True)
    return features


def calculate_trend_score(
    topic_features: list[dict],
    weights: dict[str, float] | None = None,
) -> list[dict]:
    """计算每个话题的趋势分。"""
    if weights is None:
        weights = DEFAULT_WEIGHTS

    for feat in topic_features:
        score = (
            feat.get("normalized_heat", 0) * weights["heat"]
            + feat.get("rank_growth_norm", 0) * weights["rank_growth"]
            + feat.get("active_days_norm", 0) * weights["active_days"]
            + feat.get("cross_platform_norm", 0) * weights["cross_platform"]
            + feat.get("business_score", 0) * weights["business"] / 100  # 归一化到 0-1
        )
        feat["trend_score"] = round(score * 100, 1)

    # 按趋势分降序排列
    topic_features.sort(key=lambda x: x.get("trend_score", 0), reverse=True)
    return topic_features


def _aggregate_by_topic(items: list[dict]) -> dict[str, dict]:
    """按话题聚合当天数据。"""
    topics = defaultdict(lambda: {
        "mentions": 0,
        "total_heat": 0,
        "heat_count": 0,
        "ranks": [],
        "platforms": set(),
        "titles": [],
        "items": [],
    })

    for item in items:
        topic_name = item.get("title", "")
        if not topic_name:
            topic_name = item.get("keyword", "unknown")

        t = topics[topic_name]
        t["mentions"] += 1
        t["platforms"].add(item.get("platform_raw", item.get("platform", "")))
        t["titles"].append(topic_name)
        t["items"].append(item)

        if item.get("heat") is not None:
            t["total_heat"] += item["heat"]
            t["heat_count"] += 1

        if item.get("rank") is not None:
            t["ranks"].append(item["rank"])

    return dict(topics)


def _aggregate_history(items: list[dict]) -> dict[str, dict]:
    """按话题聚合历史数据（按日期分组）。"""
    history = defaultdict(lambda: {
        "dates": set(),
        "platforms": set(),
        "ranks_by_date": defaultdict(list),
    })

    for item in items:
        topic_name = item.get("title", "")
        if not topic_name:
            topic_name = item.get("keyword", "unknown")

        date_str = item.get("date", "")
        h = history[topic_name]
        h["dates"].add(date_str)
        h["platforms"].add(item.get("platform_raw", item.get("platform", "")))
        if item.get("rank") is not None and date_str:
            h["ranks_by_date"][date_str].append(item["rank"])

    return dict(history)


def _calculate_features(
    topic: str,
    today_data: dict,
    history: dict[str, dict],
    today_str: str,
) -> dict:
    """计算单个话题的特征。"""
    h = history.get(topic, {})
    history_dates = h.get("dates", set()) | {today_str}
    history_platforms = h.get("platforms", set()) | today_data.get("platforms", set())

    # 平均热度
    avg_heat = 0
    if today_data["heat_count"] > 0:
        avg_heat = today_data["total_heat"] / today_data["heat_count"]

    # 归一化热度: log(heat + 1)
    normalized_heat = math.log(avg_heat + 1) / 20  # 除以 20 缩放到 0-1

    # 平均排名
    ranks = today_data.get("ranks", [])
    avg_rank = sum(ranks) / len(ranks) if ranks else 99
    # rank_growth: 昨天的平均排名 - 今天的平均排名
    yesterday = (date.today() - timedelta(days=1)).strftime("%Y-%m-%d")
    yesterday_ranks = h.get("ranks_by_date", {}).get(yesterday, [])
    if yesterday_ranks:
        yesterday_avg_rank = sum(yesterday_ranks) / len(yesterday_ranks)
        rank_growth = yesterday_avg_rank - avg_rank
    else:
        # 昨天没出现，今天是新话题
        rank_growth = 20  # new_topic_bonus

    # 归一化排名增长: 用 sigmoid 缩放到 0-1
    rank_growth_norm = 1 / (1 + math.exp(-rank_growth / 10))

    # 连续出现天数
    days = 7
    active_days = 0
    for i in range(days):
        d = (date.today() - timedelta(days=i)).strftime("%Y-%m-%d")
        if d in history_dates:
            active_days += 1
    active_days_norm = active_days / days

    # 跨平台出现次数
    cross_platform_count = len(history_platforms)
    cross_platform_norm = min(cross_platform_count / 4, 1.0)

    return {
        "topic": topic,
        "mentions": today_data["mentions"],
        "avg_heat": round(avg_heat, 1),
        "normalized_heat": round(normalized_heat, 3),
        "avg_rank": round(avg_rank, 1),
        "rank_growth": round(rank_growth, 1),
        "rank_growth_norm": round(rank_growth_norm, 3),
        "active_days": active_days,
        "active_days_norm": round(active_days_norm, 3),
        "cross_platform_count": cross_platform_count,
        "cross_platform_norm": round(cross_platform_norm, 3),
        "platforms": list(history_platforms),
        "business_score": 0,  # 稍后由 business_score 模块填充
        "trend_score": 0,
        "business_level": "未评估",
        "topic_type": "未分类",
    }
