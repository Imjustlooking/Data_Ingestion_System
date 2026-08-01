# 导入标准库与第二阶段数据库及抓取子程序
# Import standard modules and phase2 database and scraper utilities
import time
from datetime import datetime
from typing import List, Dict, Any

from phase2.db import DatabaseManager
from phase2.models import IngestionRunLog
from phase2.scrapers import fetch_google_play_reviews, fetch_apple_app_store_reviews


# 第二阶段 5 款目标跨平台应用配置矩阵
# Phase 2 Target 5 cross-platform apps configuration matrix
PHASE2_TARGET_APPS = [
    {
        "name": "Slack",
        "category": "Collaboration",
        "play_id": "com.Slack",
        "app_id": "618783545",
        "play_url": "https://play.google.com/store/apps/details?id=com.Slack",
        "apple_url": "https://apps.apple.com/us/app/slack/id618783545"
    },
    {
        "name": "Spotify",
        "category": "Entertainment",
        "play_id": "com.spotify.music",
        "app_id": "324684580",
        "play_url": "https://play.google.com/store/apps/details?id=com.spotify.music",
        "apple_url": "https://apps.apple.com/us/app/spotify/id324684580"
    },
    {
        "name": "Zoom",
        "category": "Productivity",
        "play_id": "us.zoom.videomeetings",
        "app_id": "546505307",
        "play_url": "https://play.google.com/store/apps/details?id=us.zoom.videomeetings",
        "apple_url": "https://apps.apple.com/us/app/zoom/id546505307"
    },
    {
        "name": "Microsoft Teams",
        "category": "Collaboration",
        "play_id": "com.microsoft.teams",
        "app_id": "1113153706",
        "play_url": "https://play.google.com/store/apps/details?id=com.microsoft.teams",
        "apple_url": "https://apps.apple.com/us/app/microsoft-teams/id1113153706"
    },
    {
        "name": "WhatsApp",
        "category": "Communication",
        "play_id": "com.whatsapp",
        "app_id": "310633997",
        "play_url": "https://play.google.com/store/apps/details?id=com.whatsapp",
        "apple_url": "https://apps.apple.com/us/app/whatsapp/id310633997"
    }
]


class IngestionPipeline:
    """
    第二阶段基于数据库的自动化数据管道调度引擎 (Phase 2 Database-backed Ingestion Pipeline)
    支持自动提取、清洗校验、数据库事务写入、增量去重及 ingestion_runs 运行日志追踪。
    """

    def __init__(self, db_path: str = "datasets/data_ingestion.db"):
        self.db = DatabaseManager(db_path)
        self.db.init_db()

    def run_pipeline_pass(self, apps_config: List[Dict[str, Any]] = None) -> Dict[str, Any]:
        """
        执行一次完整的数据管道采集、清洗与数据库加载调度。
        Execute a full pipeline pass of extraction, cleaning, DB transaction loading, and run tracking.
        
        :param apps_config: 目标应用配置列表 / Target apps list (defaults to PHASE2_TARGET_APPS)
        :return: 调度汇总统计字典 / Pipeline run summary statistics dictionary
        """
        target_apps = apps_config or PHASE2_TARGET_APPS
        total_fetched = 0
        total_inserted = 0
        total_skipped = 0
        run_summaries = []

        print("\n" + "="*80)
        print("启动第二阶段基于数据库的自动化数据管道 (Phase 2 Database Pipeline Engine)...")
        print("="*80)

        for app in target_apps:
            name = app["name"]
            category = app["category"]

            # ----------------------------------------------------
            # 1. 抓取 Google Play Store (主数据源 Primary Source)
            # ----------------------------------------------------
            started_play = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"\n[Ingesting] 正在抓取 Google Play (主数据源): {name} ...")
            play_reviews, play_status, play_err = fetch_google_play_reviews(name, app["play_id"], count=100)
            completed_play = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            product_id_play = self.db.get_or_create_product(name, category, app["play_url"])
            inserted_play, skipped_play = self.db.insert_reviews_transaction(product_id_play, play_reviews)

            run_log_play = IngestionRunLog(
                source="Google Play Store",
                product_name=name,
                status=play_status,
                records_fetched=len(play_reviews),
                records_inserted=inserted_play,
                records_skipped=skipped_play,
                started_at=started_play,
                completed_at=completed_play,
                error_details=play_err
            )
            self.db.record_run(run_log_play)

            total_fetched += len(play_reviews)
            total_inserted += inserted_play
            total_skipped += skipped_play

            print(f"  -> Google Play [{name}]: 抓取 {len(play_reviews)} 条 | 数据库新写入 {inserted_play} 条 | 数据库跳过重复 {skipped_play} 条")

            time.sleep(0.2)

            # ----------------------------------------------------
            # 2. 抓取 Apple App Store (副数据源 Secondary Stream)
            # ----------------------------------------------------
            started_apple = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
            print(f"[Ingesting] 正在抓取 Apple App Store (副数据源): {name} ...")
            apple_reviews, apple_status, apple_err = fetch_apple_app_store_reviews(name, app["app_id"])
            completed_apple = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            product_id_apple = self.db.get_or_create_product(name, category, app["apple_url"])
            inserted_apple, skipped_apple = self.db.insert_reviews_transaction(product_id_apple, apple_reviews)

            run_log_apple = IngestionRunLog(
                source="Apple App Store",
                product_name=name,
                status=apple_status,
                records_fetched=len(apple_reviews),
                records_inserted=inserted_apple,
                records_skipped=skipped_apple,
                started_at=started_apple,
                completed_at=completed_apple,
                error_details=apple_err
            )
            self.db.record_run(run_log_apple)

            total_fetched += len(apple_reviews)
            total_inserted += inserted_apple
            total_skipped += skipped_apple

            print(f"  -> App Store   [{name}]: 抓取 {len(apple_reviews)} 条 | 数据库新写入 {inserted_apple} 条 | 数据库跳过重复 {skipped_apple} 条")

            run_summaries.append({
                "product": name,
                "play_fetched": len(play_reviews),
                "play_inserted": inserted_play,
                "play_skipped": skipped_play,
                "apple_fetched": len(apple_reviews),
                "apple_inserted": inserted_apple,
                "apple_skipped": skipped_apple
            })

            time.sleep(0.2)

        summary = {
            "total_fetched": total_fetched,
            "total_inserted": total_inserted,
            "total_skipped": total_skipped,
            "app_summaries": run_summaries
        }

        print("\n" + "="*80)
        print(f"[SUCCESS] 第二阶段数据管道调度完成！抓取总数: {total_fetched} 条 | 数据库新写入: {total_inserted} 条 | 重复跳过: {total_skipped} 条")
        print("="*80 + "\n")

        return summary
