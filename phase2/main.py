# 导入 argparse 命令行解析与 Phase 2 数据库和管道组件
# Import argparse CLI module and Phase 2 database & pipeline components
import sys
import os
import argparse
from phase2.db import DatabaseManager
from phase2.pipeline import IngestionPipeline


def run_health_check(db_path: str = "datasets/data_ingestion.db") -> None:
    """
    运行 SQL 数据健康度诊断查询，检查 6 表数据量、NULL 缺失率、评分分布、平均文本长度与日志状态。
    Run SQL health inspection queries over the 6 normalized tables inspecting data health metrics.
    """
    print("\n" + "="*80)
    print("正在运行关系型数据库 SQL 数据健康度诊断 (Data Health & Quality Inspection)...")
    print("="*80)

    db = DatabaseManager(db_path)
    db.init_db()
    health = db.verify_data_health()

    print(f"\n[1] 6 表架构数据量统计 (6-Table Row Count Summary):")
    print(f"    - 注册应用数 (Registered Apps)                : {health.get('registered_apps_count', 0)} 款")
    print(f"    - 标准评论总行数 (Total Normalized Reviews)     : {health['total_reviews_in_db']} 条")
    print(f"    - 变更更新评论数 (Total Modified/Updated)       : {health.get('total_updated_reviews', 0)} 条")
    print(f"    - 原始 JSON Payload 数 (Raw JSON Payloads)     : {health.get('raw_payloads_count', 0)} 条")
    print(f"    - 调度历史记录数 (Total Pipeline Runs)          : {health.get('total_ingestion_runs', 0)} 次")
    print(f"    - 目标级调度记录数 (Run Target Execution Entries): {health.get('run_targets_count', 0)} 次")
    print(f"    - 异常审计日志数 (Collection Error Audit Logs)  : {health.get('collection_errors_count', 0)} 条")

    print(f"\n[2] 核心字段缺失统计 (Missing Field Counts):")
    print(f"    - 缺失发布时间 (Missing Publication Time): {health['missing_publication_times']} 条")
    print(f"    - 缺失应用版本 (Missing App Version)      : {health['missing_app_versions']} 条")
    print(f"    - 缺失评论标题 (Missing Title)            : {health['missing_titles']} 条")
    print(f"[3] 平均文本字符长度 (Avg Text Length)       : {health['avg_text_length_chars']} 字符")
    
    print(f"[4] 星级评分分布 (Rating Distribution):")
    for r_score in range(1, 6):
        cnt = health['rating_distribution'].get(r_score, 0)
        pct = (cnt / float(health['total_reviews_in_db']) * 100) if health['total_reviews_in_db'] > 0 else 0.0
        print(f"    - {r_score} 星评论: {cnt} 条 ({pct:.1f}%)")

    print(f"[5] 全局调度状态分布 (Ingestion Runs Summary):")
    for st, cnt in health['ingestion_runs_summary'].items():
        print(f"    - 状态 `{st}` 调度次数: {cnt} 次")

    print("="*80 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Sciencia AI Phase 2 Ingestion Control CLI Tool")
    parser.add_argument("--init-db", action="store_true", help="初始化关系型数据库 Schema 与索引")
    parser.add_argument("--run", action="store_true", help="运行 Phase 2 基于真实数据库的自动化生产数据管道 (写入 datasets/data_ingestion.db)")
    parser.add_argument("--health-check", action="store_true", help="运行关系型数据库 SQL 数据健康度诊断与统计")
    parser.add_argument("--test-2apps", action="store_true", help="运行双应用受控集成测试 (在独立测试数据库 datasets/test_ingestion.db 中执行)")
    parser.add_argument("--test-modifications", action="store_true", help="运行评论变更处理与 Target 隔离性测试 (在独立测试数据库 datasets/test_ingestion.db 中执行)")
    parser.add_argument("--test-cases", action="store_true", help="运行 5 款应用的三场景增量采集测试 (在独立测试数据库 datasets/test_ingestion.db 中执行)")
    parser.add_argument("--db-path", type=str, default=None, help="显式指定数据库文件路径 (默认为生产库 datasets/data_ingestion.db，测试默认使用 datasets/test_ingestion.db)")

    args = parser.parse_args()
    
    # 区分生产库与独立测试库 (Strict Physical Separation between Production DB and Test DB)
    default_prod_db = "datasets/data_ingestion.db"
    default_test_db = "datasets/test_ingestion.db"

    is_test_mode = args.test_2apps or args.test_modifications or args.test_cases
    db_path = args.db_path or (default_test_db if is_test_mode else default_prod_db)

    if not args.init_db and not args.run and not args.health_check and not is_test_mode:
        print(f"[-] 未指定任何 CLI 参数，默认运行生产数据库初始化、执行数据管道并打印健康诊断报告 ({db_path})...\n")
        db = DatabaseManager(db_path)
        db.init_db()
        pipeline = IngestionPipeline(db_path)
        pipeline.run_pipeline_pass()
        run_health_check(db_path)
    else:
        if args.init_db:
            db = DatabaseManager(db_path)
            db.init_db()
            print(f"[SUCCESS] 关系型数据库 Schema 与索引初始化完成: {db_path}")

        if args.test_2apps:
            print(f"[*] 正在独立测试数据库中运行双应用受控集成测试: {db_path}")
            pipeline = IngestionPipeline(db_path)
            pipeline.run_two_app_controlled_integration_test()

        if args.test_modifications:
            print(f"[*] 正在独立测试数据库中运行评论变更与 Target 作用域受控测试: {db_path}")
            pipeline = IngestionPipeline(db_path)
            pipeline.run_review_modification_controlled_test()

        if args.test_cases:
            print(f"[*] 正在独立测试数据库中运行三场景增量采集测试: {db_path}")
            pipeline = IngestionPipeline(db_path)
            pipeline.run_three_case_incremental_test()

        if args.run:
            print(f"[*] 正在运行真实生产数据采集管道: {db_path}")
            pipeline = IngestionPipeline(db_path)
            pipeline.run_pipeline_pass()

        if args.health_check:
            run_health_check(db_path)


if __name__ == "__main__":
    main()
