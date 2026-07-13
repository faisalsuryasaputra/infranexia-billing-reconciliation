import sys
from datetime import datetime
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

# ---------- Konfigurasi ----------
RAW_SHEET_KEYWORDS = ("TIF-4",)          # dipakai untuk cari sheet data (skip sheet pivot "... Sum")
ALAMAT_LOOKUP_FILE = None                # optional: path csv/xlsx dgn kolom SID/NO_INTERNET -> ALAMAT

HEADER_COLS = [
    "NO", "NO_ORDER", "LAYANAN", "BW_MBPS", "OTC", "MRC", "SID", "NO_INTERNET",
    "TANGGAL_AKTIVASI", "TAGIHAN_OTC", "RECURRING_RAPEL", "ADD_ON", "SUB_TOTAL",
    "LOKASI", "ALAMAT", "BULAN", "KETERANGAN",
]
MONEY_COLS = {"OTC", "MRC", "TAGIHAN_OTC", "RECURRING_RAPEL", "ADD_ON", "SUB_TOTAL"}

FONT_NAME = "Arial"
BOLD = Font(name=FONT_NAME, bold=True)
NORMAL = Font(name=FONT_NAME)
FILL_HEADER = PatternFill("solid", fgColor="FFF9FAFB")
FILL_TOTAL = PatternFill("solid", fgColor="FFFFF3CD")
THIN = Side(style="thin", color="FFD9D9D9")
BORDER = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)


def find_raw_sheet(xls_path):
    xl = pd.ExcelFile(xls_path)
    candidates = [s for s in xl.sheet_names if "Sum" not in s and "TIF-4" in s]
    if candidates:
        return candidates[0]
    recon_candidates = [s for s in xl.sheet_names if "recon" in s.lower() and "Sum" not in s]
    if recon_candidates:
        return recon_candidates[0]
    data_candidates = [s for s in xl.sheet_names if s.upper() == "DATA"]
    if data_candidates:
        return data_candidates[0]
    raise ValueError(f"Sheet data mentah tidak ditemukan di {xls_path}. Sheet tersedia: {xl.sheet_names}")


def load_raw(xls_path):
    sheet = find_raw_sheet(xls_path)
    df_preview = pd.read_excel(xls_path, sheet_name=sheet, nrows=2, header=None)
    row0 = df_preview.iloc[0].astype(str).tolist()
    is_header_row0 = any("LAYANAN" in val.upper() or "TERITORY" in val.upper() or "PAKET" in val.upper() for val in row0 if pd.notna(val))
    header_idx = 0 if is_header_row0 else 1
    df = pd.read_excel(xls_path, sheet_name=sheet, header=header_idx)
    df.columns = [str(c).strip() for c in df.columns]
    if "TERITORY" in df.columns:
        unique_territories = df["TERITORY"].dropna().unique()
        if len(unique_territories) > 1 and "TIF-4" in unique_territories:
            df = df[df["TERITORY"] == "TIF-4"]
    return df


def load_alamat_lookup(path):
    if not path:
        return {}
    lk = pd.read_excel(path) if path.endswith((".xlsx", ".xls")) else pd.read_csv(path)
    key_col = "SID" if "SID" in lk.columns else "NO_INTERNET"
    return dict(zip(lk[key_col].astype(str), lk["ALAMAT"]))


def build_detail_row(row, no, alamat_map):
    tgl_ps = row["TANGGAL PS"]
    if pd.isna(tgl_ps):
        tgl_ps = None
    elif not isinstance(tgl_ps, datetime):
        tgl_ps = pd.to_datetime(tgl_ps).to_pydatetime()

    sid = str(row["SID"]) if pd.notna(row["SID"]) else ""
    alamat = alamat_map.get(sid, alamat_map.get(str(row.get("NO INTERNET", "")), ""))
    if not alamat and "STREET" in row and pd.notna(row["STREET"]):
        alamat = str(row["STREET"])

    return {
        "NO": no,
        "NO_ORDER": row["EXTERNAL ID"],
        "LAYANAN": row["PAKET"],
        "BW_MBPS": None,
        "OTC": row["BIAYA AKTIVASI"],
        "MRC": row["BIAYA BERLANGGANAN"],
        "SID": sid,
        "NO_INTERNET": str(row["NO INTERNET"]) if pd.notna(row["NO INTERNET"]) else "",
        "TANGGAL_AKTIVASI": tgl_ps,
        "TAGIHAN_OTC": row["BILL OTC"],
        "RECURRING_RAPEL": row["BILL MRC/PRORATED"],
        "ADD_ON": None,
        "SUB_TOTAL": row["NILAI TAGIHAN"],
        "LOKASI": row["DISTRICT"],
        "ALAMAT": alamat,
        "BULAN": tgl_ps.strftime("%Y%m") if tgl_ps else "",
        "KETERANGAN": None,
    }


