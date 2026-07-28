import sys
from datetime import datetime
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.drawing.image import Image as ExcelImage
import io

import dataframe_image as dfi
from docxtpl import DocxTemplate, InlineImage
from docx.shared import Mm, Pt

import datetime as dt
import zipfile
import os

# ---------- Konfigurasi ----------
ALAMAT_LOOKUP_FILE = None

HEADER_COLS = [
    "NO", "NO_ORDER", "LAYANAN", "BW_MBPS", "OTC", "MRC", "SID", "NO_INTERNET",
    "TANGGAL_AKTIVASI", "TAGIHAN_OTC", "RECURRING_RAPEL", "ADD_ON", "SUB_TOTAL",
    "LOKASI", "ALAMAT", "BULAN", "KETERANGAN",
]
MONEY_COLS = {"OTC", "MRC", "TAGIHAN_OTC", "RECURRING_RAPEL", "ADD_ON", "SUB_TOTAL"}

FONT_NAME = "Arial"
BOLD = Font(name=FONT_NAME, bold=True)
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=14)
NORMAL = Font(name=FONT_NAME)
FONT_WHITE_BOLD = Font(name=FONT_NAME, bold=True, color="FFFFFFFF")

# Warna Profesional
FILL_HEADER = PatternFill("solid", fgColor="FF243F60") # Dark Blue Corporate
FILL_TOTAL = PatternFill("solid", fgColor="FFFFE699") # Soft Yellow
FILL_C_EXTRA = PatternFill("solid", fgColor="FFC00000") # Dark Red
FILL_EVEN = PatternFill("solid", fgColor="FFF2F2F2") # Light Grey for Zebra
FILL_ODD = PatternFill("solid", fgColor="FFFFFFFF") # White for Zebra

THIN_BORDER = Side(style="thin", color="FF808080")
BORDER = Border(left=THIN_BORDER, right=THIN_BORDER, top=THIN_BORDER, bottom=THIN_BORDER)

ALIGN_CENTER = Alignment(horizontal="center", vertical="center")
ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")
ALIGN_HEADER = Alignment(horizontal="center", vertical="center", wrap_text=True)


def get_excel_engine(path_or_buf):
    try:
        if isinstance(path_or_buf, str) and os.path.exists(path_or_buf):
            with open(path_or_buf, 'rb') as f:
                magic = f.read(4)
                if magic.startswith(b'PK'):
                    return 'openpyxl'
                elif magic.startswith(b'\xd0\xcf\x11\xe0'):
                    return 'calamine'
        elif hasattr(path_or_buf, 'read'):
            pos = path_or_buf.tell() if hasattr(path_or_buf, 'tell') else 0
            magic = path_or_buf.read(4)
            if hasattr(path_or_buf, 'seek'):
                path_or_buf.seek(pos)
            if magic.startswith(b'PK'):
                return 'openpyxl'
            elif magic.startswith(b'\xd0\xcf\x11\xe0'):
                return 'calamine'
    except Exception:
        pass
    if isinstance(path_or_buf, str) and str(path_or_buf).endswith('.xls'):
        return 'calamine'
    return 'openpyxl'


def find_raw_sheet(xls_path):
    xl = pd.ExcelFile(xls_path, engine=get_excel_engine(xls_path))
    candidates = [s for s in xl.sheet_names if "Sum" not in s and "TIF-4" in s]
    if candidates:
        return candidates[0]
    recon_candidates = [s for s in xl.sheet_names if "recon" in s.lower() and "Sum" not in s]
    if recon_candidates:
        return recon_candidates[0]
    data_candidates = [s for s in xl.sheet_names if s.upper() == "DATA"]
    if data_candidates:
        return data_candidates[0]
    return xl.sheet_names[0]  # Fallback to first active/available sheet


def load_raw(xls_path):
    sheet = find_raw_sheet(xls_path)
    eng = get_excel_engine(xls_path)
    df_preview = pd.read_excel(xls_path, sheet_name=sheet, nrows=2, header=None, engine=eng)
    row0 = df_preview.iloc[0].astype(str).tolist()
    is_header_row0 = any("LAYANAN" in val.upper() or "TERITORY" in val.upper() or "PAKET" in val.upper() for val in row0 if pd.notna(val))
    header_idx = 0 if is_header_row0 else 1
    df = pd.read_excel(xls_path, sheet_name=sheet, header=header_idx, engine=eng)
    df.columns = [str(c).strip() for c in df.columns]
    return df


OLO_INFO_MAP = {
    "AULIA SENTRAL MULTIDATA": {
        "kontrak": "K.Tel.0716/HK810/JIFC-0400000/VII/2025",
        "account": "2-2498471966",
        "aliases": ["AULIA", "AULIANET"]
    },
    "BORNEO BROADBAND TECHNOLOGY": {
        "kontrak": "K.Tel.03/HK810/JIFC-0400000/III/2025",
        "account": "2-2407473781",
        "aliases": ["BORNEO", "BAGUSNET"]
    },
    "COMTELINDO": {
        "kontrak": "K.Tel.0719/HK810/JIFC-0400000/VII/2025",
        "account": "2-2499667093",
        "aliases": ["COMTEL"]
    },
    "CYBERINDO TELEKOMUNIKASI BORNEO": {
        "kontrak": "K.Tel.0718/HK810/JIFC-0400000/VII/2025",
        "account": "2-2499768894",
        "aliases": ["CYBER", "CYBERNET"]
    },
    "KHAZANAH MEDIA NETWORK NUSANTARA": {
        "kontrak": "K.Tel.04/HK810/JIFC-0400000/III/2025",
        "account": "2-2407473849",
        "aliases": ["KHAMSANET"]
    },
    "LINTASMAYA MULTI MEDIA": {
        "kontrak": "K.Tel.01/HK810/JIFC-0400000/III/2025",
        "account": "2-2407473915",
        "aliases": ["LINTASMAYA"]
    },
    "NEXUS INDONESIA PLUS": {
        "kontrak": "K.Tel.0717/HK810/JIFC-0400000/VII/2025",
        "account": "2-2499768738",
        "aliases": ["NEXUS", "NEXPLUS"]
    },
    "TELEKOMUNIKASI NETWORK NUSANTARA": {
        "kontrak": "K.Tel.05/HK810/JIFC-0400000/III/2025",
        "account": "2-2407473980",
        "aliases": ["TNN", "TEENNET"]
    },
    "TIGA PILAR BANUA": {
        "kontrak": "K.Tel.02/HK810/JIFC-04000000/III/2025",
        "account": "2-2407474045",
        "aliases": ["TIGA PILAR", "TIGAPILAR"]
    },
    "UWAIS BORNEO GROUP": {
        "kontrak": "K.Tel.0722/HK810/JIFC-0400000/VII/2025",
        "account": "2-2498471911",
        "aliases": ["UWAIS"]
    }
}


