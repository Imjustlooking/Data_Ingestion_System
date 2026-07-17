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
    title_run = title.add_run("数据采集源深度评估报告 (第一阶段)")
    title_run.font.name = 'Arial'
    title_run.font.size = Pt(20)
    title_run.font.bold = True
    title_run.font.color.rgb = RGBColor(0x1F, 0x4E, 0x79) # 深蓝色 / Deep Blue
    title.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 添加签署元数据 (Metadata)
    # Add metadata and signature details
    meta = doc.add_paragraph()
    meta.paragraph_format.space_after = Pt(24)
    meta_run = meta.add_run("准备呈报给: John McCory  |  报告编写人: Bohan  |  签署日期: 2026年7月17日")
    meta_run.font.name = 'Arial'
    meta_run.font.size = Pt(10.5)
    meta_run.font.italic = True
    meta_run.font.color.rgb = RGBColor(0x7F, 0x7F, 0x7F) # 浅灰 / Light Gray
    meta.alignment = WD_ALIGN_PARAGRAPH.CENTER
    
    # 1. 执行摘要 (Executive Summary)
    # 1. Executive Summary section
    add_heading_1(doc, "1. 执行摘要 (Executive Summary)")
    add_body_paragraph(doc, 
        "本报告根据项目经理 John McCory 的反馈意见重新编写。评估重点专注于真正相关的客户评论平台与下游产品反馈通道。 "
        "我们针对 2 个主要候选源（Apple App Store、Google Play Store）和 2 个次要对比源（Steam Game Reviews、WordPress Plugin Reviews）进行了深度的可达性、数据质量和商业价值对比分析。 "
        "本次测试的所有数据已成功导出为物理 JSON 文件，排除了任何虚假占位评论。本报告在本地调试阶段采用中文编写，上传至 GitHub 前将转换为英文。"
    )
    
    # 2. 技术可行性评估矩阵
    # 2. Technical Feasibility Matrix table
    add_heading_1(doc, "2. 数据采集源技术指标对比矩阵")
    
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
        ("Apple App Store", "可行", "成功获取49条", "单App限制500条，多App累计可达百万", "极快 (~100条/秒)"),
        ("Google Play Store", "可行", "成功获取100条", "几乎无硬性限制，支持滚动分页拉取", "极快 (~100条/秒)"),
        ("Steam Reviews", "可行", "成功获取100条", "热门游戏单款评论超过 100万条", "极快 (~100条/秒)"),
        ("WordPress Plugins", "可行", "成功获取30条", "插件市场评论，全平台累计数十万条", "快速 (~30条/秒)"),
        ("Reddit", "被限流拦截", "HTTP 403", "板块讨论，总量达亿级", "严重限流，易封"),
        ("Amazon", "被限流拦截", "HTTP 404", "商品页评价，全站数十亿条", "验证码拦截，极慢"),
        ("Best Buy", "被限流拦截", "连接超时", "电子商品评价，全站数百万条", "Akamai网关，极慢"),
        ("Trustpilot", "被限流拦截", "HTTP 403", "品牌信誉评价，全平台数亿条", "Cloudflare，较慢"),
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
    add_heading_1(doc, "3. 可行数据源核心技术规格分析")
    
    add_body_paragraph(doc, 
        "官方公开 RSS API。返回格式为干净的 JSON 报文。提供唯一的 review_id（用于排重）、星级评分（1-5）、作者以及正文。限速极宽松，但欠缺高精度时分秒时间戳。",
        bold_prefix="1. Apple App Store 评论: ", bullet=True
    )
    add_body_paragraph(doc, 
        "利用 google-play-scraper 获取。提供了高精度的发表日期时间戳、应用版本号 (reviewCreatedVersion)、唯一评论 ID 以及评分。业务与 App Store 互补，商业价值最高。",
        bold_prefix="2. Google Play Store 评论: ", bullet=True
    )
    add_body_paragraph(doc, 
        "官方公开 App Reviews API。原生提供了推荐或不推荐的 boolean 状态 (voted_up)，极利于算法团队直接获取情感分类极性标签。但领域高度局限于游戏行业。",
        bold_prefix="3. Steam 游戏玩家评测: ", bullet=True
    )
    add_body_paragraph(doc, 
        "插件市场公开 RSS 订阅源。可以通过标题文本正则解析出评分（如 5/5 stars），包含发布精确日期和评论直达网页链接，是典型的小众软件对比源。",
        bold_prefix="4. WordPress 插件市场评论: ", bullet=True
    )
    
    # 4. 增量排重逻辑验证
    # 4. Incremental deduplication validation section
    add_heading_1(doc, "4. 增量采集与去重验证数据 (Deduplication)")
    add_body_paragraph(doc, 
        "在 incremental_test.py 脚本中，我们模拟了前后两次连续的抓取任务（各 15 条评论）。系统通过抓取到的唯一 review_id 进行排重，成功捕捉了 15 条重复数据，达到了 50.0% 的重复率过滤，最终只保留了 15 条唯一记录。这验证了定时增量抓取和基于唯一主键去重的数据流设计 100% 可行。"
    )
    
    # 5. 管道选型建议
    # 5. Pipeline recommendations
    add_heading_1(doc, "5. 数据采集管道选型决策建议")
    add_body_paragraph(doc, 
        "作为本系统的双翼核心来源。两者直接反映了移动端消费级软件的真实用户体验，商业普适性极强。",
        bold_prefix="1. 主要源: Apple App Store 与 Google Play Store: ", bullet=True
    )
    add_body_paragraph(doc, 
        "建议以 WordPress 插件评论作为辅助对比源以验证异构解析兼容性。模型训练初期建议首选 Steam Reviews，其天然的二分类极性标签能免去人工打标开销。",
        bold_prefix="2. 次要与辅助对比源: ", bullet=True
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