def write_table_header(ws, row):
    for i, name in enumerate(HEADER_COLS, start=1):
        c = ws.cell(row=row, column=i, value=name)
        c.font = BOLD
        c.fill = FILL_HEADER
        c.border = BORDER


def write_data_rows(ws, start_row, records):
    for r, rec in enumerate(records, start=start_row):
        for i, key in enumerate(HEADER_COLS, start=1):
            val = rec[key]
            cell = ws.cell(row=r, column=i, value=val)
            cell.font = NORMAL
            cell.border = BORDER
            if key in MONEY_COLS:
                cell.number_format = "#,##0"
            if key == "TANGGAL_AKTIVASI" and val:
                cell.number_format = "dd/mm/yyyy"
    return start_row + len(records) - 1 if records else start_row - 1


def write_subtotal_row(ws, row, data_start, data_end):
    ws.cell(row=row, column=1)
    for col_name, col_idx in (("TAGIHAN_OTC", 10), ("RECURRING_RAPEL", 11), ("ADD_ON", 12), ("SUB_TOTAL", 13)):
        letter = get_column_letter(col_idx)
        if data_end >= data_start:
            formula = f"=SUM({letter}{data_start}:{letter}{data_end})"
        else:
            formula = 0
        c = ws.cell(row=row, column=col_idx, value=formula)
        c.font = NORMAL
        c.number_format = "#,##0"
        c.fill = FILL_HEADER
    return row


def build_customer_sheet(wb, olo_name, df_olo, alamat_map):
    sheet_title = f"TIF-4 {olo_name}"[:31]
    ws = wb.create_sheet(sheet_title)
    ws.sheet_view.showGridLines = False
    for col, width in zip("ABCDEFGHIJKLMNOPQ", [4, 24, 16, 10, 10, 10, 14, 16, 18, 13, 16, 10, 13, 14, 30, 10, 16]):
        ws.column_dimensions[col].width = width

    ws.cell(row=1, column=1, value="LAMPIRAN BERITA ACARA SIAP OPERASI").font = BOLD
    ws.cell(row=1, column=19, value="TIF 4").font = BOLD
    ws.cell(row=1, column=20, value=olo_name.upper()).font = BOLD
    ws.cell(row=2, column=1, value="Contract/000").font = BOLD
    period_label = df_olo["_PERIOD_LABEL"].iloc[0] if "_PERIOD_LABEL" in df_olo else ""
    ws.cell(row=4, column=1, value=period_label).font = BOLD
    ws.cell(row=5, column=1, value="Customer Account : -").font = BOLD

    df_a = df_olo[df_olo["BILL OTC"] == 0]
    df_b = df_olo[df_olo["BILL OTC"] != 0]
    df_c = pd.DataFrame(columns=df_olo.columns)  # Rapel/Adjustment - kosong (lihat catatan di header script)

    row = 7
    ws.cell(row=row, column=1, value="A. Layanan Existing").font = BOLD
    row += 1
    write_table_header(ws, row)
    header_a = row
    row += 1
    data_a_start = row
    recs_a = [build_detail_row(r, i + 1, alamat_map) for i, (_, r) in enumerate(df_a.iterrows())]
    data_a_end = write_data_rows(ws, data_a_start, recs_a)
    row = max(data_a_end, data_a_start) + 1
    subtotal_a_row = row
    write_subtotal_row(ws, subtotal_a_row, data_a_start, data_a_end)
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
        ws.cell(row=row + 1, column=1, value=2).font = NORMAL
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

    return {
        "sheet": sheet_title,
        "record_existing": len(df_a),
        "record_ao": len(df_b),
        "cell_otc_a": f"J{subtotal_a_row}", "cell_mrc_a": f"K{subtotal_a_row}", "cell_sub_a": f"M{subtotal_a_row}",
        "cell_otc_b": f"J{subtotal_b_row}", "cell_mrc_b": f"K{subtotal_b_row}", "cell_sub_b": f"M{subtotal_b_row}",
    }


