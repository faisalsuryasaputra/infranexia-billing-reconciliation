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

        if has_history:
            def classify_row(row):
                no_int = str(row.get("NO INTERNET", "")).strip()
                if no_int.endswith(".0"):
                    no_int = no_int[:-2]
                if no_int in history_data:
                    return "Layanan Existing"
                return "Layanan Baru"

            df["TIPE LAYANAN"] = df.apply(classify_row, axis=1)

            override_cols = ["EXTERNAL ID", "PAKET", "BIAYA AKTIVASI", "BIAYA BERLANGGANAN", "BILL OTC", "BILL MRC/PRORATED", "NILAI TAGIHAN", "SID"]
            for c in override_cols:
                if c in df.columns:
                    df[c] = df[c].astype(object)

            for idx, row in df.iterrows():
                if row.get("TIPE LAYANAN") == "Layanan Existing":
                    bill_otc = pd.to_numeric(row.get("BILL OTC", 0), errors="coerce")
                    if pd.notna(bill_otc) and bill_otc > 0:
                        df.at[idx, "BILL OTC"] = 0
                        current_tagihan = pd.to_numeric(row.get("NILAI TAGIHAN", 0), errors="coerce")
                        if pd.notna(current_tagihan):
                            df.at[idx, "NILAI TAGIHAN"] = current_tagihan - bill_otc

                    no_int = str(row.get("NO INTERNET", "")).strip()
                    if no_int.endswith(".0"):
                        no_int = no_int[:-2]

                    tagihan = pd.to_numeric(df.at[idx, "NILAI TAGIHAN"] if pd.notna(df.at[idx, "NILAI TAGIHAN"]) else 0, errors="coerce")
                    hist = history_data.get(no_int)

                    mrc = pd.to_numeric(row.get("BIAYA BERLANGGANAN", 0), errors="coerce")
                    if hist:
                        hist_mrc = pd.to_numeric(hist.get("MRC", 0), errors="coerce")
                        if pd.notna(hist_mrc) and hist_mrc > 0:
                            mrc = hist_mrc
                            df.at[idx, "BIAYA BERLANGGANAN"] = mrc

                    if pd.notna(mrc):
                        bill_mrc = pd.to_numeric(df.at[idx, "BILL MRC/PRORATED"], errors="coerce")
                        if pd.notna(bill_mrc) and bill_mrc != mrc:
                            diff = mrc - bill_mrc
                            df.at[idx, "BILL MRC/PRORATED"] = mrc
                            current_tagihan = pd.to_numeric(df.at[idx, "NILAI TAGIHAN"], errors="coerce")
                            if pd.notna(current_tagihan):
                                df.at[idx, "NILAI TAGIHAN"] = current_tagihan + diff

                    if hist:
                        if pd.isna(tagihan) or tagihan == 0:
                            df.at[idx, "KETERANGAN_PERUBAHAN"] = "Cek Manual (Rp 0)"
                        else:
                            hist_total = pd.to_numeric(hist["SUB_TOTAL"], errors="coerce")
                            if pd.notna(hist_total):
                                if tagihan > hist_total:
                                    df.at[idx, "KETERANGAN_PERUBAHAN"] = "Upgrade"
                                elif tagihan < hist_total:
                                    df.at[idx, "KETERANGAN_PERUBAHAN"] = "Downgrade"
                                else:
                                    df.at[idx, "KETERANGAN_PERUBAHAN"] = ""
                elif row.get("TIPE LAYANAN") == "Layanan Baru":
                    df.at[idx, "KETERANGAN_PERUBAHAN"] = "Baru"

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
