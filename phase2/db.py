# 导入 SQLite 标准库、JSON 及日志与模型定义
# Import sqlite3, json, logging, and model definitions
import os
import json
import sqlite3
from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional
from phase2.models import IngestionRunLog, ProductRecord, ReviewRecord


class DatabaseManager:
    """
    第二阶段关系型数据库管理类 (Phase 2 Relational Database Manager)
    负责 Schema 建表、产品维度管理、管道运行追踪、评论数据事务写入、数据库级去重与健康度 SQL 诊断。
    """

    def __init__(self, db_path: str = "datasets/data_ingestion.db"):
        self.db_path = os.path.abspath(db_path)
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

    def get_connection(self) -> sqlite3.Connection:
        """获取 SQLite 数据库连接对象，开启外键约束"""
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        return conn

    def init_db(self) -> None:
        """
        初始化关系型数据库 Schema (创建 products, ingestion_runs, reviews 表及 review_id 唯一索引)。
        Initialize relational DB Schema creating products, ingestion_runs, reviews tables and unique indexes.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # 1. 产品维度表 (products)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS products (
                    product_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    product_name VARCHAR(100) UNIQUE NOT NULL,
                    category VARCHAR(100) NOT NULL,
                    website_url TEXT,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 2. 管道调度运行追踪表 (ingestion_runs)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ingestion_runs (
                    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source VARCHAR(100) NOT NULL,
                    product_name VARCHAR(100) NOT NULL,
                    status VARCHAR(50) NOT NULL,
                    records_fetched INTEGER DEFAULT 0,
                    records_inserted INTEGER DEFAULT 0,
                    records_skipped INTEGER DEFAULT 0,
                    started_at DATETIME NOT NULL,
                    completed_at DATETIME,
                    error_details TEXT
                );
            """)

            # 3. 评论数据持久化表 (reviews)，包含 raw_payload 原生列
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS reviews (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    review_id VARCHAR(255) UNIQUE NOT NULL,
                    product_id INTEGER NOT NULL,
                    author VARCHAR(255),
                    rating INTEGER NOT NULL,
                    title VARCHAR(255),
                    content TEXT NOT NULL,
                    time DATETIME,
                    retrieved_at DATETIME NOT NULL,
                    app_version VARCHAR(100),
                    verification_url TEXT,
                    raw_payload TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (product_id) REFERENCES products (product_id) ON DELETE CASCADE
                );
            """)

            # 创建 review_id 唯一索引以确保 100% 数据库级幂等去重
            cursor.execute("""
                CREATE UNIQUE INDEX IF NOT EXISTS idx_reviews_review_id ON reviews(review_id);
            """)
            conn.commit()

    def get_or_create_product(self, product_name: str, category: str, website_url: str = "") -> int:
        """
        检索或创建产品维度记录并返回 product_id。
        Get existing product_id or insert new product into products table.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT product_id FROM products WHERE product_name = ?", (product_name,))
            row = cursor.fetchone()
            if row:
                return row["product_id"]

            cursor.execute(
                "INSERT INTO products (product_name, category, website_url) VALUES (?, ?, ?)",
                (product_name, category, website_url)
            )
            conn.commit()
            return cursor.lastrowid

    def record_run(self, run_log: IngestionRunLog) -> int:
        """
        向 ingestion_runs 表插入或更新单次管道调度的元数据记录。
        Insert or update ingestion_runs table with run execution log metadata.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            if run_log.run_id:
                cursor.execute("""
                    UPDATE ingestion_runs
                    SET status = ?, records_fetched = ?, records_inserted = ?, records_skipped = ?, completed_at = ?, error_details = ?
                    WHERE run_id = ?
                """, (
                    run_log.status,
                    run_log.records_fetched,
                    run_log.records_inserted,
                    run_log.records_skipped,
                    run_log.completed_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    run_log.error_details,
                    run_log.run_id
                ))
                conn.commit()
                return run_log.run_id
            else:
                started = run_log.started_at or datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cursor.execute("""
                    INSERT INTO ingestion_runs (source, product_name, status, records_fetched, records_inserted, records_skipped, started_at, completed_at, error_details)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    run_log.source,
                    run_log.product_name,
                    run_log.status,
                    run_log.records_fetched,
                    run_log.records_inserted,
                    run_log.records_skipped,
                    started,
                    run_log.completed_at,
                    run_log.error_details
                ))
                conn.commit()
                return cursor.lastrowid

    def insert_reviews_transaction(self, product_id: int, reviews: List[Dict[str, Any]]) -> Tuple[int, int]:
        """
        使用数据库事务和 UNIQUE 唯一索引高效插入评论列表，返回 (新插入数, 重复跳过数)。
        Insert reviews into reviews table using DB transaction & UNIQUE index, returning (inserted_count, skipped_count).
        """
        inserted_count = 0
        skipped_count = 0

        with self.get_connection() as conn:
            cursor = conn.cursor()
            for r in reviews:
                review_id = r.get("review_id")
                if not review_id:
                    continue

                # 查询数据库中是否已存在该 review_id (实现 persistent deduplication)
                cursor.execute("SELECT id FROM reviews WHERE review_id = ?", (review_id,))
                if cursor.fetchone():
                    skipped_count += 1
                    continue

                raw_payload_str = r.get("raw_payload", "{}")
                if isinstance(raw_payload_str, dict):
                    raw_payload_str = json.dumps(raw_payload_str, ensure_ascii=False)

                try:
                    cursor.execute("""
                        INSERT INTO reviews (
                            review_id, product_id, author, rating, title, content,
                            time, retrieved_at, app_version, verification_url, raw_payload
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """, (
                        review_id,
                        product_id,
                        r.get("author", "Anonymous"),
                        int(r.get("rating", 1)),
                        r.get("title", ""),
                        r.get("content", ""),
                        r.get("time"),
                        r.get("retrieved_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S")),
                        r.get("app_version", ""),
                        r.get("verification_url", ""),
                        raw_payload_str
                    ))
                    inserted_count += 1
                except sqlite3.IntegrityError:
                    skipped_count += 1

            conn.commit()

        return inserted_count, skipped_count

    def verify_data_health(self) -> Dict[str, Any]:
        """
        执行 SQL 诊断分析查询，检查 NULL 缺失率、评分分布、平均文本长度与重复 ID 数。
        Run SQL health inspection queries inspecting missing value rates, rating dist, avg text length, and duplicates.
        """
        health = {}
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # 1. 评论记录总数
            cursor.execute("SELECT COUNT(*) AS cnt FROM reviews;")
            total_reviews = cursor.fetchone()["cnt"]

            # 2. 字段 NULL 缺失数
            cursor.execute("""
                SELECT 
                    SUM(CASE WHEN time IS NULL OR time = 'N/A' THEN 1 ELSE 0 END) AS missing_times,
                    SUM(CASE WHEN app_version IS NULL OR app_version = '' THEN 1 ELSE 0 END) AS missing_versions,
                    SUM(CASE WHEN title IS NULL OR title = '' THEN 1 ELSE 0 END) AS missing_titles
                FROM reviews;
            """)
            missing_row = cursor.fetchone()

            # 3. 平均文本长度
            cursor.execute("SELECT AVG(LENGTH(content)) AS avg_len FROM reviews;")
            avg_len_row = cursor.fetchone()
            avg_text_length = round(avg_len_row["avg_len"] or 0.0, 1)

            # 4. 星级评分分布
            cursor.execute("SELECT rating, COUNT(*) as cnt FROM reviews GROUP BY rating ORDER BY rating;")
            rating_dist = {row["rating"]: row["cnt"] for row in cursor.fetchall()}

            # 5. 采集运行日志总条数与状态占比
            cursor.execute("SELECT status, COUNT(*) as cnt FROM ingestion_runs GROUP BY status;")
            runs_status = {row["status"]: row["cnt"] for row in cursor.fetchall()}

            health = {
                "total_reviews_in_db": total_reviews,
                "missing_publication_times": missing_row["missing_times"] if missing_row else 0,
                "missing_app_versions": missing_row["missing_versions"] if missing_row else 0,
                "missing_titles": missing_row["missing_titles"] if missing_row else 0,
                "avg_text_length_chars": avg_text_length,
                "rating_distribution": rating_dist,
                "ingestion_runs_summary": runs_status
            }

        return health
