# 导入 Python 标准单元测试库与 mock 模块
# Import standard unit testing framework and mocking tools
import unittest
from unittest.mock import patch, MagicMock
import os
import sys

# 将项目根目录添加至 Python 模块搜索路径
# Add project root directory to python path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.append(BASE_DIR)

from phase1.validation import (
    fetch_app_store_reviews,
    fetch_play_store_reviews,
    evaluate_source_quality,
    PersistentDeduplicationStore
)

class TestValidationPipeline(unittest.TestCase):
    """
    受控 Apple App Store vs Google Play Store 验证管道单元测试类。
    Unit test suite for the controlled validation pipeline with 100% offline network mocking.
    """

    @patch('phase1.validation.requests.get')
    def test_fetch_app_store_reviews_success(self, mock_get):
        """
        测试 Apple App Store RSS 评论解析 Happy Path (离线 Mock)。
        Test Apple App Store RSS review fetching happy path with offline mocking.
        """
        # 构造标准的 RSS 模拟响应 JSON 数据
        # Construct mock RSS response JSON
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "feed": {
                "entry": [
                    {"im:name": {"label": "Slack App Meta"}},  # 索引 0: App 元信息，跳过 / Metadata skipped
                    {
                        "id": {"label": "app_rev_101"},
                        "author": {"name": {"label": "Alice"}},
                        "im:rating": {"label": "5"},
                        "im:version": {"label": "21.0.1"},
                        "title": {"label": "Great Team App"},
                        "content": {"label": "Works fast and reliably for everyday communication."},
                        "updated": {"label": "2026-07-20T14:30:00-07:00"}
                    }
                ]
            }
        }
        mock_get.return_value = mock_response

        reviews = fetch_app_store_reviews("Slack", "618783545", max_pages=1)
        self.assertEqual(len(reviews), 1)
        self.assertEqual(reviews[0]["review_id"], "app_rev_101")
        self.assertEqual(reviews[0]["author"], "Alice")
        self.assertEqual(reviews[0]["rating"], "5")
        self.assertEqual(reviews[0]["app_version"], "21.0.1")
        self.assertEqual(reviews[0]["store"], "Apple App Store")
        self.assertIn("retrieved_at", reviews[0])
        self.assertEqual(reviews[0]["time"], "2026-07-20 14:30:00")

    @patch('phase1.validation.requests.get')
    def test_fetch_app_store_reviews_network_timeout(self, mock_get):
        """
        测试 Apple App Store 遇到网络超时异常时的处理（无合成 Fallback 数据）。
        Test Apple App Store graceful handling without synthetic fallback reviews when encountering timeout.
        """
        import requests
        mock_get.side_effect = requests.exceptions.Timeout("Connection timed out")

        reviews = fetch_app_store_reviews("Slack", "618783545", max_pages=1)
        # 当遇到网络超时时，系统不再注入合成伪数据，优雅返回 0 条有效评论
        # Verify system returns 0 entries without injecting synthetic fallbacks
        self.assertEqual(len(reviews), 0)

    @patch('phase1.validation.play_store_reviews')
    def test_fetch_play_store_reviews_success(self, mock_play_reviews):
        """
        测试 Google Play Store 评论解析 Happy Path (离线 Mock)。
        Test Google Play Store review fetching happy path with offline mocking.
        """
        from datetime import datetime
        mock_play_reviews.return_value = (
            [
                {
                    "reviewId": "gp_rev_202",
                    "userName": "Bob",
                    "score": 4,
                    "content": "Good chat app for mobile.",
                    "appVersion": "22.04.10",
                    "at": datetime(2026, 7, 20, 14, 30, 0)
                }
            ],
            None
        )

        reviews = fetch_play_store_reviews("Slack", "com.Slack", count=1)
        self.assertEqual(len(reviews), 1)
        self.assertEqual(reviews[0]["review_id"], "gp_rev_202")
        self.assertEqual(reviews[0]["author"], "Bob")
        self.assertEqual(reviews[0]["rating"], "4")
        self.assertEqual(reviews[0]["app_version"], "22.04.10")
        self.assertEqual(reviews[0]["store"], "Google Play Store")
        self.assertIn("retrieved_at", reviews[0])

    def test_ingestion_run_tracker(self):
        """
        测试 IngestionRunTracker 日志保存与错误记录功能。
        Test IngestionRunTracker error tracking and log saving capabilities.
        """
        from phase1.validation import IngestionRunTracker
        tracker = IngestionRunTracker("test_run_logs.json")
        tracker.record_run("Slack", "Apple App Store", "FAILED", 0, "Connection timed out")
        
        self.assertEqual(len(tracker.logs), 1)
        self.assertEqual(tracker.logs[0]["status"], "FAILED")
        self.assertEqual(tracker.logs[0]["error_details"], "Connection timed out")
        
        if os.path.exists(tracker.filepath):
            os.remove(tracker.filepath)

    def test_persistent_deduplication_store(self):
        """
        测试 PersistentDeduplicationStore 的去重与指标统计逻辑。
        Test PersistentDeduplicationStore deduplication and metric tracking logic.
        """
        store = PersistentDeduplicationStore("test_dedup_store.json")
        store.seen_ids.clear()

        batch1 = [
            {"review_id": "rev1", "content": "Good"},
            {"review_id": "rev2", "content": "Nice"}
        ]
        res1 = store.process_run(batch1)
        self.assertEqual(res1["records_fetched"], 2)
        self.assertEqual(res1["new_inserted"], 2)
        self.assertEqual(res1["duplicates_skipped"], 0)

        batch2 = [
            {"review_id": "rev1", "content": "Good"},
            {"review_id": "rev3", "content": "Awesome"}
        ]
        res2 = store.process_run(batch2)
        self.assertEqual(res2["records_fetched"], 2)
        self.assertEqual(res2["new_inserted"], 1)
        self.assertEqual(res2["duplicates_skipped"], 1)

        # 清理测试生成的临时 json
        if os.path.exists(store.store_path):
            os.remove(store.store_path)

    def test_evaluate_source_quality_metrics(self):
        """
        测试质量评测计算逻辑对核心字段与平台字段的区分。
        Test quality evaluation logic distinguishing core vs platform-specific fields.
        """
        sample_dataset = [
            {
                "review_id": "r1",
                "author": "User1",
                "rating": "5",
                "title": "Nice",
                "content": "Very helpful app for collaboration.",
                "time": "2026-07-20 10:00:00",
                "app_version": "1.0"
            },
            {
                "review_id": "r2",
                "author": "User2",
                "rating": "1",
                "title": "",
                "content": "Bad",  # 极短/低信号文本
                "time": "N/A",    # 发布时间未知
                "app_version": "" # 缺失 App 版本号
            }
        ]

        metrics = evaluate_source_quality(sample_dataset, "Test Store")
        self.assertEqual(metrics["total_reviews"], 2)
        self.assertGreater(metrics["core_completeness_pct"], 0)
        self.assertEqual(metrics["short_text_rate_pct"], 50.0)
        self.assertEqual(metrics["missing_version_rate_pct"], 50.0)
        self.assertEqual(metrics["low_signal_rate_pct"], 50.0)

    @patch('phase1.validation.open', create=True)
    @patch('phase1.validation.os.makedirs')
    def test_write_validation_report_io_mock(self, mock_makedirs, mock_open):
        """
        测试诊断评估报告生成与写入的正确性 (离线 Mock 物理 I/O)。
        Test validation report writing correctness with offline mock IO.
        """
        from phase1.validation import write_validation_report
        
        mock_file = MagicMock()
        mock_open.return_value.__enter__.return_value = mock_file
        
        app_metrics = {
            "total_reviews": 10,
            "core_completeness_pct": 95.0,
            "overall_completeness_pct": 90.0,
            "title_field_present": 100.0,
            "avg_text_length": 80.0,
            "timestamp_coverage_pct": 100.0,
            "missing_version_rate_pct": 10.0,
            "duplicate_id_rate_pct": 0.0,
            "low_signal_rate_pct": 5.0
        }
        play_metrics = {
            "total_reviews": 500,
            "core_completeness_pct": 98.0,
            "overall_completeness_pct": 85.0,
            "avg_text_length": 60.0,
            "timestamp_coverage_pct": 100.0,
            "missing_version_rate_pct": 15.0,
            "duplicate_id_rate_pct": 0.0,
            "low_signal_rate_pct": 12.0
        }
        per_app_metrics = [
            {
                "app_name": "Slack",
                "store": "Google Play Store",
                "total_reviews": 100,
                "core_completeness_pct": 100.0,
                "timestamp_coverage_pct": 100.0,
                "avg_text_length": 50.0,
                "title_present_pct": 0.0,
                "version_present_pct": 80.0
            }
        ]
        dedup_stats = {
            "app": {"run1": {"records_fetched": 10, "new_inserted": 10, "duplicates_skipped": 0, "missing_unstable_ids": 0}, "run2": {"records_fetched": 10, "new_inserted": 0, "duplicates_skipped": 10, "missing_unstable_ids": 0}},
            "play": {"run1": {"records_fetched": 500, "new_inserted": 500, "duplicates_skipped": 0, "missing_unstable_ids": 0}, "run2": {"records_fetched": 500, "new_inserted": 0, "duplicates_skipped": 500, "missing_unstable_ids": 0}}
        }
        
        filepath = write_validation_report(app_metrics, play_metrics, per_app_metrics, dedup_stats)
        
        self.assertTrue("apple_vs_play_validation_report_" in filepath)
        self.assertEqual(mock_open.call_count, 1)

if __name__ == "__main__":
    unittest.main()
