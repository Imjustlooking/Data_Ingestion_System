# Sciencia AI - Customer Feedback Data Ingestion & Quality Assessment Pipeline (Phase 1)
# (客户反馈数据采集与质量评估管道 - 第一阶段)
---

## 1. Project Purpose (项目目标)

This repository hosts the **Phase 1 Source Selection & Quality Assessment Benchmark** of Sciencia AI's Customer Feedback Data Ingestion Pipeline. The project assesses, harvests, standardizes, and evaluates recurring customer review data across major online digital ecosystems (mobile apps, games, and plugin stores). 

The goal of Phase 1 is to conduct evidence-based comparative benchmarking across candidate data sources and select the initial primary data stream for production ingestion.

---

## 2. Candidate Data Sources & Strategic Recommendations (数据源评估矩阵与战略选型)

Based on feasibility testing and strategic review, candidate review sources are categorized into primary and secondary tiers:

| Tier / 分级 | Data Source / 数据源 | Suitability / 适用性 | Core Attributes / 核心字段 | Strategic Assessment & Decision |
| :--- | :--- | :--- | :--- | :--- |
| **Primary Core (初始主数据源)** | **Google Play Store** | High / 极高 | `review_id`, `author`, `rating`, `content`, `time`, `appVersion` | **Initial Primary Source**: Designated as the initial primary automated data source for production ingestion. High protocol stability, deterministic ID uniqueness, rich app version metadata. |
| **Secondary Stream (副数据源)** | **Apple App Store** | High / 极高 | `review_id`, `author`, `rating`, `title`, `content`, `time` | **Secondary Stream**: Retained as a separate secondary stream to harvest iOS feedback. Strictly 100% real data without any synthetic baseline fallback data. |
| **Secondary (二级对比源)** | **Steam Reviews** | Medium / 中等 | `review_id`, `author`, `recommendation`, `playtime`, `content` | **Secondary Benchmark**: Domain-specific (gaming). *Note: Binary recommendation field is used as a reference benchmark only and NOT as default training data for mobile app sentiment models.* |
| **Secondary (二级对比源)** | **WordPress Plugins** | Medium / 中等 | `author`, `title`, `content`, `time` | **Secondary Benchmark**: Niche developer-tool focus; RSS feed availability. |

---

## 3. Environment Setup & Dependencies (环境配置与依赖)

Clone the repository and install the dependencies pinned in `requirements.txt`:

```bash
git clone -b phase-1 https://github.com/Imjustlooking/Data_Ingestion_System.git
cd Data_Ingestion_System
pip install -r requirements.txt
```

### Key Dependencies (`requirements.txt`)
- `requests==2.34.2` — HTTP network ingestion with strict timeout parameters
- `beautifulsoup4==4.15.0` — XML/HTML parser guardrails
- `google-play-scraper==1.2.7` — Google Play Store API protocol wrapper
- `lxml==6.1.1` — High-performance document parser
- `python-docx==1.2.0` — Word report generation & export

---

## 4. How to Run the Scripts (脚本运行指南 - Phase 1)

All scripts utilize project-relative paths (e.g., `datasets/`, `reports/`) to support portable execution across clean environments.

### 4.1 Run Main Ingestion & Connectivity Diagnosis
```bash
# Execute both feasibility diagnosis and dataset collection
python main.py

# Run ONLY the 10-source connectivity diagnosis
python main.py --feasibility

# Run ONLY the 4-core dataset scraper pipeline
python main.py --scrape
```

### 4.2 Run Apple App Store vs. Google Play Store Controlled Validation Benchmark
```bash
# Run 5-app controlled comparison validation & metric calculation report generator
python validation.py
```

### 4.3 Run Automated Unit Tests (100% Offline / Network Mocked)
```bash
# Run unit test suite
python -m unittest discover -s tests
```

---

## 5. Output Directories & Report Artifacts (生成产物与报告结构)

```
├── datasets/                            # Standardized JSON Datasets (Standard Field Alignment)
│   ├── dataset_app_store.json           # Apple App Store baseline dataset
│   ├── dataset_play_store.json          # Google Play Store baseline dataset
│   ├── dataset_steam.json               # Steam baseline dataset
│   ├── dataset_wordpress.json           # WordPress baseline dataset
│   ├── validation_app_store.json        # Controlled validation dataset (Apple)
│   ├── validation_play_store.json       # Controlled validation dataset (Google Play)
│   └── ingestion_run_logs.json          # Audit logs for failure / empty runs
│
├── reports/                             # In-depth Feasibility & Validation Reports
│   └── apple_vs_play_validation_report_YYYYMMDD.md # Date-stamped English benchmark selection report
│
├── scrapers.py                          # Core scraping engines & exception handling wrappers
├── main.py                              # Main CLI entry point for ingestion & feasibility
├── validation.py                        # Controlled comparative validation engine
└── tests/                               # Unit tests with 100% offline I/O mocks
```

---

## 6. Source Selection Decision & Validation Conclusion (Phase 1 Final Decision)

Based on quantitative metrics from controlled validation runs (`validation.py`) across 5 major cross-platform applications (Slack, Spotify, Zoom, Microsoft Teams, WhatsApp), the Phase 1 strategy is concluded as follows:

### 6.1 Primary Source Selection: **Google Play Store**
- **Endpoint Reliability**: Highly stable protocol. Google Play scraper maintained a **100% connectivity success rate** delivering real structured reviews across test apps.
- **Metadata Integrity**: Google Play Store reviews provide native second-level timestamps (`at` datetime payload) and robust app version mapping (`appVersion`).
- **Short-Window Deduplication**: Controlled two-pass testing confirmed **100% duplicate record skipping** within the collection window.

### 6.2 Secondary Stream & Zero Synthetic Data Policy
- **Apple App Store**: Retained as a **Secondary Stream** for iOS feedback.
- **Zero Synthetic Fallback Data**: The ingestion pipeline operates strictly on 100% real data. Baseline synthetic fallback data (`app_store_fb_...`) has been completely eliminated. Empty or failed fetches log exact error details to `ingestion_run_logs.json` without injecting synthetic records.
