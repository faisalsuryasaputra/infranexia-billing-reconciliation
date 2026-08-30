# Infranexia — Executive Revenue Intelligence & Automated Billing Reconciliation System

Aplikasi web enterprise berbasis **Python Flask**, **Clean Architecture (Domain-Driven Service Layer)**, dan **Supabase Cloud PostgreSQL** yang dirancang untuk mengolah dan merekonsiliasi data mentah tagihan layanan **TIF-4** menjadi Berita Acara Rekonsiliasi resmi (Word & PDF), Laporan Rekapitulasi Excel, serta Visualisasi Analitik Interaktif secara otomatis, akurat, dan berkecepatan tinggi.

![Infranexia Dashboard Preview](static/images/dashboard_preview.png)

Sistem ini didesain khusus untuk mendukung operasional divisi **Sales Support & Commercial** di lingkungan **PT Telekomunikasi Infrastruktur Indonesia (Telkom InfraNexia)** dengan antarmuka yang modern, responsif, dan mudah digunakan oleh pengguna non-IT maupun manajemen eksekutif.

---

## 👨‍💻 Penulis & Hak Cipta (Author Credit)

* **Lead Developer / Author**: **Faisal Surya Saputra**
* **Unit / Divisi**: Sales Support & Commercial Kalimantan Area 4
* **Instansi**: PT Telekomunikasi Infrastruktur Indonesia (Telkom InfraNexia)

---

## 🔒 Akses Default Akun (Private Enterprise)

Halaman aplikasi dilindungi oleh sistem autentikasi session-based dengan proteksi CSRF:
* **Username**: `admin`
* **Password**: `admin123`
* **Port Standar**: `5052` (Local) / `5050` (Docker)

---

## 🚀 Fitur & Modul Utama

### 1. 📊 Executive Revenue Intelligence Dashboard
* **Ringkasan Metrik KPI Real-Time**: Total Pendapatan, Layanan Aktif, Efisiensi Deduplikasi, dan Tingkat Mutasi Layanan.
* **Top 20 Mitra OLO**: Peringkat dinamis kontributor SID dan revenue terbesar.
* **Visualisasi Interaktif (Chart.js)**: Grafik perbandingan revenue bulanan, distribusi area operasional (Kalimantan & KTI), serta breakdown mutasi (Existing, Pasang Baru/AO, Upgrade, Downgrade, Deactivate, Dropped).
* **Filter Periode Dinamis**: Kemampuan memfilter data per bulan rekonsiliasi atau menganalisis total kumulatif semua periode.

### 2. ⚡ Otomasi Rekonsiliasi & Rolling Rule Engine
* **Multi-File Rolling Pipeline**: Memproses satu atau beberapa berkas Excel mentah secara simultan dengan parser Rust (*Python-Calamine*) berkecepatan tinggi.
* **Auto-Kategorisasi Layanan**: Mengidentifikasi status SID otomatis (Existing, Pasang Baru, Churn/Cabut, dan Anomali Biaya).
* **Aturan Finansial Otomatis**: Menyelaraskan harga recurring dengan data bulan sebelumnya, meniadakan OTC ganda, dan menghitung total tagihan per OLO secara presisi.

### 3. 📝 Generator Berita Acara (BA) Massal (Word & PDF)
* **Penyimpanan 100% Cloud Database (BLOB Storage)**: Seluruh berkas template Word `.docx` dan output laporan `.xlsx`/`.zip` tersimpan aman di tabel database Supabase PostgreSQL Cloud.
* **Konfigurasi Terpadu 3 Bagian (Unified 3-Section Form)**:
  * **Section I: Data Projek** (Bulan Penagihan, Periode Pemakaian, Tanggal Pelaksanaan).
  * **Section II: Pihak I (Telkom Infra)** (Nama, Jabatan, Perusahaan, Alamat Pejabat Resmi).
  * **Section III: Pihak II (Mitra OLO)** (Nama Direktur, Jabatan, Perusahaan, Alamat Kantor).
* **Ekspor Massal Otomatis**: Menghasilkan arsip `.zip` berisi dokumen Word `.docx` dan konversi `.pdf` resmi via headless LibreOffice engine.
* **Dukungan Template Kustom OLO & Universal Master Template**: Dilengkapi template khusus untuk mitra seperti `AULIANET`, `BAGUSNET`, `COMTEL`, `CYBERNET`, `KHAMSANET`, `LINTASMAYA`, `NEXPLUS`, `TEENNET`, `TIGAPILAR`, `UWAIS`, serta `MASTER_BA_TEMPLATE.docx` untuk ratusan OLO lainnya.

