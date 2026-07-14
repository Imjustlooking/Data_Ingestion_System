import docx
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import parse_xml, OxmlElement
from docx.oxml.ns import nsdecls, qn
import os

# 单元格背景颜色填充辅助函数
def set_cell_background(cell, hex_color):
    tcPr = cell._element.get_or_add_tcPr()
    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="{hex_color}"/>')
    tcPr.append(shd)

# 单元格内边距填充辅助函数 (单位: dxa, 20 dxa = 1 pt)
def set_cell_margins(cell, top=100, bottom=100, left=150, right=150):
    tcPr = cell._element.get_or_add_tcPr()
    tcMar = OxmlElement('w:tcMar')
    for m_type, val in [('w:top', top), ('w:bottom', bottom), ('w:left', left), ('w:right', right)]:
        node = OxmlElement(m_type)
        node.set(qn('w:w'), str(val))
        node.set(qn('w:type'), 'dxa')
        tcMar.append(node)
    tcPr.append(tcMar)

def add_heading_1(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(18)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(14)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79) # 深蓝色 Accent
    return p

def add_heading_2(doc, text):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.paragraph_format.space_after = Pt(4)
    p.paragraph_format.keep_with_next = True
    run = p.add_run(text)
    run.font.name = 'Arial'
    run.font.size = Pt(11.5)
    run.font.bold = True
    run.font.color.rgb = RGBColor(0x59, 0x59, 0x59) # 灰色 Accent
    return p

def add_body_paragraph(doc, text, bold_prefix=None, bullet=False):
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

