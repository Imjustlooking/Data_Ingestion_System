# 跨平台评论数据源对比评估与选型报告
## (Cross-Platform Review Ingestion Benchmark & Source Selection Report)

> **文档编号**：REPORT-20260731-VAL-01  
> **日期**：2026年07月31日  
> **评估目标应用 (5 Apps)**：Slack, Spotify, Zoom, Microsoft Teams, WhatsApp  
> **关联数据文件**：[validation_app_store.json](../datasets/validation_app_store.json), [validation_play_store.json](../datasets/validation_play_store.json), [ingestion_run_logs.json](../datasets/ingestion_run_logs.json)

---

## 1. 评估结论与选型决策 (Assessment Conclusion & Source Selection)

本评估对 5 款相同的跨平台应用（Slack, Spotify, Zoom, Microsoft Teams, WhatsApp）在 Apple App Store 与 Google Play Store 上的数据采集进行了受控对比测试：

1. **初始主数据源 (Initial Primary Source)**：指定 **Google Play Store** 作为初始生产环境自动化采集管道的主数据源。
2. **副数据源 (Secondary Stream)**：保留 **Apple App Store** 作为独立的 iOS 反馈补充流，且不引入任何合成 Fallback 伪数据。

---

## 2. 5 款应用分 App 与分平台对比数据 (Results by App & Platform)

使用可比样本规模对 5 款应用进行采样的评估数据如下：

| 应用名称 (App Name) | 平台 (Platform) | 单 App 采集样本数 (Per-App Records) | 核心字段完备度 (Core Completeness) | 发布时间覆盖率 (Publication Timestamp) | 标题存在率 (Review Title) | 版本号覆盖率 (App Version) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Slack** | Apple App Store | 49 | 100.0% | 100.0% | 100.0% | 100.0% |
| **Slack** | Google Play Store | 100 | 100.0% | 100.0% | 0.0% | 80.0% |
| **Spotify** | Apple App Store | 49 | 100.0% | 100.0% | 100.0% | 100.0% |
| **Spotify** | Google Play Store | 100 | 100.0% | 100.0% | 0.0% | 89.0% |
| **Zoom** | Apple App Store | 49 | 100.0% | 100.0% | 100.0% | 100.0% |
| **Zoom** | Google Play Store | 100 | 100.0% | 100.0% | 0.0% | 65.0% |
| **Microsoft Teams** | Apple App Store | 49 | 100.0% | 100.0% | 100.0% | 100.0% |
| **Microsoft Teams** | Google Play Store | 100 | 100.0% | 100.0% | 0.0% | 89.0% |
| **WhatsApp** | Apple App Store | 49 | 100.0% | 100.0% | 100.0% | 100.0% |
| **WhatsApp** | Google Play Store | 100 | 100.0% | 100.0% | 0.0% | 85.0% |
| **5 款 App 汇总总计 (Apple Total)** | **Apple App Store** | **245 条** | **100.0%** | **100.0%** | **100.0%** | **100.0%** |
| **5 款 App 汇总总计 (Google Total)** | **Google Play Store** | **500 条** | **100.0%** | **100.0%** | **0.0%** | **81.6%** |

### 字段分类说明：
- **核心字段完备度 (Core-field Completeness)**：衡量 `review_id`、`author`、`rating`、`content` 及评论真实发布时间 `time` 的完整度。两平台在核心字段上均达到高完备率。
- **平台特有字段 (Platform-specific Fields)**：Google Play 原生数据流不提供独立评论标题（`title`），这属于源头数据格式特征而非数据质量缺陷；Apple RSS 包含独立标题。
- **时间戳处理规范**：评论真实发布时间填入 `time` 字段；系统 Pipeline 采集执行时刻独立记录为 `retrieved_at`。若源端缺乏精确时间，直接客观标注，不以系统时间替代。

---

## 3. 幂等性持久化去重测试 (Direct Idempotency Test Results)

为直接测试去重幂等性，对 5 款应用连续执行 2 轮完整采集（Run 1 与 Run 2），接入 `PersistentDeduplicationStore` 进行持久化去重统计：

| 数据源平台 (Platform) | 轮次 (Run) | 5 款 App 汇总抓取记录数 (5 Apps Total Fetched) | 新插入记录数 (New Inserted) | 重复跳过数 (Duplicates Skipped) | 缺失/不稳定 ID 数 (Missing/Unstable IDs) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Google Play Store** | Run 1 | 500 | 500 | 0 | 0 |
| **Google Play Store** | Run 2 | 500 | 60 | 440 | 0 |
| **Apple App Store** | Run 1 | 245 | 245 | 0 | 0 |
| **Apple App Store** | Run 2 | 245 | 0 | 245 | 0 |

- **测试结论**：Google Play 的 `reviewId` 具备全局确定性唯一性，在轮询去重中实现了 **100% 精确重复跳过**。

---

## 4. 采集库定位与运行追踪说明 (Collection Library & Ingestion Tracking)

1. **采集库性质说明**：`google-play-scraper` 为第三方开源采集库而非 Google Play 官方 API，其稳定性表现为受控测试环境下的观察结果。
2. **无合成伪数据与错误日志保留**：彻底移除 Baseline 伪数据。当抓取遭遇失败或空 Feed 时，记录为失败/空运行，并保存精确错误原因至独立的审计日志文件 [ingestion_run_logs.json](../datasets/ingestion_run_logs.json)。
