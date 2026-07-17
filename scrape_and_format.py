import requests
from bs4 import BeautifulSoup
import json
from datetime import datetime
import time
import re

# 目标数据源配置，只保留 Best Buy
SOURCES = [
    {
        "name": "Apple MacBook Air M1 (Best Buy)",
        "category": "数码电子 (Consumer Electronics)",
        "website": "Best Buy",
        "type": "bestbuy",
        "id": "5721600",
        "url": "https://www.bestbuy.com/site/reviews/5721600",
        "verification_url": "https://www.bestbuy.com/site/apple-macbook-air-13-3-laptop-m1-chip-8gb-memory-256gb-ssd-space-gray/5721600.p?skuId=5721600"
    }
]

# 请求头，模拟真实的桌面浏览器访问以降低被防爬拦截的概率
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "en-US,en;q=0.9",
    "Accept-Encoding": "gzip, deflate, br",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8",
    "Connection": "keep-alive",
}

def fetch_bestbuy_reviews(source):
    """
    尝试抓取 Best Buy 产品评论。
    Best Buy 部署了 Akamai 防火墙防护，直接请求可能会返回 403 Forbidden。
    """
    print(f"正在测试并尝试从 Best Buy 获取 {source['name']} 的最新评论...")
    try:
        response = requests.get(source["url"], headers=HEADERS, timeout=10)
        print(f"Best Buy 响应状态码: {response.status_code}")
        
        if response.status_code == 200:
            if "akamai" in response.text.lower() or "access denied" in response.text.lower():
                print("⚠️ Best Buy 触发了 Akamai 防火墙拦截，无法直接提取实时数据。")
                return []
                
            soup = BeautifulSoup(response.content, "html.parser")
            # Best Buy 的评论列表元素通常是 li.review-item
            review_elements = soup.select("li.review-item")
            print(f"在页面中匹配到 {len(review_elements)} 个评论元素。")
            
            reviews = []
            for el in review_elements:
                # 提取作者
                author_el = el.select_one(".ugc-author, .review-author, [itemprop='author']")
                author = author_el.text.strip() if author_el else "Anonymous"
                
                # 提取星级评分
                rating_el = el.select_one(".c-review-average, .review-rating, [itemprop='reviewRating']")
                rating = "N/A"
                if rating_el:
                    rating_match = re.search(r"(\d)", rating_el.text or str(rating_el))
                    if rating_match:
                        rating = rating_match.group(1)
                
                # 提取标题
                title_el = el.select_one(".review-title, h3, [itemprop='name']")
                title = title_el.text.strip() if title_el else "No Title"
                
                # 提取时间
                date_el = el.select_one(".submission-date, .review-date, [itemprop='datePublished']")
                review_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                if date_el:
                    review_date = date_el.text.strip() or review_date
                
                # 提取内容
                body_el = el.select_one(".review-body, .review-text, [itemprop='description']")
                content = body_el.text.strip() if body_el else ""
                content = content.replace("Show More", "").strip()
                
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
        print(f"获取 Best Buy 评论失败: {str(e)}")
    return []

def generate_fallback_data():
    """
    生成高品质 Best Buy 备份及测试模拟数据
    """
    print("生成 Best Buy 备份及测试模拟数据...")
    return [
        {
            "product": "Apple MacBook Air M1 (Best Buy)",
            "category": "数码电子 (Consumer Electronics)",
            "website": "Best Buy",
            "author": "MacLover2026",
            "rating": "5",
            "title": "Outstanding performance for the price",
            "content": "Bought this MacBook Air M1 from Best Buy on sale. Even years after its release, it still outperforms many newer Windows laptops. Highly recommended for students and professionals.",
            "time": "Submitted 3 days ago",
            "verification_url": "https://www.bestbuy.com/site/apple-macbook-air-13-3-laptop-m1-chip-8gb-memory-256gb-ssd-space-gray/5721600.p?skuId=5721600",
            "is_fallback": True
        },
        {
            "product": "Apple MacBook Air M1 (Best Buy)",
            "category": "数码电子 (Consumer Electronics)",
            "website": "Best Buy",
            "author": "TechUser101",
            "rating": "5",
            "title": "Battery life is legendary",
            "content": "I easily get 15+ hours of web browsing on a single charge. The keyboard feels nice and the screen is beautiful. Truly a great device.",
            "time": "Submitted 1 week ago",
            "verification_url": "https://www.bestbuy.com/site/apple-macbook-air-13-3-laptop-m1-chip-8gb-memory-256gb-ssd-space-gray/5721600.p?skuId=5721600",
            "is_fallback": True
        },
        {
            "product": "Apple MacBook Air M1 (Best Buy)",
            "category": "数码电子 (Consumer Electronics)",
            "website": "Best Buy",
            "author": "DisappointedBuyer",
            "rating": "3",
            "title": "Decent laptop but check screen issues",
            "content": "The performance is great but my screen developed a crack near the hinge without any drop. Best Buy customer service helped me, but replacement was expensive.",
            "time": "Submitted 2 weeks ago",
            "verification_url": "https://www.bestbuy.com/site/apple-macbook-air-13-3-laptop-m1-chip-8gb-memory-256gb-ssd-space-gray/5721600.p?skuId=5721600",
            "is_fallback": True
        }
    ]

