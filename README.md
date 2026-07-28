# Otomasi Laporan TIF-4 | InfraNexia (Billing Reconciliation System)

Aplikasi web berbasis Flask yang dibangun dengan **Clean Architecture** untuk melakukan pengolahan dan rekonsiliasi data mentah Excel layanan **TIF-4** menjadi Berita Acara Rekonsiliasi (rekapitulasi tagihan) secara otomatis, akurat, dan rapi berdasarkan 10 Operator Resmi (OLO).

Output yang dihasilkan berupa arsip `.zip` lengkap berisi worksheet Excel (`.xlsx`), dokumen Word Berita Acara (`.docx`), dan dokumen PDF siap cetak (`.pdf`) untuk seluruh OLO.

---

## 🚀 Fitur & Keunggulan Utama

- **Arsitektur Modular (Clean Architecture)**: Dipisahkan ke dalam lapisan *Domain*, *Service*, dan *Infrastructure* dengan pemisahan tanggung jawab (*Separation of Concerns*) yang tegas serta dukungan *backward compatibility facade* pada `kode.py`.
- **Multi-Engine Excel Loader**: Didukung oleh engine Rust berkinerja tinggi `python-calamine` dengan fallback otomatis ke `openpyxl`, menjamin pembacaan file mentah besar dalam hitungan detik tanpa *BadZipFile error*.
- **10 OLO Resmi Terverifikasi**: Memfilter dan mengelompokkan data secara eksklusif untuk 10 OLO resmi InfraNexia:
  - `AULIANET`, `BAGUSNET`, `COMTEL`, `CYBERNET`, `KHAMSANET`, `LINTASMAYA`, `NEXPLUS`, `TEENNET`, `TIGAPILAR`, dan `UWAIS`.
- **Kategorisasi Layanan & Deteksi Mutasi Otomatis**:
  - **A. Layanan Existing**: Entri layanan yang aktif sejak bulan sebelumnya (N-1). Aturan khusus: *OTC untuk Layanan Existing otomatis di-override menjadi Rp 0*, dan MRC mengikuti harga normal riwayat.
  - **B. Penambahan SSL Baru**: Entri layanan baru yang aktif pada bulan berjalan.
  - **C. Rapel/Adjustment**: Untuk penyesuaian tagihan prorata/rapel.
  - **Mutasi (Upgrade / Downgrade / Cabut / Cek Manual Rp 0)**: Evaluasi dinamis dengan membandingkan tagihan berjalan terhadap arsip bulan sebelumnya (N-1).
- **Manajemen Riwayat Tanpa Batas (Unlimited History)**:
  - Menyimpan seluruh riwayat tagihan dan file konversi `.zip` antarbulan tanpa batasan jumlah riwayat (*unlimited retention*).
  - Menyimpan ringkasan metadata dalam format `.json` yang siap ditampilkan di halaman **History Laporan**.
- **Export Multi-Format & Konversi PDF Headless**:
  - Menghasilkan 1 file `.xlsx` dengan sheet detail per OLO & `SUMMARY TIF 4`.
  - Menghasilkan dokumen Berita Acara `.docx` (via *DocxTemplate* & layout proporsional).
  - Konversi otomatis ke format `.pdf` berkualitas tinggi siap cetak menggunakan LibreOffice headless.
- **Desain UI/UX Premium**: Antarmuka modern bermotif *Glassmorphism* dengan tema gelap/terang korporat yang elegan dan responsif.

---

## 🏗️ Arsitektur Proyek (Clean Architecture)

Proyek ini terbagi menjadi 4 lapisan utama:

```mermaid
graph TD
    subgraph Presentation ["Layer 1: Presentation / Web"]
        A[app.py<br>Flask Web Router]
    end

    subgraph Service ["Layer 2: Service / Use Cases"]
        B[service/reconciliation.py<br>ReconciliationService]
        C[service/history_service.py<br>HistoryService]
    end

    subgraph Domain ["Layer 3: Domain Core"]
        D[domain/models.py<br>Entitas OLO & Mutasi]
        E[domain/constants.py<br>OLO_INFO_MAP & Styling Excel]
    end

    subgraph Infrastructure ["Layer 4: Infrastructure / I/O"]
        F[infrastructure/excel_reader.py<br>Calamine/Openpyxl Loader]
        G[infrastructure/history_repo.py<br>N-1 Archive Repository]
        H[infrastructure/excel_writer.py<br>XLSX Worksheet Builder]
        I[infrastructure/doc_generator.py<br>DocxTemplate & LibreOffice PDF]
    end

    A --> B
    A --> C
    B --> D
    B --> E
    B --> F
    B --> G
    B --> H
    B --> I
```

