# infrastructure/excel_writer.py
# Clean Architecture: Layer 3 - Infrastructure (Excel Writer & Report Builder)
from datetime import datetime
import pandas as pd
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from domain.constants import (
    HEADER_COLS,
    MONEY_COLS,
    FONT_NAME,
    BOLD,
    TITLE_FONT,
    NORMAL,
    FONT_WHITE_BOLD,
    FILL_HEADER,
    FILL_TOTAL,
    FILL_C_EXTRA,
    FILL_EVEN,
    FILL_ODD,
    THIN_BORDER,
    BORDER,
    ALIGN_CENTER,
    ALIGN_LEFT,
    ALIGN_RIGHT,
    ALIGN_HEADER,
    get_olo_info,
)


def build_detail_row(row, no, alamat_map):
    """
    Mengonversi baris data mentah dari DataFrame menjadi format dictionary standar
    yang siap dituliskan sel-demi-sel ke worksheet Excel pelanggan.
    
    Cara Kerja (Junior Programmer Note):
    - Membersihkan penulisan ID/SID dari akhiran desimal (.0).
    - Melakukan lookup alamat dari alamat_map jika alamat di kolom raw tidak lengkap.
    - Menyiapkan format tanggal yang sesuai untuk kolom TANGGAL_AKTIVASI.
    """
    # Jika baris ini berasal dari data yang sudah diformat (memiliki kolom TANGGAL_AKTIVASI atau NO_ORDER)
    if "TANGGAL_AKTIVASI" in row or "NO_ORDER" in row:
        tgl_ps = row.get("TANGGAL_AKTIVASI")
        # Pastikan tipe datetime
        if tgl_ps and not isinstance(tgl_ps, datetime) and not pd.isna(tgl_ps):
            try:
                tgl_ps = pd.to_datetime(tgl_ps).to_pydatetime()
            except:
                pass
                
        sid = str(row.get("SID", "")) if pd.notna(row.get("SID", "")) else ""
        if sid.endswith(".0"):
            sid = sid[:-2]
        no_internet = str(row.get("NO_INTERNET", "")) if pd.notna(row.get("NO_INTERNET", "")) else ""
        if no_internet.endswith(".0"):
            no_internet = no_internet[:-2]
            
        return {
            "NO": no,
            "NO_ORDER": row.get("NO_ORDER") if pd.notna(row.get("NO_ORDER")) else "",
            "LAYANAN": row.get("LAYANAN") if pd.notna(row.get("LAYANAN")) else "",
            "BW_MBPS": row.get("BW_MBPS"),
            "OTC": row.get("OTC") if pd.notna(row.get("OTC")) else 0,
            "MRC": row.get("MRC") if pd.notna(row.get("MRC")) else 0,
            "SID": sid,
            "NO_INTERNET": no_internet,
            "TANGGAL_AKTIVASI": tgl_ps,
            "TAGIHAN_OTC": row.get("TAGIHAN_OTC") if pd.notna(row.get("TAGIHAN_OTC")) else 0,
            "RECURRING_RAPEL": row.get("RECURRING_RAPEL") if pd.notna(row.get("RECURRING_RAPEL")) else 0,
            "ADD_ON": row.get("ADD_ON"),
            "SUB_TOTAL": row.get("SUB_TOTAL") if pd.notna(row.get("SUB_TOTAL")) else 0,
            "LOKASI": row.get("LOKASI") if pd.notna(row.get("LOKASI")) else "",
            "ALAMAT": row.get("ALAMAT") if pd.notna(row.get("ALAMAT")) else "",
            "BULAN": tgl_ps.strftime("%Y%m") if (tgl_ps and isinstance(tgl_ps, datetime)) else (str(row.get("BULAN", "")) if pd.notna(row.get("BULAN", "")) else ""),
            "KETERANGAN": row.get("KETERANGAN", ""),
        }

    tgl_ps = row["TANGGAL PS"]
    if pd.isna(tgl_ps):
        tgl_ps = None
    elif not isinstance(tgl_ps, datetime):
        tgl_ps = pd.to_datetime(tgl_ps).to_pydatetime()

    sid = str(row["SID"]) if pd.notna(row["SID"]) else ""
    if sid.endswith(".0"):
        sid = sid[:-2]

    no_internet = str(row["NO INTERNET"]) if pd.notna(row["NO INTERNET"]) else ""
    if no_internet.endswith(".0"):
        no_internet = no_internet[:-2]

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
    """
    Menuliskan baris judul/header tabel ke worksheet Excel dengan styling corporate Telkom.
    
    Parameter:
        ws: Object openpyxl Worksheet.
        row (int): Nomor baris tempat header akan ditulis.
        has_extra_cols (bool): Apakah perlu menambahkan kolom tambahan untuk tabel mutasi (sebelah kanan).
        start_col (int): Kolom mulai penulisan (default: 1 / Kolom A).
    """
    for i, name in enumerate(HEADER_COLS):
        c = ws.cell(row=row, column=start_col + i, value=name)
        c.font = FONT_WHITE_BOLD
        c.fill = FILL_HEADER
        c.border = BORDER
        c.alignment = ALIGN_HEADER

    if has_extra_cols:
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
    """
    Menuliskan baris-baris data pelanggan ke dalam worksheet Excel serta menerapkan
    pola warna zebra striping (terang-gelap) dan format angka mata uang (Rupiah).
    
    Cara Kerja:
    - Baris genap menggunakan FILL_EVEN, baris ganjil menggunakan FILL_ODD.
    - Kolom dalam MONEY_COLS otomatis diformat '#,##0' agar bertanda ribuan.
    """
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
                cell.number_format = "#,##0"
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
        c.number_format = "#,##0"
        c.fill = FILL_TOTAL
        c.border = BORDER
        c.alignment = ALIGN_RIGHT
    return row


