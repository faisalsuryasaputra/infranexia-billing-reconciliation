# service/reconciliation.py
# Clean Architecture: Layer 2 - Service (Core Billing Reconciliation Use Case)
import os
import re
import zipfile
import pandas as pd
from openpyxl import Workbook

from domain.constants import get_olo_info
from infrastructure.excel_reader import load_raw, find_raw_sheet, load_alamat_lookup
from infrastructure.history_repo import read_history_data
from infrastructure.excel_writer import build_customer_sheet, create_summary_sheet
from infrastructure.doc_generator import generate_all_olo_docs


class ReconciliationService:
    @staticmethod
    def process_reconciliation(raw_path, out_path, history_path=None, period_label="", alamat_lookup_file=None, templates_dir=None):
        """
        Use case utama rekonsiliasi billing bulanan TIF-4:
        1. Memuat data mentah Excel
        2. Membandingkan dengan arsip riwayat bulan lalu
        3. Mendeduplikasi dan mendeteksi mutasi (Upgrade, Downgrade, Cabut/Cek Manual)
        4. Membangun worksheet OLO dan Executive Summary
        5. Membuat Berita Acara Word/PDF dan membungkus hasil dalam ZIP
        """
        if templates_dir is None:
            templates_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")

        df = load_raw(raw_path)
        history_data = read_history_data(history_path)
        has_history = len(history_data) > 0

        total_mentah = 0
        if "NILAI TAGIHAN" in df.columns:
            total_mentah = pd.to_numeric(df["NILAI TAGIHAN"], errors="coerce").sum()

        df["_original_index"] = df.index
        df["TANGGAL PS_DT"] = pd.to_datetime(df.get("TANGGAL PS"), errors="coerce")

        if "NO INTERNET" in df.columns:
            df["_dedup_key"] = df["NO INTERNET"].astype(str).replace(["nan", "<NA>", ""], pd.NA)
            df["_dedup_key"] = df["_dedup_key"].fillna(df["_original_index"].astype(str) + "_uniq")

            df = df.sort_values(by=["_dedup_key", "TANGGAL PS_DT", "_original_index"], ascending=[True, False, False])
            df_dedup = df.drop_duplicates(subset=["_dedup_key"], keep="first")

            dropped_indices = set(df["_original_index"]) - set(df_dedup["_original_index"])
            df_dropped = df[df["_original_index"].isin(dropped_indices)]
            dropped_per_olo = df_dropped.groupby("OLO").size().to_dict() if "OLO" in df_dropped.columns else {}

            df = df_dedup.sort_values(by="_original_index")
        else:
            dropped_per_olo = {}

        # DETEKSI MUTASI: Bandingkan dengan N-1 (jika ada riwayat)
        if has_history:
            sid_col = "SID" if "SID" in df.columns else ("NO_INTERNET" if "NO_INTERNET" in df.columns else ("NO INTERNET" if "NO INTERNET" in df.columns else None))
            if sid_col and "NILAI TAGIHAN" in df.columns:
                tipe_layanan = []
                ket_mutasi = []
                for idx, row in df.iterrows():
                    sid_val = str(row.get(sid_col, "")).strip().replace(".0", "")
                    curr_tagihan = pd.to_numeric(row.get("NILAI TAGIHAN", 0), errors="coerce")
                    if pd.isna(curr_tagihan):
                        curr_tagihan = 0.0

                    if sid_val in history_data:
                        prev_tagihan = history_data[sid_val]
                        tipe_layanan.append("Layanan Existing")
                        if abs(curr_tagihan - prev_tagihan) > 100:
                            if curr_tagihan > prev_tagihan:
                                diff = curr_tagihan - prev_tagihan
                                ket_mutasi.append(f"Upgrade Layanan (+Rp {diff:,.0f})".replace(",", "."))
                            else:
                                diff = prev_tagihan - curr_tagihan
                                ket_mutasi.append(f"Downgrade Layanan (-Rp {diff:,.0f})".replace(",", "."))
                        else:
                            ket_mutasi.append("Tetap / Sesuai")
                    else:
                        tipe_layanan.append("Layanan Baru")
                        ket_mutasi.append("AO Baru (Tidak ada di N-1)")
                df["TIPE LAYANAN"] = tipe_layanan
                df["KETERANGAN MUTASI"] = ket_mutasi
                df["KETERANGAN_PERUBAHAN"] = ket_mutasi
            else:
                df["TIPE LAYANAN"] = "Layanan Existing"
                df["KETERANGAN MUTASI"] = "-"
                df["KETERANGAN_PERUBAHAN"] = "-"
        else:
            df["TIPE LAYANAN"] = "Layanan Existing"
            df["KETERANGAN MUTASI"] = "Data N-1 Tidak Tersedia"
            df["KETERANGAN_PERUBAHAN"] = "-"

        if "OLO" in df.columns:
            valid_indices = []
            for idx, row in df.iterrows():
                if get_olo_info(row.get("OLO", "")):
                    valid_indices.append(idx)
            df = df.loc[valid_indices]

        total_setelah_dedup = 0
        if "NILAI TAGIHAN" in df.columns:
            total_setelah_dedup = pd.to_numeric(df["NILAI TAGIHAN"], errors="coerce").sum()

        if not period_label:
            period_label = "PERIODE PENAGIHAN - USAGE -"

        alamat_map = load_alamat_lookup(alamat_lookup_file)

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

                out_dir = os.path.dirname(out_path)
                if generate_ba:
                    docs = generate_all_olo_docs(df_olo, period_label, out_dir, templates_dir, alamat_lookup_file)
                    files_to_zip.extend(docs)

                sub_a = pd.to_numeric(df_a.get("NILAI TAGIHAN"), errors="coerce").sum() if "NILAI TAGIHAN" in df_a.columns else 0
                sub_b = pd.to_numeric(df_b.get("NILAI TAGIHAN"), errors="coerce").sum() if "NILAI TAGIHAN" in df_b.columns else 0
                total_hasil += sub_a + sub_b

        create_summary_sheet(wb, summary_rows)

        out_dir = os.path.dirname(out_path)
        yyyymm = ""
        try:
            months_map = {"JANUARI": "01", "FEBRUARI": "02", "MARET": "03", "APRIL": "04", "MEI": "05", "JUNI": "06", "JULI": "07", "AGUSTUS": "08", "SEPTEMBER": "09", "OKTOBER": "10", "NOVEMBER": "11", "DESEMBER": "12"}
            match = re.search(r"USAGE\s+([A-Z]+)\s+(\d{4})", period_label.upper())
            if match:
                m_str = match.group(1)
                y_str = match.group(2)
                if m_str in months_map:
                    yyyymm = f"_{y_str}{months_map[m_str]}"
        except Exception:
            pass

        if not generate_ba and out_path.endswith(".xlsx"):
            wb.save(out_path)
        else:
            excel_filename = f"Hasil_TIF4_Olah{yyyymm}.xlsx"
            temp_xlsx = os.path.join(out_dir, excel_filename)
            wb.save(temp_xlsx)
            files_to_zip.append(temp_xlsx)

            zip_out_path = out_path if out_path.endswith(".zip") else out_path.replace(".xlsx", ".zip")
            with zipfile.ZipFile(zip_out_path, "w") as zf:
                for fpath in files_to_zip:
                    if os.path.exists(fpath):
                        zf.write(fpath, os.path.basename(fpath))

            for fpath in files_to_zip:
                try:
                    os.remove(fpath)
                except Exception:
                    pass

        return {
            "total_mentah": float(total_mentah),
            "total_setelah_dedup": float(total_setelah_dedup),
            "total_hasil": float(total_hasil),
            "per_olo": summary_rows,
        }

    @staticmethod
    def generate_ba_for_report(excel_path, selected_olos=None, period_label="", alamat_lookup_file=None, templates_dir=None, out_dir=None):
        """
        Tahap 2: Menerima file Excel hasil rekonsiliasi (.xlsx atau .zip) dan membuat dokumen Berita Acara (.docx & .pdf)
        hanya untuk daftar OLO yang dipilih (selected_olos).
        Mengembalikan path ke file .zip hasil yang berisi BA tersebut.
        """
        import tempfile, shutil
        from domain.constants import OLO_INFO_MAP
        if templates_dir is None:
            templates_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
        if out_dir is None:
            out_dir = os.path.dirname(excel_path) or "/tmp"

        target_xlsx = excel_path
        tmp_extract_dir = None
        if excel_path.endswith(".zip") and zipfile.is_zipfile(excel_path):
            tmp_extract_dir = tempfile.mkdtemp()
            with zipfile.ZipFile(excel_path, "r") as zf:
                zf.extractall(tmp_extract_dir)
            for fname in os.listdir(tmp_extract_dir):
                if fname.endswith(".xlsx") and not fname.startswith("~$"):
                    target_xlsx = os.path.join(tmp_extract_dir, fname)
                    break

        eng = "openpyxl" if str(target_xlsx).endswith(".xlsx") else "calamine"
        xl = pd.ExcelFile(target_xlsx, engine=eng)
        sheet_names = xl.sheet_names

        all_olos = list(OLO_INFO_MAP.keys())
        if not selected_olos:
            target_olos = all_olos
        else:
            target_olos = [o.upper().strip() for o in selected_olos]

        docs_generated = []
        for olo in target_olos:
            matching_sheet = None
            for sname in sheet_names:
                if sname.upper() == f"TIF-4 {olo}" or sname.upper() == olo:
                    matching_sheet = sname
                    break
            
            if matching_sheet:
                try:
                    df_olo = pd.read_excel(target_xlsx, sheet_name=matching_sheet, engine=eng)
                    docs = generate_all_olo_docs(df_olo, period_label, out_dir, templates_dir, alamat_lookup_file)
                    docs_generated.extend(docs)
                except Exception as e:
                    print(f"Gagal generate doc untuk OLO {olo}: {e}")

        zip_filename = "BA_TIF4_Selected.zip"
        zip_out_path = os.path.join(out_dir, zip_filename)
        with zipfile.ZipFile(zip_out_path, "w") as zf:
            for fpath in docs_generated:
                if os.path.exists(fpath):
                    zf.write(fpath, os.path.basename(fpath))

        for fpath in docs_generated:
            try:
                os.remove(fpath)
            except Exception:
                pass
        if tmp_extract_dir and os.path.exists(tmp_extract_dir):
            shutil.rmtree(tmp_extract_dir, ignore_errors=True)

        return zip_out_path
