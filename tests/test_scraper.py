# 导入单元测试所需的标准库和 Mock 模块
# Import the standard libraries and Mock modules required for unit testing
import unittest
from unittest.mock import patch, MagicMock
import requests
import json
import sys
import os
from datetime import datetime

# 将项目根目录添加到 sys.path，以便能够正确导入主目录下的 scrapers 模块
# Add the project root directory to sys.path to enable proper importing of the scrapers module from root
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入被测试的抓取和可行性评估函数
# Import the scraper and feasibility assessment functions under test
from phase1.scrapers import (
    scrape_app_store,
    scrape_play_store,
    scrape_steam,
    scrape_wordpress
)
from tests.test_sources import (
    test_app_store_reviews,
    test_play_store_reviews,
    test_steam_reviews,
    test_wordpress_reviews,
    test_amazon_reviews,
    test_bestbuy_reviews,
    test_reddit_comments,
    test_trustpilot_reviews
)

class TestScraperAndFeasibility(unittest.TestCase):
    """
    针对 scrapers.py 的离线单元测试。
    Offline unit tests covering scrapers.py.
    
    遵守 Rule 4.1：测试运行期间禁止发起真实的外部网络请求。
    Comply with Rule 4.1: Real external network requests are strictly prohibited during testing.
    """

    # ==========================================
    # 1. 核心 Ingestion Scraper 测试 (scrape_*)
    # ==========================================

    @patch("requests.get")
    def test_scrape_app_store_success(self, mock_get):
        """测试 App Store 评论成功抓取并解析的 Happy Path"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "feed": {
                "entry": [
                    {"im:name": {"label": "Slack Metadata"}},
                    {
                        "id": {"label": "app_store_rev_001"},
                        "author": {"name": {"label": "Test User A"}},
                        "im:rating": {"label": "5"},
                        "title": {"label": "Excellent app"},
                        "content": {"label": "Highly useful tool."},
                        "updated": {"label": "2026-07-17T12:00:00-07:00"}
                     }
                ]
            }
        }
        mock_get.return_value = mock_response
        
        config = {"url": "http://mock-url", "app_name": "Slack", "category": "Office", "name": "Apple App Store", "verification_url": "http://mock-ver"}
        result = scrape_app_store(config)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["author"], "Test User A")
        self.assertEqual(result[0]["rating"], "5")
        self.assertEqual(result[0]["review_id"], "app_store_rev_001")
        self.assertEqual(result[0]["time"], "2026-07-17 12:00:00")
        self.assertIn("retrieved_at", result[0])

    @patch("phase1.scrapers.play_store_reviews")
    def test_scrape_play_store_success(self, mock_play_reviews):
        """测试 Google Play Store 成功抓取并解析的 Happy Path"""
        mock_play_reviews.return_value = (
            [
                {
                    "reviewId": "play_store_rev_100",
                    "userName": "AndroidUser",
                    "score": 4,
                    "content": "Nice client",
                    "at": datetime(2026, 7, 17, 12, 0, 0)
                }
            ],
            None
        )
        
        config = {"app_id": "com.Slack", "app_name": "Slack", "category": "Office", "name": "Google Play Store", "verification_url": "http://mock-ver"}
        result = scrape_play_store(config)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["author"], "AndroidUser")
        self.assertEqual(result[0]["rating"], "4")
        self.assertEqual(result[0]["time"], "2026-07-17 12:00:00")
        self.assertIn("retrieved_at", result[0])

    @patch("requests.get")
    def test_scrape_steam_success(self, mock_get):
        """测试 Steam 评论抓取成功的 Happy Path"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "reviews": [
                {
                    "recommendationid": "steam_rev_999",
                    "author": {"steamid": "76561198000"},
                    "voted_up": True,
                    "review": "Best RPG",
                    "timestamp_created": 1783545000
                }
            ]
        }
        mock_get.return_value = mock_response
        
        config = {"url": "http://mock-url", "game_name": "Witcher 3", "category": "Gaming", "name": "Steam", "verification_url": "http://mock-ver"}
        result = scrape_steam(config)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["rating"], "Recommended (Positive)")
        self.assertEqual(result[0]["review_id"], "steam_rev_999")

    @patch("requests.get")
    def test_scrape_wordpress_success(self, mock_get):
        """测试 WordPress RSS XML 正常解析的 Happy Path"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b"""
        <rss>
            <channel>
                <item>
                    <dc:creator>WPUser</dc:creator>
                    <title>5/5 stars - Awesome</title>
                    <description>Very robust.</description>
                    <pubdate>Fri, 17 Jul 2026 12:00:00 +0000</pubdate>
                    <link>http://wordpress.org/reviews/123</link>
                </item>
            </channel>
        </rss>
        """
        mock_get.return_value = mock_response
        
        config = {"url": "http://mock-url", "plugin_name": "Akismet", "category": "WP", "name": "WordPress", "verification_url": "http://mock-ver"}
        result = scrape_wordpress(config)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["author"], "WPUser")
        self.assertEqual(result[0]["rating"], "5")

    @patch("requests.get")
    def test_scrape_wordpress_none_elements(self, mock_get):
        """测试 WordPress XML 缺失元素时防御性解析以避免 NoneType 异常 (Rule 3.2)"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b"<rss><channel><item></item></channel></rss>"
        mock_get.return_value = mock_response
        
        config = {"url": "http://mock-url", "plugin_name": "Akismet", "category": "WP", "name": "WordPress", "verification_url": "http://mock-ver"}
        result = scrape_wordpress(config)
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["author"], "Anonymous")
        self.assertEqual(result[0]["rating"], "N/A")


    # ==========================================
    # 2. 可行性评估测试 (test_*)
    # ==========================================

    @patch("requests.get")
    def test_feasibility_app_store_success(self, mock_get):
        """测试 App Store 可行性报告成功生成"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "feed": {
                "entry": [
                    {"metadata": "skip"},
                    {
                        "id": {"label": "id1"},
                        "author": {"name": {"label": "Author"}},
                        "im:rating": {"label": "5"},
                        "content": {"label": "Feedback content"}
                    }
                ]
            }
        }
        mock_get.return_value = mock_response
        
        res = test_app_store_reviews("618783545")
        self.assertEqual(res["feasibility"], "High")
        self.assertEqual(res["status"], "Success")

    @patch("phase1.scrapers.play_store_reviews")
    def test_feasibility_play_store_success(self, mock_play_reviews):
        """测试 Google Play 可行性报告成功生成"""
        mock_play_reviews.return_value = ([{"score": 5, "content": "Good App"}], None)
        
        res = test_play_store_reviews("com.Slack")
        self.assertEqual(res["feasibility"], "High")
        self.assertEqual(res["status"], "Success")

    @patch("requests.get")
    def test_feasibility_amazon_blocked(self, mock_get):
        """测试亚马逊受到验证码拦截的可行性捕获"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = "<html><body>Please solve this CAPTCHA robot page.</body></html>"
        mock_get.return_value = mock_response
        
        res = test_amazon_reviews()
        self.assertEqual(res["feasibility"], "Low")
        self.assertIn("CAPTCHA", res["status"])

    @patch("requests.get")
    def test_feasibility_bestbuy_timeout(self, mock_get):
        """测试百思买请求超时的可行性捕获"""
        mock_get.side_effect = Exception("Connection timed out")
        
        res = test_bestbuy_reviews()
        self.assertEqual(res["feasibility"], "Low")
        self.assertEqual(res["status"], "Blocked (Timeout)")

    @patch("requests.get")
    def test_feasibility_reddit_blocked_403(self, mock_get):
        """测试 Reddit 遭到频频限速 403 封锁的捕获"""
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_get.return_value = mock_response
        
        res = test_reddit_comments()
        self.assertEqual(res["feasibility"], "Low")
        self.assertIn("403", res["status"])

    @patch("requests.get")
    def test_feasibility_trustpilot_cloudflare(self, mock_get):
        """测试 Trustpilot 触发 Cloudflare 盾的可行性捕获"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = "<html><body>Cloudflare Challenge Platform</body></html>"
        mock_get.return_value = mock_response
        
        res = test_trustpilot_reviews()
        self.assertEqual(res["feasibility"], "Low")
        self.assertIn("Cloudflare", res["status"])

if __name__ == "__main__":
    unittest.main()
