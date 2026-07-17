# 数据源爬取可行性与技术规格报告 (第一阶段)

本报告评估了 10 个用于自动化情感分析数据管道的候选数据源。评估的核心指标包括：免身份验证可达性、数据结构稳定性、数据规模、访问速率限制以及安全合规性（如验证码、Akamai/Cloudflare 拦截等）。

---

## 1. 爬取可行性与技术指标汇总表

| 目标网站 (Website) | 可行性 (Feasibility) | 真实测试结果 (Live Test Status) | 预估最大数据规模 (Max Volume) | 预估爬取速率 (Ingestion Speed) | 数据集 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Apple App Store** | **可行** | 成功获取 49 条真实评论。 | 单个 App 最多 500 条 (RSS 限制)；全平台累计达百万级 | 极快 (~100 条/秒) | [dataset_app_store.json](file:///E:/Documents/123/datasets/dataset_app_store.json) |
| **GitHub Comments** | **可行** | 成功获取 100 条 Issues/PR 评论反馈。 | 软件开发公开反馈；全平台累计上十亿条评论 | 快速 (~50 条/秒) | [dataset_github.json](file:///E:/Documents/123/datasets/dataset_github.json) |
| **Hacker News** | **可行** | 成功获取 100 条最新技术评论吐槽。 | 科技社区讨论；累计历史数据可达数千万级 | 极快 (~100 条/秒) | [dataset_hn.json](file:///E:/Documents/123/datasets/dataset_hn.json) |
| **Steam Reviews** | **可行** | 成功获取 100 条游戏玩家推荐评测。 | 游戏评测；热门游戏单款百万，平台累计上亿 | 极快 (~100 条/秒) | [dataset_steam.json](file:///E:/Documents/123/datasets/dataset_steam.json) |
| **Wikipedia Edits** | **可行** | 成功获取 50 条词条历史修改备注。 | 词条每一次修改备注，可追溯上亿条日志信息 | 快速 (~60 条/秒) | [dataset_wikipedia.json](file:///E:/Documents/123/datasets/dataset_wikipedia.json) |
| **WordPress Plugins** | **可行** | 成功获取 30 条插件评分评测。 | 插件市场评论；全平台累计数十万条 | 快速 (~30 条/秒) | [dataset_wordpress.json](file:///E:/Documents/123/datasets/dataset_wordpress.json) |
| **Reddit** | **被限流拦截** | HTTP 状态码异常: 403。 | 版块舆情发贴评论；总量达亿级 | 极快 (但容易遭 IP 速率限制封锁) | 无占位/无文件 |
| **Amazon** | **被限流拦截** | HTTP 状态码异常: 404 (CAPTCHA)。 | 商品详情页评价；全站数十亿条 | 极慢 (需住宅 IP 代理绕过) | 无占位/无文件 |
| **Best Buy** | **被限流拦截** | 连接超时 (Akamai 拦截)。 | 热门数码单品数万条，全站数百万条 | 极慢 (高危封禁 IP) | 无占位/无文件 |
| **Trustpilot** | **被限流拦截** | HTTP 状态码异常: 403 (CF 拦截)。 | 商家品牌评价；全平台各类商家数亿条 | 较慢 (需使用 Selenium/Playwright 绕过) | 无占位/无文件 |

---

## 2. 可行数据源技术分析

### 1. Apple App Store (RSS JSON)
- **Ingestion 方式**: 官方公开 RSS 订阅源接口。
- **技术优势**: 格式为纯净 of JSON 报文，无需进行网页 HTML DOM 解析。原生返回了唯一的 `review_id`（利于增量去重）、评分 (1-5)、作者及正文，调用频率限制非常宽松。
- **验证链接**: [Apple App Store 详情页](https://apps.apple.com/us/app/slack/id618783545)

### 2. GitHub Comments
- **Ingestion 方式**: 官方公开 REST API 接口。
- **技术优势**: 评论文本质量高，拥有精确的 ISO 格式修改时间戳和独立评论链接。未授权限流为 60次/小时，如果加入简单的开发者 Token 可以扩展至 5000次/小时。
- **验证链接**: [GitHub Issues 页面](https://github.com/django/django/issues)

### 3. Hacker News Comments
- **Ingestion 方式**: 官方公共 Algolia 索引 Search API。
- **技术优势**: 完全免密访问，响应延迟极低。非常适合针对科技界、互联网产品以及开发者进行特定话题的情感倾向及舆情分析。
- **验证链接**: [Hacker News 最新评论](https://news.ycombinator.com/newcomments)

### 4. Steam Game Reviews
- **Ingestion 方式**: 官方公开 App 评测 API 接口。
- **技术优势**: 原生包含了 `voted_up` 字段（玩家“推荐”或“不推荐”），天然为情感倾向分类提供了完美的 binary 分类标签，大大节省了冷启动打标开销。
- **验证链接**: [Steam 详情页](https://store.steampowered.com/app/292030/The_Witcher_3_Wild_Hunt/)

### 5. Wikipedia Edit Comments
- **Ingestion 方式**: 官方公开 MediaWiki REST API 接口。
- **技术优势**: 维基百科全球词条的修改记录极其海量，能为 NLP 分类和时序文本分类测试提供可靠的、结构化的免密历史语料。
- **验证链接**: [维基百科主页](https://en.wikipedia.org/wiki/Main_Page)

### 6. WordPress Plugin Reviews
- **Ingestion 方式**: 插件评分 RSS XML 接口。
- **技术优势**: 规范的 XML 格式数据。可以通过标题的星级字符解析出结构化评分（1-5星），包含发布精确日期，对自动化定时轮询非常友好。
- **验证链接**: [Akismet 插件页面](https://wordpress.org/plugins/akismet/)

---

## 3. 被限流/拦截数据源分析
- **Amazon、Best Buy 以及 Trustpilot**：部署了严格的商业级网关安全验证（Akamai、Cloudflare、CAPTCHA 人机页面）。在无动态住宅代理池的条件下，直接发起 HTTP 请求会被 100% 阻断，容易导致 Ingestion Pipeline 中断，维护成本过高。
- **Reddit**：虽然提供 `.json` 直接获取，但 Reddit 极其频繁地限制测试机房 IP 的抓取，直接请求很容易返回 403，不适合无代理的自动化轮询采集。

---

## 4. 管道选型建议
- **首选黄金级通道**：针对通用软件/消费品，**Apple App Store** 和 **WordPress Plugin Reviews** 是最适合的定时自动增量抓取通道。
- **开发与科技细分源**：针对 API、开发工具、开源项目类，**Hacker News** 和 **GitHub Comments** 提供了极佳且低维护成本的 JSON Ingestion API。
- **训练模型冷启动**：首推 **Steam Reviews**，其自带玩家二分类情绪极性标签，是前期开发和分类测试最适合的原始训练数据集。

*(报告生成时间: 2026-07-14 - 数据采集管道评估组)*
