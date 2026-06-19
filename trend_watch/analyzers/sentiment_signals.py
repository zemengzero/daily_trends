"""情绪与需求信号识别模块。"""

import logging
from typing import Any

logger = logging.getLogger(__name__)

# 求助类信号词
HELP_SIGNALS = [
    "求教程", "求链接", "求推荐", "哪里买", "怎么做",
    "有没有平替", "有没有模板", "能不能帮我", "太贵了",
    "我不会", "有没有适合新手的", "有没有适合学生党的",
    "有没有适合普通人的",
]

# 抱怨类信号词
COMPLAINT_SIGNALS = [
    "太难了", "不会做", "太贵", "买不起", "被坑",
    "踩坑", "后悔", "太坑", "被骗", "割韭菜",
]

# 购买意图信号词
PURCHASE_SIGNALS = [
    "想买", "想要", "在哪里买", "多少钱", "值得买",
    "入手", "剁手", "下单", "划算", "性价比高",
]

# 身份限定词
IDENTITY_SIGNALS = [
    "普通人", "小白", "新手", "学生党", "打工人",
    "宝妈", "留学生", "自由职业", "大学生",
]


def detect_demand_signals(topic_features: list[dict]) -> list[dict]:
    """检测每个话题的需求信号强度。

    需求强度 = 求助词数量 × 2 + 抱怨词数量 × 1.5 + 购买意图词数量 × 2 + 身份限定词数量 × 1
    """
    for feat in topic_features:
        matched_keywords = feat.get("matched_keywords", [])
        kw_set = set(matched_keywords)

        help_count = len(kw_set & set(HELP_SIGNALS))
        complaint_count = len(kw_set & set(COMPLAINT_SIGNALS))
        purchase_count = len(kw_set & set(PURCHASE_SIGNALS))
        identity_count = len(kw_set & set(IDENTITY_SIGNALS))

        demand_strength = (
            help_count * 2.0
            + complaint_count * 1.5
            + purchase_count * 2.0
            + identity_count * 1.0
        )

        feat["demand_strength"] = round(demand_strength, 1)
        feat["help_signals"] = help_count
        feat["complaint_signals"] = complaint_count
        feat["purchase_signals"] = purchase_count
        feat["identity_signals"] = identity_count

        # 综合需求等级
        if demand_strength >= 6:
            feat["demand_level"] = "强需求"
        elif demand_strength >= 3:
            feat["demand_level"] = "中等需求"
        elif demand_strength > 0:
            feat["demand_level"] = "弱需求"
        else:
            feat["demand_level"] = "无明显需求"

    return topic_features
