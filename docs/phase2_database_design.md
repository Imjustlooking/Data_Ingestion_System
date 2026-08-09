# Phase 2 Database Architecture & Schema Specification
## (第二阶段关系型数据库架构与 Schema 设计规范)

> **Document ID**: SPEC-20260809-DB-01  
> **Target Database Engine**: SQLite (3.x) / PostgreSQL Compatible  
> **Associated Target Data**: `datasets/data_ingestion.db`  

---

## 1. System Overview & Design Principles (系统概述与设计原则)

The Phase 2 ingestion infrastructure transitions Sciencia AI's data collection pipeline from static JSON datasets to a **6-table normalized relational database architecture**.

### Core Engineering Principles:
1. **Full Execution History Visibility**: Every pipeline pass—whether resulting in `SUCCESS`, `EMPTY`, `PARTIAL`, or `FAILED` status—is persistently tracked in `ingestion_runs`, `run_targets`, and `collection_errors`. No execution is silently lost.
2. **Raw Data Preservation (`raw_reviews`)**: Raw JSON response payloads returned from public scraper/API endpoints are preserved untouched in `raw_json` to prevent loss of unparsed metadata for future NLP feature engineering.
3. **Database-Enforced Idempotency & Persistent Deduplication**: Unique constraint `UNIQUE(review_id)` on both `raw_reviews` and `normalized_reviews` ensures that duplicate polling fetches are skipped at the database engine level with zero record corruption.
4. **Relational Integrity & Normalization**: Clean separation between Application Dimensions (`apps`), Run Metadata (`ingestion_runs`), Target Executions (`run_targets`), Raw Ingestion (`raw_reviews`), Normalized Content (`normalized_reviews`), and Error Logs (`collection_errors`).

---

## 2. Entity-Relationship Diagram (ER 图)

```mermaid
erDiagram
    APPS ||--o{ RUN_TARGETS : "targets"
    APPS ||--o{ NORMALIZED_REVIEWS : "has"
    INGESTION_RUNS ||--o{ RUN_TARGETS : "contains"
    INGESTION_RUNS ||--o{ COLLECTION_ERRORS : "logs"
    RUN_TARGETS ||--o{ RAW_REVIEWS : "produces"
    RAW_REVIEWS ||--|| NORMALIZED_REVIEWS : "transforms_to"

    APPS {
        int app_id PK
        string app_name UNIQUE
        string category
        string play_package_id
        string apple_app_id
        datetime created_at
    }

    INGESTION_RUNS {
        int run_id PK
        string status "SUCCESS | EMPTY | PARTIAL | FAILED"
        int total_fetched
        int total_inserted
        int total_skipped
        int total_failed
        datetime started_at
        datetime completed_at
        string triggered_by
    }

    RUN_TARGETS {
        int target_id PK
        int run_id FK
        int app_id FK
        string source "Google Play Store | Apple App Store"
        string status "SUCCESS | EMPTY | FAILED"
        int fetched_count
        int inserted_count
        int skipped_count
        datetime started_at
        datetime completed_at
    }

    RAW_REVIEWS {
        int raw_id PK
        int target_id FK
        string review_id UNIQUE
        text raw_json
        datetime retrieved_at
    }

    NORMALIZED_REVIEWS {
        int review_id_pk PK
        string review_id UNIQUE
        int raw_id FK
        int app_id FK
        string author
        int rating
        string title
        text content
        datetime review_time
        datetime retrieved_at
        string app_version
        string verification_url
    }

    COLLECTION_ERRORS {
        int error_id PK
        int run_id FK
        int target_id FK
        string source
        string app_name
        string status "EMPTY | FAILED"
        text error_details
        datetime logged_at
    }
```

---

## 3. Data Dictionary & Table Definitions (数据字典与表结构规范)

### 3.1 Table: `apps` (Application Dimension Registry)
Stores registered target applications across Google Play Store and Apple App Store.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `app_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Internal surrogate primary key |
| `app_name` | `VARCHAR(100)` | `UNIQUE NOT NULL` | Business application name (e.g. `"Slack"`) |
| `category` | `VARCHAR(100)` | `NOT NULL` | Business classification (e.g. `"Collaboration"`) |
| `play_package_id` | `VARCHAR(255)` | `NULLABLE` | Google Play package identifier (e.g. `"com.Slack"`) |
| `apple_app_id` | `VARCHAR(100)` | `NULLABLE` | Apple App Store numerical ID (e.g. `"618783545"`) |
| `created_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | System registration timestamp |

---

