# 导入根目录下的 scrapers 诊断函数与时间标准库
# Import the diagnostics functions from the root scrapers and standard libraries
import sys
import os
import time

# 将项目根目录添加到 sys.path，以便能够正确导入主目录下的 scrapers 模块
# Add the project root directory to sys.path to enable proper importing of the scrapers module from root
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from phase1.scrapers import (
    check_app_store_feasibility,
    check_play_store_feasibility,
    check_steam_feasibility,
    check_wordpress_feasibility,
    check_reddit_feasibility,
    check_amazon_feasibility,
    check_bestbuy_feasibility,
    check_trustpilot_feasibility
)

# ----------------------------------------------------
# 1. 桥接诊断测试接口，保持向下兼容
# 1. Bridge diagnostics test APIs for backward compatibility
# ----------------------------------------------------

def test_app_store_reviews(app_id="618783545") -> dict:
    """桥接调用 Apple App Store 可行性诊断。"""
    print(f"\n[测试 - App Store] 正在请求 RSS 接口 / Requesting App Store RSS JSON API...")
    return check_app_store_feasibility(app_id)

def test_play_store_reviews(app_id="com.Slack") -> dict:
    """桥接调用 Google Play Store 可行性诊断。"""
    print(f"\n[测试 - Google Play] 正在调用 Scraper 库抓取评论 / Fetching Google Play reviews via Scraper library...")
    return check_play_store_feasibility(app_id)

def test_steam_reviews(app_id="292030") -> dict:
    """桥接调用 Steam Game Reviews 可行性诊断。"""
    print(f"\n[测试 - Steam Reviews] 正在请求 Steam Store Reviews API / Requesting Steam Store Reviews API...")
    return check_steam_feasibility(app_id)

def test_wordpress_reviews(plugin_name="akismet") -> dict:
    """桥接调用 WordPress Plugin Reviews 可行性诊断。"""
    print(f"\n[测试 - WordPress Reviews] 正在拉取 WordPress Plugin RSS Feed / Fetching WordPress Plugin RSS Feed...")
    return check_wordpress_feasibility(plugin_name)

def test_reddit_comments() -> dict:
    """桥接调用 Reddit 可行性诊断。"""
    print(f"\n[测试 - Reddit] 正在测试 Reddit JSON Feed 可访问性 / Testing Reddit JSON Feed access...")
    return check_reddit_feasibility()

def test_amazon_reviews() -> dict:
    """桥接调用 Amazon 可行性诊断。"""
    print(f"\n[测试 - Amazon] 正在测试 Amazon 产品页访问可达性 / Testing Amazon product page access...")
    return check_amazon_feasibility()

def test_bestbuy_reviews() -> dict:
    """桥接调用 Best Buy 可行性诊断。"""
    print(f"\n[测试 - Best Buy] 正在测试 Best Buy 评论访问可达性 / Testing Best Buy reviews access...")
    return check_bestbuy_feasibility()

def test_trustpilot_reviews() -> dict:
    """桥接调用 Trustpilot 可行性诊断。"""
    print(f"\n[测试 - Trustpilot] 正在测试 Trustpilot 访问可达性 / Testing Trustpilot access...")
    return check_trustpilot_feasibility()

# ----------------------------------------------------
# 2. 诊断测试控制台主执行流
# 2. Main Console Execution Flow for diagnostics testing
# ----------------------------------------------------

def main():
    print("="*80)
    print("正在启动数据源在线连通测试驱动... / Starting Online Connectivity Test Driver...")
    print("="*80)
    
    results = [
        test_app_store_reviews(),
        test_play_store_reviews(),
        test_steam_reviews(),
        test_wordpress_reviews(),
        test_reddit_comments(),
        test_amazon_reviews(),
        test_bestbuy_reviews(),
        test_trustpilot_reviews()
    ]
    
    print("\n" + "="*80)
    print("在线诊断连通性测试报告结果如下: / Online Feasibility Test Results:")
    print("="*80)
    
    print(f"{'Data Source':<30} | {'Status':<20} | {'Feasibility':<15}")
    print("-"*80)
    for r in results:
        print(f"{r['source']:<30} | {r['status']:<20} | {r['feasibility']:<15}")
    print("-"*80)
    
    print("\n[SUCCESS] 测试驱动运行完毕。主要业务逻辑均已解耦自 root 目录下的 scrapers.py")
    print("[SUCCESS] Test driver complete. Main logic decoupled from root scrapers.py")

if __name__ == "__main__":
    main()