def build_dashboard_sheet(wb, df):
    ws = wb.create_sheet("DATA_DASHBOARD")
    ws.sheet_state = 'hidden'  # Sembunyikan agar tidak terlihat user saat buka Excel
    
    headers = ["OLO", "LOKASI", "STATUS", "TAGIHAN_OTC", "RECURRING_RAPEL", "SUB_TOTAL"]
    for col, h in enumerate(headers, 1):
        ws.cell(row=1, column=col, value=h).font = BOLD
        
    row = 2
    for _, r in df.iterrows():
        olo = str(r.get("OLO", ""))
        lokasi = str(r.get("DISTRICT", ""))
        
        bill_otc = r.get("BILL OTC", 0)
        bill_otc = float(bill_otc) if pd.notna(bill_otc) else 0.0
        status = "Layanan Existing" if bill_otc == 0 else "Penambahan SSL Baru"
        
        mrc = r.get("BILL MRC/PRORATED", 0)
        mrc = float(mrc) if pd.notna(mrc) else 0.0
        
        sub = r.get("NILAI TAGIHAN", 0)
        sub = float(sub) if pd.notna(sub) else 0.0
        
        ws.cell(row=row, column=1, value=olo)
        ws.cell(row=row, column=2, value=lokasi)
        ws.cell(row=row, column=3, value=status)
        ws.cell(row=row, column=4, value=bill_otc)
        ws.cell(row=row, column=5, value=mrc)
        ws.cell(row=row, column=6, value=sub)
        row += 1

def build_summary_sheet(wb, summary_rows):
    ws = wb.create_sheet("SUMMARY TIF 4", 0)
    ws.column_dimensions["A"].width = 18.5
    ws.column_dimensions["B"].width = 14.6
    ws.column_dimensions["C"].width = 7.8
    ws.column_dimensions["D"].width = 20
    ws.column_dimensions["E"].width = 24
    ws.column_dimensions["F"].width = 17.5

    ws.cell(row=1, column=3, value="Values").font = BOLD
    headers = ["OLO", "STATUS", "RECORD", "Sum of TAGIHAN_OTC", "Sum of RECURRING_RAPEL", "Sum of SUB_TOTAL"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=2, column=i, value=h).font = BOLD

    row = 3
    grand_total_rows = []
    for info in summary_rows:
        olo, has_existing, has_ao = info["olo"], info["record_existing"] > 0, info["record_ao"] > 0
        sheet = info["sheet"]
        first_row = row
        if has_existing:
            ws.cell(row=row, column=1, value=olo)
            ws.cell(row=row, column=2, value="Layanan Existing")
            ws.cell(row=row, column=3, value=info["record_existing"])
            ws.cell(row=row, column=4, value=f"='{sheet}'!{info['cell_otc_a']}")
            ws.cell(row=row, column=5, value=f"='{sheet}'!{info['cell_mrc_a']}")
            ws.cell(row=row, column=6, value=f"='{sheet}'!{info['cell_sub_a']}")
            row += 1
        if has_ao:
            ws.cell(row=row, column=1, value=None if has_existing else olo)
            ws.cell(row=row, column=2, value="AO")
            ws.cell(row=row, column=3, value=info["record_ao"])
            ws.cell(row=row, column=4, value=f"='{sheet}'!{info['cell_otc_b']}")
            ws.cell(row=row, column=5, value=f"='{sheet}'!{info['cell_mrc_b']}")
            ws.cell(row=row, column=6, value=f"='{sheet}'!{info['cell_sub_b']}")
            row += 1
        total_row = row
        ws.cell(row=total_row, column=1, value=f"{olo} Total").font = BOLD
        ws.cell(row=total_row, column=3, value=f"=SUM(C{first_row}:C{total_row - 1})").font = BOLD
        ws.cell(row=total_row, column=4, value=f"=SUM(D{first_row}:D{total_row - 1})").font = BOLD
        ws.cell(row=total_row, column=5, value=f"=SUM(E{first_row}:E{total_row - 1})").font = BOLD
        ws.cell(row=total_row, column=6, value=f"=SUM(F{first_row}:F{total_row - 1})").font = BOLD
        for c in range(3, 7):
            ws.cell(row=total_row, column=c).number_format = "#,##0"
        grand_total_rows.append(total_row)
        row += 1

    gt_row = row
    ws.cell(row=gt_row, column=1, value="Grand Total").font = BOLD
    for c, col_letter in zip(range(3, 7), "CDEF"):
        refs = "+".join(f"{col_letter}{r}" for r in grand_total_rows)
        ws.cell(row=gt_row, column=c, value=f"={refs}").font = BOLD
        ws.cell(row=gt_row, column=c).number_format = "#,##0"
    for c in (3, 4, 5, 6):
        ws.cell(row=r if False else gt_row, column=c)

    for rr in range(3, gt_row + 1):
        for cc in range(1, 7):
            cell = ws.cell(row=rr, column=cc)
            if not cell.font.b:
                cell.font = NORMAL
            if cc in (4, 5, 6):
                cell.number_format = "#,##0"


