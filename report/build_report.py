#!/usr/bin/env python3
"""Build the CNE417 report (DOCX then PDF) from a JSON content spec."""
import json, os, sys
from docx import Document
from docx.shared import Pt, Inches, RGBColor, Emu
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

SPEC = sys.argv[1] if len(sys.argv) > 1 else 'content.json'
OUT = sys.argv[2] if len(sys.argv) > 2 else 'CNE417_Report.docx'
BASE = os.path.dirname(os.path.abspath(SPEC))
spec = json.load(open(SPEC))

doc = Document()

# ---------- page + base styles ----------
sec = doc.sections[0]
sec.page_width = Inches(8.27); sec.page_height = Inches(11.69)   # A4
sec.left_margin = Inches(1.0); sec.right_margin = Inches(1.0)
sec.top_margin = Inches(0.95); sec.bottom_margin = Inches(0.9)

st = doc.styles['Normal']
st.font.name = 'Calibri'
st.font.size = Pt(11)
st.element.rPr.rFonts.set(qn('w:eastAsia'), 'Calibri')
pf = st.paragraph_format
pf.space_after = Pt(6); pf.line_spacing = 1.25
pf.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY


def shade(paragraph_or_cell, hexcolor):
    el = OxmlElement('w:shd')
    el.set(qn('w:val'), 'clear'); el.set(qn('w:color'), 'auto'); el.set(qn('w:fill'), hexcolor)
    if hasattr(paragraph_or_cell, '_p'):
        paragraph_or_cell._p.get_or_add_pPr().append(el)
    else:
        paragraph_or_cell._tc.get_or_add_tcPr().append(el)


def set_cell_borders(cell, sz=4, color='BFBFBF'):
    tcPr = cell._tc.get_or_add_tcPr()
    borders = OxmlElement('w:tcBorders')
    for edge in ('top', 'left', 'bottom', 'right'):
        el = OxmlElement('w:' + edge)
        el.set(qn('w:val'), 'single'); el.set(qn('w:sz'), str(sz))
        el.set(qn('w:space'), '0'); el.set(qn('w:color'), color)
        borders.append(el)
    tcPr.append(borders)


def add_page_number_footer(section, left_text):
    footer = section.footer
    p = footer.paragraphs[0]
    p.text = ''
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = p.add_run(left_text + '   |   ')
    run.font.size = Pt(8.5); run.font.color.rgb = RGBColor(0x60, 0x60, 0x60)
    fld = OxmlElement('w:fldSimple'); fld.set(qn('w:instr'), 'PAGE')
    r = OxmlElement('w:r'); rPr = OxmlElement('w:rPr')
    sz = OxmlElement('w:sz'); sz.set(qn('w:val'), '17'); rPr.append(sz)
    r.append(rPr); t = OxmlElement('w:t'); t.text = '1'; r.append(t); fld.append(r)
    p._p.append(fld)


# ---------- title page ----------
tp = spec['title_page']
for i in range(2):
    doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(tp['course']); r.bold = True; r.font.size = Pt(13); r.font.color.rgb = RGBColor(0x1F, 0x33, 0x55)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(tp['department']); r.font.size = Pt(11); r.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
p.paragraph_format.space_before = Pt(30)
r = p.add_run(tp['title']); r.bold = True; r.font.size = Pt(24); r.font.color.rgb = RGBColor(0x10, 0x25, 0x45)
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(tp['subtitle']); r.font.size = Pt(12.5); r.italic = True; r.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
for i in range(5):
    doc.add_paragraph()
tbl = doc.add_table(rows=0, cols=2)
tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
for k, v in tp['fields']:
    row = tbl.add_row().cells
    row[0].width = Inches(1.9); row[1].width = Inches(3.3)
    pk = row[0].paragraphs[0]; rk = pk.add_run(k); rk.bold = True; rk.font.size = Pt(11)
    pk.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    pv = row[1].paragraphs[0]; rv = pv.add_run(v); rv.font.size = Pt(11)
for i in range(6):
    doc.add_paragraph()
p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
r = p.add_run(tp['term']); r.font.size = Pt(10.5); r.font.color.rgb = RGBColor(0x55, 0x55, 0x55)
doc.add_page_break()

# ---------- contents ----------
doc.add_heading('Contents', level=1)
for line, lvl in spec.get('contents', []):
    p = doc.add_paragraph()
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.left_indent = Inches(0.0 if lvl == 1 else 0.28)
    r = p.add_run(line)
    r.font.size = Pt(10.5)
    r.bold = (lvl == 1)
doc.add_page_break()

