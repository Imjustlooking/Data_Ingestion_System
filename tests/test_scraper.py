import unittest
from unittest.mock import patch, MagicMock
import requests
import json
import sys
import os

# 将当前脚本所在的目录（即 tests/ 目录）添加到 sys.path 中，以确保能够正确导入同级目录下的 test_sources 模块。
# Add the current script's directory (i.e., 'tests/' directory) to sys.path to ensure that the sibling 'test_sources' module can be imported properly.
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

# 导入被测试的模块函数
from test_sources import (
    test_amazon_reviews,
    test_app_store_reviews,
    test_reddit_comments,
    test_trustpilot_reviews
)

class TestScraperFeasibility(unittest.TestCase):
    """
    针对 test_sources.py 中所有抓取路径和逻辑分支的单元测试类。
    使用 mock 模拟网络请求以保证测试在离线和 CI 环境中稳定运行。
    """

    # ==========================================
    # 1. test_amazon_reviews 单元测试
    # ==========================================
    
    @patch("requests.get")
    def test_amazon_reviews_success_no_captcha(self, mock_get):
        """测试亚马逊页面成功获取且未触发验证码的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.text = "<html><body><h1>MacBook Air M1 Product</h1></body></html>"
        mock_response.headers = {"Content-Type": "text/html"}
        mock_get.return_value = mock_response
        
        result = test_amazon_reviews("B08N5WRWNW")
        
        self.assertEqual(result["source"], "Amazon Product Page")
        self.assertEqual(result["status"], "Success")
        self.assertEqual(result["feasibility"], "High/Medium (If no CAPTCHA triggered)")
        self.assertIn("成功获取商品页面", result["details"])

    @patch("requests.get")
    def test_amazon_reviews_blocked_by_captcha(self, mock_get):
        """测试亚马逊页面返回，但触发验证码/机器人检测的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        # 模拟触发验证码的特定字符
        mock_response.text = "<html><body>CAPTCHA error: Please solve the robot test. contact api-services-support@amazon.com</body></html>"
        mock_response.headers = {"Content-Type": "text/html"}
        mock_get.return_value = mock_response
        
        result = test_amazon_reviews("B08N5WRWNW")
        
        self.assertEqual(result["source"], "Amazon Product Page")
        self.assertEqual(result["status"], "Blocked (CAPTCHA/Anti-bot)")
        self.assertEqual(result["feasibility"], "Low (Requires residential proxies/session cookies/CAPTCHA solver)")
        self.assertIn("验证码页面", result["details"])

    @patch("requests.get")
    def test_amazon_reviews_http_non_200(self, mock_get):
        """测试亚马逊请求返回非 200 错误（如 404 或 503）的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 404
        mock_response.headers = {}
        mock_response.text = "Not Found"
        mock_get.return_value = mock_response
        
        result = test_amazon_reviews("B08N5WRWNW")
        
        self.assertEqual(result["source"], "Amazon Product Page")
        self.assertEqual(result["status"], "HTTP 404")
        self.assertEqual(result["feasibility"], "Low")
        self.assertIn("404", result["details"])

    @patch("requests.get")
    def test_amazon_reviews_exception(self, mock_get):
        """测试亚马逊请求发生异常（如连接超时）的分支"""
        mock_get.side_effect = requests.exceptions.Timeout("Connection timed out")
        
        result = test_amazon_reviews("B08N5WRWNW")
        
        self.assertEqual(result["source"], "Amazon Product Page")
        self.assertEqual(result["status"], "Error")
        self.assertEqual(result["feasibility"], "Low")
        self.assertIn("Connection timed out", result["details"])


    # ==========================================
    # 2. test_app_store_reviews 单元测试
    # ==========================================

    @patch("requests.get")
    def test_app_store_reviews_success_list(self, mock_get):
        """测试苹果 App Store 成功返回评论列表的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        # 模拟 App Store 正常的 JSON 数据结构
        mock_response.json.return_value = {
            "feed": {
                "entry": [
                    {"im:name": {"label": "Slack"}},  # 第0个条目是App本身信息
                    {
                        "id": {"label": "12345"},
                        "author": {"name": {"label": "User A"}},
                        "title": {"label": "Great app!"},
                        "im:rating": {"label": "5"},
                        "content": {"label": "Really love the integrations on Slack."}
                    }
                ]
            }
        }
        mock_get.return_value = mock_response
        
        result = test_app_store_reviews("518218114")
        
        self.assertEqual(result["source"], "Apple App Store API")
        self.assertEqual(result["status"], "Success")
        self.assertEqual(result["feasibility"], "High")
        self.assertIn("成功从公开的 RSS JSON 订阅源中提取到 1 条评论", result["details"])

    @patch("requests.get")
    def test_app_store_reviews_success_single(self, mock_get):
        """测试苹果 App Store 返回单条评论（以字典形式，而非列表）的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "feed": {
                "entry": {
                    "id": {"label": "12345"},
                    "im:rating": {"label": "4"},
                    "title": {"label": "Nice"},
                    "content": {"label": "Good job."}
                }
            }
        }
        mock_get.return_value = mock_response
        
        result = test_app_store_reviews("518218114")
        
        self.assertEqual(result["source"], "Apple App Store API")
        self.assertEqual(result["status"], "Success (Single Review)")
        self.assertEqual(result["feasibility"], "High")
        self.assertIn("成功获取单条用户评论", result["details"])

    @patch("requests.get")
    def test_app_store_reviews_format_changed(self, mock_get):
        """测试苹果 App Store 返回的 JSON 格式变动或不含 entries 的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "feed": {
                "title": {"label": "No entries feed"},
                # 缺失 entry 字段
            }
        }
        mock_get.return_value = mock_response
        
        result = test_app_store_reviews("518218114")
        
        self.assertEqual(result["source"], "Apple App Store API")
        self.assertEqual(result["status"], "Format changed or empty")
        self.assertEqual(result["feasibility"], "Medium")
        self.assertIn("entry 结构与预期不符", result["details"])

    @patch("requests.get")
    def test_app_store_reviews_non_200(self, mock_get):
        """测试苹果 App Store 请求返回非 200 的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 500
        mock_get.return_value = mock_response
        
        result = test_app_store_reviews("518218114")
        
        self.assertEqual(result["source"], "Apple App Store API")
        self.assertEqual(result["status"], "HTTP 500")
        self.assertEqual(result["feasibility"], "Low")
        self.assertIn("无法访问该订阅源", result["details"])

    @patch("requests.get")
    def test_app_store_reviews_exception(self, mock_get):
        """测试苹果 App Store 异常分支"""
        mock_get.side_effect = Exception("SSL Error")
        
        result = test_app_store_reviews("518218114")
        
        self.assertEqual(result["source"], "Apple App Store API")
        self.assertEqual(result["status"], "Error")
        self.assertEqual(result["feasibility"], "Low")
        self.assertIn("SSL Error", result["details"])


    # ==========================================
    # 3. test_reddit_comments 单元测试
    # ==========================================

    @patch("requests.get")
    def test_reddit_comments_success(self, mock_get):
        """测试 Reddit JSON 数据成功获取并解析的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "children": [
                    {
                        "data": {
                            "author": "reddit_user_1",
                            "body": "This refrigerator works great, very quiet.",
                            "created_utc": 1690000000.0
                        }
                    }
                ]
            }
        }
        mock_get.return_value = mock_response
        
        result = test_reddit_comments("appliances")
        
        self.assertEqual(result["source"], "Reddit JSON Feed")
        self.assertEqual(result["status"], "Success")
        self.assertEqual(result["feasibility"], "High")
        self.assertIn("成功提取到 1 条讨论内容", result["details"])

    @patch("requests.get")
    def test_reddit_comments_empty(self, mock_get):
        """测试 Reddit 返回空列表的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.json.return_value = {
            "data": {
                "children": []
            }
        }
        mock_get.return_value = mock_response
        
        result = test_reddit_comments("appliances")
        
        self.assertEqual(result["source"], "Reddit JSON Feed")
        self.assertEqual(result["status"], "Empty list")
        self.assertEqual(result["feasibility"], "Medium")
        self.assertIn("未返回任何条目", result["details"])

    @patch("requests.get")
    def test_reddit_comments_non_200(self, mock_get):
        """测试 Reddit 返回 429 Too Many Requests 等非 200 状态的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 429
        mock_get.return_value = mock_response
        
        result = test_reddit_comments("appliances")
        
        self.assertEqual(result["source"], "Reddit JSON Feed")
        self.assertEqual(result["status"], "HTTP 429")
        self.assertEqual(result["feasibility"], "Low")
        self.assertIn("429", result["details"])

    @patch("requests.get")
    def test_reddit_comments_exception(self, mock_get):
        """测试 Reddit 发生异常分支"""
        mock_get.side_effect = Exception("JSON Decode Error")
        
        result = test_reddit_comments("appliances")
        
        self.assertEqual(result["source"], "Reddit JSON Feed")
        self.assertEqual(result["status"], "Error")
        self.assertEqual(result["feasibility"], "Low")
        self.assertIn("JSON Decode Error", result["details"])


    # ==========================================
    # 4. test_trustpilot_reviews 单元测试
    # ==========================================

    @patch("requests.get")
    def test_trustpilot_reviews_cloudflare(self, mock_get):
        """测试 Trustpilot 返回 Cloudflare 验证页面的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b"<html><body>Checking your browser before accessing trustpilot.com... cloudflare challenge-platform</body></html>"
        mock_response.text = "<html><body>Checking your browser before accessing trustpilot.com... cloudflare challenge-platform</body></html>"
        mock_get.return_value = mock_response
        
        result = test_trustpilot_reviews("www.amazon.com")
        
        self.assertEqual(result["source"], "Trustpilot Scraper")
        self.assertEqual(result["status"], "Blocked (Cloudflare)")
        self.assertEqual(result["feasibility"], "Low")
        self.assertIn("Cloudflare 人机验证防护", result["details"])

    @patch("requests.get")
    def test_trustpilot_reviews_json_ld(self, mock_get):
        """测试 Trustpilot 页面中成功找到 JSON-LD 标签的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b'<html><body><script type="application/ld+json">{"@context": "http://schema.org"}</script></body></html>'
        mock_response.text = '<html><body><script type="application/ld+json">{"@context": "http://schema.org"}</script></body></html>'
        mock_get.return_value = mock_response
        
        result = test_trustpilot_reviews("www.amazon.com")
        
        self.assertEqual(result["source"], "Trustpilot Scraper")
        self.assertEqual(result["status"], "Success")
        self.assertEqual(result["feasibility"], "High")
        self.assertIn("JSON-LD 结构化数据", result["details"])

    @patch("requests.get")
    def test_trustpilot_reviews_html_fallback(self, mock_get):
        """测试 Trustpilot 找不到 JSON-LD，但成功找到 <article> 标签的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b'<html><body><article>Review 1</article><article>Review 2</article></body></html>'
        mock_response.text = '<html><body><article>Review 1</article><article>Review 2</article></body></html>'
        mock_get.return_value = mock_response
        
        result = test_trustpilot_reviews("www.amazon.com")
        
        self.assertEqual(result["source"], "Trustpilot Scraper")
        self.assertEqual(result["status"], "Success (HTML)")
        self.assertEqual(result["feasibility"], "Medium-High")
        self.assertIn("匹配到 2 个评论标签", result["details"])

    @patch("requests.get")
    def test_trustpilot_reviews_no_reviews(self, mock_get):
        """测试 Trustpilot 页面解析为空（未匹配到 JSON-LD 及 article 标签）的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 200
        mock_response.content = b'<html><body><div>Welcome to Trustpilot</div></body></html>'
        mock_response.text = '<html><body><div>Welcome to Trustpilot</div></body></html>'
        mock_get.return_value = mock_response
        
        result = test_trustpilot_reviews("www.amazon.com")
        
        self.assertEqual(result["source"], "Trustpilot Scraper")
        self.assertEqual(result["status"], "No reviews found")
        self.assertEqual(result["feasibility"], "Low-Medium")
        self.assertIn("未解析出评论元素", result["details"])

    @patch("requests.get")
    def test_trustpilot_reviews_non_200(self, mock_get):
        """测试 Trustpilot 返回非 200 状态的分支"""
        mock_response = MagicMock()
        mock_response.status_code = 403
        mock_get.return_value = mock_response
        
        result = test_trustpilot_reviews("www.amazon.com")
        
        self.assertEqual(result["source"], "Trustpilot Scraper")
        self.assertEqual(result["status"], "HTTP 403")
        self.assertEqual(result["feasibility"], "Low")
        self.assertIn("非 200 状态码", result["details"])

    @patch("requests.get")
    def test_trustpilot_reviews_exception(self, mock_get):
        """测试 Trustpilot 异常分支"""
        mock_get.side_effect = Exception("Read Timeout")
        
        result = test_trustpilot_reviews("www.amazon.com")
        
        self.assertEqual(result["source"], "Trustpilot Scraper")
        self.assertEqual(result["status"], "Error")
        self.assertEqual(result["feasibility"], "Low")
        self.assertIn("Read Timeout", result["details"])

if __name__ == "__main__":
    unittest.main()
