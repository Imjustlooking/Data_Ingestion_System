# 导入所需的标准和第三方包，以及 scrapers 模块
# Import the required standard and third-party packages, and the scrapers module
import os
import sys
import argparse
import json
from scrapers import (
    CANDIDATES,
    scrape_app_store,
    scrape_play_store,
    scrape_steam,
    scrape_wordpress,
    check_app_store_feasibility,
    check_play_store_feasibility,
    check_steam_feasibility,
    check_wordpress_feasibility,
    check_reddit_feasibility,
    check_amazon_feasibility,
    check_bestbuy_feasibility,
    check_trustpilot_feasibility
)

# 统一输出到工作区根目录下的 datasets/ 目录中（消除硬编码绝对路径）
# Output datasets directly into the relative datasets/ directory (eliminating hardcoded absolute path)
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = os.path.join(BASE_DIR, "datasets")
os.makedirs(OUTPUT_DIR, exist_ok=True)


# 运行数据采集任务的函数
# Function to run review data ingestion
def run_ingestion():
    """
    抓取 4 个核心评论候选源，并将真实数据存为 datasets/ 下的 JSON。
    Scrape all 4 core review candidate sources and save real data as JSON in datasets/.
    """
    print("\n" + "="*80)
    print("正在启动评论数据抓取管道... / Ingestion Ingesting Reviews Pipeline...")
    print("="*80)
    
    # 1. 抓取 Apple App Store
    app_store_reviews = scrape_app_store(CANDIDATES["app_store"])
    path_app = os.path.join(OUTPUT_DIR, CANDIDATES["app_store"]["file"])
    with open(path_app, "w", encoding="utf-8") as f:
        json.dump(app_store_reviews, f, indent=4, ensure_ascii=False)
    print(f"-> App Store 抓取完毕，共 {len(app_store_reviews)} 条，保存至: {path_app}")
    
    # 2. 抓取 Google Play Store
    play_store_reviews_list = scrape_play_store(CANDIDATES["play_store"], count=100)
    path_play = os.path.join(OUTPUT_DIR, CANDIDATES["play_store"]["file"])
    with open(path_play, "w", encoding="utf-8") as f:
        json.dump(play_store_reviews_list, f, indent=4, ensure_ascii=False)
    print(f"-> Google Play 抓取完毕，共 {len(play_store_reviews_list)} 条，保存至: {path_play}")
    
    # 3. 抓取 Steam Game Reviews
    steam_reviews = scrape_steam(CANDIDATES["steam"])
    path_steam = os.path.join(OUTPUT_DIR, CANDIDATES["steam"]["file"])
    with open(path_steam, "w", encoding="utf-8") as f:
        json.dump(steam_reviews, f, indent=4, ensure_ascii=False)
    print(f"-> Steam 抓取完毕，共 {len(steam_reviews)} 条，保存至: {path_steam}")
    
    # 4. 抓取 WordPress Plugin Reviews
    wp_reviews = scrape_wordpress(CANDIDATES["wordpress"])
    path_wp = os.path.join(OUTPUT_DIR, CANDIDATES["wordpress"]["file"])
    with open(path_wp, "w", encoding="utf-8") as f:
        json.dump(wp_reviews, f, indent=4, ensure_ascii=False)
    print(f"-> WordPress 抓取完毕，共 {len(wp_reviews)} 条，保存至: {path_wp}")
    
    print("\n[SUCCESS] 4 核心评论数据源采集生成成功！存放在 /datasets/")
    print("[SUCCESS] Ingestion and dataset generation complete! Stored in /datasets/\n")

# 运行可行性探测的函数
# Function to run feasibility connectivity tests
def run_feasibility_check():
    """
    运行 10 数据源可行性技术探测并打印诊断矩阵。
    Run feasibility connectivity checks for 10 sources and print the diagnostic matrix.
    """
    print("\n" + "="*80)
    print("正在启动数据源可达性探测与诊断... / Running Ingestion Feasibility Diagnosis...")
    print("="*80)
    
    results = [
        check_app_store_feasibility(),
        check_play_store_feasibility(),
        check_steam_feasibility(),
        check_wordpress_feasibility(),
        check_reddit_feasibility(),
        check_amazon_feasibility(),
        check_bestbuy_feasibility(),
        check_trustpilot_feasibility()
    ]
    
    print("\n" + "-"*80)
    print(f"{'Data Source':<30} | {'Status':<20} | {'Feasibility':<15}")
    print("-"*80)
    for r in results:
        print(f"{r['source']:<30} | {r['status']:<20} | {r['feasibility']:<15}")
    print("-"*80)
    
    print("\n详情诊断记录如下:")
    for r in results:
        print(f"- [{r['source']}] (可达性: {r['feasibility']}) -> {r['details']}")
    print("\n")

# 主函数命令行解析
# Main parser logic
def main():
    parser = argparse.ArgumentParser(description="Sciencia AI Ingestion Control CLI Tool (Phase I)")
    parser.add_argument("--scrape", action="store_true", help="运行数据抓取引擎并生成/更新 datasets/ 下的 JSON 数据")
    parser.add_argument("--feasibility", action="store_true", help="运行全部 10 数据源在线技术可达性探测并显示诊断列表")
    
    args = parser.parse_args()
    
    # 如果没有指定任何参数，默认同时运行两者
    # Run both if no args are specified
    if not args.scrape and not args.feasibility:
        print("[-] 未指定具体参数，默认执行全部探测与抓取子任务... / Running both feasibility checks and reviews ingestion by default...\n")
        run_feasibility_check()
        run_ingestion()
    else:
        if args.feasibility:
            run_feasibility_check()
        if args.scrape:
            run_ingestion()

if __name__ == "__main__":
    main()