def build_customer_sheet(wb, olo_name, df_a, df_b, df_c, alamat_map, period_label):
    """
    Membangun lengkap 1 worksheet Excel yang didedikasikan untuk 1 mitra OLO.
    
    Struktur Layout Sheet (Junior Programmer Workflow):
    - Bagian Atas: Header Informasi Kontrak, Account, dan Periode.
    - Bagian Kiri (A-Q): Tabel A. Layanan Existing & B. Layanan Baru (Add-On / AO).
    - Bagian Kanan (S-AG): Tabel Daftar Layanan Mutasi (Upgrade/Downgrade/Cabut).
    - Bagian Bawah: Formula Excel SUM() untuk subtotal tiap kategori dan total akhir.
    
    Return:
        dict: OLOSummary berisi alamat referensi sel total (misal J15, K15) untuk dihubungkan ke sheet Summary.
    """
    sheet_title = f"TIF-4 {olo_name}"[:31]  # Nama sheet maksimal 31 karakter sesuai aturan Excel
    ws = wb.create_sheet(sheet_title)
    ws.sheet_view.showGridLines = False

    ws.print_area = "A1:Q1000"

    for i, width in enumerate([4, 24, 16, 10, 10, 10, 14, 16, 18, 13, 16, 10, 13, 14, 30, 10, 16]):
        ws.column_dimensions[get_column_letter(i + 1)].width = width
        ws.column_dimensions[get_column_letter(19 + i)].width = width
    ws.title = f"TIF-4 {olo_name}"

    info = get_olo_info(olo_name)

    kontrak_val = f"Contract/{info['kontrak']}" if info else "Contract/000"
    account_val = f"Customer Account : {info['account']}" if info else "Customer Account : -"

    ws.cell(row=1, column=1, value="LAMPIRAN BERITA ACARA SIAP OPERASI").font = TITLE_FONT
    ws.cell(row=2, column=1, value=kontrak_val).font = BOLD
    ws.cell(row=4, column=1, value=period_label).font = BOLD
    ws.cell(row=5, column=1, value=account_val).font = BOLD

    df_a_kiri = df_a.copy()
    df_a_kiri["KETERANGAN_PERUBAHAN"] = ""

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
        for i in range(2, len(HEADER_COLS) + 1):
            ws.cell(row=row, column=i).border = BORDER
            ws.cell(row=row + 1, column=i).border = BORDER

        data_c_end = data_c_start - 1

    row += 1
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
        "cell_otc_a": f"J{subtotal_a_row}",
        "cell_mrc_a": f"K{subtotal_a_row}",
        "cell_sub_a": f"M{subtotal_a_row}",
        "cell_otc_b": f"J{subtotal_b_row}",
        "cell_mrc_b": f"K{subtotal_b_row}",
        "cell_sub_b": f"M{subtotal_b_row}",
    }


