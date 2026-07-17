# 导入所需的 python-docx 模块和其它标准库
# Import the required python-docx modules and other standard libraries
import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn
import os

# 设置表格单元格背景颜色的辅助函数
# Helper function to set the background color of a table cell
def set_cell_background(cell, hex_color):
    """
    设置 Word 表格单元格的背景填充色。
    Set the background shading color of a Word table cell.
    
    参数/Parameters:
        cell: Word 单元格对象 / Word Cell object
        hex_color: 十六进制颜色代码字符串 / Hex color code string (e.g., "1F4E79")
    """
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

# 设置单元格上下左右内边距的辅助函数
# Helper function to set cell padding (margins) for top, bottom, left, and right
def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    """
    使用 xml 标签设置单元格的上下左右内边距 (单位: dxa, 20 dxa = 1 pt)。
    Set the padding of a cell using XML elements (unit: dxa, 20 dxa = 1 pt).
    
    参数/Parameters:
        cell: Word 单元格对象 / Word Cell object
        top/bottom/left/right: 各边距大小数值 / Size values for margins
    """
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m_type, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m_type)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

# 创建并格式化一级标题的辅助函数
# Helper function to create and format heading level 1
def add_heading_1(doc, text):
    """
    添加格式化的一级标题，采用深蓝色字体并保持与下一段同页。
    Add formatted Heading 1 using deep blue color and keep with next paragraph.
    
    参数/Parameters:
        doc: Document 实例 / Document instance
        text: 标题内容字符串 / Heading text string
    """
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79) # 深蓝色/Deep Blue Accent
    return p

# 创建并格式化正文段落或列表项的辅助函数
# Helper function to create and format body paragraph or list bullet
def add_body_paragraph(doc, text, bold_prefix=None, bullet=False):
    """
    向文档中添加一个正文段落，可选择是否加粗前缀或设为无序列表样式。
    Add a body paragraph to the document, optionally with a bold prefix or bullet style.
    
    参数/Parameters:
        doc: Document 实例 / Document instance
        text: 主要段落文本 / Main paragraph text
        bold_prefix: 可选的需要加粗的前缀 / Optional prefix that needs to be bolded
        bullet: 是否设为列表子项 / Whether to set as a bullet item
    """
    style = 'List Bullet' if bullet else 'Normal'
    p = doc.add_paragraph(style=style)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.line_spacing = 1.15
    
    if bold_prefix:
        r_pre = p.add_run(bold_prefix)
        r_pre.font.name = 'Arial'
        r_pre.font.size = Pt(10.5)
        r_pre.font.bold = True
        
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(10.5)
    return p

