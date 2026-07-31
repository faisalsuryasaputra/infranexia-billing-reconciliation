# Otomasi Laporan TIF-4 | InfraNexia (Billing Reconciliation System)

Aplikasi web berbasis Flask yang dibangun dengan **Clean Architecture** dan **Telkom Infranexia Enterprise Design System** untuk melakukan pengolahan serta rekonsiliasi data mentah Excel layanan **TIF-4** menjadi Berita Acara Rekonsiliasi (rekapitulasi tagihan) secara otomatis, akurat, dan profesional berdasarkan 10 Operator Resmi (OLO).

Output yang dihasilkan berupa arsip `.zip` lengkap berisi worksheet Excel (`.xlsx`), dokumen Word Berita Acara (`.docx`), dan dokumen PDF siap cetak (`.pdf`) untuk seluruh OLO.

---

## 🚀 Fitur & Keunggulan Utama

- **Arsitektur Menu Sidebar 5 Terfokus**:
  - **Dashboard**: Menampilkan *Live Analytics* dengan metrik KPI, grafik tren rekonsiliasi, komposisi OLO, serta diagram mutasi layanan secara *real-time*.
  - **Otomasi Laporan (Excel)**: Khusus pemrosesan dan rekonsiliasi data mentah tagihan OLO dengan dukungan **Multi-File Upload** (mengunggah satu atau beberapa file Excel sekaligus secara paralel).
  - **Generator BA (Word/PDF)**: Pembuatan dokumen Berita Acara Rekonsiliasi resmi per OLO secara instan dan mandiri.
  - **History Laporan**: Arsip penyimpanan riwayat pelaporan berjangka panjang dengan fitur **Search (Pencarian Instan Real-time)** serta **Filter & Sorting Interaktif** berdasarkan tipe file (`XLSX`, `ZIP`) dan parameter waktu/abjad/ukuran file.
  - **Kelola OLO (Non-IT Friendly GUI)**: Fasilitas antarmuka website mandiri untuk pengguna non-IT menambah, mengedit, dan menentukan wilayah operasional mitra OLO (**KALIMANTAN** vs **KTI**), nomor kontrak BA, dan nomor rekening secara permanen.
- **Telkom Enterprise UI/UX & Glassmorphism**:
  - Palet warna korporat khas **Telkom Infranexia** (*Crimson Red `#e11d48`*, *Ruby Gradient*, dan *Obsidian Midnight Slate* pada Sidebar).
  - Header *Frosted Glass (Glassmorphism)* dengan avatar profil **Admin**, animasi transisi halus (*micro-animations*), kontras tombol putih murni (`#ffffff !important`), serta **3 skema warna unik pada aksi tabel** (Hijau Emerald untuk Lihat Ringkasan, Biru Royal untuk Unduh, dan Merah Crimson untuk Hapus).
- **Arsitektur Modular (Clean Architecture)**: Dipisahkan ke dalam lapisan *Domain*, *Service*, dan *Infrastructure* dengan pemisahan tanggung jawab (*Separation of Concerns*) yang tegas serta dukungan *backward compatibility facade* pada `kode.py`.
- **Multi-Engine Excel Loader**: Didukung oleh engine Rust berkinerja tinggi `python-calamine` dengan fallback otomatis ke `openpyxl`, menjamin pembacaan file mentah besar dalam hitungan detik tanpa *BadZipFile error*.
- **Master Data OLO Dinamis & Terverifikasi (21 OLO Default)**:
  - Tersimpan secara terstruktur di `data/olo_master.json`.
  - **10 OLO Kalimantan Existing**: `AULIANET`, `BAGUSNET`, `COMTEL`, `CYBERNET`, `KHAMSANET`, `LINTASMAYA`, `NEXPLUS`, `TEENNET`, `TIGAPILAR`, dan `UWAIS`.
  - **11 OLO KTI Default**: `Astrakom`, `Bnet`, `Bommakses`, `Buraq`, `Globallink`, `Jartel`, `Karsanet`, `Kotanet`, `SBJnet`, `Satunol`, dan `Yadica`.
  - Pengguna non-IT dapat dengan mudah memindahkan OLO dari KTI ke Kalimantan (atau sebaliknya) kapan saja via GUI website.
- **Kategorisasi Layanan & Deteksi Mutasi Otomatis**:
  - **A. Layanan Existing**: Entri layanan yang aktif sejak bulan sebelumnya (N-1). Aturan khusus: *OTC untuk Layanan Existing otomatis di-override menjadi Rp 0*, dan MRC mengikuti harga normal riwayat.
  - **B. Penambahan SSL Baru**: Entri layanan baru yang aktif pada bulan berjalan.
  - **C. Rapel/Adjustment**: Untuk penyesuaian tagihan prorata/rapel.
  - **Mutasi (Upgrade / Downgrade / Cabut / Cek Manual Rp 0)**: Evaluasi dinamis dengan membandingkan tagihan berjalan terhadap arsip bulan sebelumnya (N-1).
