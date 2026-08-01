# 导入所需的标准和第三方包
# Import the required standard and third-party packages
import os
import requests
from bs4 import BeautifulSoup
import json
import time
import re
from datetime import datetime
from google_play_scraper import Sort, reviews as play_store_reviews
import warnings

# 过滤并隐藏 BeautifulSoup 解析 XML 时引发的 HTML 警示
# Filter and suppress BS4 warnings when parsing XML documents
from bs4 import XMLParsedAsHTMLWarning
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

# ====================================================
# 1. 统一的配置参数与请求头
# 1. Unified Configurations and Headers
# ====================================================

# 统一的 HTTP 请求头，模拟桌面浏览器以降低被网站直接封禁拦截的概率
# Unified HTTP request headers simulating a desktop browser to reduce blocking risks
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
}

# 4个可行数据源配置参数
# Configuration parameters for the 4 feasible data sources
CANDIDATES = {
    "app_store": {
        "name": "Apple App Store",
        "app_name": "Slack",
        "url": "https://itunes.apple.com/us/rss/customerreviews/limit=100/id=618783545/json",
        "verification_url": "https://apps.apple.com/us/app/slack/id618783545",
        "category": "办公协作 (Collaboration)",
        "file": "dataset_app_store.json"
    },
    "play_store": {
        "name": "Google Play Store",
        "app_name": "Slack",
        "app_id": "com.Slack",
        "verification_url": "https://play.google.com/store/apps/details?id=com.Slack",
        "category": "办公协作 (Collaboration)",
        "file": "dataset_play_store.json"
    },
    "steam": {
        "name": "Steam Game Reviews",
        "game_name": "The Witcher 3: Wild Hunt",
        "url": "https://store.steampowered.com/appreviews/292030?json=1&num_per_page=100",
        "verification_url": "https://store.steampowered.com/app/292030/The_Witcher_3_Wild_Hunt/",
        "category": "游戏娱乐 (Gaming)",
        "file": "dataset_steam.json"
    },
    "wordpress": {
        "name": "WordPress Plugins",
        "plugin_name": "Akismet",
        "url": "https://wordpress.org/support/plugin/akismet/reviews/feed/",
        "verification_url": "https://wordpress.org/plugins/akismet/",
        "category": "网站插件 (WordPress Plugins)",
        "file": "dataset_wordpress.json"
    }
}

# 全局采集日志追踪列表（保存所有抓取运行的成功、空返回与错误详情）
# Global ingestion run log list preserving success, empty, and exact error details
LAST_INGESTION_LOGS = []

def record_ingestion_log(source: str, product: str, status: str, count: int, error_details: str = None):
    """
    仅在抓取失败或返回为空时记录数据采集的错误信息。
    Record and preserve error details ONLY when a data ingestion run fails or returns empty.
    """
    if status == "SUCCESS":
        return None
    log_entry = {
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "source": source,
        "product": product,
        "status": status,  # "EMPTY", "FAILED"
        "records_fetched": count,
        "error_details": error_details or "Unknown Error"
    }
    LAST_INGESTION_LOGS.append(log_entry)
    return log_entry

def save_dataset_with_metadata(filepath: str, reviews: list[dict], new_inserted_count: int = None) -> dict:
    """
    统一保存数据集并记录总数据量及新增数据量在 JSON 开头。
    Save dataset with metadata (total records & new records count) placed at the beginning of the JSON object.
    
    :param filepath: 保存的 JSON 文件路径 / Target JSON file path
    :param reviews: 评论字典列表 / List of review dictionaries
    :param new_inserted_count: 新增抓取的数据记录量 / Newly fetched count
    :return: 包含元数据与评论列表的完整数据集字典 / Full dataset dictionary
    """
    total = len(reviews)
    new_count = new_inserted_count if new_inserted_count is not None else total
    updated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    dataset_structure = {
        "metadata": {
            "total_records": total,
            "new_records_inserted": new_count,
            "last_updated_at": updated_at
        },
        "reviews": reviews
    }
    
    os.makedirs(os.path.dirname(os.path.abspath(filepath)), exist_ok=True)
    with open(filepath, "w", encoding="utf-8") as f:
        json.dump(dataset_structure, f, indent=4, ensure_ascii=False)
        
    return dataset_structure

