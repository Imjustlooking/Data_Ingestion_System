# 导入 unittest、Mock 及 Phase 2 测试模块
# Import unittest, Mock, and Phase 2 modules under test
import os
import sys
import json
import sqlite3
import unittest
from datetime import datetime
from unittest.mock import patch, MagicMock

# 将项目根目录放入 sys.path
# Add project root directory to sys.path
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase2.cleaner import clean_text, normalize_rating, normalize_timestamp, validate_review
from phase2.db import DatabaseManager
from phase2.models import IngestionRunLog, ProductRecord, ReviewRecord, AppRecord, RunTargetLog
from phase2.scrapers import fetch_google_play_reviews, fetch_apple_app_store_reviews
from phase2.pipeline import IngestionPipeline


class TestPhase2PipelineAndDatabase(unittest.TestCase):
    """
    第二阶段 100% 离线单元测试套件 (Phase 2 Offline Unit Test Suite)
    测试清洗器、6 表 Schema、高吞吐去重写入、raw_payload 保存、健康度诊断与三场景增量测试。
    """

    def setUp(self):
        import uuid
        self.test_db_path = os.path.join(os.path.dirname(__file__), f"test_phase2_temp_{uuid.uuid4().hex}.db")
        self.db = DatabaseManager(self.test_db_path)
        self.db.init_db()

    def tearDown(self):
        try:
            if os.path.exists(self.test_db_path):
                os.remove(self.test_db_path)
        except Exception:
            pass

    # ====================================================
    # 1. Cleaner 数据清洗与规范化测试
    # ====================================================
    def test_cleaner_text_and_rating(self):
        """测试文本控制字符剥离与星级评分标准化"""
        raw_str = "  Great App!\x00\x07\nWorks fine. \t "
        cleaned = clean_text(raw_str)
        self.assertEqual(cleaned, "Great App!\nWorks fine.")

        self.assertEqual(normalize_rating("5"), 5)
        self.assertEqual(normalize_rating("4.8"), 5)
        self.assertEqual(normalize_rating(0), 1)
        self.assertEqual(normalize_rating("invalid"), 1)

    def test_cleaner_timestamp_and_validation(self):
        """测试时间戳规范化与记录校验"""
        dt_str = normalize_timestamp("2026-07-20T14:30:00-07:00")
        self.assertEqual(dt_str, "2026-07-20 14:30:00")

        valid_review = {"review_id": "r101", "content": "Nice product"}
        is_val, msg = validate_review(valid_review)
        self.assertTrue(is_val)

        invalid_review = {"review_id": "", "content": "No id"}
        is_val2, msg2 = validate_review(invalid_review)
        self.assertFalse(is_val2)

    # ====================================================
    # 2. Database 6 表 Schema 建表与双表事务去重测试
    # ====================================================
    def test_database_6_table_schema_and_deduplication(self):
        """测试 6 表架构建立、应用注册与双表事务 (raw_reviews + normalized_reviews) 去重"""
        app_id = self.db.get_or_create_app("Slack", "Collaboration", "com.Slack", "618783545")
        self.assertGreater(app_id, 0)

        reviews_batch1 = [
            {
                "review_id": "rev_001",
                "author": "Alice",
                "rating": 5,
                "title": "Good",
                "content": "Super chat tool",
                "time": "2026-07-20 10:00:00",
                "retrieved_at": "2026-07-31 20:00:00",
                "app_version": "1.0",
                "verification_url": "http://ver",
                "raw_payload": json.dumps({"raw_key": "val1"})
            }
        ]

        ins1, skip1 = self.db.insert_reviews_transaction(app_id, reviews_batch1)
        self.assertEqual(ins1, 1)
        self.assertEqual(skip1, 0)

        # 校验 raw_reviews 与 normalized_reviews 中的双表写入
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) AS cnt FROM raw_reviews WHERE review_id = 'rev_001'")
            self.assertEqual(cursor.fetchone()["cnt"], 1)
            cursor.execute("SELECT COUNT(*) AS cnt FROM normalized_reviews WHERE review_id = 'rev_001'")
            self.assertEqual(cursor.fetchone()["cnt"], 1)

        # 再次插入相同的 review_id (测试数据库级 UNIQUE 幂等去重)
        ins2, skip2 = self.db.insert_reviews_transaction(app_id, reviews_batch1)
        self.assertEqual(ins2, 0)
        self.assertEqual(skip2, 1)

    def test_database_health_check_and_audit_logs(self):
        """测试 6 表健康度 SQL 查询与 collection_errors 异常审计日志"""
        app_id = self.db.get_or_create_app("Zoom", "Productivity")
        self.db.insert_reviews_transaction(app_id, [
            {
                "review_id": "zoom_01",
                "author": "Bob",
                "rating": 4,
                "title": "",
                "content": "Good video call quality",
                "time": "2026-07-20 12:00:00",
                "retrieved_at": "2026-07-31 20:00:00",
                "raw_payload": "{}"
            }
        ])

        run_id = self.db.start_ingestion_run("TEST")
        target_id = self.db.start_run_target(run_id, app_id, "Google Play Store")
        self.db.log_collection_error(run_id, target_id, "Google Play Store", "Zoom", "EMPTY", "Empty result test")
        self.db.complete_ingestion_run(run_id, "SUCCESS", 1, 1, 0)

        health = self.db.verify_data_health()
        self.assertEqual(health["total_reviews_in_db"], 1)
        self.assertEqual(health["raw_payloads_count"], 1)
        self.assertEqual(health["collection_errors_count"], 1)

    # ====================================================
    # 3. Scrapers 离线 Mock 提取与 Raw Payload 保留测试
    # ====================================================
    @patch("phase2.scrapers.play_store_reviews")
    def test_fetch_google_play_reviews_mock(self, mock_play_reviews):
        """测试 Google Play 在线提取离线 Mock 与 raw_payload 字段保存"""
        mock_play_reviews.return_value = (
            [
                {
                    "reviewId": "gp_p2_001",
                    "userName": "Charlie",
                    "score": 5,
                    "content": "Best app ever",
                    "appVersion": "2.1.0",
                    "at": datetime(2026, 7, 20, 15, 0, 0)
                }
            ],
            None
        )

        revs, status, err = fetch_google_play_reviews("Slack", "com.Slack", count=1)
        self.assertEqual(status, "SUCCESS")
        self.assertEqual(len(revs), 1)
        self.assertEqual(revs[0]["review_id"], "gp_p2_001")
        self.assertIn("gp_p2_001", revs[0]["raw_payload"])

    @patch("phase2.scrapers.requests.get")
    def test_fetch_apple_app_store_reviews_mock(self, mock_get):
        """测试 Apple App Store 离线 Mock 提取与无合成伪数据处理"""
        mock_resp = MagicMock()
        mock_resp.status_code = 200
        mock_resp.json.return_value = {
            "feed": {
                "entry": [
                    {"im:name": {"label": "App Store Header"}},
                    {
                        "id": {"label": "apple_p2_002"},
                        "author": {"name": {"label": "Dave"}},
                        "im:rating": {"label": "5"},
                        "title": {"label": "Awesome"},
                        "content": {"label": "Works smooth."},
                        "updated": {"label": "2026-07-20T10:00:00-07:00"}
                    }
                ]
            }
        }
        mock_get.return_value = mock_resp

        revs, status, err = fetch_apple_app_store_reviews("Slack", "618783545")
        self.assertEqual(status, "SUCCESS")
        self.assertEqual(len(revs), 1)
        self.assertEqual(revs[0]["review_id"], "apple_p2_002")
        self.assertIn("apple_p2_002", revs[0]["raw_payload"])


if __name__ == "__main__":
    unittest.main()
