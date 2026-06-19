"""JSONL 文件存储：原始数据的追加写入和读取。"""

import json
import os
from pathlib import Path
from typing import Any


def save_raw(items: list[dict], date_str: str, data_dir: str = "data/raw") -> str:
    """追加写入原始数据到 JSONL 文件。"""
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    file_path = os.path.join(data_dir, f"raw_{date_str}.jsonl")
    with open(file_path, "a", encoding="utf-8") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    return file_path


def load_raw(date_str: str, data_dir: str = "data/raw") -> list[dict]:
    """读取某一天的原始 JSONL 数据。"""
    file_path = os.path.join(data_dir, f"raw_{date_str}.jsonl")
    if not os.path.exists(file_path):
        return []
    items = []
    with open(file_path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    items.append(json.loads(line))
                except json.JSONDecodeError:
                    continue
    return items


def load_recent_raw(dates: list[str], data_dir: str = "data/raw") -> list[dict]:
    """读取最近多天的原始数据。"""
    all_items = []
    for d in dates:
        all_items.extend(load_raw(d, data_dir))
    return all_items


def save_processed(items: list[dict], date_str: str, data_dir: str = "data/processed") -> str:
    """保存处理后的数据为 JSONL。"""
    Path(data_dir).mkdir(parents=True, exist_ok=True)
    file_path = os.path.join(data_dir, f"topics_{date_str}.jsonl")
    with open(file_path, "w", encoding="utf-8") as f:
        for item in items:
            f.write(json.dumps(item, ensure_ascii=False) + "\n")
    return file_path
