import requests
from bs4 import BeautifulSoup
import json
import time

# 定义通用的 HTTP 请求头，模拟真实的浏览器请求，以降低被网站直接拦截的概率
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
    "Connection": "keep-alive",
}

def test_amazon_reviews(asin="B08N5WRWNW"):
    """
    测试抓取亚马逊商品评论页面的可行性。
    亚马逊拥有极强的反爬虫机制（包括 CAPTCHA 验证码、频繁的 503 错误或 404 重定向）。
    
    参数:
        asin (str): 亚马逊商品唯一标识码 (ASIN)。
    
    返回:
        dict: 包含数据源名称、请求状态、可行性评估及详细信息的字典。
    """
    # 尝试使用商品详情页的 URL 样式进行探测
    url = f"https://www.amazon.com/dp/{asin}"
    print(f"\n[测试 1] 正在测试亚马逊商品页的可行性 (ASIN: {asin})...")
    print(f"目标 URL: {url}")
    
    try:
        # 发送 HTTP GET 请求，设置 10 秒超时
        response = requests.get(url, headers=HEADERS, timeout=10)
        print(f"响应状态码: {response.status_code}")
        
        # 打印响应头，方便排查是否使用了特定反爬网关（如 Cloudflare 或 CloudFront）
        print(f"响应头: {dict(response.headers)}")
        snippet = response.text[:500].replace('\n', ' ')
        print(f"页面内容片段: {snippet}")
        
        if response.status_code == 200:
            # 检测页面中是否包含反爬机器人提示或验证码关键字
            if "api-services-support@amazon.com" in response.text or "captcha" in response.text.lower() or "robot" in response.text.lower():
                return {
                    "source": "Amazon Product Page",
                    "status": "Blocked (CAPTCHA/Anti-bot)",
                    "feasibility": "Low (Requires residential proxies/session cookies/CAPTCHA solver)",
                    "details": "亚马逊检测到了自动化请求，并返回了验证码页面。"
                }
            return {
                "source": "Amazon Product Page",
                "status": "Success",
                "feasibility": "High/Medium (If no CAPTCHA triggered)",
                "details": "成功获取商品页面，未触发验证码。"
            }
        else:
            return {
                "source": "Amazon Product Page",
                "status": f"HTTP {response.status_code}",
                "feasibility": "Low",
                "details": f"服务器返回了非 200 的状态码: {response.status_code}"
            }
    except Exception as e:
        return {
            "source": "Amazon Product Page",
            "status": "Error",
            "feasibility": "Low",
            "details": f"请求发生异常: {str(e)}"
        }

