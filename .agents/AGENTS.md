# 项目开发与协作规范 (Project Context Rules)

> **版本**：v1.3（2026-07-31 UTC+8）
> **适用范围**：本 Python 数据采集、分析与报表导出工程的所有代码编写、测试设计、任务规划和重构场景。
> **修订机制**：任何对规范文件的修改需遵循就地更新原则，在此记录修订日志。

## 修订记录
- **v1.3 (2026-07-31)**：新增 Git 提交确认规范，规定每次对 GitHub 执行 commit 或 push 前，必须向用户展示改动摘要并显式获得确认。
- **v1.2 (2026-07-18)**：新增项目依赖要求，规定每次进行代码及项目审查 (Review) 时均须同步审查 requirements.txt 的完备性。
- **v1.1 (2026-07-17)**：更新代码注释规范，要求所有新增和改动的注释与 Docstring 均采用详细的中英文双语注释。
- **v1.0 (2026-07-17)**：基线版本。

## 1. 语言与命名规范 (Language & Naming)

- **沟通与文档语言**：所有的对话、解释、实现计划（Plan）及生成的 Markdown/DOCX 报告文件必须严格使用 **中文 (Chinese)**。
- **Python 代码风格**：严格遵循 **PEP 8** 风格指南。
  - **变量与函数名**：采用小写下划线命名法（Snake Case），例如 `fetch_bestbuy_reviews()`、`all_reviews`、`categorized_data`。
  - **类名**：采用大驼峰命名法（Pascal Case），例如 `TestScraperFeasibility`、`ReportBuilder`。
  - **全局变量与常量**：采用大写下划线命名法（UPPER_CASE），例如 `HEADERS`、`SOURCES`。
  - **文件名**：采用小写下划线命名法（Snake Case），例如 `test_sources.py`。
  - **类型注解**：新编写的函数或重构的代码应当尽可能包含 Python 类型注解（Type Hints），如 `def fetch_reviews(source: dict) -> list[dict]:`。

---

## 2. 文档生成与持久化策略 (Document Persistence Strategy)

当生成 `implementation_plan` (实施计划)、`Task` (任务列表)、`walkthrough` (演练) 或各类可行性/数据分析报告时，**禁止**只在聊天窗口输出，必须执行物理文件写入：

- **文件版本控制与就地更新 (In-place Update)**：
  1. 在写入前，先检查目标目录下是否已存在针对同一主题/内容的文档。
  2. 对于同一主题的修改或内容扩充，**禁止**追加 `_1`, `_2` 后缀或生成切片文件，必须直接在**原文件上覆盖修改**。
  3. 修改时应在原文件中保留核心历史脉络，并补充详细的版本号及修订记录（Changelog）。
- **版本号规范**：所有实施文档和报告内容版本号采用 **`a.b` 两段式数字递增**（如 `v1.0` → `v1.1` → `v2.0`），禁止使用字母后缀（如 `v1.0a` / `v1.1m`）。

---

## 3. Python 爬虫与数据处理开发标准 (Python & Ingestion Standards)

- **网络请求安全性与防挂死**：
  - **超时设置**：所有使用 `requests.get()` 或 `requests.post()` 发起网络请求的地方，**必须**显式设置 `timeout` 参数（例如 `timeout=10`），严禁无限期等待。
  - **异常捕获**：必须捕获网络层的异常（如 `requests.exceptions.RequestException`、`Timeout`、`ConnectionError`），并记录友好错误日志或返回失败标志，禁止抛出未捕获的网络层异常。
- **解析器防错防御 (BeautifulSoup)**：
  - 在解析 HTML 元素时，使用 `soup.select_one()` 或 `soup.find()` 定位节点后，**必须先判断节点是否为 `None`**，再调用 `.text`、`.strip()` 或读取属性，防止引发 `AttributeError: 'NoneType' object has no attribute 'text'`。
