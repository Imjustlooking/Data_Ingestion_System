# 导入标准类型定义与 dataclass
# Import standard type hints and dataclass
from dataclasses import dataclass
from datetime import datetime
from typing import Optional, Dict, Any


@dataclass
class ProductRecord:
    """
    产品维度模型 (Product Dimension DTO)
    """
    product_name: str
    category: str
    website_url: Optional[str] = None
    product_id: Optional[int] = None


@dataclass
class IngestionRunLog:
    """
    管道运行追踪模型 (Ingestion Run Metadata Tracking DTO)
    """
    source: str
    product_name: str
    status: str  # "SUCCESS", "EMPTY", "FAILED"
    records_fetched: int = 0
    records_inserted: int = 0
    records_skipped: int = 0
    started_at: Optional[str] = None
    completed_at: Optional[str] = None
    error_details: Optional[str] = None
    run_id: Optional[int] = None


@dataclass
class ReviewRecord:
    """
    标准化评论数据与原生 Payload 传输模型 (Standardized Review & Raw Payload DTO)
    """
    review_id: str
    product_name: str
    store: str
    author: str
    rating: int
    content: str
    raw_payload: str  # 100% 保留未失真的源 JSON 原生字符串 / 100% preserved raw JSON string
    title: Optional[str] = ""
    time: Optional[str] = None  # 真实评论发布时间 / Genuine review publication timestamp
    retrieved_at: Optional[str] = None  # Pipeline 系统采集时刻 / Pipeline collection execution timestamp
    app_version: Optional[str] = ""
    verification_url: Optional[str] = ""
