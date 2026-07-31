# infrastructure/excel_reader.py
# ==============================================================================
# CLEAN ARCHITECTURE: LAYER 3 - INFRASTRUCTURE (EXCEL INPUT READER)
# ==============================================================================
# File ini bertanggung jawab untuk berinteraksi dengan sistem file dan membaca
# spreadsheet Excel mentah dari luar aplikasi ke dalam struktur Pandas DataFrame.
# Fitur penting di sini mencakup:
# - Deteksi magic bytes (file .xlsx zip vs OLE2 .xls lama).
# - Deteksi otomatis worksheet yang benar pada workbook Excel multi-sheet.
# - Penggabungan (merge) untuk fitur multi-file upload Excel.
# ==============================================================================

import os
import pandas as pd


def get_excel_engine(path_or_buf):
    """
    Mendeteksi format file Excel menggunakan magic bytes (PK untuk .xlsx zip, D0 CF 11 E0 untuk OLE2 .xls)
    dan mengembalikan nama engine yang tepat ('openpyxl' atau 'calamine').
    
    Cara Kerja (Junior Programmer Note):
    - Mengapa butuh 'calamine'? Karena file Excel lama (.xls OLE2) tidak didukung oleh openpyxl standar.
    - 'PK' adalah dua byte awal (magic number) standar file kompresi ZIP (termasuk .xlsx, .docx, dll).
    
    Parameter:
        path_or_buf: Path file berupa string atau object file-like buffer dari memory.
    
    Return:
        str: Engine pembaca ("openpyxl" untuk format modern, "calamine" untuk format jadul .xls).
    """
    if isinstance(path_or_buf, (list, tuple)):
        if not path_or_buf:
            return "openpyxl"
        path_or_buf = path_or_buf[0]
    try:
        if isinstance(path_or_buf, str) and os.path.exists(path_or_buf):
            with open(path_or_buf, "rb") as f:
                magic = f.read(4)
                if magic.startswith(b"PK"):
                    return "openpyxl"
                elif magic.startswith(b"\xd0\xcf\x11\xe0"):
                    return "calamine"
        elif hasattr(path_or_buf, "read"):
            pos = path_or_buf.tell() if hasattr(path_or_buf, "tell") else 0
            magic = path_or_buf.read(4)
            if hasattr(path_or_buf, "seek"):
                path_or_buf.seek(pos)
            if magic.startswith(b"PK"):
                return "openpyxl"
            elif magic.startswith(b"\xd0\xcf\x11\xe0"):
                return "calamine"
    except Exception:
        pass
    # Fallback jika deteksi byte gagal: cek ekstensi file dari string nama filenya
    if isinstance(path_or_buf, str) and str(path_or_buf).endswith(".xls"):
        return "calamine"
    return "openpyxl"


def find_raw_sheet(xls_path):
    """
    Mencari sheet utama berisi data mentah TIF-4 pada file Excel secara dinamis.
    
    Cara Kerja:
    1. Cari nama sheet yang mengandung teks 'TIF-4' tetapi tidak mengandung 'Sum' (Summary).
    2. Jika tidak ada, cari sheet berteks 'recon' (reconciliation).
    3. Jika tidak ada, cari sheet bernama persis 'DATA'.
    4. Jika tetap tidak ada, secara fallback ambil sheet urutan pertama (index 0).
    
    Parameter:
        xls_path (str): Lokasi file Excel.
    
    Return:
        str: Nama sheet target.
    """
    if isinstance(xls_path, (list, tuple)):
        if not xls_path:
            return "DATA"
        xls_path = xls_path[0]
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
    return xl.sheet_names[0]


