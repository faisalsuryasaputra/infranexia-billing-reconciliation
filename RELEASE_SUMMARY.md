# Catatan Rilis & Ringkasan Penggabungan (Release v2.1.0)

**Repositori**: [github.com/faisalsuryasaputra/website-generate-tif](https://github.com/faisalsuryasaputra/website-generate-tif)  
**Branch Utama**: `main`  
**Tag Rilis**: `v2.1.0`  
**Pengembang**: Faisal Surya Saputra (PT Telkom Infrastruktur Indonesia)

---

## 🌟 Ikhtisar Rilis Utama (Release v2.1.0 Highlights)

### 1. 🗺️ Ekspansi Skala Nasional (National Scale 6-Tier Architecture)

- **Mesin Parser Kode Area Otomatis (`domain/constants.py`)**:
  - Mengekstrak 2 digit kode area secara otomatis dari format **JMS / Order ID** (`TIF + YYYY + MM + [11..17]...`) dan awalan **`NO_INTERNET` (12 Digit)**:
    - **`11`** $\rightarrow$ **Area 1 Sumatra** (Seluruh Pulau Sumatra)
    - **`12` & `13`** $\rightarrow$ **Area 2 Jakarta Jabar Banten** (DKI Jakarta, Jawa Barat, Banten)
    - **`14`** $\rightarrow$ **Area 3 Jateng DIY** (Jawa Tengah & D.I. Yogyakarta)
    - **`15`** $\rightarrow$ **Area 3 Jatim Balnus** (Jawa Timur, Bali, Nusa Tenggara)
    - **`16`** $\rightarrow$ **Area 4 Kalimantan** (Seluruh Pulau Kalimantan)
    - **`17`** $\rightarrow$ **Area 4 KTI** (Kawasan Timur Indonesia: Sulawesi, Maluku, Papua)

### 2. 🗄️ Resolusi & Verifikasi 100% Master Data OLO

- **Zero Pending Review**:
  - Seluruh **150 Mitra OLO** di database PostgreSQL dan `data/olo_master.json` telah dipetakan 100% ke area nasional masing-masing dengan status `VERIFIED`.
  - Sinkronisasi metadata histori rekonsiliasi ke 6 Area Nasional.

### 3. 📊 Dashboard Analitik & Visualisasi Terpadu

- **Filter Area Interaktif**: Dropdown filter area bersih tanpa tanda kurung (`Semua Area`, `Area 1 Sumatra`, `Area 2 Jakarta Jabar Banten`, `Area 3 Jateng DIY`, `Area 3 Jatim Balnus`, `Area 4 Kalimantan`, `Area 4 KTI`).
- **Komparasi Area Nasional**: Visualisasi grafik batang horizontal per Area Nasional secara real-time.
- **Tabel Leaderboard OLO**: Penanda badge pill khusus per wilayah nasional dengan kalkulasi tagihan eksak 100% presisi.

### 4. 🧪 Kualitas Kode & Pengujian

- **18/18 Unit Test Pytest PASSED (100%)**.
- **7/7 Kasus Uji Parser Kode Area Nasional Lolos 100%**.

---

## 📦 Riwayat Komit Penggabungan (Merge Commits)

- `430096e` - `style(ui): clean area dropdown labels by removing parentheses`
- `2394fcc` - `fix(master-data): resolve and verify 100% of OLOs into national areas with zero pending review`
- `3a2f00c` - `feat(national-scale): implement automated 6-tier national area parser (Area 1 Sumatra to Area 4 KTI) via JMS and Internet ID prefixes`
- `0561f1c` - `fix(leaderboard): use exact mathematical revenue per OLO from Excel instead of prorated SID estimation`
- `c83e270` - `fix(upload): exempt web upload from CSRF rejection and auto-sync PostgreSQL sequence`
