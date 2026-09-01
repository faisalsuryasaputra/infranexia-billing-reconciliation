# 🗄️ Spesifikasi Skema Database & Relasi Antar Tabel (ERD)
## Telkom InfraNexia: Platform Rekonsiliasi Penagihan & Otomatisasi Berita Acara Nasional

---

| Dokumen Teknis | Informasi Skema |
|:---|:---|
| **Sistem Basis Data** | **PostgreSQL (Supabase Cloud Instance) / SQLAlchemy ORM** |
| **Penyimpanan Berkas** | **Cloud Binary BLOB (`bytea`) + JSON Relational Data** |
| **Versi Skema** | **v2.1.0 (National Scale Multi-Area Database)** |
| **Status Dokumen** | **FINAL & LENGKAP** |

---

## 📑 Daftar Isi
1. [Diagram Relasi Antar Tabel (Entity Relationship Diagram - ERD)](#1-diagram-relasi-antar-tabel-erd)
2. [Kamus Data & Spesifikasi Setiap Tabel (Data Dictionary)](#2-kamus-data--spesifikasi-setiap-tabel)
   * [2.1 Tabel `users` (Manajemen Pengguna & Autentikasi)](#21-tabel-users)
   * [2.2 Tabel `master_olos` (Direktori Master Mitra OLO Nasional)](#22-tabel-master_olos)
   * [2.3 Tabel `history_reports` (Arsip Laporan & Cloud BLOB Storage)](#23-tabel-history_reports)
   * [2.4 Entitas `pihak1_config` (Pejabat Resmi Telkom Infra)](#24-entitas-pihak1_config)
   * [2.5 Entitas `pihak2_config` (Kontak & Legalitas Mitra OLO)](#25-entitas-pihak2_config)
   * [2.6 Skema Relasi 4-Tabel Data Transaksi Excel (A, B, C, Churn)](#26-skema-relasi-4-tabel-data-transaksi-excel)
3. [Penjelasan Kardinalitas & Hubungan Antar Tabel](#3-penjelasan-kardinalitas--hubungan-antar-tabel)
4. [Diagram Aliran Data Transaksi (Data Flow Architecture)](#4-diagram-aliran-data-transaksi)
5. [Skrip DDL SQL (PostgreSQL Production Schema)](#5-skrip-ddl-sql-postgresql-production-schema)

---

## 1. Diagram Relasi Antar Tabel (ERD)

Berikut adalah diagram visual relasi basis data (**Entity Relationship Diagram**) resolusi tinggi dan arsitektur penyimpanan cloud:

![Diagram Relasi Antar Tabel ERD](screenshots/erd_database_diagram.png)

> 💡 **Visualizer Interaktif & Animasi**: Anda juga dapat membuka file [**`erd_visualizer.html`**](erd_visualizer.html) di browser untuk melihat diagram interaktif dengan efek glow, animasi kartu 3D, dan status koneksi live!

---

### 📊 Diagram Interaktif Mermaid (Code View)

Berikut adalah struktur kode relasi Mermaid:

```mermaid
erDiagram
    USERS ||--o{ HISTORY_REPORTS : "memproses & mengunggah"
    
    USERS {
        int id PK "Primary Key (Auto-Increment)"
        string username UQ "Nama Pengguna Unik"
        string password_hash "Hashed Password (Argon2/PBKDF2)"
        string role "ADMIN / FINANCE / AM / AUDITOR"
        datetime created_at "Timestamp Pembuatan Akun"
    }

    MASTER_OLO ||--o{ PIHAK2_CONFIG : "memiliki konfigurasi PIC (1:N)"
    MASTER_OLO ||--o{ HISTORY_SUMMARY_OLO : "tercatat dalam rekap bulanan (1:N)"
    MASTER_OLO ||--o{ TABEL_TRANSAKSI_EXCEL : "memiliki sheet data pelanggan (1:N)"

    MASTER_OLO {
        int id PK "Primary Key (Auto-Increment)"
        string name UQ "Nama Resmi OLO (e.g. PT Aulia Sentral Multidata)"
        json aliases "Array Nama Pendek (e.g. ['AULIANET'])"
        string area "Area 1 Sumatra s.d Area 4 KTI"
        string kontrak "Nomor PKS / Amandemen Resmi"
        string account "Nomor Rekening Akun Tagihan"
        string status "VERIFIED / PENDING_REVIEW"
        datetime created_at "Timestamp Dibuat"
        datetime updated_at "Timestamp Terakhir Diupdate"
    }

    HISTORY_REPORTS ||--|{ HISTORY_SUMMARY_OLO : "memuat ringkasan finansial (1:N)"
    HISTORY_REPORTS ||--|| FILE_STORAGE_BLOB : "menyimpan file biner (1:1)"

    HISTORY_REPORTS {
        int id PK "Primary Key (Auto-Increment)"
        string filename "Nama File Output (Hasil_TIF4_...xlsx)"
        string period_label "Label Periode (e.g. 'Juni 2026')"
        string file_type "Tipe File (xlsx / zip / docx)"
        int size_bytes "Ukuran File dalam Bytes"
        bytea file_blob "Biner Berkas Excel (.xlsx)"
        bytea docx_zip_blob "Biner Paket Dokumen Word BA (.zip)"
        json summary_data "Metadata Rincian Finansial per OLO"
        datetime created_at "Waktu Selesai Pemrosesan"
    }

    PIHAK1_CONFIG {
        string nama_pejabat "Nama Pejabat Telkom Infra"
        string jabatan "Jabatan Pejabat (e.g. GM Commercial)"
        string unit "Unit Kerja (e.g. Regional Commercial)"
    }

    PIHAK2_CONFIG {
        string olo_name FK "Foreign Match ke MASTER_OLO.name"
        string nama_penanggung_jawab "Nama Direktur / PIC Mitra"
        string jabatan "Jabatan Penanggung Jawab"
        string alamat "Alamat Kantor Operasional Mitra"
    }

    HISTORY_SUMMARY_OLO {
        string olo_name FK "Nama OLO Relasi"
        string area "Area Nasional OLO"
        float subtotal_a "Total Tagihan Layanan Existing (Tabel A)"
        float subtotal_b "Total Tagihan Pasang Baru AO (Tabel B)"
        float subtotal_c "Total Tagihan Rapel/Adjustment (Tabel C)"
        float total_tagihan "Total Akumulasi Tagihan (A+B+C)"
        int record_existing "Jumlah Pelanggan Existing"
        int record_ao "Jumlah Pelanggan Baru (AO)"
        int record_adjustment "Jumlah Baris Adjustment"
    }

    TABEL_TRANSAKSI_EXCEL {
        string no_order PK "Order ID / JMS (TIF2026...)"
        string no_internet "Nomor Internet 12 Digit (Unique Index)"
        string sid "Service ID Pelanggan"
        string layanan "Paket Layanan (Bitstream Standard)"
        int bandwidth "Bandwidth dalam Mbps (e.g. 20, 50, 100)"
        float tagihan_otc "Biaya Pasang Baru (OTC)"
        float tagihan_mrc "Biaya Bulanan Berlangganan (MRC)"
        date tanggal_aktivasi "Tanggal Fisik Pasang Baru (Tgl PS)"
        string status_tabel "TABEL_A / TABEL_B / TABEL_C / CHURN"
    }
```

---

## 2. Kamus Data & Spesifikasi Setiap Tabel (Data Dictionary)

Berikut adalah rincian tipe data, batasan (*constraints*), dan fungsi setiap kolom pada tabel database:

---

### 2.1 Tabel `users`
Menyimpan data otentikasi dan hak akses staf internal PT Telkom Infrastruktur Indonesia.

| Nama Kolom | Tipe Data | Constraint | Deskripsi & Contoh Nilai |
|:---|:---|:---|:---|
| **`id`** | `INTEGER` | `PRIMARY KEY`, `AUTO_INCREMENT` | ID unik pengguna sistem. |
| **`username`** | `VARCHAR(100)` | `NOT NULL`, `UNIQUE` | Username untuk login (e.g. `admin`, `finance_user`). |
| **`password_hash`** | `VARCHAR(255)` | `NOT NULL` | Hash password terenkripsi aman menggunakan algoritma `Argon2` / `PBKDF2`. |
| **`role`** | `VARCHAR(50)` | `NOT NULL`, `DEFAULT 'FINANCE'` | Tingkat hak akses: `ADMIN`, `FINANCE`, `AM` (Account Manager), atau `AUDITOR`. |
| **`created_at`** | `TIMESTAMP` | `NOT NULL`, `DEFAULT NOW()` | Waktu pendaftaran akun ke dalam sistem. |

---

### 2.2 Tabel `master_olos`
Direktori terpusat yang menyimpan profil legalitas dan identitas 150+ Mitra Operator Telekomunikasi (*OLO*) di seluruh Indonesia.

| Nama Kolom | Tipe Data | Constraint | Deskripsi & Contoh Nilai |
|:---|:---|:---|:---|
| **`id`** | `INTEGER` | `PRIMARY KEY`, `AUTO_INCREMENT` | ID unik mitra OLO. |
| **`name`** | `VARCHAR(255)` | `NOT NULL`, `UNIQUE` | Nama resmi perusahaan mitra (e.g. `PT AULIA SENTRAL MULTIDATA`, `PT BORNEO BROADBAND TECHNOLOGY`). |
| **`aliases`** | `JSONB` / `JSON` | `NOT NULL`, `DEFAULT '[]'` | Array nama pendek/singkatan untuk pencocokan otomatis di Excel (e.g. `["AULIANET", "AULIA"]`). |
| **`area`** | `VARCHAR(100)` | `NOT NULL`, `DEFAULT 'Area 4 Kalimantan'` | Wilayah operasional: `Area 1 Sumatra`, `Area 2 Jakarta Jabar Banten`, `Area 3 Jateng DIY`, `Area 3 Jatim Balnus`, `Area 4 Kalimantan`, `Area 4 KTI`. |
| **`kontrak`** | `VARCHAR(255)` | `NULLABLE` | Nomor Perjanjian Kerja Sama (PKS) atau Amandemen resmi (e.g. `K.TEL. 012/HK.810/TIF-04/2024`). |
| **`account`** | `VARCHAR(100)` | `NULLABLE` | Nomor rekening penagihan / Virtual Account mitra. |
| **`status`** | `VARCHAR(50)` | `NOT NULL`, `DEFAULT 'VERIFIED'` | Status verifikasi mitra: `VERIFIED` atau `PENDING_REVIEW`. |
| **`created_at`** | `TIMESTAMP` | `NOT NULL`, `DEFAULT NOW()` | Waktu data mitra pertama kali didaftarkan. |
| **`updated_at`** | `TIMESTAMP` | `NOT NULL`, `DEFAULT NOW()` | Waktu pembaruan profil data mitra terakhir kali. |

---

### 2.3 Tabel `history_reports`
Arsip seluruh laporan hasil rekonsiliasi bulanan. Tabel ini menggunakan teknologi **Cloud BLOB Storage** untuk menyimpan dokumen `.xlsx` dan `.zip` langsung di dalam database PostgreSQL.

| Nama Kolom | Tipe Data | Constraint | Deskripsi & Contoh Nilai |
|:---|:---|:---|:---|
| **`id`** | `INTEGER` | `PRIMARY KEY`, `AUTO_INCREMENT` | ID unik berkas laporan historis. |
| **`filename`** | `VARCHAR(255)` | `NOT NULL`, `UNIQUE` | Nama file hasil rekonsiliasi (e.g. `Hasil_TIF4_Juni_2026.xlsx`). |
| **`period_label`** | `VARCHAR(100)` | `NOT NULL` | Label periode rekonsiliasi (e.g. `Juni 2026`). |
| **`file_type`** | `VARCHAR(20)` | `NOT NULL`, `DEFAULT 'xlsx'` | Ekstensi berkas (`xlsx`, `zip`, `docx`). |
| **`size_bytes`** | `BIGINT` | `NOT NULL`, `DEFAULT 0` | Ukuran berkas dalam satuan bytes (e.g. `1245184` bytes). |
| **`file_blob`** | `BYTEA` | `NULLABLE` | Data biner berkas Excel `.xlsx` hasil rekonsiliasi 4-Tabel. |
| **`docx_zip_blob`** | `BYTEA` | `NULLABLE` | Data biner arsip ZIP yang berisi seluruh berkas Berita Acara Word `.docx` siap tanda tangan. |
| **`summary_data`** | `JSONB` / `JSON` | `NULLABLE` | Struktur JSON terperinci berisi rekapitulasi nilai finansial Subtotal A, B, C, dan Total Tagihan per OLO. |
| **`created_at`** | `TIMESTAMP` | `NOT NULL`, `DEFAULT NOW()` | Waktu saat proses rekonsiliasi selesai dijalankan. |

---

### 2.4 Entitas `pihak1_config`
Menyimpan profil pejabat internal PT Telkom Infrastruktur Indonesia yang berwenang menandatangani surat Berita Acara (BA).

* **Struktur Skema**:
```json
{
  "nama_pejabat": "M. SYARIF HIDAYATULLAH",
  "jabatan": "General Manager Regional Commercial Area 4",
  "unit": "PT Telkom Infrastruktur Indonesia Regional Area 4"
}
```

---

### 2.5 Entitas `pihak2_config`
Menyimpan profil penanggung jawab pihak mitra (*Pihak Kedua*) untuk masing-masing OLO.

* **Struktur Skema**:
```json
{
  "BAGUSNET": {
    "nama_penanggung_jawab": "Ir. H. RUSTAM EFFENDI",
    "jabatan": "Direktur Utama",
    "alamat": "Jl. Ahmad Yani Km. 5.5 No. 42, Banjarmasin, Kalimantan Selatan",
    "kontrak": "K.TEL. 044/HK.810/TIF-04/2024",
    "account": "1002938471"
  }
}
```

---

### 2.6 Skema Relasi 4-Tabel Data Transaksi Excel

Di dalam berkas Excel hasil olahan (`Hasil_TIF4_...xlsx`), setiap mitra OLO memiliki satu lembar kerja (*worksheet*) yang memuat 4 tabel transaksi dengan relasi logis:

```
┌─────────────────────────────────────────────────────────────────────────────────┐
│ LEMBAR KERJA OLO: [NAMA MITRA]                                                  │
├─────────────────────────────────────────────────────────────────────────────────┤
│ 🔵 TABEL A: Layanan Existing (Pelanggan Lama Tetap / Upgrade / Downgrade)       │
│    • Kunci: NO INTERNET & SID                                                   │
│    • Rumus Tagihan: Tagihan OTC = Rp 0 | Recurring MRC = Flat Penuh 1 Bulan     │
├─────────────────────────────────────────────────────────────────────────────────┤
│ 🟢 TABEL B: Penambahan Baru (Pasang Baru AO - Activation Order)                 │
│    • Kunci: NO ORDER & NO INTERNET (Baru muncul di bulan berjalan)              │
│    • Rumus Tagihan: Tagihan OTC = Ditagihkan Penuh | Recurring MRC = Prorata    │
├─────────────────────────────────────────────────────────────────────────────────┤
│ 🟠 TABEL C: Rapel & Adjustment (Penyesuaian Tarif Amandemen / Kompensasi)       │
│    • Kunci: NO ORDER & KETERANGAN PENYESUAIAN                                   │
│    • Rumus Tagihan: Penjumlahan Selisih Tarif Retroaktif / Rapel Sewa Port      │
├─────────────────────────────────────────────────────────────────────────────────┤
│ 🔴 SHEET PELANGGAN CABUT (CHURN): Pelanggan Resmi Deaktivasi                    │
│    • Kunci: NO INTERNET (Hilang di raw data & Status Terkonfirmasi Putus)       │
│    • Rumus Tagihan: Tidak Ditagihkan (Rp 0) untuk Mencegah Kebocoran Tagihan    │
├─────────────────────────────────────────────────────────────────────────────────┤
│ 📊 SHEET SUMMARY TIF: Rekapitulasi Total Tagihan Seluruh OLO                    │
│    • Formula Matematis: Total Tagihan = Subtotal A + Subtotal B + Subtotal C    │
└─────────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Penjelasan Kardinalitas & Hubungan Antar Tabel

1. **`users` ke `history_reports` (`1 : N`)**:
   * Satu staf pengguna sistem dapat memproses dan mengunggah banyak laporan rekonsiliasi bulanan.
2. **`master_olos` ke `pihak2_config` (`1 : 1` atau `1 : N`)**:
   * Setiap data master mitra OLO terhubung dengan profil kontak penanggung jawab (Direktur/PIC) yang dicantumkan pada surat Berita Acara.
3. **`master_olos` ke `history_reports.summary_data` (`1 : N`)**:
   * Satu mitra OLO tercatat di banyak laporan bulanan (Januari, Februari, Maret, dst) dalam kolom metadata `summary_data`.
4. **`history_reports` ke `file_blob` & `docx_zip_blob` (`1 : 1`)**:
   * Setiap satu baris entri riwayat laporan memiliki tepat satu arsip biner Excel (`.xlsx`) dan satu arsip biner ZIP Word (`.zip`).

---

## 4. Diagram Aliran Data Transaksi (Data Flow Architecture)

```mermaid
flowchart LR
    RAW[📥 Raw Data Excel / CSV] --> DEDUP[🧹 Mesin Deduplikasi Cerdas]
    DEDUP --> PARSER[🗺️ Parser Kode Area Nasional: 11 s.d 17]
    
    PARSER --> RULE_ENGINE{Engine Pembagian 4 Tabel}
    
    RULE_ENGINE -->|Pelanggan Lama| TBL_A[(🔵 Tabel A Existing)]
    RULE_ENGINE -->|Pelanggan Baru| TBL_B[(🟢 Tabel B Pasang Baru)]
    RULE_ENGINE -->|Rapel / Tarif| TBL_C[(🟠 Tabel C Adjustment)]
    RULE_ENGINE -->|Resmi Putus| CHURN[(🔴 Sheet Churn)]
    
    TBL_A & TBL_B & TBL_C --> SUMM[📊 Agregasi Finansial Sheet SUMMARY]
    
    SUMM --> EXCEL_OUT[📑 File Excel .xlsx]
    SUMM --> DOCX_OUT[📝 Paket BA Word .zip]
    
    EXCEL_OUT & DOCX_OUT --> DB_BLOB[(☁️ PostgreSQL Supabase Cloud)]
    SUMM --> DASHBOARD[📈 Dashboard Analitik Real-Time]
```

---

## 5. Skrip DDL SQL (PostgreSQL Production Schema)

Bagi tim *Database Administrator (DBA)* atau pengembang yang ingin mereplikasi atau menginisialisasi skema database di server baru, berikut skrip SQL DDL resmi:

```sql
-- 1. Inisialisasi Tabel Users
CREATE TABLE IF NOT EXISTS users (
    id SERIAL PRIMARY KEY,
    username VARCHAR(100) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(50) NOT NULL DEFAULT 'FINANCE',
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- 2. Inisialisasi Tabel Master OLO Nasional
CREATE TABLE IF NOT EXISTS master_olos (
    id SERIAL PRIMARY KEY,
    name VARCHAR(255) NOT NULL UNIQUE,
    aliases JSONB NOT NULL DEFAULT '[]'::jsonb,
    area VARCHAR(100) NOT NULL DEFAULT 'Area 4 Kalimantan',
    kontrak VARCHAR(255),
    account VARCHAR(100),
    status VARCHAR(50) NOT NULL DEFAULT 'VERIFIED',
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index Pencarian Cepat Nama OLO & Area
CREATE INDEX IF NOT EXISTS idx_master_olos_name ON master_olos(name);
CREATE INDEX IF NOT EXISTS idx_master_olos_area ON master_olos(area);
CREATE INDEX IF NOT EXISTS idx_master_olos_status ON master_olos(status);

-- 3. Inisialisasi Tabel History Reports (dengan Dukungan Cloud BLOB)
CREATE TABLE IF NOT EXISTS history_reports (
    id SERIAL PRIMARY KEY,
    filename VARCHAR(255) NOT NULL UNIQUE,
    period_label VARCHAR(100) NOT NULL,
    file_type VARCHAR(20) NOT NULL DEFAULT 'xlsx',
    size_bytes BIGINT NOT NULL DEFAULT 0,
    file_blob BYTEA,
    docx_zip_blob BYTEA,
    summary_data JSONB,
    created_at TIMESTAMP WITHOUT TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Index Pencarian Periode Laporan
CREATE INDEX IF NOT EXISTS idx_history_reports_period ON history_reports(period_label);
CREATE INDEX IF NOT EXISTS idx_history_reports_created ON history_reports(created_at DESC);
```

---

Dokumen ini melengkapi panduan arsitektur sistem dan dapat digunakan sebagai referensi teknis resmi bagi seluruh perekayasa perangkat lunak (*software engineers*) dan tim operasional **PT Telkom Infrastruktur Indonesia**.
