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
    读取评估数据，构建结构化的英文 Word 评估报告送交 John McCory。
    Read evaluation data, build a structured English Word feasibility report for John McCory.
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
    title_run = title.add_run("Data Ingestion Feasibility & Source Assessment Report")
    title_run.font.name = 'Arial'
    title_run.font.size = Pt(18)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79) # 深蓝色 / Deep Blue
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 添加签署元数据 (Metadata)
    # Add metadata and signature details
    meta = doc.add_paragraph()
    meta.paragraph_format.space_after = Pt(24)
    meta_run = meta.add_run("Prepared for: John McCory  |  Prepared by: Bohan  |  Date: July 18, 2026")
    meta_run.font.name = 'Arial'
    meta_run.font.size = Pt(10.5)
    meta_run.font.italic = True
    meta_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F) # 浅灰 / Light Gray
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 1. Executive Summary
    # 1. Executive Summary section
    add_heading_1(doc, "1. Executive Summary")
    add_body_paragraph(doc, 
        "This report evaluates potential customer review data sources for the automated sentiment analysis ingestion pipeline of Sciencia AI. "
        "Following feedback from initial screens, the analysis has been focused strictly on platforms offering direct customer product reviews. "
        "We assess two primary candidates (Apple App Store and Google Play Store) and two secondary comparison sources (Steam Game Reviews and WordPress Plugin Reviews) "
        "across eight critical dimensions: accessibility, volume, metadata, review IDs, timestamp coverage, rating fields, repeated collection potential, and business relevance."
    )
    
    # 2. Feasibility Matrix Table
    # 2. Technical Feasibility Matrix table
    add_heading_1(doc, "2. Technical Ingestion Feasibility Matrix")
    
    # 创建 5 列的表格，首行是表头
    # Create a 5-column table, the first row is the header
    table = doc.add_table(rows=1, cols=5)
    table.autofit = False
    
    # 定义各列宽度分布
    # Define widths for table columns
    widths = [Inches(1.8), Inches(1.0), Inches(1.1), Inches(1.6), Inches(1.0)]
    
    hdr_cells = table.rows[0].cells
    headers = ["Data Source", "Feasibility", "Test Status", "Estimated Max Volume", "Speed"]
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
        
    # 准备填充的数据行，以英文版本展现
    # Prepare data rows for padding, displayed in English version
    data_rows = [
        ("Apple App Store", "Feasible", "49 reviews ok", "500 per app (RSS limit); Millions total", "Fast"),
        ("Google Play Store", "Feasible", "100 reviews ok", "No hard limit; Supports scroll paging", "Fast"),
        ("Steam Reviews", "Feasible", "100 reviews ok", "Popular titles exceed 1M+ reviews", "Fast"),
        ("WordPress Plugins", "Feasible", "30 reviews ok", "Plugin support reviews; Hundreds of thousands", "Medium"),
        ("Reddit", "Blocked", "HTTP 403", "Community forums; Billions total", "Rate Limited"),
        ("Amazon", "Blocked", "HTTP 404", "Product reviews; Billions total", "CAPTCHA Block"),
        ("Best Buy", "Blocked", "Timeout", "Consumer electronics; Millions total", "Gateway Block"),
        ("Trustpilot", "Blocked", "HTTP 403", "Brand reputations; Hundreds of millions", "Cloudflare Shield"),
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
            if text == "Feasible":
                run.font.bold = True
                run.font.color.rgb = RGBColor(0x2E, 0x7D, 0x32) # 绿色 / Green
            elif text == "Blocked":
                run.font.bold = True
                run.font.color.rgb = RGBColor(0xC6, 0x28, 0x28) # 红色 / Red
                
            # 实现斑马纹背景
            # Apply alternating row background
            bg_color = "F2F2F2" if row_idx % 2 == 1 else "FFFFFF"
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
            
    doc.add_paragraph().paragraph_format.space_after = Pt(12)
            
    # 3. Technical Breakdown of Feasible Sources
    # 3. Technical breakdown of feasible sources
    add_heading_1(doc, "3. Technical Breakdown of Feasible Sources")
    
    add_body_paragraph(doc, 
        "Uses public RSS endpoints in JSON. Returns unique review_id (essential for deduplication), raw ratings (1-5), author, and body. Very loose rate limiting.",
        bold_prefix="1. Apple App Store Reviews: ", bullet=True
    )
    add_body_paragraph(doc, 
        "Accessed via google-play-scraper library protocol. Provides precise second-level timestamps, app version metadata, unique review ID, and rating. Directly complements the App Store.",
        bold_prefix="2. Google Play Store Reviews: ", bullet=True
    )
    add_body_paragraph(doc, 
        "Accessed via official Store Reviews JSON API. Returns native 'recommended' boolean field serving as pre-labeled binary sentiment indicators. Highly suited for cold-start modeling.",
        bold_prefix="3. Steam Game Reviews: ", bullet=True
    )
    add_body_paragraph(doc, 
        "Uses support reviews XML feeds. Easy to parse XML schema. Ratings must be extracted via regex from the title (e.g. '5/5 stars'). Generates unique review ID via URL hash.",
        bold_prefix="4. WordPress Plugin Reviews: ", bullet=True
    )
    
    # 4. Repeated Ingestion & Deduplication
    # 4. Repeated Ingestion & Deduplication section
    add_heading_1(doc, "4. Repeated Collection & Deduplication Verification")
    add_body_paragraph(doc, 
        "To test repeated collection viability, we executed incremental_test.py which performs two consecutive fetches from the Google Play newest reviews feed (15 reviews each batch). "
        "By merging the streams (30 reviews total) and matching on the unique review_id, the system successfully detected and deduplicated 15 records, yielding a 50.0% duplication ratio. "
        "This confirms that scheduling recurring fetches will incrementally update databases without introducing duplicate text or schema corruptions."
    )
    
    # 5. Ingestion Pipeline Recommendations
    # 5. Pipeline recommendations
    add_heading_1(doc, "5. Strategic Recommendations")
    add_body_paragraph(doc, 
        "Primary candidate mobile platforms for Slack, Zoom, and general software reviews. High commercial relevance and clean metadata structures.",
        bold_prefix="1. Deploy App Store & Google Play scrapers: ", bullet=True
    )
    add_body_paragraph(doc, 
        "WordPress RSS parser acts as a secondary developer tool comparison source, and Steam reviews API provides immediate pre-labeled polarity data for NLP training.",
        bold_prefix="2. Integrate Steam and WordPress as reference sources: ", bullet=True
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
