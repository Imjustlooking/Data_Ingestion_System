# Phase 2 Database Architecture & Schema Specification
## (第二阶段关系型数据库架构与 Schema 设计规范)

> **Document ID**: SPEC-20260809-DB-01  
> **版本 (Version)**: v1.2 (2026-09-01)  
> **Target Database Engine**: SQLite (3.x) / PostgreSQL Compatible  
> **Associated Target Data**: `datasets/data_ingestion.db`  

---

## 修订记录 (Changelog)

- **v1.2 (2026-09-01)**:
  1. **Target 作用域规范唯一性升级 (Target-Scoped Canonical Uniqueness)**：将规范唯一约束由 `(source, review_id)` 进一步收敛升级为 `UNIQUE(app_id, source, review_id)`，确保不同应用（`apps.app_id`）之间即便出现相同 `review_id` 也能在规范层完全隔离，互不冲突。
  2. **已有评论内容/元数据变更处理策略 (Review Modification In-Place Update Strategy)**：
     - **未变更重复 (Unchanged Duplicate)**：`raw_reviews` 记录观测流水，`normalized_reviews` 跳过写入并计入 `skipped_count`。
     - **发生变更的已有评论 (Changed Review)**：`raw_reviews` 100% 保留新观测 payload；`normalized_reviews` 执行原地更新（In-place Update），刷新 `rating`, `content`, `title`, `app_version` 等最新字段，更新 `raw_id` 指向最新观测，并打上 `updated_at` 变更审计时间戳，计入 `updated_count`。
  3. **扩展 5 维对账数学等式 (5-Dimensional Reconciliation Equation)**：升级对账等式为 $\text{Total Fetched} = \text{Inserted} + \text{Updated} + \text{Skipped} + \text{Failed}$，并在调度表 (`ingestion_runs.total_updated`) 与目标表 (`run_targets.updated_count`) 中持久化跟踪。
- **v1.1 (2026-08-19)**: 
  1. **规范复合唯一性规则重构**：在 `normalized_reviews` 表中显式引入 `source` 维度，建立复合唯一性约束，解决跨平台 ID 空间重叠与碰撞问题。
  2. **明确 Raw 数据血缘与多轮观测历史**：将 `raw_reviews` 定位为跨运行周期的完整源数据观测流水（Full Observation History Across Runs），移除表级 `review_id UNIQUE` 约束；将幂等去重屏障严格收敛于规范化业务层。
- **v1.0 (2026-08-09)**: 基线版本，定义 6 表正规化关系型架构与初步 Schema。

---

## 1. System Overview & Design Principles (系统概述与设计原则)

Phase 2 数据采集与质量基础设施将 Sciencia AI 的数据管道从静态 JSON 文件迁移至 **6 表正规化关系型数据库架构** (`data_ingestion.db`)。

### 核心工程原则 (Core Engineering Principles):
1. **全调度生命周期可见性 (Full Execution History Visibility)**：每一次管道运行（无论是 `SUCCESS`、`EMPTY`、`PARTIAL` 还是 `FAILED` 状态）均被完整记录在 `ingestion_runs`、`run_targets` 和 `collection_errors` 表中，杜绝无日志的静默失败。
2. **多轮观测原始数据血缘保留 (Raw Data Preservation & Observation Lineage)**：`raw_reviews` 完整保留每次采集观测到的未经修改的源端原始 JSON 字符串（`raw_json`），支持多轮运行观测留痕，为下游 NLP 特征工程与历史审计提供 100% 未失真的源数据。
3. **Target 作用域规范唯一性 (Target-Scoped Canonical Uniqueness)**：在规范化表 `normalized_reviews` 上声明 `UNIQUE(app_id, source, review_id)` 复合约束，保证跨应用、跨数据源平台的多维度唯一隔离与幂等保障。
4. **动态变更感知与权威视图更新 (Modification-Aware In-Place Update)**：支持识别用户后续编辑评论的内容或星级变更，规范表维护最新权威快照（含 `updated_at` 时间戳与最新 `raw_id` 观测指针），调度层精确记录 `updated_count` 并实现 5 维严格对账。

---

## 2. Entity-Relationship Diagram (ER 图)