### 4. 🏢 Manajemen Master OLO & Auto-Discovery
* **Direktori 150+ Mitra OLO**: Pengelolaan nama legal, alias penulisan, nomor kontrak, billing account, dan data penandatangan Pihak II.
* **Auto-Discovery Engine**: Mendeteksi otomatis nama OLO baru yang muncul pada berkas tagihan bulanan dan mendaftarkannya sebagai draft `PENDING_REVIEW` agar dapat diverifikasi oleh admin.

### 5. 🗄️ Manajemen Template BA & Riwayat Laporan (Self-Healing)
* **Template BA**: Upload berkas Word kustom, preview dokumen langsung di modal web, unduh, dan hapus berkas template.
* **History Laporan**: Arsip lengkap berkas output rekonsiliasi. Penghapusan riwayat otomatis menyinkronkan dan mengkalkulasi ulang seluruh KPI Dashboard (*Self-Healing Sync*).

---

## 🛡️ Keamanan, Performa & Skalabilitas (Full-Stack Hardening)

Aplikasi dibangun dengan standar kualitas kode dan keamanan enterprise:

| Pilar | Fitur & Implementasi |
|---|---|
| **🔒 Keamanan Data** | **CSRF Protection** (Flask-WTF), **Rate Limiting** (Flask-Limiter), **Anti-XSS Input Sanitization** (strip HTML & null bytes), **Magic Bytes File Validation** (.xlsx & .docx integrity check), **Security Audit Trail** (`data/security_audit.log`). |
| **🛡️ Header Keamanan** | `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `X-XSS-Protection: 1; mode=block`, `Referrer-Policy: strict-origin-when-cross-origin`. |
| **⚡ Performa Ekstrem** | **In-Memory Caching Layer** (`infrastructure/cache.py`) & **Lightweight Querying** (eliminasi N+1 query database, respon API sub-detik < 450ms). |
| **👥 Multi-User Ready** | Arsitektur database cloud terpusat (*Supabase Cloud PostgreSQL*) dengan *isolated process workspace* mendukung akses bersamaan oleh 2 orang atau lebih tanpa bentrok. |

---

## 🏗️ Arsitektur Sistem (Clean Architecture)

Mengadopsi pola 4-Layer Clean Architecture untuk memastikan *Separation of Concerns*, kemudahan perawatan (*maintainability*), dan independensi framework:

```mermaid
graph TD
    classDef pres fill:#eff6ff,stroke:#3b82f6,stroke-width:2px,color:#1e3a8a;
    classDef serv fill:#f0fdf4,stroke:#22c55e,stroke-width:2px,color:#14532d;
    classDef infra fill:#fefce8,stroke:#eab308,stroke-width:2px,color:#713f12;
    classDef domain fill:#fdf2f8,stroke:#ec4899,stroke-width:2px,color:#831843;
    classDef cloud fill:#faf5ff,stroke:#a855f7,stroke-width:2px,color:#581c87;

    subgraph L4 ["🏢 LAYER 4: Presentation & Interface Adapters"]
        UI["💻 Web Interface (HTML5, Tailwind CSS, Vanilla JS, Chart.js)"]:::pres
        AUTH_CTRL["🔐 Auth Controller (CSRF & Session Handling)"]:::pres
        API_CTRL["🌐 REST API Controller (JSON Endpoints)"]:::pres
        WEB_CTRL["📄 Web Controller (Route Dispatcher)"]:::pres
    end

    subgraph L2 ["⚡ LAYER 2: Application Services & Use Cases"]
        RECON_SRV["📊 Reconciliation Service (Rolling Multi-Sheet Engine)"]:::serv
        ANALYTICS_SRV["📈 Analytics Service (Live KPI & Mutation Matrix)"]:::serv
        EXCEL_WRT["📑 Excel Writer (Official Format & Styling)"]:::serv
        SCMAPS_SRV["📡 SC MAPS API Service (Retail Order Integration)"]:::serv
    end

    subgraph L3 ["🛠️ LAYER 3: Infrastructure, Security & Persistence"]
        SECURITY["🛡️ Security Layer (Anti-XSS, Magic Bytes, Audit Log)"]:::infra
        CACHE["⚡ In-Memory Cache (Sub-Second Latency Layer)"]:::infra
        DOC_GEN["📝 Document Generator (Word BLOB Reader & PDF Converter)"]:::infra
        DB_ORM["🗄️ SQLAlchemy ORM & Connection Pooling"]:::infra
        HIST_REPO["📦 History Repository (Report Files Persistence)"]:::infra
    end

    subgraph L1 ["💎 LAYER 1: Core Domain Entities & Business Rules"]
        CONSTANTS["📜 Domain Constants & Business Rules (OLO Mappings, Area, Columns)"]:::domain
    end

    subgraph CLOUD ["☁️ External Services & Database Storage"]
        SUPABASE[("🐘 Supabase Cloud PostgreSQL (BLOB Storage & 150+ OLOs)")]:::cloud
        LIBREOFFICE["📄 LibreOffice Headless (DOCX to PDF Engine)"]:::cloud
    end

    %% Flow Relationships
    UI -->|HTTP Requests| AUTH_CTRL
    UI -->|AJAX API Calls| API_CTRL
    UI -->|Page Navigation| WEB_CTRL

    AUTH_CTRL -->|Audit & Input Sanitization| SECURITY
    API_CTRL -->|Check Cache| CACHE
    CACHE -.->|Cache Miss| RECON_SRV
    CACHE -.->|Cache Miss| ANALYTICS_SRV
    API_CTRL -->|Execute Pipeline| RECON_SRV
    API_CTRL -->|Get Live Analytics| ANALYTICS_SRV
    API_CTRL -->|Generate Documents| DOC_GEN

    RECON_SRV -->|Apply Business Rules| CONSTANTS
    RECON_SRV -->|Write Formatted Sheet| EXCEL_WRT
    RECON_SRV -->|Persist Output| HIST_REPO
    ANALYTICS_SRV -->|Query Mappings| CONSTANTS

    DOC_GEN -->|Load Word Template BLOB| DB_ORM
    DOC_GEN -->|Convert PDF| LIBREOFFICE
    HIST_REPO -->|Persist Reports & BLOBs| DB_ORM
    DB_ORM -->|SSL Connection Pooler| SUPABASE
