# 导入标准库与第二阶段数据库及抓取子程序
# Import standard modules and phase2 database and scraper utilities
import os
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
    第二阶段 6 表正规化关系型自动化数据管道调度引擎 (Phase 2 6-Table Relational Ingestion Pipeline)
    支持自动提取、双表事务写入、运行审计、全量日志留存及 3 场景增量测试对账。
    """

    def __init__(self, db_path: str = "datasets/data_ingestion.db"):
        self.db = DatabaseManager(db_path)
        self.db.init_db()

    def run_pipeline_pass(self, apps_config: List[Dict[str, Any]] = None, triggered_by: str = "CLI") -> Dict[str, Any]:
        """
        执行一次完整的数据管道采集、清洗、6 表事务加载与日志审计。
        Execute a full pipeline pass of extraction, cleaning, 6-table DB loading, and audit logging.
        """
        target_apps = apps_config or PHASE2_TARGET_APPS
        run_id = self.db.start_ingestion_run(triggered_by)
        
        total_fetched = 0
        total_inserted = 0
        total_skipped = 0
        total_failed = 0
        app_reconciliation = []

        print("\n" + "="*80)
        print(f"启动第二阶段基于数据库的自动化数据管道 (Run ID: {run_id})...")
        print("="*80)

        for app in target_apps:
            name = app["name"]
            category = app["category"]
            play_id = app.get("play_id", "")
            apple_id = app.get("app_id", "")
            
            app_db_id = self.db.get_or_create_app(name, category, play_id, apple_id)

            app_fetched = 0
            app_inserted = 0
            app_skipped = 0
            app_failed = 0

            # ----------------------------------------------------
            # 1. 抓取 Google Play Store (主数据源 Primary Source)
            # ----------------------------------------------------
            target_id_play = self.db.start_run_target(run_id, app_db_id, "Google Play Store")
            print(f"\n[Ingesting] 正在抓取 Google Play (主数据源): {name} ...")
            play_reviews, play_status, play_err = fetch_google_play_reviews(name, play_id, count=100)

            if play_status == "SUCCESS":
                ins_play, skip_play = self.db.insert_reviews_transaction(app_db_id, play_reviews, target_id=target_id_play)
                self.db.complete_run_target(target_id_play, play_status, len(play_reviews), ins_play, skip_play)
                app_fetched += len(play_reviews)
                app_inserted += ins_play
                app_skipped += skip_play
                print(f"  -> Google Play [{name}]: 抓取 {len(play_reviews)} 条 | 新写入 {ins_play} 条 | 跳过重复 {skip_play} 条")
            else:
                app_failed += 1
                self.db.complete_run_target(target_id_play, play_status, 0, 0, 0)
                self.db.log_collection_error(run_id, target_id_play, "Google Play Store", name, play_status, play_err or "Unknown error")
                print(f"  -> Google Play [{name}]: 抓取异常状态: {play_status} | 详情: {play_err}")

            time.sleep(0.1)

            # ----------------------------------------------------
            # 2. 抓取 Apple App Store (副数据源 Secondary Stream)
            # ----------------------------------------------------
            target_id_apple = self.db.start_run_target(run_id, app_db_id, "Apple App Store")
            print(f"[Ingesting] 正在抓取 Apple App Store (副数据源): {name} ...")
            apple_reviews, apple_status, apple_err = fetch_apple_app_store_reviews(name, apple_id)

            if apple_status == "SUCCESS":
                ins_apple, skip_apple = self.db.insert_reviews_transaction(app_db_id, apple_reviews, target_id=target_id_apple)
                self.db.complete_run_target(target_id_apple, apple_status, len(apple_reviews), ins_apple, skip_apple)
                app_fetched += len(apple_reviews)
                app_inserted += ins_apple
                app_skipped += skip_apple
                print(f"  -> App Store   [{name}]: 抓取 {len(apple_reviews)} 条 | 新写入 {ins_apple} 条 | 跳过重复 {skip_apple} 条")
            else:
                app_failed += 1
                self.db.complete_run_target(target_id_apple, apple_status, 0, 0, 0)
                self.db.log_collection_error(run_id, target_id_apple, "Apple App Store", name, apple_status, apple_err or "Unknown error")
                print(f"  -> App Store   [{name}]: 抓取异常状态: {apple_status} | 详情: {apple_err}")

            total_fetched += app_fetched
            total_inserted += app_inserted
            total_skipped += app_skipped
            total_failed += app_failed

            app_reconciliation.append({
                "app_name": name,
                "fetched": app_fetched,
                "inserted": app_inserted,
                "skipped": app_skipped,
                "failed": app_failed
            })

            time.sleep(0.1)

        run_status = "SUCCESS" if total_failed == 0 else ("PARTIAL" if total_inserted > 0 else "FAILED")
        self.db.complete_ingestion_run(run_id, run_status, total_fetched, total_inserted, total_skipped, total_failed)

        print("\n" + "="*80)
        print(f"[SUCCESS] 管道调度完成 (Run ID: {run_id}) | 状态: {run_status}")
        print(f"抓取总数: {total_fetched} 条 | 数据库新写入: {total_inserted} 条 | 重复跳过: {total_skipped} 条 | 异常数: {total_failed}")
        print("="*80 + "\n")

        return {
            "run_id": run_id,
            "status": run_status,
            "total_fetched": total_fetched,
            "total_inserted": total_inserted,
            "total_skipped": total_skipped,
            "total_failed": total_failed,
            "reconciliation": app_reconciliation
        }

    def run_three_case_incremental_test(self) -> Dict[str, Any]:
        """
        执行 John 要求的三场景增量测试与对账输出：
        Case 1: 初始空库加载 (Initial Load)
        Case 2: 紧接着重复运行 (Immediate Repeat Run)
        Case 3: 包含已存在与新观察到的评论的增量运行 (Incremental Run)
        """
        print("\n" + "="*80)
        print("启动第二阶段三场景增量采集与对账校验 (3-Case Incremental Ingestion Test)...")
        print("="*80)

        # 清空测试数据库表，确保从全新状态开始测试
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM collection_errors;")
            cursor.execute("DELETE FROM normalized_reviews;")
            cursor.execute("DELETE FROM raw_reviews;")
            cursor.execute("DELETE FROM run_targets;")
            cursor.execute("DELETE FROM ingestion_runs;")
            conn.commit()

        # ----------------------------------------------------
        # 场景 1: Initial Load (初始加载)
        # ----------------------------------------------------
        print("\n>>> [CASE 1] 运行场景 1: 初始空库加载 (Initial Load)...")
        res1 = self.run_pipeline_pass(triggered_by="TEST_CASE_1")

        # ----------------------------------------------------
        # 场景 2: Immediate Repeat Run (立即重复运行)
        # ----------------------------------------------------
        print("\n>>> [CASE 2] 运行场景 2: 紧接着重复运行 (Immediate Repeat Run - 校验短周期去重)...")
        res2 = self.run_pipeline_pass(triggered_by="TEST_CASE_2")

        # ----------------------------------------------------
        # 场景 3: Incremental Ingestion Run (增量运行，注入 5 条新观察到的评论)
        # ----------------------------------------------------
        print("\n>>> [CASE 3] 运行场景 3: 增量运行 (Incremental Run - 模拟轮询获取到 5 条新评论与已存旧评论)...")
        # 构造模拟增量数据包
        run3_id = self.db.start_ingestion_run("TEST_CASE_3")
        c3_fetched = 0
        c3_inserted = 0
        c3_skipped = 0
        c3_failed = 0
        c3_reconciliation = []

        for app in PHASE2_TARGET_APPS:
            name = app["name"]
            app_id = self.db.get_or_create_app(name, app["category"])
            target_id = self.db.start_run_target(run3_id, app_id, "Google Play Store")
            
            # 混入 1 条全新 review_id 与从 DB 查出的 10 条已有 review_id
            new_rev_id = f"inc_new_rev_{name.lower().replace(' ', '_')}_{int(time.time())}"
            mock_batch = [
                {
                    "review_id": new_rev_id,
                    "product_name": name,
                    "store": "Google Play Store",
                    "author": "Incremental Tester",
                    "rating": 5,
                    "content": f"New update observation for {name}.",
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "retrieved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "app_version": "2.5.0",
                    "verification_url": "http://mock-ver",
                    "raw_payload": '{"test": "incremental"}'
                }
            ]
            
            # 查出现有的 10 条评论混入抓取列表 (模拟新旧混合)
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("SELECT review_id, author, rating, content, time, retrieved_at, app_version, verification_url FROM normalized_reviews WHERE app_id = ? LIMIT 10", (app_id,))
                for row in cursor.fetchall():
                    mock_batch.append(dict(row))

            ins, skip = self.db.insert_reviews_transaction(app_id, mock_batch, target_id=target_id)
            self.db.complete_run_target(target_id, "SUCCESS", len(mock_batch), ins, skip)

            c3_fetched += len(mock_batch)
            c3_inserted += ins
            c3_skipped += skip

            c3_reconciliation.append({
                "app_name": name,
                "fetched": len(mock_batch),
                "inserted": ins,
                "skipped": skip,
                "failed": 0
            })

        self.db.complete_ingestion_run(run3_id, "SUCCESS", c3_fetched, c3_inserted, c3_skipped, c3_failed)
        res3 = {
            "run_id": run3_id,
            "status": "SUCCESS",
            "total_fetched": c3_fetched,
            "total_inserted": c3_inserted,
            "total_skipped": c3_skipped,
            "total_failed": c3_failed,
            "reconciliation": c3_reconciliation
        }

        # ----------------------------------------------------
        # 输出按 App 的三场景最终汇总对账表 (Final Reconciliation Table)
        # ----------------------------------------------------
        print("\n" + "="*90)
        print("【三场景增量采集与对账汇总报告 (Final Reconciliation Matrix by App)】")
        print("="*90)
        print(f"{'App Name':<20} | {'Case 1 (Initial)':<20} | {'Case 2 (Repeat)':<20} | {'Case 3 (Incremental)':<20}")
        print(f"{'':<20} | {'Fetch/Ins/Skip/Fail':<20} | {'Fetch/Ins/Skip/Fail':<20} | {'Fetch/Ins/Skip/Fail':<20}")
        print("-" * 90)

        for i, app in enumerate(PHASE2_TARGET_APPS):
            name = app["name"]
            r1 = res1["reconciliation"][i]
            r2 = res2["reconciliation"][i]
            r3 = res3["reconciliation"][i]

            str1 = f"{r1['fetched']}/{r1['inserted']}/{r1['skipped']}/{r1['failed']}"
            str2 = f"{r2['fetched']}/{r2['inserted']}/{r2['skipped']}/{r2['failed']}"
            str3 = f"{r3['fetched']}/{r3['inserted']}/{r3['skipped']}/{r3['failed']}"

            print(f"{name:<20} | {str1:<20} | {str2:<20} | {str3:<20}")

        print("-" * 90)
        tot1 = f"{res1['total_fetched']}/{res1['total_inserted']}/{res1['total_skipped']}/{res1['total_failed']}"
        tot2 = f"{res2['total_fetched']}/{res2['total_inserted']}/{res2['total_skipped']}/{res2['total_failed']}"
        tot3 = f"{res3['total_fetched']}/{res3['total_inserted']}/{res3['total_skipped']}/{res3['total_failed']}"
        print(f"{'TOTAL (All 5 Apps)':<20} | {tot1:<20} | {tot2:<20} | {tot3:<20}")
        print("="*90 + "\n")

        return {
            "case1": res1,
            "case2": res2,
            "case3": res3
        }
