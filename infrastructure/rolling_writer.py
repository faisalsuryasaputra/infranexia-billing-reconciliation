# infrastructure/rolling_writer.py
# ==============================================================================
# CLEAN ARCHITECTURE: LAYER 3 - INFRASTRUCTURE (ROLLING PIPELINE EXCEL WRITER)
# ==============================================================================
from datetime import datetime
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font

from domain.constants import (
    HEADER_COLS, MONEY_COLS, FONT_NAME, BOLD, TITLE_FONT, NORMAL,
    FONT_WHITE_BOLD, FILL_HEADER, FILL_TOTAL, FILL_EVEN, FILL_ODD,
    FILL_CHURN, FILL_WARN, FILL_BARU, FILL_INDIKASI,
    BORDER, ALIGN_CENTER, ALIGN_LEFT, ALIGN_RIGHT, ALIGN_HEADER,
    SHORT_NAME_TO_FULL, SHORT_NAME_TO_INFO,
    KET_INDIKASI_CABUT, KET_INDIKASI_HILANG, KET_PASANG_BARU,
)


def _fill_for_ket(ket):
    k = str(ket).strip()
    if k == KET_PASANG_BARU:
        return FILL_BARU
    if k in (KET_INDIKASI_CABUT, KET_INDIKASI_HILANG):
        return FILL_INDIKASI
    return None


def _write_header_row(ws, row, start_col=1):
    for i, name in enumerate(HEADER_COLS):
        c = ws.cell(row=row, column=start_col + i, value=name)
        c.font = FONT_WHITE_BOLD
        c.fill = FILL_HEADER
        c.border = BORDER
        c.alignment = ALIGN_HEADER


def _write_data_row(ws, row, rec, start_col=1):
    center_cols = {"NO", "NO_ORDER", "SID", "NO_INTERNET", "TANGGAL_AKTIVASI", "BULAN", "BW_MBPS"}
    left_cols   = {"LAYANAN", "LOKASI", "ALAMAT", "KETERANGAN"}
    special_fill = _fill_for_ket(rec.get("KETERANGAN", ""))
    zebra_fill = FILL_EVEN if row % 2 == 0 else FILL_ODD
    for i, key in enumerate(HEADER_COLS):
        val  = rec.get(key)
        cell = ws.cell(row=row, column=start_col + i, value=val)
        cell.font   = NORMAL
        cell.border = BORDER
        cell.fill   = special_fill if special_fill else zebra_fill
        if key in MONEY_COLS:
            cell.number_format = "#,##0"
            cell.alignment     = ALIGN_RIGHT
        elif key in center_cols:
            cell.alignment = ALIGN_CENTER
        elif key in left_cols:
            cell.alignment = ALIGN_LEFT
        if key == "TANGGAL_AKTIVASI" and isinstance(val, datetime):
            cell.number_format = "dd/mm/yyyy"


def _write_subtotal_row(ws, row, data_start, data_end, start_col=1, label="SUBTOTAL"):
    lbl_cell = ws.cell(row=row, column=start_col, value=label)
    lbl_cell.font   = BOLD
    lbl_cell.fill   = FILL_TOTAL
    lbl_cell.border = BORDER
    # Kolom di HEADER_COLS (1-based index):
    # TAGIHAN_OTC = col 10 (J), RECURRING_RAPEL = col 11 (K), ADD_ON = col 12 (L), SUB_TOTAL = col 13 (M)
    for col_offset in [10, 11, 12, 13]:
        col_idx = start_col + col_offset - 1
        letter  = get_column_letter(col_idx)
        formula = f"=SUM({letter}{data_start}:{letter}{data_end})" if data_end >= data_start else 0
        c = ws.cell(row=row, column=col_idx, value=formula)
        c.font = BOLD; c.number_format = "#,##0"; c.fill = FILL_TOTAL
        c.border = BORDER; c.alignment = ALIGN_RIGHT
    return row


def _build_record(src, no):
    import pandas as pd
    tgl = src.get("TANGGAL_AKTIVASI")
    if tgl is not None and not isinstance(tgl, datetime):
        try:
            tgl = pd.to_datetime(str(tgl)).to_pydatetime()
        except Exception:
            tgl = None
    bulan = src.get("BULAN", "")
    if not bulan and isinstance(tgl, datetime):
        bulan = tgl.strftime("%Y%m")
    def _n(v):
        try: return float(v) if v not in (None, "") else 0.0
        except: return 0.0
    return {
        "NO": no, "NO_ORDER": src.get("NO_ORDER",""), "LAYANAN": src.get("LAYANAN",""),
        "BW_MBPS": src.get("BW_MBPS"), "OTC": _n(src.get("OTC",0)),
        "MRC": _n(src.get("MRC",0)), "SID": src.get("SID",""),
        "NO_INTERNET": src.get("NO_INTERNET",""), "TANGGAL_AKTIVASI": tgl,
        "TAGIHAN_OTC": _n(src.get("TAGIHAN_OTC",0)), "RECURRING_RAPEL": _n(src.get("RECURRING_RAPEL",0)),
        "ADD_ON": _n(src.get("ADD_ON",0)), "SUB_TOTAL": _n(src.get("SUB_TOTAL",0)),
        "LOKASI": src.get("LOKASI",""), "ALAMAT": src.get("ALAMAT",""),
        "BULAN": str(bulan) if bulan else "", "KETERANGAN": src.get("KETERANGAN",""),
    }


