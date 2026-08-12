# Otomasi Laporan TIF-4 | InfraNexia (Billing Reconciliation System)

Aplikasi web berbasis **Flask**, **Modular Blueprints (MVC)**, dan **Telkom Infranexia Enterprise Design System** untuk mengolah dan merekonsiliasi data mentah Excel tagihan layanan **TIF-4** menjadi Berita Acara Rekonsiliasi, Laporan Excel Rekapitulasi, dan Visualisasi Analitik Interaktif secara otomatis, akurat, dan efisien.

Sistem ini didesain khusus agar dapat dioperasikan dengan mudah oleh pengguna **non-IT** maupun pengguna enterprise di lingkungan Wholesale Service Division Telkom InfraNexia.

---

## 👨‍💻 Penulis & Hak Cipta (Author Credit)

* **Penulis / Lead Developer**: **Faisal Surya Saputra**
* **Divisi**: Sales Support & Commercial Kalimantan Area 4
* **Organisasi**: PT Telekomunikasi Infrastruktur Indonesia (Telkom InfraNexia)

---

## 🚀 Fitur Utama & Penjelasan Logic Sistem

### 1. Otomasi Rekonsiliasi & *Rolling Rule Engine* (Proteksi Tagihan)
* **Pembersihan Data Mentah & Normalisasi**: Membaca sheet mentah Excel menggunakan engine performa tinggi (`python-calamine` / `openpyxl`). Membuang duplikat SID (*deduplication*), merapikan whitespace, serta mengelompokkan data berdasarkan Mitra OLO secara dinamis.
* **Rolling Rule Engine (Master vs Mentah)**: 
  Sistem secara otomatis membaca *History* bulan sebelumnya sebagai "Master File" dan membandingkannya dengan data mentah bulan berjalan. Ini mencegah kebocoran atau pembengkakan tagihan (misal dari data BSS yang kotor).
* **Kategorisasi Layanan Akurat**:
  - **A. Layanan Existing (Tabel A)**: Layanan yang aktif sejak bulan sebelumnya. *Rule Engine* akan memproteksi harga MRC sesuai riwayat dan mengabaikan nilai OTC (Rp 0).
  - **B. Pasang Baru (Tabel B)**: Layanan baru yang pertama kali aktif pada bulan berjalan.
  - **C. Churn / Deaktivasi (Rule D)**: Layanan yang cabut dipertahankan di riwayat untuk bulan berjalan dengan proteksi harga Rp 0 dan *warning* khusus.

### 2. Dashboard Analytics & *Infranexia Bento Box UI*
* **Desain UI/UX Premium**: Menggunakan palet *Infranexia Navy Blue* (`#002046`) & *Red* (`#ED1C24`) dengan gaya *Bento Box* modern (sudut melengkung halus `rounded-2xl`, tanpa *glassmorphism* berlebihan) agar terlihat profesional dan bersih.
* **Multi-Filter Periode & Wilayah**: Pilihan per-bulan penagihan atau Agregat Total, dikelompokkan berdasarkan wilayah operasional mitra OLO (**KALIMANTAN** vs **KTI**).
* **Ringkasan Metrik KPI**: Kartu statistik real-time untuk *Total Hasil Tagihan*, *Total Layanan Active*, *Efisiensi Deduplikasi*, dan *Statistik Mutasi*.
* **Top 10 Mitra OLO**: Peringkat dinamis untuk menyoroti kontributor SID terbesar.
* **Grafik Proporsional (Chart.js)**: Tren Pendapatan & Efisiensi (Mentah vs Hasil) dengan sumbu Y yang diskalakan secara objektif dan Diagram Mutasi Layanan.

### 3. Auto-Discovery & Review Workflow Mitra OLO Baru
* **Deteksi Otomatis dari Excel**: Ketika mengunggah file Excel yang memuat nama Mitra OLO baru yang belum terdaftar di database Master OLO, sistem **secara otomatis mendaftarkannya sebagai draft**.
* **Status `⚠️ Perlu Review (Area '-')`**: OLO baru akan ditandai dengan status `PENDING_REVIEW` dan area `"-"`.
* **Notifikasi Banner & Review Admin**: Admin dapat langsung mengklik tombol **Review & Edit** pada modal **Kelola OLO** untuk menentukan wilayah operasional (**KALIMANTAN** / **KTI**), nomor kontrak, dan rekening. Status OLO otomatis berubah menjadi `VERIFIED`.

