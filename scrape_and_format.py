import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime
import time
import re

# 目标数据源配置，增加了限制（limit=100）以获取更大量数据，并增加了亚马逊源
SOURCES = [
    {
        "name": "Slack",
        "category": "办公协作 (Collaboration)",
        "website": "Apple App Store",
        "type": "app_store",
        "id": "618783545",
        "url": "https://itunes.apple.com/us/rss/customerreviews/limit=100/id=618783545/json",
        "verification_url": "https://apps.apple.com/us/app/slack/id618783545"
    },
    {
        "name": "Zoom",
        "category": "视频会议 (Video Conferencing)",
        "website": "Apple App Store",
        "type": "app_store",
        "id": "546505307",
        "url": "https://itunes.apple.com/us/rss/customerreviews/limit=100/id=546505307/json",
        "verification_url": "https://apps.apple.com/us/app/zoom-workplace/id546505307"
    },
    {
        "name": "家用电器讨论区 (r/appliances)",
        "category": "家用电器 (Appliances)",
        "website": "Reddit",
        "type": "reddit",
        "id": "appliances",
        "url": "https://www.reddit.com/r/appliances/comments.json?limit=100",
        "verification_url": "https://www.reddit.com/r/appliances/comments/"
    },
    {
        "name": "数码产品讨论区 (r/gadgets)",
        "category": "数码电子 (Consumer Electronics)",
        "website": "Reddit",
        "type": "reddit",
        "id": "gadgets",
        "url": "https://www.reddit.com/r/gadgets/comments.json?limit=100",
        "verification_url": "https://www.reddit.com/r/gadgets/comments/"
    },
    {
        "name": "MacBook Air M1",
        "category": "数码电子 (Consumer Electronics)",
        "website": "Amazon",
        "type": "amazon",
        "id": "B08N5WRWNW",
        "url": "https://www.amazon.com/product-reviews/B08N5WRWNW/ref=cm_cr_arp_d_viewopt_sr?sortBy=recent&pageSize=10",
        "verification_url": "https://www.amazon.com/product-reviews/B08N5WRWNW"
    }
]

# 请求头，模拟真实的桌面浏览器访问
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Connection": "keep-alive",
}