def scrape_app_store(config: dict) -> list[dict]:
    """
    抓取并解析 Apple App Store 的应用评论。若抓取失败或为空，记录精确错误原因。
    Fetch and parse App Store application reviews, preserving exact error details upon failure or empty feed.
    """
    print(f"[Ingesting] 正在抓取 Apple App Store / Fetching Apple App Store...")
    try:
        response = requests.get(config["url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if response.status_code == 200:
            data = response.json()
            entries = data.get("feed", {}).get("entry", [])
            if isinstance(entries, list) and len(entries) > 1:
                reviews = []
                retrieved_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                for entry in entries[1:]:
                    review_id = entry.get("id", {}).get("label")
                    author = entry.get("author", {}).get("name", {}).get("label", "Anonymous")
                    rating = entry.get("im:rating", {}).get("label", "N/A")
                    title = entry.get("title", {}).get("label", "No Title")
                    content = entry.get("content", {}).get("label", "").strip()
                    
                    raw_updated = entry.get("updated", {}).get("label", "")
                    pub_time = "N/A"
                    if raw_updated:
                        try:
                            dt = datetime.fromisoformat(raw_updated.replace("Z", "+00:00"))
                            pub_time = dt.strftime("%Y-%m-%d %H:%M:%S")
                        except Exception:
                            pub_time = str(raw_updated)
                    
                    reviews.append({
                        "product": config["app_name"],
                        "category": config["category"],
                        "website": config["name"],
                        "author": author,
                        "rating": rating,
                        "title": title,
                        "content": content,
                        "time": pub_time,
                        "retrieved_at": retrieved_at,
                        "verification_url": config["verification_url"],
                        "is_fallback": False,
                        "review_id": review_id
                    })
                record_ingestion_log(config["name"], config["app_name"], "SUCCESS", len(reviews))
                return reviews
            else:
                err_msg = "iTunes RSS 接口响应 200，但返回的 entry 节点为空或缺少有效评论"
                print(f"[WARN] {err_msg}")
                record_ingestion_log(config["name"], config["app_name"], "EMPTY", 0, err_msg)
        else:
            err_msg = f"HTTP 请求异常，状态码: HTTP {response.status_code}"
            print(f"[ERROR] {err_msg}")
            record_ingestion_log(config["name"], config["app_name"], "FAILED", 0, err_msg)
    except Exception as e:
        err_msg = f"网络请求或解析触发异常: {str(e)}"
        print(f"[ERROR] App Store 抓取失败 / Fetch failed: {err_msg}")
        record_ingestion_log(config["name"], config["app_name"], "FAILED", 0, err_msg)
    return []

def scrape_play_store(config: dict, count: int = 100) -> list[dict]:
    """
    通过 google-play-scraper 第三方库抓取 Google Play 应用评论。
    Fetch Google Play reviews using the google-play-scraper third-party library.
    """
    print(f"[Ingesting] 正在抓取 Google Play Store / Fetching Google Play Store...")
    try:
        result, _ = play_store_reviews(
            config["app_id"],
            lang='en',
            country='us',
            sort=Sort.NEWEST,
            count=count
        )
        reviews = []
        # 记录 Pipeline 采集执行时间 (Record pipeline execution timestamp)
        retrieved_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        for item in result:
            review_id = item.get("reviewId")
            author = item.get("userName", "Anonymous")
            rating = str(item.get("score", "N/A"))
            content = item.get("content", "").strip()
            review_time = item.get("at")
            time_str = review_time.strftime("%Y-%m-%d %H:%M:%S") if isinstance(review_time, datetime) else (str(review_time) if review_time else "N/A")
            
            reviews.append({
                "product": config["app_name"],
                "category": config["category"],
                "website": config["name"],
                "author": author,
                "rating": rating,
                "title": "Google Play Review",
                "content": content,
                "time": time_str,
                "retrieved_at": retrieved_at,
                "verification_url": config["verification_url"],
                "is_fallback": False,
                "review_id": review_id
            })
        return reviews
    except Exception as e:
        print(f"[ERROR] Google Play 抓取失败 / Fetch failed: {str(e)}")
    return []

def scrape_steam(config: dict) -> list[dict]:
    """
    抓取并解析 Steam 平台的游戏玩家评测。
    Fetch and parse Steam game reviews.
    """
    print(f"[Ingesting] 正在抓取 Steam Game Reviews / Fetching Steam Game Reviews...")
    try:
        response = requests.get(config["url"], headers=HEADERS, timeout=10)
        if response.status_code == 200:
            data = response.json()
            reviews_list = data.get("reviews", [])
            reviews = []
            retrieved_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            for item in reviews_list:
                review_id = str(item.get("recommendationid"))
                author = item.get("author", {}).get("steamid", "Anonymous")
                voted_up = item.get("voted_up", True)
                rating = "Recommended (Positive)" if voted_up else "Not Recommended (Negative)"
                content = item.get("review", "").strip()
                timestamp = item.get("timestamp_created", None)
                time_str = datetime.fromtimestamp(timestamp).strftime("%Y-%m-%d %H:%M:%S") if timestamp else "N/A"
                
                reviews.append({
                    "product": config["game_name"],
                    "category": config["category"],
                    "website": config["name"],
                    "author": author,
                    "rating": rating,
                    "title": "Steam Player Recommendation",
                    "content": content,
                    "time": time_str,
                    "retrieved_at": retrieved_at,
                    "verification_url": config["verification_url"],
                    "is_fallback": False,
                    "review_id": review_id
                })
            return reviews
    except Exception as e:
        print(f"[ERROR] Steam 抓取失败 / Fetch failed: {str(e)}")
    return []

def scrape_wordpress(config: dict) -> list[dict]:
    """
    抓取并解析 WordPress Plugin 评测 RSS feed (XML 格式)。
    Fetch and parse WordPress Plugin review RSS feed (XML format).
    """
    print(f"[Ingesting] 正在抓取 WordPress Plugin Reviews / Fetching WordPress Plugin Reviews...")
    try:
        response = requests.get(config["url"], headers=HEADERS, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, "html.parser")
            items = soup.find_all("item")
            reviews = []
            retrieved_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            for item in items:
                author_el = item.find("dc:creator") or item.find("creator")
                author = author_el.text.strip() if author_el else "Anonymous"
                title_el = item.find("title")
                title = title_el.text.strip() if title_el else "No Title"
                
                rating = "N/A"
                rating_match = re.search(r"(\d)/5 stars", title)
                if rating_match:
                    rating = rating_match.group(1)
                
                desc_el = item.find("description")
                content = BeautifulSoup(desc_el.text, "html.parser").text.strip() if desc_el else ""
                pub_date_el = item.find("pubdate") or item.find("pubDate")
                pub_date = pub_date_el.text.strip() if pub_date_el else "N/A"
                
                link_el = item.find("link")
                review_url = link_el.text.strip() if link_el else config["verification_url"]
                review_id = str(hash(review_url))
                
                reviews.append({
                    "product": config["plugin_name"],
                    "category": config["category"],
                    "website": config["name"],
                    "author": author,
                    "rating": rating,
                    "title": title,
                    "content": content,
                    "time": pub_date,
                    "retrieved_at": retrieved_at,
                    "verification_url": review_url,
                    "is_fallback": False,
                    "review_id": review_id
                })
            return reviews
    except Exception as e:
        print(f"[ERROR] WordPress 抓取失败 / Fetch failed: {str(e)}")
    return []

# ====================================================
# 3. 数据源可达性诊断接口
# 3. Feasibility Connectivity Checking APIs
# ====================================================

def check_app_store_feasibility(app_id: str = "618783545") -> dict:
    """
    诊断 Apple App Store RSS JSON 的技术可达性。
    Diagnose the technical connectivity of the Apple App Store RSS JSON feed.

    :param app_id: App Store 应用标识 / App Store ID
    :return: 包含诊断指标和详情描述的字典 / Dictionary containing diagnostic metrics and details
    """
    url = f"https://itunes.apple.com/us/rss/customerreviews/limit=10/id={app_id}/json"
    try:
        # 显式设置 10 秒超时
        # Explicitly set 10-second timeout
        response = requests.get(url, headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if response.status_code == 200:
            data = response.json()
            entries = data.get("feed", {}).get("entry", [])
            if isinstance(entries, list) and len(entries) > 1:
                rating = entries[1].get("im:rating", {}).get("label", "N/A")
                content = entries[1].get("content", {}).get("label", "").strip()[:50] + "..."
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


def check_play_store_feasibility(app_id: str = "com.Slack") -> dict:
    """
    诊断 Google Play Store 的技术可达性。
    Diagnose the technical connectivity of the Google Play Store.

    :param app_id: Google Play 唯一包名 / Google Play unique package ID
    :return: 包含诊断指标和详情描述的字典 / Dictionary containing diagnostic metrics and details
    """
    try:
        result, _ = play_store_reviews(app_id, lang='en', country='us', sort=Sort.NEWEST, count=10)
        if result:
            sample = result[0]
            rating = sample.get("score", "N/A")
            content = sample.get("content", "").strip()[:50] + "..."
            return {
                "source": "Google Play Store",
                "status": "Success",
                "feasibility": "High",
                "details": f"成功获取到 {len(result)} 条评论。样例评分: {rating}, 内容: {content}"
            }
        return {
            "source": "Google Play Store",
            "status": "Success (Empty)",
            "feasibility": "Medium",
            "details": "google-play-scraper 库执行成功，但没有返回任何评论数据。"
        }
    except Exception as e:
        return {
            "source": "Google Play Store",
            "status": "Error",
            "feasibility": "Low",
            "details": f"抓取库运行抛出异常: {str(e)}"
        }


def check_steam_feasibility(app_id: str = "292030") -> dict:
    """
    诊断 Steam Game Reviews API 的技术可达性。
    Diagnose the technical connectivity of the Steam Game Reviews public API.

    :param app_id: Steam 游戏标识 ID / Steam game application ID
    :return: 包含诊断指标和详情描述的字典 / Dictionary containing diagnostic metrics and details
    """
    url = f"https://store.steampowered.com/appreviews/{app_id}?json=1&num_per_page=10"
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            data = response.json()
            reviews = data.get("reviews", [])
            if reviews:
                rating = "Recommended" if reviews[0].get("voted_up", True) else "Not Recommended"
                content = reviews[0].get("review", "").strip()[:50] + "..."
                return {
                    "source": "Steam Game Reviews",
                    "status": "Success",
                    "feasibility": "High",
                    "details": f"成功获取到 {len(reviews)} 条玩家评测。样例推荐状态: {rating}, 内容: {content}"
                }
            return {
                "source": "Steam Game Reviews",
                "status": "Success (Empty)",
                "feasibility": "Medium",
                "details": "API 访问正常，但未查询到评论列表。"
            }
        return {
            "source": "Steam Game Reviews",
            "status": f"API 返回非 200 代码: {response.status_code}",
            "feasibility": "Low",
            "details": f"API 返回非 200 代码: {response.status_code}"
        }
    except Exception as e:
        return {
            "source": "Steam Game Reviews",
            "status": "Error",
            "feasibility": "Low",
            "details": f"网络异常或解析失败: {str(e)}"
        }


def check_wordpress_feasibility(plugin_name: str = "akismet") -> dict:
    """
    诊断 WordPress 插件市场评论 RSS feed 的技术可达性。
    Diagnose the technical connectivity of the WordPress Plugin review RSS feed.

    :param plugin_name: 插件简称名称 / Plugin slug name
    :return: 包含诊断指标和详情描述的字典 / Dictionary containing diagnostic metrics and details
    """
    url = f"https://wordpress.org/support/plugin/{plugin_name}/reviews/feed/"
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, "html.parser")
            items = soup.find_all("item")
            if items:
                title = items[0].find("title").text.strip() if items[0].find("title") else "No Title"
                desc_el = items[0].find("description")
                content = BeautifulSoup(desc_el.text, "html.parser").text.strip()[:50] + "..." if desc_el else "No Content"
                return {
                    "source": "WordPress Plugins",
                    "status": "Success",
                    "feasibility": "High",
                    "details": f"成功获取到 {len(items)} 条 RSS 评论。最新标题: {title}, 内容: {content}"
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
            "details": f"WordPress 返回了非 200 代码: {response.status_code}"
        }
    except Exception as e:
        return {
            "source": "WordPress Plugins",
            "status": "Error",
            "feasibility": "Low",
            "details": f"网络请求异常: {str(e)}"
        }


def check_reddit_feasibility() -> dict:
    """
    诊断 Reddit comments 接口的在线拦截率与技术可行性。
    Diagnose the block rate and technical feasibility of the Reddit comments API.

    :return: 包含诊断指标和详情描述的字典 / Dictionary containing diagnostic metrics and details
    """
    url = "https://www.reddit.com/r/technology/comments.json?limit=5"
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            return {
                "source": "Reddit",
                "status": "Success",
                "feasibility": "Medium-Low",
                "details": "请求成功返回 200 并获取 JSON 数据。"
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


def check_amazon_feasibility() -> dict:
    """
    诊断 Amazon 商品评论页面的在线拦截率与反爬网关阻断情况。
    Diagnose the block rate and bot detection gateway status of the Amazon product reviews page.

    :return: 包含诊断指标和详情描述的字典 / Dictionary containing diagnostic metrics and details
    """
    url = "https://www.amazon.com/product-reviews/B08N5LNQCX"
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
                "details": "成功获取商品评论页 HTML。"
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


def check_bestbuy_feasibility() -> dict:
    """
    诊断 Best Buy 评论页面的在线拦截率与 Akamai 防火墙防护情况。
    Diagnose the block rate and Akamai firewall block status of the Best Buy reviews page.

    :return: 包含诊断指标和详情描述的字典 / Dictionary containing diagnostic metrics and details
    """
    url = "https://www.bestbuy.com/site/reviews/5721600"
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


def check_trustpilot_feasibility() -> dict:
    """
    诊断 Trustpilot 评论页面的在线拦截率与 Cloudflare 质询防护情况。
    Diagnose the block rate and Cloudflare challenge shield status of the Trustpilot reviews page.

    :return: 包含诊断指标和详情描述的字典 / Dictionary containing diagnostic metrics and details
    """
    url = "https://www.trustpilot.com/review/www.slack.com"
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

