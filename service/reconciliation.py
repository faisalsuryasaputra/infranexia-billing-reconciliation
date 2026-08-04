# service/reconciliation.py
# ==============================================================================
# CLEAN ARCHITECTURE: LAYER 2 - SERVICE LAYER (CORE RECONCILIATION USE CASE)
# ==============================================================================
# File ini memuat alur bisnis utama (Core Use Case) rekonsiliasi data penagihan.
# Tugas service ini adalah mengorkestrasi pembacaan file Excel, pembersihan data,
# deduplikasi, komparasi dengan histori bulan lalu, perhitungan mutasi,
# pembuatan laporan Excel baru, dan pembuatan dokumen Berita Acara (BA).
# ==============================================================================

import os
import re
import zipfile
import pandas as pd
from openpyxl import Workbook

from domain.constants import get_olo_info, get_olo_area
from infrastructure.excel_reader import load_raw, find_raw_sheet, load_alamat_lookup
from infrastructure.history_repo import read_history_data
from infrastructure.excel_writer import build_customer_sheet, create_summary_sheet
from infrastructure.doc_generator import generate_all_olo_docs


class ReconciliationService:
    """
    Service Class yang merangkum business logic dan workflow proses rekonsiliasi TIF-4.
    Semua metode di dalamnya bersifat static agar mudah dipanggil tanpa perlu inisialisasi stateful object.
    """

    @staticmethod
    def process_reconciliation(raw_path, out_path, history_path=None, period_label="", alamat_lookup_file=None, templates_dir=None, generate_ba=True):
        """
        Use case utama rekonsiliasi billing bulanan TIF-4.
        
        Alur Proses (Junior Programmer Workflow):
        1. Memuat seluruh data mentah Excel ke dalam pandas DataFrame (load_raw).
        2. Membaca arsip histori bulan sebelumnya (N-1) untuk perbandingan (read_history_data).
        3. Menghitung total tagihan mentah sebelum dilakukan pembersihan duplikasi.
        4. Melakukan proses deduplikasi berdasarkan nomor layanan (NO INTERNET / SID).
        5. Melakukan komparasi dengan data bulan N-1 untuk menentukan mutasi (Existing, Upgrade, Downgrade, Cabut, atau Baru).
        6. Memfilter agar hanya baris data OLO yang terdaftar di master data yang diproses.
        7. Membuat worksheet terpisah per OLO dan Executive Summary di file Excel keluaran (openpyxl).
        8. (Opsional) Mengaktifkan pembuatan dokumen Word/PDF Berita Acara (BA) jika generate_ba=True.
        9. Membungkus hasil (Excel + Berita Acara) ke dalam file arsip ZIP siap unduh.
        
        Parameter:
            raw_path (str): Path file Excel mentah yang diunggah oleh user.
            out_path (str): Path tujuan file output (.xlsx atau .zip).
            history_path (Optional[str]): Path file riwayat (ZIP bulan sebelumnya) jika ada.
            period_label (str): Label periode penagihan (misal: "PERIODE PENAGIHAN - USAGE APRIL 2026 -").
            alamat_lookup_file (Optional[str]): Path file lookup alamat jika disediakan.
            templates_dir (Optional[str]): Path folder template Word.
            generate_ba (bool): Apakah perlu men-generate dokumen BA secara otomatis (default: True).
        
        Return:
            dict: Summary hasil pengolahan (total mentah, total dedup, total hasil, per_olo).
        """
        # 1. Tentukan folder template bawaan jika caller tidak menyediakan
        if templates_dir is None:
            templates_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")

        # 2. Baca file Excel mentah dan histori N-1
        df = load_raw(raw_path)
        history_data = read_history_data(history_path)
        has_history = len(history_data) > 0  # Cek apakah data histori berhasil dibaca

        # 3. Hitung total nilai tagihan mentah (sebelum deduplikasi)
        total_mentah = 0
        if "NILAI TAGIHAN" in df.columns:
            total_mentah = pd.to_numeric(df["NILAI TAGIHAN"], errors="coerce").sum()

        # Simpan indeks asli untuk pelacakan baris sebelum di-sort
        df["_original_index"] = df.index
        # Konversi kolom tanggal aktivasi/PS ke tipe datetime untuk perbandingan tanggal terbaru
        df["TANGGAL PS_DT"] = pd.to_datetime(df.get("TANGGAL PS"), errors="coerce")

        # 4. PROSES DEDUPLIKASI BARIS DATA
        # Jika kolom NO INTERNET tersedia, kita gunakan sebagai kunci deduplikasi utama
        if "NO INTERNET" in df.columns:
            # Bersihkan nilai NO INTERNET dari format kosong/NaN
            df["_dedup_key"] = df["NO INTERNET"].astype(str).replace(["nan", "<NA>", ""], pd.NA)
            # Jika NO INTERNET kosong, gunakan indeks asli agar tidak tertukar/terhapus keliru
            df["_dedup_key"] = df["_dedup_key"].fillna(df["_original_index"].astype(str) + "_uniq")

            # Urutkan berdasarkan kunci dedup dan tanggal terbaru di atas, sehingga baris terbaru dipertahankan
            df = df.sort_values(by=["_dedup_key", "TANGGAL PS_DT", "_original_index"], ascending=[True, False, False])
            df_dedup = df.drop_duplicates(subset=["_dedup_key"], keep="first")

            # Hitung statistik berapa banyak baris duplikat yang dibuang (dropped) per OLO
            dropped_indices = set(df["_original_index"]) - set(df_dedup["_original_index"])
            df_dropped = df[df["_original_index"].isin(dropped_indices)]
            dropped_per_olo = df_dropped.groupby("OLO").size().to_dict() if "OLO" in df_dropped.columns else {}

            # Kembalikan urutan baris sesuai urutan awal di file Excel
            df = df_dedup.sort_values(by="_original_index")
        else:
            dropped_per_olo = {}

        # 5. DETEKSI MUTASI: Bandingkan dengan N-1 (jika ada riwayat)
        # Cari kolom identifier yang tepat (SID atau NO INTERNET)
        if has_history:
            sid_col = "SID" if "SID" in df.columns else None
            noint_col = "NO_INTERNET" if "NO_INTERNET" in df.columns else ("NO INTERNET" if "NO INTERNET" in df.columns else None)
            
            if (sid_col or noint_col) and "NILAI TAGIHAN" in df.columns:
                tipe_layanan = []
                ket_mutasi = []
                for idx, row in df.iterrows():
                    sid_val = str(row.get(sid_col, "")).strip().replace(".0", "") if sid_col else ""
                    noint_val = str(row.get(noint_col, "")).strip().replace(".0", "") if noint_col else ""
                    curr_tagihan = pd.to_numeric(row.get("NILAI TAGIHAN", 0), errors="coerce")
                    if pd.isna(curr_tagihan):
                        curr_tagihan = 0.0

                    # Cek apakah SID atau NO_INTERNET ini sudah pernah ada di histori N-1
                    matched_key = sid_val if (sid_val and sid_val in history_data) else (noint_val if (noint_val and noint_val in history_data) else None)
                    if matched_key:
                        prev_entry = history_data[matched_key]
                        prev_tagihan = prev_entry.get("SUB_TOTAL", prev_entry.get("MRC", 0)) if isinstance(prev_entry, dict) else prev_entry
                        try:
                            prev_tagihan = float(prev_tagihan)
                        except Exception:
                            prev_tagihan = 0.0

                        tipe_layanan.append("Layanan Existing")
                        # Jika selisih tagihan melebihi ambang batas Rp 100, kategorikan sebagai Upgrade / Downgrade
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
                        # Jika belum pernah muncul di bulan N-1, tandai sebagai Layanan Baru (Add-On / AO Baru)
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
            # Jika tidak ada file riwayat N-1, anggap semua sebagai Layanan Existing
            df["TIPE LAYANAN"] = "Layanan Existing"
            df["KETERANGAN MUTASI"] = "Data N-1 Tidak Tersedia"
            df["KETERANGAN_PERUBAHAN"] = "-"

        # 6. PENANDAAN AREA WILAYAH OLO: Kalimantan (10 OLO Existing) vs Kawasan Timur Indonesia (KTI)
        # Sesuai arahan baru, seluruh OLO dipertahankan (tidak dibuang/filter), dan dinotasikan wilayahnya.
        if "OLO" in df.columns:
            df["AREA"] = df["OLO"].apply(lambda x: get_olo_area(str(x)))

        # 7. Hitung total setelah deduplikasi
        total_setelah_dedup = 0
        if "NILAI TAGIHAN" in df.columns:
            total_setelah_dedup = pd.to_numeric(df["NILAI TAGIHAN"], errors="coerce").sum()

        if not period_label:
            period_label = "PERIODE PENAGIHAN - USAGE -"

        # Muat referensi alamat lookup (jika tersedia)
        alamat_map = load_alamat_lookup(alamat_lookup_file)

        # 8. PERSIAPAN WORKBOOK EXCEL OUTPUT (OPENPYXL)
        wb = Workbook()
        wb.remove(wb.active)  # Hapus default sheet kosong

        summary_rows = []
        total_hasil = 0
        files_to_zip = []

        # Kelompokkan data per OLO dan buat worksheet tersendiri untuk tiap mitra
        if "OLO" in df.columns:
            for olo, df_olo in df.groupby("OLO", sort=True):
                df_a = df_olo[df_olo.get("TIPE LAYANAN", "") == "Layanan Existing"]
                df_b = df_olo[df_olo.get("TIPE LAYANAN", "") == "Layanan Baru"]
                df_c = pd.DataFrame(columns=df_olo.columns)

                # Bangun worksheet khusus pelanggan untuk OLO ini
                info = build_customer_sheet(wb, str(olo), df_a, df_b, df_c, alamat_map, period_label)
                info["olo"] = str(olo)
                info["area"] = get_olo_area(str(olo))
                info["dropped"] = int(dropped_per_olo.get(olo, 0))
                summary_rows.append(info)

                out_dir = os.path.dirname(out_path)
                # 9. GENERATE BERITA ACARA (DOCX / PDF): Hanya untuk 10 OLO Area KALIMANTAN
                if generate_ba and get_olo_area(str(olo)) == "KALIMANTAN":
                    docs = generate_all_olo_docs(df_olo, period_label, out_dir, templates_dir, alamat_lookup_file)
                    files_to_zip.extend(docs)

                # Hitung subtotal untuk dilaporkan ke summary akhir
                sub_a = pd.to_numeric(df_a.get("NILAI TAGIHAN"), errors="coerce").sum() if "NILAI TAGIHAN" in df_a.columns else 0
                sub_b = pd.to_numeric(df_b.get("NILAI TAGIHAN"), errors="coerce").sum() if "NILAI TAGIHAN" in df_b.columns else 0
                total_hasil += sub_a + sub_b

        # Buat sheet utama "Executive Summary" di posisi paling depan Workbook
        create_summary_sheet(wb, summary_rows)

        # 10. EKSPOR DATA KE EXCEL ATAU ZIP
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

        # Jika hanya meminta .xlsx tanpa BA, simpan langsung file Excel
        if not generate_ba and out_path.endswith(".xlsx"):
            wb.save(out_path)
        else:
            # Simpan Excel sementara ke disk untuk dimasukkan ke dalam ZIP
            excel_filename = f"Hasil_TIF4_Olah{yyyymm}.xlsx"
            temp_xlsx = os.path.join(out_dir, excel_filename)
            wb.save(temp_xlsx)
            files_to_zip.append(temp_xlsx)

            # Bungkus semua file (Excel + Berita Acara Word/PDF) ke dalam 1 file .zip
            zip_out_path = out_path if out_path.endswith(".zip") else out_path.replace(".xlsx", ".zip")
            with zipfile.ZipFile(zip_out_path, "w") as zf:
                for fpath in files_to_zip:
                    if os.path.exists(fpath):
                        zf.write(fpath, os.path.basename(fpath))

            # Hapus file sementara setelah dimasukkan ke dalam ZIP agar disk tetap bersih
            for fpath in files_to_zip:
                try:
                    os.remove(fpath)
                except Exception:
                    pass

        # 11. Kembalikan kamus ringkasan hasil untuk di-render di antarmuka pengguna
        return {
            "total_mentah": float(total_mentah),
            "total_setelah_dedup": float(total_setelah_dedup),
            "total_hasil": float(total_hasil),
            "per_olo": summary_rows,
        }

    @staticmethod
    def generate_ba_for_report(excel_path, selected_olos=None, period_label="", alamat_lookup_file=None, templates_dir=None, out_dir=None):
        """
        Use case khusus Tahap 2: Pembuatan dokumen Berita Acara (BA) secara mandiri dari file Excel/ZIP existing.
        
        Cara Kerja (Junior Programmer Workflow):
        1. Mengecek apakah input berupa file .zip. Jika ya, ekstrak terlebih dahulu untuk mengambil file .xlsx hasil rekonsiliasi.
        2. Membaca daftar worksheet dalam file Excel.
        3. Memfilter agar BA hanya dihasilkan untuk OLO yang dipilih oleh user (selected_olos).
        4. Memanggil generate_all_olo_docs() untuk mencetak file .docx dan .pdf.
        5. Mengemas seluruh file BA yang dihasilkan ke dalam arsip ZIP ("BA_TIF4_Selected.zip").
        6. Membersihkan file sementara dan mengembalikan path file ZIP.
        
        Parameter:
            excel_path (str): Path ke file hasil rekonsiliasi (.xlsx atau .zip).
            selected_olos (Optional[List[str]]): Daftar OLO spesifik yang ingin dibuatkan BA.
            period_label (str): Label periode penagihan.
            alamat_lookup_file (Optional[str]): Path file referensi alamat.
            templates_dir (Optional[str]): Path folder template.
            out_dir (Optional[str]): Path output direktori.
        
        Return:
            str: Path lengkap menuju arsip ZIP yang berisi dokumen BA.
        """
        import tempfile, shutil
        from domain.constants import OLO_INFO_MAP

        # Siapkan folder default template dan direktori output
        if templates_dir is None:
            templates_dir = os.path.join(os.path.dirname(os.path.dirname(__file__)), "templates")
        if out_dir is None:
            out_dir = os.path.dirname(excel_path) or "/tmp"

        if isinstance(excel_path, (list, tuple)):
            if not excel_path:
                raise ValueError("Daftar file Excel kosong.")
            excel_path = excel_path[0]

        target_xlsx = excel_path
        tmp_extract_dir = None

        # Jika file sumber berupa .zip, ekstrak dulu ke folder temporary
        if excel_path.endswith(".zip") and zipfile.is_zipfile(excel_path):
            tmp_extract_dir = tempfile.mkdtemp()
            with zipfile.ZipFile(excel_path, "r") as zf:
                zf.extractall(tmp_extract_dir)
            for fname in os.listdir(tmp_extract_dir):
                if fname.endswith(".xlsx") and not fname.startswith("~$"):
                    target_xlsx = os.path.join(tmp_extract_dir, fname)
                    break

        # Tentukan engine pembacaan Excel yang efisien
        eng = "openpyxl" if str(target_xlsx).endswith(".xlsx") else "calamine"
        xl = pd.ExcelFile(target_xlsx, engine=eng)
        sheet_names = xl.sheet_names

        # Tentukan daftar mitra yang diproses (semua OLO yang dipilih, baik Kalimantan maupun KTI)
        from domain.constants import load_dynamic_olo_list
        if not selected_olos:
            target_olos = [o["name"].upper().strip() for o in load_dynamic_olo_list()]
        else:
            target_olos = [o.upper().strip() for o in selected_olos]

        from domain.constants import get_olo_info
        docs_generated = []
        for olo in target_olos:
            matching_sheet = None
            info = get_olo_info(olo)
            aliases = [a.upper().strip() for a in info.get("aliases", [])]
            olo_name_upper = olo.upper().strip()
            
            # Cari nama worksheet Excel yang cocok dengan OLO (bisa berupa nama asli atau alias)
            for sname in sheet_names:
                sname_upper = sname.upper().strip()
                sname_clean = sname_upper.replace("TIF-4 ", "").strip()
                
                if (sname_upper == olo_name_upper or 
                    sname_clean == olo_name_upper or 
                    olo_name_upper in sname_upper or 
                    sname_clean in olo_name_upper or
                    any(alias == sname_clean or alias in sname_clean or sname_clean in alias for alias in aliases)):
                    matching_sheet = sname
                    break
            
            if matching_sheet:
                try:
                    # Buka Excel menggunakan openpyxl untuk membaca data terformat secara presisi
                    import openpyxl
                    wb_open = openpyxl.load_workbook(target_xlsx, data_only=True)
                    ws_open = wb_open[matching_sheet]
                    
                    rows = []
                    current_section = 'Layanan Existing'
                    headers = ['NO', 'NO_ORDER', 'LAYANAN', 'BW_MBPS', 'OTC', 'MRC', 'SID', 'NO_INTERNET', 'TANGGAL_AKTIVASI', 'TAGIHAN_OTC', 'RECURRING_RAPEL', 'ADD_ON', 'SUB_TOTAL', 'LOKASI', 'ALAMAT', 'BULAN', 'KETERANGAN']

                    for r in range(1, ws_open.max_row + 1):
                        val_a = ws_open.cell(r, 1).value
                        val_b = ws_open.cell(r, 2).value
                        
                        if val_a:
                            val_a_str = str(val_a).strip()
                            if 'A. Layanan Existing' in val_a_str:
                                current_section = 'Layanan Existing'
                                continue
                            elif 'B. Penambahan SSL Baru' in val_a_str or 'B. Layanan Baru' in val_a_str:
                                current_section = 'Layanan Baru'
                                continue
                                
                        if val_b:
                            val_b_str = str(val_b).strip()
                            if val_b_str.upper() in ['NO_ORDER', 'NO ORDER', 'JUMAH', 'JUMLAH', 'TOTAL', 'SUBTOTAL', 'SUB_TOTAL']:
                                continue
                            if 'TOTAL' in val_b_str.upper() or 'SUBTOTAL' in val_b_str.upper() or 'JUMLAH' in val_b_str.upper():
                                continue
                                
                        # Pastikan kolom NO adalah angka
                        try:
                            no_val = int(float(str(val_a)))
                        except Exception:
                            continue
                            
                        if not val_b and not ws_open.cell(r, 7).value:
                            continue
                            
                        row_dict = {}
                        for idx, h in enumerate(headers):
                            row_dict[h] = ws_open.cell(r, idx + 1).value
                        row_dict['TIPE LAYANAN'] = current_section
                        row_dict['OLO'] = olo
                        rows.append(row_dict)
                    
                    df_olo = pd.DataFrame(rows)
                    if not df_olo.empty:
                        # Cetak dokumen Word & PDF Berita Acara
                        docs = generate_all_olo_docs(df_olo, period_label, out_dir, templates_dir, alamat_lookup_file)
                        docs_generated.extend(docs)
                except Exception as e:
                    print(f"Gagal generate doc untuk OLO {olo}: {e}")

        # Kemas seluruh dokumen yang terbuat ke dalam ZIP
        zip_filename = "BA_TIF4_Selected.zip"
        zip_out_path = os.path.join(out_dir, zip_filename)
        with zipfile.ZipFile(zip_out_path, "w") as zf:
            for fpath in docs_generated:
                if os.path.exists(fpath):
                    zf.write(fpath, os.path.basename(fpath))

        # Bersihkan file .docx dan .pdf lepasan setelah di-ZIP
        for fpath in docs_generated:
            try:
                os.remove(fpath)
            except Exception:
                pass
        # Hapus direktori sementara ekstraksi jika ada
        if tmp_extract_dir and os.path.exists(tmp_extract_dir):
            shutil.rmtree(tmp_extract_dir, ignore_errors=True)

        return zip_out_path

