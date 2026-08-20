# 导入网络请求、时间戳、JSON 序列化与清洗子程序
# Import requests, datetime, json, and phase2 cleaner utilities
import json
import requests
from datetime import datetime
from typing import List, Dict, Any, Tuple, Optional
from google_play_scraper import Sort, reviews as play_store_reviews

from phase2.cleaner import (
    clean_text,
    normalize_rating,
    normalize_timestamp,
    validate_review
)


def fetch_google_play_reviews(app_name: str, package_id: str, count: int = 100) -> Tuple[List[Dict[str, Any]], str, Optional[str]]:
    """
    使用 google-play-scraper 第三方库抓取 Google Play Store 评论，保留未失真的 raw_payload，并进行数据清洗校验。
    Fetch Google Play Store reviews via scraper library, preserving un-distorted raw_payload and clean/validate fields.
    
    :param app_name: 应用名称 / Application name
    :param package_id: 包名 / Package ID
    :param count: 目标抓取数量 / Target count
    :return: (清洗并校验通过的评论列表, 执行状态, 错误描述) / Tuple of (cleaned_reviews, status, error_details)
    """
    reviews = []
    retrieved_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    error_details = None

    try:
        results, _ = play_store_reviews(
            package_id,
            lang='en',
            country='us',
            sort=Sort.NEWEST,
            count=count
        )

        for item in results:
            raw_payload_str = json.dumps(item, ensure_ascii=False, default=str)
            review_id = str(item.get("reviewId", "")).strip()
            author = clean_text(str(item.get("userName", "Anonymous")))
            rating = normalize_rating(item.get("score", 1))
            content = clean_text(str(item.get("content", "")))
            version = clean_text(str(item.get("appVersion", "")))
            pub_time = normalize_timestamp(item.get("at"))

            review_dict = {
                "review_id": review_id,
                "product_name": app_name,
                "source": "Google Play Store",
                "store": "Google Play Store",
                "author": author,
                "rating": rating,
                "title": "",  # Google Play 原生不提供标题 / Google Play does not provide review titles natively
                "content": content,
                "time": pub_time,
                "retrieved_at": retrieved_at,
                "app_version": version,
                "verification_url": f"https://play.google.com/store/apps/details?id={package_id}",
                "raw_payload": raw_payload_str
            }

            is_valid, msg = validate_review(review_dict)
            if is_valid:
                reviews.append(review_dict)

        if not reviews:
            error_details = "google-play-scraper 正常响应，但未解析出有效评论记录 (Empty Result)"
    except Exception as e:
        error_details = f"google-play-scraper 抓取触发异常: {str(e)}"

    status = "SUCCESS" if reviews else ("EMPTY" if "Empty Result" in (error_details or "") else "FAILED")
    return reviews, status, error_details


def fetch_apple_app_store_reviews(app_name: str, app_id: str) -> Tuple[List[Dict[str, Any]], str, Optional[str]]:
    """
    使用 iTunes RSS API 抓取 Apple App Store 评论，保留 raw_payload，记录真实响应数据与异常。
    Fetch Apple App Store reviews via iTunes RSS API, preserving raw_payload and logging errors on empty feeds.
    
    :param app_name: 应用名称 / Application name
    :param app_id: Apple App Store 唯一标识符 / App ID
    :return: (清洗并校验通过的评论列表, 执行状态, 错误描述) / Tuple of (cleaned_reviews, status, error_details)
    """
    reviews = []
    retrieved_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    headers = {"User-Agent": "Mozilla/5.0"}
    url = f"https://itunes.apple.com/us/rss/customerreviews/limit=100/id={app_id}/json"
    error_details = None

    try:
        response = requests.get(url, headers=headers, timeout=10)
        if response.status_code == 200:
            data = response.json()
            entries = data.get("feed", {}).get("entry", [])
            entries_list = entries if isinstance(entries, list) else ([entries] if isinstance(entries, dict) else [])
            review_items = entries_list[1:] if len(entries_list) > 1 else entries_list

            for entry in review_items:
                if not isinstance(entry, dict):
                    continue
                raw_payload_str = json.dumps(entry, ensure_ascii=False, default=str)
                review_id = str(entry.get("id", {}).get("label", "")).strip()
                author = clean_text(entry.get("author", {}).get("name", {}).get("label", "Anonymous"))
                rating = normalize_rating(entry.get("im:rating", {}).get("label", 1))
                version = clean_text(entry.get("im:version", {}).get("label", ""))
                title = clean_text(entry.get("title", {}).get("label", ""))
                content = clean_text(entry.get("content", {}).get("label", ""))

                raw_updated = entry.get("updated", {}).get("label", "")
                pub_time = normalize_timestamp(raw_updated)

                review_dict = {
                    "review_id": review_id,
                    "product_name": app_name,
                    "source": "Apple App Store",
                    "store": "Apple App Store",
                    "author": author,
                    "rating": rating,
                    "title": title,
                    "content": content,
                    "time": pub_time,
                    "retrieved_at": retrieved_at,
                    "app_version": version,
                    "verification_url": f"https://apps.apple.com/us/app/id{app_id}",
                    "raw_payload": raw_payload_str
                }

                is_valid, msg = validate_review(review_dict)
                if is_valid:
                    reviews.append(review_dict)

            if not reviews:
                error_details = "iTunes RSS API 响应 200，但未解析出有效评论记录 (Empty Feed)"
        else:
            error_details = f"iTunes RSS API 请求非 200 响应，状态码: HTTP {response.status_code}"
    except Exception as e:
        error_details = f"Apple App Store 网络抓取超时或异常: {str(e)}"

    status = "SUCCESS" if reviews else ("EMPTY" if "Empty Feed" in (error_details or "") else "FAILED")
    return reviews, status, error_details
