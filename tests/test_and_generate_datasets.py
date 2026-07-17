# 导入所需的标准库、网络库、解析库和 Google Play 爬虫模块
# Import the required standard libraries, network libraries, parser, and Google Play scraper module
import requests
from bs4 import BeautifulSoup
import json
import time
import os
import re
import warnings
from datetime import datetime
from google_play_scraper import Sort, reviews as play_store_reviews

# 过滤并隐藏 BeautifulSoup 解析 XML 时引发的 HTML 警示
# Filter and suppress BS4 warnings when parsing XML documents
from bs4 import XMLParsedAsHTMLWarning
warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)

# 定义主要数据源配置，专注于 John 提议的 4 个真实评论源
# Define targeted candidates focusing on the 4 real review sources proposed by John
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
        "name": "WordPress Plugin Reviews",
        "plugin_name": "Akismet",
        "url": "https://wordpress.org/support/plugin/akismet/reviews/feed/",
        "verification_url": "https://wordpress.org/plugins/akismet/",
        "category": "网站插件 (WordPress Plugins)",
        "file": "dataset_wordpress.json"
    }
}

# 统一输出到原有的 datasets/ 文件夹中
# Output datasets directly into the existing datasets/ directory
OUTPUT_DIR = "E:/Documents/123/datasets"
os.makedirs(OUTPUT_DIR, exist_ok=True)

# 统一的桌面请求头配置
# Unified desktop User-Agent request header
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8",
}

