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
    }
}


def get_olo_info(olo_name: str):
    """
    Fungsi utilitas untuk mencocokkan nama OLO dari sheet/raw data dengan master data OLO_INFO_MAP.
    
    Cara Kerja:
    1. Mengubah olo_name menjadi huruf besar (UPPERCASE) agar tidak sensitif huruf besar/kecil.
    2. Mengecek apakah olo_upper mengandung nama kunci (Key) dari OLO_INFO_MAP atau sebaliknya.
    3. Jika belum ketemu, periksa dalam daftar 'aliases' yang terdaftar di masing-masing OLO.
    4. Mengembalikan dictionary info ("kontrak", "account", "aliases") jika cocok, atau None jika tidak ada.
    
    Parameter:
        olo_name (str): Nama OLO atau nama worksheet dari file Excel mentah.
    
    Return:
        Optional[Dict[str, Any]]: Data kontrak dan rekening mitra, atau None jika tidak dikenali.
    """
    olo_upper = str(olo_name).upper()
    # Iterasi melalui semua entri dalam master data OLO
    for k, v in OLO_INFO_MAP.items():
        # Cek kecocokan parsial dua arah antara key master data dan olo_name
        if k in olo_upper or olo_upper in k:
            return v
        # Cek apakah olo_name cocok dengan salah satu alias OLO tersebut
        for alias in v.get("aliases", []):
            if alias in olo_upper or olo_upper in alias:
                return v
    # Kembalikan None jika tidak ditemukan kecocokan
    return None

