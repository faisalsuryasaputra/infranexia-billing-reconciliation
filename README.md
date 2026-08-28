# Otomasi Laporan TIF-4 | InfraNexia (Billing Reconciliation System)

Aplikasi web berbasis **Flask**, **Clean Architecture (Domain-Driven MVC)**, dan **Telkom Infranexia Enterprise Design System** untuk mengolah dan merekonsiliasi data mentah Excel tagihan layanan **TIF-4** menjadi Berita Acara Rekonsiliasi, Laporan Excel Rekapitulasi, dan Visualisasi Analitik Interaktif secara otomatis, akurat, dan efisien.

![Dashboard Analitik InfraNexia TIF-4](static/images/dashboard_preview.png)

Sistem ini didesain khusus agar dapat dioperasikan dengan mudah oleh pengguna **non-IT** maupun pengguna enterprise di lingkungan Wholesale Service Division Telkom InfraNexia.

---

## 🔒 Akses Login (Private Repository)
Karena ini adalah sistem internal, halaman web dilindungi oleh sistem autentikasi. Gunakan kredensial default berikut untuk masuk pertama kali:
* **Username**: `admin`
* **Password**: `admin123`

> Catatan: Kredensial dan panduan alur kerja juga dapat diakses langsung kapan saja melalui tombol bantuan **`?`** di pojok kanan atas aplikasi.

---

## 👨‍💻 Penulis & Hak Cipta (Author Credit)

* **Penulis / Lead Developer**: **Faisal Surya Saputra**
* **Divisi**: Sales Support & Commercial Kalimantan Area 4
* **Organisasi**: PT Telekomunikasi Infrastruktur Indonesia (Telkom InfraNexia)

---

## 🚀 Fitur Utama & Cara Penggunaan

### 1. Dashboard Analytics & Infranexia Bento Box UI
Dashboard menyediakan ringkasan interaktif dari seluruh performa rekonsiliasi yang dilakukan sistem.
* **Cara Pakai**: Setelah login, Anda akan langsung diarahkan ke Dashboard. Gunakan dropdown filter di pojok kanan atas untuk memfilter data berdasarkan periode bulan tertentu atau melihat **Total Semua Periode**. Anda juga bisa memfilter berdasarkan area operasional (Kalimantan / KTI).
* **Fitur Utama**:
  * **Top 20 Mitra OLO**: Peringkat dinamis untuk menyoroti 20 mitra kontributor SID terbesar.
  * **Ringkasan Metrik KPI**: Kartu statistik *real-time* untuk *Total Tagihan*, *Total Layanan Aktif*, *Efisiensi Deduplikasi*, dan *Statistik Mutasi*.
  * **Grafik Proporsional (Chart.js)**: Visualisasi tren pendapatan dan perbandingan mutasi layanan.

### 2. Otomasi Rekonsiliasi & Rolling Rule Engine
Fitur inti untuk memproses data mentah tagihan dari sistem BSS (Business Support System) agar menjadi data bersih yang dikelompokkan per OLO.
* **Cara Pakai**: Buka menu **Pengolahan Sheet**. Unggah file excel tagihan mentah Anda (dukung *multiple files* / satu per satu). Sistem akan langsung membaca, memilah, mendeduplikasi, dan mencocokkan data mentah dengan arsip bulan lalu (*Rolling Rule Engine*).
* **Fitur Utama**: 
  * **Auto-Kategorisasi Layanan**: Memilah otomatis mana SID yang *Existing* (Tabel A), *Pasang Baru* (Tabel B), dan *Churn/Cabut* (Rule D).
  * **Aturan Biaya Otomatis**: Harga layanan *existing* otomatis mengikuti bulan lalu. OTC (Biaya pasang baru) otomatis di-nol-kan jika layanan sudah ada di bulan lalu.
  * **Tabel Validasi Interaktif**: Tabel rekapitulasi mutasi yang dilengkapi scroll vertikal dan sticky header.

### 3. Auto-Discovery & Kelola Master OLO
Mengelola database Mitra OLO untuk keperluan surat menyurat (Berita Acara).
* **Cara Pakai**: Buka menu **Kelola OLO**. Anda bisa mengubah area operasi, nomor kontrak, serta data penanggung jawab (Pihak 2) untuk OLO terkait.
* **Fitur Utama**: Jika Anda mengunggah excel tagihan TIF-4 yang mengandung nama Mitra OLO baru yang belum terdaftar, sistem akan **otomatis mendaftarkannya sebagai draft** (Status: `PENDING_REVIEW`). Admin cukup me-review dan melengkapinya.

