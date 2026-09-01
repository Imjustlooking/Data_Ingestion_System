# Sciencia AI - Customer Feedback Data Ingestion & Quality Assessment Pipeline
# (客户反馈数据采集与质量评估管道)
---

## 1. Project Purpose (项目目标)

This repository hosts the **Sciencia AI Customer Feedback Data Ingestion Pipeline**. The project focuses on assessing, harvesting, standardizing, and evaluating recurring customer review data across major online digital ecosystems (mobile apps, games, and plugin stores). 

The goal is to build an evidence-based, robust, relational database-backed ingestion pipeline to feed downstream NLP sentiment analysis, user experience analytics, and product quality tracking models.

---

## 2. Candidate Data Sources & Strategic Recommendations (数据源评估矩阵与战略选型)

Based on feasibility testing and strategic review, candidate review sources are categorized into primary and secondary tiers:

| Tier / 分级 | Data Source / 数据源 | Suitability / 适用性 | Core Attributes / 核心字段 | Strategic Assessment & Decision |
| :--- | :--- | :--- | :--- | :--- |
| **Primary Core (初始主数据源)** | **Google Play Store** | High / 极高 | `review_id`, `author`, `rating`, `content`, `time`, `appVersion`, `raw_payload` | **Initial Primary Source**: Designated as the initial primary automated data source for production ingestion pipeline. High protocol stability, deterministic ID uniqueness, rich app version metadata. |
| **Secondary Stream (副数据源)** | **Apple App Store** | High / 极高 | `review_id`, `author`, `rating`, `title`, `content`, `time`, `raw_payload` | **Secondary Stream**: Retained as a separate secondary stream to harvest platform-specific iOS user feedback with structured error logging on empty or failed responses. |
| **Secondary (二级对比源)** | **Steam Reviews** | Medium / 中等 | `review_id`, `author`, `recommendation`, `playtime`, `content` | **Secondary Benchmark**: Domain-specific (gaming). *Note: Binary recommendation field is used as a reference benchmark only and NOT as default training data for mobile app sentiment models.* |
| **Secondary (二级对比源)** | **WordPress Plugins** | Medium / 中等 | `author`, `title`, `content`, `time` | **Secondary Benchmark**: Niche developer-tool focus; RSS feed availability. |

---

## 3. Environment Setup & Dependencies (环境配置与依赖)

Clone the repository and install the dependencies pinned in `requirements.txt`:

```bash
git clone https://github.com/Imjustlooking/Data_Ingestion_System.git
cd Data_Ingestion_System
pip install -r requirements.txt
```

### Key Dependencies (`requirements.txt`)
- `requests==2.34.2` — HTTP network ingestion with strict timeout parameters
- `beautifulsoup4==4.15.0` — XML/HTML parser guardrails
- `google-play-scraper==1.2.7` — Google Play Store third-party collection library wrapper
- `lxml==6.1.1` — High-performance document parser
- `python-docx==1.2.0` — Word report generation & export

---

## 4. How to Run the Scripts (脚本运行指南)

All modules utilize project-relative paths (e.g., `datasets/`, `phase2/`) to support portable execution across clean environments.

### 4.1 Phase 1 Ingestion & Feasibility Benchmark
```bash
# Execute both feasibility diagnosis and dataset collection
python -m phase1.main

# Run ONLY the 10-source connectivity diagnosis
python -m phase1.main --feasibility

# Run ONLY the 4-core dataset scraper pipeline
python -m phase1.main --scrape

# Run 5-app controlled comparative validation & metric report generation
python -m phase1.validation
```

### 4.2 Phase 2 Relational Database Pipeline & Integration Testing
```bash
# Initialize Phase 2 relational database schema (6 tables)
python -m phase2.main --init-db

# Run Phase 2 automated database ingestion pipeline pass
python -m phase2.main --run

# Run SQL data health inspection queries and diagnostic report
python -m phase2.main --health-check

# Run 2-App controlled database integration test (Initial Load, Immediate Repeat, Simulated Partial-Overlap)
python -m phase2.main --test-2apps

# Run review modification handling & target-scoped uniqueness controlled test (4-pass verification)
python -m phase2.main --test-modifications

# Execute 5-App 3-case incremental ingestion tests & print reconciliation matrix
python -m phase2.main --test-cases
```

### 4.3 Run Automated Unit Test Suite (100% Offline / Network Mocked)
```bash
# Run full unit test suite (Phase 1 & Phase 2 tests)
python -m unittest discover -s tests
```

---