def load_alamat_lookup(path):
    if not path:
        return {}
    lk = pd.read_excel(path, engine=get_excel_engine(path)) if path.endswith((".xlsx", ".xls")) else pd.read_csv(path)
    key_col = "SID" if "SID" in lk.columns else "NO_INTERNET"
    return dict(zip(lk[key_col].astype(str), lk["ALAMAT"]))


def read_history_data(history_path):
    history_dict = {}
    if not history_path:
        return history_dict
    
    try:
        import os
        import zipfile
        if not os.path.exists(history_path):
            return history_dict
            
        xl = None
        if history_path.endswith('.zip'):
            with zipfile.ZipFile(history_path, 'r') as z:
                # Find the first .xlsx file
                xls_files = [f for f in z.namelist() if f.endswith('.xlsx')]
                if xls_files:
                    with z.open(xls_files[0]) as f:
                        xl = pd.ExcelFile(io.BytesIO(f.read()), engine='openpyxl')
        else:
            xl = pd.ExcelFile(history_path, engine=get_excel_engine(history_path))
            
        if not xl:
            return history_dict
            
        for sheet in xl.sheet_names:
            if "SUMMARY" in sheet.upper():
                continue
            # Read without headers to easily process all rows
            df = pd.read_excel(xl, sheet_name=sheet, header=None)
            for _, row in df.iterrows():
                no_internet = str(row[7]).strip() if pd.notna(row[7]) else ""
                # Make sure it's not empty, not the header itself, and not "nan"
                if no_internet and no_internet.upper() != "NO_INTERNET" and no_internet != "nan":
                    # Clean up .0
                    if no_internet.endswith('.0'): no_internet = no_internet[:-2]
                    
                    history_dict[no_internet] = {
                        "NO_ORDER": row[1] if pd.notna(row[1]) else "",
                        "LAYANAN": row[2] if pd.notna(row[2]) else "",
                        "BW_MBPS": row[3] if pd.notna(row[3]) else "",
                        "OTC": row[4] if pd.notna(row[4]) else 0,
                        "MRC": row[5] if pd.notna(row[5]) else 0,
                        "TAGIHAN_OTC": row[9] if pd.notna(row[9]) else 0,
                        "RECURRING_RAPEL": row[10] if pd.notna(row[10]) else 0,
                        "ADD_ON": row[11] if pd.notna(row[11]) else 0,
                        "SUB_TOTAL": row[12] if pd.notna(row[12]) else 0,
                        "SID": str(row[6]).strip() if pd.notna(row[6]) else "",
                    }
                    if history_dict[no_internet]["SID"].endswith('.0'):
                        history_dict[no_internet]["SID"] = history_dict[no_internet]["SID"][:-2]
    except Exception as e:
        print(f"Error reading history: {e}")
        
    return history_dict


def build_detail_row(row, no, alamat_map):
    tgl_ps = row["TANGGAL PS"]
    if pd.isna(tgl_ps):
        tgl_ps = None
    elif not isinstance(tgl_ps, datetime):
        tgl_ps = pd.to_datetime(tgl_ps).to_pydatetime()

    sid = str(row["SID"]) if pd.notna(row["SID"]) else ""
    # Make sure to remove .0 from float parsed strings
    if sid.endswith('.0'): sid = sid[:-2]
    
    no_internet = str(row["NO INTERNET"]) if pd.notna(row["NO INTERNET"]) else ""
    if no_internet.endswith('.0'): no_internet = no_internet[:-2]

    alamat = alamat_map.get(sid, alamat_map.get(no_internet, ""))

    return {
        "NO": no,
        "NO_ORDER": row["EXTERNAL ID"] if pd.notna(row.get("EXTERNAL ID")) else "",
        "LAYANAN": row["PAKET"] if pd.notna(row.get("PAKET")) else "",
        "BW_MBPS": None,
        "OTC": row["BIAYA AKTIVASI"] if pd.notna(row.get("BIAYA AKTIVASI")) else 0,
        "MRC": row["BIAYA BERLANGGANAN"] if pd.notna(row.get("BIAYA BERLANGGANAN")) else 0,
        "SID": sid,
        "NO_INTERNET": no_internet,
        "TANGGAL_AKTIVASI": tgl_ps,
        "TAGIHAN_OTC": row["BILL OTC"] if pd.notna(row.get("BILL OTC")) else 0,
        "RECURRING_RAPEL": row["BILL MRC/PRORATED"] if pd.notna(row.get("BILL MRC/PRORATED")) else 0,
        "ADD_ON": None,
        "SUB_TOTAL": row["NILAI TAGIHAN"] if pd.notna(row.get("NILAI TAGIHAN")) else 0,
        "LOKASI": row["DISTRICT"] if pd.notna(row.get("DISTRICT")) else "",
        "ALAMAT": alamat,
        "BULAN": tgl_ps.strftime("%Y%m") if tgl_ps else "",
        "KETERANGAN": row.get("KETERANGAN_PERUBAHAN", ""),
    }


