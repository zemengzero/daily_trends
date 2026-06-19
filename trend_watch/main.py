"""主入口模块。

串联所有流程：采集 → 清洗 → 分析 → 报告 → 推送。
"""

import logging
import os
import sys
from datetime import timezone, timedelta

import yaml

from trend_watch.utils.time_utils import today_str, recent_dates
from trend_watch.utils.logger import setup_logger

# ── 采集器 ──
from trend_watch.collectors.weibo import collect_weibo_hot
from trend_watch.collectors.xiaohongshu_csv import load_xiaohongshu_csv
from trend_watch.collectors.baidu_csv import load_baidu_csv
from trend_watch.collectors.douyin_csv import load_douyin_csv
from trend_watch.collectors.rsshub import (
    collect_xiaohongshu,
    collect_douyin,
    collect_rsshub_default,
)

# ── 处理器 ──
from trend_watch.processors.cleaner import clean_items
from trend_watch.processors.normalizer import normalize_items
from trend_watch.processors.deduplicator import deduplicate
from trend_watch.processors.keyword_matcher import match_keywords

# ── 分析器 ──
from trend_watch.analyzers.trend_score import (
    build_topic_features,
    calculate_trend_score,
)
from trend_watch.analyzers.business_score import (
    calculate_business_score,
    classify_topics,
)
from trend_watch.analyzers.sentiment_signals import detect_demand_signals
from trend_watch.analyzers.clustering import cluster_topics
from trend_watch.analyzers.llm_analyzer import analyze_with_llm

# ── 报告输出 ──
from trend_watch.reporters.markdown_report import generate_daily_report, save_report
from trend_watch.reporters.email_sender import send_email
from trend_watch.reporters.feishu_sender import send_to_feishu
from trend_watch.reporters.notion_exporter import export_to_notion

# ── 存储 ──
from trend_watch.storage.jsonl_store import save_raw, load_raw, load_recent_raw, save_processed


logger: logging.Logger | None = None
TZ = timezone(timedelta(hours=8))


def load_config(config_path: str = "config.yaml") -> dict:
    """加载 YAML 配置文件。"""
    if not os.path.exists(config_path):
        sys.exit(f"配置文件不存在: {config_path}")

    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)

    # 加载 .env
    env_path = ".env"
    if os.path.exists(env_path):
        from dotenv import load_dotenv
        load_dotenv(env_path)

    return config


def load_keywords(file_path: str) -> list[str]:
    """加载关键词池。"""
    if not os.path.exists(file_path):
        logger.warning("关键词文件不存在: %s", file_path)
        return []

    keywords = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line and not line.startswith("#"):
                keywords.append(line)
    logger.info("加载关键词: %d 个", len(keywords))
    return keywords


def collect_all(config: dict, keywords: list[str] | None = None) -> list[dict]:
    """从所有启用的数据源采集数据。"""
    if keywords is None:
        keywords = []
    raw_items = []
    sources = config.get("sources", {})

    # 微博热搜
    if sources.get("weibo_hot", {}).get("enabled", False):
        try:
            items = collect_weibo_hot(sources["weibo_hot"])
            raw_items.extend(items)
            logger.info("微博: %d 条", len(items))
        except Exception as e:
            logger.error("微博采集异常: %s", e)

    # 小红书 CSV
    if sources.get("xiaohongshu_csv", {}).get("enabled", False):
        try:
            items = load_xiaohongshu_csv(sources["xiaohongshu_csv"])
            raw_items.extend(items)
            logger.info("小红书 CSV: %d 条", len(items))
        except Exception as e:
            logger.error("小红书 CSV 异常: %s", e)

    # 百度 CSV
    if sources.get("baidu_csv", {}).get("enabled", False):
        try:
            items = load_baidu_csv(sources["baidu_csv"])
            raw_items.extend(items)
            logger.info("百度 CSV: %d 条", len(items))
        except Exception as e:
            logger.error("百度 CSV 异常: %s", e)

    # 抖音 CSV
    if sources.get("douyin_csv", {}).get("enabled", False):
        try:
            items = load_douyin_csv(sources["douyin_csv"])
            raw_items.extend(items)
            logger.info("抖音 CSV: %d 条", len(items))
        except Exception as e:
            logger.error("抖音 CSV 异常: %s", e)

    # 小红书 RSS Hub / 百度搜索
    if sources.get("xiaohongshu_rsshub", {}).get("enabled", False):
        try:
            cfg = sources["xiaohongshu_rsshub"]
            items = collect_xiaohongshu(cfg)
            raw_items.extend(items)
            logger.info("小红书(RSS/搜索): %d 条", len(items))
        except Exception as e:
            logger.error("小红书采集异常: %s", e)

    # 抖音 RSS Hub（需 Cookie，默认关闭）
    if sources.get("douyin_rsshub", {}).get("enabled", False):
        try:
            cfg = sources["douyin_rsshub"]
            items = collect_douyin(cfg)
            raw_items.extend(items)
            logger.info("抖音(RSSHub): %d 条", len(items))
        except Exception as e:
            logger.error("抖音采集异常: %s", e)

    # RSS Hub 默认中文趋势路由
    if sources.get("rsshub_defaults", {}).get("enabled", False):
        try:
            cfg = sources["rsshub_defaults"]
            routes = cfg.get("routes", [])
            items = collect_rsshub_default(enabled_routes=routes if routes else None)
            raw_items.extend(items)
            logger.info("RSS Hub 默认路由: %d 条", len(items))
        except Exception as e:
            logger.error("RSS Hub 默认路由异常: %s", e)

    return raw_items


