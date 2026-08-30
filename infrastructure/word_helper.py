import pandas as pd
# pyrefly: ignore [missing-import]
from docx.enum.section import WD_SECTION, WD_ORIENT
# pyrefly: ignore [missing-import]
from docx.shared import Pt, Mm, RGBColor
# pyrefly: ignore [missing-import]
from docx.oxml import OxmlElement
# pyrefly: ignore [missing-import]
from docx.oxml.ns import qn

def set_cell_background(cell, color):
    tcPr = cell._tc.get_or_add_tcPr()
    for shd in tcPr.findall(qn('w:shd')):
        tcPr.remove(shd)
    shading_elm = OxmlElement('w:shd')
    shading_elm.set(qn('w:val'), 'clear')
    shading_elm.set(qn('w:color'), 'auto')
    shading_elm.set(qn('w:fill'), color)
    tcPr.append(shading_elm)

def format_currency(val):
    try:
        if pd.isna(val) or val == "" or val is None:
            return "0"
        return f"{int(float(val)):,}".replace(',', '.')
    except:
        return str(val)

def append_excel_layout_to_docx(doc, df_a, df_b, df_c, alamat_map, build_detail_row):
    # 1. Bersihkan paragraf kosong / section break berlebih di akhir template agar tabel langsung menempel di bawah Customer Account
    body = doc.element.body
    tables = [el for el in body if el.tag.endswith('tbl')]
    if tables:
        last_tbl = tables[-1]
        last_tbl_idx = body.index(last_tbl)
        for el in list(body[last_tbl_idx + 1:]):
            if el.tag.endswith('p'):
                p_text = "".join(el.itertext()).strip()
                if not p_text:
                    body.remove(el)

    # 2. Pastikan section terakhir adalah Landscape dengan margin yang pas
    if len(doc.sections) == 1:
        new_section = doc.add_section(WD_SECTION.NEW_PAGE)
        new_section.orientation = WD_ORIENT.LANDSCAPE
        # Swap width and height for landscape layout
        new_width = doc.sections[0].page_height
        new_height = doc.sections[0].page_width
        new_section.page_width = new_width
        new_section.page_height = new_height
        last_section = new_section
    else:
        last_section = doc.sections[-1]
        last_section.orientation = WD_ORIENT.LANDSCAPE
        if last_section.page_width < last_section.page_height:
            w = last_section.page_width
            h = last_section.page_height
            last_section.page_width = h
            last_section.page_height = w

    last_section.top_margin = Mm(10)
    last_section.bottom_margin = Mm(10)
    last_section.left_margin = Mm(5)
    last_section.right_margin = Mm(5)
    
    # 3. Pastikan Header hanya muncul di Halaman 2 (halaman pertama lampiran), halaman selanjutnya (3, 4, dst.) tidak ada header
    sectPr_last = last_section._sectPr
    for hr in sectPr_last.findall(qn('w:headerReference')):
        if hr.get(qn('w:type')) == 'default':
            hr.set(qn('w:type'), 'first')
    if sectPr_last.find(qn('w:titlePg')) is None:
        titlePg = OxmlElement('w:titlePg')
        sectPr_last.append(titlePg)

    headers = ["NO", "NO_ORDER", "LAYANAN", "BW_MBPS", "OTC", "MRC", "SID", "NO_INTERNET", "TANGGAL_AKTIVASI", "TAGIHAN_OTC", "RECURRING_RAPEL", "ADD_ON", "SUB_TOTAL", "LOKASI", "ALAMAT", "BULAN", "KETERANGAN"]
    
    def add_styled_table(title, df_part, is_empty_forced=False):
        p = doc.add_paragraph()
        p.add_run(title).bold = True
        
        table = doc.add_table(rows=1, cols=len(headers))
        table.style = 'Table Grid'
        table.autofit = True
        table.allow_autofit = True
        
        # Force table to span 100% of the page width
        tblPr = table._tbl.tblPr
        tblW = OxmlElement('w:tblW')
        tblW.set(qn('w:w'), '5000') # 5000 pct = 100%
        tblW.set(qn('w:type'), 'pct')
        tblPr.append(tblW)
        
        def set_row_widths(row_cells):
            # Terapkan lebar spesifik yang ringkas untuk seluruh 17 kolom agar pas dalam 1 halaman Landscape
            col_widths = [
                Mm(5),   # NO
                Mm(24),  # NO_ORDER
                Mm(15),  # LAYANAN
                Mm(8),   # BW_MBPS
                Mm(12),  # OTC
                Mm(12),  # MRC
                Mm(16),  # SID
                Mm(18),  # NO_INTERNET
                Mm(16),  # TANGGAL_AKTIVASI
                Mm(13),  # TAGIHAN_OTC
                Mm(15),  # RECURRING_RAPEL
                Mm(8),   # ADD_ON
                Mm(15),  # SUB_TOTAL
                Mm(12),  # LOKASI
                Mm(40),  # ALAMAT
                Mm(10),  # BULAN
                Mm(23)   # KETERANGAN
            ]
            for idx, cell in enumerate(row_cells):
                cell.width = col_widths[idx]
        
        # Header
        hdr_cells = table.rows[0].cells
        set_row_widths(hdr_cells)
        for i, header in enumerate(headers):
            hdr_cells[i].text = header
            set_cell_background(hdr_cells[i], "1F4E78")
            for paragraph in hdr_cells[i].paragraphs:
                for run in paragraph.runs:
                    run.font.color.rgb = RGBColor(255, 255, 255)
                    run.font.bold = True
                    run.font.size = Pt(5)
                    
        # Data
        sub_total_otc = 0
        sub_total_rec = 0
        sub_total_add = 0
        sub_total_all = 0
        
        if not df_part.empty and not is_empty_forced:
            for idx, (_, r) in enumerate(df_part.iterrows()):
                detail = build_detail_row(r, idx + 1, alamat_map)
                row_cells = table.add_row().cells
                set_row_widths(row_cells)
                for i, header in enumerate(headers):
                    val = detail.get(header, "")
                    if val is None: val = ""
                    if header in ["OTC", "MRC", "TAGIHAN_OTC", "RECURRING_RAPEL", "ADD_ON", "SUB_TOTAL"]:
                        val_str = format_currency(val)
                    elif header == "TANGGAL_AKTIVASI" and val != "":
                        try:
                            val_str = val.strftime("%d/%m/%Y")
                        except:
                            val_str = str(val)
                    elif header == "KETERANGAN":
                        val_str = ""
                    else:
                        val_str = str(val)
                        
                    row_cells[i].text = val_str
                    for paragraph in row_cells[i].paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(5)
                            
                # Calc subtotals
                try: sub_total_otc += float(detail.get("TAGIHAN_OTC") or 0)
                except: pass
                try: sub_total_rec += float(detail.get("RECURRING_RAPEL") or 0)
                except: pass
                try: sub_total_add += float(detail.get("ADD_ON") or 0)
                except: pass
                try: sub_total_all += float(detail.get("SUB_TOTAL") or 0)
                except: pass
        else:
            # 2 empty rows
            for _ in range(2):
                row_cells = table.add_row().cells
                set_row_widths(row_cells)
                for i in range(len(headers)):
                    row_cells[i].text = ""
                    for paragraph in row_cells[i].paragraphs:
                        for run in paragraph.runs:
                            run.font.size = Pt(5)
                            
        # Subtotal row (Yellow)
        row_cells = table.add_row().cells
        set_row_widths(row_cells)
        for i in range(len(headers)):
            set_cell_background(row_cells[i], "FFE699")
            if headers[i] == "TAGIHAN_OTC": row_cells[i].text = format_currency(sub_total_otc)
            elif headers[i] == "RECURRING_RAPEL": row_cells[i].text = format_currency(sub_total_rec)
            elif headers[i] == "ADD_ON": row_cells[i].text = format_currency(sub_total_add)
            elif headers[i] == "SUB_TOTAL": row_cells[i].text = format_currency(sub_total_all)
            else: row_cells[i].text = ""
            
            for paragraph in row_cells[i].paragraphs:
                for run in paragraph.runs:
                    run.font.bold = True
                    run.font.size = Pt(5)
                    
        doc.add_paragraph()
        return sub_total_otc, sub_total_rec, sub_total_add, sub_total_all

    # 1 baris spasi antara Customer Account dan Tabel Lampiran (A. Layanan Existing)
    spacer = doc.add_paragraph()
    spacer.paragraph_format.space_before = Pt(2)
    spacer.paragraph_format.space_after = Pt(2)

    tot_otc_a, tot_rec_a, tot_add_a, tot_all_a = add_styled_table("A. Layanan Existing", df_a)
    tot_otc_b, tot_rec_b, tot_add_b, tot_all_b = add_styled_table("B. Penambahan SSL Baru", df_b)
    tot_otc_c, tot_rec_c, tot_add_c, tot_all_c = add_styled_table("C. Rapel/Adjustment", df_c, is_empty_forced=(len(df_c)==0))

    # Grand Total
    p = doc.add_paragraph()
    p.add_run("JUMLAH").bold = True
    
    t_tot = doc.add_table(rows=2, cols=5)
    t_tot.style = 'Table Grid'
    t_tot.autofit = True
    t_tot.allow_autofit = True
    
    tblPr_tot = t_tot._tbl.tblPr
    tblW_tot = OxmlElement('w:tblW')
    tblW_tot.set(qn('w:w'), '5000')
    tblW_tot.set(qn('w:type'), 'pct')
    tblPr_tot.append(tblW_tot)
    
    # Headers for total
    h_cells = t_tot.rows[0].cells
    h_cells[0].text = "JUMLAH TOTAL (A+B+C)"
    h_cells[1].text = "TAGIHAN_OTC"
    h_cells[2].text = "RECURRING_RAPEL"
    h_cells[3].text = "ADD_ON"
    h_cells[4].text = "SUB_TOTAL"
    
    for i in range(5):
        set_cell_background(h_cells[i], "1F4E78")
        for paragraph in h_cells[i].paragraphs:
            for run in paragraph.runs:
                run.font.color.rgb = RGBColor(255, 255, 255)
                run.font.bold = True
                run.font.size = Pt(6)
                
    # Data for total
    r_cells = t_tot.rows[1].cells
    r_cells[0].text = ""
    r_cells[1].text = format_currency(tot_otc_a + tot_otc_b + tot_otc_c)
    r_cells[2].text = format_currency(tot_rec_a + tot_rec_b + tot_rec_c)
    r_cells[3].text = format_currency(tot_add_a + tot_add_b + tot_add_c)
    r_cells[4].text = format_currency(tot_all_a + tot_all_b + tot_all_c)
    
    for i in range(5):
        set_cell_background(r_cells[i], "FFE699")
        for paragraph in r_cells[i].paragraphs:
            for run in paragraph.runs:
                run.font.bold = True
                run.font.size = Pt(6)
                
    doc.add_paragraph()
    p_note = doc.add_paragraph()
    p_note.add_run("Note:\nLampiran BA Rekon ini akan menjadi dasar penagihan untuk bulan selanjutnya kecuali ada perubahan/deaktivasi layanan dan atau penambahan SSL barunya").font.size = Pt(8)
