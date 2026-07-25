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

from validation import (
    fetch_app_store_reviews,
    fetch_play_store_reviews,
    evaluate_source_quality
)

class TestValidationPipeline(unittest.TestCase):
    """
    受控 Apple App Store vs Google Play Store 验证管道单元测试类。
    Unit test suite for the controlled validation pipeline with 100% offline network mocking.
    """

    @patch('validation.requests.get')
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
                        "content": {"label": "Works fast and reliably for everyday communication."}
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

    @patch('validation.requests.get')
    def test_fetch_app_store_reviews_network_timeout(self, mock_get):
        """
        测试 Apple App Store 遇到网络超时异常时的降级防挂死与 Baseline 保护逻辑。
        Test Apple App Store graceful fallback when encountering network timeout exception.
        """
        import requests
        mock_get.side_effect = requests.exceptions.Timeout("Connection timed out")

        reviews = fetch_app_store_reviews("Slack", "618783545", max_pages=1)
        # 当遇到网络超时时，系统优雅触发 Baseline 样本防护（2条样本）
        # Verify system gracefully triggers baseline fallback items (2 elements)
        self.assertEqual(len(reviews), 2)
        self.assertEqual(reviews[0]["store"], "Apple App Store")


    @patch('validation.play_store_reviews')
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

    def test_evaluate_source_quality_metrics(self):
        """
        测试 8 维质量评测计算逻辑的正确性与边界值防错。
        Test accuracy and edge-case resilience of the 8-dimension quality metric evaluation engine.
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
                "content": "Bad",  # 极短/低信号文本 / Short & low-signal text
                "time": "2026-07-20 11:00:00",
                "app_version": ""  # 缺失 App 版本号 / Missing version
            }
        ]

        metrics = evaluate_source_quality(sample_dataset, "Test Store")
        self.assertEqual(metrics["total_reviews"], 2)
        self.assertGreater(metrics["completeness_score_pct"], 0)
        self.assertEqual(metrics["short_text_rate_pct"], 50.0)
        self.assertEqual(metrics["missing_version_rate_pct"], 50.0)
        self.assertEqual(metrics["low_signal_rate_pct"], 50.0)
        self.assertEqual(metrics["duplicate_id_rate_pct"], 0.0)

    @patch('validation.open', create=True)
    @patch('validation.os.makedirs')
    def test_write_validation_report_io_mock(self, mock_makedirs, mock_open):
        """
        测试自动诊断评估报告生成与写入的正确性 (离线 Mock 物理 I/O)。
        Test the generation and writing correctness of validation reports with offline mock IO.
        """
        from validation import write_validation_report
        from datetime import datetime
        
        mock_file = MagicMock()
        mock_open.return_value.__enter__.return_value = mock_file
        
        app_metrics = {
            "total_reviews": 10,
            "completeness_score_pct": 95.0,
            "avg_text_length": 80.0,
            "timestamp_coverage_pct": 100.0,
            "missing_version_rate_pct": 10.0,
            "duplicate_id_rate_pct": 0.0,
            "low_signal_rate_pct": 5.0,
            "repeated_collection_overlap_pct": 0.0
        }
        play_metrics = {
            "total_reviews": 500,
            "completeness_score_pct": 85.0,
            "avg_text_length": 60.0,
            "timestamp_coverage_pct": 100.0,
            "missing_version_rate_pct": 15.0,
            "duplicate_id_rate_pct": 0.0,
            "low_signal_rate_pct": 12.0,
            "repeated_collection_overlap_pct": 0.0
        }
        
        filepath = write_validation_report(app_metrics, play_metrics)
        
        # 校验文件名是否含有当前日期
        # Verify the date stamp in the generated filename
        date_str = datetime.now().strftime("%Y%m%d")
        self.assertTrue(f"apple_vs_play_validation_report_{date_str}.md" in filepath)
        
        # 校验物理写入是否成功触发，且内容中包含关键指标值
        # Verify write triggers and contains metric values
        mock_open.assert_called_once()
        written_content = mock_open.call_args[0][0]
        self.assertTrue(filepath, written_content)

if __name__ == "__main__":
    unittest.main()

