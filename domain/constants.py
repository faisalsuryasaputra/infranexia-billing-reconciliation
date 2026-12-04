# domain/constants.py
# ==============================================================================
# CLEAN ARCHITECTURE: LAYER 1 - DOMAIN CONSTANTS & STATIC MASTER DATA
# ==============================================================================
# File ini menyimpan seluruh konstanta statis, konfigurasi styling openpyxl,
# dan master data kontrak/rekening OLO (Other Licensed Operator) di lingkungan TIF.
# Junior Programmer: Jika ada perubahan pada format kolom Excel yang dikeluarkan,
# warna header tabel, atau penambahan mitra OLO baru, perbarui file ini.
# ==============================================================================

from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

# Daftar standar nama kolom yang akan ditampilkan di hasil rekonsiliasi Excel untuk sheet pelanggan
HEADER_COLS = [
    "NO", "NO_ORDER", "LAYANAN", "BW_MBPS", "OTC", "MRC", "SID", "NO_INTERNET",
    "TANGGAL_AKTIVASI", "TAGIHAN_OTC", "RECURRING_RAPEL", "ADD_ON", "SUB_TOTAL",
    "LOKASI", "ALAMAT", "BULAN", "KETERANGAN",
]

# Set nama-nama kolom yang berisi nilai mata uang (Rupiah/finansial)
# Digunakan oleh excel_writer untuk memberikan format akuntansi/angka secara otomatis
MONEY_COLS = {"OTC", "MRC", "TAGIHAN_OTC", "RECURRING_RAPEL", "ADD_ON", "SUB_TOTAL"}

# ------------------------------------------------------------------------------
# DEFINISI FONT & TATA LETAK EXCEL (OPENPYXL STYLES)
# ------------------------------------------------------------------------------
FONT_NAME = "Arial"
BOLD = Font(name=FONT_NAME, bold=True)
TITLE_FONT = Font(name=FONT_NAME, bold=True, size=14)
NORMAL = Font(name=FONT_NAME)
FONT_WHITE_BOLD = Font(name=FONT_NAME, bold=True, color="FFFFFFFF")  # Teks putih tebal untuk header gelap

# ------------------------------------------------------------------------------
# DEFINISI WARNA (PATTERN FILL) UNTUK EXCEL
# ------------------------------------------------------------------------------
FILL_HEADER = PatternFill("solid", fgColor="FF243F60")  # Dark Blue Corporate untuk Header Tabel
FILL_TOTAL = PatternFill("solid", fgColor="FFFFE699")   # Soft Yellow untuk Baris Total / Subtotal
FILL_C_EXTRA = PatternFill("solid", fgColor="FFC00000") # Dark Red untuk Penanda Data Khusus / Perhatian
FILL_EVEN = PatternFill("solid", fgColor="FFF2F2F2")    # Light Grey untuk baris genap (Zebra Striping)
FILL_ODD = PatternFill("solid", fgColor="FFFFFFFF")     # Putih untuk baris ganjil (Zebra Striping)
FILL_CHURN = PatternFill("solid", fgColor="FFFFCCCC")  # Merah muda untuk baris Pelanggan Cabut
FILL_WARN = PatternFill("solid", fgColor="FFFFFF99")   # Kuning pekat untuk baris Warning/Perhatian
FILL_BARU = PatternFill("solid", fgColor="FFE8F5E9")   # Hijau muda untuk baris Pasang Baru
FILL_INDIKASI = PatternFill("solid", fgColor="FFFFF3E0") # Oranye muda untuk Indikasi Cabut/Hilang

# ------------------------------------------------------------------------------
# DEFINISI BORDER (GARIS TEPI SEL EXCEL)
# ------------------------------------------------------------------------------
THIN_BORDER = Side(style="thin", color="FF808080")
BORDER = Border(left=THIN_BORDER, right=THIN_BORDER, top=THIN_BORDER, bottom=THIN_BORDER)

# ------------------------------------------------------------------------------
# DEFINISI ALIGNMENT (PERATAAN TEKS DI DALAM SEL EXCEL)
# ------------------------------------------------------------------------------
ALIGN_CENTER = Alignment(horizontal="center", vertical="center")
ALIGN_LEFT = Alignment(horizontal="left", vertical="center")
ALIGN_RIGHT = Alignment(horizontal="right", vertical="center")
# Alignment untuk header dengan wrap_text=True agar teks panjang turun ke bawah (multi-line)
ALIGN_HEADER = Alignment(horizontal="center", vertical="center", wrap_text=True)

