# 导入标准类型定义与 dataclass
# Import standard type hints and dataclass
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class AppRecord:
    """
    应用维度模型 (Application Dimension DTO - Table: apps)
    """
    app_name: str
    category: str
    play_package_id: Optional[str] = None
    apple_app_id: Optional[str] = None
    app_id: Optional[int] = None


@dataclass
class IngestionRunLog:
    """
    管道运行追踪模型 (Pipeline Execution Log DTO - Table: ingestion_runs)
    """
    status: str  # "SUCCESS", "EMPTY", "PARTIAL", "FAILED"
    source: str = "Multi-Source"
    product_name: str = "All Apps"
    total_fetched: int = 0
    total_inserted: int = 0
    total_updated: int = 0  # 变更更新数 / Total modified records updated
    total_skipped: int = 0
    total_failed: int = 0
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    triggered_by: str = "CLI"
    error_details: Optional[str] = None
    records_fetched: int = 0
    records_inserted: int = 0
    records_updated: int = 0  # 变更更新数别名 / Alias for updated records
    records_skipped: int = 0
    run_id: Optional[int] = None


@dataclass
class RunTargetLog:
    """
    应用目标粒度执行追踪模型 (Granular Target Execution DTO - Table: run_targets)
    """
    run_id: int
    app_id: int
    source: str  # "Google Play Store", "Apple App Store"
    status: str  # "SUCCESS", "EMPTY", "FAILED"
    fetched_count: int = 0
    inserted_count: int = 0
    updated_count: int = 0  # 变更更新数 / Number of modified reviews updated
    skipped_count: int = 0
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    target_id: Optional[int] = None


@dataclass
class RawReviewRecord:
    """
    原生 Payload 观测数据模型 (Untouched JSON Payload DTO - Table: raw_reviews)
    支持多轮观测流水保存 (Preserves multi-run observation history across executions)
    """
    target_id: int
    review_id: str
    raw_json: str
    retrieved_at: str
    raw_id: Optional[int] = None


@dataclass
class ReviewRecord:
    """
    标准化评论数据模型 (Normalized Clean Review DTO - Table: normalized_reviews)
    基于 (app_id, source, review_id) 建立 Target 作用域规范复合唯一约束
    (Enforces target-scoped canonical composite uniqueness on app_id + source + review_id)
    """
    review_id: str
    product_name: str
    source: str  # 来源数据源平台 (如 "Google Play Store", "Apple App Store") / Source platform
    author: str
    rating: int
    content: str
    raw_payload: str  # 100% 保留未失真的源 JSON 原生字符串 / 100% preserved raw JSON string
    store: Optional[str] = None  # 向后兼容别名 / Backward compatibility alias
    title: Optional[str] = ""
    time: Optional[str] = None  # 真实评论发布时间 / Genuine review publication timestamp
    retrieved_at: Optional[str] = None  # Pipeline 系统采集时刻 / Pipeline collection execution timestamp
    app_version: Optional[str] = ""
    verification_url: Optional[str] = ""
    updated_at: Optional[str] = None  # 规范记录最后变更更新时间 / Timestamp of last in-place update
    app_id: Optional[int] = None
    raw_id: Optional[int] = None
    review_id_pk: Optional[int] = None


@dataclass
class CollectionErrorLog:
    """
    异常与错误审计日志模型 (Audit Log DTO - Table: collection_errors)
    """
    run_id: int
    target_id: Optional[int]
    source: str
    app_name: str
    status: str  # "EMPTY", "FAILED"
    error_details: str
    logged_at: Optional[str] = None
    error_id: Optional[int] = None


# 向后兼容别名 (Backward compatibility alias)
ProductRecord = AppRecord
