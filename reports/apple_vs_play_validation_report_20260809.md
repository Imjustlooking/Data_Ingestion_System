# Cross-Platform Review Ingestion Benchmark & Source Selection Report

> **Document ID**: REPORT-20260809-VAL-01  
> **Date**: August 09, 2026  
> **Target Applications (5 Apps)**: Slack, Spotify, Zoom, Microsoft Teams, WhatsApp  
> **Associated Data Files**: [validation_app_store.json](../datasets/validation_app_store.json), [validation_play_store.json](../datasets/validation_play_store.json), [ingestion_run_logs.json](../datasets/ingestion_run_logs.json)

---

## 1. Assessment Conclusion & Source Selection

This evaluation conducted controlled comparative testing on data ingestion for 5 cross-platform applications (Slack, Spotify, Zoom, Microsoft Teams, WhatsApp) across Apple App Store and Google Play Store:

1. **Initial Primary Source**: Designate **Google Play Store** as the initial primary data source for the automated production ingestion pipeline.
2. **Secondary Stream**: Retain **Apple App Store** as a separate iOS feedback secondary stream without injecting any synthetic fallback data.

---

## 2. Results by App & Platform

Sampled evaluation metrics across the 5 target applications using comparable sample sizes are as follows:

| App Name | Platform | Per-App Records | Core Completeness | Publication Timestamp | Review Title | App Version |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Slack** | Apple App Store | 49 | 100.0% | 100.0% | 100.0% | 100.0% |
| **Slack** | Google Play Store | 100 | 100.0% | 100.0% | 0.0% | 84.0% |
| **Spotify** | Apple App Store | 49 | 100.0% | 100.0% | 100.0% | 100.0% |
| **Spotify** | Google Play Store | 100 | 100.0% | 100.0% | 0.0% | 79.0% |
| **Zoom** | Apple App Store | 49 | 100.0% | 100.0% | 100.0% | 100.0% |
| **Zoom** | Google Play Store | 100 | 100.0% | 100.0% | 0.0% | 66.0% |
| **Microsoft Teams** | Apple App Store | 49 | 100.0% | 100.0% | 100.0% | 100.0% |
| **Microsoft Teams** | Google Play Store | 100 | 100.0% | 100.0% | 0.0% | 82.0% |
| **WhatsApp** | Apple App Store | 49 | 100.0% | 100.0% | 100.0% | 100.0% |
| **WhatsApp** | Google Play Store | 100 | 100.0% | 100.0% | 0.0% | 83.0% |
| **5 Apps Total (Apple)** | **Apple App Store** | **245** | **100.0%** | **100.0%** | **100.0%** | **100.0%** |
| **5 Apps Total (Google)** | **Google Play Store** | **500** | **100.0%** | **100.0%** | **0.0%** | **78.8%** |

### Field Classification Details:
- **Core Completeness**: Measures the presence of mandatory fields (`review_id`, `author`, `rating`, `content`, and genuine review publication timestamp `time`). Both platforms achieved high core completeness.
- **Platform-Specific Fields**: Google Play native data stream does not provide individual review titles (`title`), which is an intrinsic data format characteristic rather than a data quality defect. Apple RSS includes review titles.
- **Timestamp Standards**: Genuine review publication timestamps are populated into the `time` field. Pipeline execution timestamps are recorded separately in `retrieved_at`. Imprecise source timestamps are objectively marked as `N/A`.

---

## 3. Direct Idempotency Test Results

To directly evaluate deduplication idempotency, 2 consecutive complete ingestion passes (Run 1 and Run 2) were executed across the 5 applications using `PersistentDeduplicationStore`:

| Platform | Run | 5 Apps Total Fetched | New Inserted | Duplicates Skipped | Missing/Unstable IDs |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Google Play Store** | Run 1 | 500 | 500 | 0 | 0 |
| **Google Play Store** | Run 2 | 500 | 3 | 497 | 0 |
| **Apple App Store** | Run 1 | 245 | 245 | 0 | 0 |
| **Apple App Store** | Run 2 | 245 | 0 | 245 | 0 |

- **Test Conclusion**: The immediate two-pass test confirms that reviews retrieved within the same collection window are loaded without record duplication, achieving 100% duplicate skipping across the short-window test pass.

---

## 4. Collection Library & Ingestion Tracking

1. **Scraper Library Specification**: `google-play-scraper` is a third-party open-source collection library rather than an official Google Play API; its stability is framed as an observed test result under controlled testing environments.
2. **Zero Synthetic Data & Error Audit Logging**: Baseline fallback data has been completely eliminated. When a fetch fails or returns an empty feed, it is recorded as a failed/empty run, saving exact error details to the audit log file [ingestion_run_logs.json](../datasets/ingestion_run_logs.json).