def create_summary_sheet(wb, summary_rows):
    """
    Membuat worksheet utama 'SUMMARY TIF 4' di urutan paling depan (index 0) workbook,
    yang dikelompokkan menjadi Bagian I: Area KALIMANTAN dan Bagian II: Area KTI.
    """
    ws = wb.create_sheet("SUMMARY TIF 4", 0)
    ws.column_dimensions["A"].width = 24.0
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

    def render_area_section(title, rows_list, start_r):
        r = start_r
        # Header Wilayah (Section Banner)
        ws.cell(row=r, column=1, value=title).font = BOLD
        for col_i in range(1, 7):
            c_cell = ws.cell(row=r, column=col_i)
            c_cell.fill = FILL_HEADER
            c_cell.font = FONT_WHITE_BOLD
            c_cell.border = BORDER
        r += 1

        first_data_r = r
        if not rows_list:
            ws.cell(row=r, column=1, value="Tidak ada mitra OLO pada wilayah ini.").font = NORMAL
            for col_i in range(1, 7):
                ws.cell(row=r, column=col_i).border = BORDER
            r += 1
        else:
            for info in rows_list:
                olo, has_existing, has_ao = info["olo"], info["record_existing"] > 0, info["record_ao"] > 0
                sheet = info["sheet"]
                first_row = r
                if has_existing:
                    ws.cell(row=r, column=1, value=olo).border = BORDER
                    ws.cell(row=r, column=2, value="Layanan Existing").border = BORDER
                    ws.cell(row=r, column=3, value=info["record_existing"]).border = BORDER
                    ws.cell(row=r, column=4, value=f"='{sheet}'!{info['cell_otc_a']}").border = BORDER
                    ws.cell(row=r, column=5, value=f"='{sheet}'!{info['cell_mrc_a']}").border = BORDER
                    ws.cell(row=r, column=6, value=f"='{sheet}'!{info['cell_sub_a']}").border = BORDER
                    for c in range(4, 7):
                        ws.cell(row=r, column=c).number_format = "#,##0"
                    r += 1
                if has_ao:
                    ws.cell(row=r, column=1, value=olo).border = BORDER
                    ws.cell(row=r, column=2, value="AO").border = BORDER
                    ws.cell(row=r, column=3, value=info["record_ao"]).border = BORDER
                    ws.cell(row=r, column=4, value=f"='{sheet}'!{info['cell_otc_b']}").border = BORDER
                    ws.cell(row=r, column=5, value=f"='{sheet}'!{info['cell_mrc_b']}").border = BORDER
                    ws.cell(row=r, column=6, value=f"='{sheet}'!{info['cell_sub_b']}").border = BORDER
                    for c in range(4, 7):
                        ws.cell(row=r, column=c).number_format = "#,##0"
                    r += 1

                total_row = r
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
                r += 1

        sub_row = r
        ws.cell(row=sub_row, column=1, value=f"SUBTOTAL {title}").font = BOLD
        ws.cell(row=sub_row, column=1).border = BORDER
        ws.cell(row=sub_row, column=2).border = BORDER
        ws.cell(row=sub_row, column=3, value=f"=SUMIF(B{first_data_r}:B{sub_row - 1}, \"<>\", C{first_data_r}:C{sub_row - 1})").font = BOLD
        ws.cell(row=sub_row, column=3).border = BORDER
        ws.cell(row=sub_row, column=4, value=f"=SUMIF(B{first_data_r}:B{sub_row - 1}, \"<>\", D{first_data_r}:D{sub_row - 1})").font = BOLD
        ws.cell(row=sub_row, column=4).border = BORDER
        ws.cell(row=sub_row, column=5, value=f"=SUMIF(B{first_data_r}:B{sub_row - 1}, \"<>\", E{first_data_r}:E{sub_row - 1})").font = BOLD
        ws.cell(row=sub_row, column=5).border = BORDER
        ws.cell(row=sub_row, column=6, value=f"=SUMIF(B{first_data_r}:B{sub_row - 1}, \"<>\", F{first_data_r}:F{sub_row - 1})").font = BOLD
        ws.cell(row=sub_row, column=6).border = BORDER
        for c in range(4, 7):
            ws.cell(row=sub_row, column=c).number_format = "#,##0"
            ws.cell(row=sub_row, column=c).fill = FILL_TOTAL
        ws.cell(row=sub_row, column=1).fill = FILL_TOTAL
        r += 2
        return r, sub_row

    kalimantan_rows = [r for r in summary_rows if r.get("area", "KALIMANTAN") == "KALIMANTAN"]
    kti_rows = [r for r in summary_rows if r.get("area", "KALIMANTAN") == "KTI"]

    row, subtotal_kal_row = render_area_section("AREA KALIMANTAN (10 OLO EXISTING)", kalimantan_rows, 2)
    row, subtotal_kti_row = render_area_section("AREA KTI (KAWASAN TIMUR INDONESIA)", kti_rows, row)

    grand_total_row = row
    ws.cell(row=grand_total_row, column=1, value="GRAND TOTAL TIF-4 (KALIMANTAN + KTI)").font = BOLD
    ws.cell(row=grand_total_row, column=1).border = BORDER
    ws.cell(row=grand_total_row, column=1).fill = FILL_TOTAL
    ws.cell(row=grand_total_row, column=2).border = BORDER
    ws.cell(row=grand_total_row, column=2).fill = FILL_TOTAL

    ws.cell(row=grand_total_row, column=3, value=f"=C{subtotal_kal_row}+C{subtotal_kti_row}").font = BOLD
    ws.cell(row=grand_total_row, column=3).border = BORDER
    ws.cell(row=grand_total_row, column=3).fill = FILL_TOTAL

    ws.cell(row=grand_total_row, column=4, value=f"=D{subtotal_kal_row}+D{subtotal_kti_row}").font = BOLD
    ws.cell(row=grand_total_row, column=4).border = BORDER
    ws.cell(row=grand_total_row, column=4).fill = FILL_TOTAL

    ws.cell(row=grand_total_row, column=5, value=f"=E{subtotal_kal_row}+E{subtotal_kti_row}").font = BOLD
    ws.cell(row=grand_total_row, column=5).border = BORDER
    ws.cell(row=grand_total_row, column=5).fill = FILL_TOTAL

    ws.cell(row=grand_total_row, column=6, value=f"=F{subtotal_kal_row}+F{subtotal_kti_row}").font = BOLD
    ws.cell(row=grand_total_row, column=6).border = BORDER
    ws.cell(row=grand_total_row, column=6).fill = FILL_TOTAL

    for c in range(4, 7):
        ws.cell(row=grand_total_row, column=c).number_format = "#,##0"

