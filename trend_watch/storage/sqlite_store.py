"""SQLite 存储模块（第二阶段升级用）。"""

import logging
import sqlite3
import os
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

SCHEMA = """
CREATE TABLE IF NOT EXISTS raw_items (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    source TEXT NOT NULL,
    platform TEXT NOT NULL,
    keyword TEXT,
    title TEXT NOT NULL,
    content TEXT,
    rank INTEGER,
    heat INTEGER,
    likes INTEGER,
    comments INTEGER,
    shares INTEGER,
    url TEXT,
    collected_at TEXT NOT NULL,
    date TEXT NOT NULL,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS topic_features (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    topic TEXT NOT NULL,
    date TEXT NOT NULL,
    mentions INTEGER DEFAULT 0,
    avg_heat REAL DEFAULT 0,
    avg_rank REAL DEFAULT 99,
    trend_score REAL DEFAULT 0,
    business_score REAL DEFAULT 0,
    business_level TEXT DEFAULT '未评估',
    topic_type TEXT DEFAULT '未分类',
    active_days INTEGER DEFAULT 0,
    cross_platform_count INTEGER DEFAULT 0,
    demand_strength REAL DEFAULT 0,
    demand_level TEXT DEFAULT '无明显需求',
    platforms TEXT,
    cluster_id INTEGER,
    created_at TEXT DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_raw_date ON raw_items(date);
CREATE INDEX IF NOT EXISTS idx_topic_date ON topic_features(date);
CREATE INDEX IF NOT EXISTS idx_topic_score ON topic_features(trend_score DESC);
"""


def init_db(db_path: str = "data/trend_watch.db") -> sqlite3.Connection:
    """初始化 SQLite 数据库，创建表结构。"""
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA)
    conn.commit()
    logger.info("SQLite 数据库初始化完成: %s", db_path)
    return conn


def insert_raw_items(conn: sqlite3.Connection, items: list[dict]) -> int:
    """批量插入原始数据。"""
    conn.executemany(
        """INSERT INTO raw_items
        (source, platform, keyword, title, content, rank, heat,
         likes, comments, shares, url, collected_at, date)
        VALUES (:source, :platform, :keyword, :title, :content, :rank, :heat,
                :likes, :comments, :shares, :url, :collected_at, :date)""",
        items,
    )
    conn.commit()
    return conn.total_changes


def insert_topic_features(conn: sqlite3.Connection, features: list[dict]) -> int:
    """批量插入话题特征。"""
    for feat in features:
        conn.execute(
            """INSERT INTO topic_features
            (topic, date, mentions, avg_heat, avg_rank, trend_score,
             business_score, business_level, topic_type, active_days,
             cross_platform_count, demand_strength, demand_level,
             platforms, cluster_id)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                feat.get("topic", ""),
                datetime.now().strftime("%Y-%m-%d"),
                feat.get("mentions", 0),
                feat.get("avg_heat", 0),
                feat.get("avg_rank", 99),
                feat.get("trend_score", 0),
                feat.get("business_score", 0),
                feat.get("business_level", ""),
                feat.get("topic_type", ""),
                feat.get("active_days", 0),
                feat.get("cross_platform_count", 0),
                feat.get("demand_strength", 0),
                feat.get("demand_level", ""),
                ", ".join(feat.get("platforms", [])),
                feat.get("cluster_id"),
            ),
        )
    conn.commit()
    return conn.total_changes