# ------------------------------------------------------------------------------
# MASTER DATA MITRA OLO (KONTRAK, REKENING ACCOUNT, DAN ALIAS NAMA)
# ------------------------------------------------------------------------------
# Pemetaan lengkap nama resmi mitra OLO ke nomor kontrak kerja sama, account, dan alias yang umum muncul
OLO_INFO_MAP = {
    "AULIA SENTRAL MULTIDATA": {
        "kontrak": "K.Tel.0716/HK810/JIFC-0400000/VII/2025",
        "account": "2-2498471966",
        "aliases": ["AULIA", "AULIANET"]
    },
    "BORNEO BROADBAND TECHNOLOGY": {
        "kontrak": "K.Tel.03/HK810/JIFC-0400000/III/2025",
        "account": "2-2407473781",
        "aliases": ["BORNEO", "BAGUSNET"]
    },
    "COMTELINDO": {
        "kontrak": "K.Tel.0719/HK810/JIFC-0400000/VII/2025",
        "account": "2-2499667093",
        "aliases": ["COMTEL"]
    },
    "CYBERINDO TELEKOMUNIKASI BORNEO": {
        "kontrak": "K.Tel.0718/HK810/JIFC-0400000/VII/2025",
        "account": "2-2499768894",
        "aliases": ["CYBER", "CYBERNET"]
    },
    "KHAZANAH MEDIA NETWORK NUSANTARA": {
        "kontrak": "K.Tel.04/HK810/JIFC-0400000/III/2025",
        "account": "2-2407473849",
        "aliases": ["KHAMSANET"]
    },
    "LINTASMAYA MULTI MEDIA": {
        "kontrak": "K.Tel.01/HK810/JIFC-0400000/III/2025",
        "account": "2-2407473915",
        "aliases": ["LINTASMAYA"]
    },
    "NEXUS INDONESIA PLUS": {
        "kontrak": "K.Tel.0717/HK810/JIFC-0400000/VII/2025",
        "account": "2-2499768738",
        "aliases": ["NEXUS", "NEXPLUS"]
    },
    "TELEKOMUNIKASI NETWORK NUSANTARA": {
        "kontrak": "K.Tel.05/HK810/JIFC-0400000/III/2025",
        "account": "2-2407473980",
        "aliases": ["TNN", "TEENNET"]
    },
    "TIGA PILAR BANUA": {
        "kontrak": "K.Tel.02/HK810/JIFC-04000000/III/2025",
        "account": "2-2407474045",
        "aliases": ["TIGA PILAR", "TIGAPILAR"]
    },
    "UWAIS BORNEO GROUP": {
        "kontrak": "K.Tel.0722/HK810/JIFC-0400000/VII/2025",
        "account": "2-2498471911",
        "aliases": ["UWAIS"]
    },
    "JEFF NETWORK NUSANTARA": {
        "kontrak": "K.Tel.0127/HK810/JIFC-0400000/I/2026",
        "account": "-",
        "aliases": ["JEFF", "JEFFNET"]
    }
}

# ------------------------------------------------------------------------------
# TARGET 11 OLO TIF-4 (SHORT NAME dari kolom OLO di data mentah)
# ------------------------------------------------------------------------------
TARGET_OLO_SHORT_NAMES = [
    "AULIANET",
    "BAGUSNET",
    "CYBERNET",
    "KHAMSANET",
    "LINTASMAYA",
    "NEXPLUS",
    "UWAIS",
    "TEENNET",
    "COMTEL",
    "TIGAPILAR",
    "JEFFNET",
]

