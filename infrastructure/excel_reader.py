# infrastructure/excel_reader.py
# Clean Architecture: Layer 3 - Infrastructure (Excel Input Reader & Format Detector)
import os
import pandas as pd


def get_excel_engine(path_or_buf):
    """
    Mendeteksi format file Excel menggunakan magic bytes (PK untuk .xlsx zip, D0 CF 11 E0 untuk OLE2 .xls)
    dan mengembalikan nama engine yang tepat (openpyxl atau calamine).
    """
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
    if isinstance(path_or_buf, str) and str(path_or_buf).endswith(".xls"):
        return "calamine"
    return "openpyxl"


def find_raw_sheet(xls_path):
    """
    Mencari sheet utama berisi data mentah TIF-4 pada file Excel.
    """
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
    """
    sheet = find_raw_sheet(xls_path)
    eng = get_excel_engine(xls_path)
    df_preview = pd.read_excel(xls_path, sheet_name=sheet, nrows=2, header=None, engine=eng)
    row0 = df_preview.iloc[0].astype(str).tolist()
    is_header_row0 = any("LAYANAN" in val.upper() or "TERITORY" in val.upper() or "PAKET" in val.upper() for val in row0 if pd.notna(val))
    header_idx = 0 if is_header_row0 else 1
    df = pd.read_excel(xls_path, sheet_name=sheet, header=header_idx, engine=eng)
    df.columns = [str(c).strip() for c in df.columns]
    return df


def load_alamat_lookup(path):
    """
    Membaca file kamus atau master lookup alamat berdasarkan SID/NO_INTERNET.
    """
    if not path:
        return {}
    lk = pd.read_excel(path, engine=get_excel_engine(path)) if str(path).endswith((".xlsx", ".xls")) else pd.read_csv(path)
    key_col = "SID" if "SID" in lk.columns else "NO_INTERNET"
    return dict(zip(lk[key_col].astype(str), lk["ALAMAT"]))


def merge_raw_excel_files(file_paths):
    """
    Membaca beberapa file Excel mentah (misal per OLO) dan menggabungkannya
    menjadi satu DataFrame tunggal.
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
    Wrapper yang mendukung baik input path tunggal maupun daftar file paths (Multi-File).
    """
    if isinstance(source, (list, tuple)):
        return merge_raw_excel_files(source)
    return load_raw(source)