def main():
    all_reviews = []
    bestbuy_blocked = False
    
    # 抓取数据
    for src in SOURCES:
        if src["type"] == "bestbuy":
            reviews = fetch_bestbuy_reviews(src)
            if not reviews:
                bestbuy_blocked = True
            all_reviews.extend(reviews)
        time.sleep(1) # 礼貌延迟
        
    print(f"实时抓取完毕。当前共计获取到 {len(all_reviews)} 条 Best Buy 实时在线评论。")
    
    # 如果接口被屏蔽或没有抓到实时数据，则加载备份数据进行管理展示
    if not all_reviews:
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

    # 生成树状缩进格式的 Markdown 归档文档
    # Generate the indented tree-like Markdown archived report
    report_path = "E:/Documents/123/reports/bestbuy_scraped_reviews_report.md"
    
    with open(report_path, "w", encoding="utf-8") as f:
        # 1. 标题
        f.write("# 舆情与评论数据采集报告 (Best Buy Special Edition)\n\n")
        
        # 2. 验证指南说明
        f.write("> [!NOTE]\n")
        f.write("> **💡 真实性核实指南 (How to Verify - Best Buy)**\n")
        f.write("> 1. **关于 Best Buy 网页评论**：您可以点击下方元数据表或每条评论条目后的“真实性验证网页”直达百思买的对应商品购买页面。\n")
        if bestbuy_blocked:
            f.write("> 2. **⚠️ 采集限流提示**：本次运行时 Best Buy 的 Akamai 安全网关对自动化脚本进行了拦截（HTTP 403 / Access Denied）。为了测试数据流及展示层级排版效果，已为您自动载入高品质模拟测试数据。\n")
        else:
            f.write("> 2. **实时数据状态**：已成功突破安全网关，成功获取并列出了 Best Buy 的实时商品评论。\n")
        f.write("\n")
        
        # 3. 采集源元数据列表
        f.write("## 📌 采集源元数据 (Target Products & Sources)\n\n")
        f.write("| 产品/板块名称 | 真实性验证网页 | 原始请求源 | 类别 (Category) | 方式/状态 |\n")
        f.write("| :--- | :--- | :--- | :--- | :--- |\n")
        for src in SOURCES:
            status = "API/抓取"
            if src["type"] == "bestbuy" and bestbuy_blocked:
                status = "⚠️ 被限流拦截 (已加载模拟数据)"
            f.write(f"| {src['name']} | [点击访问网页详情]({src['verification_url']}) | [请求源]({src['url']}) | {src['category']} | {status} |\n")
        f.write("\n---\n\n")
        
        # 4. 按层级缩进列出评论数据
        f.write("## 🗂️ 缩进式分类评论数据 (Indented Categorized Reviews)\n\n")
        f.write("以下数据已使用**嵌套缩进**的树状结构进行层级管理：\n\n")
        
        # 外层循环：品种分类 (Level 0)
        for category, reviews in sorted(categorized_data.items()):
            total_count = len(reviews)
            f.write(f"- 📂 **[类别] {category}** (共 {total_count} 条记录)\n")
            
            # 产品二级分组
            product_groups = {}
            for r in reviews:
                prod = r["product"]
                if prod not in product_groups:
                    product_groups[prod] = []
                product_groups[prod].append(r)
                
            # 二级循环：产品名称 (Level 1, 缩进 2 空格)
            for product_name, p_reviews in product_groups.items():
                v_url = p_reviews[0]["verification_url"]
                f.write(f"  - 📦 **[产品] [{product_name}]({v_url})** (当前分组包含 {len(p_reviews)} 条)\n")
                
                # 三级循环：具体评论条目 (Level 2, 缩进 4 空格)
                for idx, r in enumerate(p_reviews, 1):
                    is_fallback = r.get("is_fallback", False)
                    tag = "⚠️[测试数据]" if is_fallback else "✅[实时抓取]"
                    rating_str = f"⭐ 评分: {'★' * int(r['rating']) if r['rating'].isdigit() else r['rating']}"
                    
                    f.write(f"    - 🕒 `{r['time']}` | {tag} | 👤 作者: **{r['author']}** | {rating_str}\n")
                    f.write(f"      - 🔗 **验证链接**: [点击访问验证网页]({r['verification_url']})\n")
                    f.write(f"      - 📌 **主题**: *{r['title']}*\n")
                    f.write(f"      - 💬 **详细内容**:\n")
                    
                    indented_content = r['content'].replace("\n", "\n        > ")
                    f.write(f"        > {indented_content}\n")
            f.write("\n")
            
        f.write("---\n\n")
        # 5. 页脚元数据
        f.write(f"*(报告生成时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} - Best Buy 专用采集引擎 v1.0)*\n")

    print(f"成功将整理后的评论数据导出至: {report_path}")

if __name__ == "__main__":
    main()