## 5. Repository Layout & Artifact Structures (目录结构与产物)

```
├── docs/                                # Formal Engineering & Database Design Specs
│   └── phase2_database_design.md        # 6-table ER diagram, table definitions & Data Dictionary (v1.2)
│
├── phase1/                              # Phase 1 Source Selection & Benchmark Module
│   ├── scrapers.py                      # Candidate scrapers & connectivity checkers
│   ├── validation.py                    # Controlled comparative validation engine
│   └── main.py                          # Phase 1 CLI tool
│
├── phase2/                              # Phase 2 Relational Database Ingestion Pipeline
│   ├── models.py                        # Standard DTOs (AppRecord, IngestionRunLog, ReviewRecord, etc.)
│   ├── cleaner.py                       # Automated text cleaning, rating & timestamp normalizer
│   ├── db.py                            # 6-table SQLite DB Manager, transaction loader & SQL health checker
│   ├── scrapers.py                      # Production Google Play & Apple App connectors (raw_payload preserved)
│   ├── pipeline.py                      # Integrated ingestion pipeline & controlled integration testing
│   └── main.py                          # Phase 2 CLI entry point
│
├── datasets/                            # Persistent SQLite Database & Output Datasets
│   ├── data_ingestion.db                # SQLite Relational Database (6 tables: apps, ingestion_runs, etc.)
│   ├── validation_app_store.json        # Real Apple App Store benchmark dataset
│   ├── validation_play_store.json       # Real Google Play Store benchmark dataset
│   └── ingestion_run_logs.json          # Failure / empty run audit logs
│
├── reports/                             # Date-Stamped Assessment Reports
│   └── apple_vs_play_validation_report_YYYYMMDD.md # Date-stamped English benchmark selection report
│
└── tests/                               # Unit tests with 100% offline I/O mocks
    ├── test_phase2.py                   # Phase 2 DB, cleaner, 2-App & multi-case tests
    ├── test_validation.py               # Phase 1 validation pipeline tests
    └── test_scraper.py                  # Phase 1 scraper unit tests
```

---

## 6. Source Selection Decision & Phase 2 Database Pipeline (选型决策与第二阶段设计)

Based on the quantitative results from controlled validation tests across 5 major cross-platform applications (Slack, Spotify, Zoom, Microsoft Teams, WhatsApp), the final ingestion pipeline strategy is decided as follows:

### 6.1 Primary Source Selection: **Google Play Store**
- **Endpoint Reliability**: Highly stable protocol. While the Apple App Store RSS JSON endpoints experience regional restrictions, Google Play scraper maintained a **100% connectivity success rate** delivering structured real reviews across target apps.
- **Metadata Integrity**: Google Play Store reviews provide native second-level timestamps (`at` datetime payload) and robust app version mapping (`appVersion`).
- **Idempotency**: Controlled short-window collection testing confirmed **100% duplicate record skipping** during immediate consecutive polling. Canonical deduplication is enforced at the database level using `(app_id, source, review_id)`.

### 6.2 Secondary Ingestion Stream: **Apple App Store**
- **Apple App Store**: Retained as a **Secondary Stream** to harvest platform-specific iOS user feedback. 
- **Real-Data Audit Logging**: When fetch attempts fail or return empty feeds under specific regions, exact error details are recorded directly in `collection_errors` and `ingestion_run_logs.json` without injecting unverified records.

### 6.3 Phase 2 Database Ingestion Infrastructure
Phase 2 establishes a formal 6-table relational database model (`data_ingestion.db`) featuring:
1. **Full Execution Visibility**: Every run (SUCCESS, EMPTY, PARTIAL, FAILED) is recorded in `ingestion_runs`, `run_targets`, and `collection_errors`.
2. **Raw Data Preservation & Lineage**: `raw_reviews` stores untouched raw JSON payloads across runs for zero-loss feature engineering and full auditability.
3. **Target-Scoped Canonical Deduplication**: Composite unique constraint `UNIQUE(app_id, source, review_id)` on `normalized_reviews` ensures target-level idempotent loading.
4. **Dynamic Review Modification Handling**: Detects user review content/rating updates, performs in-place update with `updated_at` timestamp & `raw_id` lineage pointer, and enforces the 5-dimensional reconciliation equation: $\text{Total Fetched} = \text{Inserted} + \text{Updated} + \text{Skipped} + \text{Failed}$.
5. **Controlled Integration Testing**: Verifies initial load, immediate repeat run (short-window idempotency), modified review in-place updates, and incremental runs with strict mathematical reconciliation.