```mermaid
erDiagram
    APPS ||--o{ RUN_TARGETS : "targets"
    APPS ||--o{ NORMALIZED_REVIEWS : "has"
    INGESTION_RUNS ||--o{ RUN_TARGETS : "contains"
    INGESTION_RUNS ||--o{ COLLECTION_ERRORS : "logs"
    RUN_TARGETS ||--o{ RAW_REVIEWS : "produces"
    RAW_REVIEWS ||--o{ NORMALIZED_REVIEWS : "transforms_to"

    APPS {
        int app_id PK
        string app_name UK
        string category
        string play_package_id
        string apple_app_id
        datetime created_at
    }

    INGESTION_RUNS {
        int run_id PK
        string status "Status enum"
        int total_fetched
        int total_inserted
        int total_updated "Modified reviews count"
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
        string source "Platform name"
        string status "Execution status"
        int fetched_count
        int inserted_count
        int updated_count "Modified reviews count"
        int skipped_count
        datetime started_at
        datetime completed_at
    }

    RAW_REVIEWS {
        int raw_id PK
        int target_id FK
        string review_id "Source Review ID"
        text raw_json "Raw JSON string"
        datetime retrieved_at
    }

    NORMALIZED_REVIEWS {
        int review_id_pk PK
        int app_id FK "Target UK Part 1"
        string source "Target UK Part 2"
        string review_id "Target UK Part 3"
        int raw_id FK "Latest observation pointer"
        string author
        int rating
        string title
        text content
        datetime review_time
        datetime retrieved_at
        string app_version
        string verification_url
        datetime updated_at "In-place update timestamp"
        datetime created_at
    }

    COLLECTION_ERRORS {
        int error_id PK
        int run_id FK
        int target_id FK
        string source
        string app_name
        string status "Error status"
        text error_details
        datetime logged_at
    }
```

---

## 3. Data Dictionary & Table Definitions (数据字典与表结构规范)

### 3.1 Table: `apps` (Application Dimension Registry)
登记跨平台目标应用基础维度信息。

| 字段名 (Column) | 数据类型 (Type) | 约束 (Constraints) | 业务描述 (Description) |
| :--- | :--- | :--- | :--- |
| `app_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | 应用内部代理主键 |
| `app_name` | `VARCHAR(100)` | `UNIQUE NOT NULL` | 业务应用标准名称 (如 `"Slack"`) |
| `category` | `VARCHAR(100)` | `NOT NULL` | 应用所属行业分类 (如 `"Collaboration"`) |
| `play_package_id` | `VARCHAR(255)` | `NULLABLE` | Google Play 应用包名 (如 `"com.Slack"`) |
| `apple_app_id` | `VARCHAR(100)` | `NULLABLE` | Apple App Store 数字 ID (如 `"618783545"`) |
| `created_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | 维度登记时间戳 |

---

### 3.2 Table: `ingestion_runs` (Pipeline Execution History)
记录管道全局调度运行历史元数据与 5 维对账指标。

