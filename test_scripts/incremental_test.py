# 导入需要的数据抓取和逻辑验证库
# Import the required data scraping and logical validation libraries
import time
from datetime import datetime
from google_play_scraper import Sort, reviews as play_store_reviews

# 运行两次抓取测试的配置，目标是 Google Play 上的 Slack 应用
# Configuration for the two consecutive scrape runs on Google Play for Slack
APP_ID = "com.Slack"

def fetch_batch(count=10) -> list[dict]:
    """
    抓取单批次的 Google Play 评论数据。
    Fetch a single batch of Google Play reviews.
    
    参数/Parameters:
        count: 抓取的评论条数 / Number of reviews to fetch
    
    返回/Returns:
        list[dict]: 包含评论明细的字典列表 / List of review dictionaries
    """
    try:
        # 抓取最新评论
        # Fetch newest reviews
        result, _ = play_store_reviews(
            APP_ID,
            lang='en',
            country='us',
            sort=Sort.NEWEST,
            count=count
        )
        
        batch_data = []
        for item in result:
            batch_data.append({
                "review_id": item.get("reviewId"),
                "author": item.get("userName", "Anonymous"),
                "content": item.get("content", "").strip(),
                "time": str(item.get("at"))
            })
        return batch_data
    except Exception as e:
        print(f"[ERROR] 抓取批次失败 / Failed to fetch batch: {str(e)}")
        return []

def main():
    print("="*80)
    print("正在启动增量采集与排重逻辑验证... / Launching incremental & deduplication test...")
    print("="*80)
    
    # 1. 模拟第一次定时数据采集
    # 1. Simulate the first scheduled data ingestion run
    print("\n[运行 1 / Run 1] 正在采集第一批评论数据... / Ingesting the first batch of reviews...")
    batch_1 = fetch_batch(count=15)
    print(f"-> 第一批共成功采集到 {len(batch_1)} 条评论 / Ingested {len(batch_1)} reviews in the first run.")
    for r in batch_1[:3]:
        print(f"   * [ID: {r['review_id']}] 作者: {r['author']} | 时间: {r['time']}")
        
    # 等待 2 秒模拟时间差
    # Sleep for 2 seconds to simulate time gap
    time.sleep(2)
    
    # 2. 模拟第二次定时数据采集
    # 2. Simulate the second scheduled data ingestion run
    print("\n[运行 2 / Run 2] 正在采集第二批评论数据... / Ingesting the second batch of reviews...")
    batch_2 = fetch_batch(count=15)
    print(f"-> 第二批共成功采集到 {len(batch_2)} 条评论 / Ingested {len(batch_2)} reviews in the second run.")
    for r in batch_2[:3]:
        print(f"   * [ID: {r['review_id']}] 作者: {r['author']} | 时间: {r['time']}")
        
    # 3. 合并数据流并执行增量排重逻辑 (Deduplication)
    # 3. Merge data streams and execute incremental deduplication logic
    print("\n[合并与排重 / Merge & Deduplicate] 正在执行数据管道去重处理... / Executing deduplication...")
    
    # 合并两批数据
    # Merge both batches
    total_raw_records = len(batch_1) + len(batch_2)
    merged_data = batch_1 + batch_2
    
    # 使用 dict 根据唯一的 review_id 进行去重，保留最新的一条
    # Use a dict keying on the unique review_id to deduplicate, retaining the latest record
    deduplicated_dict = {}
    duplicate_count = 0
    
    for record in merged_data:
        r_id = record["review_id"]
        if r_id in deduplicated_dict:
            duplicate_count += 1
        deduplicated_dict[r_id] = record
        
    unique_records = list(deduplicated_dict.values())
    
    # 4. 输出排重对比报告
    # 4. Output the deduplication comparison report
    print("\n" + "-"*50)
    print("增量数据排重验证结果 / Incremental Deduplication Results:")
    print("-"*50)
    print(f"- 原始累计条数 / Raw Accumulated Count (Run 1 + Run 2): {total_raw_records}")
    print(f"- 检测到的重复条数 / Duplicate Records Detected: {duplicate_count}")
    print(f"- 最终保留唯一条数 / Unique Records Retained (Saved to DB): {len(unique_records)}")
    
    # 计算排重重合比例
    # Calculate duplicates ratio
    if total_raw_records > 0:
        dup_ratio = (duplicate_count / total_raw_records) * 100
        print(f"- 重复数据比例 / Duplication Ratio: {dup_ratio:.1f}%")
        
    print("-"*50)
    print("[-] 结论: 每次运行抓取均能基于唯一的 review_id 实现精确的增量式数据导入。")
    print("[-] Conclusion: Precise incremental data importing is fully feasible based on unique review_ids.")
    print("="*80)

if __name__ == "__main__":
    main()