### 4. Universal Master BA Template System (`MASTER_BA_TEMPLATE.docx`)
* **1 Master Template untuk Semua OLO Baru**: Admin tidak perlu lagi membuat atau mengunggah berkas Word `.docx` baru secara manual untuk setiap OLO baru.
* **Backward Compatibility**: 10 OLO Kalimantan existing yang sudah memiliki template khusus tetap menggunakan template fisiknya (`TIF4_BA-REKON_<ALIAS>_TEMPLATE.docx`).
* **Format Berita Acara Presisi**: Mengikuti standar dokumen resmi Telkom Infranexia (Berita Acara Rekonsiliasi, Data Project, Data Teknis, Kolom Tanda Tangan Kiri-Kanan, serta Halaman Lampiran Tabel Existing & Baru).

### 5. Management & Self-Healing History Sync
* **Manajemen Riwayat Tanpa Batas**: Menyimpan arsip `.xlsx`, `.zip`, dan metadata `.json` (didukung oleh database SQLite) tanpa batasan jumlah riwayat.
* **Pembersihan Otomatis (Self-Healing)**: Ketika pengguna menghapus satu item di History, sistem backend otomatis membersihkan seluruh berkas berpasangan (`.xlsx`, `.zip`, database record) dan langsung memicu auto-refresh Dashboard secara real-time.

---

## 🏗️ Arsitektur Proyek (Modular Blueprints)

Proyek ini dibangun mengikuti prinsip **Modular Architecture** (mirip dengan MVC) dengan pemisahan tanggung jawab yang tegas:

```mermaid
graph TD
    subgraph Layer1 ["Presentation Layer (Controllers/Routes)"]
        UI[templates/index.html & static/js/main.js]
        APP[app.py - Initialization]
        AUTH[controllers/auth_controller.py]
        WEB[controllers/web_controller.py]
        API[controllers/api_controller.py]
    end

    subgraph Layer2 ["Application Service Layer"]
        REC[service/reconciliation.py]
        HIS[service/history_service.py]
        ANA[service/analytics_service.py]
    end

    subgraph Layer3 ["Core Domain & Data Layer"]
        MOD[infrastructure/models.py - SQLAlchemy]
        CTS[domain/constants.py]
        DB[(data/infranexia.db)]
    end

    subgraph Layer4 ["Infrastructure & I/O Layer"]
        EXR[infrastructure/excel_reader.py]
        EXW[infrastructure/excel_writer.py]
        DOC[infrastructure/doc_generator.py]
        WRD[infrastructure/word_helper.py]
    end

    UI --> APP
    APP --> AUTH
    APP --> WEB
    APP --> API
    API --> REC
    API --> ANA
    WEB --> REC
    REC --> MOD
    ANA --> MOD
    MOD --> DB
    REC --> EXR
    REC --> EXW
    REC --> DOC
    DOC --> WRD
```

---

## 🛠️ Tech Stack & Dependensi

* **Backend Engine**: Python 3.10+, Flask, Flask-Blueprints
* **Database**: SQLite3, SQLAlchemy (Flask-SQLAlchemy), Alembic (Flask-Migrate)
* **Data Processing & Parser**: Pandas, OpenPyXL, Python-Calamine (Rust Engine)
* **Document Engine**: python-docx, docxtpl, LibreOffice CLI (`soffice --headless`)
* **Frontend**: HTML5, Vanilla CSS3 (*Telkom Enterprise Design System*), JavaScript ES6+
* **Visualization**: Chart.js 4.x

---

## 📥 Instalasi & Cara Jalankan Manual

### 1. Clone Repositori
```bash
git clone https://github.com/faisalsuryasaputra/website-generate-tif.git
cd website-generate-tif
```