def test_app_store_reviews(app_id="518218114"):
    """
    测试通过苹果 App Store RSS 服务的 JSON 订阅源获取应用评论的可行性。
    该 API 是公开且无需身份验证的，非常适合做持续增量采集。
    
    参数:
        app_id (str): 苹果 App Store 的应用 ID。
        
    返回:
        dict: 可行性评估字典。
    """
    url = f"https://itunes.apple.com/us/rss/customerreviews/id={app_id}/json"
    print(f"\n[测试 2] 正在测试苹果 App Store RSS 订阅源 (应用 ID: {app_id})...")
    print(f"目标 URL: {url}")
    
    try:
        # 使用简化的 User-Agent 即可，避免触发不必要的反爬规则
        custom_headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(url, headers=custom_headers, timeout=10)
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            feed = data.get("feed", {})
            entries = feed.get("entry", [])
            print(f"订阅源中的总条目数: {len(entries)}")
            
            # 若包含列表条目，表明存在评论数据
            if isinstance(entries, list) and len(entries) > 0:
                # App Store 订阅源中，列表的第 0 个通常是应用本身的信息，第 1 个起才是用户评论
                reviews_count = len(entries) - 1
                sample = entries[1] if len(entries) > 1 else entries[0]
                rating = sample.get("im:rating", {}).get("label", "N/A")
                title = sample.get("title", {}).get("label", "N/A")
                content = sample.get("content", {}).get("label", "N/A")
                
                print(f"提取的样例评论信息:")
                print(f"  - 评分 (Rating): {rating}")
                print(f"  - 标题 (Title): {title}")
                print(f"  - 内容 (Content): {content[:100]}...")
                
                return {
                    "source": "Apple App Store API",
                    "status": "Success",
                    "feasibility": "High",
                    "details": f"成功从公开的 RSS JSON 订阅源中提取到 {reviews_count} 条评论。"
                }
            elif isinstance(entries, dict):
                # 只有单条评论时，entry 字段可能是一个字典而不是列表
                print("提取到了单条评论数据。")
                return {
                    "source": "Apple App Store API",
                    "status": "Success (Single Review)",
                    "feasibility": "High",
                    "details": "成功获取单条用户评论。"
                }
            else:
                keys = list(feed.keys())
                print(f"订阅源的 Key 列表: {keys}")
                return {
                    "source": "Apple App Store API",
                    "status": "Format changed or empty",
                    "feasibility": "Medium",
                    "details": f"成功返回 JSON，但 entry 结构与预期不符。可用的 keys: {keys}"
                }
        else:
            return {
                "source": "Apple App Store API",
                "status": f"HTTP {response.status_code}",
                "feasibility": "Low",
                "details": f"无法访问该订阅源，HTTP 状态码: {response.status_code}"
            }
    except Exception as e:
        return {
            "source": "Apple App Store API",
            "status": "Error",
            "feasibility": "Low",
            "details": f"请求发生异常: {str(e)}"
        }

def test_reddit_comments(subreddit="appliances"):
    """
    测试获取 Reddit 论坛评论/产品讨论的可行性。
    Reddit 允许通过在板块 URL 后面追加 .json 来直接获取结构化数据，非常利于开发。
    
    参数:
        subreddit (str): 板块名称。
        
    返回:
        dict: 可行性评估字典。
    """
    url = f"https://www.reddit.com/r/{subreddit}/comments.json"
    print(f"\n[测试 3] 正在测试 Reddit JSON 订阅源 (板块: r/{subreddit})...")
    print(f"目标 URL: {url}")
    
    try:
        # Reddit 会拦截默认的 python-requests UA，需要设置带有描述性质的 User-Agent
        reddit_headers = {
            "User-Agent": "python:sentiment-scraper-test:v1.0 (by /u/yourusername)"
        }
        response = requests.get(url, headers=reddit_headers, timeout=10)
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            data = response.json()
            children = data.get("data", {}).get("children", [])
            print(f"获取到帖子/评论总数: {len(children)}")
            
            if children:
                sample = children[0].get("data", {})
                author = sample.get("author")
                # 评论包含 'body'，帖子包含 'title'
                body = sample.get("body", sample.get("title", "")) 
                created_utc = sample.get("created_utc")
                
                print(f"提取的样例内容:")
                print(f"  - 作者 (Author): {author}")
                print(f"  - 发布时间 (Created UTC): {created_utc}")
                print(f"  - 内容 (Content): {body[:100]}...")
                
                return {
                    "source": "Reddit JSON Feed",
                    "status": "Success",
                    "feasibility": "High",
                    "details": f"成功提取到 {len(children)} 条讨论内容，且包含作者、评论内容和时间戳。"
                }
            else:
                return {
                    "source": "Reddit JSON Feed",
                    "status": "Empty list",
                    "feasibility": "Medium",
                    "details": "JSON 解析成功，但未返回任何条目。"
                }
        else:
            return {
                "source": "Reddit JSON Feed",
                "status": f"HTTP {response.status_code}",
                "feasibility": "Low",
                "details": f"Reddit 返回了异常的状态码: {response.status_code}。"
            }
    except Exception as e:
        return {
            "source": "Reddit JSON Feed",
            "status": "Error",
            "feasibility": "Low",
            "details": f"请求发生异常: {str(e)}"
        }

