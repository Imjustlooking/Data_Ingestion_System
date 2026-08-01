# 导入正则表达式与类型定义
# Import regex and typing modules
import re
import json
from datetime import datetime
from typing import Tuple, Optional, Dict, Any


def clean_text(text: str) -> str:
    """
    剥离不可见控制字符、规范化空白字符与换行符。
    Strip control characters, normalize whitespaces, and clean raw text string.
    
    :param text: 原始文本字符串 / Raw input text
    :return: 清洗后的文本 / Cleaned text string
    """
    if not text:
        return ""
    # 剥离控制字符（保留换行 \n 与制表符 \t）
    # Strip ASCII control characters except newline and tab
    cleaned = re.sub(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]', '', text)
    # 规范化连续的空白字符
    # Normalize multiple whitespace characters
    cleaned = re.sub(r'[ \t]+', ' ', cleaned)
    return cleaned.strip()


def normalize_rating(rating_input: Any) -> int:
    """
    将星级评分标准化为 1-5 之间的整数。
    Normalize rating input into standard integer range between 1 and 5.
    
    :param rating_input: 原始评分 (字符串或数值) / Raw rating input (string or numeric)
    :return: 标准化整数评分 / Normalized integer rating (1-5)
    """
    try:
        val = float(rating_input)
        rating_int = int(round(val))
        return max(1, min(5, rating_int))
    except (ValueError, TypeError):
        return 1  # 遇到无法解析的异常评分时安全归一为最小值 1


def normalize_timestamp(timestamp_input: Any) -> Optional[str]:
    """
    将不同格式的时间戳规范化转化为统一的 ISO 格式字符串 (%Y-%m-%d %H:%M:%S)。
    Normalize various timestamp formats into standard ISO string (%Y-%m-%d %H:%M:%S).
    
    :param timestamp_input: 原始时间戳 (datetime 对象或 ISO 字符串) / Raw timestamp input
    :return: 规范化时间戳字符串，无法解析则返回 None / Standardized timestamp string or None
    """
    if not timestamp_input or timestamp_input == "N/A":
        return None
        
    if isinstance(timestamp_input, datetime):
        return timestamp_input.strftime("%Y-%m-%d %H:%M:%S")
        
    if isinstance(timestamp_input, str):
        try:
            # 尝试 ISO 格式解析 (处理包含 Z 或时区偏移量的字符串)
            dt = datetime.fromisoformat(timestamp_input.replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d %H:%M:%S")
        except Exception:
            try:
                # 尝试标准常规格式解析
                dt = datetime.strptime(timestamp_input, "%Y-%m-%d %H:%M:%S")
                return dt.strftime("%Y-%m-%d %H:%M:%S")
            except Exception:
                return timestamp_input.strip()
                
    return None


def validate_review(review_dict: Dict[str, Any]) -> Tuple[bool, str]:
    """
    校验单条评论记录的核心字段完整度，拦截脏数据或缺失关键主键的数据。
    Validate review record mandatory fields, flagging malformed or missing key records.
    
    :param review_dict: 待校验的评论字典 / Review item dictionary
    :return: (是否合规, 校验诊断消息) / Tuple of (is_valid, validation_message)
    """
    review_id = review_dict.get("review_id")
    if not review_id or str(review_id).strip() in ("", "N/A", "None"):
        return False, "Missing or invalid review_id"
        
    content = review_dict.get("content")
    if content is None or not str(content).strip():
        return False, "Missing or empty review content"
        
    return True, "Valid"