def write_table_header(ws, row, has_extra_cols=False, start_col=1):
    for i, name in enumerate(HEADER_COLS):
        c = ws.cell(row=row, column=start_col + i, value=name)
        c.font = FONT_WHITE_BOLD
        c.fill = FILL_HEADER
        c.border = BORDER
        c.alignment = ALIGN_HEADER
        
    if has_extra_cols:
        # Extra columns: STATUS PERUBAHAN, TANGGAL PERUBAHAN, BW LAMA (Mbps), BW BARU (Mbps)
        extra_headers = ["STATUS PERUBAHAN", "TANGGAL PERUBAHAN", "BW LAMA (Mbps)", "BW BARU (Mbps)"]
        start_extra_col = start_col + len(HEADER_COLS)
        for i, name in enumerate(extra_headers):
            col_idx = start_extra_col + i
            c = ws.cell(row=row, column=col_idx, value=name)
            c.font = FONT_WHITE_BOLD
            c.fill = FILL_C_EXTRA
            c.border = BORDER
            c.alignment = ALIGN_CENTER
            ws.column_dimensions[get_column_letter(col_idx)].width = 20


def write_data_rows(ws, start_row, records, start_col=1, has_extra_cols=False):
    center_cols = {"NO", "NO_ORDER", "SID", "NO_INTERNET", "TANGGAL_AKTIVASI", "BULAN", "KETERANGAN", "BW_MBPS"}
    left_cols = {"LAYANAN", "LOKASI", "ALAMAT"}
    
    for r, rec in enumerate(records, start=start_row):
        fill_color = FILL_EVEN if r % 2 == 0 else FILL_ODD
        for i, key in enumerate(HEADER_COLS):
            val = rec[key]
            cell = ws.cell(row=r, column=start_col + i, value=val)
            cell.font = NORMAL
            cell.border = BORDER
            cell.fill = fill_color
            
            if key in MONEY_COLS:
                cell.number_format = '#,##0'
                cell.alignment = ALIGN_RIGHT
            elif key in center_cols:
                cell.alignment = ALIGN_CENTER
            elif key in left_cols:
                cell.alignment = ALIGN_LEFT
                
            if key == "TANGGAL_AKTIVASI" and val:
                cell.number_format = "dd/mm/yyyy"
                
        if has_extra_cols:
            for j in range(4):
                col_idx = start_col + len(HEADER_COLS) + j
                # If it's the first extra column (STATUS PERUBAHAN), auto-fill it with KETERANGAN_PERUBAHAN
                val = rec.get("KETERANGAN_PERUBAHAN", "") if j == 0 else ""
                cell = ws.cell(row=r, column=col_idx, value=val)
                cell.border = BORDER
                cell.fill = fill_color
                
    return start_row + len(records) - 1 if records else start_row - 1


def write_subtotal_row(ws, row, data_start, data_end, start_col=1):
    ws.cell(row=row, column=start_col)
    for col_name, col_offset in (("TAGIHAN_OTC", 9), ("RECURRING_RAPEL", 10), ("ADD_ON", 11), ("SUB_TOTAL", 12)):
        col_idx = start_col + col_offset
        letter = get_column_letter(col_idx)
        if data_end >= data_start:
            formula = f"=SUM({letter}{data_start}:{letter}{data_end})"
        else:
            formula = 0
        c = ws.cell(row=row, column=col_idx, value=formula)
        c.font = BOLD
        c.number_format = '#,##0'
        c.fill = FILL_TOTAL
        c.border = BORDER
        c.alignment = ALIGN_RIGHT
    return row


def get_first_monday(period_string):
    months = {
        "januari": 1, "februari": 2, "maret": 3, "april": 4,
        "mei": 5, "juni": 6, "juli": 7, "agustus": 8,
        "september": 9, "oktober": 10, "november": 11, "desember": 12
    }
    parts = period_string.strip().lower().split()
    try:
        if len(parts) >= 2:
            month = months.get(parts[0], 1)
            year = int(parts[1])
        else:
            month = dt.datetime.now().month
            year = dt.datetime.now().year
            
        d = dt.date(year, month, 1)
        while d.weekday() != 0:
            d += dt.timedelta(days=1)
            
        month_names = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
        return f"{d.day} {month_names[d.month-1]} {d.year}"
    except Exception:
        return "1 Januari 2026"