def build_rolling_olo_sheet(wb, olo_short, existing_rows, baru_rows, period_label, adjustment_rows=None):
    if adjustment_rows is None:
        adjustment_rows = []

    sheet_title = f"TIF-4 {olo_short}"[:31]
    ws = wb.create_sheet(sheet_title)
    ws.sheet_view.showGridLines = False
    ws.print_area = "A1:Q1000"
    col_widths = [4, 24, 16, 10, 10, 10, 14, 16, 18, 13, 16, 10, 13, 14, 30, 10, 28]
    for i, w in enumerate(col_widths):
        ws.column_dimensions[get_column_letter(i + 1)].width = w

    info         = SHORT_NAME_TO_INFO.get(olo_short, {})
    nama_lengkap = SHORT_NAME_TO_FULL.get(olo_short, olo_short)
    kontrak_val  = f"Contract/{info.get('kontrak', '-')}"
    account_val  = f"Customer Account : {info.get('account', '-')}"

    ws.cell(row=1, column=1, value="LAMPIRAN BERITA ACARA SIAP OPERASI").font = TITLE_FONT
    ws.cell(row=2, column=1, value=kontrak_val).font = BOLD
    ws.cell(row=3, column=1, value=nama_lengkap).font = NORMAL
    ws.cell(row=4, column=1, value=period_label).font = BOLD
    ws.cell(row=5, column=1, value=account_val).font = BOLD

    # Section A
    row = 7
    ws.cell(row=row, column=1, value="A. Layanan Existing").font = BOLD
    row += 1
    _write_header_row(ws, row)
    row += 1
    data_a_start = row
    for idx, rec in enumerate(existing_rows):
        _write_data_row(ws, row, _build_record(rec, idx + 1))
        row += 1
    data_a_end = row - 1
    subtotal_a  = row
    _write_subtotal_row(ws, subtotal_a, data_a_start, data_a_end, label="SUBTOTAL A")
    row += 2

    # Section B
    ws.cell(row=row, column=1, value="B. Pelanggan Baru (Pasang Baru)").font = BOLD
    row += 1
    _write_header_row(ws, row)
    row += 1
    data_b_start = row
    for idx, rec in enumerate(baru_rows):
        _write_data_row(ws, row, _build_record(rec, idx + 1))
        row += 1
    data_b_end = row - 1
    subtotal_b  = row
    _write_subtotal_row(ws, subtotal_b, data_b_start, data_b_end, label="SUBTOTAL B")
    row += 2

    # Section C
    ws.cell(row=row, column=1, value="C. Rapel/Adjustment").font = BOLD
    row += 1
    _write_header_row(ws, row)
    row += 1
    data_c_start = row
    if adjustment_rows:
        for idx, rec in enumerate(adjustment_rows):
            _write_data_row(ws, row, _build_record(rec, idx + 1))
            row += 1
        data_c_end = row - 1
    else:
        # Default 2 empty boxed rows
        for empty_no in [1, 2]:
            ws.cell(row=row, column=1, value=empty_no).font = NORMAL
            ws.cell(row=row, column=1).border = BORDER
            for col_idx in range(2, len(HEADER_COLS) + 1):
                ws.cell(row=row, column=col_idx).border = BORDER
            row += 1
        data_c_end = data_c_start - 1

    subtotal_c = row
    _write_subtotal_row(ws, subtotal_c, data_c_start, data_c_end, label="SUBTOTAL C")
    row += 2

    # Jumlah Total (A+B+C)
    total_row = row
    lbl = ws.cell(row=total_row, column=1, value="JUMLAH TOTAL (A+B+C)")
    lbl.font = BOLD; lbl.fill = FILL_TOTAL; lbl.border = BORDER
    for col_idx in [10, 11, 12, 13]:
        letter = get_column_letter(col_idx)
        c = ws.cell(row=total_row, column=col_idx, value=f"={letter}{subtotal_a}+{letter}{subtotal_b}+{letter}{subtotal_c}")
        c.font = BOLD; c.fill = FILL_TOTAL; c.number_format = "#,##0"
        c.border = BORDER; c.alignment = ALIGN_RIGHT
    row = total_row + 2
    ws.cell(row=row, column=1, value="Note:").font = NORMAL
    ws.cell(row=row+1, column=1,
            value="Lampiran BA Rekon ini akan menjadi dasar penagihan untuk bulan selanjutnya "
                  "kecuali ada perubahan/deaktivasi layanan dan atau penambahan SSL barunya")

    sub_l = get_column_letter(13) # Kolom M = SUB_TOTAL
    return {
        "sheet": sheet_title, "olo": olo_short,
        "record_existing": len(existing_rows), "record_baru": len(baru_rows),
        "record_adjustment": len(adjustment_rows),
        "cell_sub_a": f"{sub_l}{subtotal_a}", "cell_sub_b": f"{sub_l}{subtotal_b}",
        "cell_sub_c": f"{sub_l}{subtotal_c}",
        "cell_total": f"{sub_l}{total_row}",
        "cell_otc_a": f"{get_column_letter(10)}{subtotal_a}",
        "cell_mrc_a": f"{get_column_letter(11)}{subtotal_a}",
        "cell_otc_b": f"{get_column_letter(10)}{subtotal_b}",
        "cell_mrc_b": f"{get_column_letter(11)}{subtotal_b}",
        "cell_otc_c": f"{get_column_letter(10)}{subtotal_c}",
        "cell_mrc_c": f"{get_column_letter(11)}{subtotal_c}",
    }