# 核心报告构建函数
# Core report builder function
def build_report():
    """
    读取评估数据，构建结构化的中文 Word 评估报告。
    Read evaluation data, build a structured Chinese Word feasibility report.
    """
    doc = Document()
    
    # 统一设置页面页边距为标准的 1 英寸
    # Set page margins to standard 1 inch
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
        
    # 添加主标题 (Title)
    # Add main title
    title = doc.add_paragraph()
    title.paragraph_format.space_before = Pt(12)
    title.paragraph_format.space_after = Pt(4)
    title_run = title.add_run("数据采集可行性报告 (第一阶段)")
    title_run.font.name = 'Arial'
    title_run.font.size = Pt(22)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79) # 深蓝色 / Deep Blue
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 添加签署元数据 (Metadata)
    # Add metadata and signature details
    meta = doc.add_paragraph()
    meta.paragraph_format.space_after = Pt(24)
    meta_run = meta.add_run("准备呈报给: John McCory  |  报告编写人: Bohan  |  签署日期: 2026年7月15日")
    meta_run.font.name = 'Arial'
    meta_run.font.size = Pt(10.5)
    meta_run.font.italic = True
    meta_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F) # 浅灰 / Light Gray
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 1. 执行摘要 (Executive Summary)
    # 1. Executive Summary section
    add_heading_1(doc, "1. 执行摘要 (Executive Summary)")
    add_body_paragraph(doc, 
        "本报告针对 Sciencia AI 情感分析数据管道的数据采集标准，评估了 10 个潜在的评论数据源。 "
        "所有数据源均在本地开发环境中运行了模拟请求探测。我们主要关注数据源的**免身份验证可达性**、"
        "**数据结构稳定性**、**可获取数据规模**以及**反爬拦截合规性**（不被防火墙频繁拦截）。 "
        "评估结果显示：6 个源可行，4 个源目前受限被拦截。在本地调试过程中，该报告采用中文编写，最终版本上传前将转换为英文。"
    )
    
    # 2. 技术可行性矩阵表格
    # 2. Technical Feasibility Matrix table
    add_heading_1(doc, "2. 技术可行性评估矩阵")
    
    # 创建 5 列的表格，首行是表头
    # Create a 5-column table, the first row is the header
    table = doc.add_table(rows=1, cols=5)
    table.autofit = False
    
    # 定义各列宽度分布
    # Define widths for table columns
    widths = [Inches(1.8), Inches(1.0), Inches(1.1), Inches(1.6), Inches(1.0)]
    
    hdr_cells = table.rows[0].cells
    headers = ["数据源 (Website)", "可行性 (Feasibility)", "测试状态", "预估最大数据规模", "爬取速度"]
    for i, title_text in enumerate(headers):
        hdr_cells[i].width = widths[i]
        p = hdr_cells[i].paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.LEFT
        run = p.add_run(title_text)
        run.font.name = 'Arial'
        run.font.size = Pt(9.5)
        run.font.bold = True
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) # 白色 / White Text
        set_cell_background(hdr_cells[i], "1F4E79") # 深蓝色背景 / Deep Blue Shading
        set_cell_margins(hdr_cells[i], top=120, bottom=120, left=150, right=150)
        
    # 准备填充的数据行，严格根据测试结果填充，绝无虚拟评论
    # Prepare data rows for padding, based on test results with no fake reviews
    data_rows = [
        ("Apple App Store", "可行", "成功获取49条", "单App最多500条，多App累计可达百万", "极快 (~100条/秒)"),
        ("GitHub Comments", "可行", "成功获取100条", "软件开发公开反馈；总量达亿级", "快速 (~50条/秒)"),
        ("Hacker News", "可行", "成功获取100条", "科技社区讨论；总量达数千万", "极快 (~100条/秒)"),
        ("Steam Reviews", "可行", "成功获取100条", "游戏玩家评测；全平台累计上亿", "极快 (~100条/秒)"),
        ("Wikipedia Edits", "可行", "成功获取50条", "修订日志备注；总量上亿", "快速 (~60条/秒)"),
        ("WordPress Plugins", "可行", "成功获取30条", "插件市场评分评测；全平台数十万条", "快速 (~30条/秒)"),
        ("Reddit", "被限流拦截", "HTTP 403", "板块舆情发贴评论；总量达亿级", "严重限流，易封"),
        ("Amazon", "被限流拦截", "HTTP 404", "商品页用户评价；全站数十亿", "人机验证，极慢"),
        ("Best Buy", "被限流拦截", "连接超时", "电子商品评价；全站数百万", "网关拦截，极慢"),
        ("Trustpilot", "被限流拦截", "HTTP 403", "品牌信誉评价；全平台数亿", "安全验证，较慢"),
    ]
    
    # 循环写入数据并设置交替背景色和单元格边距
    # Write data in loops and set alternating background colors and margins
    for row_idx, data in enumerate(data_rows):
        row = table.add_row()
        for col_idx, text in enumerate(data):
            cell = row.cells[col_idx]
            cell.width = widths[col_idx]
            p = cell.paragraphs[0]
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            run = p.add_run(text)
            run.font.name = 'Arial'
            run.font.size = Pt(9.0)
            
            # 对可行性状态进行颜色高亮
            # Highlight feasibility status
            if text == "可行":
                run.font.bold = True
                run.font.color.rgb = RGBColor(0x2E, 0x7D, 0x32) # 绿色 / Green
            elif text == "被限流拦截":
                run.font.bold = True
                run.font.color.rgb = RGBColor(0xC6, 0x28, 0x28) # 红色 / Red
                
            # 实现斑马纹背景
            # Apply alternating row background
            bg_color = "F2F2F2" if row_idx % 2 == 1 else "FFFFFF"
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
            
    doc.add_paragraph().paragraph_format.space_after = Pt(12)
            
    # 3. 可行数据源技术细分
    # 3. Technical breakdown of feasible sources
    add_heading_1(doc, "3. 可行数据源技术规格细分")
    
    add_body_paragraph(doc, 
        "利用公开的 RSS JSON 接口获取。提供唯一的 review_id（利于排重）、星级评分（1-5）、作者以及正文。无需鉴权登录，限速极宽松。",
        bold_prefix="1. Apple App Store 评论: ", bullet=True
    )
    add_body_paragraph(doc, 
        "通过 GitHub API 公开接口读取。评论文本质量极佳，包含高精度 ISO 时间戳与作者。未授权访问限制为 60次/小时，绑定 Token 后可提至 5000次/小时。",
        bold_prefix="2. GitHub 仓库 Issue 评论: ", bullet=True
    )
    add_body_paragraph(doc, 
        "通过 Algolia Search API 进行搜索。完全免密码，响应延迟在毫秒级。可精准过滤技术讨论、数码反馈与社会舆情。",
        bold_prefix="3. Hacker News 社区评论: ", bullet=True
    )
    add_body_paragraph(doc, 
        "使用 Steam 官方 Reviews API 读取。返回数据中直接附带推荐与否的推荐状态（recommended 字段），可直接用作训练模型的情感分类标签。",
        bold_prefix="4. Steam 游戏评测: ", bullet=True
    )
    add_body_paragraph(doc, 
        "调用官方 MediaWiki API 获取。支持大规模、高频度历史编辑日志查询，数据格式规整，抗干扰能力强。",
        bold_prefix="5. Wikipedia 编辑修改留言: ", bullet=True
    )
    add_body_paragraph(doc, 
        "直接请求插件评分 RSS Feed。标准的 XML 格式易于自动解析，能顺畅提取出作者、星级和详细说明正文。",
        bold_prefix="6. WordPress 插件市场评论: ", bullet=True
    )
    
    # 4. 被拦截数据源分析
    # 4. Technical analysis of blocked sources
    add_heading_1(doc, "4. 被拦截数据源安全屏障分析")
    add_body_paragraph(doc, 
        "直接 HTML 请求会触发企业级反爬网关（Akamai、Cloudflare、CAPTCHA 人机页面）。在无动态住宅代理池的条件下，直接发起 HTTP GET 请求会被 100% 阻断并返回 403 或 503 错误。",
        bold_prefix="Amazon, Best Buy & Trustpilot: ", bullet=True
    )
    add_body_paragraph(doc, 
        "Reddit 公共 JSON 板块数据对 IP 限制极其严格，测试机房 IP 经常会被直接返回 HTTP 403 阻断，不适合高频率自动化轮询采集。",
        bold_prefix="Reddit 评论订阅源: ", bullet=True
    )
    
    # 5. 管道选型建议
    # 5. Pipeline recommendations
    add_heading_1(doc, "5. 管道选型与决策建议")
    add_body_paragraph(doc, 
        "对于通用软件/互联网产品反馈，推荐首选 Apple App Store 与 WordPress Plugins，两者的数据更新频率适中、格式固定且解析极为简单。",
        bold_prefix="1. 软件/插件与互联网产品: ", bullet=True
    )
    add_body_paragraph(doc, 
        "对于开发工具、开源软件或技术服务舆情，推荐首选 Hacker News 与 GitHub Comments，两者提供了免密的 API，开发与维护开销低。",
        bold_prefix="2. 技术开发与开源项目: ", bullet=True
    )
    add_body_paragraph(doc, 
        "针对算法团队的第一阶段冷启动训练，推荐首选 Steam 游戏评测数据，其天然的情绪极性标注极大省去了人工打标和数据清洗的工时。",
        bold_prefix="3. 情感分析极性训练集: ", bullet=True
    )

    # 将生成的报告保存至工作区物理路径
    # Save the generated report to the workspace physical path
    docx_path = "E:/Documents/123/Data_Ingestion_Feasibility_Report.docx"
    doc.save(docx_path)
    print(f"Word document saved successfully to: {docx_path}")

# 入口运行
# Script entry point
if __name__ == "__main__":
    build_report()