# Mapping short name (kolom OLO di mentah) → nama resmi lengkap perusahaan
SHORT_NAME_TO_FULL = {
    "AULIANET":    "PT Aulia Sentral Multidata",
    "BAGUSNET":    "PT Borneo Broadband Technology",
    "CYBERNET":    "PT Cyberindo Telekomunikasi Borneo",
    "KHAMSANET":   "PT Khazanah Media Network Nusantara",
    "LINTASMAYA":  "PT Lintasmaya Multi Media",
    "NEXPLUS":     "PT Nexus Indonesia Plus",
    "UWAIS":       "PT Uwais Borneo Group",
    "TEENNET":     "PT Telekomunikasi Network Nusantara",
    "COMTEL":      "PT Comtelindo",
    "TIGAPILAR":   "PT Tiga Pilar Banua",
    "JEFFNET":     "PT Jeff Network Nusantara",
}

# Mapping short name → info kontrak dan account (digunakan di rolling writer)
SHORT_NAME_TO_INFO = {
    "AULIANET":    {"kontrak": "K.Tel.0716/HK810/JIFC-0400000/VII/2025", "account": "2-2498471966"},
    "BAGUSNET":    {"kontrak": "K.Tel.03/HK810/JIFC-0400000/III/2025",  "account": "2-2407473781"},
    "CYBERNET":    {"kontrak": "K.Tel.0718/HK810/JIFC-0400000/VII/2025", "account": "2-2499768894"},
    "KHAMSANET":   {"kontrak": "K.Tel.04/HK810/JIFC-0400000/III/2025",  "account": "2-2407473849"},
    "LINTASMAYA":  {"kontrak": "K.Tel.01/HK810/JIFC-0400000/III/2025",  "account": "2-2407473915"},
    "NEXPLUS":     {"kontrak": "K.Tel.0717/HK810/JIFC-0400000/VII/2025", "account": "2-2499768738"},
    "UWAIS":       {"kontrak": "K.Tel.0722/HK810/JIFC-0400000/VII/2025", "account": "2-2498471911"},
    "TEENNET":     {"kontrak": "K.Tel.05/HK810/JIFC-0400000/III/2025",  "account": "2-2407473980"},
    "COMTEL":      {"kontrak": "K.Tel.0719/HK810/JIFC-0400000/VII/2025", "account": "2-2499667093"},
    "TIGAPILAR":   {"kontrak": "K.Tel.02/HK810/JIFC-04000000/III/2025", "account": "2-2407474045"},
    "JEFFNET":     {"kontrak": "K.Tel.0127/HK810/JIFC-0400000/I/2026",  "account": "-"},
}

# Nilai-nilai KETERANGAN yang valid sesuai spec System Prompt
KET_TETAP              = "Tabel A - Tetap"
KET_UPDATE             = "Tabel A - Update (Upgrade/Downgrade)"
KET_OTC_DIABAIKAN      = " (OTC Diabaikan)"  # suffix, digabung ke KET_TETAP/KET_UPDATE
KET_INDIKASI_CABUT     = "Tabel A - Indikasi Cabut (Sistem 0)"
KET_INDIKASI_HILANG    = "Tabel A - Indikasi Hilang (Sistem Miss)"
KET_PASANG_BARU        = "Tabel B - Pasang Baru"

# Pejabat Pihak I default (dipakai bila belum dikonfigurasi di database)
DEFAULT_PIHAK1 = {
    "nama": "Affandhi Arief",
    "jabatan": "Manager Sales Support & Commercial Kalimantan",
    "perusahaan": "PT TELKOM INFRASTRUKTUR INDONESIA",
    "alamat": "Jl. MT Haryono No.169 Balikpapan",
}

import re as _re

# Nama OLO hasil auto-discovery berasal dari nama sheet/kolom Excel atau API eksternal,
# jadi hanya karakter "nama perusahaan" yang diizinkan (mencegah stored XSS di UI).
_OLO_NAME_ALLOWED = _re.compile(r"[^A-Z0-9 &.,()\-/]")


def normalize_olo_name(raw) -> str:
    name = str(raw or "").upper().strip()
    if name.startswith("TIF-4 "):
        name = name[len("TIF-4 "):].strip()
    name = _OLO_NAME_ALLOWED.sub("", name)
    return _re.sub(r"\s+", " ", name).strip()[:100]


