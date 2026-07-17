# 导入需要的网络请求、解析和数据操作库
# Import the required network request, parsing, and data manipulation libraries
import requests
from bs4 import BeautifulSoup
import json
import time
import os
import re
from datetime import datetime
from google_play_scraper import Sort, reviews as play_store_reviews

# 通用请求头，模拟真实的桌面浏览器访问
# General request headers simulating a real desktop browser access
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
}

# 配置测试的数据源信息
# Configure the targeted data sources for testing
TARGETS = {
    "app_store": {
        "name": "Apple App Store",
        "app_name": "Slack",
        "url": "https://itunes.apple.com/us/rss/customerreviews/limit=100/id=618783545/json",
        "verification_url": "https://apps.apple.com/us/app/slack/id618783545",
        "category": "办公协作 (Collaboration)"
    },
    "play_store": {
        "name": "Google Play Store",
        "app_name": "Slack",
        "app_id": "com.Slack",
        "verification_url": "https://play.google.com/store/apps/details?id=com.Slack",
        "category": "办公协作 (Collaboration)"
    },
    "steam": {
        "name": "Steam Game Reviews",
        "game_name": "The Witcher 3: Wild Hunt",
        "app_id": "292030",
        "url": "https://store.steampowered.com/appreviews/292030?json=1&num_per_page=100",
        "verification_url": "https://store.steampowered.com/app/292030/The_Witcher_3_Wild_Hunt/",
        "category": "游戏娱乐 (Gaming)"
    },
    "wordpress": {
        "name": "WordPress Plugin Reviews",
        "plugin_name": "Akismet",
        "url": "https://wordpress.org/support/plugin/akismet/reviews/feed/",
        "verification_url": "https://wordpress.org/plugins/akismet/",
        "category": "网站插件 (WordPress Plugins)"
    }
}

# 输出路径配置
# Define output path configurations
OUTPUT_DIR = "E:/Documents/123/test_outputs"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 1. 抓取 Apple App Store 评论的函数
# 1. Function to fetch reviews from Apple App Store
def scrape_app_store() -> list[dict]:
    """
    抓取并解析 Apple App Store 的 Slack 评论。
    Fetch and parse Slack reviews from Apple App Store.
    
    返回/Returns:
        list[dict]: 格式化后的评论数据集 / List of formatted review dicts
    """
    config = TARGETS["app_store"]
    print(f"\n[GET] 正在请求 Apple App Store API / Requesting Apple App Store API...")
    print(f"URL: {config['url']}")
    
    start_time = time.time()
    try:
        # 使用通用浏览器 User-Agent，超时设为 10 秒
        # Use standard browser User-Agent, set timeout to 10 seconds
        headers = {"User-Agent": "Mozilla/5.0"}
        response = requests.get(config["url"], headers=headers, timeout=10)
        latency = time.time() - start_time
        print(f"响应状态码 / HTTP Status: {response.status_code} | 耗时 / Latency: {latency:.2f}s")
        
        if response.status_code == 200:
            data = response.json()
            entries = data.get("feed", {}).get("entry", [])
            
            # 解析得到真实列表（第一项为 App 描述性信息，忽略之）
            # Parse real entries (the first item is app metadata, skip it)
            if isinstance(entries, list) and len(entries) > 1:
                reviews_list = []
                for entry in entries[1:]:
                    review_id = entry.get("id", {}).get("label")
                    author = entry.get("author", {}).get("name", {}).get("label", "Anonymous")
                    rating = entry.get("im:rating", {}).get("label", "N/A")
                    title = entry.get("title", {}).get("label", "No Title")
                    content = entry.get("content", {}).get("label", "").strip()
                    
                    reviews_list.append({
                        "product": config["app_name"],
                        "category": config["category"],
                        "website": config["name"],
                        "author": author,
                        "rating": rating,
                        "title": title,
                        "content": content,
                        "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                        "verification_url": config["verification_url"],
                        "is_fallback": False,
                        "review_id": review_id
                    })
                return reviews_list
            else:
                print("[WARNING] 未找到任何评论条目 / No review entries found.")
        else:
            print(f"[ERROR] 请求失败，状态码 / Fetch failed with status code: {response.status_code}")
    except Exception as e:
        print(f"[ERROR] 发生网络请求错误 / Network exception occurred: {str(e)}")
    return []