def process_pipeline(raw_items: list[dict], keywords: list[str]) -> list[dict]:
    """完整的处理流水线。"""
    if not raw_items:
        return []

    # 1. 清洗：去空值、去广告
    items = clean_items(raw_items)

    # 2. 标准化：统一字段
    items = normalize_items(items)

    # 3. 去重：合并相似内容
    items = deduplicate(items)

    # 4. 关键词匹配
    items = match_keywords(items, keywords)

    return items


def analyze_pipeline(
    items: list[dict],
    recent_items: list[dict],
    keywords: list[str],
    config: dict,
    date_str: str,
) -> list[dict]:
    """完整的分析流水线。"""
    if not items:
        return []

    # 构建话题特征
    topic_features = build_topic_features(items, recent_items, date_str)

    # 计算趋势分
    weights = config.get("scoring", {}).get("trend", None)
    topic_features = calculate_trend_score(topic_features, weights)

    # 计算商业化潜力
    topic_features = calculate_business_score(topic_features, keywords)

    # 识别需求信号
    topic_features = detect_demand_signals(topic_features)

    # 话题分类
    topic_features = classify_topics(topic_features)

    # 话题聚类
    topic_features = cluster_topics(topic_features)

    # LLM 分析（可选）
    if config.get("llm", {}).get("enabled", False):
        llm_results = analyze_with_llm(topic_features, config)
        if llm_results:
            # 将 LLM 分析结果合并到第一个话题
            topic_features[0]["llm_analysis"] = llm_results

    return topic_features


def deliver_report(
    report: str,
    topic_features: list[dict],
    date_str: str,
    config: dict,
) -> None:
    """发送报告到各个渠道。"""
    delivery = config.get("delivery", {})

    # 邮件
    if delivery.get("email", {}).get("enabled", False):
        try:
            send_email(report, date_str, config)
        except Exception as e:
            logger.error("邮件发送异常: %s", e)

    # 飞书
    if delivery.get("feishu", {}).get("enabled", False):
        try:
            send_to_feishu(report, date_str, config)
        except Exception as e:
            logger.error("飞书推送异常: %s", e)

    # Notion
    if delivery.get("notion", {}).get("enabled", False):
        try:
            export_to_notion(topic_features, date_str, config)
        except Exception as e:
            logger.error("Notion 导出异常: %s", e)


def main():
    """每日运行主流程。"""
    global logger

    # 0. 初始化
    config = load_config()
    logger = setup_logger(config.get("logs", {}).get("dir", "logs"))

    logger.info("=" * 60)
    logger.info("China Trend Watch 开始运行")

    date_str = today_str(config.get("project", {}).get("timezone", "Asia/Shanghai"))
    keywords_path = config.get("keywords", {}).get("path", "keywords.txt")

    # 1. 加载关键词
    keywords = load_keywords(keywords_path)

    # 2. 采集数据
    raw_items = collect_all(config, keywords)
    if not raw_items:
        logger.warning("未采集到任何数据，将生成空报告")

    # 3. 保存原始数据
    if raw_items:
        save_raw(raw_items, date_str)

    # 4. 读取最近 7 天数据
    dates = recent_dates(days=7, timezone=config.get("project", {}).get("timezone", "Asia/Shanghai"))
    recent_items = load_recent_raw(dates)

    # 5. 处理流水线
    processed_items = process_pipeline(raw_items, keywords)

    # 6. 保存处理后数据
    if processed_items:
        save_processed(processed_items, date_str)

    # 7. 分析流水线
    topic_features = analyze_pipeline(processed_items, recent_items, keywords, config, date_str)

    # 8. 生成日报
    report = generate_daily_report(topic_features, date_str, config)
    report_path = save_report(
        report,
        date_str,
        config.get("report", {}).get("output_dir", "reports/daily"),
    )

    # 9. 输出摘要
    top_topics = sorted(
        topic_features, key=lambda x: x.get("trend_score", 0), reverse=True
    )[:5]
    logger.info("今日 Top 5 话题:")
    for i, t in enumerate(top_topics, 1):
        logger.info(
            "  %d. %s (趋势分: %.1f, 商业化: %s)",
            i,
            t.get("topic", "-"),
            t.get("trend_score", 0),
            t.get("business_level", "-"),
        )

    # 10. 推送报告
    deliver_report(report, topic_features, date_str, config)

    logger.info("日报已生成: %s", report_path)
    logger.info("China Trend Watch 运行完成")
    logger.info("=" * 60)


if __name__ == "__main__":
    if not logger:
        logger = logging.getLogger("trend_watch")
    main()
