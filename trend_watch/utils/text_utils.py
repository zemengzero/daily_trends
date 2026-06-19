"""文本处理工具函数。"""

import re


def clean_text(text: str) -> str:
    """清洗文本：去除多余空白和特殊字符。"""
    if not text:
        return ""
    text = text.strip()
    text = re.sub(r"\s+", " ", text)
    return text


def extract_keywords(text: str, keywords: list[str]) -> list[str]:
    """从文本中提取匹配的关键词。"""
    if not text:
        return []
    matched = []
    for kw in keywords:
        if kw in text:
            matched.append(kw)
    return matched


def normalize_topic(topic: str) -> str:
    """标准化话题名称。"""
    if not topic:
        return ""
    topic = topic.strip()
    # 去掉常见前缀/符号
    topic = re.sub(r"^#\s*", "", topic)
    topic = re.sub(r"^【\s*", "", topic)
    topic = re.sub(r"\s*】$", "", topic)
    topic = re.sub(r"^\d+[\.\、\s]+", "", topic)
    return topic