### 4. Generator Berita Acara Rekonsiliasi (Word & PDF)
Sistem memiliki 10 Custom OLO Word Templates dan 1 Universal Master Template (`MASTER_BA_TEMPLATE.docx`) untuk memproduksi dokumen Berita Acara Rekonsiliasi secara massal untuk semua OLO secara otomatis.
* **Cara Pakai**: Buka menu **Generator BA**. Pilih file hasil rekonsiliasi dari menu dropdown (Riwayat). Centang mitra OLO yang ingin dibuatkan suratnya, klik *Generate*. Sistem akan mengunduh sebuah `.zip` berisi dokumen Word `.docx` dan `.pdf` yang sudah lengkap dengan tabel rincian, tanda tangan, nilai tagihan, dan data proyek.
* **Dukungan 10 Template OLO Kustom**: `AULIANET`, `BAGUSNET`, `COMTEL`, `CYBERNET`, `KHAMSANET`, `LINTASMAYA`, `NEXPLUS`, `TEENNET`, `TIGAPILAR`, dan `UWAIS`.

### 5. Editor & Pengelolaan Template BA
* **Cara Pakai**: Buka menu **Template BA**. Anda dapat mengedit klausul kontrak, nomor rekening/billing account, data penandatangan Pihak I & Pihak II secara instan langsung di web, mengunggah template Word kustom, atau melihat live preview isi dokumen template.

### 6. Management & Self-Healing History Sync
* **Cara Pakai**: Buka menu **History Laporan**. Di sini Anda bisa mengunduh kembali file `.xlsx` atau `.zip` yang pernah diproses di masa lampau. Jika file dihapus di sini, seluruh statistik di Dashboard akan otomatis terkalkulasi ulang (*Self-Healing*).

### 7. Pusat Bantuan & Pengaturan Sistem (Header Actions)
* **Tombol Bantuan (`?`)**: Membuka modal panduan interaktif berisi prasyarat, petunjuk instalasi LibreOffice, cara menjalankan lokal/Docker, kredensial login, dan alur kerja.
* **Tombol Pengaturan (`settings`)**: Menampilkan status server, framework, status koneksi database SQLite/Supabase, dan SC MAPS API.
* **Tombol Notifikasi (`notifications`)**: Dropdown status kesiapan modul sistem secara *real-time*.

---

## 🛠️ Tech Stack & Dependensi

* **Backend Framework**: Python 3.10+, Flask, Flask-Blueprints (Clean MVC Architecture)
* **Database & ORM**: SQLite3 / PostgreSQL (Supabase Ready), SQLAlchemy, Alembic (Flask-Migrate)
* **Data Processing & Parser**: Pandas, OpenPyXL, Python-Calamine (Rust Engine untuk baca Excel ultra cepat)
* **Document Engine**: python-docx, docxtpl, LibreOffice CLI (`soffice --headless`)
* **Containerization**: Docker & Docker Compose
* **Frontend**: HTML5, Vanilla CSS3 (*Telkom Enterprise Design System*), JavaScript ES6+
* **Visualization**: Chart.js 4.x
* **Alerts & Modals**: SweetAlert2

---

## 🏗️ Arsitektur Proyek (Clean Architecture)

Proyek ini dibangun mengikuti prinsip **Clean Modular Architecture** dengan pemisahan tanggung jawab yang tegas:

```mermaid
graph TD
    subgraph Layer1 ["Presentation Layer (Controllers & Routes)"]
        UI["templates/index.html & static/js/main.js"]
        APP["app.py - Initialization & Factory"]
        AUTH["controllers/auth_controller.py"]
        WEB["controllers/web_controller.py"]
        API["controllers/api_controller.py"]
    end

    subgraph Layer2 ["Application Service Layer"]
        REC["service/reconciliation.py (Rolling Pipeline)"]
        HIS["service/history_service.py (Sync & Self-Healing)"]
        ANA["service/analytics_service.py (KPI & Charts)"]
        SCM["service/scmaps_api_service.py (SC MAPS Retail API)"]
    end

    subgraph Layer3 ["Core Domain & Data Layer"]
        MOD["domain/models.py & constants.py"]
        DB[("data/infranexia.db / Supabase Postgres")]
    end

    subgraph Layer4 ["Infrastructure & I/O Layer"]
        DAT["infrastructure/database.py & models.py (ORM)"]
        EXR["infrastructure/excel_reader.py (Calamine Engine)"]
        EXW["infrastructure/excel_writer.py (Official Excel Format)"]
        ROL["infrastructure/rolling_writer.py (Rolling Engine)"]
        DOC["infrastructure/doc_generator.py (Docx & PDF Generator)"]
        WRD["infrastructure/word_helper.py (Document Styler)"]
        HRE["infrastructure/history_repo.py (History Repository)"]
    end

    UI --> APP
    APP --> AUTH
    APP --> WEB
    APP --> API
    API --> REC
    API --> ANA
    API --> SCM
    WEB --> REC
    REC --> MOD
    ANA --> MOD
    MOD --> DB
    REC --> EXR
    REC --> EXW
    REC --> ROL
    REC --> DOC
    DOC --> WRD
    HIS --> HRE
```