---

## 🛠️ Tech Stack & Dependensi

- **Core Language**: Python 3.x
- **Web Framework**: Flask
- **Data Processing**: Pandas, OpenPyXL, Python-Calamine
- **Document Generation**: python-docx, docxtpl, LibreOffice CLI (`soffice --headless`)
- **Frontend**: HTML5, Vanilla CSS3 (Custom Design System), JavaScript (Fetch API, Drag & Drop)

---

## 📥 Prasyarat & Instalasi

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

4. **Prasyarat Konversi PDF (LibreOffice)**:
   - Pastikan aplikasi **LibreOffice** terinstal di sistem Anda (`/Applications/LibreOffice.app/Contents/MacOS/soffice` pada macOS atau dalam `PATH` sistem pada Linux/Windows) agar proses generate `.pdf` berjalan otomatis.

---

## 🖥️ Cara Penggunaan

### 1. Menjalankan Web Server Lokal (Flask)

```bash
python app.py
```
Aplikasi akan berjalan pada alamat: **[http://127.0.0.1:5000](http://127.0.0.1:5000)**

**Alur Penggunaan di Browser**:
1. Buka halaman utama dan seret file Excel mentah (misal: `TIF-4 Maret 2026 - Mentah.xlsx`).
2. Klik tombol **Mulai Pengolahan**.
3. Unduh hasil berupa file `.zip` lengkap yang berisi Excel rekapitulasi, dokumen Word, dan PDF Berita Acara.
4. Akses tab **History Laporan** untuk mengunduh atau meninjau seluruh riwayat rekonsiliasi dari bulan-bulan sebelumnya tanpa batas.

### 2. Menggunakan CLI / Scripting (Backward Compatible)

Anda tetap dapat memanggil script melalui antarmuka perintah (`kode.py` beroperasi sebagai Facade wrapper ke Service Layer):

```bash
python kode.py "TIF-4 Maret 2026 - Mentah.xlsx" "Hasil_TIF4_Maret_2026.zip" [history_path] [period_label]
```

---

## 📁 Struktur Direktori Proyek

```text
website-generate-tif/
├── app.py                     # Presentation Layer: Flask Server, Upload Route, & API
├── kode.py                    # Facade Layer: Backward compatibility wrapper (65 baris)
├── word_helper.py             # Helper formatting Word & LibreOffice PDF
├── requirements.txt           # Dependensi pustaka Python
├── README.md                  # Dokumentasi utama proyek
├── issue.md                   # Analisis mendalam logika mutasi & arsitektur proyek
│
├── domain/                    # Layer 3: Core Domain & Aturan Bisnis
│   ├── __init__.py
│   ├── constants.py           # OLO_INFO_MAP, aturan styling, font, warna
│   └── models.py              # Struktur data entitas rekonsiliasi
│
├── service/                   # Layer 2: Application Use Cases
│   ├── __init__.py
│   ├── history_service.py     # Manajemen retensi riwayat & resolusi periode
│   └── reconciliation.py      # Core use case rekonsiliasi bulanan TIF-4
│
├── infrastructure/            # Layer 4: I/O, Readers, Writers, & Generators
│   ├── __init__.py
│   ├── excel_reader.py        # Multi-engine loader (calamine/openpyxl)
│   ├── excel_writer.py        # Pembuat sheet OLO & SUMMARY TIF 4
│   ├── history_repo.py        # Pembaca arsip riwayat bulan N-1
│   └── doc_generator.py       # Renderer DOCX & konverter LibreOffice PDF
│
├── templates/
│   ├── index.html             # UI Dashboard Utama
│   └── *.docx                 # Template Berita Acara Word Resmi per OLO
│
└── static/
    ├── css/style.css          # Design System Vanilla CSS
    ├── js/main.js             # Client-side interaktif & Drag-and-Drop API
    ├── images/                # Asset logo & favicon
    └── history/               # Folder penyimpanan file arsip .zip & .json (Tanpa Batas)
```

---

## 📚 Dokumentasi Lanjutan
- **[issue.md](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/issue.md)**: Analisis mendalam mengenai logika deteksi mutasi (Upgrade, Downgrade, Cabut, Layanan Existing/Baru), penanganan error Excel, serta arsitektur sistem.

---

*Dikembangkan untuk Wholesale Service Division - Sales Support Kalimantan Area 4, PT Telekomunikasi Infrastruktur Indonesia (InfraNexia).*