# 2. 抓取 Google Play Store 评论的函数
# 2. Function to fetch reviews from Google Play Store
def scrape_play_store() -> list[dict]:
    """
    使用 google-play-scraper 库抓取 Google Play Store 的 Slack 评论。
    Fetch Slack reviews from Google Play Store using the google-play-scraper library.
    
    返回/Returns:
        list[dict]: 格式化后的评论数据集 / List of formatted review dicts
    """
    config = TARGETS["play_store"]
    print(f"\n[LIBRARY] 正在通过 Scraper 库请求 Google Play / Requesting Google Play via Scraper Library...")
    print(f"App Package ID: {config['app_id']}")
    
    start_time = time.time()
    try:
        # 抓取最新的 100 条英文评论，地区设为美国
        # Fetch 100 of the newest English reviews in the US market
        result, _ = play_store_reviews(
            config["app_id"],
            lang='en',
            country='us',
            sort=Sort.NEWEST,
            count=100
        )
        latency = time.time() - start_time
        print(f"获取条目数 / Reviews retrieved: {len(result)} | 耗时 / Latency: {latency:.2f}s")
        
        reviews_list = []
        for item in result:
            review_id = item.get("reviewId")
            author = item.get("userName", "Anonymous")
            rating = str(item.get("score", "N/A"))
            content = item.get("content", "").strip()
            
            # 使用库自带的精确发表时间戳
            # Use the precise timestamp returned by the scraper
            timestamp = item.get("at")
            time_str = timestamp.strftime("%Y-%m-%d %H:%M:%S") if isinstance(timestamp, datetime) else str(timestamp)
            
            reviews_list.append({
                "product": config["app_name"],
                "category": config["category"],
                "website": config["name"],
                "author": author,
                "rating": rating,
                "title": "Google Play Review", # Play Store 评论无标题，设为占位字 / Play reviews do not have titles
                "content": content,
                "time": time_str,
                "verification_url": config["verification_url"],
                "is_fallback": False,
                "review_id": review_id
            })
        return reviews_list
    except Exception as e:
        print(f"[ERROR] 抓取 Google Play 失败 / Failed to scrape Google Play: {str(e)}")
    return []

# 3. 抓取 Steam 评论的函数
# 3. Function to fetch reviews from Steam
def scrape_steam() -> list[dict]:
    """
    抓取并解析 Steam 平台《巫师3》的用户评测。
    Fetch and parse Witcher 3 player reviews from Steam.
    
    返回/Returns:
        list[dict]: 格式化后的评论数据集 / List of formatted review dicts
    """
    config = TARGETS["steam"]
    print(f"\n[GET] 正在请求 Steam Store API / Requesting Steam Store API...")
    print(f"URL: {config['url']}")
    
    start_time = time.time()
    try:
        response = requests.get(config["url"], headers=HEADERS, timeout=10)
        latency = time.time() - start_time
        print(f"响应状态码 / HTTP Status: {response.status_code} | 耗时 / Latency: {latency:.2f}s")
        
        if response.status_code == 200:
            data = response.json()
            raw_reviews = data.get("reviews", [])
            
            reviews_list = []
            for item in raw_reviews:
                review_id = str(item.get("recommendationid"))
                author = item.get("author", {}).get("steamid", "Anonymous")
                
                # 提取玩家推荐态度作为情感分类极性
                # Extract player recommendation status as sentiment polarity
                voted_up = item.get("voted_up")
                rating = "Recommended (Positive)" if voted_up else "Not Recommended (Negative)"
                content = item.get("review", "").strip()
                
                # 转换创建时间戳
                # Convert review creation timestamp
                created_time = item.get("timestamp_created")
                time_str = datetime.fromtimestamp(created_time).strftime("%Y-%m-%d %H:%M:%S") if created_time else "N/A"
                
                reviews_list.append({
                    "product": config["game_name"],
                    "category": config["category"],
                    "website": config["name"],
                    "author": author,
                    "rating": rating,
                    "title": "Steam Player Recommendation",
                    "content": content,
                    "time": time_str,
                    "verification_url": config["verification_url"],
                    "is_fallback": False,
                    "review_id": review_id
                })
            return reviews_list
        else:
            print(f"[ERROR] 请求失败，状态码 / Fetch failed with status code: {response.status_code}")
    except Exception as e:
        print(f"[ERROR] 发生网络请求错误 / Network exception occurred: {str(e)}")
    return []

