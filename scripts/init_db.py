#!/usr/bin/env python3
"""初始化 SQLite 数据库。"""

import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from trend_watch.storage.sqlite_store import init_db

if __name__ == "__main__":
    db_path = sys.argv[1] if len(sys.argv) > 1 else "data/trend_watch.db"
    conn = init_db(db_path)
    print(f"数据库已创建: {db_path}")
    conn.close()
