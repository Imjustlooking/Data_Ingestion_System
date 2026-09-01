# 导入 SQLite 标准库、JSON 及日志与模型定义
# Import sqlite3, json, logging, and model definitions
import os
import json
import sqlite3
from datetime import datetime
from typing import Dict, Any, List, Tuple, Optional
from phase2.models import (
    IngestionRunLog, RunTargetLog, AppRecord, RawReviewRecord,
    ReviewRecord, CollectionErrorLog
)


from contextlib import contextmanager


class DatabaseManager:
    """
    第二阶段 6 表正规化关系型数据库管理类 (Phase 2 6-Table Relational Database Manager)
    负责 Schema 建表、应用维度注册、全局与目标粒度运行追踪、原始多轮观测流水与规范清洗数据事务写入及健康诊断。
    """

    def __init__(self, db_path: str = "datasets/data_ingestion.db"):
        self.db_path = os.path.abspath(db_path)
        os.makedirs(os.path.dirname(self.db_path), exist_ok=True)

    @contextmanager
    def get_connection(self):
        """
        获取 SQLite 数据库连接上下文管理器，开启外键约束并在退出上下文时自动安全关闭。
        Get SQLite database connection context manager with foreign keys enabled and auto-closing.
        """
        conn = sqlite3.connect(self.db_path)
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.row_factory = sqlite3.Row
        try:
            yield conn
        finally:
            conn.close()

    def init_db(self) -> None:
        """
        初始化 6 表正规化关系型 Schema 及索引。
        Initialize 6-table relational schema with indexes & audit logs.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # 1. 应用维度注册表 (apps)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS apps (
                    app_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    app_name VARCHAR(100) UNIQUE NOT NULL,
                    category VARCHAR(100) NOT NULL,
                    play_package_id VARCHAR(255),
                    apple_app_id VARCHAR(100),
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP
                );
            """)

            # 2. 管道全局调度运行历史表 (ingestion_runs)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS ingestion_runs (
                    run_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    status VARCHAR(50) NOT NULL,
                    total_fetched INTEGER DEFAULT 0,
                    total_inserted INTEGER DEFAULT 0,
                    total_updated INTEGER DEFAULT 0,
                    total_skipped INTEGER DEFAULT 0,
                    total_failed INTEGER DEFAULT 0,
                    started_at DATETIME NOT NULL,
                    completed_at DATETIME,
                    triggered_by VARCHAR(100) DEFAULT 'CLI',
                    source VARCHAR(100) DEFAULT 'Multi-Source',
                    product_name VARCHAR(100) DEFAULT 'All Apps',
                    records_fetched INTEGER DEFAULT 0,
                    records_inserted INTEGER DEFAULT 0,
                    records_updated INTEGER DEFAULT 0,
                    records_skipped INTEGER DEFAULT 0,
                    error_details TEXT
                );
            """)

            # 3. 目标粒度调度执行表 (run_targets)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS run_targets (
                    target_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    app_id INTEGER NOT NULL,
                    source VARCHAR(100) NOT NULL,
                    status VARCHAR(50) NOT NULL,
                    fetched_count INTEGER DEFAULT 0,
                    inserted_count INTEGER DEFAULT 0,
                    updated_count INTEGER DEFAULT 0,
                    skipped_count INTEGER DEFAULT 0,
                    started_at DATETIME NOT NULL,
                    completed_at DATETIME,
                    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id) ON DELETE CASCADE,
                    FOREIGN KEY (app_id) REFERENCES apps (app_id) ON DELETE CASCADE
                );
            """)

            # 4. 原生 Payload 多轮观测流水表 (raw_reviews - Full Observation History)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS raw_reviews (
                    raw_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    target_id INTEGER,
                    review_id VARCHAR(255) NOT NULL,
                    raw_json TEXT NOT NULL,
                    retrieved_at DATETIME NOT NULL,
                    FOREIGN KEY (target_id) REFERENCES run_targets (target_id) ON DELETE SET NULL
                );
            """)

            # 5. 标准化清洗评论数据表 (normalized_reviews - Target-Scoped Canonical Uniqueness & Modification In-place Update)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS normalized_reviews (
                    review_id_pk INTEGER PRIMARY KEY AUTOINCREMENT,
                    app_id INTEGER NOT NULL,
                    source VARCHAR(100) NOT NULL,
                    review_id VARCHAR(255) NOT NULL,
                    raw_id INTEGER,
                    author VARCHAR(255),
                    rating INTEGER NOT NULL,
                    title VARCHAR(255) DEFAULT '',
                    content TEXT NOT NULL,
                    time DATETIME,
                    retrieved_at DATETIME NOT NULL,
                    app_version VARCHAR(100) DEFAULT '',
                    verification_url TEXT DEFAULT '',
                    updated_at DATETIME,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    CONSTRAINT uq_app_source_review UNIQUE (app_id, source, review_id),
                    FOREIGN KEY (raw_id) REFERENCES raw_reviews (raw_id) ON DELETE SET NULL,
                    FOREIGN KEY (app_id) REFERENCES apps (app_id) ON DELETE CASCADE
                );
            """)

            # 6. 异常与错误审计日志表 (collection_errors)
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS collection_errors (
                    error_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    run_id INTEGER NOT NULL,
                    target_id INTEGER,
                    source VARCHAR(100) NOT NULL,
                    app_name VARCHAR(100) NOT NULL,
                    status VARCHAR(50) NOT NULL,
                    error_details TEXT NOT NULL,
                    logged_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    FOREIGN KEY (run_id) REFERENCES ingestion_runs (run_id) ON DELETE CASCADE
                );
            """)

            # 检查并平滑迁移 raw_reviews 表约束 (移除旧的全局 UNIQUE(review_id) 约束以支持多轮观测流水)
            cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='raw_reviews';")
            raw_tbl_row = cursor.fetchone()
            if raw_tbl_row and ("UNIQUE" in raw_tbl_row["sql"] or "unique" in raw_tbl_row["sql"].lower()):
                cursor.execute("DROP VIEW IF EXISTS reviews;")
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS raw_reviews_migrated (
                        raw_id INTEGER PRIMARY KEY AUTOINCREMENT,
                        target_id INTEGER,
                        review_id VARCHAR(255) NOT NULL,
                        raw_json TEXT NOT NULL,
                        retrieved_at DATETIME NOT NULL,
                        FOREIGN KEY (target_id) REFERENCES run_targets (target_id) ON DELETE SET NULL
                    );
                """)
                cursor.execute("INSERT OR IGNORE INTO raw_reviews_migrated SELECT * FROM raw_reviews;")
                cursor.execute("DROP TABLE raw_reviews;")
                cursor.execute("ALTER TABLE raw_reviews_migrated RENAME TO raw_reviews;")

            # 检查并平滑迁移 normalized_reviews 唯一性约束至 (app_id, source, review_id) Target 作用域
            cursor.execute("SELECT sql FROM sqlite_master WHERE type='table' AND name='normalized_reviews';")
            norm_tbl_row = cursor.fetchone()
            if norm_tbl_row and ("uq_app_source_review" not in norm_tbl_row["sql"]):
                cursor.execute("DROP VIEW IF EXISTS reviews;")
                cursor.execute("""
                    CREATE TABLE IF NOT EXISTS normalized_reviews_migrated (
                        review_id_pk INTEGER PRIMARY KEY AUTOINCREMENT,
                        app_id INTEGER NOT NULL,
                        source VARCHAR(100) NOT NULL,
                        review_id VARCHAR(255) NOT NULL,
                        raw_id INTEGER,
                        author VARCHAR(255),
                        rating INTEGER NOT NULL,
                        title VARCHAR(255) DEFAULT '',
                        content TEXT NOT NULL,
                        time DATETIME,
                        retrieved_at DATETIME NOT NULL,
                        app_version VARCHAR(100) DEFAULT '',
                        verification_url TEXT DEFAULT '',
                        updated_at DATETIME,
                        created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                        CONSTRAINT uq_app_source_review UNIQUE (app_id, source, review_id),
                        FOREIGN KEY (raw_id) REFERENCES raw_reviews (raw_id) ON DELETE SET NULL,
                        FOREIGN KEY (app_id) REFERENCES apps (app_id) ON DELETE CASCADE
                    );
                """)
                cursor.execute("""
                    INSERT OR IGNORE INTO normalized_reviews_migrated (
                        review_id_pk, app_id, source, review_id, raw_id, author, rating, title,
                        content, time, retrieved_at, app_version, verification_url, created_at
                    )
                    SELECT review_id_pk, app_id, source, review_id, raw_id, author, rating, title,
                           content, time, retrieved_at, app_version, verification_url, created_at
                    FROM normalized_reviews;
                """)
                cursor.execute("DROP TABLE normalized_reviews;")
                cursor.execute("ALTER TABLE normalized_reviews_migrated RENAME TO normalized_reviews;")

            # 检查 normalized_reviews 是否需要热更新增加 source 和 updated_at 字段
            cursor.execute("PRAGMA table_info(normalized_reviews);")
            norm_columns = [col["name"] for col in cursor.fetchall()]
            if norm_columns and "source" not in norm_columns:
                cursor.execute("ALTER TABLE normalized_reviews ADD COLUMN source VARCHAR(100) DEFAULT 'Google Play Store';")
            if norm_columns and "updated_at" not in norm_columns:
                cursor.execute("ALTER TABLE normalized_reviews ADD COLUMN updated_at DATETIME DEFAULT NULL;")

            # 检查 ingestion_runs 是否需要热更新增加 total_updated / records_updated 字段
            cursor.execute("PRAGMA table_info(ingestion_runs);")
            run_columns = [col["name"] for col in cursor.fetchall()]
            if run_columns and "total_updated" not in run_columns:
                cursor.execute("ALTER TABLE ingestion_runs ADD COLUMN total_updated INTEGER DEFAULT 0;")
            if run_columns and "records_updated" not in run_columns:
                cursor.execute("ALTER TABLE ingestion_runs ADD COLUMN records_updated INTEGER DEFAULT 0;")

            # 检查 run_targets 是否需要热更新增加 updated_count 字段
            cursor.execute("PRAGMA table_info(run_targets);")
            target_columns = [col["name"] for col in cursor.fetchall()]
            if target_columns and "updated_count" not in target_columns:
                cursor.execute("ALTER TABLE run_targets ADD COLUMN updated_count INTEGER DEFAULT 0;")

            # 确保 raw_reviews 索引为非唯一索引 (Ensure raw_reviews index is non-unique for multi-run lineage)
            try:
                cursor.execute("DROP INDEX IF EXISTS idx_raw_reviews_review_id;")
                cursor.execute("DROP INDEX IF EXISTS idx_normalized_reviews_source_rev_id;")
                cursor.execute("DROP INDEX IF EXISTS idx_normalized_reviews_review_id;")
            except Exception:
                pass

            # 索引建立以保证高吞吐查询与 Target 粒度复合去重 (Indexes declaration)
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_raw_reviews_review_id ON raw_reviews(review_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_raw_reviews_target_id ON raw_reviews(target_id);")
            cursor.execute("CREATE UNIQUE INDEX IF NOT EXISTS idx_normalized_reviews_app_source_rev_id ON normalized_reviews(app_id, source, review_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_normalized_reviews_app_id ON normalized_reviews(app_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_run_targets_run_id ON run_targets(run_id);")
            cursor.execute("CREATE INDEX IF NOT EXISTS idx_collection_errors_run_id ON collection_errors(run_id);")

            # 向后兼容视图构建 (Compatibility Views for legacy tests referencing products/reviews)
            try:
                cursor.execute("DROP VIEW IF EXISTS products;")
                cursor.execute("DROP TABLE IF EXISTS products;")
            except Exception:
                pass

            cursor.execute("""
                CREATE VIEW IF NOT EXISTS products AS
                SELECT app_id AS product_id, app_name AS product_name, category, '' AS website_url, created_at
                FROM apps;
            """)

            try:
                cursor.execute("DROP VIEW IF EXISTS reviews;")
                cursor.execute("DROP TABLE IF EXISTS reviews;")
            except Exception:
                pass

            cursor.execute("""
                CREATE VIEW IF NOT EXISTS reviews AS
                SELECT 
                    n.review_id_pk AS id,
                    n.source,
                    n.review_id,
                    n.app_id AS product_id,
                    n.author,
                    n.rating,
                    n.title,
                    n.content,
                    n.time,
                    n.retrieved_at,
                    n.app_version,
                    n.verification_url,
                    n.updated_at,
                    COALESCE(r.raw_json, '{}') AS raw_payload,
                    n.created_at
                FROM normalized_reviews n
                LEFT JOIN raw_reviews r ON n.raw_id = r.raw_id;
            """)

            conn.commit()

    def get_or_create_app(self, app_name: str, category: str, play_package_id: str = "", apple_app_id: str = "") -> int:
        """
        检索或注册应用维度记录并返回 app_id。
        Retrieve or register application dimension record and return app_id.
        """
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT app_id FROM apps WHERE app_name = ?", (app_name,))
            row = cursor.fetchone()
            if row:
                # 更新包名信息 (Update package IDs if missing)
                if play_package_id or apple_app_id:
                    cursor.execute("""
                        UPDATE apps
                        SET play_package_id = COALESCE(NULLIF(?, ''), play_package_id),
                            apple_app_id = COALESCE(NULLIF(?, ''), apple_app_id)
                        WHERE app_id = ?
                    """, (play_package_id, apple_app_id, row["app_id"]))
                    conn.commit()
                return row["app_id"]

            cursor.execute(
                "INSERT INTO apps (app_name, category, play_package_id, apple_app_id) VALUES (?, ?, ?, ?)",
                (app_name, category, play_package_id, apple_app_id)
            )
            conn.commit()
            return cursor.lastrowid

    def get_or_create_product(self, product_name: str, category: str, website_url: str = "") -> int:
        """向后兼容接口：检索或创建应用 (Backward compatibility alias)"""
        return self.get_or_create_app(product_name, category)

    def start_ingestion_run(self, triggered_by: str = "CLI") -> int:
        """
        创建新的管道调度运行记录，返回 run_id。
        Start new pipeline execution run log and return run_id.
        """
        started = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO ingestion_runs (status, started_at, triggered_by)
                VALUES ('RUNNING', ?, ?)
            """, (started, triggered_by))
            conn.commit()
            return cursor.lastrowid

    def complete_ingestion_run(self, run_id: int, status: str, fetched: int, inserted: int, skipped: int, failed: int = 0, updated: int = 0, error_details: str = None) -> None:
        """
        完成并更新管道调度运行历史记录（含变更更新数）。
        Complete and update global ingestion run log statistics including updated count.
        """
        completed = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE ingestion_runs
                SET status = ?, total_fetched = ?, total_inserted = ?, total_updated = ?, total_skipped = ?, total_failed = ?,
                    records_fetched = ?, records_inserted = ?, records_updated = ?, records_skipped = ?,
                    completed_at = ?, error_details = ?
                WHERE run_id = ?
            """, (status, fetched, inserted, updated, skipped, failed, fetched, inserted, updated, skipped, completed, error_details, run_id))
            conn.commit()

    def record_run(self, run_log: IngestionRunLog) -> int:
        """向后兼容接口：记录/更新运行历史 (Backward compatibility API)"""
        if run_log.run_id:
            self.complete_ingestion_run(
                run_log.run_id, run_log.status,
                run_log.records_fetched or run_log.total_fetched,
                run_log.records_inserted or run_log.total_inserted,
                run_log.records_skipped or run_log.total_skipped,
                run_log.total_failed,
                run_log.records_updated or run_log.total_updated,
                run_log.error_details
            )
            return run_log.run_id
        else:
            rid = self.start_ingestion_run(run_log.triggered_by or "CLI")
            self.complete_ingestion_run(
                rid, run_log.status,
                run_log.records_fetched or run_log.total_fetched,
                run_log.records_inserted or run_log.total_inserted,
                run_log.records_skipped or run_log.total_skipped,
                run_log.total_failed,
                run_log.records_updated or run_log.total_updated,
                run_log.error_details
            )
            return rid

    def start_run_target(self, run_id: int, app_id: int, source: str) -> int:
        """
        创建应用目标粒度的调度子项，返回 target_id。
        Start run target entry for app-store pair and return target_id.
        """
        started = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO run_targets (run_id, app_id, source, status, started_at)
                VALUES (?, ?, ?, 'RUNNING', ?)
            """, (run_id, app_id, source, started))
            conn.commit()
            return cursor.lastrowid

    def complete_run_target(self, target_id: int, status: str, fetched: int, inserted: int, skipped: int, updated: int = 0) -> None:
        """
        更新完成目标粒度的调度执行结果（含变更更新数）。
        Complete target execution status and statistics counts including updated count.
        """
        completed = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                UPDATE run_targets
                SET status = ?, fetched_count = ?, inserted_count = ?, updated_count = ?, skipped_count = ?, completed_at = ?
                WHERE target_id = ?
            """, (status, fetched, inserted, updated, skipped, completed, target_id))
            conn.commit()

    def log_collection_error(self, run_id: int, target_id: Optional[int], source: str, app_name: str, status: str, error_details: str) -> int:
        """
        向 collection_errors 表写入异常审计日志，保留诊断记录。
        Insert collection error log audit entry for empty or failed runs.
        """
        logged_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        with self.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("""
                INSERT INTO collection_errors (run_id, target_id, source, app_name, status, error_details, logged_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (run_id, target_id, source, app_name, status, error_details, logged_at))
            conn.commit()
            return cursor.lastrowid

    def insert_reviews_transaction(self, app_id_or_product_id: int, reviews: List[Dict[str, Any]], target_id: Optional[int] = None) -> Tuple[int, int, int]:
        """
        双表数据事务写入与变更检测 (raw_reviews 多轮观测流水 + normalized_reviews 权威规范表)。
        支持 Target 粒度复合唯一约束 (app_id, source, review_id)。
        - 每次抓取 100% 写入 raw_reviews 记录观测流水；
        - 若已有评论字段发生变更（评分、内容、标题、版本），执行原地更新并记录 updated_at；
        - 若已有评论未发生变更，跳过更新计入 skipped_count；
        - 若为新评论，插入 normalized_reviews 计入 inserted_count。
        返回三元组: (inserted_count, updated_count, skipped_count)。
        
        Dual-table transaction loader inserting raw observations & canonical reviews.
        Supports target-scoped uniqueness (app_id, source, review_id) and in-place modification updates.
        Returns: (inserted_count, updated_count, skipped_count).
        """
        inserted_count = 0
        updated_count = 0
        skipped_count = 0

        with self.get_connection() as conn:
            cursor = conn.cursor()
            for r in reviews:
                review_id = r.get("review_id")
                if not review_id:
                    continue

                source = r.get("source") or r.get("store") or "Unknown"

                raw_payload_str = r.get("raw_payload", "{}")
                if isinstance(raw_payload_str, dict):
                    raw_payload_str = json.dumps(raw_payload_str, ensure_ascii=False)

                retrieved_at = r.get("retrieved_at", datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

                # 1. 每次抓取到的观测记录均写入 raw_reviews 表，完整保留多轮观测流水
                # 1. Always record the raw observation into raw_reviews, preserving multi-run observation history
                cursor.execute("""
                    INSERT INTO raw_reviews (target_id, review_id, raw_json, retrieved_at)
                    VALUES (?, ?, ?, ?)
                """, (target_id, review_id, raw_payload_str, retrieved_at))
                raw_id = cursor.lastrowid

                # 提取新抓取的清洗后字段以供比对
                # Extract cleaned candidate fields for change detection
                new_author = r.get("author", "Anonymous")
                new_rating = int(r.get("rating", 1))
                new_title = r.get("title", "") or ""
                new_content = r.get("content", "") or ""
                new_app_version = r.get("app_version", "") or ""
                new_verification_url = r.get("verification_url", "") or ""
                new_time = r.get("time")

                # 2. 基于 (app_id, source, review_id) 检查 normalized_reviews 中是否已存在相同规范评论
                # 2. Check if (app_id, source, review_id) already exists in canonical normalized_reviews table
                cursor.execute("""
                    SELECT review_id_pk, author, rating, title, content, app_version, verification_url
                    FROM normalized_reviews
                    WHERE app_id = ? AND source = ? AND review_id = ?
                """, (app_id_or_product_id, source, review_id))
                existing_row = cursor.fetchone()

                if existing_row:
                    # 检查内容、评分、标题、版本号等是否发生任何变更
                    # Check if rating, content, title, app_version, or author has changed
                    is_changed = (
                        existing_row["rating"] != new_rating or
                        existing_row["content"] != new_content or
                        (existing_row["title"] or "") != new_title or
                        (existing_row["app_version"] or "") != new_app_version or
                        (existing_row["author"] or "") != new_author
                    )

                    if is_changed:
                        # 执行原地更新，更新最新字段值，并将 raw_id 指向最新观测，记录 updated_at
                        # Perform in-place update with updated_at timestamp & pointer to latest raw_id observation
                        updated_now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                        cursor.execute("""
                            UPDATE normalized_reviews
                            SET raw_id = ?, author = ?, rating = ?, title = ?, content = ?,
                                app_version = ?, verification_url = ?, updated_at = ?
                            WHERE review_id_pk = ?
                        """, (
                            raw_id, new_author, new_rating, new_title, new_content,
                            new_app_version, new_verification_url, updated_now,
                            existing_row["review_id_pk"]
                        ))
                        updated_count += 1
                    else:
                        # 字段完全无变化，判定为未变更的完全重复，跳过更新
                        # Completely unchanged duplicate, skip update
                        skipped_count += 1
                    continue

                try:
                    # 3. 新评论入库插入 normalized_reviews 表
                    # 3. Insert new canonical review into normalized_reviews table
                    cursor.execute("""
                        INSERT INTO normalized_reviews (
                            app_id, source, review_id, raw_id, author, rating, title, content,
                            time, retrieved_at, app_version, verification_url, updated_at
                        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, NULL)
                    """, (
                        app_id_or_product_id,
                        source,
                        review_id,
                        raw_id,
                        new_author,
                        new_rating,
                        new_title,
                        new_content,
                        new_time,
                        retrieved_at,
                        new_app_version,
                        new_verification_url
                    ))
                    inserted_count += 1
                except sqlite3.IntegrityError:
                    skipped_count += 1

            conn.commit()

        return inserted_count, updated_count, skipped_count

    def verify_data_health(self) -> Dict[str, Any]:
        """
        执行 SQL 诊断分析查询，检查 6 表数据量、缺失率、评分分布、运行历史与错误审计。
        Run SQL health diagnostic queries over the 6 normalized tables.
        """
        health = {}
        with self.get_connection() as conn:
            cursor = conn.cursor()

            # 1. 各表记录数汇总 (Table row counts)
            cursor.execute("SELECT COUNT(*) AS cnt FROM apps;")
            apps_cnt = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) AS cnt FROM normalized_reviews;")
            total_reviews = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) AS cnt FROM raw_reviews;")
            raw_cnt = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) AS cnt FROM ingestion_runs;")
            runs_cnt = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) AS cnt FROM run_targets;")
            targets_cnt = cursor.fetchone()["cnt"]

            cursor.execute("SELECT COUNT(*) AS cnt FROM collection_errors;")
            errors_cnt = cursor.fetchone()["cnt"]

            # 2. 字段 NULL 缺失数与更新数统计
            cursor.execute("""
                SELECT 
                    SUM(CASE WHEN time IS NULL OR time = 'N/A' THEN 1 ELSE 0 END) AS missing_times,
                    SUM(CASE WHEN app_version IS NULL OR app_version = '' THEN 1 ELSE 0 END) AS missing_versions,
                    SUM(CASE WHEN title IS NULL OR title = '' THEN 1 ELSE 0 END) AS missing_titles,
                    SUM(CASE WHEN updated_at IS NOT NULL THEN 1 ELSE 0 END) AS total_updated_reviews
                FROM normalized_reviews;
            """)
            missing_row = cursor.fetchone()

            # 3. 平均文本长度
            cursor.execute("SELECT AVG(LENGTH(content)) AS avg_len FROM normalized_reviews;")
            avg_len_row = cursor.fetchone()
            avg_text_length = round(avg_len_row["avg_len"] or 0.0, 1)

            # 4. 星级评分分布
            cursor.execute("SELECT rating, COUNT(*) as cnt FROM normalized_reviews GROUP BY rating ORDER BY rating;")
            rating_dist = {row["rating"]: row["cnt"] for row in cursor.fetchall()}

            # 5. 全局调度状态占比
            cursor.execute("SELECT status, COUNT(*) as cnt FROM ingestion_runs GROUP BY status;")
            runs_status = {row["status"]: row["cnt"] for row in cursor.fetchall()}

            health = {
                "registered_apps_count": apps_cnt,
                "total_reviews_in_db": total_reviews,
                "total_updated_reviews": (missing_row["total_updated_reviews"] if missing_row and missing_row["total_updated_reviews"] is not None else 0),
                "raw_payloads_count": raw_cnt,
                "total_ingestion_runs": runs_cnt,
                "run_targets_count": targets_cnt,
                "collection_errors_count": errors_cnt,
                "missing_publication_times": (missing_row["missing_times"] if missing_row and missing_row["missing_times"] is not None else 0),
                "missing_app_versions": (missing_row["missing_versions"] if missing_row and missing_row["missing_versions"] is not None else 0),
                "missing_titles": (missing_row["missing_titles"] if missing_row and missing_row["missing_titles"] is not None else 0),
                "avg_text_length_chars": avg_text_length,
                "rating_distribution": rating_dist,
                "ingestion_runs_summary": runs_status
            }

        return health
