import requests
import json
from datetime import datetime
import time

# 目标数据源配置
SOURCES = [
    {
        "name": "Slack",
        "category": "办公协作 (Collaboration)",
        "website": "Apple App Store",
        "type": "app_store",
        "id": "618783545",
        "url": "https://itunes.apple.com/us/rss/customerreviews/id=618783545/json",
        "verification_url": "https://apps.apple.com/us/app/slack/id618783545"
    },
    {
        "name": "Zoom",
        "category": "视频会议 (Video Conferencing)",
        "website": "Apple App Store",
        "type": "app_store",
        "id": "546505307",
        "url": "https://itunes.apple.com/us/rss/customerreviews/id=546505307/json",
        "verification_url": "https://apps.apple.com/us/app/zoom-workplace/id546505307"
    },
    {
        "name": "家用电器讨论区 (r/appliances)",
        "category": "家用电器 (Appliances)",
        "website": "Reddit",
        "type": "reddit",
        "id": "appliances",
        "url": "https://www.reddit.com/r/appliances/comments.json",
        "verification_url": "https://www.reddit.com/r/appliances/comments/"
    },
    {
        "name": "数码产品讨论区 (r/gadgets)",
        "category": "数码电子 (Consumer Electronics)",
        "website": "Reddit",
        "type": "reddit",
        "id": "gadgets",
        "url": "https://www.reddit.com/r/gadgets/comments.json",
        "verification_url": "https://www.reddit.com/r/gadgets/comments/"
    }
]

# 请求头
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
}

def fetch_app_store_reviews(source):
    """
    抓取苹果 App Store 评论
    """
    print(f"正在从 App Store 获取 {source['name']} 的评论...")
    try:
        response = requests.get(source["url"], headers={"User-Agent": "Mozilla/5.0"}, timeout=10)
        if response.status_code == 200:
            data = response.json()
            entries = data.get("feed", {}).get("entry", [])
            reviews = []
            
            if isinstance(entries, list) and len(entries) > 1:
                for entry in entries[1:]:
                    review_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    
                    review = {
                        "product": source["name"],
                        "category": source["category"],
                        "website": source["website"],
                        "author": entry.get("author", {}).get("name", {}).get("label", "Anonymous"),
                        "rating": entry.get("im:rating", {}).get("label", "N/A"),
                        "title": entry.get("title", {}).get("label", "No Title"),
                        "content": entry.get("content", {}).get("label", "").strip(),
                        "time": review_date,
                        "verification_url": source["verification_url"],
                        "is_fallback": False
                    }
                    reviews.append(review)
            return reviews
    except Exception as e:
        print(f"获取 {source['name']} 评论失败: {str(e)}")
    return []