```

---

## 📁 Struktur Direktori Repositori

```text
website-generate-tif/
├── app.py                            # Inisialisasi Aplikasi Flask, Middleware, & Konfigurasi
├── .env                              # Konfigurasi Environment & Supabase Connection String
├── .env.example                      # Template Konfigurasi Environment
├── requirements.txt                  # Dependensi Pustaka Python
├── Dockerfile                        # Konfigurasi Docker Image (Python 3.10+ & Headless LibreOffice)
├── docker-compose.yml                # Layanan Multi-Container Docker
├── migrate_to_supabase.py            # Skrip Migrasi Lengkap Data & File BLOB ke Supabase Cloud
├── README.md                         # Dokumentasi Resmi Proyek
│
├── controllers/                      # Layer 4: HTTP Routes & Request Dispatchers
│   ├── api_controller.py             # REST API (Analytics, OLO, Templates, BA Gen, History)
│   ├── auth_controller.py            # Autentikasi Login, Logout & CSRF Validation
│   └── web_controller.py             # Rendering Halaman Web Utama & Favicon
│
├── service/                          # Layer 2: Business Logic & Application Use Cases
│   ├── reconciliation_service.py     # Engine Rekonsiliasi Multi-Sheet & Deduplikasi
│   ├── analytics_service.py          # Kalkulasi Metrik KPI, Mutasi, & Data Visualisasi
│   ├── excel_writer.py               # Pembuat Output Excel Rekonsiliasi Berstandar Resmi
│   └── scmaps_api_service.py         # Adapter Integrasi SC MAPS Retail Orders API
│
├── infrastructure/                   # Layer 3: Database, Security, Caching & File Engine
│   ├── database.py                   # SQLAlchemy DB Instance & Migrate Setup
│   ├── models.py                     # Definisi Tabel (User, MasterOlo, BaTemplate, ReportFile, dll.)
│   ├── security.py                   # Sanitasi Anti-XSS, Validasi Magic Bytes, Audit Log
│   ├── cache.py                      # Sistem In-Memory Caching untuk Respon Cepat
│   ├── doc_generator.py              # Generator Dokumen Word (BLOB Reader) & PDF Converter
│   └── history_repo.py               # Repositori Penyimpanan Riwayat Laporan
│
├── domain/                           # Layer 1: Domain Entities & Constants
│   └── constants.py                  # Master Alias OLO, Formatter Kolom, & Aturan Bisnis
│
├── data/                             # Data Lokal, SQLite Cache, & Audit Log
│   ├── infranexia.db                 # Database SQLite Lokal (Backup)
│   └── security_audit.log            # Catatan Audit Keamanan (Login, CSRF, File Uploads)
│
├── templates/                        # Template HTML & Berkas Master Word
│   ├── index.html                    # Single Page Application Dashboard & Modul Rekon
│   ├── login.html                    # Halaman Login Autentikasi Telkom Enterprise
│   └── MASTER_BA_TEMPLATE.docx       # Berkas Master Template Word Universal
│
├── static/                           # Aset Frontend Web
│   ├── css/style.css                 # Telkom Infranexia Enterprise Design System
│   ├── js/main.js                    # Frontend JavaScript ES6+ (Chart.js, SPA Router, AJAX)
│   ├── images/                       # Logo Infranexia, Preview, & Aset Visual
│   └── history/                      # Direktori Cache Berkas XLSX & ZIP
│
└── scripts_and_tests/                # Skrip Pengujian Otomatis & Utilitas Migrasi
```

---

## 💻 Panduan Menjalankan Aplikasi

### Opsi 1: Menjalankan Secara Lokal (Development)

1. **Clone Repositori**:
   ```bash
   git clone https://github.com/faisalsuryasaputra/website-generate-tif.git
   cd website-generate-tif
   ```

2. **Buat & Aktifkan Virtual Environment**:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate  # macOS / Linux
   # .venv\Scripts\activate   # Windows
   ```