def replace_dates_in_doc(doc, period_label):
    import re
    def number_to_words(n):
        units = ["", "Satu", "Dua", "Tiga", "Empat", "Lima", "Enam", "Tujuh", "Delapan", "Sembilan", "Sepuluh", "Sebelas"]
        if n < 12: return units[n]
        if n < 20: return units[n-10] + " Belas"
        if n < 100: return units[n//10] + " Puluh" + (" " + units[n%10] if n%10!=0 else "")
        if n < 200: return "Seratus" + (" " + number_to_words(n-100) if n!=100 else "")
        if n < 1000: return units[n//100] + " Ratus" + (" " + number_to_words(n%100) if n%100!=0 else "")
        if n < 2000: return "Seribu" + (" " + number_to_words(n-1000) if n!=1000 else "")
        if n < 1000000: return number_to_words(n//1000) + " Ribu" + (" " + number_to_words(n%1000) if n%1000!=0 else "")
        return str(n)
        
    match = re.search(r'PENAGIHAN\s+([A-Z]+)\s+(\d{4})', period_label.upper())
    if not match: return
    
    months = {"JANUARI": 1, "FEBRUARI": 2, "MARET": 3, "APRIL": 4, "MEI": 5, "JUNI": 6, "JULI": 7, "AGUSTUS": 8, "SEPTEMBER": 9, "OKTOBER": 10, "NOVEMBER": 11, "DESEMBER": 12}
    month_names = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    days = ["Senin", "Selasa", "Rabu", "Kamis", "Jumat", "Sabtu", "Minggu"]
    
    bill_month_str = match.group(1)
    bill_year = int(match.group(2))
    
    if bill_month_str in months:
        m = months[bill_month_str]
        d = dt.datetime(bill_year, m, 1)
        while d.weekday() != 0:
            d += dt.timedelta(days=1)
            
        day_name = days[d.weekday()]
        day_word = number_to_words(d.day)
        month_word = month_names[d.month]
        year_word = number_to_words(d.year)
        date_formatted = d.strftime("%d-%m-%Y")
        
        regex_hari = re.compile(r'Pada hari ini .*?\(\d{2}-\d{2}-\d{4}\)', re.IGNORECASE)
        regex_periode = re.compile(r'PERIODE PENAGIHAN [A-Z]+ \d{4} USAGE [A-Z]+ \d{4}', re.IGNORECASE)
        
        def process_paragraphs(paragraphs):
            for p in paragraphs:
                full_text = p.text
                if regex_hari.search(full_text):
                    orig_name = p.runs[0].font.name if p.runs else None
                    orig_size = p.runs[0].font.size if p.runs else None
                    p.clear()
                    
                    def add_run(text, bold=False):
                        r = p.add_run(text)
                        r.bold = bold
                        if orig_name: r.font.name = orig_name
                        if orig_size: r.font.size = orig_size
                    
                    add_run("Pada hari ini ")
                    add_run(f"{day_name} ", True)
                    add_run("tanggal ")
                    add_run(f"{day_word} ", True)
                    add_run("bulan ")
                    add_run(f"{month_word} ", True)
                    add_run("tahun ")
                    add_run(f"{year_word} ", True)
                    add_run(f"({date_formatted}) ", True)
                    add_run("telah dilaksanakan penandatanganan Berita Acara Siap Rekonsiliasi antara pihak-pihak :")
                if regex_periode.search(full_text):
                    orig_name = p.runs[0].font.name if p.runs else None
                    orig_size = p.runs[0].font.size if p.runs else None
                    p.clear()
                    r = p.add_run(period_label)
                    r.bold = True
                    if orig_name: r.font.name = orig_name
                    if orig_size: r.font.size = orig_size

        process_paragraphs(doc.paragraphs)
        for t in doc.tables:
            for row in t.rows:
                for cell in row.cells:
                    process_paragraphs(cell.paragraphs)

def get_olo_info(olo_name):
    olo_upper = str(olo_name).upper()
    for k, v in OLO_INFO_MAP.items():
        if k in olo_upper or olo_upper in k:
            return v
        for alias in v.get("aliases", []):
            if alias in olo_upper or olo_upper in alias:
                return v
    return None

def build_customer_sheet(wb, olo_name, df_a, df_b, df_c, alamat_map, period_label):
    sheet_title = f"TIF-4 {olo_name}"[:31]
    ws = wb.create_sheet(sheet_title)
    ws.sheet_view.showGridLines = False
    
    # Set print area up to column 17 (Q)
    ws.print_area = f"A1:Q1000" # Approximate, can be adjusted
    
    for i, width in enumerate([4, 24, 16, 10, 10, 10, 14, 16, 18, 13, 16, 10, 13, 14, 30, 10, 16]):
        ws.column_dimensions[get_column_letter(i + 1)].width = width
        # Width untuk tabel mutasi di sebelah kanan (dimulai dari kolom 19)
        ws.column_dimensions[get_column_letter(19 + i)].width = width
    ws.title = f"TIF-4 {olo_name}"
    
    info = get_olo_info(olo_name)
            
    kontrak_val = f"Contract/{info['kontrak']}" if info else "Contract/000"
    account_val = f"Customer Account : {info['account']}" if info else "Customer Account : -"

    ws.cell(row=1, column=1, value="LAMPIRAN BERITA ACARA SIAP OPERASI").font = TITLE_FONT
    ws.cell(row=2, column=1, value=kontrak_val).font = BOLD
    ws.cell(row=4, column=1, value=period_label).font = BOLD
    ws.cell(row=5, column=1, value=account_val).font = BOLD

    # Tabel kiri berisi semua data, tapi tanpa keterangan
    df_a_kiri = df_a.copy()
    df_a_kiri["KETERANGAN_PERUBAHAN"] = ""
    
    # Tabel kanan berisi HANYA yang bermutasi
    df_a_mutasi = df_a[df_a["KETERANGAN_PERUBAHAN"] != ""] if "KETERANGAN_PERUBAHAN" in df_a.columns else pd.DataFrame(columns=df_a.columns)

    row = 7
    ws.cell(row=row, column=1, value="A. Layanan Existing").font = BOLD
    ws.cell(row=row, column=19, value="Daftar Layanan Mutasi (Upgrade/Downgrade/Cabut)").font = BOLD
    row += 1
    
    write_table_header(ws, row, start_col=1)
    write_table_header(ws, row, start_col=19, has_extra_cols=True)
    row += 1
    
    data_a_start = row
    recs_a_kiri = [build_detail_row(r, i + 1, alamat_map) for i, (_, r) in enumerate(df_a_kiri.iterrows())]
    data_a_tetap_end = write_data_rows(ws, data_a_start, recs_a_kiri, start_col=1)
    
    recs_a_mutasi = [build_detail_row(r, i + 1, alamat_map) for i, (_, r) in enumerate(df_a_mutasi.iterrows())]
    data_a_mutasi_end = write_data_rows(ws, data_a_start, recs_a_mutasi, start_col=19, has_extra_cols=True)
    
    # Add dropdown validation for the mutasi extra column "STATUS PERUBAHAN"
    if data_a_mutasi_end >= data_a_start:
        dv = DataValidation(type="list", formula1='"Upgrade,Downgrade,Cabut"', allow_blank=True)
        ws.add_data_validation(dv)
        for r_idx in range(data_a_start, data_a_mutasi_end + 1):
            dv.add(ws.cell(row=r_idx, column=19 + len(HEADER_COLS)))
            
    row = max(data_a_tetap_end, data_a_mutasi_end, data_a_start) + 1
    subtotal_a_row = row
    write_subtotal_row(ws, subtotal_a_row, data_a_start, data_a_tetap_end, start_col=1)
    write_subtotal_row(ws, subtotal_a_row, data_a_start, data_a_mutasi_end, start_col=19)
    row += 2

    ws.cell(row=row, column=1, value="B. Penambahan SSL Baru").font = BOLD
    row += 1
    write_table_header(ws, row)
    row += 1
    data_b_start = row
    recs_b = [build_detail_row(r, i + 1, alamat_map) for i, (_, r) in enumerate(df_b.iterrows())]
    data_b_end = write_data_rows(ws, data_b_start, recs_b)
    row = max(data_b_end, data_b_start) + 1
    subtotal_b_row = row
    write_subtotal_row(ws, subtotal_b_row, data_b_start, data_b_end)
    row += 2

    ws.cell(row=row, column=1, value="C. Rapel/Adjustment").font = BOLD
    row += 1
    write_table_header(ws, row)
    row += 1
    data_c_start = row
    if len(df_c):
        recs_c = [build_detail_row(r, i + 1, alamat_map) for i, (_, r) in enumerate(df_c.iterrows())]
        data_c_end = write_data_rows(ws, data_c_start, recs_c)
        row = data_c_end + 1
    else:
        ws.cell(row=row, column=1, value=1).font = NORMAL
        ws.cell(row=row, column=1).border = BORDER
        ws.cell(row=row + 1, column=1, value=2).font = NORMAL
        ws.cell(row=row + 1, column=1).border = BORDER
        for i in range(2, len(HEADER_COLS)+1):
            ws.cell(row=row, column=i).border = BORDER
            ws.cell(row=row+1, column=i).border = BORDER
            
        data_c_end = data_c_start - 1  # tidak ada data -> subtotal 0
        row += 2
    subtotal_c_row = row
    write_subtotal_row(ws, subtotal_c_row, data_c_start, data_c_end)
    row += 2

    ws.cell(row=row, column=2, value="JUMLAH").font = BOLD
    row += 1
    for label, col_idx in (("TAGIHAN_OTC", 10), ("RECURRING_RAPEL", 11), ("ADD_ON", 12), ("SUB_TOTAL", 13)):
        ws.cell(row=row, column=col_idx, value=label).font = BOLD
    row += 1
    total_row = row
    ws.cell(row=total_row, column=1, value="JUMLAH TOTAL (A+B+C)").font = BOLD
    for col_idx in (10, 11, 12, 13):
        letter = get_column_letter(col_idx)
        # Total hanya menjumlahkan tabel utama kiri (A), B, dan C
        formula = f"={letter}{subtotal_a_row}+{letter}{subtotal_b_row}+{letter}{subtotal_c_row}"
        c = ws.cell(row=total_row, column=col_idx, value=formula)
        c.font = BOLD
        c.fill = FILL_TOTAL
        c.number_format = "#,##0"
    ws.cell(row=total_row, column=1).fill = FILL_TOTAL
    row += 2

    ws.cell(row=row, column=1, value="Note:").font = NORMAL
    row += 1
    ws.cell(row=row, column=1,
            value=("Lampiran BA Rekon ini akan menjadi dasar penagihan untuk bulan selanjutnya "
                   "kecuali ada perubahan/deaktivasi layanan dan atau penambahan SSL barunya"))

    upgrade_count = sum(1 for _, r in df_a.iterrows() if r.get("KETERANGAN_PERUBAHAN") == "Upgrade")
    downgrade_count = sum(1 for _, r in df_a.iterrows() if r.get("KETERANGAN_PERUBAHAN") == "Downgrade")
    deactivate_count = sum(1 for _, r in df_a.iterrows() if r.get("KETERANGAN_PERUBAHAN") == "Deactivate")

    return {
        "sheet": sheet_title,
        "record_existing": len(df_a),
        "record_ao": len(df_b),
        "upgrade": upgrade_count,
        "downgrade": downgrade_count,
        "deactivate": deactivate_count,
        "cell_otc_a": f"J{subtotal_a_row}", "cell_mrc_a": f"K{subtotal_a_row}", "cell_sub_a": f"M{subtotal_a_row}",
        "cell_otc_b": f"J{subtotal_b_row}", "cell_mrc_b": f"K{subtotal_b_row}", "cell_sub_b": f"M{subtotal_b_row}",
    }


def build_summary_sheet(wb, summary_rows):
    ws = wb.create_sheet("SUMMARY TIF 4", 0)
    ws.column_dimensions["A"].width = 18.5
    ws.column_dimensions["B"].width = 14.6
    ws.column_dimensions["C"].width = 7.8
    ws.column_dimensions["D"].width = 20
    ws.column_dimensions["E"].width = 24
    ws.column_dimensions["F"].width = 17.5

    headers = ["OLO", "STATUS", "RECORD", "Sum of TAGIHAN_OTC", "Sum of RECURRING_RAPEL", "Sum of SUB_TOTAL"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=1, column=i, value=h).font = BOLD
        ws.cell(row=1, column=i).fill = FILL_HEADER
        ws.cell(row=1, column=i).border = BORDER

    row = 2
    for info in summary_rows:
        olo, has_existing, has_ao = info["olo"], info["record_existing"] > 0, info["record_ao"] > 0
        sheet = info["sheet"]
        first_row = row
        if has_existing:
            ws.cell(row=row, column=1, value=olo).border = BORDER
            ws.cell(row=row, column=2, value="Layanan Existing").border = BORDER
            ws.cell(row=row, column=3, value=info["record_existing"]).border = BORDER
            ws.cell(row=row, column=4, value=f"='{sheet}'!{info['cell_otc_a']}").border = BORDER
            ws.cell(row=row, column=5, value=f"='{sheet}'!{info['cell_mrc_a']}").border = BORDER
            ws.cell(row=row, column=6, value=f"='{sheet}'!{info['cell_sub_a']}").border = BORDER
            for c in range(4, 7): ws.cell(row=row, column=c).number_format = "#,##0"
            row += 1
        if has_ao:
            ws.cell(row=row, column=1, value=olo).border = BORDER
            ws.cell(row=row, column=2, value="AO").border = BORDER
            ws.cell(row=row, column=3, value=info["record_ao"]).border = BORDER
            ws.cell(row=row, column=4, value=f"='{sheet}'!{info['cell_otc_b']}").border = BORDER
            ws.cell(row=row, column=5, value=f"='{sheet}'!{info['cell_mrc_b']}").border = BORDER
            ws.cell(row=row, column=6, value=f"='{sheet}'!{info['cell_sub_b']}").border = BORDER
            for c in range(4, 7): ws.cell(row=row, column=c).number_format = "#,##0"
            row += 1
            
        total_row = row
        ws.cell(row=total_row, column=1, value=f"{olo} Total").font = BOLD
        ws.cell(row=total_row, column=1).border = BORDER
        ws.cell(row=total_row, column=2).border = BORDER
        ws.cell(row=total_row, column=3, value=f"=SUM(C{first_row}:C{total_row - 1})").font = BOLD
        ws.cell(row=total_row, column=3).border = BORDER
        ws.cell(row=total_row, column=4, value=f"=SUM(D{first_row}:D{total_row - 1})").font = BOLD
        ws.cell(row=total_row, column=4).border = BORDER
        ws.cell(row=total_row, column=5, value=f"=SUM(E{first_row}:E{total_row - 1})").font = BOLD
        ws.cell(row=total_row, column=5).border = BORDER
        ws.cell(row=total_row, column=6, value=f"=SUM(F{first_row}:F{total_row - 1})").font = BOLD
        ws.cell(row=total_row, column=6).border = BORDER
        for c in range(4, 7):
            ws.cell(row=total_row, column=c).number_format = "#,##0"
        row += 1


def main(raw_path, out_path, history_path=None, period_label=""):
    import re
    df = load_raw(raw_path)
    sheet_name = find_raw_sheet(raw_path)
    
    history_data = read_history_data(history_path)
    has_history = len(history_data) > 0
    
    # 1. Hitung total mentah
    total_mentah = 0
    if "NILAI TAGIHAN" in df.columns:
        total_mentah = pd.to_numeric(df["NILAI TAGIHAN"], errors='coerce').sum()
        
    # 2. Deduplikasi
    df['_original_index'] = df.index
    df['TANGGAL PS_DT'] = pd.to_datetime(df.get("TANGGAL PS"), errors="coerce")
    
    if "NO INTERNET" in df.columns:
        # Fill NA with empty string so we don't drop distinct un-numbered lines
        # But wait, we shouldn't deduplicate lines with empty NO INTERNET.
        # Create a unique key for empty ones.
        df['_dedup_key'] = df["NO INTERNET"].astype(str).replace(['nan', '<NA>', ''], pd.NA)
        df['_dedup_key'] = df['_dedup_key'].fillna(df['_original_index'].astype(str) + "_uniq")
        
        # Sort
        df = df.sort_values(by=["_dedup_key", "TANGGAL PS_DT", "_original_index"], ascending=[True, False, False])
        
        # Identify duplicates
        df_dedup = df.drop_duplicates(subset=["_dedup_key"], keep="first")
        
        # Calculate dropped
        dropped_indices = set(df['_original_index']) - set(df_dedup['_original_index'])
        df_dropped = df[df['_original_index'].isin(dropped_indices)]
        dropped_per_olo = df_dropped.groupby('OLO').size().to_dict() if 'OLO' in df_dropped.columns else {}
        
        df = df_dedup.sort_values(by="_original_index")
    else:
        dropped_per_olo = {}

    # 2.5 Klasifikasi History N-1
    if has_history:
        # Evaluate Table A vs Table B
        def classify_row(row):
            no_int = str(row.get("NO INTERNET", "")).strip()
            if no_int.endswith('.0'): no_int = no_int[:-2]
            
            if no_int in history_data:
                return "Layanan Existing"
            else:
                return "Layanan Baru"
        
        df["TIPE LAYANAN"] = df.apply(classify_row, axis=1)
        
        # Ensure target columns are object type to avoid dtype issues during overrides
        override_cols = ["EXTERNAL ID", "PAKET", "BIAYA AKTIVASI", "BIAYA BERLANGGANAN", "BILL OTC", "BILL MRC/PRORATED", "NILAI TAGIHAN", "SID"]
        for c in override_cols:
            if c in df.columns:
                df[c] = df[c].astype(object)
        
        # Override Cabut/Delete Orders dan Aturan OTC Existing
        for idx, row in df.iterrows():
            if row.get("TIPE LAYANAN") == "Layanan Existing":
                # Pastikan Layanan Existing TIDAK ditagih OTC lagi
                bill_otc = pd.to_numeric(row.get("BILL OTC", 0), errors='coerce')
                if pd.notna(bill_otc) and bill_otc > 0:
                    df.at[idx, "BILL OTC"] = 0
                    current_tagihan = pd.to_numeric(row.get("NILAI TAGIHAN", 0), errors='coerce')
                    if pd.notna(current_tagihan):
                        df.at[idx, "NILAI TAGIHAN"] = current_tagihan - bill_otc
                        
                no_int = str(row.get("NO INTERNET", "")).strip()
                if no_int.endswith('.0'): no_int = no_int[:-2]
                
                # Skenario Cabut: Check if NILAI TAGIHAN == 0
                tagihan = pd.to_numeric(df.at[idx, "NILAI TAGIHAN"] if pd.notna(df.at[idx, "NILAI TAGIHAN"]) else 0, errors='coerce')
                hist = history_data.get(no_int)
                
                # Pastikan BILL MRC/PRORATED untuk Layanan Existing mengikut BIAYA BERLANGGANAN (full normal) dari HISTORY jika ada
                mrc = pd.to_numeric(row.get("BIAYA BERLANGGANAN", 0), errors='coerce')
                if hist:
                    hist_mrc = pd.to_numeric(hist.get("MRC", 0), errors='coerce')
                    if pd.notna(hist_mrc) and hist_mrc > 0:
                        mrc = hist_mrc # Paksa pakai MRC dari history karena itu harga aslinya
                        df.at[idx, "BIAYA BERLANGGANAN"] = mrc
                
                if pd.notna(mrc):
                    bill_mrc = pd.to_numeric(df.at[idx, "BILL MRC/PRORATED"], errors='coerce')
                    if pd.notna(bill_mrc) and bill_mrc != mrc:
                        diff = mrc - bill_mrc
                        df.at[idx, "BILL MRC/PRORATED"] = mrc
                        current_tagihan = pd.to_numeric(df.at[idx, "NILAI TAGIHAN"], errors='coerce')
                        if pd.notna(current_tagihan):
                            df.at[idx, "NILAI TAGIHAN"] = current_tagihan + diff
                
                if hist:
                    if pd.isna(tagihan) or tagihan == 0:
                        # Jangan timpa dengan history, biarkan data aslinya (karena mungkin Isolir/Promo)
                        # Beri label khusus agar mudah dicek manual oleh user
                        df.at[idx, "KETERANGAN_PERUBAHAN"] = "Cek Manual (Rp 0)"
                    else:
                        hist_total = pd.to_numeric(hist["SUB_TOTAL"], errors='coerce')
                        if pd.notna(hist_total):
                            if tagihan > hist_total:
                                df.at[idx, "KETERANGAN_PERUBAHAN"] = "Upgrade"
                            elif tagihan < hist_total:
                                df.at[idx, "KETERANGAN_PERUBAHAN"] = "Downgrade"
                            else:
                                df.at[idx, "KETERANGAN_PERUBAHAN"] = "" # Tetap
            elif row.get("TIPE LAYANAN") == "Layanan Baru":
                df.at[idx, "KETERANGAN_PERUBAHAN"] = "Baru"

    # 2.6 Filter HANYA untuk 10 OLO yang terdaftar di OLO_INFO_MAP
    if "OLO" in df.columns:
        valid_indices = []
        for idx, row in df.iterrows():
            if get_olo_info(row.get("OLO", "")):
                valid_indices.append(idx)
        df = df.loc[valid_indices]

    total_setelah_dedup = 0
    if "NILAI TAGIHAN" in df.columns:
        total_setelah_dedup = pd.to_numeric(df["NILAI TAGIHAN"], errors='coerce').sum()

    # 3. Determine Period (already passed from app.py)
    if not period_label:
        period_label = "PERIODE PENAGIHAN - USAGE -"
    
    # 4. Filter data
    alamat_map = load_alamat_lookup(ALAMAT_LOOKUP_FILE)

    wb = Workbook()
    wb.remove(wb.active)

    summary_rows = []
    total_hasil = 0
    files_to_zip = []
    
    if "OLO" in df.columns:
        for olo, df_olo in df.groupby("OLO", sort=True):
            df_a = df_olo[df_olo.get("TIPE LAYANAN", "") == "Layanan Existing"]
            df_b = df_olo[df_olo.get("TIPE LAYANAN", "") == "Layanan Baru"]
            df_c = pd.DataFrame(columns=df_olo.columns)
            
            info = build_customer_sheet(wb, str(olo), df_a, df_b, df_c, alamat_map, period_label)
            info["olo"] = str(olo)
            info["dropped"] = int(dropped_per_olo.get(olo, 0))
            summary_rows.append(info)
            
            # DOCX & PDF Generation
            olo_info = get_olo_info(str(olo))
            if olo_info:
                aliases = olo_info.get("aliases", [])
                template_name = aliases[-1] if aliases else str(olo).upper().replace(" ", "")
                template_path = os.path.join(os.path.dirname(__file__), "templates", f"TIF4_BA-REKON_{template_name}_TEMPLATE.docx")
                # Try all aliases to find matching template file
                if not os.path.exists(template_path) and aliases:
                    for alias in reversed(aliases):
                        cand = os.path.join(os.path.dirname(__file__), "templates", f"TIF4_BA-REKON_{alias}_TEMPLATE.docx")
                        if os.path.exists(cand):
                            template_path = cand
                            template_name = alias
                            break
                if not os.path.exists(template_path):
                    template_path = os.path.join(os.path.dirname(__file__), "static", "templates", f"TIF4_BA-REKON_{template_name}_TEMPLATE.docx")
                
                if os.path.exists(template_path):
                            doc = DocxTemplate(template_path)
                            context = {
                                "TANGGAL_SENIN_PERTAMA": get_first_monday(" ".join(period_label.replace("PERIODE PENAGIHAN", "").replace("USAGE", "").split()[-2:]) if len(period_label.split()) > 2 else period_label),
                            }
                            # Improve date extraction
                            date_str = ""
                            parts = period_label.split()
                            if len(parts) >= 6:
                                date_str = f"{parts[2]} {parts[3]}"
                            context["TANGGAL_SENIN_PERTAMA"] = get_first_monday(date_str)
                            
                            doc.render(context)
                            
                            replace_dates_in_doc(doc, period_label)
                            
                            # Insert the tables natively using the word_helper layout
                            from word_helper import append_excel_layout_to_docx
                            append_excel_layout_to_docx(doc, df_a, df_b, df_c, alamat_map, build_detail_row)
                            
                            # Extract YYYYMM from period_label (e.g. "PERIODE PENAGIHAN MARET 2026 USAGE FEBRUARI 2026")
                            yyyymm = ""
                            try:
                                import re
                                months_map = {"JANUARI":"01", "FEBRUARI":"02", "MARET":"03", "APRIL":"04", "MEI":"05", "JUNI":"06", "JULI":"07", "AGUSTUS":"08", "SEPTEMBER":"09", "OKTOBER":"10", "NOVEMBER":"11", "DESEMBER":"12"}
                                match = re.search(r'USAGE\s+([A-Z]+)\s+(\d{4})', period_label.upper())
                                if match:
                                    m_str = match.group(1)
                                    y_str = match.group(2)
                                    if m_str in months_map:
                                        yyyymm = f"_{y_str}{months_map[m_str]}"
                            except Exception:
                                pass
                                
                            out_dir = os.path.dirname(out_path)
                            olo_clean_name = str(olo).upper().replace(" ", "")
                            docx_filename = f"TIF4_BA-REKON_{olo_clean_name}{yyyymm}.docx"
                            docx_path = os.path.join(out_dir, docx_filename)
                            doc.save(docx_path)
                            
                            pdf_path = docx_path.replace('.docx', '.pdf')
                            try:
                                import subprocess
                                import uuid
                                import shutil
                                out_dir = os.path.dirname(docx_path) or '.'
                                # Use unique isolated UserInstallation to prevent lock file conflicts
                                unique_id = str(uuid.uuid4())
                                profile_path = f"/tmp/LibreOffice_Profile_{unique_id}"
                                profile_dir = f"file://{profile_path}"
                                subprocess.run([
                                    "/Applications/LibreOffice.app/Contents/MacOS/soffice",
                                    f"-env:UserInstallation={profile_dir}",
                                    "--headless",
                                    "--convert-to", "pdf",
                                    docx_path,
                                    "--outdir", out_dir
                                ], check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
                                
                                # Clean up the temporary profile to save disk space
                                try:
                                    shutil.rmtree(profile_path, ignore_errors=True)
                                except:
                                    pass
                                
                                if os.path.exists(pdf_path):
                                    files_to_zip.append(pdf_path)
                                else:
                                    print(f"PDF not found after conversion for {template_name}")
                            except Exception as e:
                                print(f"PDF conversion failed for {template_name}: {e}")
                                
                            files_to_zip.append(docx_path)
                            


            sub_a = pd.to_numeric(df_a.get("NILAI TAGIHAN"), errors='coerce').sum() if "NILAI TAGIHAN" in df_a.columns else 0
            sub_b = pd.to_numeric(df_b.get("NILAI TAGIHAN"), errors='coerce').sum() if "NILAI TAGIHAN" in df_b.columns else 0
            total_hasil += sub_a + sub_b

    build_summary_sheet(wb, summary_rows)
    
    # Simpan XLSX sementara dengan nama yang benar
    out_dir = os.path.dirname(out_path)
    
    # Try to extract yyyymm from period_label again for Excel file
    yyyymm = ""
    try:
        import re
        months_map = {"JANUARI":"01", "FEBRUARI":"02", "MARET":"03", "APRIL":"04", "MEI":"05", "JUNI":"06", "JULI":"07", "AGUSTUS":"08", "SEPTEMBER":"09", "OKTOBER":"10", "NOVEMBER":"11", "DESEMBER":"12"}
        match = re.search(r'USAGE\s+([A-Z]+)\s+(\d{4})', period_label.upper())
        if match:
            m_str = match.group(1)
            y_str = match.group(2)
            if m_str in months_map:
                yyyymm = f"_{y_str}{months_map[m_str]}"
    except Exception:
        pass
        
    excel_filename = f"Hasil_TIF4_Olah{yyyymm}.xlsx"
    temp_xlsx = os.path.join(out_dir, excel_filename)
    wb.save(temp_xlsx)
    files_to_zip.append(temp_xlsx)
    
    # Bungkus semuanya ke dalam file .zip
    zip_out_path = out_path if out_path.endswith('.zip') else out_path.replace('.xlsx', '.zip')
    with zipfile.ZipFile(zip_out_path, 'w') as zf:
        for fpath in files_to_zip:
            zf.write(fpath, os.path.basename(fpath))
            
    # Cleanup file sementara yang sudah masuk ke ZIP (termasuk .xlsx)
    for fpath in files_to_zip:
        try: os.remove(fpath)
        except: pass
    
    return {
        "total_mentah": float(total_mentah),
        "total_setelah_dedup": float(total_setelah_dedup),
        "total_hasil": float(total_hasil),
        "per_olo": summary_rows
    }
