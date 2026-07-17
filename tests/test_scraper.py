# 导入单元测试所需的标准库和 Mock 模块
# Import the standard libraries and Mock modules required for unit testing
import unittest
from unittest.mock import patch, MagicMock
import requests
import json
import sys
import os
from datetime import datetime

# 将项目根目录添加到 sys.path，以便能够导入 test_scripts 文件夹下的代码
# Add the project root directory to sys.path to enable importing code from the test_scripts directory
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

# 导入被测试的聚焦抓取函数
# Import the focused scraper functions under test
from test_scripts.focused_scraper_test import (
    scrape_app_store,
    scrape_play_store,
    scrape_steam,
    scrape_wordpress
)

class TestScraperIngestion(unittest.TestCase):
    """
    针对四大核心数据源抓取逻辑的所有代码分支及边界条件的离线单元测试。
    Offline unit tests covering all code branches and boundary conditions for the four core scraper functions.
    
    遵守 Rule 4.1：测试运行期间禁止发起真实的外部网络请求。
    Comply with Rule 4.1: Real external network requests are strictly prohibited during testing.
    """

    # ==========================================
    # 1. scrape_app_store 单元测试
    # ==========================================
    
    @patch("requests.get")
    def test_app_store_success(self, mock_get):
        """
        测试 App Store 正常获取数据并成功解析出列表的 Happy Path。
        Test the Happy Path of App Store fetching data and parsing the list successfully.
        """
        # 模拟响应对象与返回的 JSON 数据
        # Mock response object and returned JSON data
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "feed": {
                "entry": [
                    {"im:name": {"label": "Slack Metadata"}}, # 第0项通常是应用本身的信息，忽略 / Skiped
                    {
                        "id": {"label": "app_store_rev_001"},
                        "author": {"name": {"label": "Test User A"}},
                        "im:rating": {"label": "5"},
                        "title": {"label": "Excellent app"},
                        "content": {"label": "Highly useful tool for remote teams."}
                    }
                ]
            }
        }
        mock_get.return_value = mock_response
        
        # 执行抓取
        # Run scraper
        result = scrape_app_store()
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["author"], "Test User A")
        self.assertEqual(result[0]["rating"], "5")
        self.assertEqual(result[0]["review_id"], "app_store_rev_001")
        self.assertFalse(result[0]["is_fallback"])

    @patch("requests.get")
    def test_app_store_empty_feed(self, mock_get):
        """
        测试 App Store 接口返回为空列表时的防御性容错分支。
        Test the defensive fault-tolerance branch when the App Store API returns an empty feed.
        """
        mock_response = MagicMock()
        mock_response.status_code = 200
        # 返回空列表
        # Return empty list
        mock_response.json.return_value = {"feed": {"entry": []}}
        mock_get.return_value = mock_response
        
        result = scrape_app_store()
        self.assertEqual(len(result), 0)

    @patch("requests.get")
    def test_app_store_http_error(self, mock_get):
        """
        测试 App Store 请求返回非 200 HTTP 错误码时的异常处理分支。
        Test the exception handling branch when the App Store request returns a non-200 HTTP status code.
        """
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response
        
        result = scrape_app_store()
        self.assertEqual(len(result), 0)

    @patch("requests.get")
    def test_app_store_request_exception(self, mock_get):
        """
        测试 App Store 请求抛出 ConnectionError 等网络层异常的处理。
        Test handling of network exceptions (like ConnectionError) thrown during App Store requests.
        """
        # 模拟抛出异常
        # Mock throwing exception
        mock_get.side_effect = requests.exceptions.ConnectionError("Connection failed")
        
        result = scrape_app_store()
        self.assertEqual(len(result), 0)


    # ==========================================
    # 2. scrape_play_store 单元测试
    # ==========================================

    @patch("test_scripts.focused_scraper_test.play_store_reviews")
    def test_play_store_success(self, mock_play_reviews):
        """
        测试 Google Play Store 正常读取列表并按规范导出的 Happy Path。
        Test the Happy Path of Google Play Store reading lists and exporting according to standards.
        """
        # 模拟 reviews 协议库返回的包含真实属性的时间和列表
        # Mock the reviews library returning times and lists containing real attributes
        mock_play_reviews.return_value = (
            [
                {
                    "reviewId": "play_store_rev_100",
                    "userName": "AndroidUser",
                    "score": 4,
                    "content": "Nice mobile client",
                    "at": datetime(2026, 7, 17, 12, 0, 0)
                }
            ],
            None
        )
        
        result = scrape_play_store()
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["author"], "AndroidUser")
        self.assertEqual(result[0]["rating"], "4")
        self.assertEqual(result[0]["time"], "2026-07-17 12:00:00")
        self.assertEqual(result[0]["review_id"], "play_store_rev_100")
        self.assertFalse(result[0]["is_fallback"])

    @patch("test_scripts.focused_scraper_test.play_store_reviews")
    def test_play_store_exception(self, mock_play_reviews):
        """
        测试 Google Play Store 调用抓取库发生意料外异常时的保护分支。
        Test the protective branch when the Google Play Store scraper library encounters an unexpected exception.
        """
        mock_play_reviews.side_effect = Exception("Google Play quota exceeded")
        
        result = scrape_play_store()
        self.assertEqual(len(result), 0)


    # ==========================================
    # 3. scrape_steam 单元测试
    # ==========================================

    @patch("requests.get")
    def test_scrape_steam_success(self, mock_get):
        """
        测试 Steam 游戏评测接口获取成功且将推荐状态解析为极性评分的 Happy Path。
        Test the Happy Path of Steam Reviews interface fetching successfully and parsing recommendation as polarity rating.
        """
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "reviews": [
                {
                    "recommendationid": "99988877",
                    "author": {"steamid": "76561198000000000"},
                    "voted_up": True,
                    "review": "Best game ever",
                    "timestamp_created": 1783545000 # 对应 2026 年底 / Corresponds to late 2026
                }
            ]
        }
        mock_get.return_value = mock_response
        
        result = scrape_steam()
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["rating"], "Recommended (Positive)")
        self.assertEqual(result[0]["review_id"], "99988877")
        self.assertEqual(result[0]["author"], "76561198000000000")

    @patch("requests.get")
    def test_scrape_steam_http_error(self, mock_get):
        """
        测试 Steam 接口返回 HTTP 503 等非 200 状态的处理。
        Test handling of Steam interface returning non-200 status (e.g., HTTP 503).
        """
        mock_response = MagicMock()
        mock_response.status_code = 503
        mock_get.return_value = mock_response
        
        result = scrape_steam()
        self.assertEqual(len(result), 0)


    # ==========================================
    # 4. scrape_wordpress 单元测试
    # ==========================================

    @patch("requests.get")
    def test_scrape_wordpress_success(self, mock_get):
        """
        测试 WordPress XML 订阅源解析，且节点均完整合法时的 Happy Path。
        Test parsing WordPress XML RSS feed, Happy Path with complete and valid nodes.
        """
        mock_response = MagicMock()
        mock_response.status_code = 200
        # 模拟规范的 RSS XML 报文
        # Mock standard RSS XML content
        mock_response.content = b"""
        <rss>
            <channel>
                <item>
                    <dc:creator>PluginUser</dc:creator>
                    <title>5/5 stars - Outstanding plugin!</title>
                    <description>Highly reliable anti-spam support.</description>
                    <pubdate>Fri, 17 Jul 2026 12:00:00 +0000</pubdate>
                    <link>https://wordpress.org/support/topic/test-topic/</link>
                </item>
            </channel>
        </rss>
        """
        mock_get.return_value = mock_response
        
        result = scrape_wordpress()
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["author"], "PluginUser")
        self.assertEqual(result[0]["rating"], "5")
        self.assertEqual(result[0]["title"], "5/5 stars - Outstanding plugin!")
        self.assertIn("anti-spam", result[0]["content"])

    @patch("requests.get")
    def test_scrape_wordpress_none_elements(self, mock_get):
        """
        测试 WordPress 报文丢失关键节点（全 None）时的防御性容错保护分支（符合 Rule 3.2，不抛出 AttributeError）。
        Test the defensive fault-tolerance protective branch when WordPress RSS misses key nodes (all None),
        ensuring no AttributeError is raised (in compliance with Rule 3.2).
        """
        mock_response = MagicMock()
        mock_response.status_code = 200
        # 故意缺失 dc:creator, title, description, pubdate, link 等节点
        # Deliberately missing key elements
        mock_response.content = b"""
        <rss>
            <channel>
                <item>
                </item>
            </channel>
        </rss>
        """
        mock_get.return_value = mock_response
        
        # 执行抓取，不能发生崩溃
        # Run scraper, must not crash
        result = scrape_wordpress()
        
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["author"], "Anonymous")
        self.assertEqual(result[0]["rating"], "N/A")
        self.assertEqual(result[0]["title"], "No Title")
        self.assertEqual(result[0]["content"], "")
        self.assertEqual(result[0]["time"], "N/A")

    @patch("requests.get")
    def test_scrape_wordpress_http_error(self, mock_get):
        """
        测试 WordPress 接口网络超时或报错处理。
        Test WordPress interface network timeout or error handling.
        """
        mock_get.side_effect = Exception("Read timed out")
        
        result = scrape_wordpress()
        self.assertEqual(len(result), 0)

if __name__ == "__main__":
    unittest.main()