def build_summary_tif4_sheet(wb, summary_rows, period_label=""):
    ws = wb.create_sheet("SUMMARY TIF 4", 0)
    ws.column_dimensions["A"].width = 16
    ws.column_dimensions["B"].width = 32
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 16
    ws.column_dimensions["E"].width = 22

    headers = ["OLO (Short)", "NAMA PERUSAHAAN", "SECTION", "JUMLAH RECORD", "SUB_TOTAL"]
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=i, value=h)
        c.font = FONT_WHITE_BOLD; c.fill = FILL_HEADER
        c.border = BORDER; c.alignment = ALIGN_HEADER

    r = 2
    grand_total_refs = []
    for info in summary_rows:
        olo   = info["olo"]; sheet = info["sheet"]
        nama  = SHORT_NAME_TO_FULL.get(olo, olo)
        for section, rec_count, cell_key in [
            ("A. Layanan Existing", info["record_existing"],   "cell_sub_a"),
            ("B. Pelanggan Baru",   info["record_baru"],       "cell_sub_b"),
            ("C. Rapel/Adjustment", info.get("record_adjustment", 0), "cell_sub_c"),
        ]:
            ws.cell(row=r, column=1, value=olo).border = BORDER
            ws.cell(row=r, column=2, value=nama).border = BORDER
            ws.cell(row=r, column=3, value=section).border = BORDER
            ws.cell(row=r, column=4, value=rec_count).border = BORDER
            c_s = ws.cell(row=r, column=5, value=f"='{sheet}'!{info[cell_key]}")
            c_s.border = BORDER; c_s.number_format = "#,##0"
            grand_total_refs.append(f"E{r}")
            r += 1
        # Subtotal OLO
        ws.cell(row=r, column=1, value=f"{olo} TOTAL").font = BOLD
        for ci in range(1, 6):
            ws.cell(row=r, column=ci).fill = FILL_TOTAL
            ws.cell(row=r, column=ci).border = BORDER
        ws.cell(row=r, column=4, value=f"=SUM(D{r-3}:D{r-1})").font = BOLD
        c_tot = ws.cell(row=r, column=5, value=f"=SUM(E{r-3}:E{r-1})")
        c_tot.font = BOLD; c_tot.fill = FILL_TOTAL; c_tot.number_format = "#,##0"
        r += 1

    gt_row = r
    ws.cell(row=gt_row, column=1, value="GRAND TOTAL TIF-4").font = BOLD
    for ci in range(1, 6):
        ws.cell(row=gt_row, column=ci).fill = FILL_TOTAL
        ws.cell(row=gt_row, column=ci).border = BORDER
    c_gt = ws.cell(row=gt_row, column=5,
                   value=f"=SUM({','.join(grand_total_refs)})" if grand_total_refs else 0)
    c_gt.font = Font(name=FONT_NAME, bold=True, size=12)
    c_gt.number_format = "#,##0"
    ws.cell(row=gt_row + 2, column=1, value=f"Periode: {period_label}").font = NORMAL