def main(raw_path, out_path):
    import re
    df = load_raw(raw_path)
    sheet_name = find_raw_sheet(raw_path)
    period_label = None
    tgl = pd.to_datetime(df["TANGGAL PS"], errors="coerce")
    
    bulan_map_id = {1: "JANUARI", 2: "FEBRUARI", 3: "MARET", 4: "APRIL", 5: "MEI", 6: "JUNI",
                     7: "JULI", 8: "AGUSTUS", 9: "SEPTEMBER", 10: "OKTOBER", 11: "NOVEMBER", 12: "DESEMBER"}
                     
    found_month = None
    found_year = None
    sheet_upper = sheet_name.upper()
    for m_num, m_name in bulan_map_id.items():
        if m_name in sheet_upper:
            found_month = m_num
            break
            
    year_match = re.search(r"\b(20\d{2})\b", sheet_name)
    if year_match:
        found_year = int(year_match.group(1))
        
    import os
    file_name = os.path.basename(raw_path)
    file_upper = file_name.upper()
    for m_num, m_name in bulan_map_id.items():
        if m_name in file_upper and not found_month:
            found_month = m_num
    year_match = re.search(r"\b(20\d{2})\b", file_name)
    if year_match and not found_year:
        found_year = int(year_match.group(1))
        
    if found_month and found_year:
        usage_m = found_month
        usage_y = found_year
    elif tgl.notna().any():
        contoh = tgl.dropna().max()
        usage_m = contoh.month
        usage_y = contoh.year
    else:
        usage_m = None
        usage_y = None
        
    if usage_m and usage_y:
        billing_m = usage_m + 1
        billing_y = usage_y
        if billing_m > 12:
            billing_m = 1
            billing_y += 1
        usage_str = f"{bulan_map_id[usage_m]} {usage_y}"
        billing_str = f"{bulan_map_id[billing_m]} {billing_y}"
        period_label = f"PERIODE PENAGIHAN {billing_str} USAGE {usage_str}"
    df["_PERIOD_LABEL"] = period_label or ""

    alamat_map = load_alamat_lookup(ALAMAT_LOOKUP_FILE)

    wb = Workbook()
    wb.remove(wb.active)

    summary_rows = []
    for olo, df_olo in df.groupby("OLO", sort=True):
        info = build_customer_sheet(wb, str(olo), df_olo, alamat_map)
        info["olo"] = str(olo)
        summary_rows.append(info)

    build_summary_sheet(wb, summary_rows)
    build_dashboard_sheet(wb, df)
    wb.save(out_path)
    print(f"Selesai. {len(summary_rows)} sheet OLO dibuat -> {out_path}")


if __name__ == "__main__":
    if len(sys.argv) != 3:
        print("Pemakaian: python olah_tif4.py <file_mentah.xlsx> <file_output.xlsx>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