### Penjelasan 4 Layer Clean Architecture

| Layer | Direktori | Tanggung Jawab & Fungsi Utama |
| :--- | :--- | :--- |
| **Layer 1: Presentation Layer** | `controllers/`, `templates/`, `static/` | Menangani interaksi pengguna, routing Flask Blueprints (`/auth`, `/api`, `/`), antarmuka Single Page Application (SPA), modal pop-up panduan, dan rendering halaman web. |
| **Layer 2: Application Service Layer** | `service/` | Berisi use case dan alur logika bisnis utama: *Rolling Rule Engine* (`reconciliation.py`), kalkulasi analitik KPI (`analytics_service.py`), self-healing history sync (`history_service.py`), serta integrasi SC MAPS API (`scmaps_api_service.py`). |
| **Layer 3: Core Domain Layer** | `domain/` | Pusat aturan bisnis independen: struktur entitas domain & DTO (`models.py`), standarisasi nama OLO & kamus template kustom (`constants.py`). |
| **Layer 4: Infrastructure & I/O Layer** | `infrastructure/` | Menangani operasi teknis I/O: parser Excel berkecepatan tinggi dengan Rust engine (`excel_reader.py`), penulisan berkas Excel resmi (`excel_writer.py`), generator Word & PDF massal (`doc_generator.py`), dan database ORM SQLAlchemy (`database.py`, `models.py`). |

---

## 📥 Panduan Deployment & Menjalankan Aplikasi

Aplikasi ini dapat dijalankan baik secara lokal (Development) maupun menggunakan container Docker (Production).

### Opsi 1: Menjalankan Secara Lokal (Development)
Cocok untuk pengembangan atau pengujian di lingkungan lokal:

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

4. **Inisialisasi Database**:
   ```bash
   flask db upgrade
   python scripts_and_tests/seed_db.py
   ```

