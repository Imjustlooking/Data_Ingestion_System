# Project Development and Collaboration Rules (AGENTS_EN)

> **Version**: v1.2 (2026-07-18 UTC+8)
> **Applicable Scope**: All code writing, test design, task planning, and refactoring scenarios for this Python data ingestion, analysis, and report generation project.
> **Revision Mechanism**: Any modification to this rule set must follow the in-place update principle, and revision logs must be recorded here.

## Revision History
- **v1.2 (2026-07-18)**: Added requirements verification rules, mandating that the completeness of requirements.txt be reviewed during any code or project reviews.
- **v1.1 (2026-07-17)**: Updated code comment rules to require detailed bilingual comments (Chinese and English) for all new and modified comments and docstrings.
- **v1.0 (2026-07-17)**: Baseline version.

---

## 1. Language & Naming

- **Communication & Documentation**: All chat interactions, explanations, implementation plans, and generated Markdown/DOCX reports must strictly be in **Chinese (Chinese)**.
- **Python Code Style**: Strictly follow the **PEP 8** style guide.
  - **Variables & Functions**: Use snake_case (e.g., `fetch_bestbuy_reviews()`, `all_reviews`, `categorized_data`).
  - **Classes**: Use PascalCase (e.g., `TestScraperFeasibility`, `ReportBuilder`).
  - **Globals & Constants**: Use UPPER_CASE (e.g., `HEADERS`, `SOURCES`).
  - **Filenames**: Use snake_case (e.g., `test_sources.py`).
  - **Type Hints**: Newly written functions or refactored code should include Python type hints where possible (e.g., `def fetch_reviews(source: dict) -> list[dict]:`).

---

## 2. Document Persistence Strategy

When generating `implementation_plan`, `Task` lists, `walkthrough` documents, or various feasibility/analysis reports, **do not** output them only to the chat window; they must be written to physical files:

- **File Versioning & In-place Update**:
  1. Before writing, check if a document on the same topic/content already exists in the target directory.
  2. For modifications or expansions of the same topic, **do not** append suffixes like `_1`, `_2` or generate slice files; you must overwrite and update the **original file directly**.
  3. Retain key historical context in the original file, and supplement it with detailed version numbers and revision records (Changelog).
- **Version Numbering**: All implementation documents and reports must use **`a.b` two-part numeric versioning** (e.g., `v1.0` → `v1.1` → `v2.0`). Letter suffixes (e.g., `v1.0a` / `v1.1m`) are prohibited.

---

## 3. Python Ingestion & Processing Standards

- **Network Request Safety & Prevent Hanging**:
  - **Timeout Setting**: Wherever `requests.get()` or `requests.post()` is used to make a network request, the `timeout` parameter **must** be explicitly set (e.g., `timeout=10`). Infinite waiting is strictly prohibited.
  - **Exception Handling**: Capture network layer exceptions (e.g., `requests.exceptions.RequestException`, `Timeout`, `ConnectionError`) and log user-friendly messages or return failure flags. Uncaught network exceptions are prohibited.
- **Parser Defensive Programming (BeautifulSoup)**:
  - When parsing HTML elements, after locating a node using `soup.select_one()` or `soup.find()`, you **must check if the node is `None`** before calling `.text`, `.strip()`, or accessing attributes, to prevent raising `AttributeError: 'NoneType' object has no attribute 'text'`.
- **Anti-bot Gateway Detection**:
  - For pages with strong anti-bot mechanisms (e.g., Amazon, Best Buy, Reddit), check the response text after a successful request to identify blocking systems (such as Akamai, Cloudflare shields, or CAPTCHA pages).
  - If rate limiting or blocking is triggered, gracefully return empty data or use a fallback/mock data process. Prohibit returning corrupted data formats.
- **Dataset Output Standardization**:
  - Exported dataset JSON files (`dataset_*.json`) must have standardized formats and aligned fields. Standard review datasets must contain the following fields:
    - `product` (product/section name)
    - `category` (category)
    - `website` (source website)
    - `author` (author)
    - `rating` (star rating)
    - `title` (review title)
    - `content` (review body)
    - `time` (review submission time)
    - `verification_url` (authenticity verification URL)
    - `is_fallback` (whether it is fallback/mock data)
- **Word Report Auto-Generation (python-docx)**:
  - **Style Reuse & Encapsulation**: Functions related to setting cell background colors (`set_cell_background`), cell margins (`set_cell_margins`), and multi-level heading formatting must be unified in helper functions. Repeating XML-manipulating code blocks in the report flow is prohibited.
  - **Font & Layout Consistency**: Font and size adjustments must be applied directly on `Run` objects to guarantee correct formatting across various office suites.

---

## 4. Testing & Mocking Standards

- **Offline & CI Safety (Mandatory Mocking)**:
  - When writing or running `test_scraper.py` or other unit tests, making real external network requests is **prohibited**.
  - You **must** use `unittest.mock.patch` or `MagicMock` to intercept and mock all network I/O operations (such as `requests.get` and `requests.post`).
- **Coverage & Path Analysis**:
  - Test cases must cover the success path (Happy Path) and all known failure paths (e.g., non-200 HTTP status codes, server timeouts, anti-bot CAPTCHA block pages, corrupted JSON or XML structures).
  - Unit test functions should be clearly named based on their coverage scenario, such as `test_amazon_reviews_blocked_by_captcha` or `test_app_store_reviews_success_list`.

---

## 5. Data Protection

- Historically archived files, feasibility reports (`data_sources_feasibility_report.md`), and successfully generated local JSON datasets (`dataset_*.json`) **must not be deleted or cleared** without explicit user instruction.

---

## 6. Agent Instructions

1. **Plan First**: Whenever modifying or expanding web scraper pipelines, datasets, tests, or report generation logic, write a text implementation plan (Plan) before modifying any code. Wait for user approval before execution.
2. **Translate Comments (Bilingual Comments)**: When modifying or optimizing code, all newly added or modified code comments and Docstrings must be written as **detailed bilingual comments in both Chinese and English** (simultaneously).
3. **Absolute Paths**: For data read/write operations (e.g., writing `dataset_*.json`, saving `scraped_reviews_report.md` or Word reports), use absolute paths or paths safely joined from the workspace root.
4. **Display Language**: The reasoning chain of thought, dialogue, and task summaries must be in Chinese.
5. **Requirements Verification**: During any code or project review (Review), the agent must check and verify whether requirements.txt is complete and fully lists all project direct dependencies (e.g., requests, beautifulsoup4, google-play-scraper, python-docx, lxml) with exact versions.

---

## 99. Before uploading to GitHub, translate all Chinese comments and rules into English.
