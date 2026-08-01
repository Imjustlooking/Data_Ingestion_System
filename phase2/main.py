# 导入 argparse 命令行解析与 Phase 2 数据库和管道组件
# Import argparse CLI module and Phase 2 database & pipeline components
import sys
import os
import argparse
from phase2.db import DatabaseManager
from phase2.pipeline import IngestionPipeline


def run_health_check(db_path: str = "datasets/data_ingestion.db") -> None:
    """
    运行 SQL 数据健康度诊断查询，检查 NULL 缺失率、评分分布、平均文本长度与日志状态。
    Run SQL health inspection queries inspecting missing value rates, rating dist, avg text length, and runs.
    """
    print("\n" + "="*80)
    print("正在运行关系型数据库 SQL 数据健康度诊断 (Data Health & Quality Inspection)...")
    print("="*80)

    db = DatabaseManager(db_path)
    db.init_db()
    health = db.verify_data_health()

    print(f"\n[1] 数据库评论总行数 (Total Reviews in DB): {health['total_reviews_in_db']} 条")
    print(f"[2] 核心字段缺失统计 (Missing Field Counts):")
    print(f"    - 缺失发布时间 (Missing Publication Time): {health['missing_publication_times']} 条")
    print(f"    - 缺失应用版本 (Missing App Version)      : {health['missing_app_versions']} 条")
    print(f"    - 缺失评论标题 (Missing Title)            : {health['missing_titles']} 条")
    print(f"[3] 平均文本字符长度 (Avg Text Length)       : {health['avg_text_length_chars']} 字符")
    
    print(f"[4] 星级评分分布 (Rating Distribution):")
    for r_score in range(1, 6):
        cnt = health['rating_distribution'].get(r_score, 0)
        pct = (cnt / float(health['total_reviews_in_db']) * 100) if health['total_reviews_in_db'] > 0 else 0.0
        print(f"    - {r_score} 星评论: {cnt} 条 ({pct:.1f}%)")

    print(f"[5] 管道运行日志摘要 (Ingestion Runs Summary):")
    for st, cnt in health['ingestion_runs_summary'].items():
        print(f"    - 状态 `{st}` 调度次数: {cnt} 次")

    print("="*80 + "\n")


def main():
    parser = argparse.ArgumentParser(description="Sciencia AI Phase 2 Ingestion Control CLI Tool")
    parser.add_argument("--init-db", action="store_true", help="初始化关系型数据库 Schema 与索引")
    parser.add_argument("--run", action="store_true", help="运行 Phase 2 基于数据库的自动化数据管道")
    parser.add_argument("--health-check", action="store_true", help="运行关系型数据库 SQL 数据健康度诊断与统计")
    parser.add_argument("--db-path", type=str, default="datasets/data_ingestion.db", help="数据库文件路径")

    args = parser.parse_args()

    db_path = args.db_path

    if not args.init_db and not args.run and not args.health_check:
        print("[-] 未指定任何 CLI 参数，默认先运行数据库初始化、执行数据管道并打印健康诊断报告...\n")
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

        if args.run:
            pipeline = IngestionPipeline(db_path)
            pipeline.run_pipeline_pass()

        if args.health_check:
            run_health_check(db_path)


if __name__ == "__main__":
    main()
