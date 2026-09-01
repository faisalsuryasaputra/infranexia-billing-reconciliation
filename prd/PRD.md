# Product Requirement Document (PRD)
## Telkom InfraNexia: Platform Rekonsiliasi Penagihan & Otomatisasi Berita Acara Nasional

---

| Metadata Dokumen | Informasi |
|:---|:---|
| **Nama Produk** | **Telkom InfraNexia (TIF National Billing & BA Automation Engine)** |
| **Versi Produk** | **Release v2.1.0 (National Scale Edition)** |
| **Entitas Bisnis** | **PT Telkom Infrastruktur Indonesia (TIF)** |
| **Domain Operasional** | Wholesale Bitstream / VULA Access Provider |
| **Cakupan Wilayah** | Seluruh Indonesia (Area 1 Sumatra s.d Area 4 KTI) |
| **Status Dokumen** | **FINAL & APPROVED** |

---

## 📑 Daftar Isi
1. [Latar Belakang & Tujuan Produk](#1-latar-belakang--tujuan-produk)
2. [Tech Stack & Arsitektur Sistem](#2-tech-stack--arsitektur-sistem)
3. [Diagram Relasi Database (ERD & Data Schema)](#3-diagram-relasi-database-erd--data-schema)
4. [Dokumentasi Lengkap Fitur & Antarmuka (Beserta Screenshot)](#4-dokumentasi-lengkap-fitur--antarmuka)
5. [Logika Bisnis & Core Engine Rekonsiliasi](#5-logika-bisnis--core-engine-rekonsiliasi)
6. [Fitur yang Belum Terealisasi & Roadmap Pengembangan](#6-fitur-yang-belum-terealisasi--roadmap-pengembangan)

---

## 1. Latar Belakang & Tujuan Produk

### 1.1 Latar Belakang Bisnis
PT Telkom Infrastruktur Indonesia (TIF) bertindak sebagai penyedia infrastruktur jaringan akses pasif dan aktif (*Wholesale Bitstream / VULA*) untuk ratusan mitra operator telekomunikasi (*Other Licensed Operator / OLO*) di seluruh Indonesia.

Setiap bulan, tim Commercial & Billing menghadapi tantangan operasional:
1. **Volume Data Masif & Duplikasi Log**: Data tagihan mentah (*raw billing data*) berisi puluhan ribu baris transaksi dari berbagai sistem hulu dengan duplikasi log status aktivasi yang tinggi.
2. **Resiko Kebocoran Pendapatan (*Revenue Leakage*)**: Rentannya salah hitung antara pelanggan lama (*Existing*), pasang baru (*AO*), pelanggan ganti paket (*Upgrade/Downgrade*), dan pelanggan yang hilang sementara di invoice.
3. **Proses Manual yang Memakan Waktu**: Pembuatan dokumen Berita Acara (BA) Rekonsiliasi Word (`.docx`) dan rekapitulasi Excel (`.xlsx`) satu per satu untuk 40+ OLO memakan waktu 3–5 hari kerja per siklus billing.

### 1.2 Tujuan Produk
Telkom InfraNexia hadir untuk:
* **Mengotomatisasi 100%** alur rekonsiliasi data penagihan dari berkas mentah menjadi file Excel 4-Tabel terstandar dan dokumen BA Word siap tanda tangan dalam hitungan detik (< 10 detik).
* **Melindungi Pendapatan Perusahaan**: Menggunakan *Two-Tier Validation Engine* untuk membedakan antara *Indikasi Hilang* sementara dengan *Deaktivasi Resmi*.
* **Memberikan Visibilitas Eksekutif**: Menyajikan dashboard analitik real-time berskala nasional (Area 1 s.d Area 4) untuk memantau performa OLO dan tren pertumbuhan pendapatan.

---

## 2. Tech Stack & Arsitektur Sistem

Sistem dibangun dengan prinsip **Clean Architecture (4-Layer)** yang memisahkan tanggung jawab kode (*Separation of Concerns*) sehingga sangat mudah dipelihara (*maintainable*), diuji (*testable*), dan dikembangkan (*scalable*).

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
        HS[service/history_service.py - History & Blob Repository]
        SC[service/scmaps_api_service.py - SC MAPS Integration]
    end

    subgraph L3 [Layer 3: Core Domain Layer]
        CONST[domain/constants.py - National Area Map & OLO Master]
        SCHEMA[domain/master_schema.py - Schema Normalization]
        DMODELS[domain/models.py - Domain Entities]
    end

    subgraph L4 [Layer 4: Infrastructure & Database Layer]
        DB[(PostgreSQL Supabase Cloud / SQLite Local)]
        MODELS[infrastructure/models.py - SQLAlchemy ORM]
        CACHE[infrastructure/cache.py - Ultra-Fast In-Memory Cache]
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

### 2.1 Spesifikasi Teknologi:
* **Backend Framework**: Python 3.9+ / 3.14, Flask Web Framework.
* **Keamanan & Sesi**: Flask-Login, Flask-WTF (CSRF Protection), Flask-Limiter (Rate Limiting), Werkzeug Security (Argon2 / PBKDF2 Password Hashing).
* **Database & ORM**: PostgreSQL (Supabase Cloud Instance) via SQLAlchemy ORM & Flask-Migrate.
* **Mesin Pemrosesan Excel & Dokumen**: Calamine Engine (ultra-fast raw reading), OpenPyXL (layouting, styling, border, & dynamic formulas), `python-docx` & `docxtpl` (Word Jinja templating).
* **Frontend UI**: Vanilla JavaScript (Modular SPA Architecture), Tailwind CSS (Design Tokens & Glassmorphism), Chart.js (Data Visualizations), Material Symbols & FontAwesome.
* **Container & Deployment**: Docker, Docker Compose, Gunicorn WSGI Server.

---

## 3. Diagram Relasi Database (ERD & Data Schema)

Database menggunakan struktur relasional PostgreSQL dengan dukungan penyimpanan dokumen biner (*Cloud BLOB Storage*) langsung di dalam tabel database untuk menjamin portabilitas tanpa ketergantungan pada sistem berkas lokal.

```mermaid
erDiagram
    USERS {
        int id PK "Primary Key (Auto-Increment)"
        string username "Unique Username"
        string password_hash "Hashed Password (Argon2)"
        string role "ADMIN / FINANCE / AM / AUDITOR"
        datetime created_at "Timestamp Registrasi"
    }

    MASTER_OLO {
        int id PK "Primary Key (Auto-Increment)"
        string name "Nama Resmi OLO (PT ...)"
        json aliases "Array Nama Pendek (e.g. ['BAGUSNET'])"
        string area "Area 1 Sumatra s.d Area 4 KTI"
        string kontrak "Nomor PKS / Amandemen Resmi"
        string account "Nomor Rekening Akun Tagihan"
        string status "VERIFIED / PENDING_REVIEW"
        datetime created_at "Timestamp Dibuat"
        datetime updated_at "Timestamp Terakhir Update"
    }

    HISTORY_REPORTS {
        int id PK "Primary Key (Auto-Increment)"
        string filename "Nama Berkas Output (Hasil_TIF4_...xlsx)"
        string period_label "Label Periode (e.g. 'Juni 2026')"
        string file_type "xlsx / zip / docx"
        int size_bytes "Ukuran Berkas dalam Bytes"
        bytea file_blob "Biner Berkas Excel (.xlsx)"
        bytea docx_zip_blob "Biner Paket Dokumen BA (.zip)"
        json summary_data "Metadata Rekapitulasi per OLO"
        datetime created_at "Waktu Selesai Proses"
    }

    PIHAK1_CONFIG {
        string nama_pejabat "Nama Pejabat Telkom Infra"
        string jabatan "Jabatan Resmi (e.g. GM Commercial)"
        string unit "Unit Kerja (e.g. Regional Commercial Area 4)"
    }

    PIHAK2_CONFIG {
        string olo_name "Nama OLO Relasi (FK logic)"
        string nama_penanggung_jawab "Nama Direktur / PIC Mitra"
        string jabatan "Jabatan Penanggung Jawab"
        string alamat "Alamat Kantor Operasional Mitra"
    }

    MASTER_OLO ||--o{ PIHAK2_CONFIG : "memiliki profil PIC"
    MASTER_OLO ||--o{ HISTORY_REPORTS : "tercatat di summary_data"
```

### 3.1 Penjelasan Entitas Database:
1. **`users`**: Menyimpan kredensial pengguna yang terautentikasi dengan hak akses berbasis peran (*Role-Based Access Control*).
2. **`master_olos`**: Master direktori 150+ mitra OLO seluruh Indonesia dengan pemetaan Area Nasional, nomor kontrak PKS, nomor rekening, dan alias pencocokan (*fuzzy aliases*).
3. **`history_reports`**: Arsip seluruh laporan bulanan yang telah diproses. Kolom `file_blob` dan `docx_zip_blob` menyimpan file Excel dan arsip ZIP Word secara langsung di PostgreSQL sehingga berkas tidak akan hilang saat server di-restart atau di-deploy ulang.
4. **`summary_data` (JSON Column)**: Menyimpan rincian finansial presisi per-OLO:
   * `subtotal_a`: Total tagihan Pelanggan Lama (*Existing*).
   * `subtotal_b`: Total tagihan Pasang Baru (*Activation Order*).
   * `subtotal_c`: Total tagihan Penyesuaian (*Adjustment / Rapel*).
   * `total_tagihan`: Akumulasi tagihan riil ($A + B + C$).
   * `record_existing`, `record_ao`, `upgrade`, `downgrade`, `deactivate_asli`.

---

## 4. Dokumentasi Lengkap Fitur & Antarmuka

Berikut adalah 7 modul antarmuka utama platform Telkom InfraNexia beserta screenshot riil sistem:

---

### 4.1 Modul 1: Dashboard Analitik Nasional & KPI Real-Time
Dashboard eksekutif untuk memonitor kesehatan operasional dan keuangan seluruh Indonesia secara langsung.

![Dashboard Analitik Nasional](screenshots/01_dashboard.png)

* **Fitur Utama**:
  * **Filter Area Nasional**: Memfilter seluruh data per *Semua Area*, *Area 1 Sumatra*, *Area 2 Jakarta Jabar Banten*, *Area 3 Jateng DIY*, *Area 3 Jatim Balnus*, *Area 4 Kalimantan*, atau *Area 4 KTI*.
  * **Filter Periode Multi-Bulan**: Menampilkan ringkasan periode bulan berjalan atau akumulasi total semua bulan (*Rolling Trends*).
  * **4 Kartu Metrik Utama**:
    1. *Total Pendapatan Terverifikasi*: Total rupiah riil siap tagih beserta persentase pertumbuhan MoM.
    2. *Total Sambungan Layanan (SID)*: Akumulasi pelanggan aktif beserta jumlah pasang baru (+AO).
    3. *Efisiensi Deduplikasi*: Jumlah data sampah duplikat yang dibersihkan dan estimasi potensi kerugian yang dicegah.
    4. *Mutasi & Penyesuaian*: Jumlah pergantian paket (Upgrade, Downgrade) dan Deaktivasi.
  * **Kartu Validitas Rekonsiliasi**: Panel persentase integritas data ($63.8\%$) yang membandingkan total data kotor hulu dengan data bersih yang lolos verifikasi.

---

### 4.2 Modul 2: Leaderboard OLO & Grafik Distribusi Wilayah
Visualisasi perbandingan performa antar-mitra OLO dan sebaran pendapatan per wilayah regional.

![Leaderboard OLO dan Komparasi Wilayah](screenshots/02_leaderboard_charts.png)

* **Fitur Utama**:
  * **Grafik Tren Pertumbuhan Bulanan**: Line chart historis tagihan dari bulan Januari hingga periode berjalan.
  * **Grafik Komparasi Area Nasional**: Horizontal bar chart yang membandingkan kontribusi jumlah SID aktif antara Area 1 s.d Area 4.
  * **Statistik Mutasi Bulanan**: Visualisasi pergerakan Pelanggan Existing, Penambahan Baru (AO), Upgrade, dan Downgrade.
  * **Tabel Leaderboard OLO**: Peringkat kontribusi pendapatan per-OLO dengan tagihan eksak dari formula Excel, badge area spesifik, dan fitur pencarian instan (*live search*).

---

### 4.3 Modul 3: Upload & Ingestion Rekonsiliasi Otomatis
Panel pemrosesan berkas tagihan mentah (*raw data Excel*) menjadi hasil olah terstandar.

![Pengolahan Sheet dan Upload Rekonsiliasi](screenshots/03_upload_reconciliation.png)

* **Fitur Utama**:
  * **Drag-and-Drop Ingestion Area**: Pengunggahan berkas Excel mentah dengan validasi otomatis *magic bytes*.
  * **Smart Selector Periode & Wilayah**: Otomatisasi penamaan file output berdasarkan bulan tagihan.
  * **Section Data Rapel & Adjustment (Tabel C)**: Accordion interaktif untuk mengunggah file template adjustment atau mengetikkan penyesuaian tarif rapel manual langsung di antarmuka.
  * **Tombol Proses Instan**: Menjalankan *Rule Engine 4-Table* dalam waktu rata-rata 3–8 detik.

---

### 4.4 Modul 4: Konfigurasi 3-Section Template Berita Acara (BA)
Pengaturan parameter formal surat Berita Acara Rekonsiliasi sesuai tata naskah dinas PT Telkom Infrastruktur Indonesia.

![Template Berita Acara 3-Section](screenshots/04_template_ba.png)

* **Fitur Utama**:
  * **Section I (Data Projek)**: Pengaturan judul proyek, nomor surat BA, kota pelaksanaan, dan tanggal penandatanganan.
  * **Section II (Pihak 1 - Telkom Infra)**: Data pejabat berwenang penandatangan (General Manager / Commercial Manager).
  * **Section III (Pihak 2 - Mitra OLO)**: Dropdown pemilihan mitra OLO yang otomatis mengisi nama direktur, jabatan, alamat kantor, nomor kontrak PKS, dan nomor akun.
  * **Tombol Simpan Terpadu**: Menyimpan seluruh konfigurasi 3-section sekaligus ke database Supabase dalam satu klik.

---

### 4.5 Modul 5: Manajemen Master Data OLO (Kelola OLO)
Direktori terpusat untuk memelihara profil dan verifikasi mitra telekomunikasi di seluruh Indonesia.

![Kelola Master Data OLO](screenshots/05_kelola_olo.png)

* **Fitur Utama**:
  * **Tabel Master 150 OLO**: Menampilkan nama mitra, area penugasan, nomor PKS amandemen, nomor akun, dan status verifikasi (`VERIFIED`).
  * **Modal Edit Data Mitra**: Form untuk memperbarui data kontak PIC, alamat amandemen, atau mengubah alias pencocokan.
  * **Auto-Discovery Engine**: Jika ada nama mitra baru di berkas upload, sistem otomatis mendaftarkannya dan menentukan area nasionalnya secara cerdas.

---

### 4.6 Modul 6: Repositori Riwayat Laporan & Cloud Storage
Pusat arsip berkas rekonsiliasi yang tersimpan permanen di cloud database.

![Riwayat Laporan dan Repositori Cloud](screenshots/06_history_laporan.png)

* **Fitur Utama**:
  * **Daftar Arsip Lengkap**: Riwayat laporan per periode bulan (Januari 2026 s.d Juni 2026) lengkap dengan ukuran file dan ringkasan total tagihan.
  * **Aksi Download Mandiri**: Tombol unduh ulang berkas Excel (`.xlsx`) dan paket dokumen Word (`.zip`) kapan saja tanpa perlu mengolah ulang dari awal.
  * **Modal Detail Rekapitulasi**: Pop-up ringkas untuk menginspeksi rincian tagihan per sheet OLO dari laporan masa lalu.

---

### 4.7 Modul 7: Panduan Interaktif & Pusat Bantuan Sistem
Dokumentasi teknis terintegrasi langsung di dalam aplikasi untuk mempermudah adaptasi staf baru.

![Panduan Sistem dan Bantuan](screenshots/07_panduan_sistem.png)

* **Fitur Utama**:
  * **Tab 1 - Alur Kerja Rekonsiliasi**: Langkah demi langkah proses rekonsiliasi bulanan.
  * **Tab 2 - Struktur 4 Tabel Excel**: Penjelasan fungsi Tabel A (Existing), Tabel B (Pasang Baru), Tabel C (Adjustment), dan Sheet Churn.
  * **Tab 3 - Panduan Berita Acara (BA)**: Tata cara pembuatan dan penyusunan dokumen BA Word resmi.
  * **Tab 4 - Format File & Template**: Spesifikasi format nama kolom dan petunjuk troubleshooting jika terjadi anomali data.

---

## 5. Logika Bisnis & Core Engine Rekonsiliasi

### 5.1 Mesin Parser Kode Area Nasional Otomatis
Penentuan wilayah penagihan tidak lagi menggunakan pencocokan manual nama OLO, melainkan di-ekstrak langsung dari **identitas unik order**:

```
Format JMS / Order ID : TIF + [YYYY] + [MM] + [Kode Area 2 Digit] + [No ID Tiket] + _ + [Nama OLO]
Contoh                 : TIF2026051124803_ARTAMEDIA ➔ Kode 11 ➔ Area 1 Sumatra

Format No. Internet   : [2 Digit Kode Area] + [10 Digit Nomor Pelanggan]
Contoh                 : 162218219618 ➔ Prefix 16 ➔ Area 4 Kalimantan
```

| Kode 2-Digit | Label Resmi Wilayah | Cakupan Regional Geografis |
|:---:|:---|:---|
| **`11`** | **Area 1 Sumatra** | Seluruh Pulau Sumatra (Aceh, Sumut, Sumbar, Riau, Sumsel, Jambi, Lampung) |
| **`12` & `13`** | **Area 2 Jakarta Jabar Banten** | DKI Jakarta, Jawa Barat, Banten (Regional 2A & 2B) |
| **`14`** | **Area 3 Jateng DIY** | Jawa Tengah & Daerah Istimewa Yogyakarta |
| **`15`** | **Area 3 Jatim Balnus** | Jawa Timur, Bali, Nusa Tenggara Barat (NTB), Nusa Tenggara Timur (NTT) |
| **`16`** | **Area 4 Kalimantan** | Seluruh Pulau Kalimantan (Kalsel, Kalteng, Kaltim, Kalbar, Kaltara) |
| **`17`** | **Area 4 KTI** | Kawasan Timur Indonesia (Sulawesi, Maluku, Papua) |

---

### 5.2 Algoritma Deduplikasi Cerdas (*Deduplication Pipeline*)
Di berkas mentah, 1 nomor internet sering memiliki 2–3 baris log aktivasi pada tanggal berbeda:
1. Sistem menormalisasi kolom `NO INTERNET` (menghapus spasi, desimal `.0`, dan format string).
2. Sistem memilah data per mitra OLO dan mengurutkan baris data berdasarkan **`TANGGAL PS` paling baru** di urutan teratas (`sort_values(ascending=False)`).
3. Sistem mengeksekusi `drop_duplicates(subset=['_no_int_norm'], keep='first')`, sehingga hanya menyimpan status mutakhir dan membuang log usang agar tidak terjadi tagihan ganda (*double billing*).

---

### 5.3 Rule Engine Pembagian 4 Tabel Excel
Hasil pemrosesan dikelompokkan ke dalam lembar kerja per-OLO dengan struktur baku:

```mermaid
graph TD
    RAW[📥 Data Mentah Bulan Berjalan]
    MST[📂 Data Master Bulan Sebelumnya]
    
    RAW & MST --> COMP{Pemeriksaan Status SID & Internet ID}
    
    COMP -->|Ada di Bulan Lalu & Ada di Bulan Ini| TBL_A["🔵 TABEL A: Layanan Existing<br/>• Tagihan OTC di-nolkan<br/>• Recurring flat penuh<br/>• Deteksi Upgrade / Downgrade"]
    COMP -->|Baru Muncul di Bulan Ini| TBL_B["🟢 TABEL B: Penambahan Baru (AO)<br/>• Tagihan OTC ditagihkan penuh<br/>• Tagihan MRC prorata sesuai Tgl PS"]
    COMP -->|Diinput di Form / File Adjustment| TBL_C["🟠 TABEL C: Rapel & Adjustment<br/>• Penyesuaian tarif amandemen surut<br/>• Kompensasi SLA / Komitmen khusus"]
    COMP -->|Hilang di Bulan Ini & API Deactivated| CHURN["🔴 SHEET PELANGGAN CABUT (CHURN)<br/>• Resmi diputus dari penagihan<br/>• Dicatat di jejak audit audit trail"]
    COMP -->|Hilang di Bulan Ini tapi API Aktif| PROT["🛡️ PROTEKSI REVENUE (Tabel A)<br/>• Tetap ditagih MRC dengan label 'Indikasi Hilang'"]
```

1. **Tabel A (Layanan Existing)**:
   * Pelanggan yang aktif sejak bulan-bulan sebelumnya.
   * `TAGIHAN_OTC` = `0.0` (biaya aktivasi hanya ditagih di bulan awal).
   * `RECURRING_RAPEL` = Flat penuh 1 bulan.
   * Label status otomatis: `Tetap`, `Update (Upgrade Bandwidth)`, `Update (Downgrade Bandwidth)`, `OTC Diabaikan`.
2. **Tabel B (Penambahan Baru / Pasang Baru AO)**:
   * Pelanggan yang baru dipasang pada bulan berjalan.
   * `TAGIHAN_OTC` = Ditagihkan sesuai tarif kontrak.
   * `RECURRING_RAPEL` = Ditagihkan prorata sesuai tanggal aktivasi fisik (`TANGGAL PS`).
3. **Tabel C (Rapel & Adjustment)**:
   * Menampung seluruh penyesuaian khusus (misal selisih tarif Amandemen I PKS yang berlaku surut, tagihan sewa tiang/port rapel, diskon kompensasi SLA).
4. **Sheet Pelanggan Cabut (Churn)**:
   * Memuat daftar pelanggan yang resmi dinonaktifkan (diverifikasi lewat tiket order SC MAPS API atau memenuhi kriteria *Rule D* hilang 2 bulan berturut-turut) agar tidak lagi ditagihkan namun tetap memiliki jejak audit transparan.
5. **Sheet SUMMARY TIF & Sheet CATATAN**:
   * Rekapitulasi agregat seluruh OLO dengan formula matematis otomatis (`SUM Subtotal A`, `Subtotal B`, `Subtotal C`, dan `Total Tagihan`).

---

## 6. Fitur yang Belum Terealisasi & Roadmap Pengembangan

Berikut adalah modul bernilai tinggi (*High-Impact Features*) yang direncanakan untuk tahap pengembangan berikutnya:

### 6.1 📄 Otomatisasi Perhitungan Selisih Tarif Amandemen I PKS
* **Latar Belakang**:
  Di dalam folder [`prd/adjustmen/`](adjustmen/), terdapat 11 dokumen PDF bertandatangan resmi **Amandemen I PKS** per OLO (Aulianet, Bagusnet, Comtelindo, Cybernet, Jeffnet, Khamsanet, Lintasmaya, Nexplus, Teennet, TigaPilar, Uwais) yang menyepakati tarif baru Bitstream 2.0 berlaku surut.
* **Kebutuhan Fitur**:
  * Membuat modul *Auto-Delta Calculator* yang membaca tabel tarif Amandemen I PKS dari database.
  * Saat rekonsiliasi berjalan, sistem membandingkan tarif lama di Excel mentah vs tarif baru di Amandemen PKS.
  * Jika ada selisih, sistem memberikan rekomendasi otomatis untuk memasukkan baris delta ke **Tabel C (Adjustment)** tanpa perlu perhitungan manual oleh tim finance.

---

### 6.2 🗺️ Peta Interaktif Sebaran Nasional (*Interactive Geo-Heatmap*)
* **Kebutuhan Fitur**:
  * Menambahkan visualisasi peta pulau Indonesia berbasis Leaflet.js / GeoJSON pada Dashboard utama.
  * Menampilkan titik koordinat ODP/Pelanggan (`LATITUDE` & `LONGITUDE`) dan intensitas kepadatan SID per provinsi/kota.
  * Klik pada wilayah pulau untuk memfilter langsung ringkasan pendapatan di wilayah tersebut.

---

### 6.3 ⚡ Otomatisasi Ingestion Terjadwal (*Scheduled Ingestion & SC MAPS Webhook*)
* **Kebutuhan Fitur**:
  * Menghubungkan sistem langsung ke repositori FTP hulu atau webhook SC MAPS Telkom Infra.
  * Sistem otomatis menarik data setiap tanggal 1 awal bulan dan memproses rekonsiliasi awal (*pre-reconciliation*) secara otomatis sebelum ditinjau oleh staf commercial.

---

### 6.4 👥 Tata Kelola Hak Akses Berjenjang (*Enterprise RBAC*)
* **Kebutuhan Fitur**:
  * Menyempurnakan modul login dengan 4 level akses:
    1. **Super Admin**: Akses penuh konfigurasi sistem, database, dan master data.
    2. **Finance / Commercial Officer**: Hak akses memproses upload Excel, mengedit form BA, dan mengatur tabel adjustment.
    3. **Account Manager (AM)**: Hak akses melihat performa dan mengunduh laporan OLO binaannya.
    4. **Auditor / Management**: Hak akses *Read-Only* untuk pemantauan kepatuhan dan pencetakan ringkasan eksekutif.

---

## 7. Penutup
Dokumen PRD ini menjadi acuan resmi pengembangan, audit teknis, dan operasional platform **Telkom InfraNexia**. Seluruh implementasi kode sumber telah disesuaikan secara ketat mengikuti spesifikasi di atas untuk menjamin akurasi finansial, keamanan data, dan keunggulan operasional PT Telkom Infrastruktur Indonesia.
