# 导入所需的标准库、网络库、解析库和 Google Play 爬虫模块
# Import the required standard libraries, network libraries, parser, and Google Play scraper module
import requests
from bs4 import BeautifulSoup
import json
import time
import re
from datetime import datetime
from google_play_scraper import Sort, reviews as play_store_reviews

# 统一的 HTTP 请求头，模拟桌面浏览器以减少被网站直接封禁拦截的概率
# Unified HTTP request headers simulating a desktop browser to reduce blocking risks
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
}

# ==========================================
# 1. 可行评论源测试函数 (Feasible Sources)
# ==========================================

def test_app_store_reviews(app_id="618783545") -> dict:
    """
    测试通过 App Store RSS JSON 接口获取 Slack 用户评价的可行性。
    Test the feasibility of fetching Slack user reviews via the App Store RSS JSON API.
    
    参数/Parameters:
        app_id: 苹果 App Store 应用 ID / Apple App Store App ID
        
    返回/Returns:
        dict: 可行性测试结果字典 / Dict of feasibility test results
    """
    url = f"https://itunes.apple.com/us/rss/customerreviews/limit=10/id={app_id}/json"
    print(f"\n[测试 - App Store] 正在请求 RSS 接口 / Requesting App Store RSS JSON API...")
    print(f"目标 URL: {url}")
    
    try:
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if response.status_code == 200:
            data = response.json()
            entries = data.get("feed", {}).get("entry", [])
            
            if isinstance(entries, list) and len(entries) > 1:
                sample = entries[1]
                rating = sample.get("im:rating", {}).get("label", "N/A")
                content = sample.get("content", {}).get("label", "").strip()[:50] + "..."
                return {
                    "source": "Apple App Store",
                    "status": "Success",
                    "feasibility": "High",
                    "details": f"成功获取到 {len(entries)-1} 条真实评论。样例评分: {rating}, 内容: {content}"
                }
            return {
                "source": "Apple App Store",
                "status": "Success (Empty)",
                "feasibility": "Medium",
                "details": "接口响应成功，但未解析出有效的评论数据列表。"
            }
        return {
            "source": "Apple App Store",
            "status": f"HTTP {response.status_code}",
            "feasibility": "Low",
            "details": f"服务器返回了非 200 的状态码: {response.status_code}"
        }
    except Exception as e:
        return {
            "source": "Apple App Store",
            "status": "Error",
            "feasibility": "Low",
            "details": f"网络请求或解析异常: {str(e)}"
        }

def test_play_store_reviews(app_id="com.Slack") -> dict:
    """
    测试通过 google-play-scraper 库协议获取 Google Play 评论的可行性。
    Test the feasibility of fetching Google Play reviews via the google-play-scraper library protocol.
    
    参数/Parameters:
        app_id: 谷歌商店应用包名 (如 com.Slack) / Google Play App package name (e.g. com.Slack)
        
    返回/Returns:
        dict: 可行性测试结果字典 / Dict of feasibility test results
    """
    print(f"\n[测试 - Google Play] 正在调用 Scraper 库抓取评论 / Fetching Google Play reviews via Scraper library...")
    print(f"目标 App ID: {app_id}")
    
    try:
        # 抓取最新 10 条美区英文评论
        # Fetch 10 newest English reviews in the US market
        result, _ = play_store_reviews(
            app_id,
            lang='en',
            country='us',
            sort=Sort.NEWEST,
            count=10
        )
        if result:
            sample = result[0]
            rating = sample.get("score", "N/A")
            content = sample.get("content", "").strip()[:50] + "..."
            return {
                "source": "Google Play Store",
                "status": "Success",
                "feasibility": "High",
                "details": f"成功获取到 {len(result)} 条真实评论。样例评分: {rating}, 内容: {content}"
            }
        return {
            "source": "Google Play Store",
            "status": "Success (Empty)",
            "feasibility": "Medium",
            "details": "库返回空数据列表，无最新用户评价。"
        }
    except Exception as e:
        return {
            "source": "Google Play Store",
            "status": "Error",
            "feasibility": "Low",
            "details": f"调用 Google Play Scraper 库发生异常: {str(e)}"
        }