def test_trustpilot_reviews(domain="www.amazon.com"):
    """
    测试抓取 Trustpilot 商家评论的可行性。
    Trustpilot 包含结构化的 JSON-LD 标签，方便提取，但也部署了 Cloudflare。
    
    参数:
        domain (str): 被评价的商家域名。
        
    返回:
        dict: 可行性评估字典。
    """
    url = f"https://www.trustpilot.com/review/{domain}"
    print(f"\n[测试 4] 正在测试 Trustpilot 爬虫可行性 (商家: {domain})...")
    print(f"目标 URL: {url}")
    
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        print(f"响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, "html.parser")
            
            # 检测是否被 Cloudflare 拦截
            if "cloudflare" in response.text.lower() or "challenge-platform" in response.text.lower():
                return {
                    "source": "Trustpilot Scraper",
                    "status": "Blocked (Cloudflare)",
                    "feasibility": "Low",
                    "details": "Trustpilot 启用了 Cloudflare 人机验证防护。"
                }
            
            # 尝试直接解析 JSON-LD 结构化数据
            json_ld_script = soup.find("script", type="application/ld+json")
            if json_ld_script:
                return {
                    "source": "Trustpilot Scraper",
                    "status": "Success",
                    "feasibility": "High",
                    "details": "成功在页面中找到并解析出 JSON-LD 结构化数据。"
                }
            
            # 备用方案：解析 HTML 中的 <article> 标签
            reviews = soup.find_all("article")
            if reviews:
                return {
                    "source": "Trustpilot Scraper",
                    "status": "Success (HTML)",
                    "feasibility": "Medium-High",
                    "details": f"在 HTML 结构中成功匹配到 {len(reviews)} 个评论标签。"
                }
            
            return {
                "source": "Trustpilot Scraper",
                "status": "No reviews found",
                "feasibility": "Low-Medium",
                "details": "页面已成功加载，但未解析出评论元素。"
            }
        else:
            return {
                "source": "Trustpilot Scraper",
                "status": f"HTTP {response.status_code}",
                "feasibility": "Low",
                "details": f"服务器返回了非 200 状态码: {response.status_code}。"
            }
    except Exception as e:
        return {
            "source": "Trustpilot Scraper",
            "status": "Error",
            "feasibility": "Low",
            "details": f"请求发生异常: {str(e)}"
        }

def main():
    print("="*60)
    print("正在启动数据源可行性测试脚本...")
    print("="*60)
    
    results = []
    
    # 1. 测试亚马逊 (产品 ASIN: B08N5WRWNW)
    results.append(test_amazon_reviews("B08N5WRWNW"))
    time.sleep(2)
    
    # 2. 测试苹果 App Store (应用 ID: 284882215)
    results.append(test_app_store_reviews("284882215"))
    time.sleep(2)
    
    # 3. 测试 Reddit (版块: appliances)
    results.append(test_reddit_comments("appliances"))
    time.sleep(2)
    
    # 4. 测试 Trustpilot (商家: www.amazon.com)
    results.append(test_trustpilot_reviews("www.amazon.com"))
    
    print("\n" + "="*60)
    print("数据源可行性测试汇总报告")
    print("="*60)
    print(f"{'数据源 (Source)':<22} | {'状态 (Status)':<25} | {'可行性 (Feasibility)':<20}")
    print("-"*72)
    # 优先显示 Feasibility 较高的选项
    for res in sorted(results, key=lambda x: "High" in x['feasibility'] or "Medium" in x['feasibility'], reverse=True):
        print(f"{res['source']:<22} | {res['status']:<25} | {res['feasibility']:<20}")
        print(f"  └ 详细信息: {res['details']}")
    print("="*60)

if __name__ == "__main__":
    main()