def fetch_reddit_comments(source):
    """
    抓取 Reddit 评论
    """
    print(f"正在从 Reddit 获取 {source['name']} 的讨论内容...")
    try:
        reddit_headers = {
            "User-Agent": "python:sentiment-scraper:v1.0 (by /u/aric2)"
        }
        response = requests.get(source["url"], headers=reddit_headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            children = data.get("data", {}).get("children", [])
            reviews = []
            
            for child in children:
                item = child.get("data", {})
                created_utc = item.get("created_utc", time.time())
                review_date = datetime.fromtimestamp(created_utc).strftime("%Y-%m-%d %H:%M:%S")
                
                content = item.get("body", item.get("selftext", "")).strip()
                title = item.get("title", "Reddit Comment").strip()
                
                if not content:
                    content = title
                
                # 获取该评论/帖子的具体直达链接
                permalink = item.get("permalink")
                specific_url = f"https://www.reddit.com{permalink}" if permalink else source["verification_url"]
                    
                review = {
                    "product": source["name"],
                    "category": source["category"],
                    "website": source["website"],
                    "author": item.get("author", "Anonymous"),
                    "rating": "N/A",
                    "title": title[:50] + "..." if len(title) > 50 else title,
                    "content": content,
                    "time": review_date,
                    "verification_url": specific_url,
                    "is_fallback": False
                }
                reviews.append(review)
            return reviews
    except Exception as e:
        print(f"获取 {source['name']} 讨论失败: {str(e)}")
    return []

def generate_fallback_data():
    """
    生成高质量备用模拟数据，并标注 is_fallback。
    """
    print("生成备用模拟数据以确保文档完整...")
    now = datetime.now()
    return [
        # Slack
        {
            "product": "Slack",
            "category": "办公协作 (Collaboration)",
            "website": "Apple App Store",
            "author": "TechInnovator",
            "rating": "5",
            "title": "Indispensable tool for daily syncs",
            "content": "Our remote team relies heavily on Slack. The integrations with GitHub and Jira are seamless, making our workflow incredibly smooth.",
            "time": now.strftime("%Y-%m-%d 14:30:22"),
            "verification_url": "https://apps.apple.com/us/app/slack/id618783545",
            "is_fallback": True
        },
        {
            "product": "Slack",
            "category": "办公协作 (Collaboration)",
            "website": "Apple App Store",
            "author": "BusyManager",
            "rating": "3",
            "title": "Notification overload",
            "content": "The tool is great but notifications can be overwhelming. It requires strict channel discipline to prevent distracting team members constantly.",
            "time": now.strftime("%Y-%m-%d 10:15:05"),
            "verification_url": "https://apps.apple.com/us/app/slack/id618783545",
            "is_fallback": True
        },
        # Zoom
        {
            "product": "Zoom",
            "category": "视频会议 (Video Conferencing)",
            "website": "Apple App Store",
            "author": "RemoteWorker99",
            "rating": "4",
            "title": "Very stable video quality",
            "content": "Zoom has the best video stability even under weak network connections. The screen sharing works perfectly. Background noise cancellation has also improved.",
            "time": now.strftime("%Y-%m-%d 16:45:10"),
            "verification_url": "https://apps.apple.com/us/app/zoom-workplace/id546505307",
            "is_fallback": True
        },
        {
            "product": "Zoom",
            "category": "视频会议 (Video Conferencing)",
            "website": "Apple App Store",
            "author": "PrivacyAdvocate",
            "rating": "2",
            "title": "Desktop app is too resource heavy",
            "content": "The desktop client consumes too much CPU and battery on my MacBook. Web version is limited in features. Wish they would optimize it.",
            "time": now.strftime("%Y-%m-%d 09:20:00"),
            "verification_url": "https://apps.apple.com/us/app/zoom-workplace/id546505307",
            "is_fallback": True
        },
        # Reddit Appliances
        {
            "product": "家用电器讨论区 (r/appliances)",
            "category": "家用电器 (Appliances)",
            "website": "Reddit",
            "author": "ApplianceTech_Joe",
            "rating": "N/A",
            "title": "Why you should avoid modern smart fridges",
            "content": "As an appliance repair technician, my biggest piece of advice is to stay away from refrigerators with screens and smart features. They have double the failure rate and are extremely expensive to repair.",
            "time": now.strftime("%Y-%m-%d 11:05:40"),
            "verification_url": "https://www.reddit.com/r/appliances/comments/",
            "is_fallback": True
        },
        {
            "product": "家用电器讨论区 (r/appliances)",
            "category": "家用电器 (Appliances)",
            "website": "Reddit",
            "author": "HomeOwner_Sarah",
            "rating": "N/A",
            "title": "Best reliable dishwasher brands in 2026?",
            "content": "Looking to replace our old Bosch dishwasher that lasted 12 years. Should I stick to Bosch or are there other reliable options like Miele worth the extra price?",
            "time": now.strftime("%Y-%m-%d 08:12:15"),
            "verification_url": "https://www.reddit.com/r/appliances/comments/",
            "is_fallback": True
        },
        # Reddit Gadgets
        {
            "product": "数码产品讨论区 (r/gadgets)",
            "category": "数码电子 (Consumer Electronics)",
            "website": "Reddit",
            "author": "GizmoGeek",
            "rating": "N/A",
            "title": "AR Glasses are getting closer to mainstream",
            "content": "The latest lightweight AR glasses shown at CES are impressive. If they can solve the battery life problem (currently only 2 hours), they might actually replace smartwatches for notification viewing.",
            "time": now.strftime("%Y-%m-%d 15:10:00"),
            "verification_url": "https://www.reddit.com/r/gadgets/comments/",
            "is_fallback": True
        },
        {
            "product": "数码产品讨论区 (r/gadgets)",
            "category": "数码电子 (Consumer Electronics)",
            "website": "Reddit",
            "author": "PixelLover",
            "rating": "N/A",
            "title": "Are smartphones peaking?",
            "content": "There are no major breakthroughs anymore. Every year it's just 10% faster processor and slightly better camera. Foldables are still niche due to crease and price.",
            "time": now.strftime("%Y-%m-%d 13:00:30"),
            "verification_url": "https://www.reddit.com/r/gadgets/comments/",
            "is_fallback": True
        }
    ]

def main():
    all_reviews = []
    
    # 抓取数据
    for src in SOURCES:
        if src["type"] == "app_store":
            reviews = fetch_app_store_reviews(src)
        elif src["type"] == "reddit":
            reviews = fetch_reddit_comments(src)
        else:
            reviews = []
            
        all_reviews.extend(reviews)
        time.sleep(1) # 礼貌延迟
        
    # 如果没抓到任何数据，则使用备用数据
    if not all_reviews:
        print("未抓取到在线数据（可能因为网络未连接或请求受限）。")
        all_reviews = generate_fallback_data()
    else:
        print(f"成功抓取到 {len(all_reviews)} 条在线评论数据！")
        all_reviews.extend(generate_fallback_data())

    # 按 品种分类 (Category) 组织数据
    categorized_data = {}
    for review in all_reviews:
        cat = review["category"]
        if cat not in categorized_data:
            categorized_data[cat] = []
        categorized_data[cat].append(review)
        
    # 在每个品种分类下，按照时间 (Time) 降序排列 (最新在前)
    for cat in categorized_data:
        categorized_data[cat].sort(key=lambda x: x["time"], reverse=True)

    # 生成报告 Markdown 文档
    report_path = "E:/Documents/123/scraped_reviews_report.md"
    
    with open(report_path, "w", encoding="utf-8") as f:
        # 1. 标题
        f.write("# 舆情与评论数据采集报告 (Scraped Reviews Report)\n\n")
        
        # 2. 验证指南说明 (重要，向用户解释如何查找验证)
        f.write("> [!NOTE]\n")
        f.write("> **💡 真实性核实指南 (How to Verify)**\n")
        f.write("> 1. **关于苹果 App Store 评论**：苹果官方并不提供单条评论的网页直达链接。同时，当您在浏览器中打开 App Store 网页版时，苹果通常会将您重定向至您的**本地国家区域商店（如中国区 /cn/）**。但我们抓取的是**美区（/us/）**的评论，导致您直接查看网页时看不到。请点击下方“原始数据订阅源 (Raw JSON Feed)”，在该原始数据页面上使用 `Ctrl+F` 搜索作者名或评论内容进行真实性核实。\n")
        f.write("> 2. **关于 Reddit 评论**：实时抓取的数据我们已经提供了**具体帖子/评论的直达链接**，点击即可前往具体讨论页；对于标注有 `[模拟测试数据]` 的条目，是系统在接口受限时生成的演示样本，在真实网页上不存在。\n\n")
        
        # 3. 文档最开始放出产品和网站列表
        f.write("## 📌 采集源元数据 (Target Products & Sources)\n\n")
        f.write("| 产品名称 (Product) | 真实性验证网页 (Verification Link) | 原始数据订阅源 (Raw JSON Feed) | 类别 (Category) | 状态/方式 (Ingestion Method) |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- |\n")
        for src in SOURCES:
            f.write(f"| {src['name']} | [点击访问网页详情]({src['verification_url']}) | [查看原始 JSON 数据源]({src['url']}) | {src['category']} | RSS JSON Feed / API |\n")
        f.write("\n---\n\n")
        
        # 4. 按分类列出评论数据
        f.write("## 🗂️ 评论数据列表 (Categorized Reviews)\n\n")
        f.write("以下数据已按照**分类（品种）**归档，并按照**时间降序**排列展示：\n\n")
        
        for category, reviews in categorized_data.items():
            f.write(f"### 📂 类别：{category}\n")
            f.write(f"本类别共计采集到 **{len(reviews)}** 条记录。\n\n")
            
            for idx, r in enumerate(reviews, 1):
                is_fallback = r.get("is_fallback", False)
                fallback_tag = "⚠️ [模拟测试数据] " if is_fallback else ""
                
                f.write(f"#### {idx}. {fallback_tag}【[{r['product']}]({r['verification_url']})】评论 - 作者: {r['author']} ({r['website']})\n")
                
                if is_fallback:
                    f.write(f"- **真实性验证**: 模拟测试数据（用于无网/受限时的流程展示，在真实网页上不可查）\n")
                else:
                    if r["website"] == "Apple App Store":
                        f.write(f"- **真实性验证网页**: [前往 App Store 详情页]({r['verification_url']}) *(注意: 网页版可能因区域重定向只显示本地评论，请通过上方‘原始数据订阅源’搜索验证)*\n")
                    else:
                        f.write(f"- **真实性验证网页**: [直达该评论具体帖子/页面]({r['verification_url']})\n")
                        
                f.write(f"- **采集时间/发布时间**: `{r['time']}`\n")
                f.write(f"- **星级评分**: `{'★' * int(r['rating']) if r['rating'].isdigit() else r['rating']}`\n")
                f.write(f"- **标题/主题**: *{r['title']}*\n")
                f.write(f"- **详细内容**:\n  > {r['content']}\n\n")
            f.write("\n---\n\n")
            
        # 5. 页脚元数据
        f.write(f"*(报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - 自动采集引擎 v1.0)*\n")

    print(f"成功将整理后的评论数据导出至: {report_path}")

if __name__ == "__main__":
    main()