def test_steam_reviews(app_id="292030") -> dict:
    """
    测试通过 Steam Store Reviews API 获取玩家评测的可行性。
    Test the feasibility of fetching player reviews via the Steam Store Reviews API.
    
    参数/Parameters:
        app_id: 游戏 App ID / Game App ID
        
    返回/Returns:
        dict: 可行性测试结果字典 / Dict of feasibility test results
    """
    url = f"https://store.steampowered.com/appreviews/{app_id}?json=1&num_per_page=10"
    print(f"\n[测试 - Steam Reviews] 正在请求 Steam API / Requesting Steam Store Reviews API...")
    print(f"目标 URL: {url}")
    
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            data = response.json()
            raw_reviews = data.get("reviews", [])
            if raw_reviews:
                sample = raw_reviews[0]
                rating = "Recommended (Positive)" if sample.get("voted_up") else "Not Recommended (Negative)"
                content = sample.get("review", "").strip()[:50] + "..."
                return {
                    "source": "Steam Game Reviews",
                    "status": "Success",
                    "feasibility": "High",
                    "details": f"成功获取到 {len(raw_reviews)} 条玩家评论。自带情绪标签: {rating}, 评测内容: {content}"
                }
            return {
                "source": "Steam Game Reviews",
                "status": "Success (Empty)",
                "feasibility": "Medium",
                "details": "API 响应正常，但未查找到玩家评测记录。"
            }
        return {
            "source": "Steam Game Reviews",
            "status": f"HTTP {response.status_code}",
            "feasibility": "Low",
            "details": f"API 返回非 200 响应状态码: {response.status_code}"
        }
    except Exception as e:
        return {
            "source": "Steam Game Reviews",
            "status": "Error",
            "feasibility": "Low",
            "details": f"网络请求异常: {str(e)}"
        }

def test_wordpress_reviews(plugin_name="akismet") -> dict:
    """
    测试通过 WordPress Plugin XML RSS 获取用户评测的可行性。
    Test the feasibility of fetching WordPress plugin reviews via the Plugin support XML RSS Feed.
    
    参数/Parameters:
        plugin_name: 插件标识名称 / Plugin slug name
        
    返回/Returns:
        dict: 可行性测试结果字典 / Dict of feasibility test results
    """
    url = f"https://wordpress.org/support/plugin/{plugin_name}/reviews/feed/"
    print(f"\n[测试 - WordPress] 正在请求 RSS Feed 接口 / Requesting WordPress Plugin RSS Feed...")
    print(f"目标 URL: {url}")
    
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, "html.parser")
            items = soup.find_all("item")
            if items:
                sample = items[0]
                title = sample.find("title").text.strip() if sample.find("title") else "No Title"
                # 正则匹配标题里的星级
                # Match rating in title via regex
                rating_match = re.search(r"(\d)/5 stars", title)
                rating = rating_match.group(1) if rating_match else "N/A"
                
                desc_el = sample.find("description")
                content = BeautifulSoup(desc_el.text, "html.parser").text.strip()[:50] + "..." if desc_el else "No Content"
                
                return {
                    "source": "WordPress Plugins",
                    "status": "Success",
                    "feasibility": "High",
                    "details": f"成功读取到 {len(items)} 条 XML 用户评论。提取评分: {rating}, 标题: {title}, 正文: {content}"
                }
            return {
                "source": "WordPress Plugins",
                "status": "Success (Empty)",
                "feasibility": "Medium",
                "details": "XML 解析成功，但未在 RSS 中匹配到 item 节点。"
            }
        return {
            "source": "WordPress Plugins",
            "status": f"HTTP {response.status_code}",
            "feasibility": "Low",
            "details": f"接口返回非 200 响应状态码: {response.status_code}"
        }
    except Exception as e:
        return {
            "source": "WordPress Plugins",
            "status": "Error",
            "feasibility": "Low",
            "details": f"网络请求异常: {str(e)}"
        }

# ==========================================
# 2. 受阻评论源测试函数 (Blocked/Restricted Sources)
# ==========================================

def test_amazon_reviews(asin="B08N5WRWNW") -> dict:
    """
    测试亚马逊用户评价抓取的可行性（易触发 CAPTCHA）。
    Test the feasibility of fetching Amazon reviews (prone to CAPTCHA blocking).
    """
    url = f"https://www.amazon.com/dp/{asin}"
    print(f"\n[测试 - Amazon] 发送 HTTP 请求测试 / Testing Amazon product page access...")
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            if "captcha" in response.text.lower() or "robot" in response.text.lower():
                return {
                    "source": "Amazon",
                    "status": "Blocked (CAPTCHA)",
                    "feasibility": "Low",
                    "details": "亚马逊安全机制拦截，重定向到了人机图形验证码页面。"
                }
            return {
                "source": "Amazon",
                "status": "Success",
                "feasibility": "Medium-Low",
                "details": "成功获取，但在定时采集时极易触发拦截。"
            }
        return {
            "source": "Amazon",
            "status": f"HTTP {response.status_code}",
            "feasibility": "Low",
            "details": f"被亚马逊网关拦截阻断，状态码: {response.status_code}"
        }
    except Exception as e:
        return {
            "source": "Amazon",
            "status": "Error",
            "feasibility": "Low",
            "details": f"请求发生异常: {str(e)}"
        }