### 3.2 Table: `ingestion_runs` (Pipeline Execution History)
Records high-level pipeline execution metadata for every scheduled pass.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `run_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Pipeline run identifier |
| `status` | `VARCHAR(50)` | `NOT NULL` | Overall pass status (`"SUCCESS"`, `"EMPTY"`, `"PARTIAL"`, `"FAILED"`) |
| `total_fetched` | `INTEGER` | `DEFAULT 0` | Aggregated records fetched from all targets |
| `total_inserted` | `INTEGER` | `DEFAULT 0` | Aggregated new records inserted into database |
| `total_skipped` | `INTEGER` | `DEFAULT 0` | Aggregated duplicate records skipped |
| `total_failed` | `INTEGER` | `DEFAULT 0` | Aggregated target execution failures |
| `started_at` | `DATETIME` | `NOT NULL` | Pipeline execution start timestamp |
| `completed_at` | `DATETIME` | `NULLABLE` | Pipeline execution completion timestamp |
| `triggered_by` | `VARCHAR(100)` | `DEFAULT 'CLI'` | Execution trigger context (`"CLI"`, `"CRON"`, `"TEST"`) |

---

### 3.3 Table: `run_targets` (Granular Target Execution Records)
Tracks individual app-store pair execution statistics within a pipeline pass.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `target_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Target execution identifier |
| `run_id` | `INTEGER` | `FOREIGN KEY (ingestion_runs.run_id)` | Parent pipeline run ID |
| `app_id` | `INTEGER` | `FOREIGN KEY (apps.app_id)` | Target application dimension ID |
| `source` | `VARCHAR(100)` | `NOT NULL` | Data source platform (`"Google Play Store"`, `"Apple App Store"`) |
| `status` | `VARCHAR(50)` | `NOT NULL` | Target execution status (`"SUCCESS"`, `"EMPTY"`, `"FAILED"`) |
| `fetched_count` | `INTEGER` | `DEFAULT 0` | Records fetched in this target run |
| `inserted_count` | `INTEGER` | `DEFAULT 0` | New records inserted in this target run |
| `skipped_count` | `INTEGER` | `DEFAULT 0` | Duplicate records skipped in this target run |
| `started_at` | `DATETIME` | `NOT NULL` | Target execution start time |
| `completed_at` | `DATETIME` | `NULLABLE` | Target execution completion time |

---

### 3.4 Table: `raw_reviews` (Untouched JSON Payload Storage)
Stores raw, unparsed JSON string payloads directly as returned by source scrapers/APIs.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `raw_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Raw payload record identifier |
| `target_id` | `INTEGER` | `FOREIGN KEY (run_targets.target_id)` | Source run target execution ID |
| `review_id` | `VARCHAR(255)` | `UNIQUE NOT NULL` | Source review unique identifier |
| `raw_json` | `TEXT` | `NOT NULL` | Complete raw JSON payload string |
| `retrieved_at` | `DATETIME` | `NOT NULL` | Ingestion fetch timestamp |

---

### 3.5 Table: `normalized_reviews` (Cleaned Standard Review Content)
Stores cleansed, validated, and normalized review records for downstream analytics and sentiment modeling.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `review_id_pk` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Normalized review record primary key |
| `review_id` | `VARCHAR(255)` | `UNIQUE NOT NULL` | Source review unique identifier |
| `raw_id` | `INTEGER` | `FOREIGN KEY (raw_reviews.raw_id)` | Link to raw JSON payload record |
| `app_id` | `INTEGER` | `FOREIGN KEY (apps.app_id)` | Application dimension foreign key |
| `author` | `VARCHAR(255)` | `NOT NULL` | Cleaned review author name |
| `rating` | `INTEGER` | `NOT NULL` | Standardized 1-5 integer rating |
| `title` | `VARCHAR(255)` | `DEFAULT ''` | Review title (empty for Google Play) |
| `content` | `TEXT` | `NOT NULL` | Cleansed review body text |
| `review_time` | `DATETIME` | `NULLABLE` | Genuine review publication timestamp |
| `retrieved_at` | `DATETIME` | `NOT NULL` | Pipeline execution timestamp |
| `app_version` | `VARCHAR(100)` | `DEFAULT ''` | Application version string |
| `verification_url` | `TEXT` | `DEFAULT ''` | Real-world review verification URL |
| `created_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | Database insertion timestamp |

---

### 3.6 Table: `collection_errors` (Audit Log for Non-SUCCESS Execution)
Preserves detailed error messages, stack trace snippets, and empty feed warnings for auditing.

| Column Name | Data Type | Constraints | Description |
| :--- | :--- | :--- | :--- |
| `error_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | Error log identifier |
| `run_id` | `INTEGER` | `FOREIGN KEY (ingestion_runs.run_id)` | Pipeline run ID |
| `target_id` | `INTEGER` | `FOREIGN KEY (run_targets.target_id)` | Specific target execution ID |
| `source` | `VARCHAR(100)` | `NOT NULL` | Data source platform name |
| `app_name` | `VARCHAR(100)` | `NOT NULL` | Target app name |
| `status` | `VARCHAR(50)` | `NOT NULL` | Failure mode (`"EMPTY"`, `"FAILED"`) |
| `error_details` | `TEXT` | `NOT NULL` | Error traceback or empty feed diagnostic message |
| `logged_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | Error logging timestamp |

---

## 4. Indexing & Uniqueness Strategy (索引与唯一性策略)

To guarantee high-throughput query performance and persistent deduplication, the following indexes are declared:

1. `idx_raw_reviews_review_id`: `CREATE UNIQUE INDEX IF NOT EXISTS idx_raw_reviews_review_id ON raw_reviews(review_id);`
2. `idx_normalized_reviews_review_id`: `CREATE UNIQUE INDEX IF NOT EXISTS idx_normalized_reviews_review_id ON normalized_reviews(review_id);`
3. `idx_normalized_reviews_app_id`: `CREATE INDEX IF NOT EXISTS idx_normalized_reviews_app_id ON normalized_reviews(app_id);`
4. `idx_run_targets_run_id`: `CREATE INDEX IF NOT EXISTS idx_run_targets_run_id ON run_targets(run_id);`
5. `idx_collection_errors_run_id`: `CREATE INDEX IF NOT EXISTS idx_collection_errors_run_id ON collection_errors(run_id);`