# 1. 抓取 App Store
# 1. Scrape App Store reviews
def scrape_app_store(config: dict) -> list[dict]:
    """
    抓取并解析 Apple App Store 的应用评论。
    Fetch and parse App Store application reviews.
    """
    print(f"\n[Ingesting] 正在抓取 Apple App Store / Fetching Apple App Store...")
    try:
        response = requests.get(config["url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if response.status_code == 200:
            data = response.json()
            entries = data.get("feed", {}).get("entry", [])
            if isinstance(entries, list) and len(entries) > 1:
                reviews = []
                for entry in entries[1:]:
                    review_id = entry.get("id", {}).get("label")
                    author = entry.get("author", {}).get("name", {}).get("label", "Anonymous")
                    rating = entry.get("im:rating", {}).get("label", "N/A")
                    title = entry.get("title", {}).get("label", "No Title")
                    content = entry.get("content", {}).get("label", "").strip()
                    
                    reviews.append({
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
                return reviews
    except Exception as e:
        print(f"[ERROR] App Store 抓取失败 / Fetch failed: {str(e)}")
    return []

# 2. 抓取 Google Play Store
# 2. Scrape Google Play Store reviews
def scrape_play_store(config: dict) -> list[dict]:
    """
    使用 google-play-scraper 协议库抓取 Google Play 应用评论。
    Fetch Google Play reviews using google-play-scraper library wrapper.
    """
    print(f"\n[Ingesting] 正在抓取 Google Play Store / Fetching Google Play Store...")
    try:
        result, _ = play_store_reviews(
            config["app_id"],
            lang='en',
            country='us',
            sort=Sort.NEWEST,
            count=100
        )
        reviews = []
        for item in result:
            review_id = item.get("reviewId")
            author = item.get("userName", "Anonymous")
            rating = str(item.get("score", "N/A"))
            content = item.get("content", "").strip()
            
            timestamp = item.get("at")
            time_str = timestamp.strftime("%Y-%m-%d %H:%M:%S") if isinstance(timestamp, datetime) else str(timestamp)
            
            reviews.append({
                "product": config["app_name"],
                "category": config["category"],
                "website": config["name"],
                "author": author,
                "rating": rating,
                "title": "Google Play Review",
                "content": content,
                "time": time_str,
                "verification_url": config["verification_url"],
                "is_fallback": False,
                "review_id": review_id
            })
        return reviews
    except Exception as e:
        print(f"[ERROR] Google Play 抓取失败 / Fetch failed: {str(e)}")
    return []

# 3. 抓取 Steam
# 3. Scrape Steam reviews
def scrape_steam(config: dict) -> list[dict]:
    """
    抓取并解析 Steam 平台游戏的用户评测。
    Fetch and parse Steam game reviews.
    """
    print(f"\n[Ingesting] 正在抓取 Steam Game Reviews / Fetching Steam Game Reviews...")
    try:
        response = requests.get(config["url"], headers=HEADERS, timeout=10)
        if response.status_code == 200:
            data = response.json()
            raw_reviews = data.get("reviews", [])
            reviews = []
            for item in raw_reviews:
                review_id = str(item.get("recommendationid"))
                author = item.get("author", {}).get("steamid", "Anonymous")
                voted_up = item.get("voted_up")
                rating = "Recommended (Positive)" if voted_up else "Not Recommended (Negative)"
                content = item.get("review", "").strip()
                
                created_time = item.get("timestamp_created")
                time_str = datetime.fromtimestamp(created_time).strftime("%Y-%m-%d %H:%M:%S") if created_time else "N/A"
                
                reviews.append({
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
            return reviews
    except Exception as e:
        print(f"[ERROR] Steam 抓取失败 / Fetch failed: {str(e)}")
    return []

# 4. 抓取 WordPress
# 4. Scrape WordPress reviews
def scrape_wordpress(config: dict) -> list[dict]:
    """
    抓取并解析 WordPress 插件市场的用户评论 (RSS XML)。
    Fetch and parse WordPress plugin reviews from RSS XML Feed.
    """
    print(f"\n[Ingesting] 正在抓取 WordPress Plugin Reviews / Fetching WordPress Plugin Reviews...")
    try:
        response = requests.get(config["url"], headers=HEADERS, timeout=10)
        if response.status_code == 200:
            soup = BeautifulSoup(response.content, "html.parser")
            items = soup.find_all("item")
            reviews = []
            for item in items:
                author_el = item.find("dc:creator") or item.find("creator")
                author = author_el.text.strip() if author_el else "Anonymous"
                
                title_el = item.find("title")
                title = title_el.text.strip() if title_el else "No Title"
                
                desc_el = item.find("description")
                content = BeautifulSoup(desc_el.text, "html.parser").text.strip() if desc_el else ""
                
                rating = "N/A"
                rating_match = re.search(r"(\d)/5 stars", title)
                if rating_match:
                    rating = rating_match.group(1)
                    
                date_el = item.find("pubdate")
                time_str = date_el.text.strip() if date_el else "N/A"
                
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
                    "time": time_str,
                    "verification_url": review_url,
                    "is_fallback": False,
                    "review_id": review_id
                })
            return reviews
    except Exception as e:
        print(f"[ERROR] WordPress 抓取失败 / Fetch failed: {str(e)}")
    return []

# 保存数据集文件的函数
# Function to save dataset files
def save_dataset(data: list[dict], filename: str):
    """
    将抓取到的真实评论保存到 datasets/ 目录下。
    Save scraped real reviews into the datasets/ directory.
    """
    path = os.path.join(OUTPUT_DIR, filename)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"[SUCCESS] 数据已成功导出到 / Data successfully exported to: {path} (条数: {len(data)})")

def main():
    print("="*80)
    print("正在启动核心数据集自动生成管道 (v2.0)... / Running datasets generation pipeline...")
    print("="*80)
    
    # 1. 抓取 Apple App Store
    app_store_reviews = scrape_app_store(CANDIDATES["app_store"])
    if app_store_reviews:
        save_dataset(app_store_reviews, CANDIDATES["app_store"]["file"])
    time.sleep(1)
    
    # 2. 抓取 Google Play Store
    play_store_reviews = scrape_play_store(CANDIDATES["play_store"])
    if play_store_reviews:
        save_dataset(play_store_reviews, CANDIDATES["play_store"]["file"])
    time.sleep(1)
    
    # 3. 抓取 Steam Reviews
    steam_reviews = scrape_steam(CANDIDATES["steam"])
    if steam_reviews:
        save_dataset(steam_reviews, CANDIDATES["steam"]["file"])
    time.sleep(1)
    
    # 4. 抓取 WordPress Plugins Reviews
    wordpress_reviews = scrape_wordpress(CANDIDATES["wordpress"])
    if wordpress_reviews:
        save_dataset(wordpress_reviews, CANDIDATES["wordpress"]["file"])
        
    print("\n" + "="*80)
    print("数据集生成完毕。所有文件已存储在 datasets/ 文件夹。")
    print("="*80)

if __name__ == "__main__":
    main()