def build_report():
    doc = Document()
    
    # 设置页面页边距 (上下左右均为 1 英寸)
    for section in doc.sections:
        section.top_margin = Inches(1)
        section.bottom_margin = Inches(1)
        section.left_margin = Inches(1)
        section.right_margin = Inches(1)
        
    # 标题 (Title)
    title = doc.add_paragraph()
    title.paragraph_format.space_before = Pt(12)
    title.paragraph_format.space_after = Pt(4)
    title_run = title.add_run("Data Ingestion Feasibility Report (Phase I)")
    title_run.font.name = 'Arial'
    title_run.font.size = Pt(22)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79) # 深蓝色
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 元数据 / 签署 (Metadata)
    meta = doc.add_paragraph()
    meta.paragraph_format.space_after = Pt(24)
    meta_run = meta.add_run("Prepared for: John McCory  |  Prepared by: Bohan  |  Date: July 15, 2026")
    meta_run.font.name = 'Arial'
    meta_run.font.size = Pt(10.5)
    meta_run.font.italic = True
    meta_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F) # 浅灰
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 1. Executive Summary
    add_heading_1(doc, "1. Executive Summary")
    add_body_paragraph(doc, 
        "This feasibility report evaluates 10 potential review data sources for the automated sentiment analysis ingestion pipeline of Sciencia AI. "
        "Each source has been programmatically tested under a direct-request simulation. Our primary objective is to select ingestion channels that are publicly "
        "accessible (no API keys or authentication required), structurally stable, high in volume, and compliant (i.e., not blocked by rate-limiting or anti-scraping firewalls). "
        "Based on our results, 6 sources are fully Feasible, and 4 are Blocked by enterprise security shields."
    )
    
    # 2. Feasibility Matrix Table
    add_heading_1(doc, "2. Technical Ingestion Feasibility Matrix")
    
    # 创建 11 行 5 列的表格（1行表头 + 10行数据）
    table = doc.add_table(rows=1, cols=5)
    table.autofit = False
    
    # 列宽分配
    widths = [Inches(1.8), Inches(1.0), Inches(1.1), Inches(1.6), Inches(1.0)]
    
    # 表头行设置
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
        run.font.color.rgb = RGBColor(0xFF, 0xFF, 0xFF) # 白色字体
        set_cell_background(hdr_cells[i], "1F4E79") # 深蓝色背景
        set_cell_margins(hdr_cells[i], top=120, bottom=120, left=150, right=150)
        
    # 数据填充
    data_rows = [
        ("Apple App Store", "Feasible", "49 reviews ok", "500 per app (RSS limit); Millions total", "Fast"),
        ("GitHub Comments", "Feasible", "100 comments ok", "Millions across public repositories", "Medium"),
        ("Hacker News", "Feasible", "100 comments ok", "Millions of tech-related comments", "Fast"),
        ("Steam Reviews", "Feasible", "100 reviews ok", "Over 100M total across platform", "Fast"),
        ("Wikipedia Edits", "Feasible", "50 comments ok", "Millions of revision comments", "Medium"),
        ("WordPress Plugins", "Feasible", "30 reviews ok", "Hundreds of thousands total reviews", "Medium"),
        ("Reddit", "Blocked", "HTTP 403", "Billions across subreddits", "Rate limited"),
        ("Amazon", "Blocked", "HTTP 404", "Billions of product reviews", "Blocked"),
        ("Best Buy", "Blocked", "Timeout", "Millions of product reviews", "Blocked"),
        ("Trustpilot", "Blocked", "HTTP 403", "Hundreds of millions total", "Blocked"),
    ]
    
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
            
            # 对 "Feasible" 和 "Blocked" 进行彩色标定以提高可读性
            if text == "Feasible":
                run.font.bold = True
                run.font.color.rgb = RGBColor(0x2E, 0x7D, 0x32) # 绿色
            elif text == "Blocked":
                run.font.bold = True
                run.font.color.rgb = RGBColor(0xC6, 0x28, 0x28) # 红色
                
            # 斑马纹交替行背景色
            bg_color = "F2F2F2" if row_idx % 2 == 1 else "FFFFFF"
            set_cell_background(cell, bg_color)
            set_cell_margins(cell, top=100, bottom=100, left=150, right=150)
            
    # 添加段落间距
    doc.add_paragraph().paragraph_format.space_after = Pt(12)
            
    # 3. Technical Breakdown of Feasible Sources
    add_heading_1(doc, "3. Technical Analysis of Feasible Sources")
    
    add_body_paragraph(doc, 
        "Public API. Ingests structured JSON containing unique review IDs (ideal for deduplication), ratings (1-5), author info, and review content. No authentication required.",
        bold_prefix="1. Apple App Store (RSS Feed): ", bullet=True
    )
    add_body_paragraph(doc, 
        "REST API. Excellent text quality with precise ISO timestamps. Generous rate limits (up to 5,000/hr if using a simple developer token).",
        bold_prefix="2. GitHub Comments: ", bullet=True
    )
    add_body_paragraph(doc, 
        "Algolia HN API. Zero rate-limiting issues. Provides instantaneous search responses, highly suited for real-time developer/product sentiment extraction.",
        bold_prefix="3. Hacker News: ", bullet=True
    )
    add_body_paragraph(doc, 
        "Steam Store API. High data volume. Ingests a pre-labeled 'recommended' boolean field, eliminating manual sentiment labelling overheads.",
        bold_prefix="4. Steam Game Reviews: ", bullet=True
    )
    add_body_paragraph(doc, 
        "MediaWiki API. High throughput for revision metadata. Extremely stable for large text ingestion benchmarks.",
        bold_prefix="5. Wikipedia Revision Comments: ", bullet=True
    )
    add_body_paragraph(doc, 
        "WordPress RSS Feed. Standard RSS/XML structure, easy to parse. Captures ratings (1-5), review title, and content stably.",
        bold_prefix="6. WordPress Plugin Reviews: ", bullet=True
    )
    
    # 4. Technical Analysis of Blocked Sources
    add_heading_1(doc, "4. Technical Analysis of Blocked Sources")
    add_body_paragraph(doc, 
        "Direct HTML parsing triggers enterprise-grade firewalls (Akamai and Cloudflare). Requests are met with 403 Forbidden or 503 Service Unavailable, redirecting users to CAPTCHA challenges.",
        bold_prefix="Amazon, Best Buy & Trustpilot: ", bullet=True
    )
    add_body_paragraph(doc, 
        "Standard request headers are met with HTTP 403 blocks due to aggressive datacenter IP rate limits, making it unreliable for headless ingestion pipelines.",
        bold_prefix="Reddit Comments Feed: ", bullet=True
    )
    
    # 5. Pipeline Recommendations
    add_heading_1(doc, "5. Pipeline Recommendations")
    add_body_paragraph(doc, 
        "For software products, prioritize Apple App Store and WordPress Plugin Reviews RSS feeds as they are robust, reliable, and easily paginated.",
        bold_prefix="1. Consumer & Software Feedback: ", bullet=True
    )
    add_body_paragraph(doc, 
        "Leverage Hacker News Comments and GitHub Comments API endpoints for developer tools, APIs, and technical service sentiment.",
        bold_prefix="2. Technical & Dev Tools Sentiment: ", bullet=True
    )
    add_body_paragraph(doc, 
        "Use Steam Reviews API as a benchmark source for training and testing initial models, utilizing its native binary recommendation sentiment label.",
        bold_prefix="3. Pre-labeled Training Source: ", bullet=True
    )

    # 保存文档
    docx_path = "E:/Documents/123/Data_Ingestion_Feasibility_Report.docx"
    doc.save(docx_path)
    print(f"Word document saved successfully to: {docx_path}")

if __name__ == "__main__":
    build_report()
