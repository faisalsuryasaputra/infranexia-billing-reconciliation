# infrastructure/history_repo.py
# Clean Architecture: Layer 3 - Infrastructure (History Repository for Filesystem Storage)
import os
import io
import json
import shutil
import zipfile
import pandas as pd
from .excel_reader import get_excel_engine


def read_history_data(history_path):
    """
    Membaca arsip laporan bulan sebelumnya (.zip atau .xlsx) untuk perbandingan SID/NO_INTERNET.
    """
    history_dict = {}
    if not history_path:
        return history_dict

    try:
        if not os.path.exists(history_path):
            return history_dict

        xl = None
        if history_path.endswith(".zip"):
            with zipfile.ZipFile(history_path, "r") as z:
                xls_files = [f for f in z.namelist() if f.endswith(".xlsx")]
                if xls_files:
                    with z.open(xls_files[0]) as f:
                        xl = pd.ExcelFile(io.BytesIO(f.read()), engine="openpyxl")
        else:
            xl = pd.ExcelFile(history_path, engine=get_excel_engine(history_path))

        if not xl:
            return history_dict

        for sheet in xl.sheet_names:
            if "SUMMARY" in sheet.upper():
                continue
            df = pd.read_excel(xl, sheet_name=sheet, header=None)
            for _, row in df.iterrows():
                no_internet = str(row[7]).strip() if pd.notna(row[7]) else ""
                if no_internet and no_internet.upper() != "NO_INTERNET" and no_internet != "nan":
                    if no_internet.endswith(".0"):
                        no_internet = no_internet[:-2]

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
                    if history_dict[no_internet]["SID"].endswith(".0"):
                        history_dict[no_internet]["SID"] = history_dict[no_internet]["SID"][:-2]
    except Exception as e:
        print(f"Error reading history: {e}")

    return history_dict


def save_history_copy(history_dir, out_filename, temp_output_zip, summary):
    """
    Menyimpan salinan arsip .zip dan .json metadata ke direktori static/history/ tanpa membatasi jumlah riwayat.
    """
    if not os.path.exists(history_dir):
        os.makedirs(history_dir)
    dest_path = os.path.join(history_dir, out_filename)
    shutil.copy2(temp_output_zip, dest_path)

    summary_json_path = os.path.join(history_dir, out_filename.replace(".zip", ".json"))
    with open(summary_json_path, "w") as f:
        json.dump(summary, f)
    return dest_path, summary_json_path