5. **Prasyarat Konversi PDF (LibreOffice)**:
   Aplikasi menggunakan CLI headless LibreOffice (`soffice`) untuk merender Berita Acara Word menjadi PDF secara otomatis.
   * **macOS**: `brew install --cask libreoffice`
   * **Windows**: Unduh installer resmi dari [libreoffice.org](https://www.libreoffice.org/download/download/)
   * **Linux / Ubuntu**: `sudo apt install -y libreoffice`

6. **Jalankan Server Flask**:
   ```bash
   python app.py
   ```
   Aplikasi web dapat diakses pada: **[http://127.0.0.1:5052](http://127.0.0.1:5052)**

---

### Opsi 2: Deployment via Docker Compose (Server / Production)
Docker image sudah otomatis menyertakan runtime LibreOffice headless:

1. **Build & Run Container**:
   ```bash
   docker-compose up -d --build
   ```

2. **Inisialisasi Database Pertama Kali**:
   ```bash
   docker-compose exec web python scripts_and_tests/init_docker_db.py
   ```

3. **Akses Aplikasi**:
   Aplikasi berjalan pada port `5050` atau port yang dikonfigurasi pada `docker-compose.yml` (e.g. `http://IP_SERVER:5050`).

---

### Opsi 3: Migrasi Database ke Cloud Supabase (Opsional)
Jika ingin menggunakan PostgreSQL cloud di Supabase:
1. Salin file `.env.example` menjadi `.env`.
2. Isi variabel `DATABASE_URL` dengan connection string PostgreSQL Supabase Anda.
3. Jalankan skrip migrasi:
   ```bash
   python migrate_to_supabase.py
   ```

---

## 📁 Struktur Direktori Proyek

```text
website-generate-tif/
├── app.py                            # Inisialisasi Aplikasi Flask & Konfigurasi Utama
├── .env.example                      # Template Konfigurasi Environment & Database URL
├── requirements.txt                  # Dependensi Pustaka Python
├── docker-compose.yml                # Konfigurasi Layanan Multi-Container Docker
├── Dockerfile                        # Konfigurasi Container Image (Python 3.10+ & LibreOffice)
├── README.md                         # Dokumentasi Lengkap Proyek
├── migrate_to_supabase.py            # Skrip Otomatis Migrasi SQLite ke Supabase Postgres
├── issue.md                          # Panduan Arsitektur & Catatan Rekayasa Teknikal
│
├── controllers/                      # Layer 1: Routing & Controllers
│   ├── __init__.py
│   ├── api_controller.py             # REST API (Rekonsiliasi, OLO Master, Template BA, Analytics)
│   ├── auth_controller.py            # Autentikasi Login, Logout, & Session Handler
│   └── web_controller.py             # Route Halaman Web & File Upload Interceptor
│
├── service/                          # Layer 2: Application Use Cases & Business Services
│   ├── __init__.py
│   ├── reconciliation.py             # Rolling Rule Engine & Logika Inti Rekonsiliasi
│   ├── analytics_service.py          # Kalkulasi KPI, Statistik Mutasi, & Dataset Chart
│   ├── history_service.py            # Sinkronisasi Riwayat Berkas & Self-Healing Sync
│   └── scmaps_api_service.py         # Integrasi API Eksternal SC MAPS Wholesale Retail Orders
│
├── domain/                           # Layer 3: Core Domain & Data Entities
│   ├── __init__.py
│   ├── constants.py                  # Pemetaan Alias OLO, Info Perusahaan, & Konstanta Sistem
│   └── models.py                     # Definisi Struktur Data Domain & DTOs
│
├── infrastructure/                   # Layer 4: Infrastructure, Database, & File I/O
│   ├── __init__.py
│   ├── database.py                   # Inisialisasi Database Engine & SQLAlchemy Instance
│   ├── models.py                     # Model ORM Tabel (User, MasterOlo, History, dll.)
│   ├── excel_reader.py               # Parser Excel Berkecepatan Tinggi (Python-Calamine Rust)
│   ├── excel_writer.py               # Pembuat Berkas Laporan Excel Rekonsiliasi TIF-4
│   ├── rolling_writer.py             # Writer Berkas Arsip Rolling Tagihan Bulanan
│   ├── doc_generator.py              # Generator Berita Acara Word (.docx) & PDF Massal (ZIP)
│   ├── word_helper.py                # Utilitas Manipulasi XML & Styling Tabel Word
│   └── history_repo.py               # Repositori Akses & Persistensi Berkas Riwayat
│
├── data/                             # Penyimpanan Berkas Data Lokal & Master
│   ├── infranexia.db                 # Database SQLite Utama
│   ├── olo_master.json               # Master Data Mitra OLO (JSON Backup)
│   ├── pihak1_config.json            # Konfigurasi Default Pejabat Telkom (Pihak I)
│   └── rolling/                      # Folder Penyimpanan Berkas Rolling Arsip Bulanan
│
├── templates/                        # Template Frontend & Berkas Master Word
│   ├── index.html                    # Frontend Single Page Application (Dashboard & 6 Modul)
│   ├── login.html                    # Halaman Login Autentikasi Modern
│   ├── MASTER_BA_TEMPLATE.docx       # Universal Master Template Berita Acara (.docx)
│   └── TIF4_BA-REKON_*_TEMPLATE.docx # 10 Berkas Template Khusus OLO (Aulianet, Bagusnet, dll.)
│
├── static/                           # Aset Statis & Penyimpanan Output
│   ├── css/                          # Stylesheet Kustom & Telkom Enterprise Design Tokens
│   ├── js/                           # JavaScript ES6+ (Chart.js, SPA Router, Modal Handlers)
│   ├── images/                       # Logo Telkom Infranexia, Preview, & Aset Visual
│   └── history/                      # Folder Penyimpanan Berkas Output XLSX & ZIP
│
├── migrations/                       # Berkas Skema Migrasi Database Alembic
└── scripts_and_tests/                # Skrip Pembantu, Seeding, Backup, & Unit Tests
```

---

*Hak Cipta © 2026 PT Telekomunikasi Infrastruktur Indonesia (Telkom InfraNexia). Seluruh Hak Dilindungi.*  
*Dikembangkan oleh **Faisal Surya Saputra** - Divisi Sales Support & Commercial Kalimantan Area 4.*