def load_raw(xls_path):
    """
    Membaca sheet utama mentah ke dalam DataFrame Pandas dan menormalisasi baris header.
    
    Cara Kerja:
    - Terkadang file Excel mentah memiliki judul dekoratif di baris ke-0 (Row 0), sehingga header
      sebenarnya berada di baris ke-1 (Row 1).
    - Fungsi ini memeriksa apakah row ke-0 mengandung kata kunci header seperti 'LAYANAN', 'TERITORY', dsb.
      Jika ada, jadikan row ke-0 sebagai header. Jika tidak, jadikan row ke-1 sebagai header.
    - Menghapus spasi berlebih pada nama-nama kolom (.strip()).
    
    Parameter:
        xls_path (str): Path file Excel mentah.
    
    Return:
        pd.DataFrame: DataFrame yang bersih siap olah.
    """
    if isinstance(xls_path, (list, tuple)):
        if not xls_path:
            return pd.DataFrame()
        if len(xls_path) == 1:
            xls_path = xls_path[0]
        else:
            dfs = []
            for p in xls_path:
                try:
                    dfs.append(load_raw(p))
                except Exception as e:
                    print(f"Peringatan: Gagal membaca file {p}: {e}")
            return pd.concat(dfs, ignore_index=True) if dfs else pd.DataFrame()

    sheet = find_raw_sheet(xls_path)
    eng = get_excel_engine(xls_path)
    # Baca 2 baris awal tanpa header untuk menginspeksi letak judul kolom sesungguhnya
    df_preview = pd.read_excel(xls_path, sheet_name=sheet, nrows=2, header=None, engine=eng)
    row0 = df_preview.iloc[0].astype(str).tolist()
    is_header_row0 = any("LAYANAN" in val.upper() or "TERITORY" in val.upper() or "PAKET" in val.upper() for val in row0 if pd.notna(val))
    header_idx = 0 if is_header_row0 else 1
    
    # Baca penuh sheet target dengan indeks header yang tepat
    df = pd.read_excel(xls_path, sheet_name=sheet, header=header_idx, engine=eng)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def load_alamat_lookup(path):
    """
    Membaca file kamus atau master lookup alamat berdasarkan SID/NO_INTERNET.
    
    Cara Kerja:
    - Membaca file baik berbentuk .xlsx/.xls ataupun .csv.
    - Membuat mapping dictionary {SID/NO_INTERNET -> ALAMAT} agar bisa dengan cepat
      digabungkan ke data tagihan yang kekurangan info alamat detail.
    
    Parameter:
        path (Optional[str]): Lokasi file referensi alamat.
    
    Return:
        dict: Mapping pasangan ID dan Alamat.
    """
    if not path:
        return {}
    lk = pd.read_excel(path, engine=get_excel_engine(path)) if str(path).endswith((".xlsx", ".xls")) else pd.read_csv(path)
    key_col = "SID" if "SID" in lk.columns else "NO_INTERNET"
    return dict(zip(lk[key_col].astype(str), lk["ALAMAT"]))


def merge_raw_excel_files(file_paths):
    """
    Membaca beberapa file Excel mentah (misal per OLO dari fitur Multi-File Upload)
    dan menggabungkannya menjadi satu DataFrame tunggal menggunakan pd.concat().
    
    Cara Kerja:
    1. Jika input string tunggal atau list dengan 1 file, langsung jalankan load_raw().
    2. Jika terdapat banyak file, loop dan baca setiap file menggunakan load_raw().
    3. Gabungkan seluruh DataFrame dalam satu tabel panjang (ignore_index=True).
    
    Parameter:
        file_paths (List[str]): Daftar path ke file-file Excel mentah.
    
    Return:
        pd.DataFrame: DataFrame gabungan semua file Excel yang diunggah.
    """
    if not file_paths:
        return pd.DataFrame()
    if isinstance(file_paths, str):
        return load_raw(file_paths)
    if len(file_paths) == 1:
        return load_raw(file_paths[0])
    
    dfs = []
    for p in file_paths:
        try:
            df = load_raw(p)
            dfs.append(df)
        except Exception as e:
            print(f"Error loading file {p}: {e}")
            
    if not dfs:
        return pd.DataFrame()
    merged = pd.concat(dfs, ignore_index=True)
    return merged


def load_raw_input(source):
    """
    Fungsi perantara (Wrapper) yang fleksibel mendistribusikan penanganan sumber data,
    baik jika caller mengirim string path 1 file atau list multi-file.
    
    Parameter:
        source (Union[str, List[str]]): Path tunggal atau list path file.
    
    Return:
        pd.DataFrame: Hasil pembacaan spreadsheet.
    """
    if isinstance(source, (list, tuple)):
        return merge_raw_excel_files(source)
    return load_raw(source)