def load_dynamic_olo_list():
    try:
        from infrastructure.cache import app_cache
        cached = app_cache.get('domain_olos_list')
        if cached is not None:
            return cached
    except Exception:
        app_cache = None

    try:
        from flask import current_app
        if not current_app:
            raise RuntimeError("No app context")
        from infrastructure.models import MasterOlo
        olos = MasterOlo.query.all()
        if olos:
            res = [o.to_dict() for o in olos]
            if app_cache:
                app_cache.set('domain_olos_list', res)
            return res
    except Exception:
        pass

    # Fallback to static mapping
    res = []
    for full, info in OLO_INFO_MAP.items():
        short = info["aliases"][0] if info.get("aliases") else full
        res.append({
            "name": short,
            "kontrak": info.get("kontrak", "-"),
            "account": info.get("account", "-"),
            "aliases": info.get("aliases", [short]),
            "area": "KALIMANTAN",
            "status": "VERIFIED"
        })
    for short, info in SHORT_NAME_TO_INFO.items():
        if not any(r["name"] == short for r in res):
            res.append({
                "name": short,
                "kontrak": info.get("kontrak", "-"),
                "account": info.get("account", "-"),
                "aliases": [short],
                "area": "KALIMANTAN",
                "status": "VERIFIED"
            })
    if app_cache:
        app_cache.set('domain_olos_list', res)
    return res


def register_unrecognized_olo(olo_name: str):
    """
    Otomatis mendaftarkan OLO baru yang terdeteksi dari file Excel ke database
    dengan status 'PENDING_REVIEW' dan area '-' agar dapat direview oleh Admin.
    """
    if not olo_name:
        return
    
    clean_name = normalize_olo_name(olo_name)

    ignored = {"DATA", "SUMMARY TIF 4", "NILAI TAGIHAN", "TOTAL", "SUB TOTAL", "KETERANGAN", "NO", "SID", "NO INTERNET", "NONE", "NAN"}
    if not clean_name or clean_name in ignored or len(clean_name) < 2:
        return

    try:
        from flask import current_app
        if not current_app:
            return
        from infrastructure.models import MasterOlo
        from infrastructure.database import db

        existing = MasterOlo.query.filter_by(name=clean_name).first()
        if existing:
            return

        # Check aliases
        all_olos = MasterOlo.query.all()
        for item in all_olos:
            aliases = item.aliases or []
            name = item.name.upper().strip()
            if clean_name == name or clean_name in aliases or any(a and a in clean_name for a in aliases if len(a) > 3):
                return

        new_entry = MasterOlo(
            name=clean_name,
            area="-",
            kontrak="Belum Diisi",
            account="Belum Diisi",
            aliases=[clean_name],
            status="PENDING_REVIEW"
        )
        db.session.add(new_entry)
        db.session.commit()
        from infrastructure.cache import app_cache
        for key in ('domain_olos_list', 'olos_list', 'templates_list'):
            app_cache.delete(key)
        print(f"[Auto-Discovery] Registered new OLO '{clean_name}' into database as PENDING_REVIEW.")
    except Exception as e:
        try:
            from infrastructure.database import db
            db.session.rollback()
        except Exception:
            pass
        print(f"[Auto-Discovery] Gagal mendaftarkan OLO '{clean_name}': {e}")


# ------------------------------------------------------------------------------
# PEMETAAN KODE AREA NASIONAL TELKOM INFRASTRUKTUR INDONESIA (TIF)
# ------------------------------------------------------------------------------
# Format JMS / Order ID: TIF + YYYY (4 digit) + MM (2 digit) + [Kode Area 2 digit] + [No Order] + _ + [OLO]
# Format No Internet: Awalan 2 digit pertama (11, 12, 13, 14, 15, 16, 17)
NATIONAL_AREA_MAP = {
    "11": "Area 1 Sumatra",
    "12": "Area 2 Jakarta Jabar Banten",
    "13": "Area 2 Jakarta Jabar Banten",
    "14": "Area 3 Jateng DIY",
    "15": "Area 3 Jatim Balnus",
    "16": "Area 4 Kalimantan",
    "17": "Area 4 KTI",
}

ALL_NATIONAL_AREAS = [
    "Area 1 Sumatra",
    "Area 2 Jakarta Jabar Banten",
    "Area 3 Jateng DIY",
    "Area 3 Jatim Balnus",
    "Area 4 Kalimantan",
    "Area 4 KTI",
]


