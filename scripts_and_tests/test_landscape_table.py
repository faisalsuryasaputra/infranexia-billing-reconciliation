import pandas as pd
from docx import Document
from docx.shared import Pt, Mm
from docx.enum.section import WD_SECTION, WD_ORIENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn

def set_cell_background(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    # Remove existing shading if any
    for shd in tcPr.findall(qn('w:shd')):
        tcPr.remove(shd)
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:val'), 'clear')
    shading_elm.set(qn('w:color'), 'auto')
    shading_elm.set(qn('w:fill'), color)
    tcPr.append(shading_elm)

doc = Document()
doc.add_paragraph("First page Portrait")

new_section = doc.add_section(WD_SECTION.NEW_PAGE)
new_section.orientation = WD_ORIENT.LANDSCAPE
new_section.page_width, new_section.page_height = new_section.page_height, new_section.page_width
# Set smaller margins for Landscape
new_section.top_margin = Mm(10)
new_section.bottom_margin = Mm(10)
new_section.left_margin = Mm(10)
new_section.right_margin = Mm(10)

p = doc.add_paragraph()
p.add_run("A. Layanan Existing").bold = True

headers = ["NO", "NO_ORDER", "LAYANAN", "BW_MBPS", "OTC", "MRC", "SID", "NO_INTERNET", "TANGGAL", "TAGIHAN_OTC", "RAPEL", "ADD_ON", "SUB_TOTAL", "LOKASI", "ALAMAT", "BULAN", "KET"]
table = doc.add_table(rows=1, cols=len(headers))
table.style = 'Table Grid'

# Header
hdr_cells = table.rows[0].cells
for i, header in enumerate(headers):
    hdr_cells[i].text = header
    set_cell_background(hdr_cells[i], "1F4E78")
    for paragraph in hdr_cells[i].paragraphs:
        for run in paragraph.runs:
            run.font.color.rgb = docx.shared.RGBColor(255, 255, 255)
            run.font.bold = True
            run.font.size = Pt(6)

# Data row
row_cells = table.add_row().cells
for i in range(len(headers)):
    row_cells[i].text = f"Data {i}"
    for paragraph in row_cells[i].paragraphs:
        for run in paragraph.runs:
            run.font.size = Pt(6)

doc.save("test_landscape.docx")
print("Done")
