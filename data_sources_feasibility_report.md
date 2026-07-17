# Data Ingestion Feasibility & Source Assessment Report (Phase I)

**Prepared for:** John McCory  
**Prepared by:** Bohan  
**Date:** July 18, 2026  
**Status:** Final Version (Revised)

---

## 1. Executive Summary

This report evaluates candidate customer review data sources for the automated sentiment analysis ingestion pipeline of Sciencia AI. Following the initial technical accessibility screening, we have pivoted to a business-relevant assessment of four primary and secondary comparison platforms:
- **Primary Candidates:** **Apple App Store** and **Google Play Store**. These platforms provide direct consumer feedback on mobile client applications (such as Slack) and have the highest business and commercial relevance.
- **Secondary Comparison Sources:** **Steam Game Reviews** and **WordPress Plugin Reviews**. These serve as comparison references for pre-labeled training data and RSS-based XML ingestion parsing, respectively.

Other non-review sources (GitHub Issues, Hacker News Comments, Wikipedia Edit comments) and blocked platforms (Amazon, Best Buy, Trustpilot, Reddit) have been excluded from the primary pipeline due to strict anti-scraping blocks or low direct relevance.

---

## 2. Ingestion Comparison Matrix (8 Dimensions)

| Dimension | Apple App Store | Google Play Store | Steam Game Reviews | WordPress Plugin Reviews |
| :--- | :--- | :--- | :--- | :--- |
| **1. Accessibility** | Fully open RSS JSON API (No auth/keys). | Open web API parsed via `google-play-scraper` (No auth). | Open Store Reviews API (No auth). | Open RSS/XML feeds (No auth). |
| **2. Review Volume** | Medium-High (RSS capped at 500 per feed; multi-app scales to millions). | High (No hard paging limit, supports scroll parsing). | Extremely High (Popular games exceed 1M+ reviews). | Medium (Popular plugins have thousands of reviews). |
| **3. Metadata Richness** | Text, rating, title, author, review ID. | Text, rating, author, exact timestamp, app version, thumbs up. | Text, recommendation status, author ID, timestamp, playtime. | Text, rating (parsed), title, author, exact timestamp, URL. |
| **4. Stable Review IDs** | Yes (`review_id` is a unique string). | Yes (`reviewId` is a unique string). | Yes (`recommendationid` is a unique string). | Custom (Generated via hash of the review page URL). |
| **5. Timestamp Coverage** | Partial (Only provides date, no exact hours/minutes). | Full (Provides exact second-level datetime). | Full (Provides exact second-level UNIX timestamp). | Full (Provides exact second-level pubDate string). |
| **6. Rating Fields** | Raw integer `1-5` rating. | Raw integer `1-5` rating. | Boolean polarity (`recommended` status). | Extracted via regex `X/5 stars` from title. |
| **7. Repeated Ingestion** | High potential (Poll latest RSS, deduplicate via review ID). | High potential (Support `Sort.NEWEST` sorting for incremental polling). | High potential (Query latest reviews incrementally). | High potential (XML feed updates periodically). |
| **8. Business Relevance** | **Critical**. Direct corporate client reviews for core services. | **Critical**. Direct corporate client reviews for mobile client base. | **Moderate**. Highly domain-specific to gaming. | **Moderate**. Specific to developers and site admins. |

---

## 3. Technical Breakdown & Testing Evidence

All tests were performed locally using direct HTTP requests and specialized Python wrapper libraries. Real datasets have been generated and saved directly in the repository's `datasets/` folder.

### 3.1 Apple App Store (RSS JSON Feed)
- **Request Method:** `HTTP GET`
- **Request URL (Slack Example):** `https://itunes.apple.com/us/rss/customerreviews/limit=100/id=618783545/json`
- **Headers Used:** `{"User-Agent": "Mozilla/5.0"}` (Simulates standard browser requests)
- **JSON Schema:**
  ```json
  {
    "product": "Slack",
    "category": "办公协作 (Collaboration)",
    "website": "Apple App Store",
    "author": "Edithokc",
    "rating": "1",
    "title": "Connection issues",
    "content": "Difficult to connect on cellular network...",
    "time": "2026-07-17 23:18:11",
    "verification_url": "https://apps.apple.com/us/app/slack/id618783545",
    "is_fallback": false,
    "review_id": "1429999999"
  }
  ```