- **反爬虫网关检测**：
  - 针对带有强反爬机制的页面（如亚马逊、Best Buy、Reddit 等），必须在响应成功后分析页面文本以识别防护墙阻断（如 Akamai、Cloudflare 盾、机器人验证码 CAPTCHA 页面）。
  - 若触发限流或阻断，应当优雅返回空数据或定义明确的 fallback/模拟数据流程，禁止直接返回损坏的数据格式。
- **数据输出格式标准化**：
  - 导出的数据集 JSON 文件（`dataset_*.json`）必须确保格式规范，字段对齐。标准的评论数据集应包含以下字段：
    - `product` (产品/板块名)
    - `category` (类别)
    - `website` (来源网站)
    - `author` (作者)
    - `rating` (星级评分)
    - `title` (评论标题)
    - `content` (评论正文)
    - `time` (评论提交时间)
    - `verification_url` (真实性核实 URL)
    - `is_fallback` (是否为模拟备份数据)
- **Word 报表自动生成规范 (python-docx)**：
  - **样式复用与封装**：所有关于单元格背景色设置（`set_cell_background`）、单元格边距设置（`set_cell_margins`）以及多级标题处理等功能，必须统一封装为辅助函数，禁止在生成流中大量重复 XML 标签的操作代码。
  - **字体与排版一致性**：对文档进行字号或字体设置时，必须通过 `Run` 对象应用样式，以保证生成的 DOCX 报告在各种办公软件中格式始终正确。

---

## 4. 单元测试与 Mock 规范 (Testing & Mocking Standards)

- **离线与 CI 环境安全（强制 Mock）**：
  - 在编写或执行 `test_scraper.py` 及其他单元测试时，**禁止**发起真实的外部网络请求。
  - **必须**使用 `unittest.mock.patch` 或 `MagicMock` 对所有 `requests.get`、`requests.post` 等网络 I/O 方法进行完全拦截 and 模拟。
- **覆盖率与路径分析**：
  - 测试用例必须覆盖成功路径（Happy Path）和所有已知的失败路径（例如：HTTP 状态码非 200、服务器超时、防爬验证码页拦截、损坏的 JSON 或 XML 数据结构）。
  - 单元测试函数应根据其覆盖的场景清晰命名，例如 `test_amazon_reviews_blocked_by_captcha` 或 `test_app_store_reviews_success_list`。

---

## 5. 数据与备份文件保护 (Data Protection)

- 对于历史归档文件、Feasibility 可行性报告（`data_sources_feasibility_report.md`）以及已经成功生成的本地 `dataset_*.json`，未经用户明确指示，**禁止删除或清空**。

---

## 6. Agent 操作指令 (Instructions for Agent)

1. **Plan First（计划优先）**：每当修改或扩展网络爬虫、数据集、测试或报表生成逻辑时，在修改代码前必须先输出文字版的实施计划清单（Plan），在得到用户确认后再动手。
2. **Translate Comments（双语注释）**：修改、优化代码时，所有新增和改动地方的代码注释 and Docstring 必须写成**详细的中英文双语注释** (Bilingual Chinese and English comments)。
3. **Absolute Paths（绝对路径）**：代码中的数据读写（如读写 `dataset_*.json`、保存 `scraped_reviews_report.md` 及 Word 报表等），凡在脚本中涉及的文件访问路径，尽量使用绝对路径或基于工作区根目录的可靠拼接路径。
4. **Display Language（对话语言）**：推理思维链、对话及任务摘要等必须使用中文表达。
5. **Requirements Verification（依赖校验）**：在执行代码及项目审查 (Review) 时，必须对 requirements.txt 的完备性进行审查，确保包含项目所有的直接依赖包（如 requests, beautifulsoup4, google-play-scraper, python-docx, lxml）及准确版本。
6. **Git Push Confirmation（Git 提交用户确认）**：在对 GitHub 仓库执行 `git commit` 或 `git push` 操作之前，**必须**先向用户列出详细的修改文件清单、提交说明 (Commit Message) 及目标分支，在显式获得用户确认许可后再执行提交与推送。