| 字段名 (Column) | 数据类型 (Type) | 约束 (Constraints) | 业务描述 (Description) |
| :--- | :--- | :--- | :--- |
| `run_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | 调度批次唯一标识 |
| `status` | `VARCHAR(50)` | `NOT NULL` | 调度最终状态 (`"SUCCESS"`, `"EMPTY"`, `"PARTIAL"`, `"FAILED"`) |
| `total_fetched` | `INTEGER` | `DEFAULT 0` | 本次调度从各目标抓取的评论总条数 |
| `total_inserted` | `INTEGER` | `DEFAULT 0` | 本次调度成功写入规范表的新记录数 |
| `total_updated` | `INTEGER` | `DEFAULT 0` | 本次调度检测到变更并原地更新的记录数 |
| `total_skipped` | `INTEGER` | `DEFAULT 0` | 本次调度识别并跳过的无变更重复记录数 |
| `total_failed` | `INTEGER` | `DEFAULT 0` | 本次调度执行失败的目标个数 |
| `started_at` | `DATETIME` | `NOT NULL` | 调度启动时间戳 |
| `completed_at` | `DATETIME` | `NULLABLE` | 调度完成时间戳 |
| `triggered_by` | `VARCHAR(100)` | `DEFAULT 'CLI'` | 触发上下文 (`"CLI"`, `"CRON"`, `"TEST"`) |

---

### 3.3 Table: `run_targets` (Granular Target Execution Records)
记录单次调度中各“应用-数据源”执行对的详细统计与执行状态。

| 字段名 (Column) | 数据类型 (Type) | 约束 (Constraints) | 业务描述 (Description) |
| :--- | :--- | :--- | :--- |
| `target_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | 目标执行记录主键 |
| `run_id` | `INTEGER` | `FOREIGN KEY (ingestion_runs.run_id)` | 所属全局调度批次 ID |
| `app_id` | `INTEGER` | `FOREIGN KEY (apps.app_id)` | 目标应用维度 ID |
| `source` | `VARCHAR(100)` | `NOT NULL` | 采集数据源平台 (`"Google Play Store"`, `"Apple App Store"`) |
| `status` | `VARCHAR(50)` | `NOT NULL` | 目标执行状态 (`"SUCCESS"`, `"EMPTY"`, `"FAILED"`) |
| `fetched_count` | `INTEGER` | `DEFAULT 0` | 该目标本次抓取记录数 |
| `inserted_count` | `INTEGER` | `DEFAULT 0` | 该目标本次新入库记录数 |
| `updated_count` | `INTEGER` | `DEFAULT 0` | 该目标本次变更更新记录数 |
| `skipped_count` | `INTEGER` | `DEFAULT 0` | 该目标本次跳过重复记录数 |
| `started_at` | `DATETIME` | `NOT NULL` | 目标采集开始时间 |
| `completed_at` | `DATETIME` | `NULLABLE` | 目标采集结束时间 |

---

### 3.4 Table: `raw_reviews` (Untouched JSON Payload Storage & Lineage)
存储每次运行采集到的源端原始 JSON 字符串流水。**保留跨运行周期的完整观测历史**。

| 字段名 (Column) | 数据类型 (Type) | 约束 (Constraints) | 业务描述 (Description) |
| :--- | :--- | :--- | :--- |
| `raw_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | 原始观测流水主键 |
| `target_id` | `INTEGER` | `FOREIGN KEY (run_targets.target_id)` | 所属目标级采集执行 ID |
| `review_id` | `VARCHAR(255)` | `NOT NULL` | 源平台评论唯一标识字符串（非表级唯一，保留多轮观测历史） |
| `raw_json` | `TEXT` | `NOT NULL` | 100% 原始未失真的 JSON Payload 文本 |
| `retrieved_at` | `DATETIME` | `NOT NULL` | 观测采集时间戳 |

---

### 3.5 Table: `normalized_reviews` (Cleaned Standard Review Content)
存储经过清洗、校验、格式化后的规范评论记录，供下游情感分析与建模使用。**基于 `(app_id, source, review_id)` 保证 Target 作用域规范唯一**。

| 字段名 (Column) | 数据类型 (Type) | 约束 (Constraints) | 业务描述 (Description) |
| :--- | :--- | :--- | :--- |
| `review_id_pk` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | 规范评论代理主键 |
| `app_id` | `INTEGER` | `FOREIGN KEY (apps.app_id)` | 关联的应用维度外键，参与复合唯一约束 |
| `source` | `VARCHAR(100)` | `NOT NULL` | 来源平台 (`"Google Play Store"`, `"Apple App Store"`)，参与复合唯一约束 |
| `review_id` | `VARCHAR(255)` | `NOT NULL` | 源平台评论标识符，参与复合唯一约束 |
| `raw_id` | `INTEGER` | `FOREIGN KEY (raw_reviews.raw_id)` | 指向最新观测到的原始 Payload 记录外键 |
| `author` | `VARCHAR(255)` | `NOT NULL` | 清洗后的评论作者名称 |
| `rating` | `INTEGER` | `NOT NULL` | 规范化的 1-5 整数星级评分 |
| `title` | `VARCHAR(255)` | `DEFAULT ''` | 评论标题 (Google Play 默认为空字符串) |
| `content` | `TEXT` | `NOT NULL` | 清洗后的评论正文文本 |
| `review_time` | `DATETIME` | `NULLABLE` | 真实的评论公开发布时间 |
| `retrieved_at` | `DATETIME` | `NOT NULL` | 首次入库采集时间戳 |
| `app_version` | `VARCHAR(100)` | `DEFAULT ''` | 评论提交时的应用版本号 |
| `verification_url` | `TEXT` | `DEFAULT ''` | 评论真实性核查与来源页面 URL |
| `updated_at` | `DATETIME` | `NULLABLE` | 评论内容/评分发生变更时的最后更新时间戳 |
| `created_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | 数据库初始入库记录时间 |