3. **Instal Dependensi**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Konfigurasi Environment Database**:
   Salin `.env.example` ke `.env`:
   ```bash
   cp .env.example .env
   ```
   * *Jika menggunakan Supabase Cloud*, isi variabel `DATABASE_URL` dengan connection string PostgreSQL Supabase Anda.
   * *Jika menggunakan SQLite lokal*, kosongkan / beri tanda komentar pada `DATABASE_URL`.

5. **Prasyarat Konversi PDF (LibreOffice)**:
   Aplikasi membutuhkan runtime LibreOffice CLI (`soffice`) untuk merender Berita Acara Word menjadi PDF:
   * **macOS**: `brew install --cask libreoffice`
   * **Windows**: Unduh installer resmi dari [libreoffice.org](https://www.libreoffice.org/download/download/)
   * **Linux / Ubuntu**: `sudo apt install -y libreoffice`

6. **Jalankan Aplikasi Web**:
   ```bash
   python app.py
   ```
   Buka peramban Anda di: **[http://127.0.0.1:5052](http://127.0.0.1:5052)**

---

### Opsi 2: Deployment via Docker Compose (Production Server)

Docker container sudah otomatis terintegrasi dengan Python runtime, LibreOffice headless, dan Gunicorn production server:

1. **Build & Jalankan Container**:
   ```bash
   docker-compose up -d --build
   ```

2. **Akses Aplikasi**:
   Aplikasi siap diakses pada port `5050` (e.g. `http://IP_SERVER:5050`).

---

## 🛠️ Tech Stack & Ekosistem Pustaka

* **Core Framework**: Python 3.10+ / 3.14, Flask, Werkzeug, Jinja2
* **Database & Cloud**: Supabase PostgreSQL Cloud, SQLite3, SQLAlchemy ORM, psycopg2-binary, Flask-Migrate
* **Security & Auth**: Flask-Login, Flask-WTF (CSRF Protection), Flask-Limiter (Rate Limiting), Bleach (Sanitization)
* **High-Performance Parser**: Python-Calamine (Rust-based Excel reader), Pandas, OpenPyXL
* **Document Processing**: docxtpl, python-docx, LibreOffice CLI (`soffice --headless`)
* **Production Server**: Gunicorn WSGI Server (Multi-Worker)
* **Frontend Design**: HTML5, Vanilla CSS3 (*Telkom Infranexia Enterprise Design System*), JavaScript ES6+
* **Chart & Visualizations**: Chart.js 4.x
* **UI Components & Icons**: SweetAlert2, Material Symbols Outlined, Google Fonts (Plus Jakarta Sans, Outfit, JetBrains Mono)

---

## 📄 Lisensi & Hak Cipta

*Hak Cipta © 2026 PT Telekomunikasi Infrastruktur Indonesia (Telkom InfraNexia). Seluruh Hak Dilindungi.*  
*Dikembangkan oleh **Faisal Surya Saputra** — Divisi Sales Support & Commercial Kalimantan Area 4.*