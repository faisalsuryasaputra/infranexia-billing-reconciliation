# infrastructure/excel_writer.py
# Clean Architecture: Layer 3 - Infrastructure (Excel Writer & Report Builder)
from datetime import datetime
import pandas as pd
from openpyxl.utils import get_column_letter
from domain.constants import BOLD, BORDER, FILL_TOTAL, ALIGN_RIGHT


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
