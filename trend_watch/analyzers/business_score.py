"""商业化潜力计算模块。"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# 高商业意图词
HIGH_INTENT_WORDS = [
    "赚钱", "副业", "变现", "工具", "模板", "教程",
    "求推荐", "平替", "避坑", "避雷", "租房",
    "简历", "面试", "跨境", "电商", "留学",
    "自动化", "训练营", "陪跑", "接单",
]

# 中商业意图词
MEDIUM_INTENT_WORDS = [
    "资料包", "社群", "课程", "指南", "攻略",
    "方案", "分析", "测评", "对比", "排行",
    "流程", "步骤", "方法", "技巧",
]

# 不建议商业化的风险词
RISK_WORDS = [
    "灾难", "事故", "死亡", "隐私", "敏感",
    "未成年", "学生贷款", "裸贷", "赌博",
]


def calculate_business_score(
    topic_features: list[dict],
    keywords: list[str],
) -> list[dict]:
    """计算每个话题的商业化潜力。

    规则：
    - 出现 2+ 高意图词 → 高
    - 出现 1 高意图词  → 中
    - 出现风险词 → 低（不建议）
    - 否则 → 低
    """
    for feat in topic_features:
        topic = feat.get("topic", "")
        matched_keywords = feat.get("matched_keywords", [])

        # 统计各类意图词数量
        high_count = sum(1 for kw in matched_keywords if kw in HIGH_INTENT_WORDS)
        medium_count = sum(1 for kw in matched_keywords if kw in MEDIUM_INTENT_WORDS)
        risk_count = sum(1 for kw in matched_keywords if kw in RISK_WORDS)

        if risk_count > 0:
            level = "不建议商业化"
            score = 0
        elif high_count >= 2:
            level = "高"
            score = min(high_count * 40 + medium_count * 15, 100)
        elif high_count == 1:
            level = "中"
            score = min(high_count * 30 + medium_count * 15, 70)
        else:
            level = "低"
            score = min(medium_count * 10, 30)

        feat["business_score"] = score
        feat["business_level"] = level
        feat["high_intent_count"] = high_count
        feat["risk_count"] = risk_count

    return topic_features


def classify_topics(topic_features: list[dict]) -> list[dict]:
    """根据话题特征进行类型分类。

    类型：
    - 短期热点：热度高但 active_days <= 1
    - 内容潮流：跨平台，medium 热度，active_days 2-4
    - 消费趋势：匹配到消费类关键词，跨平台
    - 社会情绪：匹配到情绪类关键词
    - 工具需求：匹配到工具/模板等关键词
    - 服务需求：匹配到求助类关键词
    - 结构性趋势：active_days >= 5 且跨平台 >= 2
    """
    emotion_words = {"焦虑", "反内耗", "松弛感", "情绪价值", "疗愈", "搭子", "不想上班", "普通人"}
    tool_words = {"工具", "模板", "自动化", "脚本", "AI", "agent", "网站", "软件"}
    help_words = {"求教程", "求链接", "求推荐", "怎么做", "有没有", "哪里买", "能不能帮我"}
    consumption_words = {"平替", "避坑", "避雷", "低成本", "学生党", "性价比"}

    for feat in topic_features:
        matched = set(feat.get("matched_keywords", []))
        active_days = feat.get("active_days", 0)
        cross_platform = feat.get("cross_platform_count", 0)
        trend_score = feat.get("trend_score", 0)

        # 判断比较严格的类型
        if active_days >= 5 and cross_platform >= 2:
            feat["topic_type"] = "结构性趋势"
        elif cross_platform <= 1 and active_days <= 1 and trend_score > 70:
            feat["topic_type"] = "短期热点"
        elif matched & tool_words:
            feat["topic_type"] = "工具需求"
        elif matched & help_words:
            feat["topic_type"] = "服务需求"
        elif matched & consumption_words:
            feat["topic_type"] = "消费趋势"
        elif matched & emotion_words:
            feat["topic_type"] = "社会情绪"
        elif active_days >= 2 and cross_platform >= 2:
            feat["topic_type"] = "内容潮流"
        else:
            feat["topic_type"] = "短期热点"

        # 风险二次复核
        if feat.get("business_level") == "不建议商业化":
            feat["topic_type"] = "敏感/不建议商业化"

    return topic_features