### 2. Buat & Aktifkan Virtual Environment (.venv)
```bash
python3 -m venv .venv
source .venv/bin/activate  # macOS / Linux
# .venv\Scripts\activate   # Windows
```

### 3. Instal Dependensi
```bash
pip install -r requirements.txt
```

### 4. Setup Database
```bash
flask db upgrade
```

### 5. Prasyarat Konversi PDF (LibreOffice)
Pastikan **LibreOffice** terinstal pada sistem Anda agar konversi Berita Acara ke format PDF berjalan otomatis (`/Applications/LibreOffice.app/Contents/MacOS/soffice` pada macOS atau dalam `PATH` sistem pada Linux/Windows).

### 6. Jalankan Web Server
```bash
python app.py
```
Aplikasi web akan berjalan pada: **[http://127.0.0.1:5052](http://127.0.0.1:5052)**.

---

## 📁 Struktur Direktori Proyek

```text
website-generate-tif/
├── app.py                      # Flask App Initialization & Config
├── controllers/                # Layer 1: Routing & Controllers
│   ├── api_controller.py       # REST API Endpoints (/api/*)
│   ├── auth_controller.py      # Autentikasi Login/Logout
│   └── web_controller.py       # Halaman Web & Upload File
│
├── requirements.txt            # Dependensi Pustaka Python
├── README.md                   # Dokumentasi Utama Proyek
├── issue.md                    # Buku Panduan Rekayasa Teknikal & Logic Sistem
│
├── data/                       # Data Store Terpusat
│   └── infranexia.db           # SQLite Database Utama
│
├── migrations/                 # File Migrasi Database Alembic
│
├── scripts_and_tests/          # File skrip pembantu (Scratch/Cron)
│   ├── backup_scheduler.sh     # Auto Backup Database Script
│   └── remove_parens.py        # Helper script
│
├── domain/                     # Layer 3: Core Domain & Aturan Bisnis
│   ├── constants.py            # Loader Master OLO, get_olo_area, Styling Excel
│   └── models.py               # (Lama, pindah ke infrastructure/models.py)
│
├── service/                    # Layer 2: Application Use Cases / Services
│   ├── analytics_service.py    # Agregasi Dashboard Analytics & SQL Queries
│   ├── history_service.py      # Manajemen Retensi Riwayat Laporan
│   └── reconciliation.py       # Pipeline Utama Rekonsiliasi TIF-4
│
├── infrastructure/             # Layer 4: Infrastructure & File I/O
│   ├── database.py             # Instansiasi SQLAlchemy db
│   ├── models.py               # ORM Models (User, MasterOlo, HistoryReport, dll)
│   ├── excel_reader.py         # Multi-engine loader (Calamine / Openpyxl)
│   ├── excel_writer.py         # Pembuat Worksheet Detail per OLO & SUMMARY
│   ├── doc_generator.py        # Generator Berita Acara Word & Konverter PDF
│   └── word_helper.py          # Formatter Tabel Lampiran Docx
│
├── templates/                  # Frontend Templates & Word Master Files
│   ├── index.html              # UI Web Utama (Dashboard, Master OLO, dll)
│   ├── login.html              # Halaman Autentikasi
│   ├── MASTER_BA_TEMPLATE.docx # Universal Master BA Template
│   └── TIF4_BA-REKON_*.docx    # Template BA Fisik Khusus
│
└── static/                     # Static Assets & Storage
    ├── css/style.css           # Telkom Enterprise Vanilla CSS
    ├── js/main.js              # Client-side Interactive Script & Chart.js
    ├── images/                 # Favicon & Asset Gambar
    └── history/                # Directory Penyimpanan File Arsip Hasil (.xlsx, .zip)
```

---

*Hak Cipta © 2026 PT Telekomunikasi Infrastruktur Indonesia (Telkom InfraNexia). Seluruh Hak Dilindungi.*  
*Dikembangkan oleh **Faisal Surya Saputra** - Divisi Sales Support Kalimantan Area 4.*