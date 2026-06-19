"""话题聚类模块。

将相似话题归并到同一聚类中，用于发现跨平台共振信号。
"""

import logging
from collections import defaultdict
from difflib import SequenceMatcher

logger = logging.getLogger(__name__)


def cluster_topics(
    topic_features: list[dict],
    threshold: float = 0.6,
) -> list[dict]:
    """对话题进行简单聚类。

    基于话题名称相似度将相似话题归类。
    """
    if not topic_features:
        return topic_features

    clusters = []  # [(representative, [indices])]

    for i, feat in enumerate(topic_features):
        topic = feat.get("topic", "")
        best_match = None
        best_sim = 0

        for rep, members in clusters:
            sim = _similarity(topic, rep)
            if sim > best_sim:
                best_sim = sim
                best_match = (rep, members)

        if best_sim >= threshold and best_match is not None:
            best_match[1].append(i)
        else:
            clusters.append((topic, [i]))

    # 将聚类信息写入 feature
    cluster_id = 0
    for rep, members in clusters:
        for idx in members:
            topic_features[idx]["cluster_id"] = cluster_id
            topic_features[idx]["cluster_rep"] = rep
            topic_features[idx]["cluster_size"] = len(members)
        cluster_id += 1

    logger.info("话题聚类: %d 个话题 → %d 个聚类", len(topic_features), len(clusters))
    return topic_features


def _similarity(a: str, b: str) -> float:
    """计算名称相似度。"""
    if not a or not b:
        return 0.0
    return SequenceMatcher(None, a.lower(), b.lower()).ratio()