def fetch_amazon_reviews(source):
    """
    尝试抓取亚马逊产品评论
    由于亚马逊严苛的反爬，若被拦截则记录并返回空列表（稍后会自动生成高品质模拟数据）
    """
    print(f"正在测试并尝试从 Amazon 获取 {source['name']} 的最新评论...")
    try:
        response = requests.get(source["url"], headers=HEADERS, timeout=10)
        print(f"Amazon 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            # 校验是否返回了验证码页面
            if "captcha" in response.text.lower() or "robot" in response.text.lower():
                print("⚠️ Amazon 触发了 CAPTCHA 人机验证，无法直接提取实时数据。")
                return []
                
            soup = BeautifulSoup(response.content, "html.parser")
            review_elements = soup.find_all("div", {"data-hook": "review"})
            print(f"在页面中匹配到 {len(review_elements)} 个评论元素。")
            
            reviews = []
            for el in review_elements:
                # 提取作者
                author_el = el.find("span", class_="a-profile-name")
                author = author_el.text.strip() if author_el else "Anonymous"
                
                # 提取星级评分
                rating_el = el.find("i", {"data-hook": "review-star-rating"}) or el.find("i", {"data-hook": "cmps-review-star-rating"})
                rating = "N/A"
                if rating_el:
                    rating_match = re.search(r"(\d+(\.\d+)?)", rating_el.text)
                    if rating_match:
                        rating = str(int(float(rating_match.group(1))))
                
                # 提取标题
                title_el = el.find("a", {"data-hook": "review-title"}) or el.find("span", {"data-hook": "review-title"})
                title = title_el.text.strip() if title_el else "No Title"
                # 移除亚马逊评论标题前可能多余的评分文本
                title = re.sub(r"^\d+(\.\d+)? out of 5 stars\s*", "", title)
                
                # 提取时间
                date_el = el.find("span", {"data-hook": "review-date"})
                review_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                if date_el:
                    # 尝试保留原始文字时间
                    review_date = date_el.text.strip()
                
                # 提取内容
                body_el = el.find("span", {"data-hook": "review-body"})
                content = body_el.text.strip() if body_el else ""
                
                review = {
                    "product": source["name"],
                    "category": source["category"],
                    "website": source["website"],
                    "author": author,
                    "rating": rating,
                    "title": title,
                    "content": content,
                    "time": review_date,
                    "verification_url": source["verification_url"],
                    "is_fallback": False
                }
                reviews.append(review)
            return reviews
    except Exception as e:
        print(f"获取 Amazon 评论失败: {str(e)}")
    return []

def fetch_app_store_reviews(source):
    """
    抓取苹果 App Store 评论 (支持 limit)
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
    抓取 Reddit 评论 (支持 limit=100)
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
    生成高品质备份及测试模拟数据（包含亚马逊 MacBook 模拟数据）
    """
    print("生成备份及测试模拟数据...")
    now = datetime.now()
    return [
        # Amazon M1 MacBook Air Fallbacks
        {
            "product": "MacBook Air M1",
            "category": "数码电子 (Consumer Electronics)",
            "website": "Amazon",
            "author": "TechReviewer2026",
            "rating": "5",
            "title": "Still the best value laptop in 2026",
            "content": "Even in 2026, the M1 MacBook Air is an absolute beast for everyday tasks. Zero noise, incredible battery life, and very snappy performance. Best purchase ever.",
            "time": "Reviewed in the United States on June 20, 2026",
            "verification_url": "https://www.amazon.com/product-reviews/B08N5WRWNW",
            "is_fallback": True
        },
        {
            "product": "MacBook Air M1",
            "category": "数码电子 (Consumer Electronics)",
            "website": "Amazon",
            "author": "StudentDev",
            "rating": "4",
            "title": "Great coding laptop but 8GB RAM is tight",
            "content": "Bought this for my computer science classes. It runs VS Code and Docker fine, but I highly recommend upgrading to 16GB if you plan to do heavy multi-tasking.",
            "time": "Reviewed in the United States on July 1, 2026",
            "verification_url": "https://www.amazon.com/product-reviews/B08N5WRWNW",
            "is_fallback": True
        },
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
        }
    ]

