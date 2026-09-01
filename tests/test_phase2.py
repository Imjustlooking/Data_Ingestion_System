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
from phase2.models import IngestionRunLog, ProductRecord, ReviewRecord, AppRecord, RunTargetLog, RawReviewRecord
from phase2.scrapers import fetch_google_play_reviews, fetch_apple_app_store_reviews
from phase2.pipeline import IngestionPipeline, TWO_APP_CONTROLLED_TARGETS


class TestPhase2PipelineAndDatabase(unittest.TestCase):
    """
    第二阶段 100% 离线单元测试套件 (Phase 2 Offline Unit Test Suite)
    测试清洗器、6 表 Schema、(app_id, source, review_id) Target复合去重、评论变更原地更新、多轮 raw 观测流水留存、健康度诊断与受控集成测试。
    Test cleaner, 6-table schema, target-scoped uniqueness, in-place review update, raw observation lineage, and controlled tests.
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
    # 2. Database 6 表 Schema 建表、Target 唯一性、变更更新与 Raw 多轮观测测试
    # ====================================================
    def test_database_canonical_composite_uniqueness(self):
        """
        测试 (app_id, source, review_id) 复合唯一性：
        1. 允许相同 review_id 在不同 source (Google Play vs Apple) 下各自独立写入；
        2. 相同 source 下的重复 review_id 被精准拦截并跳过。
        """
        app_id = self.db.get_or_create_app("Slack", "Collaboration", "com.Slack", "618783545")
        self.assertGreater(app_id, 0)

        # 批次 1: Google Play 下的 rev_001
        gp_batch = [
            {
                "review_id": "rev_001",
                "source": "Google Play Store",
                "author": "Alice",
                "rating": 5,
                "title": "",
                "content": "Super chat tool",
                "time": "2026-07-20 10:00:00",
                "retrieved_at": "2026-07-31 20:00:00",
                "app_version": "1.0",
                "verification_url": "http://ver",
                "raw_payload": json.dumps({"raw_key": "val_gp"})
            }
        ]

        ins1, upd1, skip1 = self.db.insert_reviews_transaction(app_id, gp_batch)
        self.assertEqual(ins1, 1)
        self.assertEqual(upd1, 0)
        self.assertEqual(skip1, 0)

        # 批次 2: Apple App Store 下的同名 rev_001 (跨平台 ID 独立，应该成功写入)
        apple_batch = [
            {
                "review_id": "rev_001",
                "source": "Apple App Store",
                "author": "Bob",
                "rating": 4,
                "title": "Nice",
                "content": "iOS version works well",
                "time": "2026-07-20 11:00:00",
                "retrieved_at": "2026-07-31 20:05:00",
                "app_version": "1.1",
                "verification_url": "http://ver_apple",
                "raw_payload": json.dumps({"raw_key": "val_apple"})
            }
        ]

        ins2, upd2, skip2 = self.db.insert_reviews_transaction(app_id, apple_batch)
        self.assertEqual(ins2, 1)
        self.assertEqual(upd2, 0)
        self.assertEqual(skip2, 0)

        # 批次 3: 再次插入 Google Play 的 rev_001 (同源重复且未变更，应该跳过规范化插入)
        ins3, upd3, skip3 = self.db.insert_reviews_transaction(app_id, gp_batch)
        self.assertEqual(ins3, 0)
        self.assertEqual(upd3, 0)
        self.assertEqual(skip3, 1)

        # 验证 normalized_reviews 表中刚好有 2 条记录 (GP rev_001 与 Apple rev_001)
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) AS cnt FROM normalized_reviews")
            self.assertEqual(cursor.fetchone()["cnt"], 2)

            # 验证 raw_reviews 记录了 3 次观测流水 (包含第 3 次重复抓取)
            cursor.execute("SELECT COUNT(*) AS cnt FROM raw_reviews WHERE review_id = 'rev_001'")
            self.assertEqual(cursor.fetchone()["cnt"], 3)

    def test_database_review_modification_and_in_place_update(self):
        """
        响应 John 邮件要求：
        测试已有评论发生内容/评分/版本修改时的处理策略 (In-place update + updated_at + Raw Lineage)
        """
        app_id = self.db.get_or_create_app("Slack", "Business")
        
        # 初始入库 (1星差评)
        batch_v1 = [{
            "review_id": "rev_edit_01",
            "source": "Google Play Store",
            "author": "Alice",
            "rating": 1,
            "title": "",
            "content": "Terrible bug, crashing.",
            "time": "2026-08-01 10:00:00",
            "app_version": "1.0.0",
            "raw_payload": '{"obs": 1, "rating": 1}'
        }]
        ins1, upd1, skip1 = self.db.insert_reviews_transaction(app_id, batch_v1)
        self.assertEqual(ins1, 1)
        self.assertEqual(upd1, 0)
        self.assertEqual(skip1, 0)

        # 未变更重复 (完全相同，判定为 skipped)
        ins2, upd2, skip2 = self.db.insert_reviews_transaction(app_id, batch_v1)
        self.assertEqual(ins2, 0)
        self.assertEqual(upd2, 0)
        self.assertEqual(skip2, 1)

        # 变更到达 (用户修改为 5 星好评，内容更新)
        batch_v2 = [{
            "review_id": "rev_edit_01",
            "source": "Google Play Store",
            "author": "Alice",
            "rating": 5,
            "title": "",
            "content": "Bug fixed, works great now!",
            "time": "2026-08-02 12:00:00",
            "app_version": "1.0.1",
            "raw_payload": '{"obs": 3, "rating": 5}'
        }]
        ins3, upd3, skip3 = self.db.insert_reviews_transaction(app_id, batch_v2)
        self.assertEqual(ins3, 0)
        self.assertEqual(upd3, 1)
        self.assertEqual(skip3, 0)

        # 验证底层状态：
        # 1. raw_reviews 保存全部 3 条观测记录
        # 2. normalized_reviews 只有 1 条记录，评分更新为 5 星，updated_at 不为空，raw_id 指向最新记录
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) AS cnt FROM raw_reviews WHERE review_id = 'rev_edit_01'")
            self.assertEqual(cursor.fetchone()["cnt"], 3)

            cursor.execute("SELECT COUNT(*) AS cnt FROM normalized_reviews WHERE review_id = 'rev_edit_01'")
            self.assertEqual(cursor.fetchone()["cnt"], 1)

            cursor.execute("SELECT rating, content, app_version, updated_at, raw_id FROM normalized_reviews WHERE review_id = 'rev_edit_01'")
            row = cursor.fetchone()
            self.assertEqual(row["rating"], 5)
            self.assertEqual(row["content"], "Bug fixed, works great now!")
            self.assertEqual(row["app_version"], "1.0.1")
            self.assertIsNotNone(row["updated_at"])

    def test_database_target_scoped_canonical_uniqueness(self):
        """
        响应 John 邮件要求：
        测试 Target 作用域唯一性：当不同应用 (Slack 与 Spotify) 出现相同 review_id 时，两者互不干扰独立入库。
        """
        slack_id = self.db.get_or_create_app("Slack", "Business")
        spotify_id = self.db.get_or_create_app("Spotify", "Music")

        shared_id = "shared_uuid_12345"
        slack_batch = [{
            "review_id": shared_id,
            "source": "Google Play Store",
            "author": "User A",
            "rating": 4,
            "content": "Slack review",
            "raw_payload": "{}"
        }]
        spotify_batch = [{
            "review_id": shared_id,
            "source": "Google Play Store",
            "author": "User B",
            "rating": 5,
            "content": "Spotify review",
            "raw_payload": "{}"
        }]

        ins_slk, upd_slk, skip_slk = self.db.insert_reviews_transaction(slack_id, slack_batch)
        ins_spt, upd_spt, skip_spt = self.db.insert_reviews_transaction(spotify_id, spotify_batch)

        self.assertEqual(ins_slk, 1)
        self.assertEqual(ins_spt, 1)

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT app_id, review_id FROM normalized_reviews WHERE review_id = ?", (shared_id,))
            rows = cursor.fetchall()
            self.assertEqual(len(rows), 2)
            app_ids = {r["app_id"] for r in rows}
            self.assertEqual(app_ids, {slack_id, spotify_id})

    def test_database_raw_observation_lineage(self):
        """
        测试 raw_reviews 保存跨调度周期的完整多轮观测历史 (Full Observation History Across Runs)
        """
        app_id = self.db.get_or_create_app("Spotify", "Entertainment")
        run1_id = self.db.start_ingestion_run("TEST_RUN_1")
        target1_id = self.db.start_run_target(run1_id, app_id, "Google Play Store")

        batch = [{
            "review_id": "spot_rev_99",
            "source": "Google Play Store",
            "author": "MusicLover",
            "rating": 5,
            "content": "Love the playlists",
            "time": "2026-07-20 12:00:00",
            "raw_payload": json.dumps({"obs": 1})
        }]

        # 第一次观测
        self.db.insert_reviews_transaction(app_id, batch, target_id=target1_id)
        self.db.complete_run_target(target1_id, "SUCCESS", 1, 1, 0, updated=0)
        self.db.complete_ingestion_run(run1_id, "SUCCESS", 1, 1, 0, 0, updated=0)

        # 第二次观测 (同一 review 在下一轮 run 再次出现)
        run2_id = self.db.start_ingestion_run("TEST_RUN_2")
        target2_id = self.db.start_run_target(run2_id, app_id, "Google Play Store")
        batch[0]["raw_payload"] = json.dumps({"obs": 2})

        self.db.insert_reviews_transaction(app_id, batch, target_id=target2_id)
        self.db.complete_run_target(target2_id, "SUCCESS", 1, 0, 1, updated=0)
        self.db.complete_ingestion_run(run2_id, "SUCCESS", 1, 0, 1, 0, updated=0)

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            # normalized_reviews 只有 1 条记录 (去重有效)
            cursor.execute("SELECT COUNT(*) AS cnt FROM normalized_reviews WHERE review_id = 'spot_rev_99'")
            self.assertEqual(cursor.fetchone()["cnt"], 1)

            # raw_reviews 有 2 条观测记录 (血缘完整保存)
            cursor.execute("SELECT target_id, raw_json FROM raw_reviews WHERE review_id = 'spot_rev_99' ORDER BY raw_id")
            rows = cursor.fetchall()
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0]["target_id"], target1_id)
            self.assertEqual(rows[1]["target_id"], target2_id)

    def test_database_health_check_and_audit_logs(self):
        """测试 6 表健康度 SQL 查询与 collection_errors 异常审计日志"""
        app_id = self.db.get_or_create_app("Zoom", "Productivity")
        self.db.insert_reviews_transaction(app_id, [
            {
                "review_id": "zoom_01",
                "source": "Google Play Store",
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
        self.db.complete_ingestion_run(run_id, "SUCCESS", 1, 1, 0, 0, updated=0)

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
        self.assertEqual(revs[0]["source"], "Google Play Store")
        self.assertIn("gp_p2_001", revs[0]["raw_payload"])

    @patch("phase2.scrapers.requests.get")
    def test_fetch_apple_app_store_reviews_mock(self, mock_get):
        """测试 Apple App Store 离线 Mock 提取与真实响应解析"""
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
        self.assertEqual(revs[0]["source"], "Apple App Store")
        self.assertIn("apple_p2_002", revs[0]["raw_payload"])

    # ====================================================
    # 4. 双应用受控集成测试与评论变更受控测试 离线端到端测试
    # ====================================================
    @patch("phase2.pipeline.fetch_google_play_reviews")
    @patch("phase2.pipeline.fetch_apple_app_store_reviews")
    def test_two_app_controlled_integration_pipeline_offline(self, mock_apple, mock_play):
        """测试双应用三阶段受控集成测试与严格对账逻辑 (100% 离线 Mock)"""
        mock_play.side_effect = lambda app_name, pkg, count=100: (
            [
                {
                    "review_id": f"play_rev_{app_name}_001",
                    "product_name": app_name,
                    "source": "Google Play Store",
                    "store": "Google Play Store",
                    "author": "Tester",
                    "rating": 5,
                    "title": "",
                    "content": f"Great {app_name}",
                    "time": "2026-08-01 12:00:00",
                    "retrieved_at": "2026-08-01 12:00:00",
                    "app_version": "1.0",
                    "verification_url": "http://ver",
                    "raw_payload": "{}"
                }
            ],
            "SUCCESS",
            None
        )

        mock_apple.side_effect = lambda app_name, app_id: (
            [
                {
                    "review_id": f"apple_rev_{app_name}_001",
                    "product_name": app_name,
                    "source": "Apple App Store",
                    "store": "Apple App Store",
                    "author": "Tester",
                    "rating": 4,
                    "title": "Good",
                    "content": f"Good iOS {app_name}",
                    "time": "2026-08-01 12:00:00",
                    "retrieved_at": "2026-08-01 12:00:00",
                    "app_version": "1.0",
                    "verification_url": "http://ver",
                    "raw_payload": "{}"
                }
            ],
            "SUCCESS",
            None
        )

        pipeline = IngestionPipeline(self.test_db_path)
        results = pipeline.run_two_app_controlled_integration_test()

        # 阶段 1 断言: 2 apps * 2 sources = 4 fetched, 4 inserted, 0 skipped
        s1 = results["stage1"]
        self.assertEqual(s1["total_fetched"], 4)
        self.assertEqual(s1["total_inserted"], 4)
        self.assertEqual(s1["total_skipped"], 0)

        # 阶段 2 断言 (立即重复): 4 fetched, 0 inserted, 4 skipped
        s2 = results["stage2"]
        self.assertEqual(s2["total_fetched"], 4)
        self.assertEqual(s2["total_inserted"], 0)
        self.assertEqual(s2["total_skipped"], 4)

        # 阶段 3 断言 (增量重叠): 2 apps * (5 new + 1 existing) = 12 fetched, 10 inserted (5*2), 2 skipped (1*2)
        s3 = results["stage3"]
        self.assertEqual(s3["total_inserted"], 10)
        self.assertEqual(s3["total_skipped"], 2)
        self.assertEqual(s3["total_fetched"], 12)

        # 校验全量 Runs 可见性 (全部 3 次运行均记录在 ingestion_runs)
        with pipeline.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("SELECT COUNT(*) AS cnt FROM ingestion_runs")
            self.assertEqual(cursor.fetchone()["cnt"], 3)

    def test_review_modification_controlled_test_offline(self):
        """测试评论变更与 Target 作用域 4 阶段受控集成测试"""
        pipeline = IngestionPipeline(self.test_db_path)
        res = pipeline.run_review_modification_controlled_test()

        self.assertEqual(res["pass1"]["inserted"], 1)
        self.assertEqual(res["pass2"]["skipped"], 1)
        self.assertEqual(res["pass3"]["updated"], 1)
        self.assertEqual(res["pass4"]["inserted"], 2)
        self.assertEqual(res["total_raw"], 5)
        self.assertEqual(res["total_normalized"], 3)
        self.assertEqual(res["modified_record"]["rating"], 5)


if __name__ == "__main__":
    unittest.main()