# 4. 抓取 WordPress 插件评论的函数
# 4. Function to fetch reviews from WordPress Plugins
def scrape_wordpress() -> list[dict]:
    """
    抓取并解析 WordPress 插件市场的 Akismet 用户评论。
    Fetch and parse WordPress Akismet plugin reviews from RSS XML.
    
    返回/Returns:
        list[dict]: 格式化后的评论数据集 / List of formatted review dicts
    """
    config = TARGETS["wordpress"]
    print(f"\n[GET] 正在请求 WordPress RSS Feed / Requesting WordPress RSS Feed...")
    print(f"URL: {config['url']}")
    
    start_time = time.time()
    try:
        response = requests.get(config["url"], headers=HEADERS, timeout=10)
        latency = time.time() - start_time
        print(f"响应状态码 / HTTP Status: {response.status_code} | 耗时 / Latency: {latency:.2f}s")
        
        if response.status_code == 200:
            # 严格使用 html.parser 进行防御性解析
            # Strictly use html.parser for defensive parsing
            soup = BeautifulSoup(response.content, "html.parser")
            items = soup.find_all("item")
            
            reviews_list = []
            for item in items:
                # 防御性节点提取以防止 NoneType 异常 (符合 Rule 3.2)
                # Defensive extraction to avoid NoneType AttributeErrors (comply with Rule 3.2)
                author_el = item.find("dc:creator") or item.find("creator")
                author = author_el.text.strip() if author_el else "Anonymous"
                
                title_el = item.find("title")
                title = title_el.text.strip() if title_el else "No Title"
                
                desc_el = item.find("description")
                content = ""
                if desc_el:
                    # 洗去 HTML 标签
                    # Strip away HTML tags
                    content = BeautifulSoup(desc_el.text, "html.parser").text.strip()
                    
                # 提取星级评分，例如 "5/5 stars"
                # Extract rating stars, e.g., "5/5 stars"
                rating = "N/A"
                rating_match = re.search(r"(\d)/5 stars", title)
                if rating_match:
                    rating = rating_match.group(1)
                    
                date_el = item.find("pubdate")
                time_str = date_el.text.strip() if date_el else "N/A"
                
                link_el = item.find("link")
                review_url = link_el.text.strip() if link_el else config["verification_url"]
                
                # 为该条评论生成唯一的 ID 签名作为 deduplication key
                # Generate a unique hash signature for the review ID
                review_id = str(hash(review_url))
                
                reviews_list.append({
                    "product": config["plugin_name"],
                    "category": config["category"],
                    "website": config["name"],
                    "author": author,
                    "rating": rating,
                    "title": title,
                    "content": content,
                    "time": time_str,
                    "verification_url": review_url,
                    "is_fallback": False,
                    "review_id": review_id
                })
            return reviews_list
        else:
            print(f"[ERROR] 请求失败，状态码 / Fetch failed with status code: {response.status_code}")
    except Exception as e:
        print(f"[ERROR] 发生网络请求错误 / Network exception occurred: {str(e)}")
    return []

# 保存数据集文件的函数
# Function to save dataset files
def save_dataset(data: list[dict], filename: str):
    """
    将抓取到的真实评论保存为标准 JSON 数据集文件。
    Save scraped real reviews into a standardized JSON dataset file.
    
    参数/Parameters:
        data: 评论记录列表 / List of review records
        filename: 保存的目标文件名 / Target filename to save
    """
    path = os.path.join(OUTPUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[SUCCESS] 数据已成功导出到 / Data successfully exported to: {path} (条数 / Count: {len(data)})")

# 测试脚本执行入口
# Script main entrypoint
def main():
    print("="*80)
    print("正在启动聚焦抓取测试脚本... / Launching focused scraper test script...")
    print("="*80)
    
    # 1. 抓取 Apple App Store 评论
    # 1. Scrape Apple App Store reviews
    app_store_data = scrape_app_store()
    if app_store_data:
        save_dataset(app_store_data, "slack_app_store.json")
    time.sleep(2) # 注入延迟保护 / Insert latency protection
    
    # 2. 抓取 Google Play Store 评论
    # 2. Scrape Google Play Store reviews
    play_store_data = scrape_play_store()
    if play_store_data:
        save_dataset(play_store_data, "slack_play_store.json")
    time.sleep(2)
    
    # 3. 抓取 Steam 游戏评论
    # 3. Scrape Steam Game reviews
    steam_data = scrape_steam()
    if steam_data:
        save_dataset(steam_data, "steam_witcher3.json")
    time.sleep(2)
    
    # 4. 抓取 WordPress 插件评论
    # 4. Scrape WordPress Plugin reviews
    wordpress_data = scrape_wordpress()
    if wordpress_data:
        save_dataset(wordpress_data, "wordpress_akismet.json")

    print("\n" + "="*80)
    print("聚焦测试抓取及本地数据集生成完毕。 / Focused test scraping and local dataset generation completed.")
    print("="*80)

if __name__ == "__main__":
    main()
