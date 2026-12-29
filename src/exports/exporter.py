import os
import re
from docx import Document
from docx.shared import Inches, Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.oxml import parse_xml
from docx.oxml.ns import nsdecls

from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle

from src.config import Config

def extract_raw_string(c) -> str:
    """Extracts raw text string from strings, lists, or dicts."""
    if isinstance(c, list):
        return "\n".join([
            item.get("text", str(item)) if isinstance(item, dict) else str(item)
            for item in c
        ])
    elif isinstance(c, dict):
        return c.get("text", str(c))
    return str(c) if c is not None else ""

def clean_markdown(text: str) -> str:
    """Removes markdown bold/italic asterisks and cleans up."""
    text = extract_raw_string(text)
    text = re.sub(r'<!--.*?-->', '', text)
    text = re.sub(r'\*\*(.*?)\*\*', r'\1', text)
    text = re.sub(r'\*(.*?)\*', r'\1', text)
    text = re.sub(r'`(.*?)`', r'\1', text)
    text = re.sub(r'</?br/?>', '\n', text, flags=re.IGNORECASE)
    text = re.sub(r'</?[a-zA-Z0-9_-]+[^>]*>', ' ', text)
    return text.strip()

def sanitize_reportlab(text: str) -> str:
    """Sanitizes text for safe ReportLab Paragraph XML parsing."""
    text = extract_raw_string(text)
    # Remove HTML comments
    text = re.sub(r'<!--.*?-->', '', text)
    # Normalize line breaks to self-closing <br/>
    text = re.sub(r'</br>', '', text, flags=re.IGNORECASE)
    text = re.sub(r'<br\s*/?>', '<br/>', text, flags=re.IGNORECASE)
    
    # Strip dangerous/unsupported HTML tags
    text = re.sub(r'</?(?:div|span|p|code|pre|section|article|header|table|tr|td|th|tbody|thead|ul|ol|li)[^>]*>', ' ', text, flags=re.IGNORECASE)
    
    # Convert markdown bold and italics to safe tags
    text = re.sub(r'\*\*(.*?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'\*(.*?)\*', r'<i>\1</i>', text)
    text = re.sub(r'`(.*?)`', r'<b>\1</b>', text)
    
    # Escape standalone & (not part of valid entity)
    text = re.sub(r'&(?!(?:amp|lt|gt|quot|apos|#\d+|#x[0-9a-fA-F]+);)', '&amp;', text)
    
    # Whitelist of allowed tags in ReportLab Paragraphs
    valid_tags = ['<b>', '</b>', '<i>', '</i>', '<u>', '</u>', '<br/>']
    tokens = re.split(r'(</?[a-zA-Z0-9_-]+(?:\s+[^>]*)?/?>)', text)
    clean_tokens = []
    for t in tokens:
        if not t:
            continue
        if t in valid_tags:
            clean_tokens.append(t)
        elif t.startswith('<') and t.endswith('>'):
            clean_tokens.append('')
        else:
            safe_t = t.replace('<', '&lt;').replace('>', '&gt;')
            clean_tokens.append(safe_t)
            
    return ''.join(clean_tokens).strip()

def safe_paragraph(text: str, style: ParagraphStyle) -> Paragraph:
    """Creates a ReportLab Paragraph with a guaranteed fallback if markup fails."""
    sanitized = sanitize_reportlab(text)
    try:
        return Paragraph(sanitized, style)
    except Exception:
        plain = clean_markdown(text).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
        return Paragraph(plain, style)

def parse_markdown_tables(content: str):
    """Splits markdown content into blocks of text and tables."""
    content = extract_raw_string(content)
    lines = content.split('\n')
    blocks = []
    current_text = []
    current_table = []
    in_table = False

    for line in lines:
        stripped = line.strip()
        if stripped.startswith('|') and stripped.endswith('|'):
            if not in_table:
                if current_text:
                    blocks.append(('text', '\n'.join(current_text)))
                    current_text = []
                in_table = True
            # Ignore separator lines like |---|---|
            if not re.match(r'^\|[\s\-:|]+\|$', stripped):
                raw_cells = [c.strip() for c in stripped.split('|')[1:-1]]
                current_table.append(raw_cells)
        else:
            if in_table:
                if current_table:
                    # Clean up table rows: if it's a question table, ensure exactly 6 columns
                    header_str = " ".join(clean_markdown(c).upper() for c in current_table[0])
                    if "S.NO" in header_str and "QUESTION" in header_str:
                        cleaned_table = []
                        for row in current_table:
                            r_text = "".join(clean_markdown(c).strip() for c in row)
                            if r_text.upper() in ["OR", "(OR)", "**OR**", "OR:"]:
                                cleaned_table.append(["", "OR", "", "", "", ""])
                            else:
                                if len(row) > 6:
                                    # If trailing cells are empty, trim them
                                    trimmed = row[:6]
                                    cleaned_table.append(trimmed)
                                elif len(row) < 6:
                                    padded = row + [""] * (6 - len(row))
                                    cleaned_table.append(padded)
                                else:
                                    cleaned_table.append(row)
                        current_table = cleaned_table

                    blocks.append(('table', current_table))
                    current_table = []
                in_table = False
            current_text.append(line)

    if in_table and current_table:
        header_str = " ".join(clean_markdown(c).upper() for c in current_table[0])
        if "S.NO" in header_str and "QUESTION" in header_str:
            cleaned_table = []
            for row in current_table:
                r_text = "".join(clean_markdown(c).strip() for c in row)
                if r_text.upper() in ["OR", "(OR)", "**OR**", "OR:"]:
                    cleaned_table.append(["", "OR", "", "", "", ""])
                else:
                    if len(row) > 6:
                        cleaned_table.append(row[:6])
                    elif len(row) < 6:
                        cleaned_table.append(row + [""] * (6 - len(row)))
                    else:
                        cleaned_table.append(row)
            current_table = cleaned_table
        blocks.append(('table', current_table))
    elif current_text:
        blocks.append(('text', '\n'.join(current_text)))

    return blocks

class ExporterAgent:
    @staticmethod
    def export_to_txt(content: str, filename: str) -> str:
        Config.setup_dirs()
        filepath = os.path.join(Config.OUTPUT_DIR, f"{filename}.txt")
        raw_text = extract_raw_string(content)
        with open(filepath, "w", encoding="utf-8") as f:
            f.write(raw_text)
        return filepath

    @staticmethod
    def export_to_docx(content: str, filename: str, exam_details: dict = None) -> str:
        Config.setup_dirs()
        filepath = os.path.join(Config.OUTPUT_DIR, f"{filename}.docx")
        doc = Document()

        # Page Margins: 0.55 inch for clean 2-page fit
        for s in doc.sections:
            s.top_margin = Inches(0.55)
            s.bottom_margin = Inches(0.55)
            s.left_margin = Inches(0.65)
            s.right_margin = Inches(0.65)

        blocks = parse_markdown_tables(content)

        def apply_word_table_styling(table, col_widths, align=WD_TABLE_ALIGNMENT.CENTER):
            table.alignment = align
            table.autofit = False
            total_dxa = sum(int(w.pt * 20) for w in col_widths)
            tblPr = table._tbl.tblPr
            
            # tblLayout fixed to prevent Word from auto-collapsing columns
            tblLayout = parse_xml(f'<w:tblLayout {nsdecls("w")} w:type="fixed"/>')
            tblPr.append(tblLayout)

            # tblW
            tblW = parse_xml(f'<w:tblW {nsdecls("w")} w:w="{total_dxa}" w:type="dxa"/>')
            tblPr.append(tblW)
            
            # tblBorders
            tblBorders = parse_xml(
                f'<w:tblBorders {nsdecls("w")}>'
                f'<w:top w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                f'<w:bottom w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                f'<w:left w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                f'<w:right w:val="single" w:sz="6" w:space="0" w:color="000000"/>'
                f'<w:insideH w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                f'<w:insideV w:val="single" w:sz="4" w:space="0" w:color="000000"/>'
                f'</w:tblBorders>'
            )
            tblPr.append(tblBorders)

            # tblCellMar (table cell margins)
            tblCellMar = parse_xml(
                f'<w:tblCellMar {nsdecls("w")}>'
                f'<w:top w:w="50" w:type="dxa"/>'
                f'<w:bottom w:w="50" w:type="dxa"/>'
                f'<w:left w:w="80" w:type="dxa"/>'
                f'<w:right w:w="80" w:type="dxa"/>'
                f'</w:tblCellMar>'
            )
            tblPr.append(tblCellMar)

            # Remove any existing empty tblGrid
            for existing_grid in table._tbl.xpath('./w:tblGrid'):
                table._tbl.remove(existing_grid)

            # Insert explicit tblGrid right after tblPr
            tblGrid = parse_xml(f'<w:tblGrid {nsdecls("w")}/>')
            for w in col_widths:
                gridCol = parse_xml(f'<w:gridCol {nsdecls("w")} w:w="{int(w.pt * 20)}"/>')
                tblGrid.append(gridCol)
            tblPr.addnext(tblGrid)

        for block_type, data in blocks:
            if block_type == 'table':
                if not data:
                    continue
                num_rows = len(data)
                num_cols = max(len(row) for row in data)
                
                first_row_text = " ".join(clean_markdown(c).strip() for c in data[0])
                is_reg_no_table = "REG NO" in first_row_text.upper() or (num_cols >= 10 and num_rows == 1)
                is_college_header = "K.S. RANGASAMY" in first_row_text.upper() or "COLLEGE OF TECHNOLOGY" in first_row_text.upper()
                is_metadata_table = any("PROGRAMME & BRANCH" in " ".join(clean_markdown(c).strip() for c in row).upper() for row in data)
                is_part_header = num_cols == 2 and any(part_kw in first_row_text.upper() for part_kw in ["PART A", "PART B", "PART C", "PART-A", "PART-B", "PART-C"])
                is_signatures = any("COURSE INSTRUCTOR" in " ".join(clean_markdown(c).strip() for c in row).upper() for row in data)
                is_blooms_table = num_cols == 2 and any("BLOOMS LEVEL" in " ".join(clean_markdown(c).strip() for c in row).upper() for row in data)
                is_question_table = any("QUESTION" in " ".join(clean_markdown(c).strip() for c in row).upper() for row in data)

                if is_reg_no_table:
                    # 1 label + 16 boxes
                    table = doc.add_table(rows=num_rows, cols=num_cols)
                    box_w = Inches(0.18) if (num_cols - 1) >= 14 else Inches(0.24)
                    col_widths = [Inches(0.8)] + [box_w] * (num_cols - 1)
                    
                    for r_idx, row in enumerate(data):
                        for c_idx, cell_value in enumerate(row):
                            if c_idx < num_cols:
                                cell = table.cell(r_idx, c_idx)
                                cell.text = clean_markdown(cell_value)
                                cell.width = col_widths[c_idx]
                                tcPr = cell._tc.get_or_add_tcPr()
                                tcW = parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(col_widths[c_idx].pt * 20)}" w:type="dxa"/>')
                                tcPr.append(tcW)
                                p = cell.paragraphs[0]
                                p.paragraph_format.space_before = Pt(1)
                                p.paragraph_format.space_after = Pt(1)
                                run = p.runs[0] if p.runs else p.add_run()
                                run.font.name = "Arial"
                                run.font.size = Pt(8.5)
                                if c_idx == 0:
                                    run.bold = True
                                    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
                                else:
                                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER

                    apply_word_table_styling(table, col_widths, align=WD_TABLE_ALIGNMENT.RIGHT)

                elif is_college_header:
                    table = doc.add_table(rows=num_rows, cols=2)
                    col_widths = [Inches(5.8), Inches(1.4)]
                    for r_idx, row in enumerate(data):
                        c0 = clean_markdown(row[0]) if len(row) > 0 else ""
                        c1 = clean_markdown(row[1]) if len(row) > 1 else ""
                        cell0 = table.cell(r_idx, 0)
                        cell1 = table.cell(r_idx, 1)
                        cell0.text = c0
                        cell1.text = c1
                        for i, cell in enumerate([cell0, cell1]):
                            cell.width = col_widths[i]
                            tcPr = cell._tc.get_or_add_tcPr()
                            tcW = parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(col_widths[i].pt * 20)}" w:type="dxa"/>')
                            tcPr.append(tcW)
                            p = cell.paragraphs[0]
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            p.paragraph_format.space_before = Pt(2.5)
                            p.paragraph_format.space_after = Pt(2.5)
                            run = p.runs[0] if p.runs else p.add_run()
                            run.font.name = "Arial"
                            run.font.bold = True
                            run.font.size = Pt(9.5) if i == 0 else Pt(11)

                    apply_word_table_styling(table, col_widths, align=WD_TABLE_ALIGNMENT.CENTER)

                elif is_metadata_table:
                    table = doc.add_table(rows=num_rows, cols=4)
                    col_widths = [Inches(1.85), Inches(2.45), Inches(1.1), Inches(1.8)]
                    for r_idx, row in enumerate(data):
                        if r_idx == 0:
                            first_cell = table.cell(0, 0)
                            for c_idx in range(1, 4):
                                first_cell.merge(table.cell(0, c_idx))
                            first_cell.text = clean_markdown(row[0])
                            first_cell.width = Inches(7.2)
                            tcPr = first_cell._tc.get_or_add_tcPr()
                            tcW = parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(Inches(7.2).pt * 20)}" w:type="dxa"/>')
                            tcPr.append(tcW)
                            p = first_cell.paragraphs[0]
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            p.paragraph_format.space_before = Pt(2.5)
                            p.paragraph_format.space_after = Pt(2.5)
                            run = p.runs[0] if p.runs else p.add_run()
                            run.font.name = "Arial"
                            run.font.bold = True
                            run.font.size = Pt(9.5)
                        else:
                            for c_idx in range(4):
                                cell_val = clean_markdown(row[c_idx]) if c_idx < len(row) else ""
                                cell = table.cell(r_idx, c_idx)
                                cell.text = cell_val
                                cell.width = col_widths[c_idx]
                                tcPr = cell._tc.get_or_add_tcPr()
                                tcW = parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(col_widths[c_idx].pt * 20)}" w:type="dxa"/>')
                                tcPr.append(tcW)
                                p = cell.paragraphs[0]
                                p.paragraph_format.space_before = Pt(1.5)
                                p.paragraph_format.space_after = Pt(1.5)
                                run = p.runs[0] if p.runs else p.add_run()
                                run.font.name = "Arial"
                                run.font.size = Pt(8.5)
                                if c_idx in [0, 2]:
                                    run.bold = True
                                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT
                                elif c_idx == 1 and r_idx == 3:
                                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                elif c_idx == 3:
                                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                else:
                                    p.alignment = WD_ALIGN_PARAGRAPH.LEFT

                    apply_word_table_styling(table, col_widths, align=WD_TABLE_ALIGNMENT.CENTER)

                elif is_part_header:
                    table = doc.add_table(rows=num_rows, cols=2)
                    col_widths = [Inches(5.4), Inches(1.8)]
                    for r_idx, row in enumerate(data):
                        c0 = clean_markdown(row[0]) if len(row) > 0 else ""
                        c1 = clean_markdown(row[1]) if len(row) > 1 else ""
                        cell0 = table.cell(r_idx, 0)
                        cell1 = table.cell(r_idx, 1)
                        cell0.text = c0
                        cell1.text = c1
                        for i, cell in enumerate([cell0, cell1]):
                            cell.width = col_widths[i]
                            tcPr = cell._tc.get_or_add_tcPr()
                            tcW = parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(col_widths[i].pt * 20)}" w:type="dxa"/>')
                            tcPr.append(tcW)
                            p = cell.paragraphs[0]
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            p.paragraph_format.space_before = Pt(2)
                            p.paragraph_format.space_after = Pt(2)
                            run = p.runs[0] if p.runs else p.add_run()
                            run.font.name = "Arial"
                            run.font.bold = True
                            run.font.size = Pt(9.5)

                    apply_word_table_styling(table, col_widths, align=WD_TABLE_ALIGNMENT.CENTER)

                elif is_signatures:
                    table = doc.add_table(rows=num_rows, cols=4)
                    col_widths = [Inches(1.8), Inches(1.8), Inches(1.8), Inches(1.8)]
                    for r_idx, row in enumerate(data):
                        for c_idx in range(4):
                            cell = table.cell(r_idx, c_idx)
                            cell.width = col_widths[c_idx]
                            tcPr = cell._tc.get_or_add_tcPr()
                            tcW = parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(col_widths[c_idx].pt * 20)}" w:type="dxa"/>')
                            tcPr.append(tcW)
                            p = cell.paragraphs[0]
                            if r_idx == 0:
                                cell.text = clean_markdown(row[c_idx]) if c_idx < len(row) else ""
                                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                p.paragraph_format.space_before = Pt(2)
                                p.paragraph_format.space_after = Pt(2)
                                run = p.runs[0] if p.runs else p.add_run()
                                run.font.name = "Arial"
                                run.font.bold = True
                                run.font.size = Pt(8.5)
                                shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F1F5F9"/>')
                                cell._tc.get_or_add_tcPr().append(shd)
                            else:
                                cell.text = ""
                                p.paragraph_format.space_before = Pt(14)
                                p.paragraph_format.space_after = Pt(14)

                    apply_word_table_styling(table, col_widths, align=WD_TABLE_ALIGNMENT.CENTER)

                elif is_blooms_table:
                    table = doc.add_table(rows=num_rows, cols=2)
                    col_widths = [Inches(1.9), Inches(1.0)]
                    for r_idx, row in enumerate(data):
                        c0 = clean_markdown(row[0]) if len(row) > 0 else ""
                        c1 = clean_markdown(row[1]) if len(row) > 1 else ""
                        cell0 = table.cell(r_idx, 0)
                        cell1 = table.cell(r_idx, 1)
                        cell0.text = c0
                        cell1.text = c1
                        for i, cell in enumerate([cell0, cell1]):
                            cell.width = col_widths[i]
                            tcPr = cell._tc.get_or_add_tcPr()
                            tcW = parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(col_widths[i].pt * 20)}" w:type="dxa"/>')
                            tcPr.append(tcW)
                            p = cell.paragraphs[0]
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            p.paragraph_format.space_before = Pt(1.5)
                            p.paragraph_format.space_after = Pt(1.5)
                            run = p.runs[0] if p.runs else p.add_run()
                            run.font.name = "Arial"
                            run.font.size = Pt(8.5)
                            if r_idx == 0:
                                run.bold = True
                                shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F1F5F9"/>')
                                cell._tc.get_or_add_tcPr().append(shd)

                    apply_word_table_styling(table, col_widths, align=WD_TABLE_ALIGNMENT.CENTER)

                elif is_question_table or num_cols == 6:
                    table = doc.add_table(rows=num_rows, cols=6)
                    # S.No (0.5), Question (4.6), Blooms (0.6), CO (0.5), PO (0.45), Marks (0.55) -> Total 7.2 inches
                    col_widths = [Inches(0.5), Inches(4.6), Inches(0.6), Inches(0.5), Inches(0.45), Inches(0.55)]
                    
                    for r_idx, row in enumerate(data):
                        row_text = "".join(clean_markdown(c).strip() for c in row)
                        is_or_row = row_text.upper() in ["OR", "(OR)", "**OR**", "OR:"]
                        
                        if is_or_row:
                            first_cell = table.cell(r_idx, 0)
                            for c_idx in range(1, 6):
                                first_cell.merge(table.cell(r_idx, c_idx))
                            first_cell.text = "OR"
                            first_cell.width = Inches(7.2)
                            tcPr = first_cell._tc.get_or_add_tcPr()
                            tcW = parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(Inches(7.2).pt * 20)}" w:type="dxa"/>')
                            tcPr.append(tcW)
                            p = first_cell.paragraphs[0]
                            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                            p.paragraph_format.space_before = Pt(2)
                            p.paragraph_format.space_after = Pt(2)
                            run = p.runs[0] if p.runs else p.add_run()
                            run.font.name = "Arial"
                            run.font.bold = True
                            run.font.size = Pt(9)
                            shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F8FAFC"/>')
                            first_cell._tc.get_or_add_tcPr().append(shd)
                        else:
                            for c_idx in range(6):
                                cell_val = clean_markdown(row[c_idx]) if c_idx < len(row) else ""
                                cell = table.cell(r_idx, c_idx)
                                cell.text = cell_val
                                cell.width = col_widths[c_idx]
                                tcPr = cell._tc.get_or_add_tcPr()
                                tcW = parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(col_widths[c_idx].pt * 20)}" w:type="dxa"/>')
                                tcPr.append(tcW)
                                p = cell.paragraphs[0]
                                p.paragraph_format.space_before = Pt(1.5)
                                p.paragraph_format.space_after = Pt(1.5)
                                run = p.runs[0] if p.runs else p.add_run()
                                run.font.name = "Arial"
                                run.font.size = Pt(8.5)
                                
                                if r_idx == 0:
                                    run.bold = True
                                    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                    shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F1F5F9"/>')
                                    cell._tc.get_or_add_tcPr().append(shd)
                                else:
                                    if c_idx in [0, 2, 3, 4, 5]:
                                        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                    else:
                                        p.alignment = WD_ALIGN_PARAGRAPH.LEFT

                    apply_word_table_styling(table, col_widths, align=WD_TABLE_ALIGNMENT.CENTER)

                else:
                    table = doc.add_table(rows=num_rows, cols=num_cols)
                    if num_cols == 3:
                        col_widths = [Inches(1.2), Inches(5.0), Inches(1.0)]
                    elif num_cols == 2:
                        col_widths = [Inches(5.4), Inches(1.8)]
                    elif num_cols == 4:
                        col_widths = [Inches(1.8), Inches(1.8), Inches(1.8), Inches(1.8)]
                    else:
                        col_widths = [Inches(7.2 / num_cols)] * num_cols

                    for r_idx, row in enumerate(data):
                        for c_idx in range(num_cols):
                            cell_val = clean_markdown(row[c_idx]) if c_idx < len(row) else ""
                            cell = table.cell(r_idx, c_idx)
                            cell.text = cell_val
                            cell.width = col_widths[c_idx]
                            tcPr = cell._tc.get_or_add_tcPr()
                            tcW = parse_xml(f'<w:tcW {nsdecls("w")} w:w="{int(col_widths[c_idx].pt * 20)}" w:type="dxa"/>')
                            tcPr.append(tcW)
                            p = cell.paragraphs[0]
                            p.paragraph_format.space_before = Pt(1.5)
                            p.paragraph_format.space_after = Pt(1.5)
                            run = p.runs[0] if p.runs else p.add_run()
                            run.font.name = "Arial"
                            run.font.size = Pt(8.5)
                            if r_idx == 0:
                                run.bold = True
                                p.alignment = WD_ALIGN_PARAGRAPH.CENTER
                                shd = parse_xml(f'<w:shd {nsdecls("w")} w:fill="F1F5F9"/>')
                                cell._tc.get_or_add_tcPr().append(shd)

                    apply_word_table_styling(table, col_widths, align=WD_TABLE_ALIGNMENT.CENTER)

                # Add a micro space after table
                p_spacer = doc.add_paragraph()
                p_spacer.paragraph_format.space_before = Pt(0)
                p_spacer.paragraph_format.space_after = Pt(2)
                p_spacer.paragraph_format.line_spacing = Pt(2)

            elif block_type == 'text':
                lines = data.split('\n')
                for line in lines:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    
                    if stripped.startswith('# '):
                        h = doc.add_heading(clean_markdown(stripped[2:]), level=1)
                        h.alignment = WD_ALIGN_PARAGRAPH.CENTER
                    elif stripped.startswith('## '):
                        h = doc.add_heading(clean_markdown(stripped[3:]), level=2)
                        h.alignment = WD_ALIGN_PARAGRAPH.LEFT
                    elif stripped.startswith('### '):
                        h = doc.add_heading(clean_markdown(stripped[4:]), level=3)
                    elif stripped.startswith('PART-') or stripped.startswith('PART -') or 'PART-' in stripped:
                        p = doc.add_paragraph()
                        run = p.add_run(clean_markdown(stripped))
                        run.bold = True
                        run.font.size = Pt(11)
                        run.font.color.rgb = RGBColor(0, 0, 0)
                    elif stripped.startswith('==') or stripped.startswith('--'):
                        p = doc.add_paragraph()
                        p.paragraph_format.space_before = Pt(3)
                        p.paragraph_format.space_after = Pt(3)
                    else:
                        p = doc.add_paragraph()
                        parts = re.split(r'(\*\*.*?\*\*)', stripped)
                        for pt in parts:
                            if pt.startswith('**') and pt.endswith('**'):
                                r = p.add_run(pt[2:-2])
                                r.bold = True
                            else:
                                r = p.add_run(pt)
                            r.font.name = "Arial"
                            r.font.size = Pt(10)

        doc.save(filepath)
        return filepath

    @staticmethod
    def export_to_pdf(content: str, filename: str, exam_details: dict = None) -> str:
        Config.setup_dirs()
        filepath = os.path.join(Config.OUTPUT_DIR, f"{filename}.pdf")
        doc = SimpleDocTemplate(
            filepath,
            pagesize=A4,
            leftMargin=36,
            rightMargin=36,
            topMargin=36,
            bottomMargin=36
        )

        styles = getSampleStyleSheet()
        
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=15,
            alignment=1,
            textColor=colors.HexColor("#0f172a"),
            spaceAfter=3
        )
        
        section_style = ParagraphStyle(
            'CustomSection',
            parent=styles['Heading2'],
            fontName='Helvetica-Bold',
            fontSize=10,
            leading=13,
            textColor=colors.HexColor("#1e293b"),
            spaceBefore=6,
            spaceAfter=3
        )
        
        body_style = ParagraphStyle(
            'CustomBody',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=9,
            leading=12,
            textColor=colors.HexColor("#1e293b"),
            spaceAfter=2
        )
        
        table_cell_style = ParagraphStyle(
            'TableCell',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=11,
            textColor=colors.HexColor("#000000")
        )

        table_cell_center_style = ParagraphStyle(
            'TableCellCenter',
            parent=styles['Normal'],
            fontName='Helvetica',
            fontSize=8.5,
            leading=11,
            alignment=1,
            textColor=colors.HexColor("#000000")
        )
        
        table_header_style = ParagraphStyle(
            'TableHeader',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=8.5,
            leading=11,
            alignment=1,
            textColor=colors.HexColor("#000000")
        )

        college_main_style = ParagraphStyle(
            'CollegeMain',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9.5,
            leading=13,
            alignment=1,
            textColor=colors.HexColor("#000000")
        )

        dept_badge_style = ParagraphStyle(
            'DeptBadge',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=12,
            leading=15,
            alignment=1,
            textColor=colors.HexColor("#000000")
        )

        assessment_title_style = ParagraphStyle(
            'AssessmentTitle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=10,
            leading=13,
            alignment=1,
            textColor=colors.HexColor("#000000")
        )

        part_header_style = ParagraphStyle(
            'PartHeaderStyle',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9.5,
            leading=12,
            alignment=1,
            textColor=colors.HexColor("#000000")
        )

        or_centered_style = ParagraphStyle(
            'OrCentered',
            parent=styles['Normal'],
            fontName='Helvetica-Bold',
            fontSize=9.5,
            leading=12,
            alignment=1,
            textColor=colors.HexColor("#000000")
        )

        elements = []
        blocks = parse_markdown_tables(content)

        for block_type, data in blocks:
            if block_type == 'table':
                if not data:
                    continue
                num_cols = max(len(row) for row in data)
                num_rows = len(data)
                
                first_row_text = " ".join(clean_markdown(c).strip() for c in data[0])
                is_reg_no_table = "REG NO" in first_row_text.upper() or (num_cols >= 10 and num_rows == 1)
                is_college_header = "K.S. RANGASAMY" in first_row_text.upper() or "COLLEGE OF TECHNOLOGY" in first_row_text.upper()
                is_metadata_table = any("PROGRAMME & BRANCH" in " ".join(clean_markdown(c).strip() for c in row).upper() for row in data)
                is_part_header = num_cols == 2 and any(part_kw in first_row_text.upper() for part_kw in ["PART A", "PART B", "PART C", "PART-A", "PART-B", "PART-C"])
                is_signatures = any("COURSE INSTRUCTOR" in " ".join(clean_markdown(c).strip() for c in row).upper() for row in data)

                table_data = []
                extra_styles = []

                if is_reg_no_table:
                    # Right-aligned Reg No table
                    for r_idx, row in enumerate(data):
                        table_row = []
                        for c_idx in range(num_cols):
                            cell_val = row[c_idx] if c_idx < len(row) else ""
                            if c_idx == 0:
                                table_row.append(safe_paragraph(f"<b>{clean_markdown(cell_val)}</b>", table_header_style))
                            else:
                                table_row.append(safe_paragraph(clean_markdown(cell_val), table_cell_center_style))
                        table_data.append(table_row)
                    
                    col_widths = [48] + [14] * (num_cols - 1)
                    t_style = [
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('INNERGRID', (1, 0), (-1, -1), 0.75, colors.black),
                        ('BOX', (1, 0), (-1, -1), 0.75, colors.black),
                        ('TOPPADDING', (0, 0), (-1, -1), 2),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 2),
                        ('LEFTPADDING', (0, 0), (-1, -1), 1),
                        ('RIGHTPADDING', (0, 0), (-1, -1), 1),
                    ]
                    t = Table(table_data, colWidths=col_widths, hAlign='RIGHT')
                    t.setStyle(TableStyle(t_style))
                    elements.append(t)
                    elements.append(Spacer(1, 3))
                    continue

                elif is_college_header:
                    # 2-column College Header
                    for r_idx, row in enumerate(data):
                        c0 = row[0] if len(row) > 0 else ""
                        c1 = row[1] if len(row) > 1 else ""
                        table_data.append([
                            safe_paragraph(c0, college_main_style),
                            safe_paragraph(c1, dept_badge_style)
                        ])
                    col_widths = [422, 100]
                    t_style = [
                        ('ALIGN', (0, 0), (0, -1), 'CENTER'),
                        ('ALIGN', (1, 0), (1, -1), 'CENTER'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('INNERGRID', (0, 0), (-1, -1), 0.75, colors.black),
                        ('BOX', (0, 0), (-1, -1), 0.75, colors.black),
                        ('TOPPADDING', (0, 0), (-1, -1), 4),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
                    ]
                    t = Table(table_data, colWidths=col_widths, hAlign='CENTER')
                    t.setStyle(TableStyle(t_style))
                    elements.append(t)
                    elements.append(Spacer(1, 2))
                    continue

                elif is_metadata_table:
                    # 4-column Metadata Table with SPAN on Row 0
                    for r_idx, row in enumerate(data):
                        if r_idx == 0:
                            c_title = clean_markdown(row[0]) if len(row) > 0 else "Continuous Assessment Test"
                            table_row = [safe_paragraph(c_title, assessment_title_style)] + [safe_paragraph("", table_cell_style)] * (num_cols - 1)
                            table_data.append(table_row)
                            extra_styles.append(('SPAN', (0, 0), (-1, 0)))
                            extra_styles.append(('ALIGN', (0, 0), (-1, 0), 'CENTER'))
                        else:
                            table_row = []
                            for c_idx in range(num_cols):
                                cell_val = clean_markdown(row[c_idx]) if c_idx < len(row) else ""
                                if c_idx in [0, 2]:
                                    table_row.append(safe_paragraph(f"<b>{cell_val}</b>", table_cell_style))
                                elif c_idx == 1 and r_idx == 3: # Max marks
                                    table_row.append(safe_paragraph(cell_val, table_cell_center_style))
                                elif c_idx == 3: # Semester, Date, Duration
                                    table_row.append(safe_paragraph(cell_val, table_cell_center_style))
                                else:
                                    table_row.append(safe_paragraph(cell_val, table_cell_style))
                            table_data.append(table_row)

                    col_widths = [135, 175, 75, 137]
                    t_style = [
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('INNERGRID', (0, 0), (-1, -1), 0.75, colors.black),
                        ('BOX', (0, 0), (-1, -1), 0.75, colors.black),
                        ('TOPPADDING', (0, 0), (-1, -1), 3),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                        ('LEFTPADDING', (0, 0), (-1, -1), 4),
                        ('RIGHTPADDING', (0, 0), (-1, -1), 4),
                    ] + extra_styles
                    t = Table(table_data, colWidths=col_widths, hAlign='CENTER')
                    t.setStyle(TableStyle(t_style))
                    elements.append(t)
                    elements.append(Spacer(1, 4))
                    continue

                elif is_part_header:
                    # 2-column Part Header Bar (e.g. PART A | 10x2=20 Marks)
                    for r_idx, row in enumerate(data):
                        c0 = row[0] if len(row) > 0 else ""
                        c1 = row[1] if len(row) > 1 else ""
                        table_data.append([
                            safe_paragraph(c0, part_header_style),
                            safe_paragraph(c1, part_header_style)
                        ])
                    col_widths = [390, 132]
                    t_style = [
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('INNERGRID', (0, 0), (-1, -1), 0.75, colors.black),
                        ('BOX', (0, 0), (-1, -1), 0.75, colors.black),
                        ('TOPPADDING', (0, 0), (-1, -1), 3),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 3),
                    ]
                    t = Table(table_data, colWidths=col_widths, hAlign='CENTER')
                    t.setStyle(TableStyle(t_style))
                    elements.append(t)
                    elements.append(Spacer(1, 2))
                    continue

                elif is_signatures:
                    # Signatures table: Row 0 headers, Row 1 empty with ample space for signing
                    for r_idx, row in enumerate(data):
                        table_row = []
                        for c_idx in range(num_cols):
                            if r_idx == 0:
                                cell_val = clean_markdown(row[c_idx]) if c_idx < len(row) else ""
                                table_row.append(safe_paragraph(cell_val, table_header_style))
                            else:
                                table_row.append(safe_paragraph("", table_cell_center_style))
                        table_data.append(table_row)

                    col_widths = [130, 130, 130, 132]
                    t_style = [
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('INNERGRID', (0, 0), (-1, -1), 0.75, colors.black),
                        ('BOX', (0, 0), (-1, -1), 0.75, colors.black),
                        ('TOPPADDING', (0, 0), (-1, 0), 3),
                        ('BOTTOMPADDING', (0, 0), (-1, 0), 3),
                        ('TOPPADDING', (0, 1), (-1, -1), 16),
                        ('BOTTOMPADDING', (0, 1), (-1, -1), 16),
                    ]
                    t = Table(table_data, colWidths=col_widths, hAlign='CENTER')
                    t.setStyle(TableStyle(t_style))
                    elements.append(t)
                    elements.append(Spacer(1, 4))
                    continue

                else:
                    is_question_table = any("QUESTION" in " ".join(clean_markdown(c).strip() for c in row).upper() for row in data)
                    is_blooms_table = num_cols == 2 and any("BLOOMS LEVEL" in " ".join(clean_markdown(c).strip() for c in row).upper() for row in data)
                    
                    for r_idx, row in enumerate(data):
                        row_text = "".join(clean_markdown(c).strip() for c in row)
                        is_or_row = row_text.upper() in ["OR", "(OR)", "**OR**", "OR:"]
                        
                        if is_or_row and num_cols > 1:
                            table_row = [safe_paragraph("<b>OR</b>", or_centered_style)] + [safe_paragraph("", table_cell_style)] * (num_cols - 1)
                            table_data.append(table_row)
                            extra_styles.append(('SPAN', (0, r_idx), (-1, r_idx)))
                            extra_styles.append(('ALIGN', (0, r_idx), (-1, r_idx), 'CENTER'))
                            extra_styles.append(('BACKGROUND', (0, r_idx), (-1, r_idx), colors.HexColor("#f8fafc")))
                        else:
                            table_row = []
                            for c_idx in range(num_cols):
                                cell_val = row[c_idx] if c_idx < len(row) else ""
                                if r_idx == 0:
                                    c_style = table_header_style
                                elif is_blooms_table:
                                    c_style = table_cell_center_style
                                elif is_question_table or num_cols == 6:
                                    c_style = table_cell_center_style if c_idx in [0, 2, 3, 4, 5] else table_cell_style
                                else:
                                    c_style = table_cell_style
                                table_row.append(safe_paragraph(cell_val, c_style))
                            table_data.append(table_row)

                    if is_blooms_table:
                        col_widths = [130, 70]
                    elif is_question_table or num_cols == 6:
                        col_widths = [36, 336, 44, 34, 30, 42]
                    elif num_cols == 2:
                        col_widths = [390, 132]
                    elif num_cols == 3:
                        col_widths = [75, 377, 70]
                    elif num_cols == 4:
                        col_widths = [130, 130, 130, 132]
                    else:
                        w = 522 / num_cols
                        col_widths = [w] * num_cols

                    base_table_styles = [
                        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
                        ('TEXTCOLOR', (0, 0), (-1, 0), colors.black),
                        ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                        ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
                        ('INNERGRID', (0, 0), (-1, -1), 0.75, colors.black),
                        ('BOX', (0, 0), (-1, -1), 0.75, colors.black),
                        ('TOPPADDING', (0, 0), (-1, -1), 2.5),
                        ('BOTTOMPADDING', (0, 0), (-1, -1), 2.5),
                        ('LEFTPADDING', (0, 0), (-1, -1), 3),
                        ('RIGHTPADDING', (0, 0), (-1, -1), 3),
                    ] + extra_styles

                    t = Table(table_data, colWidths=col_widths, repeatRows=1, hAlign='CENTER')
                    t.setStyle(TableStyle(base_table_styles))
                    elements.append(t)
                    elements.append(Spacer(1, 3))

            elif block_type == 'text':
                lines = data.split('\n')
                for line in lines:
                    stripped = line.strip()
                    if not stripped:
                        continue
                    
                    if stripped.startswith('# '):
                        elements.append(safe_paragraph(stripped[2:], title_style))
                    elif stripped.startswith('## '):
                        elements.append(safe_paragraph(stripped[3:], section_style))
                    elif stripped.startswith('### '):
                        elements.append(safe_paragraph(stripped[4:], section_style))
                    elif stripped.startswith('PART-') or stripped.startswith('PART -') or 'PART-' in stripped:
                        elements.append(safe_paragraph(f"<b>{stripped}</b>", section_style))
                    elif stripped.startswith('===') or stripped.startswith('---'):
                        elements.append(HRFlowable(width="100%", thickness=0.75, color=colors.HexColor("#94a3b8"), spaceBefore=2, spaceAfter=2))
                    else:
                        elements.append(safe_paragraph(stripped, body_style))

        doc.build(elements)
        return filepath

    @classmethod
    def export_all(cls, paper_content, answer_content, exam_details: dict = None):
        if exam_details is None:
            exam_details = {}
            
        course = exam_details.get("course_name") or exam_details.get("subject") or "Exam"
        course_code = exam_details.get("course_code") or ""
        assessment = exam_details.get("assessment_type") or "CAT"
        
        safe_course = re.sub(r'[^a-zA-Z0-9_-]', '_', f"{course_code}_{course}_{assessment}").strip('_')
        
        paper_prefix = f"{safe_course}_Question_Paper"
        answer_prefix = f"{safe_course}_Answer_Key"
        
        paper_content = extract_raw_string(paper_content)
        answer_content = extract_raw_string(answer_content)
        
        files = {
            "paper_txt": cls.export_to_txt(paper_content, paper_prefix),
            "paper_docx": cls.export_to_docx(paper_content, paper_prefix, exam_details),
            "paper_pdf": cls.export_to_pdf(paper_content, paper_prefix, exam_details),
            "answer_txt": cls.export_to_txt(answer_content, answer_prefix),
            "answer_docx": cls.export_to_docx(answer_content, answer_prefix, exam_details),
            "answer_pdf": cls.export_to_pdf(answer_content, answer_prefix, exam_details)
        }
        return files

    @classmethod
    def export_evaluation_report(cls, report_content: str, student_name: str = "Student", roll_no: str = ""):
        safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', f"Evaluation_Report_{student_name}_{roll_no}").strip('_')
        report_content = extract_raw_string(report_content)
        return {
            "report_docx": cls.export_to_docx(report_content, safe_name),
            "report_pdf": cls.export_to_pdf(report_content, safe_name)
        }

