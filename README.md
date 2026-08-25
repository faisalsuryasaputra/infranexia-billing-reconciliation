# Otomasi Laporan TIF-4 | InfraNexia (Billing Reconciliation System)

Aplikasi web berbasis **Flask**, **Modular Blueprints (MVC)**, dan **Telkom Infranexia Enterprise Design System** untuk mengolah dan merekonsiliasi data mentah Excel tagihan layanan **TIF-4** menjadi Berita Acara Rekonsiliasi, Laporan Excel Rekapitulasi, dan Visualisasi Analitik Interaktif secara otomatis, akurat, dan efisien.

![Dashboard Analitik InfraNexia TIF-4](static/images/dashboard_preview.png)

Sistem ini didesain khusus agar dapat dioperasikan dengan mudah oleh pengguna **non-IT** maupun pengguna enterprise di lingkungan Wholesale Service Division Telkom InfraNexia.

---

## 🔒 Akses Login (Private Repository)
Karena ini adalah sistem internal, halaman web dilindungi oleh sistem autentikasi. Gunakan kredensial default berikut untuk masuk pertama kali:
* **Username**: `admin`
* **Password**: `admin123`

---

## 👨‍💻 Penulis & Hak Cipta (Author Credit)

* **Penulis / Lead Developer**: **Faisal Surya Saputra**
* **Divisi**: Sales Support & Commercial Kalimantan Area 4
* **Organisasi**: PT Telekomunikasi Infrastruktur Indonesia (Telkom InfraNexia)

---

## 🚀 Fitur Utama & Cara Penggunaan

### 1. Dashboard Analytics & *Infranexia Bento Box UI*
Dashboard menyediakan ringkasan interaktif dari seluruh performa rekonsiliasi yang dilakukan sistem.
* **Cara Pakai**: Setelah login, Anda akan langsung diarahkan ke Dashboard. Gunakan dropdown filter di pojok kanan atas untuk memfilter data berdasarkan periode bulan tertentu atau melihat **Total Semua Periode**. Anda juga bisa memfilter berdasarkan area operasional (Kalimantan/KTI).
* **Fitur Utama**:
  * **Top 20 Mitra OLO**: Peringkat dinamis untuk menyoroti 20 mitra kontributor SID terbesar.
  * **Ringkasan Metrik KPI**: Kartu statistik *real-time* untuk *Total Tagihan*, *Total Layanan Aktif*, *Efisiensi Deduplikasi*, dan *Statistik Mutasi*.
  * **Grafik Proporsional (Chart.js)**: Visualisasi tren pendapatan dan perbandingan mutasi layanan.

### 2. Otomasi Rekonsiliasi & *Rolling Rule Engine*
Fitur inti untuk memproses data mentah tagihan dari sistem BSS (Business Support System) agar menjadi data bersih yang dikelompokkan per OLO.
* **Cara Pakai**: Buka menu **Otomasi TIF-4**. Unggah file excel tagihan mentah Anda (dukung *multiple files* / satu per satu). Sistem akan langsung membaca, memilah, mendeduplikasi, dan mencocokkan data mentah dengan arsip bulan lalu (*Rolling Rule Engine*).
* **Fitur Utama**: 
  * **Auto-Kategorisasi Layanan**: Memilah otomatis mana SID yang *Existing* (Tabel A), *Pasang Baru* (Tabel B), dan *Churn/Cabut* (Rule D).
  * Harga layanan *existing* otomatis mengikuti bulan lalu. OTC (Biaya pasang baru) otomatis di-nol-kan jika layanan sudah ada di bulan lalu.

### 3. Auto-Discovery & Kelola Master OLO
Mengelola database Mitra OLO untuk keperluan surat menyurat (Berita Acara).
* **Cara Pakai**: Buka menu **Kelola OLO**. Anda bisa mengubah area operasi, nomor kontrak, serta data penanggung jawab (Pihak 2) untuk OLO terkait.
* **Fitur Utama**: Jika Anda mengunggah excel tagihan TIF-4 yang mengandung nama Mitra OLO baru yang belum terdaftar, sistem akan **otomatis mendaftarkannya sebagai draft** (Status: `PENDING_REVIEW`). Admin cukup me-review dan melengkapinya.

### 4. Generator Berita Acara Rekonsiliasi (Word & PDF)
Sistem memiliki 1 Universal Master Template (`MASTER_BA_TEMPLATE.docx`) yang bisa digunakan untuk memproduksi dokumen Berita Acara Rekonsiliasi secara massal untuk semua OLO secara otomatis.
* **Cara Pakai**: Buka menu **Generator BA**. Pilih file hasil rekonsiliasi dari menu dropdown (Riwayat). Centang mitra OLO yang ingin dibuatkan suratnya, klik *Generate*. Sistem akan mengunduh sebuah `.zip` berisi dokumen Word `.docx` dan `.pdf` yang sudah lengkap dengan tabel rincian, tanda tangan, nilai tagihan, dan data proyek.

