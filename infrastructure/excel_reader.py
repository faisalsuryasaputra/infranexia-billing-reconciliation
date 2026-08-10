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



def load_master_xlsx(master_path: str) -> dict:
    """
    Membaca file Master TIF-4 format lama (satu sheet per OLO, berisi section A & B).

    Format sheet Master:
    - Row 1-6: header info (kontrak, periode, dll) — SKIP
    - Baris "A. Layanan Existing" — tandai section
    - Baris header kolom (NO_ORDER, LAYANAN, ...) — SKIP
    - Baris data valid: kolom pertama (NO) berisi integer > 0
    - Baris SUBTOTAL / JUMLAH — SKIP
    - Baris "B. Penambahan SSL Baru" — tandai section

    Return:
        dict: {
            short_name (str): {
                no_internet (str): {
                    'NO_ORDER', 'LAYANAN', 'BW_MBPS', 'OTC', 'MRC', 'SID', 'NO_INTERNET',
                    'TANGGAL_AKTIVASI', 'TAGIHAN_OTC', 'RECURRING_RAPEL', 'ADD_ON',
                    'SUB_TOTAL', 'LOKASI', 'ALAMAT', 'BULAN', 'KETERANGAN', 'SECTION'
                }
            }
        }
    """
    import openpyxl
    from datetime import datetime

    if not master_path or not os.path.exists(master_path):
        return {}

    # Kolom posisi sesuai HEADER_COLS = [NO, NO_ORDER, LAYANAN, BW_MBPS, OTC, MRC, SID,
    #   NO_INTERNET, TANGGAL_AKTIVASI, TAGIHAN_OTC, RECURRING_RAPEL, ADD_ON, SUB_TOTAL,
    #   LOKASI, ALAMAT, BULAN, KETERANGAN]
    COL_NO         = 1
    COL_NO_ORDER   = 2
    COL_LAYANAN    = 3
    COL_BW_MBPS    = 4
    COL_OTC        = 5
    COL_MRC        = 6
    COL_SID        = 7
    COL_NO_INT     = 8
    COL_TGL_AKT    = 9
    COL_TAG_OTC    = 10
    COL_RECURRING  = 11
    COL_ADD_ON     = 12
    COL_SUB_TOTAL  = 13
    COL_LOKASI     = 14
    COL_ALAMAT     = 15
    COL_BULAN      = 16
    COL_KET        = 17

    SKIP_KEYWORDS = {
        "NO_ORDER", "NO ORDER", "SUBTOTAL", "SUB_TOTAL", "JUMLAH", "TOTAL",
        "LAYANAN EXISTING", "LAYANAN", "KETERANGAN",
    }

    result = {}

    try:
        wb = openpyxl.load_workbook(master_path, data_only=True, read_only=True)
    except Exception as e:
        print(f"[load_master_xlsx] Gagal buka {master_path}: {e}")
        return {}

    for sheet_name in wb.sheetnames:
        upper = sheet_name.upper().strip()
        # Skip sheet summary / catatan
        if any(kw in upper for kw in ("SUMMARY", "CATATAN", "CHURN", "CABUT", "PELANGGAN CABUT")):
            continue

        # Ekstrak short name dari nama sheet "TIF-4 AULIANET" → "AULIANET"
        if upper.startswith("TIF-4 "):
            short_name = upper.replace("TIF-4 ", "").strip()
        else:
            short_name = upper

        ws = wb[sheet_name]
        pool = {}        # no_internet → row_dict
        current_section = "A"  # default section A

        for row in ws.iter_rows():
            val_no = row[COL_NO - 1].value if len(row) >= COL_NO else None
            val_b  = row[COL_NO_ORDER - 1].value if len(row) >= COL_NO_ORDER else None

            # Deteksi header section
            val_no_str = str(val_no).strip().upper() if val_no is not None else ""
            val_b_str  = str(val_b).strip().upper()  if val_b  is not None else ""

            if val_no_str.startswith("A.") or "LAYANAN EXISTING" in val_no_str:
                current_section = "A"
                continue
            if val_no_str.startswith("B.") or "PENAMBAHAN" in val_no_str or "SSL BARU" in val_no_str:
                current_section = "B"
                continue

            # Skip baris header atau subtotal
            if val_b_str in SKIP_KEYWORDS or "TOTAL" in val_b_str or "JUMLAH" in val_b_str:
                continue

            # Baris valid: kolom NO harus berisi angka bulat positif
            try:
                no_num = int(float(str(val_no)))
                if no_num <= 0:
                    continue
            except (ValueError, TypeError):
                continue

            def _cell(col_idx):
                return row[col_idx - 1].value if len(row) >= col_idx else None

            def _safe_str(v):
                s = str(v).strip() if v is not None else ""
                if s.endswith(".0"):
                    s = s[:-2]
                return s if s not in ("nan", "None", "") else ""

            def _safe_num(v):
                try:
                    return float(v) if v is not None and str(v) not in ("", "nan", "None") else 0.0
                except (ValueError, TypeError):
                    return 0.0

            no_internet = _safe_str(_cell(COL_NO_INT))
            sid         = _safe_str(_cell(COL_SID))

            if not no_internet and not sid:
                continue

            # Normalize TANGGAL_AKTIVASI
            tgl_raw = _cell(COL_TGL_AKT)
            tgl_akt = None
            if tgl_raw is not None:
                if isinstance(tgl_raw, datetime):
                    tgl_akt = tgl_raw
                else:
                    try:
                        tgl_akt = pd.to_datetime(str(tgl_raw)).to_pydatetime()
                    except Exception:
                        tgl_akt = None

            row_dict = {
                "NO_ORDER":         _safe_str(_cell(COL_NO_ORDER)),
                "LAYANAN":          _safe_str(_cell(COL_LAYANAN)),
                "BW_MBPS":          _cell(COL_BW_MBPS),
                "OTC":              _safe_num(_cell(COL_OTC)),
                "MRC":              _safe_num(_cell(COL_MRC)),
                "SID":              sid,
                "NO_INTERNET":      no_internet,
                "TANGGAL_AKTIVASI": tgl_akt,
                "TAGIHAN_OTC":      _safe_num(_cell(COL_TAG_OTC)),
                "RECURRING_RAPEL":  _safe_num(_cell(COL_RECURRING)),
                "ADD_ON":           _safe_num(_cell(COL_ADD_ON)),
                "SUB_TOTAL":        _safe_num(_cell(COL_SUB_TOTAL)),
                "LOKASI":           _safe_str(_cell(COL_LOKASI)),
                "ALAMAT":           _safe_str(_cell(COL_ALAMAT)),
                "BULAN":            _safe_str(_cell(COL_BULAN)),
                "KETERANGAN":       _safe_str(_cell(COL_KET)),
                "SECTION":          current_section,
            }

            key = no_internet if no_internet else sid
            pool[key] = row_dict

        if pool:
            result[short_name] = pool

    wb.close()
    return result