> **Target 作用域规范唯一性约束**: `CONSTRAINT uq_app_source_review UNIQUE (app_id, source, review_id)`

---

### 3.6 Table: `collection_errors` (Audit Log for Non-SUCCESS Execution)
存储抓取失败、网络超时或空结果的异常诊断记录。

| 字段名 (Column) | 数据类型 (Type) | 约束 (Constraints) | 业务描述 (Description) |
| :--- | :--- | :--- | :--- |
| `error_id` | `INTEGER` | `PRIMARY KEY AUTOINCREMENT` | 异常日志主键 |
| `run_id` | `INTEGER` | `FOREIGN KEY (ingestion_runs.run_id)` | 关联的调度批次 ID |
| `target_id` | `INTEGER` | `FOREIGN KEY (run_targets.target_id)` | 关联的目标执行 ID |
| `source` | `VARCHAR(100)` | `NOT NULL` | 数据源平台名称 |
| `app_name` | `VARCHAR(100)` | `NOT NULL` | 目标应用名称 |
| `status` | `VARCHAR(50)` | `NOT NULL` | 异常类型 (`"EMPTY"`, `"FAILED"`) |
| `error_details` | `TEXT` | `NOT NULL` | 详细异常堆栈或诊断消息 |
| `logged_at` | `DATETIME` | `DEFAULT CURRENT_TIMESTAMP` | 异常记录时间戳 |

---

## 4. Indexing & Uniqueness Strategy (索引与唯一性策略)

```sql
-- 1. 规范化评论表的 Target 粒度复合唯一索引 (保证跨 App 独立、跨平台独立且同目标唯一)
CREATE UNIQUE INDEX IF NOT EXISTS idx_normalized_reviews_app_source_rev_id 
ON normalized_reviews(app_id, source, review_id);

-- 2. 原始观测流水表的高效检索索引 (非唯一索引，支持多轮观测回溯)
CREATE INDEX IF NOT EXISTS idx_raw_reviews_review_id 
ON raw_reviews(review_id);

CREATE INDEX IF NOT EXISTS idx_raw_reviews_target_id 
ON raw_reviews(target_id);

-- 3. 应用外键检索与调度查询索引
CREATE INDEX IF NOT EXISTS idx_normalized_reviews_app_id 
ON normalized_reviews(app_id);

CREATE INDEX IF NOT EXISTS idx_run_targets_run_id 
ON run_targets(run_id);

CREATE INDEX IF NOT EXISTS idx_collection_errors_run_id 
ON collection_errors(run_id);
```

---

## 5. 数据血缘、变更处理与设计权衡 (Lineage & Review Modification Trade-offs)

针对重复采集与评论动态变更的处理，本架构做出了如下明确设计权衡：

1. **原始数据层 (`raw_reviews`) —— 100% 保留多轮观测流水**：
   - 目标：确保数据采集的完全可追溯性与血缘审计（Lineage & Auditability）。
   - 行为：每次运行（`target_id`）抓取到的 raw JSON 均完整落盘并记录 `retrieved_at`。无论是未变更的重复观测，还是用户编辑后的新版本，均完整保留不可变快照。
2. **规范业务层 (`normalized_reviews`) —— 权威最新快照与原地变更更新**：
   - 目标：为下游情感模型、统计分析提供唯一权威且最新的高质量规范数据视图（Single Source of Truth），避免引入版本冗余膨胀。
   - 行为：
     - **未变更重复**：若 `(rating, content, title, app_version, author)` 完全无变化，直接跳过规范写入，计入 `skipped_count`。
     - **发生变更**：原地更新规范字段，将 `raw_id` 外键更新为最新观测的 raw payload ID，并刷新 `updated_at` 时间戳，计入 `updated_count`。
3. **严格 5 维对账平衡等式**：
   在所有 App 粒度与全局 Run 粒度上，严格满足数学对账关系：
   $$\text{Total Fetched} = \text{Inserted} + \text{Updated} + \text{Skipped} + \text{Failed}$$