def test_bestbuy_reviews(sku="5721600") -> dict:
    """
    测试百思买评论页面抓取的可行性（易被 Akamai 网关阻断超时）。
    Test the feasibility of fetching Best Buy reviews (prone to Akamai gateway timeouts).
    """
    url = f"https://www.bestbuy.com/site/reviews/{sku}"
    print(f"\n[测试 - Best Buy] 发送 HTTP 请求测试 / Testing Best Buy reviews access...")
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            return {
                "source": "Best Buy",
                "status": "Success",
                "feasibility": "Medium-Low",
                "details": "当前成功访问，但存在高级 Akamai 安全网关防护。"
            }
        return {
            "source": "Best Buy",
            "status": f"HTTP {response.status_code}",
            "feasibility": "Low",
            "details": f"被 Akamai 安全网关阻断，状态码: {response.status_code}"
        }
    except Exception as e:
        return {
            "source": "Best Buy",
            "status": "Blocked (Timeout)",
            "feasibility": "Low",
            "details": f"请求连接发生超时或重连失败: {str(e)}"
        }

def test_reddit_comments(subreddit="appliances") -> dict:
    """
    测试 Reddit 板块公共评论 JSON 接口的可行性（易触发 403 封禁）。
    Test the feasibility of Reddit public JSON feed access (prone to HTTP 403 bans).
    """
    url = f"https://www.reddit.com/r/{subreddit}/comments.json"
    print(f"\n[测试 - Reddit] 发送 HTTP 请求测试 / Testing Reddit JSON Feed access...")
    try:
        reddit_headers = {"User-Agent": "python:sentiment-scraper-test:v1.0 (by /u/aric2)"}
        response = requests.get(url, headers=reddit_headers, timeout=10)
        if response.status_code == 200:
            return {
                "source": "Reddit",
                "status": "Success",
                "feasibility": "Medium-Low",
                "details": "获取正常，但 Reddit 极其频繁地限制非代理 IP 访问。"
            }
        return {
            "source": "Reddit",
            "status": f"Blocked (HTTP {response.status_code})",
            "feasibility": "Low",
            "details": f"被 Reddit 板块频控机制封锁，状态码: {response.status_code}"
        }
    except Exception as e:
        return {
            "source": "Reddit",
            "status": "Error",
            "feasibility": "Low",
            "details": f"请求发生异常: {str(e)}"
        }

def test_trustpilot_reviews(domain="www.amazon.com") -> dict:
    """
    测试 Trustpilot 评分页面抓取的可行性（CF 防护盾）。
    Test the feasibility of Trustpilot reviews page access (Cloudflare shield).
    """
    url = f"https://www.trustpilot.com/review/{domain}"
    print(f"\n[测试 - Trustpilot] 发送 HTTP 请求测试 / Testing Trustpilot access...")
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            if "cloudflare" in response.text.lower() or "challenge-platform" in response.text.lower():
                return {
                    "source": "Trustpilot",
                    "status": "Blocked (Cloudflare)",
                    "feasibility": "Low",
                    "details": "Trustpilot 启用了 Cloudflare 人机安全质询防护。"
                }
            return {
                "source": "Trustpilot",
                "status": "Success",
                "feasibility": "Medium-Low",
                "details": "当前获取成功，但 Cloudflare 盾可能随机触发。"
            }
        return {
            "source": "Trustpilot",
            "status": f"Blocked (HTTP {response.status_code})",
            "feasibility": "Low",
            "details": f"服务器拒绝请求或安全过滤，状态码: {response.status_code}"
        }
    except Exception as e:
        return {
            "source": "Trustpilot",
            "status": "Error",
            "feasibility": "Low",
            "details": f"请求发生异常: {str(e)}"
        }

# ==========================================
# 3. 脚本主入口执行流程
# ==========================================

def main():
    print("="*80)
    print("正在启动数据源可行性测试脚本 (v2.0)... / Launching feasibility test script...")
    print("="*80)
    
    results = []
    
    # 依次测试所有可行的 4 个源
    # Test all 4 feasible sources sequentially
    results.append(test_app_store_reviews())
    time.sleep(1)
    results.append(test_play_store_reviews())
    time.sleep(1)
    results.append(test_steam_reviews())
    time.sleep(1)
    results.append(test_wordpress_reviews())
    time.sleep(1)
    
    # 依次测试 4 个受阻的源以记录状态
    # Test all 4 blocked sources sequentially to record status
    results.append(test_amazon_reviews())
    time.sleep(1)
    results.append(test_bestbuy_reviews())
    time.sleep(1)
    results.append(test_reddit_comments())
    time.sleep(1)
    results.append(test_trustpilot_reviews())
    
    print("\n" + "="*80)
    print("数据源可行性评估结果汇总报告 / Data Source Feasibility Report Summary")
    print("="*80)
    print(f"{'数据源 (Source)':<25} | {'状态 (Status)':<22} | {'可行性 (Feasibility)':<15}")
    print("-"*80)
    
    # 将测试结果按照可行性由高到低排序输出
    # Sort results by feasibility status from high to low for output
    for res in sorted(results, key=lambda x: "High" in x['feasibility'] or "Medium" in x['feasibility'], reverse=True):
        print(f"{res['source']:<25} | {res['status']:<22} | {res['feasibility']:<15}")
        print(f"  └ 详细信息 / Details: {res['details']}")
    print("="*80)

if __name__ == "__main__":
    main()