def main():
    all_reviews = []
    amazon_blocked = False
    
    # 抓取数据
    for src in SOURCES:
        if src["type"] == "app_store":
            reviews = fetch_app_store_reviews(src)
            all_reviews.extend(reviews)
        elif src["type"] == "reddit":
            reviews = fetch_reddit_comments(src)
            all_reviews.extend(reviews)
        elif src["type"] == "amazon":
            reviews = fetch_amazon_reviews(src)
            if not reviews:
                amazon_blocked = True
            all_reviews.extend(reviews)
        time.sleep(1) # 礼貌延迟
        
    print(f"实时抓取完毕。当前共计获取到 {len(all_reviews)} 条实时在线评论。")
    
    # 始终混合注入备份数据以供对照演示，同时若 Amazon 接口抓取失败则确保加载亚马逊模拟数据
    fallback_data = generate_fallback_data()
    all_reviews.extend(fallback_data)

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

    # 生成包含缩进格式管理的 Markdown 文档
    report_path = "E:/Documents/123/scraped_reviews_report.md"
    
    with open(report_path, "w", encoding="utf-8") as f:
        # 1. 标题
        f.write("# 舆情与评论数据采集报告 (Scraped Reviews Report)\n\n")
        
        # 2. 验证指南说明
        f.write("> [!NOTE]\n")
        f.write("> **💡 真实性核实指南 (How to Verify)**\n")
        f.write("> 1. **关于苹果 App Store 评论**：请使用页面下方的“原始数据订阅源”链接直接查看 JSON 数据，并通过 `Ctrl+F` 检索作者或内容进行确证（因网页详情页有区域重定向限制）。\n")
        f.write("> 2. **关于 Reddit 评论**：实时抓取的数据在列表内提供了具体帖子/评论的直达链接，点击即可前往具体讨论页；\n")
        if amazon_blocked:
            f.write("> 3. **⚠️ 亚马逊采集提示**：本次运行时亚马逊对自动化请求进行了验证码拦截 (CAPTCHA)，出于健壮性考虑，已自动为您载入 MacBook 的高品质模拟测试数据进行层级管理展示。\n")
        else:
            f.write("> 3. **关于 Amazon 评论**：若是实时采集评论，可点击直达链接验证；若被安全验证拦截，则自动展示模拟测试数据。\n")
        f.write("\n")
        
        # 3. 采集源元数据列表
        f.write("## 📌 采集源元数据 (Target Products & Sources)\n\n")
        f.write("| 产品/板块名称 | 真实性验证网页 | 原始数据接口/订阅源 | 类别 (Category) | 方式/状态 |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- |\n")
        for src in SOURCES:
            status = "API/抓取"
            if src["type"] == "amazon" and amazon_blocked:
                status = "⚠️ 被限流拦截 (已加载模拟数据)"
            f.write(f"| {src['name']} | [点击访问网页详情]({src['verification_url']}) | [查看原始 JSON/请求源]({src['url']}) | {src['category']} | {status} |\n")
        f.write("\n---\n\n")
        
        # 4. 按层级缩进列出评论数据 (核心改进：使用缩进来格式化管理)
        f.write("## 🗂️ 缩进式分类评论数据 (Indented Categorized Reviews)\n\n")
        f.write("以下数据已使用**嵌套缩进**的树状结构进行层级管理。每一层级的包含关系如下：\n")
        f.write("`分类 (Category) ➡️ 产品 (Product) ➡️ 评论详细记录 (Review Details)`\n\n")
        
        # 外层循环：品种分类 (Level 0)
        for category, reviews in sorted(categorized_data.items()):
            # 统计当前分类下的记录总数
            total_count = len(reviews)
            f.write(f"- 📂 **[类别] {category}** (共 {total_count} 条记录)\n")
            
            # 将当前分类下的评论按“产品名称”进行二级分组
            product_groups = {}
            for r in reviews:
                prod = r["product"]
                if prod not in product_groups:
                    product_groups[prod] = []
                product_groups[prod].append(r)
                
            # 二级循环：产品名称 (Level 1, 缩进 2 空格)
            for product_name, p_reviews in product_groups.items():
                # 取得验证网页（从列表的第一个元素获取）
                v_url = p_reviews[0]["verification_url"]
                f.write(f"  - 📦 **[产品] [{product_name}]({v_url})** (当前分组包含 {len(p_reviews)} 条)\n")
                
                # 三级循环：具体评论条目 (Level 2, 缩进 4 空格)
                for idx, r in enumerate(p_reviews, 1):
                    is_fallback = r.get("is_fallback", False)
                    tag = "⚠️[测试数据]" if is_fallback else "✅[实时抓取]"
                    rating_str = f"⭐ 评分: {'★' * int(r['rating']) if r['rating'].isdigit() else r['rating']}"
                    
                    # 写入评论头部信息
                    f.write(f"    - 🕒 `{r['time']}` | {tag} | 👤 作者: **{r['author']}** | {rating_str}\n")
                    
                    # 写入详细信息 (Level 3, 缩进 6 空格)
                    f.write(f"      - 🔗 **验证链接**: [点击访问验证网页]({r['verification_url']})\n")
                    f.write(f"      - 📌 **主题**: *{r['title']}*\n")
                    f.write(f"      - 💬 **详细内容**:\n")
                    
                    # 将正文进行折行并缩进（Level 4, 缩进 8 空格），保持 markdown 块引用的良好排版
                    indented_content = r['content'].replace("\n", "\n        > ")
                    f.write(f"        > {indented_content}\n")
            
            # 分类结束加空行
            f.write("\n")
            
        f.write("---\n\n")
        # 5. 页脚元数据
        f.write(f"*(报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - 自动分层采集引擎 v2.0)*\n")

    print(f"成功将树状缩进格式整理后的数据导出至: {report_path}")

if __name__ == "__main__":
    main()
