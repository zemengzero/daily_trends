"""Markdown 日报生成模块。"""

import logging
import os
from datetime import datetime, timezone, timedelta
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)


def generate_daily_report(
    topic_features: list[dict],
    date_str: str,
    config: dict[str, Any] | None = None,
) -> str:
    """生成每日 Markdown 报告。

    Returns:
        完整的 Markdown 报告字符串
    """
    top_n = (config or {}).get("report", {}).get("top_n", 20)

    # 按趋势分排序并取 Top N
    sorted_topics = sorted(
        topic_features,
        key=lambda x: x.get("trend_score", 0),
        reverse=True,
    )[:top_n]

    # 提取 LLM 分析结果
    llm_analysis = None
    if topic_features and topic_features[0].get("llm_analysis"):
        llm_analysis = topic_features[0]["llm_analysis"]

    # 各类话题分组
    high_business = [t for t in sorted_topics if t.get("business_level") in ("高", "中")]
    social_emotion = [t for t in sorted_topics if t.get("topic_type") == "社会情绪"]
    short_term_hot = [t for t in sorted_topics if t.get("topic_type") == "短期热点"]
    not_recommended = [t for t in sorted_topics if t.get("topic_type") == "敏感/不建议商业化"]
    tool_demand = [t for t in sorted_topics if t.get("topic_type") == "工具需求"]

    report = _build_report(
        date_str=date_str,
        top_topics=sorted_topics[:10],
        high_business=high_business[:5],
        social_emotion=social_emotion,
        not_recommended=not_recommended,
        tool_demand=tool_demand,
        llm_analysis=llm_analysis,
    )
    return report


def save_report(
    report: str,
    date_str: str,
    output_dir: str = "reports/daily",
) -> str:
    """保存日报到文件。"""
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    file_path = os.path.join(output_dir, f"trend_report_{date_str}.md")
    with open(file_path, "w", encoding="utf-8") as f:
        f.write(report)
    logger.info("日报已保存: %s", file_path)
    return file_path


def _build_report(
    date_str: str,
    top_topics: list[dict],
    high_business: list[dict],
    social_emotion: list[dict],
    not_recommended: list[dict],
    tool_demand: list[dict],
    llm_analysis: list[dict] | None = None,
) -> str:
    """组装日报内容。"""
    lines = [
        f"# 中国市场风向日报",
        f"",
        f"日期：{date_str}",
        f"",
        f"---",
        f"",
    ]

    # 1. Top 10 趋势话题
    lines.append(f"## 1. 今日上升最快的 10 个话题")
    lines.append(f"")
    if top_topics:
        lines.append(
            f"| 排名 | 话题 | 平台 | 趋势分 | 商业化潜力 | 类型 |"
        )
        lines.append(
            f"|---|---|---|---:|---|---|"
        )
        for i, t in enumerate(top_topics, 1):
            platforms = " / ".join(t.get("platforms", [])) or "-"
            lines.append(
                f"| {i} | {t.get('topic', '-')} | {platforms} "
                f"| {t.get('trend_score', 0)} "
                f"| {t.get('business_level', '-')} "
                f"| {t.get('topic_type', '-')} |"
            )
    else:
        lines.append("今日暂无趋势数据。")
    lines.append(f"")

    # 2. 社会情绪
    lines.append(f"## 2. 今日值得关注的社会情绪")
    lines.append(f"")
    if social_emotion:
        for t in social_emotion[:5]:
            lines.append(f"- **{t.get('topic', '')}**：趋势分 {t.get('trend_score', 0)}，"
                       f"需求强度 {t.get('demand_level', 'N/A')}")
    else:
        lines.append("- 今日无明显社会情绪信号。")
    lines.append(f"")

    # 3. 可能转成生意的方向
    lines.append(f"## 3. 可能转成生意的方向")
    lines.append(f"")
    if high_business:
        for i, t in enumerate(high_business, 1):
            lines.append(f"### 方向 {i}：{t.get('topic', '')}")
            lines.append(f"")
            lines.append(f"- **商业化潜力**：{t.get('business_level', '-')}")
            lines.append(f"- **话题类型**：{t.get('topic_type', '-')}")
            lines.append(f"- **需求强度**：{t.get('demand_level', '-')}")
            lines.append(f"- **跨平台**：{', '.join(t.get('platforms', []))}")
            lines.append(f"- **连续出现**：{t.get('active_days', 0)} 天")
            lines.append(f"")
    else:
        lines.append("今日暂无明确商业化方向，建议继续观察。")
        lines.append(f"")

    # 4. 不建议追的热点
    lines.append(f"## 4. 今日不建议追的热点")
    lines.append(f"")
    if not_recommended:
        for t in not_recommended[:5]:
            lines.append(f"- {t.get('topic', '')}：{t.get('topic_type', '')}")
    else:
        lines.append("- 今日无此类数据。")
    lines.append(f"")

    # 5. 今日建议动作
    lines.append(f"## 5. 今日建议动作")
    lines.append(f"")
    lines.append(f"1. 从 Top 10 中选择一个高商业化潜力话题")
    lines.append(f"2. 去小红书/抖音/微博搜索该话题的评论区")
    lines.append(f"3. 收集 20 条真实用户表达")
    lines.append(f"4. 判断是否存在求助、购买、抱怨意图")
    lines.append(f"5. 尝试设计一个最小验证（内容/问卷/资料包/landing page）")
    lines.append(f"")

    # 工具需求特殊提醒
    if tool_demand:
        lines.append(f"## 6. 工具/自动化机会")
        lines.append(f"")
        for t in tool_demand[:3]:
            lines.append(f"- **{t.get('topic', '')}**：适合做 AI 工具、脚本或自动化网站")
        lines.append(f"")

    # AI 深度分析（LLM）
    if llm_analysis:
        lines.append(f"## 7. AI 深度分析")
        lines.append(f"")
        lines.append(f"> 以下由 DeepSeek 自动生成")
        lines.append(f"")
        for item in llm_analysis:
            topic = item.get("topic", "")
            trend_type = item.get("trend_type", "")
            target_users = item.get("target_users", [])
            pain_point = item.get("pain_point", "")
            monetization_paths = item.get("monetization_paths", [])
            risk = item.get("risk", "")
            next_action = item.get("next_action", "")

            if topic:
                lines.append(f"### {topic}")
                lines.append(f"")
            if trend_type:
                lines.append(f"- **趋势类型**：{trend_type}")
            if target_users:
                lines.append(f"- **目标用户**：{', '.join(target_users)}")
            if pain_point:
                lines.append(f"- **痛点**：{pain_point}")
            if monetization_paths:
                lines.append(f"- **变现路径**：{', '.join(monetization_paths)}")
            if risk:
                lines.append(f"- **风险**：{risk}")
            if next_action:
                lines.append(f"- **下一步动作**：{next_action}")
            lines.append(f"")

    lines.append(f"---")
    lines.append(f"")
    lines.append(f"> 自动生成于 {date_str} | China Trend Watch")

    return "\n".join(lines)