def build_churn_sheet(wb, all_churn_rows):
    ws = wb.create_sheet("Pelanggan Cabut")
    for i, w in enumerate([14, 18, 14, 18, 12, 14, 30, 45], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    headers = ["OLO","NO_INTERNET","SID","LAYANAN","MRC","SUB_TOTAL (Bln Lalu)","KETERANGAN_CHURN","PERHATIAN"]
    for i, h in enumerate(headers, 1):
        c = ws.cell(row=1, column=i, value=h)
        c.font = FONT_WHITE_BOLD; c.fill = FILL_HEADER
        c.border = BORDER; c.alignment = ALIGN_HEADER
    for r, row in enumerate(all_churn_rows, 2):
        fill = FILL_WARN if row.get("PERHATIAN") else FILL_CHURN
        vals = [
            row.get("OLO",""), row.get("NO_INTERNET",""), row.get("SID",""),
            row.get("LAYANAN",""), row.get("MRC",0), row.get("SUB_TOTAL",0),
            row.get("KETERANGAN_CHURN","Eksekusi Churn dari bulan lalu"),
            row.get("PERHATIAN",""),
        ]
        for ci, val in enumerate(vals, 1):
            c = ws.cell(row=r, column=ci, value=val)
            c.border = BORDER; c.fill = fill
            if ci in (5, 6):
                c.number_format = "#,##0"; c.alignment = ALIGN_RIGHT


def build_catatan_sheet(wb, assumptions=None, period_label=""):
    ws = wb.create_sheet("CATATAN")
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 80
    ws.cell(row=1, column=1, value="CATATAN ASUMSI & METODOLOGI").font = TITLE_FONT
    ws.cell(row=2, column=1, value=f"Pipeline Rolling TIF-4 | {period_label}").font = BOLD
    default_asumsi = [
        ("PRIMARY KEY",          "NO_INTERNET (kolom 'NO INTERNET' di data mentah). Strip spasi & trailing .0"),
        ("DEDUP NO_INTERNET",    "Jika satu NO_INTERNET muncul >1 baris di mentah, simpan baris TANGGAL PS terbaru"),
        ("FILTER OLO TARGET",    "10 OLO: AULIANET, BAGUSNET, CYBERNET, KHAMSANET, LINTASMAYA, NEXPLUS, UWAIS, TEENNET, COMTEL, TIGAPILAR"),
        ("RULE D — CHURN",       "NO_INTERNET dgn KETERANGAN='Tabel A - Indikasi Cabut (Sistem 0)' di Master → DROP total, pindah ke sheet Pelanggan Cabut. Eksekusi TANPA SYARAT."),
        ("TABEL B — PASANG BARU","NO_INTERNET ada di mentah tapi TIDAK ada di Master → Pasang Baru"),
        ("TABEL A — EXISTING",   "NO_INTERNET ada di Master DAN di mentah dgn NILAI TAGIHAN > 0"),
        ("CEK TETAP vs UPDATE",  "Bandingkan LAYANAN (=PAKET) dan MRC (=BIAYA BERLANGGANAN). Sama → Tetap. Beda → Update (Upgrade/Downgrade)."),
        ("ANOMALI OTC",          "Jika BILL OTC > 0 untuk existing: abaikan tagihan mentah, tagih MRC flat. Suffix '(OTC Diabaikan)' di KETERANGAN."),
        ("PROTEKSI HARGA 0",     "NO_INTERNET di Master, NILAI TAGIHAN=0 di mentah → tarik data Master. KETERANGAN='Tabel A - Indikasi Cabut (Sistem 0)'"),
        ("PROTEKSI DATA HILANG", "NO_INTERNET di Master, tidak ada di mentah → tarik data Master. KETERANGAN='Tabel A - Indikasi Hilang (Sistem Miss)'"),
        ("ROLLING CHAIN",        "Output bulan N = Master bulan N+1. Pool existing = Tabel A + Tabel B dari output sebelumnya."),
        ("KOLOM BULAN",          "Dari TANGGAL PS diformat YYYYMM — bulan AKTIVASI, bukan bulan tagihan"),
        ("KOLOM ALAMAT",         "Rekonstruksi best-effort: 'NAMA | PHONE | Tikor: LAT,LON | DISTRICT | BWM | ODP: HOST'"),
        ("BW_MBPS",              "Dikosongkan (bandwidth sudah terwakili di kode LAYANAN)"),
        ("FORMULA EXCEL",        "Semua subtotal menggunakan formula SUM(), bukan angka hardcode."),
    ]
    rows_to_write = assumptions if assumptions else default_asumsi
    for r, (key, val) in enumerate(rows_to_write, 4):
        c_key = ws.cell(row=r, column=1, value=key)
        c_key.font = BOLD; c_key.border = BORDER; c_key.alignment = ALIGN_LEFT
        c_val = ws.cell(row=r, column=2, value=val)
        c_val.font = NORMAL; c_val.border = BORDER; c_val.alignment = ALIGN_LEFT