def parse_national_area(order_id_or_jms: str = None, no_internet: str = None, olo_name: str = None) -> str:
    """
    Menentukan Area Nasional TIF secara presisi:
    1. Pola No Internet: 2 digit awalan No Internet (e.g. '11xxxx...' -> '11' -> 'Area 1 Sumatra')
    2. Pola JMS / Order ID: TIF + YYYY (4 digit) + MM (2 digit) + [Kode Area 2 digit: 11..17]
       (e.g. TIF2026051124803 -> '11' -> 'Area 1 Sumatra')
    3. Fallback: Master OLO Database
    """
    import re

    # 1. Cek Awalan 2-Digit NO INTERNET (Metode Paling Presisi & Universal)
    if no_internet:
        s_int = str(no_internet).strip().replace(".0", "").replace(" ", "")
        if len(s_int) >= 2:
            prefix = s_int[:2]
            if prefix in NATIONAL_AREA_MAP:
                return NATIONAL_AREA_MAP[prefix]

    # 2. Cek Pola Kode JMS / Order ID
    if order_id_or_jms:
        s = str(order_id_or_jms).strip().upper()
        # Pola TIF + YYYY + MM + [11-17]
        m1 = re.search(r'TIF\d{4}\d{2}(1[1-7])', s)
        if m1:
            code = m1.group(1)
            if code in NATIONAL_AREA_MAP:
                return NATIONAL_AREA_MAP[code]
        # Pola TIF + YYYY + MM + DD + [11-17]
        m2 = re.search(r'TIF\d{4}\d{2}\d{2}(1[1-7])', s)
        if m2:
            code = m2.group(1)
            if code in NATIONAL_AREA_MAP:
                return NATIONAL_AREA_MAP[code]
        # Pola umum awalan 11..17 sebelum underscore OLO
        m3 = re.search(r'(1[1-7])\d{3,6}_', s)
        if m3:
            code = m3.group(1)
            if code in NATIONAL_AREA_MAP:
                return NATIONAL_AREA_MAP[code]

    # 3. Fallback: Master OLO Database
    if olo_name:
        olo_a = get_olo_area(olo_name)
        if olo_a in ("KALIMANTAN", "Area 4 Kalimantan"):
            return "Area 4 Kalimantan"
        if olo_a in ("KTI", "Area 4 KTI"):
            return "Area 4 KTI"
        if olo_a in ALL_NATIONAL_AREAS:
            return olo_a

    return "-"


def get_olo_area(olo_name: str) -> str:
    """
    Menentukan Area kerja mitra OLO secara dinamis.
    """
    info = get_olo_info(olo_name)
    return info.get("area", "-")


def get_olo_info(olo_name: str):
    """
    Mencocokkan nama OLO dengan master data dinamis (data/olo_master.json).
    Jika belum ada, otomatis mendaftarkannya sebagai PENDING_REVIEW (area '-').
    """
    olo_upper = str(olo_name).upper().strip()
    if olo_upper.startswith("TIF-4 "):
        olo_upper = olo_upper.replace("TIF-4 ", "").strip()

    olos = load_dynamic_olo_list()
    
    # PASS 1: Exact Matches (Highest Priority)
    for item in olos:
        name = str(item.get("name", "")).upper().strip()
        aliases = [str(a).upper().strip() for a in item.get("aliases", [])]
        
        if name == olo_upper or olo_upper in aliases:
            res = dict(item)
            res["area"] = item.get("area", "-")
            return res
            
    # PASS 2: Substring Matches (Fallback)
    for item in olos:
        name = str(item.get("name", "")).upper().strip()
        aliases = [str(a).upper().strip() for a in item.get("aliases", [])]
        
        # Avoid greedy substring matches for very short aliases
        for alias in aliases:
            if alias and len(alias) >= 3 and (alias in olo_upper or olo_upper in alias):
                res = dict(item)
                res["area"] = item.get("area", "-")
                return res
                
        if name and len(name) >= 3 and (name in olo_upper or olo_upper in name):
            res = dict(item)
            res["area"] = item.get("area", "-")
            return res
                
    # Auto-register OLO baru jika belum terdaftar
    register_unrecognized_olo(olo_upper)

    return {
        "name": olo_upper,
        "kontrak": "Belum Diisi",
        "account": "-",
        "aliases": [olo_upper],
        "area": "-",
        "status": "PENDING_REVIEW"
    }


