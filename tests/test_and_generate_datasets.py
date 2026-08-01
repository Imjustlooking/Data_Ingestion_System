# 导入所需的系统、文件路径及时间库
# Import the required system, path, and time libraries
import sys
import os
import json

# 将项目根目录添加到 sys.path，以便能够正确导入主目录下的 scrapers 模块
# Add the project root directory to sys.path to enable proper importing of the scrapers module from root
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase1.scrapers import (
    CANDIDATES,
    scrape_app_store,
    scrape_play_store,
    scrape_steam,
    scrape_wordpress
)

# 统一输出到工作区根目录下的 datasets/ 目录中（消除硬编码绝对路径）
# Output datasets directly into the relative datasets/ directory (eliminating hardcoded absolute path)
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUTPUT_DIR = os.path.join(BASE_DIR, "datasets")
os.makedirs(OUTPUT_DIR, exist_ok=True)


# ----------------------------------------------------
# 1. 桥接数据生成接口，保持向下兼容
# 1. Bridge data generation APIs for backward compatibility
# ----------------------------------------------------

def run_dataset_generation():
    """
    运行在线数据集生成测试，测试抓取器抓取并写入 JSON 文件的连通性。
    Run online dataset generation test to check scraping connectivity and JSON file writing.
    """
    print("\n" + "="*80)
    print("正在启动在线采集与数据集生成测试驱动... / Starting Online Ingestion & Dataset Test...")
    print("="*80)
    
    # 1. 抓取 Apple App Store 并写入
    app_store_reviews = scrape_app_store(CANDIDATES["app_store"])
    path_app = os.path.join(OUTPUT_DIR, CANDIDATES["app_store"]["file"])
    with open(path_app, "w", encoding="utf-8") as f:
        json.dump(app_store_reviews, f, indent=4, ensure_ascii=False)
    print(f"-> App Store Ingested {len(app_store_reviews)} reviews -> {path_app}")
    
    # 2. 抓取 Google Play Store 并写入
    play_store_reviews_list = scrape_play_store(CANDIDATES["play_store"], count=100)
    path_play = os.path.join(OUTPUT_DIR, CANDIDATES["play_store"]["file"])
    with open(path_play, "w", encoding="utf-8") as f:
        json.dump(play_store_reviews_list, f, indent=4, ensure_ascii=False)
    print(f"-> Google Play Ingested {len(play_store_reviews_list)} reviews -> {path_play}")
    
    # 3. 抓取 Steam Game Reviews 并写入
    steam_reviews = scrape_steam(CANDIDATES["steam"])
    path_steam = os.path.join(OUTPUT_DIR, CANDIDATES["steam"]["file"])
    with open(path_steam, "w", encoding="utf-8") as f:
        json.dump(steam_reviews, f, indent=4, ensure_ascii=False)
    print(f"-> Steam Ingested {len(steam_reviews)} reviews -> {path_steam}")
    
    # 4. 抓取 WordPress Plugin Reviews 并写入
    wp_reviews = scrape_wordpress(CANDIDATES["wordpress"])
    path_wp = os.path.join(OUTPUT_DIR, CANDIDATES["wordpress"]["file"])
    with open(path_wp, "w", encoding="utf-8") as f:
        json.dump(wp_reviews, f, indent=4, ensure_ascii=False)
    print(f"-> WordPress Ingested {len(wp_reviews)} reviews -> {path_wp}")
    
    print("\n[SUCCESS] 数据集抓取测试驱动运行完毕。主逻辑已完美解耦归入 scrapers.py。")
    print("[SUCCESS] Dataset generation test complete. Main logic decoupled into scrapers.py.")

if __name__ == "__main__":
    run_dataset_generation()