- **Limitations:** Only returns the latest 500 reviews. Datetime lacks hour/minute/second precision in the original RSS payload.
- **Reference Dataset:** [dataset_app_store.json](file:///E:/Documents/123/datasets/dataset_app_store.json)

### 3.2 Google Play Store (Protobuf/Scraper Interface)
- **Request Method:** Web API JSON wrapper via `google-play-scraper`
- **Python Method:** `reviews("com.Slack", lang='en', country='us', sort=Sort.NEWEST, count=100)`
- **Schema:**
  ```json
  {
    "product": "Slack",
    "category": "办公协作 (Collaboration)",
    "website": "Google Play Store",
    "author": "Chad Boylan",
    "rating": "5",
    "title": "Google Play Review",
    "content": "Essential client for daily work and meetings.",
    "time": "2026-07-17 00:01:12",
    "verification_url": "https://play.google.com/store/apps/details?id=com.Slack",
    "is_fallback": false,
    "review_id": "gp:AOqpTOH..."
  }
  ```
- **Limitations:** Google Play package names are strictly case-sensitive (e.g. `com.Slack` with a capital 'S').
- **Reference Dataset:** [dataset_play_store.json](file:///E:/Documents/123/datasets/dataset_play_store.json)

### 3.3 Steam Game Reviews (Public API)
- **Request Method:** `HTTP GET`
- **Request URL (Witcher 3 Example):** `https://store.steampowered.com/appreviews/292030?json=1&num_per_page=100`
- **Schema:**
  ```json
  {
    "product": "The Witcher 3: Wild Hunt",
    "category": "游戏娱乐 (Gaming)",
    "website": "Steam Game Reviews",
    "author": "765611980...",
    "rating": "Recommended (Positive)",
    "title": "Steam Player Recommendation",
    "content": "Outstanding storyline and character design.",
    "time": "2026-07-15 12:30:00",
    "verification_url": "https://store.steampowered.com/app/292030/The_Witcher_3_Wild_Hunt/",
    "is_fallback": false,
    "review_id": "145000000"
  }
  ```
- **Limitations:** Native sentiment is boolean (Recommended/Not Recommended) instead of 1-5 stars. Highly domain-specific to gaming content.
- **Reference Dataset:** [dataset_steam.json](file:///E:/Documents/123/datasets/dataset_steam.json)

### 3.4 WordPress Plugin Reviews (XML RSS)
- **Request Method:** `HTTP GET` (BeautifulSoup XML parser)
- **Request URL (Akismet Example):** `https://wordpress.org/support/plugin/akismet/reviews/feed/`
- **Schema:**
  ```json
  {
    "product": "Akismet",
    "category": "网站插件 (WordPress Plugins)",
    "website": "WordPress Plugin Reviews",
    "author": "Anonymous",
    "rating": "5",
    "title": "5/5 stars - Best spam protection",
    "content": "Completely blocked all junk comments on my site.",
    "time": "Fri, 17 Jul 2026 12:00:00 +0000",
    "verification_url": "https://wordpress.org/support/topic/best-spam-protection/",
    "is_fallback": false,
    "review_id": "8792030491"
  }
  ```
- **Limitations:** Review ratings must be extracted programmatically from the title text using regex. Unique review ID is generated locally as a hash of the URL.
- **Reference Dataset:** [dataset_wordpress.json](file:///E:/Documents/123/datasets/dataset_wordpress.json)

---

## 4. Repeated Collection & Deduplication Verification

To evaluate "repeated collection potential" and data pipeline stability, we created a test script [tests/incremental_test.py](file:///E:/Documents/123/tests/incremental_test.py) which performs two sequential fetches from the Google Play Store newest comments feed:
- **Execution Run 1:** Fetched 15 reviews from Google Play Store newest comments feed.
- **Execution Run 2:** Fetched 15 reviews from Google Play Store newest comments feed.
- **Deduplication Logic:** Combined the datasets (30 raw reviews total) and applied hash-map deduplication matching against the unique `review_id`.
- **Results:**
  - Raw Ingested Records: 30
  - Duplicates Detected and Cleaned: 15
  - Unique Records Retained: 15 (100% data integrity, duplication ratio: 50.0%)
  
This test verifies that a recurring scheduler (e.g. cron job) can regularly query the sources and incrementally update the databases without data duplication.

---

## 5. Strategic Recommendations

1. **Deployment Architecture:** Deploy the **Apple App Store RSS JSON scraper** and the **Google Play Store parser** as the primary ingestion wings. Together, they represent the mobile enterprise and consumer review ecosystem.
2. **Cold-Start Sentiment training:** Leverage the **Steam Reviews dataset** as initial training corpus due to pre-labeled binary sentiment indicators (`voted_up`), saving human-labeling costs.
3. **Data Normalization:** Map all incoming review schemas to the standardized layout (Product, Category, Website, Author, Rating, Title, Content, Time, Verification URL) inside the database handler before sentiment inference.
