# infrastructure/history_repo.py
# ==============================================================================
# CLEAN ARCHITECTURE: LAYER 3 - INFRASTRUCTURE (HISTORY REPOSITORY)
# ==============================================================================
# File ini bertindak sebagai Repositori (Data Access Object) untuk penyimpanan
# histori. Bertanggung jawab membaca data arsip bulan sebelumnya dari format
# arsip ZIP/Excel dan menyimpan salinan arsip baru berserta metadatanya ke disk.
# ==============================================================================

import os
import io
import json
import shutil
import zipfile
import pandas as pd
from .excel_reader import get_excel_engine


def read_history_data(history_path):
    """
    Membaca arsip laporan bulan sebelumnya (.zip atau .xlsx) untuk membentuk
    kamus referensi (dictionary lookup) berdasarkan SID/NO_INTERNET.
    
    Cara Kerja (Junior Programmer Note):
    1. Mengecek apakah path histori ada. Jika tidak ada, kembalikan dict kosong {}.
    2. Jika file berupa ZIP, buka di dalam memori (io.BytesIO) tanpa perlu mengekstrak file ke disk.
       Ambil file .xlsx pertama di dalam arsip ZIP tersebut.
    3. Baca setiap worksheet (kecuali sheet 'SUMMARY').
    4. Ambil nomor layanan (NO_INTERNET / SID) di kolom ke-7 (indeks 6 atau 7) sebagai kunci unik (key).
    5. Simpan rincian finansial bulan lalu (MRC, OTC, SUB_TOTAL, dll) ke dalam dictionary.
    
    Parameter:
        history_path (Optional[str]): Lokasi file ZIP/Excel riwayat N-1.
    
    Return:
        dict[str, dict]: Mapping NO_INTERNET/SID ke detail data pelanggan bulan sebelumnya.
    """
    history_dict = {}
    if not history_path:
        return history_dict

    try:
        if not os.path.exists(history_path):
            return history_dict

        if os.path.isdir(history_path):
            candidates = [
                os.path.join(history_path, f)
                for f in os.listdir(history_path)
                if (f.endswith('.xlsx') or f.endswith('.zip')) and not f.startswith('~$') and f.startswith('Hasil_TIF4_')
            ]
            if not candidates:
                return history_dict
            candidates.sort(key=lambda x: os.path.getmtime(x), reverse=True)
            history_path = candidates[0]

        xl = None
        if history_path.endswith(".zip"):
            with zipfile.ZipFile(history_path, "r") as z:
                xls_files = [f for f in z.namelist() if f.endswith(".xlsx")]
                if xls_files:
                    # Baca bytestream dari file zip ke memory buffer agar cepat
                    with z.open(xls_files[0]) as f:
                        xl = pd.ExcelFile(io.BytesIO(f.read()), engine="openpyxl")
        else:
            xl = pd.ExcelFile(history_path, engine=get_excel_engine(history_path))

        if not xl:
            return history_dict

        # Iterasi seluruh sheet (tiap OLO) kecuali sheet rekap/SUMMARY
        for sheet in xl.sheet_names:
            if "SUMMARY" in sheet.upper():
                continue
            df = pd.read_excel(xl, sheet_name=sheet, header=None)
            for _, row in df.iterrows():
                # Ambil NO_INTERNET (biasanya di kolom ke-8 / index 7) dan SID (kolom ke-7 / index 6)
                no_internet = str(row[7]).strip() if pd.notna(row[7]) else ""
                sid = str(row[6]).strip() if pd.notna(row[6]) else ""
                
                if no_internet.endswith(".0"):
                    no_internet = no_internet[:-2]
                if sid.endswith(".0"):
                    sid = sid[:-2]

                if (no_internet and no_internet.upper() != "NO_INTERNET" and no_internet != "nan") or \
                   (sid and sid.upper() != "SID" and sid != "nan"):

                    item_data = {
                        "NO_ORDER": row[1] if pd.notna(row[1]) else "",
                        "LAYANAN": row[2] if pd.notna(row[2]) else "",
                        "BW_MBPS": row[3] if pd.notna(row[3]) else "",
                        "OTC": row[4] if pd.notna(row[4]) else 0,
                        "MRC": row[5] if pd.notna(row[5]) else 0,
                        "TAGIHAN_OTC": row[9] if pd.notna(row[9]) else 0,
                        "RECURRING_RAPEL": row[10] if pd.notna(row[10]) else 0,
                        "ADD_ON": row[11] if pd.notna(row[11]) else 0,
                        "SUB_TOTAL": row[12] if pd.notna(row[12]) else 0,
                        "SID": sid,
                        "NO_INTERNET": no_internet
                    }
                    if no_internet and no_internet.upper() != "NO_INTERNET" and no_internet != "nan":
                        history_dict[no_internet] = item_data
                    if sid and sid.upper() != "SID" and sid != "nan":
                        history_dict[sid] = item_data
    except Exception as e:
        print(f"Error reading history: {e}")

    return history_dict


def save_history_copy(history_dir, out_filename, temp_output_zip, summary):
    """
    Menyimpan salinan arsip hasil rekonsiliasi ke database (ReportFile & HistoryReport)
    serta ke folder 'static/history/' sebagai cache lokal.
    """
    if not os.path.exists(history_dir):
        os.makedirs(history_dir)
    dest_path = os.path.join(history_dir, out_filename)
    shutil.copy2(temp_output_zip, dest_path)

    summary_json_path = os.path.join(history_dir, out_filename.replace(".zip", ".json"))
    with open(summary_json_path, "w") as f:
        json.dump(summary, f)

    # Simpan ke Database (HistoryReport & ReportFile BLOB)
    try:
        from infrastructure.database import db
        from infrastructure.models import HistoryReport, ReportFile
        
        with open(temp_output_zip, 'rb') as fp:
            content = fp.read()

        file_size = len(content)
        ftype = 'zip' if out_filename.endswith('.zip') else 'xlsx'
        
        report = HistoryReport.query.filter_by(filename=out_filename).first()
        if report:
            report.size_bytes = file_size
            report.summary_data = summary
        else:
            report = HistoryReport(
                filename=out_filename,
                period_label=out_filename.replace('.xlsx', '').replace('.zip', ''),
                file_type=ftype,
                size_bytes=file_size,
                summary_data=summary
            )
            db.session.add(report)
        db.session.flush()

        rf = ReportFile.query.filter_by(filename=out_filename).first()
        if rf:
            rf.file_content = content
            rf.size_bytes = file_size
            rf.history_report_id = report.id
        else:
            rf = ReportFile(
                filename=out_filename,
                file_type=ftype,
                file_content=content,
                size_bytes=file_size,
                history_report_id=report.id
            )
            db.session.add(rf)

        db.session.commit()
    except Exception as e_db:
        print(f"[WARN] Gagal menyimpan riwayat ke database: {e_db}")

    return dest_path, summary_json_path

