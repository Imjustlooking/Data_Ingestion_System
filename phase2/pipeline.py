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

# 2 款受控集成测试应用 (Slack & Spotify)
# 2-App controlled integration test configuration matrix (Slack & Spotify)
TWO_APP_CONTROLLED_TARGETS = [
    PHASE2_TARGET_APPS[0],  # Slack
    PHASE2_TARGET_APPS[1]   # Spotify
]


class IngestionPipeline:
    """
    第二阶段 6 表正规化关系型自动化数据管道调度引擎 (Phase 2 6-Table Relational Ingestion Pipeline)
    支持自动提取、双表事务写入、运行审计、全量日志留存及双应用受控集成测试与对账。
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
        print(f"启动第二阶段基于数据库的自动化数据管道 (Run ID: {run_id} | 触发源: {triggered_by})...")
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

    def run_two_app_controlled_integration_test(self) -> Dict[str, Any]:
        """
        执行 John 邮件要求的双应用受控数据库集成测试 (2-App Controlled Database Integration Test):
        选取 2 款应用 (Slack, Spotify)，验证三个阶段：
        1. 初始空库加载 (Initial Load)
        2. 立即重复运行 (Immediate Repeat Run)
        3. 模拟部分重叠增量运行 (Simulated Partial-Overlap Incremental Run)
        验证每次调度可见性、规范去重唯一性、Raw 观测血缘以及 App 级和 Run 级的完全对账。
        """
        print("\n" + "="*85)
        print("【双应用受控数据库集成测试 (2-App Controlled Integration Test)】")
        print("目标应用: Slack, Spotify | 验证阶段: 初始加载 -> 立即重复 -> 模拟部分重叠增量")
        print("="*85)

        # 1. 重置清空数据库表，确保从空库环境开始进行严谨测试
        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM collection_errors;")
            cursor.execute("DELETE FROM normalized_reviews;")
            cursor.execute("DELETE FROM raw_reviews;")
            cursor.execute("DELETE FROM run_targets;")
            cursor.execute("DELETE FROM ingestion_runs;")
            conn.commit()

        # ----------------------------------------------------
        # 阶段 1: Initial Load (初始加载)
        # ----------------------------------------------------
        print("\n>>> [STAGE 1] 运行阶段 1: 初始空库加载 (Initial Load - Slack & Spotify)...")
        stage1_res = self.run_pipeline_pass(apps_config=TWO_APP_CONTROLLED_TARGETS, triggered_by="CONTROLLED_STAGE_1_INITIAL")

        # ----------------------------------------------------
        # 阶段 2: Immediate Repeat Run (立即重复运行)
        # ----------------------------------------------------
        print("\n>>> [STAGE 2] 运行阶段 2: 立即重复运行 (Immediate Repeat Run - 校验短窗口幂等去重与 Raw 观测追加)...")
        stage2_res = self.run_pipeline_pass(apps_config=TWO_APP_CONTROLLED_TARGETS, triggered_by="CONTROLLED_STAGE_2_REPEAT")

        # ----------------------------------------------------
        # 阶段 3: Simulated Partial-Overlap Run (模拟部分重叠增量运行)
        # ----------------------------------------------------
        print("\n>>> [STAGE 3] 运行阶段 3: 模拟部分重叠增量运行 (Partial-Overlap Run - 注入新旧混合评论)...")
        stage3_run_id = self.db.start_ingestion_run("CONTROLLED_STAGE_3_PARTIAL_OVERLAP")
        s3_fetched = 0
        s3_inserted = 0
        s3_skipped = 0
        s3_failed = 0
        s3_reconciliation = []

        for app in TWO_APP_CONTROLLED_TARGETS:
            name = app["name"]
            app_id = self.db.get_or_create_app(name, app["category"])
            target_id = self.db.start_run_target(stage3_run_id, app_id, "Google Play Store")

            # 构造混合数据批次：5 条全新未出现的 review + 从 DB 查询出的 10 条已有 review
            mock_batch = []
            
            # 1. 注入 5 条全新评论
            for idx in range(1, 6):
                new_rev_id = f"controlled_new_{name.lower()}_{int(time.time())}_{idx}"
                mock_batch.append({
                    "review_id": new_rev_id,
                    "product_name": name,
                    "source": "Google Play Store",
                    "store": "Google Play Store",
                    "author": f"Incremental User {idx}",
                    "rating": 5,
                    "title": "",
                    "content": f"Simulated new review observation #{idx} for {name}.",
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "retrieved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "app_version": "3.1.0",
                    "verification_url": f"https://play.google.com/store/apps/details?id={app.get('play_id', '')}",
                    "raw_payload": f'{{"simulated_new_id": "{new_rev_id}", "idx": {idx}}}'
                })

            # 2. 查询 10 条已有的规范评论混入当前抓取批次 (模拟部分重叠)
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT review_id, author, rating, title, content, time, retrieved_at, app_version, verification_url, source
                    FROM normalized_reviews 
                    WHERE app_id = ? AND source = 'Google Play Store' 
                    LIMIT 10
                """, (app_id,))
                for row in cursor.fetchall():
                    item = dict(row)
                    item["product_name"] = name
                    item["raw_payload"] = f'{{"overlap_review_id": "{item["review_id"]}"}}'
                    mock_batch.append(item)

            ins, skip = self.db.insert_reviews_transaction(app_id, mock_batch, target_id=target_id)
            self.db.complete_run_target(target_id, "SUCCESS", len(mock_batch), ins, skip)

            s3_fetched += len(mock_batch)
            s3_inserted += ins
            s3_skipped += skip

            s3_reconciliation.append({
                "app_name": name,
                "fetched": len(mock_batch),
                "inserted": ins,
                "skipped": skip,
                "failed": 0
            })

        self.db.complete_ingestion_run(stage3_run_id, "SUCCESS", s3_fetched, s3_inserted, s3_skipped, s3_failed)
        stage3_res = {
            "run_id": stage3_run_id,
            "status": "SUCCESS",
            "total_fetched": s3_fetched,
            "total_inserted": s3_inserted,
            "total_skipped": s3_skipped,
            "total_failed": s3_failed,
            "reconciliation": s3_reconciliation
        }

        # ----------------------------------------------------
        # 格式化输出双应用三阶段对账矩阵 (2-App Final Reconciliation Matrix)
        # ----------------------------------------------------
        print("\n" + "="*95)
        print("【双应用三阶段最终对账矩阵 (2-App 3-Stage Final Reconciliation Matrix)】")
        print("="*95)
        print(f"{'App Name':<15} | {'Stage 1 (Initial)':<22} | {'Stage 2 (Immediate)':<22} | {'Stage 3 (Partial-Overlap)':<22}")
        print(f"{'':<15} | {'Fetch/Ins/Skip/Fail':<22} | {'Fetch/Ins/Skip/Fail':<22} | {'Fetch/Ins/Skip/Fail':<22}")
        print("-" * 95)

        for i, app in enumerate(TWO_APP_CONTROLLED_TARGETS):
            name = app["name"]
            r1 = stage1_res["reconciliation"][i]
            r2 = stage2_res["reconciliation"][i]
            r3 = stage3_res["reconciliation"][i]

            str1 = f"{r1['fetched']}/{r1['inserted']}/{r1['skipped']}/{r1['failed']}"
            str2 = f"{r2['fetched']}/{r2['inserted']}/{r2['skipped']}/{r2['failed']}"
            str3 = f"{r3['fetched']}/{r3['inserted']}/{r3['skipped']}/{r3['failed']}"

            print(f"{name:<15} | {str1:<22} | {str2:<22} | {str3:<22}")

        print("-" * 95)
        tot1 = f"{stage1_res['total_fetched']}/{stage1_res['total_inserted']}/{stage1_res['total_skipped']}/{stage1_res['total_failed']}"
        tot2 = f"{stage2_res['total_fetched']}/{stage2_res['total_inserted']}/{stage2_res['total_skipped']}/{stage2_res['total_failed']}"
        tot3 = f"{stage3_res['total_fetched']}/{stage3_res['total_inserted']}/{stage3_res['total_skipped']}/{stage3_res['total_failed']}"
        print(f"{'TOTAL (2 Apps)':<15} | {tot1:<22} | {tot2:<22} | {tot3:<22}")
        print("="*95 + "\n")

        # 数据库级记录数核对
        health = self.db.verify_data_health()
        print("【数据库底层状态核验 (Database Health Audit Summary)】")
        print(f"  - 全局调度批次数 (Total Ingestion Runs): {health['total_ingestion_runs']} (预期 3 次，全部可见)")
        print(f"  - 规范化评论总数 (Canonical Reviews in DB): {health['total_reviews_in_db']} 条 (去重保障)")
        print(f"  - 原始 Payload 观测总数 (Raw Payloads in DB): {health['raw_payloads_count']} 条 (包含多轮观测流水)")
        print(f"  - 异常审计日志数 (Collection Errors in DB): {health['collection_errors_count']} 条")
        print("="*95 + "\n")

        return {
            "stage1": stage1_res,
            "stage2": stage2_res,
            "stage3": stage3_res,
            "health": health
        }

    def run_three_case_incremental_test(self) -> Dict[str, Any]:
        """
        执行 5 款应用的三场景增量测试与对账输出 (5-App 3-Case Incremental Ingestion Test)。
        """
        print("\n" + "="*80)
        print("启动第二阶段 5 款应用三场景增量采集与对账校验 (5-App 3-Case Ingestion Test)...")
        print("="*80)

        with self.db.get_connection() as conn:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM collection_errors;")
            cursor.execute("DELETE FROM normalized_reviews;")
            cursor.execute("DELETE FROM raw_reviews;")
            cursor.execute("DELETE FROM run_targets;")
            cursor.execute("DELETE FROM ingestion_runs;")
            conn.commit()

        # 场景 1: Initial Load
        print("\n>>> [CASE 1] 运行场景 1: 初始空库加载 (Initial Load)...")
        res1 = self.run_pipeline_pass(triggered_by="TEST_CASE_1")

        # 场景 2: Immediate Repeat Run
        print("\n>>> [CASE 2] 运行场景 2: 紧接着重复运行 (Immediate Repeat Run)...")
        res2 = self.run_pipeline_pass(triggered_by="TEST_CASE_2")

        # 场景 3: Incremental Ingestion Run
        print("\n>>> [CASE 3] 运行场景 3: 增量运行 (Incremental Run)...")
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
            
            new_rev_id = f"inc_new_rev_{name.lower().replace(' ', '_')}_{int(time.time())}"
            mock_batch = [
                {
                    "review_id": new_rev_id,
                    "product_name": name,
                    "source": "Google Play Store",
                    "store": "Google Play Store",
                    "author": "Incremental Tester",
                    "rating": 5,
                    "content": f"New update observation for {name}.",
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "retrieved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "app_version": "2.5.0",
                    "verification_url": f"https://play.google.com/store/apps/details?id={app.get('play_id', '')}",
                    "raw_payload": '{"test": "incremental"}'
                }
            ]
            
            with self.db.get_connection() as conn:
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT review_id, author, rating, title, content, time, retrieved_at, app_version, verification_url, source 
                    FROM normalized_reviews WHERE app_id = ? AND source = 'Google Play Store' LIMIT 10
                """, (app_id,))
                for row in cursor.fetchall():
                    item = dict(row)
                    item["product_name"] = name
                    item["raw_payload"] = '{"test": "overlap"}'
                    mock_batch.append(item)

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

        print("\n" + "="*90)
        print("【5 款应用三场景增量采集与对账汇总报告 (Final Reconciliation Matrix by App)】")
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
