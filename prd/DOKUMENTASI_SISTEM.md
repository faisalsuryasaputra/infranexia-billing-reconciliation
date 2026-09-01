# 📚 Dokumentasi Master Sistem & Panduan Pengembangan (Engineering & Operational Guide)
## Telkom InfraNexia: Platform Rekonsiliasi Penagihan & Otomatisasi Berita Acara Nasional

---

| Dokumen Master | Informasi |
|:---|:---|
| **Aplikasi** | **Telkom InfraNexia (TIF National Billing & BA Automation System)** |
| **Versi Rilis** | **v2.1.0 (National Scale Multi-Area Edition)** |
| **Organisasi** | **PT Telkom Infrastruktur Indonesia (TIF)** |
| **Pengembang** | **Faisal Surya Saputra (Sales Support & Commercial)** |
| **Tujuan Dokumen** | **Panduan Lengkap Arsitektur, Struktur Kode, Modul, dan Operasional untuk Seluruh Tim** |

---

## 📑 Daftar Isi
1. [Peta Navigasi Seluruh Dokumentasi Proyek](#1-peta-navigasi-seluruh-dokumentasi-proyek)
2. [Prinsip Arsitektur Sistem (Clean Architecture 4-Layer)](#2-prinsip-arsitektur-sistem-clean-architecture)
3. [Bedah Struktur Folder & Tanggung Jawab Kode Sumber](#3-bedah-struktur-folder--tanggung-jawab-kode-sumber)
   * [3.1 Entry Point & Konfigurasi Aplikasi (`app.py`, `.env`)](#31-entry-point--konfigurasi-aplikasi)
   * [3.2 Layer 1: Presentation & Controllers (`controllers/`)](#32-layer-1-presentation--controllers)
   * [3.3 Layer 2: Business Logic & Use Cases (`service/`)](#33-layer-2-business-logic--use-cases)
   * [3.4 Layer 3: Core Domain & Constants (`domain/`)](#34-layer-3-core-domain--constants)
   * [3.5 Layer 4: Infrastructure, Database & IO (`infrastructure/`)](#35-layer-4-infrastructure-database--io)
   * [3.6 Master Data & Konfigurasi (`data/`)](#36-master-data--konfigurasi)
   * [3.7 Template & Antarmuka (`templates/` & `static/`)](#37-template--antarmuka)
   * [3.8 Automated Test Suite (`tests/`)](#38-automated-test-suite)
4. [Alur Pipeline Data Rekonsiliasi (End-to-End Flow)](#4-alur-pipeline-data-rekonsiliasi)
5. [Panduan Menjalankan, Menguji & Men-Deploy Sistem](#5-panduan-menjalankan-menguji--men-deploy-sistem)
6. [Troubleshooting & Solusi Kendala Operasional](#6-troubleshooting--solusi-kendala-operasional)

---

## 1. Peta Navigasi Seluruh Dokumentasi Proyek

Untuk mempermudah tim memahami setiap bagian proyek, dokumentasi telah dibagi ke dalam berkas-berkas terstruktur di dalam folder `prd/`:

```
prd/
├── DOKUMENTASI_SISTEM.md      # 📌 Dokumen ini: Panduan teknis master, struktur folder, & SOP operasional
├── PRD.md                     # 📑 Product Requirement Document: Latar belakang bisnis, ERD, & roadmap
├── FITUR_DAN_PANDUAN.md       # 🖼️ Katalog 11 Fitur Lengkap + 12 Gambar Screenshot UI & Bedah Elemen
├── RELASI_ANTAR_TABEL.md      # 🗄️ Spesifikasi Database, Kamus Data, Kardinalitas, & DDL SQL Schema
├── erd_visualizer.html        # ✨ Visualizer Animasi Interaktif ERD Database (Bisa dibuka di browser)
├── adjustmen/                 # 📂 11 Berkas PDF Asli Amandemen I PKS Kontrak Tarif Bitstream 2.0
└── screenshots/               # 📸 13 Berkas Gambar Resolusi Tinggi (Screenshot UI & Diagram ERD)
```

---

## 2. Prinsip Arsitektur Sistem (Clean Architecture)

Aplikasi Telkom InfraNexia mengadopsi pola **Clean Architecture 4-Layer**. Aturan utamanya adalah: **Lapisan dalam tidak boleh bergantung pada lapisan luar** (*Dependency Inversion*).

```mermaid
flowchart TD
    subgraph Layer1 [Layer 1: Presentation Layer]
        A[controllers/web_controller.py - UI Routes]
        B[controllers/api_controller.py - REST API / OpenAPI]
        C[controllers/auth_controller.py - Auth & Security]
    end
    
    subgraph Layer2 [Layer 2: Service / Application Layer]
        D[service/reconciliation.py - Pipeline Rekonsiliasi]
        E[service/analytics_service.py - Analitik & Dashboard]
        F[service/history_service.py - Arsip & Cloud BLOB]
        G[service/scmaps_api_service.py - Integrasi SC MAPS]
    end
    
    subgraph Layer3 [Layer 3: Core Domain Layer]
        H[domain/constants.py - Parser Area Nasional & Master Rules]
        I[domain/master_schema.py - Normalisasi Kolom]
        J[domain/models.py - Domain Entities]
    end
    
    subgraph Layer4 [Layer 4: Infrastructure Layer]
        K[infrastructure/database.py - SQLAlchemy Cloud Pool]
        L[infrastructure/models.py - PostgreSQL Tables ORM]
        M[infrastructure/cache.py - In-Memory Fast Cache]
        N[infrastructure/excel_reader.py - Calamine Reader]
        O[infrastructure/excel_writer.py - Excel Layout Generator]
        P[infrastructure/rolling_writer.py - 4-Table Sheet Builder]
        Q[infrastructure/doc_generator.py - DocxTemplate Generator]
    end
    
    Layer1 --> Layer2
    Layer2 --> Layer3
    Layer2 --> Layer4
    Layer4 --> Layer3
```

---

## 3. Bedah Struktur Folder & Tanggung Jawab Kode Sumber

Berikut adalah tanggung jawab teknis dari setiap berkas di dalam repositori:

---

### 3.1 Entry Point & Konfigurasi Aplikasi

* [**`app.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/app.py):
  * Titik masuk utama aplikasi (*Application Factory*).
  * Inisialisasi Flask, konfigurasi sesi, integrasi `CSRFProtect`, `Limiter`, dan `LoginManager`.
  * Koneksi ke PostgreSQL Supabase Cloud dengan *auto-sync sequence ID*.
  * Pendaftaran seluruh Blueprint (`web_bp`, `api_bp`, `auth_bp`).
* [**`.env.example`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/.env.example):
  * Template variabel lingkungan (koneksi database `DATABASE_URL`, `SECRET_KEY`, port server, dan mode debug).

---

### 3.2 Layer 1: Presentation & Controllers (`controllers/`)

* [**`controllers/web_controller.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/controllers/web_controller.py):
  * Menangani rute antarmuka pengguna: halaman utama dashboard (`/`), halaman pengolahan sheet, template BA, kelola OLO, dan history laporan.
  * Menangani form upload berkas Excel mentah, form data adjustment, dan pemrosesan rekonsiliasi.
* [**`controllers/api_controller.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/controllers/api_controller.py):
  * Menyediakan endpoint RESTful JSON: `/api/v1/analytics/summary`, `/api/v1/olos`, `/api/adjustment/template`, `/api/health`.
  * Menyediakan dokumentasi interaktif **Swagger UI** (`/api/docs`) dan spesifikasi **OpenAPI 3.0** (`/api/openapi.json`).
* [**`controllers/auth_controller.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/controllers/auth_controller.py):
  * Menangani alur login, logout, proteksi brute-force, dan manajemen sesi pengguna.

---

### 3.3 Layer 2: Business Logic & Use Cases (`service/`)

* [**`service/reconciliation.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/service/reconciliation.py):
  * **Jantung Pemrosesan Utama**: Melakukan normalisasi kolom, pembersihan duplikasi log, penentuan area nasional, dan pembagian ke dalam 4 tabel:
    * **Tabel A**: Layanan Existing (OTC Rp 0, MRC flat 1 bulan).
    * **Tabel B**: Pasang Baru AO (OTC full, MRC prorata tanggal pasang).
    * **Tabel C**: Rapel & Penyesuaian Tarif Amandemen PKS.
    * **Sheet Churn**: Pelanggan Cabut/Deaktivasi resmi.
    * **Sheet Summary**: Rekapitulasi matematis total tagihan seluruh OLO.
* [**`service/analytics_service.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/service/analytics_service.py):
  * Menghitung metrik kartu KPI (Total Pendapatan, Pertumbuhan MoM, Total SID, Efisiensi Deduplikasi).
  * Menghasilkan data grafik Tren Bulanan, Komparasi 6 Wilayah Nasional, dan Leaderboard OLO.
* [**`service/history_service.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/service/history_service.py):
  * Mengelola penyimpanan dan pembacaan arsip biner (*Cloud BLOB*) file `.xlsx` dan paket Word `.zip` di database PostgreSQL.
* [**`service/scmaps_api_service.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/service/scmaps_api_service.py):
  * Klien integrasi API ke sistem hulu SC MAPS Telkom Infra untuk memverifikasi status provisioning fisik SID.

---

### 3.4 Layer 3: Core Domain & Constants (`domain/`)

* [**`domain/constants.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/domain/constants.py):
  * **Parser Kode Area Nasional (`parse_national_area`)**: Mesin pendeteksi 2-digit dari kode JMS (`TIFYYYYMM[11..17]...`) dan awalan No Internet:
    * `11` $\rightarrow$ Area 1 Sumatra
    * `12` & `13` $\rightarrow$ Area 2 Jakarta Jabar Banten
    * `14` $\rightarrow$ Area 3 Jateng DIY
    * `15` $\rightarrow$ Area 3 Jatim Balnus
    * `16` $\rightarrow$ Area 4 Kalimantan
    * `17` $\rightarrow$ Area 4 KTI
  * Format styling Excel: Warna header, font korporat, border tipis, format mata uang rupiah.
* [**`domain/master_schema.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/domain/master_schema.py):
  * Skema pemetaan kolom mentah bervariasi (*fuzzy column aliases*) menjadi format kolom baku internal.
* [**`domain/models.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/domain/models.py):
  * Objek dataclass entitas domain: `OLOInfo`, `OLOSummary`, `MutationType`.

---

### 3.5 Layer 4: Infrastructure, Database & IO (`infrastructure/`)

* [**`infrastructure/database.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/infrastructure/database.py):
  * Konfigurasi koneksi SQLAlchemy ke PostgreSQL Supabase Cloud dengan *pool recycle* dan pencegahan *stale connection*.
* [**`infrastructure/models.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/infrastructure/models.py):
  * Definisi ORM tabel basis data: `User`, `MasterOlo`, dan `HistoryReport`.
* [**`infrastructure/cache.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/infrastructure/cache.py):
  * In-Memory Fast Cache Engine dengan dukungan TTL (*Time-To-Live*) dan *prefix invalidation* untuk respon sub-detik (< 450 ms).
* [**`infrastructure/excel_reader.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/infrastructure/excel_reader.py):
  * Mesin pembaca file Excel mentah berbasis **Calamine Engine** untuk performa ekstraksi super cepat.
* [**`infrastructure/rolling_writer.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/infrastructure/rolling_writer.py):
  * Pembangun struktur sheet per-OLO yang menyusun Tabel A, Tabel B, Tabel C, Sheet Churn, dan Sheet Summary secara otomatis.
* [**`infrastructure/doc_generator.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/infrastructure/doc_generator.py):
  * Generator dokumen Word Berita Acara (`.docx`) menggunakan template Jinja2 `docxtpl`.

---

### 3.6 Master Data & Konfigurasi (`data/`)

* [**`data/olo_master.json`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/data/olo_master.json):
  * Direktori 150 Mitra OLO seluruh Indonesia dengan status `VERIFIED` dan pemetaan 6 Area Nasional.
* [**`data/pihak1_config.json`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/data/pihak1_config.json):
  * Konfigurasi profil resmi pejabat penandatangan internal PT Telkom Infrastruktur Indonesia.
* [**`data/pihak2_defaults.json`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/data/pihak2_defaults.json):
  * Data default penanggung jawab (Direktur/PIC), alamat operasional, dan nomor kontrak PKS masing-masing mitra OLO.

---

### 3.7 Template & Antarmuka (`templates/` & `static/`)

* [**`templates/index.html`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/templates/index.html):
  * Single Page Application (SPA) dashboard utama dengan Glassmorphism dan responsive Tailwind CSS.
* [**`templates/login.html`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/templates/login.html):
  * Halaman login aman dengan proteksi CSRF token.
* [**`templates/*.docx`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/templates):
  * Master berkas template dokumen Berita Acara resmi PT Telkom Infrastruktur Indonesia.
* [**`static/js/main.js`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/static/js/main.js):
  * Logika interaktif frontend (Chart.js rendering, drag-and-drop uploader, dynamic modals, auto-resize charts).
* [**`static/css/style.css`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/static/css/style.css):
  * Standar desain korporat Telkom Infra (Crimson Red, Slate Dark, Glassmorphism, Material Design).

---

### 3.8 Automated Test Suite (`tests/`)

* [**`tests/test_api.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/tests/test_api.py): 9 Unit test untuk endpoint REST API, Swagger UI, OpenAPI spec, download template adjustment, dan autentikasi.
* [**`tests/test_security.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/tests/test_security.py): 5 Unit test keamanan (sanitasi XSS, validasi Magic Bytes berkas upload, error handling).
* [**`tests/test_cache.py`**](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/tests/test_cache.py): 4 Unit test mesin cache (TTL expiry, miss/hit, cache eviction).

---

## 4. Alur Pipeline Data Rekonsiliasi

```
[1. Upload Raw Excel/CSV]
           ↓
[2. Validasi Keamanan Magic Bytes & Sanitasi]
           ↓
[3. Deduplikasi Cerdas: Sort Tanggal PS Terbaru ➔ Drop Duplikat Log]
           ↓
[4. Mesin Parser Area Nasional: Ekstraksi 2-Digit JMS & No Internet]
           ↓
[5. Komparasi Data Bulan N vs N-1 (Master Rolling Engine)]
    ├── Pelanggan Ada di Bulan N-1 & N  ➔ 🔵 TABEL A (Existing: OTC Rp 0, MRC Flat)
    ├── Pelanggan Baru Muncul di Bulan N ➔ 🟢 TABEL B (AO: OTC Full, MRC Prorata)
    ├── Data Penyesuaian / Rapel Amandemen ➔ 🟠 TABEL C (Adjustment)
    └── Pelanggan Hilang & SC MAPS Putus  ➔ 🔴 SHEET CHURN (Tagihan Rp 0)
           ↓
[6. Agregasi Finansial Sheet SUMMARY TIF (Formula Penjumlahan Otomatis)]
           ↓
[7. Output Generation]
    ├── Pembuatan File Excel: Hasil_TIF4_[Bulan]_[Tahun].xlsx
    └── Pembuatan Dokumen Word BA: BA_REKON_[OLO].docx (Paket ZIP)
           ↓
[8. Penyimpanan Permanen Biner ke PostgreSQL Supabase Cloud BLOB]
```

---

## 5. Panduan Menjalankan, Menguji & Men-Deploy Sistem

### 5.1 Menjalankan Secara Lokal (Python Virtual Environment)
1. **Buka Terminal** pada direktori proyek.
2. **Aktifkan Virtual Environment**:
   ```bash
   source .venv/bin/activate
   ```
3. **Jalankan Aplikasi**:
   ```bash
   python app.py
   ```
4. **Buka Browser**: Akses `http://127.0.0.1:5001`.

---

### 5.2 Menjalankan Automated Test Suite
Pastikan seluruh 18 unit test lolos sebelum melakukan perubahan besar pada kode:
```bash
pytest
```
*Expected Result*: `18 passed, 2 warnings in ~2.5s (100% PASSED)`

---

### 5.3 Menjalankan dengan Docker Container
Aplikasi dapat dijalankan secara terisolasi menggunakan Docker Compose:
```bash
docker-compose up -d --build
```
Aplikasi akan berjalan pada port `5001` dengan konfigurasi siap produksi.

---

## 6. Troubleshooting & Solusi Kendala Operasional

| Gejala / Kendala | Kemungkinan Penyebab | Solusi Penanganan |
|:---|:---|:---|
| **File Excel gagal diproses saat upload** | Format ekstensi salah atau berkas rusak. | Pastikan file berformat `.xlsx`, `.xls`, atau `.csv` asli dan memiliki kolom `NO INTERNET` / `EXTERNAL ID`. |
| **Nama Mitra OLO tidak terdeteksi otomatis** | Nama sheet di Excel menggunakan singkatan baru yang belum terdaftar. | Buka menu **Kelola OLO**, edit data mitra yang bersangkutan, lalu tambahkan singkatan tersebut ke dalam kolom **Aliases**. |
| **Angka Total Tagihan berbeda dengan estimasi** | Ada penyesuaian tarif di Tabel C atau ada prorata pasang baru di Tabel B. | Periksa lembar kerja sheet OLO terkait di Excel; sistem menggunakan formula penjumlahan eksak matematis. |
| **Koneksi Database Timeout** | Koneksi internet lambat ke cloud Supabase. | Sistem memiliki *In-Memory Fast Cache* bawaan yang akan tetap menyajikan data analitik secara instan. |

---

Dokumen ini menjadi rujukan resmi bagi seluruh tim teknis dan operasional **PT Telkom Infrastruktur Indonesia**.