### 5. Management & Self-Healing History Sync
* **Cara Pakai**: Buka menu **Riwayat Hasil**. Di sini Anda bisa mengunduh kembali file `.xlsx` atau `.zip` yang pernah diproses di masa lampau. Jika file dihapus di sini, seluruh statistik di Dashboard akan otomatis terkalkulasi ulang (*Self-Healing*).

---

## 🛠️ Tech Stack & Dependensi

* **Backend Framework**: Python 3.10+, Flask, Flask-Blueprints (MVC Architecture)
* **Database & ORM**: SQLite3, SQLAlchemy (Flask-SQLAlchemy), Alembic (Flask-Migrate)
* **Data Processing & Parser**: Pandas, OpenPyXL, Python-Calamine (Rust Engine untuk baca Excel super cepat)
* **Document Engine**: python-docx, docxtpl, LibreOffice CLI (`soffice --headless`)
* **Containerization**: Docker & Docker Compose
* **Frontend**: HTML5, Vanilla CSS3 (*Telkom Enterprise Design System*), JavaScript ES6+
* **Visualization**: Chart.js 4.x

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

## 📥 Panduan Deployment (Server & Lokal)

Aplikasi ini sangat mudah di-deploy baik menggunakan lingkungan bare-metal maupun menggunakan Docker.

### Opsi 1: Deployment via Docker Compose (Rekomendasi untuk Server)
Ini adalah cara terbaik untuk mendeploy aplikasi ke Server Linux (Ubuntu/CentOS). Docker sudah menyertakan instalasi LibreOffice sehingga Anda tidak perlu repot mengaturnya di level OS.

1. **Persyaratan**: Pastikan server sudah terinstal `docker` dan `docker-compose`.
2. **Clone Repositori**:
   ```bash
   git clone https://github.com/faisalsuryasaputra/website-generate-tif.git
   cd website-generate-tif
   ```
3. **Build & Run (Detached Mode)**:
   ```bash
   docker-compose up -d --build
   ```
4. **Setup Database Pertama Kali**:
   ```bash
   docker-compose exec web python scripts_and_tests/init_docker_db.py
   ```
   *Note: Skrip ini akan otomatis melakukan migrasi skema tabel dan menanamkan (seeding) default user admin.*
5. **Selesai!** Aplikasi berjalan di port `5050` pada server Anda. Akses menggunakan alamat IP server Anda (e.g. `http://IP_SERVER:5050`).

### Opsi 2: Instalasi Manual (Lokal Development)
Cocok untuk pengembangan atau jika dijalankan di laptop Windows/macOS.

1. **Clone Repositori & Buat Virtual Environment**:
   ```bash
   git clone https://github.com/faisalsuryasaputra/website-generate-tif.git
   cd website-generate-tif
   python3 -m venv .venv
   source .venv/bin/activate  # macOS / Linux
   # .venv\Scripts\activate   # Windows
   ```

2. **Instal Dependensi**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Setup Database**:
   ```bash
   flask db upgrade
   python scripts_and_tests/seed_db.py
   ```

4. **Prasyarat Konversi PDF (LibreOffice)**:
   Pastikan **LibreOffice** terinstal pada sistem Anda agar fitur *Generate BA (PDF)* berjalan normal.
   - macOS: LibreOffice terdeteksi otomatis di `/Applications/LibreOffice.app/Contents/MacOS/soffice`
   - Linux/Windows: Pastikan `soffice` ada di dalam `PATH` sistem Anda.

5. **Jalankan Web Server**:
   ```bash
   python app.py
   ```
   Aplikasi web berjalan pada: **[http://127.0.0.1:5052](http://127.0.0.1:5052)**.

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
├── docker-compose.yml          # Konfigurasi Docker Compose
├── Dockerfile                  # Konfigurasi Docker Image
├── README.md                   # Dokumentasi Utama Proyek
├── issue.md                    # Buku Panduan Rekayasa Teknikal
│
├── data/                       # Data Store Terpusat
│   └── infranexia.db           # SQLite Database Utama
│
├── migrations/                 # File Migrasi Database Alembic
│
├── scripts_and_tests/          # File skrip pembantu (Scratch/Cron)
│   ├── backup_scheduler.sh     # Auto Backup Database Script
│   ├── init_docker_db.py       # Script setup db untuk Docker
│   └── seed_db.py              # Script penyemaian data awal
│
├── domain/                     # Layer 3: Core Domain & Aturan Bisnis
├── service/                    # Layer 2: Application Use Cases / Services
├── infrastructure/             # Layer 4: Infrastructure, ORM, & File I/O
├── templates/                  # Frontend Templates & Word Master Files
└── static/                     # CSS, JS, Images, dan Folder History Hasil
```

---

*Hak Cipta © 2026 PT Telekomunikasi Infrastruktur Indonesia (Telkom InfraNexia). Seluruh Hak Dilindungi.*  
*Dikembangkan oleh **Faisal Surya Saputra** - Divisi Sales Support Kalimantan Area 4.*