- **Manajemen Riwayat Tanpa Batas (Unlimited History)**:
  - Menyimpan seluruh riwayat tagihan dan file konversi `.zip` antarbulan tanpa batasan jumlah riwayat (*unlimited retention*).
  - Menyimpan ringkasan metadata dalam format `.json` yang siap ditampilkan secara dinamis di halaman **History Laporan**.
- **Export Multi-Format & Konversi PDF Headless**:
  - Menghasilkan 1 file `.xlsx` dengan sheet detail per OLO & `SUMMARY TIF 4`.
  - Menghasilkan dokumen Berita Acara `.docx` (via *DocxTemplate* & layout proporsional).
  - Konversi otomatis ke format `.pdf` berkualitas tinggi siap cetak menggunakan LibreOffice headless.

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
- **Frontend**: HTML5, Vanilla CSS3 (*Telkom Enterprise Design System*), JavaScript (Fetch API, Multi-File Drag & Drop, Chart.js)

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
Aplikasi akan berjalan pada alamat: **[http://127.0.0.1:5050](http://127.0.0.1:5050)**

**Alur Penggunaan di Browser**:
1. **Dashboard**: Pantau performa rekonsiliasi dan analitik visual secara *real-time*.
2. **Otomasi Laporan**: Pilih menu ini dan unggah satu atau beberapa file Excel tagihan mentah sekaligus (*Multi-File Upload*). Klik **Mulai Pengolahan**.
3. **Generator BA**: Gunakan menu ini untuk mencetak ulang dokumen Berita Acara Word/PDF secara mandiri.
4. **History Laporan**: Kelola arsip laporan sebelumnya dengan memanfaatkan **pencarian cepat (Search)** atau **penyaringan tipe dokumen (Filter)**. Anda dapat melihat ringkasan (ikon hijau), mengunduh ulang file (ikon biru), atau menghapusnya dari riwayat (ikon merah).
5. **Kelola OLO**: Gunakan menu ini untuk memantau daftar master OLO, mengubah wilayah kerja (**KALIMANTAN** / **KTI**), atau menambah mitra OLO baru secara mandiri tanpa menyentuh kodingan Python.

### 2. Menggunakan CLI / Scripting (Backward Compatible)

Anda tetap dapat memanggil script melalui antarmuka perintah (`kode.py` beroperasi sebagai Facade wrapper ke Service Layer):

```bash
python kode.py "TIF-4 Maret 2026 - Mentah.xlsx" "Hasil_TIF4_Maret_2026.zip" [history_path] [period_label]
```

---

## 📁 Struktur Direktori Proyek

```text
website-generate-tif/
├── app.py                     # Presentation Layer: Flask Server, Upload Route, & REST API
├── kode.py                    # Facade Layer: Backward compatibility wrapper (65 baris)
├── word_helper.py             # Helper formatting Word & LibreOffice PDF
├── requirements.txt           # Dependensi pustaka Python
├── README.md                  # Dokumentasi utama proyek
├── issue.md                   # Spesifikasi teknis pembaruan fitur, multi-upload, & UI/UX
│
├── data/                      # Persistent Data Store Master OLO
│   └── olo_master.json        # Configuration database 21 Master OLO (Kalimantan vs KTI)
│
├── domain/                    # Layer 3: Core Domain & Aturan Bisnis
│   ├── __init__.py
│   ├── constants.py           # Master OLO loader dinamis, aturan styling, font, warna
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
│   ├── index.html             # UI Dashboard Utama & Navigasi Sidebar 5 Menu
│   └── *.docx                 # Template Berita Acara Word Resmi per OLO
│
└── static/
    ├── css/style.css          # Telkom Enterprise Design System Vanilla CSS
    ├── js/main.js             # Client-side interaktif, Search/Filter, Multi-Upload, Master OLO, Chart.js
    ├── images/                # Asset logo & favicon
    └── history/               # Folder penyimpanan file arsip .zip & .json (Tanpa Batas)
```

---

## 📚 Dokumentasi Lanjutan
- **[issue.md](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/issue.md)**: Analisis mendalam mengenai logika perombakan navigasi, multi-file upload, fitur search & filter riwayat, pengelolaan Master Data OLO GUI, serta modernisasi antarmuka korporat Telkom Enterprise.

---

*Dikembangkan untuk Wholesale Service Division - Sales Support Kalimantan Area 4, PT Telekomunikasi Infrastruktur Indonesia (InfraNexia).*