# ---------- body ----------
fig_no = 0
tab_no = 0
for block in spec['body']:
    kind = block[0]
    if kind == 'h1':
        doc.add_page_break()
        h = doc.add_heading(block[1], level=1)
        for r in h.runs:
            r.font.size = Pt(17); r.font.color.rgb = RGBColor(0x10, 0x25, 0x45)
    elif kind == 'h2':
        h = doc.add_heading(block[1], level=2)
        h.paragraph_format.space_before = Pt(12)
        for r in h.runs:
            r.font.size = Pt(13); r.font.color.rgb = RGBColor(0x1F, 0x3A, 0x5F)
    elif kind == 'h3':
        h = doc.add_heading(block[1], level=3)
        h.paragraph_format.space_before = Pt(9)
        for r in h.runs:
            r.font.size = Pt(11.5); r.font.color.rgb = RGBColor(0x2B, 0x2B, 0x2B)
    elif kind == 'p':
        p = doc.add_paragraph(block[1])
    elif kind == 'lead':
        p = doc.add_paragraph()
        r = p.add_run(block[1]); r.italic = True; r.font.color.rgb = RGBColor(0x33, 0x33, 0x33)
    elif kind == 'bullets':
        for item in block[1]:
            p = doc.add_paragraph(item, style='List Bullet')
            p.paragraph_format.space_after = Pt(3)
    elif kind == 'numbers':
        for item in block[1]:
            p = doc.add_paragraph(item, style='List Number')
            p.paragraph_format.space_after = Pt(3)
    elif kind == 'code':
        for line in block[1].split('\n'):
            p = doc.add_paragraph()
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.space_before = Pt(0)
            p.paragraph_format.left_indent = Inches(0.22)
            p.paragraph_format.line_spacing = 1.0
            p.alignment = WD_ALIGN_PARAGRAPH.LEFT
            r = p.add_run(line if line else ' ')
            r.font.name = 'Consolas'; r.font.size = Pt(8.5)
            r._element.rPr.rFonts.set(qn('w:ascii'), 'Consolas')
            r._element.rPr.rFonts.set(qn('w:hAnsi'), 'Consolas')
            shade(p, 'F2F2F2')
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
    elif kind == 'figure':
        path, caption = block[1], block[2]
        width = block[3] if len(block) > 3 else 6.2
        fig_no += 1
        full = path if os.path.isabs(path) else os.path.join(BASE, path)
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(8); p.paragraph_format.space_after = Pt(2)
        if os.path.exists(full):
            p.add_run().add_picture(full, width=Inches(width))
        else:
            r = p.add_run('[missing image: %s]' % path); r.italic = True
        c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.CENTER
        c.paragraph_format.space_after = Pt(10)
        r = c.add_run('Figure %s  %s' % (caption[0], caption[1]))
        r.font.size = Pt(8.5); r.italic = True; r.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
    elif kind == 'table':
        headers, rows, caption = block[1], block[2], block[3]
        tab_no += 1
        c = doc.add_paragraph(); c.alignment = WD_ALIGN_PARAGRAPH.LEFT
        c.paragraph_format.space_before = Pt(8); c.paragraph_format.space_after = Pt(3)
        r = c.add_run('Table %s  %s' % (caption[0], caption[1]))
        r.font.size = Pt(8.5); r.italic = True; r.font.color.rgb = RGBColor(0x40, 0x40, 0x40)
        t = doc.add_table(rows=1, cols=len(headers))
        t.alignment = WD_TABLE_ALIGNMENT.CENTER
        hdr = t.rows[0].cells
        for i, h in enumerate(headers):
            hdr[i].text = ''
            p = hdr[i].paragraphs[0]
            r = p.add_run(h); r.bold = True; r.font.size = Pt(8.5)
            p.paragraph_format.space_after = Pt(1)
            shade(hdr[i], 'E7ECF3')
            set_cell_borders(hdr[i])
        for row in rows:
            cells = t.add_row().cells
            for i, v in enumerate(row):
                cells[i].text = ''
                p = cells[i].paragraphs[0]
                p.paragraph_format.space_after = Pt(1)
                p.paragraph_format.line_spacing = 1.0
                r = p.add_run(str(v)); r.font.size = Pt(8.5)
                set_cell_borders(cells[i])
        doc.add_paragraph().paragraph_format.space_after = Pt(2)
    elif kind == 'pagebreak':
        doc.add_page_break()

add_page_number_footer(sec, spec['title_page']['footer'])
doc.save(OUT)
print('wrote', OUT, os.path.getsize(OUT), 'bytes')
