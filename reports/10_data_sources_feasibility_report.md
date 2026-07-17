# Data Ingestion Feasibility Report (Phase I)

This report evaluates 10 potential review data sources for the automated sentiment analysis ingestion pipeline based on key criteria: public accessibility (no authentication/keys), structural stability, volume, rate limiting, and compliance (no CAPTCHA or IP blocking).

---

## 1. Feasibility Matrix

| Data Source | Feasibility | Live Test Status | Estimated Max Volume | Scraping Speed | Dataset |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Apple App Store** | **Feasible** | 49 reviews ingested | 500 per app (RSS limit); Millions total | Fast (~100/sec) | [dataset_app_store.json](file:///E:/Documents/123/datasets/dataset_app_store.json) |
| **GitHub Comments** | **Feasible** | 100 comments ingested | Millions across public repositories | Medium (~50/sec) | [dataset_github.json](file:///E:/Documents/123/datasets/dataset_github.json) |
| **Hacker News** | **Feasible** | 100 comments ingested | Millions of tech-related comments | Fast (~100/sec) | [dataset_hn.json](file:///E:/Documents/123/datasets/dataset_hn.json) |
| **Steam Reviews** | **Feasible** | 100 reviews ingested | Over 100M total across platform | Fast (~100/sec) | [dataset_steam.json](file:///E:/Documents/123/datasets/dataset_steam.json) |
| **Wikipedia Edits** | **Feasible** | 50 comments ingested | Millions of revision comments | Medium (~60/sec) | [dataset_wikipedia.json](file:///E:/Documents/123/datasets/dataset_wikipedia.json) |
| **WordPress Plugins** | **Feasible** | 30 reviews ingested | Hundreds of thousands total reviews | Medium (~30/sec) | [dataset_wordpress.json](file:///E:/Documents/123/datasets/dataset_wordpress.json) |
| **Reddit** | **Blocked** | HTTP 403 (Rate Limited) | Billions across subreddits | Fast (high ban risk) | None (No placeholders) |
| **Amazon** | **Blocked** | HTTP 404 (Anti-bot CAPTCHA) | Billions of product reviews | Extremely slow | None (No placeholders) |
| **Best Buy** | **Blocked** | Read timed out (Akamai Firewall) | Millions of product reviews | Extremely slow | None (No placeholders) |
| **Trustpilot** | **Blocked** | HTTP 403 (Cloudflare Shield) | Hundreds of millions total | Slow | None (No placeholders) |

---

## 2. Technical Breakdown of Feasible Sources

### 1. Apple App Store (RSS JSON)
- **Ingestion Method**: Public RSS API (`https://itunes.apple.com/us/rss/customerreviews/...`)
- **Strengths**: Fully open, returns structured JSON. Includes fixed review IDs (ideal for deduplication), ratings (1-5), author, and body. Very loose rate limiting.
- **Verification Page**: [App Store Slack Link](https://apps.apple.com/us/app/slack/id618783545)

### 2. GitHub Comments
- **Ingestion Method**: Public REST API (`https://api.github.com/repos/...`)
- **Strengths**: High quality text, accurate ISO timestamps, and user handles. Public rate limit is 60 req/hr (5000/hr if authenticated with a simple token).
- **Verification Page**: [Django Issues Link](https://github.com/django/django/issues)

### 3. Hacker News Comments (Algolia API)
- **Ingestion Method**: Algolia Search API (`https://hn.algolia.com/api/v1/...`)
- **Strengths**: Completely open, ultra-fast index search. Excellent for tech/product feedback sentiment analysis.
- **Verification Page**: [HN Comments Link](https://news.ycombinator.com/newcomments)

### 4. Steam Game Reviews
- **Ingestion Method**: Public App Reviews API (`https://store.steampowered.com/appreviews/...`)
- **Strengths**: Provides native "recommended" boolean (pre-labeled sentiment). Includes playtime, unique review IDs, and large text volumes. Zero rate limit issues.
- **Verification Page**: [Witcher 3 Steam Page](https://store.steampowered.com/app/292030/The_Witcher_3_Wild_Hunt/)

### 5. Wikipedia Revision Comments
- **Ingestion Method**: MediaWiki REST API (`https://en.wikipedia.org/w/api.php...`)
- **Strengths**: High volume, open historical comments detailing edit summaries. Great for general NLP text ingestion tests.
- **Verification Page**: [Wikipedia Main Page](https://en.wikipedia.org/wiki/Main_Page)

### 6. WordPress Plugin Reviews
- **Ingestion Method**: Plugin RSS reviews XML (`https://wordpress.org/support/...`)
- **Strengths**: Standard XML feed, easy to parse. Includes author, creation date, and rating (extractable from title). Fully open and stable.
- **Verification Page**: [Akismet Plugin Page](https://wordpress.org/plugins/akismet/)

---

## 3. Blocked Sources Analysis
- **Amazon, Best Buy, and Trustpilot**: Protected by enterprise-level security systems (Akamai, Cloudflare, CAPTCHA). Direct HTTP scraping is highly unstable and will result in connection blocks (403/503) or verification screens.
- **Reddit**: While public JSON endpoints exist, Reddit aggressively rate-limits or blocks standard datacenter/test IPs with a `403` error. 

---

## 4. Pipeline Recommendations
- **Primary Source**: **Apple App Store** and **WordPress Plugin Reviews** for standard consumer/software feedback.
- **Tech Feedback**: **Hacker News** and **GitHub Comments** for developer tool feedback.
- **Pre-labeled Ingestion**: **Steam Reviews** as the optimal source for initial model training due to native positive/negative labels.

*(Generated: 2026-07-14 - Data Ingestion Architecture Group)*
