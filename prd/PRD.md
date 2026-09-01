# Product Requirement Document (PRD) & Panduan Lengkap Sistem
## Telkom InfraNexia: Platform Rekonsiliasi Billing & Otomatisasi Berita Acara Nasional

---

| Dokumen Spesifikasi | Informasi Detail |
|:---|:---|
| **Nama Aplikasi** | **Telkom InfraNexia (TIF National Billing Reconciliation & BA Generator)** |
| **Versi Rilis** | **Release v2.1.0 (National Scale Edition)** |
| **Entitas Pemilik** | **PT Telkom Infrastruktur Indonesia (TIF)** |
| **Pengembang Utama** | **Faisal Surya Saputra (Sales Support & Commercial)** |
| **Sasaran Pengguna** | Tim Commercial, Tim Billing & Finance, Account Manager (AM), Auditor Internal |
| **Cakupan Wilayah** | **Seluruh Indonesia (Area 1 Sumatra s.d Area 4 KTI)** |
| **Status Dokumen** | **LENGKAP, FINAL & SIAP UNTUK TIM** |

---

## 📑 Daftar Isi
1. [Latar Belakang, Masalah & Solusi Bisnis](#1-latar-belakang-masalah--solusi-bisnis)
2. [Tech Stack & Arsitektur Sistem (Clean Architecture)](#2-tech-stack--arsitektur-sistem)
3. [Diagram Relasi Database (ERD & Struktur Tabel)](#3-diagram-relasi-database-erd)
4. [Bedah Lengkap Fitur, Alur & Kegunaan (Beserta Screenshot)](#4-bedah-lengkap-fitur-alur--kegunaan)
   * [4.1 Dashboard Analitik Nasional & Header Kontrol](#41-dashboard-analitik-nasional--header-kontrol)
   * [4.2 Grafik Tren, Komparasi Area & Leaderboard OLO](#42-grafik-tren-komparasi-area--leaderboard-olo)
   * [4.3 Modul Pengolahan Sheet & Upload Rekonsiliasi](#43-modul-pengolahan-sheet--upload-rekonsiliasi)
   * [4.4 Template Berita Acara (BA) 3-Section Terpadu](#44-template-berita-acara-ba-3-section-terpadu)
   * [4.5 Master Direktori & Modal Kelola Data OLO](#45-master-direktori--modal-kelola-data-olo)
   * [4.6 Repositori Riwayat Laporan & Detail Rekapitulasi](#46-repositori-riwayat-laporan--detail-rekapitulasi)
   * [4.7 Panduan Teknis Interaktif & Format 4 Tabel](#47-panduan-teknis-interaktif--format-4-tabel)
   * [4.8 Modal Pengaturan Sistem & Konfigurasi API](#48-modal-pengaturan-sistem--konfigurasi-api)
5. [Logika Bisnis & Core Engine Rekonsiliasi](#5-logika-bisnis--core-engine-rekonsiliasi)
6. [Fitur yang Belum Terealisasi & Roadmap Pengembangan](#6-fitur-yang-belum-terealisasi--roadmap-pengembangan)

---

## 1. Latar Belakang, Masalah & Solusi Bisnis

### 1.1 Masalah Operasional di Lapangan
Sebagai penyedia infrastruktur *Wholesale Bitstream / VULA* nasional, PT Telkom Infrastruktur Indonesia (TIF) melayani ratusan operator mitra (*Other Licensed Operator / OLO*). Setiap bulan, tim Commercial dan Finance menghadapi tantangan:
1. **Data Mentah Sangat Kotor & Berulang**: File CSV/Excel hasil penarikan hulu memuat ribuan baris data dengan log ganda (*duplicate logs*), tanggal aktivasi acak, dan nama mitra yang tidak terstandarisasi.
2. **Resiko Kebocoran Pendapatan (*Revenue Leakage*)**: Rentannya salah hitung antara pelanggan lama (*Existing*), pelanggan baru (*AO*), pelanggan ganti paket (*Upgrade/Downgrade*), dan pelanggan yang tidak tercatat di tagihan.
3. **Penyusunan Berita Acara (BA) Sangat Lambat**: Membuat berkas BA Word (`.docx`) dan rekapitulasi Excel (`.xlsx`) secara manual untuk puluhan OLO membutuhkan waktu 3–5 hari kerja per bulan.

### 1.2 Solusi yang Dihadirkan Aplikasi
Aplikasi **Telkom InfraNexia** mengotomatiskan seluruh alur kerja ini:
* ⚡ **Rekonsiliasi Otomatis < 10 Detik**: Mengubah puluhan ribu baris data mentah menjadi file Excel 4-Tabel rapi dan puluhan berkas BA Word siap tanda tangan.
* 🛡️ **Proteksi Pendapatan (*Two-Tier Validation*)**: Membedakan secara akurat antara *Indikasi Hilang* sementara dengan *Deaktivasi Resmi* (SC MAPS API).
* 🗺️ **Skalabilitas Nasional**: Mengelompokkan transaksi secara otomatis ke dalam **Area 1 Sumatra s.d Area 4 KTI**.

---

## 2. Tech Stack & Arsitektur Sistem

Aplikasi dibangun menggunakan prinsip **Clean Architecture (4-Layer)** yang memisahkan kode menjadi lapisan independen:

```mermaid
flowchart TD
    subgraph L1 [Layer 1: Presentation & Routing]
        UI[templates/index.html & static/js/main.js]
        WC[controllers/web_controller.py - Web Handler]
        AC[controllers/api_controller.py - REST API / OpenAPI]
        AUTH[controllers/auth_controller.py - Auth & Security]
    end

    subgraph L2 [Layer 2: Application Service Layer]
        RS[service/reconciliation.py - Core Reconciliation Engine]
        AS[service/analytics_service.py - Multi-Period Analytics]
        HS[service/history_service.py - History & Blob Storage Service]
        SC[service/scmaps_api_service.py - SC MAPS API Client]
    end

    subgraph L3 [Layer 3: Core Domain Layer]
        CONST[domain/constants.py - National Area Parser & Constants]
        SCHEMA[domain/master_schema.py - Schema Normalization]
        DMODELS[domain/models.py - Business Entities]
    end

    subgraph L4 [Layer 4: Infrastructure & Database Layer]
        DB[(PostgreSQL Supabase Cloud Instance)]
        MODELS[infrastructure/models.py - SQLAlchemy ORM]
        CACHE[infrastructure/cache.py - In-Memory Fast Cache]
        XLS_R[infrastructure/excel_reader.py - Calamine / OpenPyXL]
        XLS_W[infrastructure/excel_writer.py - Excel Layout Generator]
        ROLL_W[infrastructure/rolling_writer.py - 4-Table Sheet Builder]
        DOC_G[infrastructure/doc_generator.py - DocxTemplate Engine]
    end

    UI --> WC & AC & AUTH
    WC & AC & AUTH --> RS & AS & HS & SC
    RS & AS & HS & SC --> CONST & SCHEMA & DMODELS
    RS & AS & HS & SC --> MODELS & CACHE & XLS_R & XLS_W & ROLL_W & DOC_G
    MODELS --> DB
```

### Rincian Teknologi yang Digunakan:
* **Backend**: Python 3.9+ / Python 3.14, Flask, Flask-Login, Flask-WTF, Flask-Limiter, SQLAlchemy, Werkzeug.
* **Database Cloud**: PostgreSQL (Supabase Cloud) dengan penyimpanan dokumen biner (*Bytea BLOB*).
* **Pemrosesan Berkas**: Calamine Engine (pembacaan ultra cepat), OpenPyXL (styling & formula Excel), `docxtpl` & `python-docx` (template Word).
* **Frontend**: Vanilla JavaScript modular (SPA), Tailwind CSS, Chart.js, Google Font Inter & Outfit.
* **Pengujian & QA**: Pytest, Mocking Engine (18/18 Unit Test Passed).

---

## 3. Diagram Relasi Database (ERD)

Struktur tabel di database PostgreSQL dirancang secara relasional dan mendukung penyimpanan arsip berkas secara langsung di cloud database (*Cloud BLOB Storage*):

```mermaid
erDiagram
    USERS {
        int id PK "Primary Key (Auto-Increment)"
        string username "Unique Username"
        string password_hash "Hashed Password (Argon2)"
        string role "ADMIN / FINANCE / AM / AUDITOR"
        datetime created_at "Waktu Akun Dibuat"
    }

    MASTER_OLO {
        int id PK "Primary Key (Auto-Increment)"
        string name "Nama Resmi OLO (PT ...)"
        json aliases "Array Nama Pendek (e.g. ['AULIANET'])"
        string area "Area 1 Sumatra s.d Area 4 KTI"
        string kontrak "Nomor PKS / Amandemen Resmi"
        string account "Nomor Rekening Akun Tagihan"
        string status "VERIFIED / PENDING_REVIEW"
        datetime created_at "Timestamp Dibuat"
        datetime updated_at "Timestamp Terakhir Update"
    }

    HISTORY_REPORTS {
        int id PK "Primary Key (Auto-Increment)"
        string filename "Nama Berkas (Hasil_TIF4_...xlsx)"
        string period_label "Label Periode (e.g. 'Juni 2026')"
        string file_type "xlsx / zip / docx"
        int size_bytes "Ukuran File dalam Bytes"
        bytea file_blob "Biner Berkas Excel (.xlsx)"
        bytea docx_zip_blob "Biner Paket Dokumen BA (.zip)"
        json summary_data "Metadata Rincian Finansial per OLO"
        datetime created_at "Waktu Selesai Diproses"
    }

    PIHAK1_CONFIG {
        string nama_pejabat "Nama Pejabat Telkom Infra"
        string jabatan "Jabatan Pejabat (e.g. GM Commercial)"
        string unit "Unit Kerja (e.g. Regional Commercial)"
    }

    PIHAK2_CONFIG {
        string olo_name "Nama OLO Relasi"
        string nama_penanggung_jawab "Nama Direktur / PIC Mitra"
        string jabatan "Jabatan Penanggung Jawab"
        string alamat "Alamat Kantor Operasional Mitra"
    }

    MASTER_OLO ||--o{ PIHAK2_CONFIG : "memiliki profil PIC"
    MASTER_OLO ||--o{ HISTORY_REPORTS : "tercatat di summary_data"
```

---

## 4. Bedah Lengkap Fitur, Alur & Kegunaan

Berikut adalah dokumentasi visual per halaman aplikasi. Setiap bagian dilengkapi **screenshot antarmuka**, **kegunaan**, **alur kerja langkah-demi-langkah**, dan **penjelasan elemen-elemen di layar**:

---

### 4.1 Dashboard Analitik Nasional & Header Kontrol

![Dashboard Analitik Nasional](screenshots/01_dashboard.png)

#### 🎯 Kegunaan:
Memberikan ringkasan eksekutif secara real-time mengenai performa tagihan wholesale Telkom Infra di seluruh Indonesia.

#### 🔄 Alur Penggunaan:
1. Pengguna membuka halaman web utama.
2. Memilih **Area Nasional** pada dropdown filter (misal: *Semua Area*, *Area 4 Kalimantan*, dll).
3. Memilih **Periode** penagihan (misal: *Total Semua Bulan* atau *Juni 2026*).
4. Seluruh angka metrik dan grafik akan otomatis ter-update dalam hitungan milidetik tanpa me-reload halaman.

#### 🔍 Bedah Elemen pada Gambar:
* **Dropdown Area Nasional**: Memilih 1 dari 6 area (Area 1 Sumatra s.d Area 4 KTI).
* **Dropdown Periode**: Memilih bulan laporan atau melihat akumulasi multi-bulan.
* **Kartu Total Pendapatan Terverifikasi**: Menampilkan total rupiah riil siap tagih (e.g., `Rp 641.879.771`) beserta persentase kenaikan dari bulan lalu (+2.4%).
* **Kartu Total Sambungan Layanan (SID)**: Menampilkan jumlah sambungan aktif (`1.400 SID`) beserta rincian pasang baru (`+31 AO`).
* **Kartu Efisiensi Deduplikasi**: Menampilkan jumlah data kotor/ganda yang berhasil dibersihkan (`795 Log`) serta potensi kerugian salah tagih yang berhasil dicegah (`Rp 364.5 jt`).
* **Kartu Mutasi & Penyesuaian**: Menampilkan jumlah pergantian paket (`3 Upgrade`, `0 Downgrade`) dan deaktivasi.
* **Kartu Validitas Rekonsiliasi**: Persentase integritas data (`63.8%`) yang mengukur rasio data bersih terhadap total 2.195 log mentah.

---

### 4.2 Grafik Tren, Komparasi Area & Leaderboard OLO

![Grafik Tren Pendapatan dan Leaderboard OLO](screenshots/02_leaderboard_charts.png)

#### 🎯 Kegunaan:
Membandingkan performa bisnis antar-wilayah regional dan memantau kontribusi pendapatan dari masing-masing mitra OLO secara eksak.

#### 🔄 Alur Penggunaan:
1. Gulir ke bawah pada Dashboard.
2. Amati pergerakan kurva pendapatan bulanan pada **Grafik Tren Pertumbuhan**.
3. Lihat perbandingan volume SID aktif antar-wilayah pada **Grafik Komparasi Area Nasional**.
4. Gunakan kolom pencarian di atas **Tabel Leaderboard OLO** untuk mencari nama mitra tertentu (misal: `BAGUSNET` atau `AULIANET`).

#### 🔍 Bedah Elemen pada Gambar:
* **Grafik Tren Pertumbuhan Bulanan (Line Chart)**: Memperlihatkan kenaikan omset tagihan dari Januari hingga Juni 2026.
* **Grafik Komparasi Area Nasional (Horizontal Bar Chart)**: Memperlihatkan peringkat volume SID aktif di Area 1, Area 2, Area 3, dan Area 4.
* **Statistik Mutasi Layanan**: Diagram batang pergerakan Layanan Lama (*Existing*), Pasang Baru (*AO*), dan Upgrade.
* **Tabel Leaderboard OLO**: Peringkat mitra OLO terurut dari omset terbesar, dilengkapi badge wilayah nasional (e.g., `Area 4 Kalimantan`) dan nilai rupiah eksak dari formula Excel.

---

### 4.3 Modul Pengolahan Sheet & Upload Rekonsiliasi

![Pengolahan Sheet dan Upload Rekonsiliasi](screenshots/03_upload_reconciliation.png)

#### 🎯 Kegunaan:
Memproses berkas mentah tagihan (*Raw Data Excel/CSV*) menjadi berkas hasil rekonsiliasi terstandarisasi dan paket surat Berita Acara (BA) Word.

#### 🔄 Alur Penggunaan:
1. Klik menu navigasi **"Pengolahan Sheet"** di sidebar.
2. Drag & drop berkas Excel mentah ke kotak **"Upload File Excel Raw"**.
3. Pilih **Bulan** dan ketik **Tahun** rekonsiliasi.
4. *(Opsional)* Jika ada penyesuaian tarif/rapel, klik **"Data Rapel & Adjustment"** untuk mengunggah file template adjustment atau menambah baris manual.
5. Klik tombol biru besar **"Mulai Proses Rekonsiliasi & Generate BA"**.
6. Tunggu 3–8 detik hingga proses selesai dan tombol unduh file Excel & ZIP Word muncul otomatis.

#### 🔍 Bedah Elemen pada Gambar:
* **Kotak Drag & Drop**: Area pengunggahan berkas dengan validasi tipe file `.xlsx`, `.xls`, `.csv`.
* **Input Periode & Wilayah**: Pengaturan otomatis nama file output (e.g., `Hasil_TIF4_Juni_2026.xlsx`).
* **Accordion Data Rapel & Adjustment (Tabel C)**: Menu untuk memasukkan tagihan rapel atau penyesuaian tarif amandemen PKS.
* **Tombol Mulai Proses**: Menjalankan pipeline deduplikasi, pemisahan 4-tabel, dan kompilasi surat BA.

---

### 4.4 Template Berita Acara (BA) 3-Section Terpadu

![Template Berita Acara 3-Section](screenshots/04_template_ba.png)

#### 🎯 Kegunaan:
Mengatur seluruh informasi formal penandatanganan dokumen Berita Acara Rekonsiliasi sesuai tata naskah dinas resmi PT Telkom Infrastruktur Indonesia.

#### 🔄 Alur Penggunaan:
1. Klik menu **"Template BA"** di sidebar.
2. Isi **Section I (Data Projek)**: Judul pekerjaan, nomor surat, kota pelaksanaan, dan tanggal penandatanganan.
3. Isi **Section II (Pihak 1 - Telkom Infra)**: Nama pejabat berwenang (e.g. *General Manager Regional*) dan jabatannya.
4. Isi **Section III (Pihak 2 - Mitra OLO)**: Pilih nama mitra pada dropdown untuk otomatis mengisi nama direktur, alamat, nomor kontrak PKS, dan nomor akun bank.
5. Klik tombol hitam **"Simpan Semua Perubahan (3 Section)"** di pojok kanan atas.

#### 🔍 Bedah Elemen pada Gambar:
* **Section I (Data Projek)**: Input judul surat, nomor surat BA, tanggal dan kota tanda tangan.
* **Section II (Pihak 1 - Telkom Infra)**: Input pejabat internal Telkom Infra yang bertindak sebagai Pihak Pertama.
* **Section III (Pihak 2 - Mitra OLO)**: Input profil direktur dan legalitas Pihak Kedua mitra OLO.
* **Tombol Simpan Terpadu**: Menyimpan konfigurasi ke database cloud Supabase secara instan.

---

### 4.5 Master Direktori & Modal Kelola Data OLO

![Kelola Master Data OLO](screenshots/05_kelola_olo.png)
*(Tampilan Tabel Master 150 Mitra OLO)*

![Modal Edit OLO](screenshots/10_modal_edit_olo.png)
*(Tampilan Modal Form Edit Mitra OLO)*

#### 🎯 Kegunaan:
Pusat database seluruh mitra telekomunikasi nasional untuk memastikan konsistensi nomor kontrak PKS, nomor rekening, dan alias pencocokan nama.

#### 🔄 Alur Penggunaan:
1. Klik menu **"Kelola OLO"** di sidebar.
2. Ketik nama mitra di kotak pencarian untuk melihat data legalitasnya.
3. Klik tombol **"Edit"** pada baris mitra untuk membuka modal editor.
4. Perbarui nama direktur, alamat kantor, nomor amandemen PKS, atau tambahkan alias baru.
5. Klik **"Simpan Perubahan"**.

#### 🔍 Bedah Elemen pada Gambar:
* **Tabel Master OLO**: Menampilkan kolom Nama Mitra, Area Nasional, Nomor PKS, Nomor Rekening, dan Status Verifikasi (`VERIFIED`).
* **Badge Area & Status**: Penanda visual area operasional (Area 1 s.d Area 4).
* **Modal Edit Data**: Form interaktif untuk memperbarui data kontak PIC dan legalitas amandemen PKS.

---

### 4.6 Repositori Riwayat Laporan & Detail Rekapitulasi

![Riwayat Laporan dan Repositori Cloud](screenshots/06_history_laporan.png)
*(Tampilan Tabel Riwayat Laporan Bulanan)*

![Modal Detail Rekapitulasi Finansial](screenshots/11_modal_detail_rekap_history.png)
*(Tampilan Modal Detail Rincian Finansial per Sheet OLO)*

#### 🎯 Kegunaan:
Arsip permanen seluruh berkas hasil rekonsiliasi yang tersimpan di cloud database sehingga dapat diunduh ulang kapan saja tanpa memproses ulang dari awal.

#### 🔄 Alur Penggunaan:
1. Klik menu **"History Laporan"** di sidebar.
2. Lihat daftar laporan bulanan yang telah diproses (Januari s.d Juni 2026).
3. Klik tombol **"Detail"** untuk melihat rekapitulasi finansial per OLO.
4. Klik tombol **"Download Excel"** untuk mengunduh `.xlsx` atau **"Download BA (ZIP)"** untuk mengunduh seluruh surat Word `.docx`.

#### 🔍 Bedah Elemen pada Gambar:
* **Tabel History**: Memuat nama file, periode laporan, total pendapatan, jumlah SID, dan tanggal pemrosesan.
* **Tombol Aksi Cepat**: Tombol unduh file Excel dan arsip ZIP Word yang disimpan langsung dalam bentuk biner (*Bytea BLOB*) di database.
* **Modal Detail Rincian**: Menampilkan rincian Subtotal A (Existing), Subtotal B (AO), Subtotal C (Adjustment), dan Total Tagihan per OLO.

---

### 4.7 Panduan Teknis Interaktif & Format 4 Tabel

![Panduan Teknis Sistem](screenshots/07_panduan_sistem.png)
*(Tampilan Tab 1: Alur Kerja Rekonsiliasi)*

![Panduan Struktur 4 Tabel](screenshots/08_panduan_4_tabel.png)
*(Tampilan Tab 2: Struktur 4 Tabel Excel)*

![Panduan Berita Acara](screenshots/09_panduan_ba.png)
*(Tampilan Tab 3: Panduan Penyusunan Berita Acara)*

#### 🎯 Kegunaan:
Buku petunjuk interaktif (*Knowledge Base*) di dalam aplikasi untuk memandu pengguna baru mengenai logika rekonsiliasi, arti kolom, dan standar dokumen.

#### 🔍 Bedah Elemen pada Gambar:
* **Tab 1 (Alur Kerja)**: Menjelaskan 4 tahapan operasional dari penyiapan file raw hingga penandatanganan BA.
* **Tab 2 (Struktur 4 Tabel)**: Menjelaskan perbedaan fungsi Tabel A (Existing), Tabel B (Pasang Baru), Tabel C (Rapel/Adjustment), dan Sheet Churn.
* **Tab 3 (Panduan BA)**: Menjelaskan format nomor surat dinas dan pemetaan data Pihak 1 & Pihak 2 ke template Word.
* **Tab 4 (Format File)**: Standar format penamaan kolom Excel dan panduan penanganan error (*troubleshooting*).

---

### 4.8 Modal Pengaturan Sistem & Konfigurasi API

![Modal Pengaturan Sistem](screenshots/12_modal_pengaturan_sistem.png)

#### 🎯 Kegunaan:
Panel konfigurasi administrator untuk mengelola parameter sistem, koneksi database Supabase, dan kredensial API SC MAPS Telkom Infra.

#### 🔍 Bedah Elemen pada Gambar:
* **Status Database Cloud**: Indikator koneksi aktif ke PostgreSQL Supabase.
* **Konfigurasi API SC MAPS**: Input endpoint URL, Client ID, dan Secret Key untuk integrasi verifikasi status aktivasi/deaktivasi riil.
* **Status Cache In-Memory**: Indikator performa cache kilat untuk mempercepat respon dashboard.

---

## 5. Logika Bisnis & Core Engine Rekonsiliasi

### 5.1 Mesin Parser Kode Area Nasional Otomatis
Sistem mendeteksi wilayah operasional secara otomatis melalui **2-Digit Identitas Unik Order**:

```
Format JMS / Order ID : TIF + [YYYY] + [MM] + [Kode Area 2 Digit] + [No Tiket] + _ + [Nama OLO]
Contoh                 : TIF2026051124803_ARTAMEDIA ➔ Kode 11 ➔ Area 1 Sumatra

Format No. Internet   : [2 Digit Kode Area] + [10 Digit Nomor Pelanggan]
Contoh                 : 162218219618 ➔ Prefix 16 ➔ Area 4 Kalimantan
```

| Kode Area | Label Wilayah Resmi | Cakupan Geografis Regional |
|:---:|:---|:---|
| **`11`** | **Area 1 Sumatra** | Seluruh Pulau Sumatra |
| **`12` & `13`** | **Area 2 Jakarta Jabar Banten** | DKI Jakarta, Jawa Barat, Banten |
| **`14`** | **Area 3 Jateng DIY** | Jawa Tengah & D.I. Yogyakarta |
| **`15`** | **Area 3 Jatim Balnus** | Jawa Timur, Bali, Nusa Tenggara (NTB & NTT) |
| **`16`** | **Area 4 Kalimantan** | Seluruh Pulau Kalimantan |
| **`17`** | **Area 4 KTI** | Kawasan Timur Indonesia (Sulawesi, Maluku, Papua) |

---

### 5.2 Alur Deduplikasi Log Bersih
1. Sistem menormalisasi format string pada kolom `NO INTERNET` (menghapus karakter spasi dan desimal `.0`).
2. Data diurutkan berdasarkan **`TANGGAL PS` paling baru** di urutan teratas.
3. Dijalankan fungsi `drop_duplicates(subset=['NO_INTERNET'], keep='first')` sehingga data sampah duplikat dibuang dan hanya status aktivasi mutakhir yang dihitung.

---

### 5.3 Aturan Pembagian 4 Tabel Excel

```mermaid
graph TD
    RAW[📥 Data Mentah Bulan Berjalan]
    MST[📂 Data Master Bulan Lalu]
    
    RAW & MST --> COMP{Pemeriksaan Status SID & Internet ID}
    
    COMP -->|Ada di Bulan Lalu & Ada di Bulan Ini| TBL_A["🔵 TABEL A: Layanan Existing<br/>• Tagihan OTC = Rp 0<br/>• Tagihan MRC flat penuh<br/>• Deteksi Upgrade / Downgrade"]
    COMP -->|Baru Muncul di Bulan Ini| TBL_B["🟢 TABEL B: Pasang Baru (AO)<br/>• Tagihan OTC ditagihkan penuh<br/>• Tagihan MRC dihitung prorata Tgl PS"]
    COMP -->|Diinput di Form / File Adjustment| TBL_C["🟠 TABEL C: Rapel & Adjustment<br/>• Penyesuaian tarif amandemen PKS<br/>• Kompensasi SLA / Komitmen khusus"]
    COMP -->|Hilang di Bulan Ini & API Deactivated| CHURN["🔴 SHEET PELANGGAN CABUT (CHURN)<br/>• Resmi diputus dari tagihan<br/>• Jejak audit transparan"]
    COMP -->|Hilang di Bulan Ini tapi API Aktif| PROT["🛡️ PROTEKSI REVENUE (Tabel A)<br/>• Tetap ditagih MRC dengan label 'Indikasi Hilang'"]
```

1. **Tabel A (Layanan Existing)**: Pelanggan lama yang aktif. `TAGIHAN_OTC` = `0.0`. `RECURRING_RAPEL` = Flat penuh 1 bulan.
2. **Tabel B (Pasang Baru AO)**: Pelanggan yang baru dipasang di bulan berjalan. `TAGIHAN_OTC` = Ditagihkan penuh. `RECURRING_RAPEL` = Prorata hari aktif.
3. **Tabel C (Rapel / Adjustment)**: Menampung penyesuaian khusus (misal selisih tarif Amandemen I PKS yang berlaku surut, sewa tiang, diskon kompensasi SLA).
4. **Sheet Pelanggan Cabut (Churn)**: Daftar pelanggan yang resmi diputus (terkonfirmasi via SC MAPS API) agar tidak ditagihkan namun tetap ada riwayat auditnya.
5. **Sheet SUMMARY TIF**: Lembar rekapitulasi seluruh OLO dengan formula matematika otomatis (`SUM Subtotal A`, `Subtotal B`, `Subtotal C`, dan `Total Tagihan`).

---

## 6. Fitur yang Belum Terealisasi & Roadmap Pengembangan

Berikut adalah fitur-fitur bernilai tinggi yang siap dikembangkan pada fase berikutnya:

### 6.1 📄 Otomatisasi Perhitungan Selisih Tarif Amandemen I PKS
* **Latar Belakang**:
  Di folder [`prd/adjustmen/`](adjustmen/), terdapat 11 berkas PDF bertandatangan resmi **Amandemen I PKS** per OLO yang menyepakati tarif baru Bitstream 2.0 berlaku surut.
* **Kebutuhan Fitur**:
  * Membangun kalkulator otomatis (*Auto-Delta Calculator*) yang membandingkan tarif kontrak lama di Excel mentah terhadap tabel tarif baru Amandemen I PKS.
  * Jika ada selisih tarif, sistem otomatis menginjeksi baris selisih tersebut ke **Tabel C (Adjustment)** tanpa perlu tim Finance menghitung manual.

---

### 6.2 🗺️ Peta Interaktif Sebaran Pelanggan Nasional (*Interactive Geo-Heatmap*)
* **Kebutuhan Fitur**:
  * Menampilkan visualisasi peta Indonesia interaktif (Leaflet.js) pada Dashboard.
  * Memetakan titik koordinat ODP (`LATITUDE` & `LONGITUDE`) dan kepadatan pelanggan per provinsi/kota secara visual.

---

### 6.3 ⚡ Penarikan Data Otomatis Terjadwal (*Scheduled Ingestion*)
* **Kebutuhan Fitur**:
  * Menghubungkan aplikasi langsung ke server FTP hulu atau webhook SC MAPS.
  * Sistem otomatis memproses data awal setiap tanggal 1 awal bulan tanpa perlu upload manual.

---

### 6.4 👥 Manajemen Hak Akses Pengguna Berjenjang (*Enterprise RBAC*)
* **Kebutuhan Fitur**:
  * Menambahkan kontrol peran pengguna: **Admin**, **Finance**, **Account Manager**, dan **Auditor**.

---

## 7. Kesimpulan & Penutup
Dokumen PRD & Panduan Sistem ini dirancang agar seluruh tim (Developer, Commercial, Finance, dan Manajemen) memiliki pemahaman yang selaras mengenai fungsi, alur, logika perhitungan, dan masa depan pengembangan platform **Telkom InfraNexia**.
