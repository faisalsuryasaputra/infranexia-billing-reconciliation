# Otomasi Laporan TIF-4 | InfraNexia

Aplikasi web berbasis Flask untuk melakukan pengolahan data mentah Excel layanan **TIF-4** menjadi lampiran Berita Acara Rekonsiliasi (rekapitulasi tagihan) secara otomatis dan rapi berdasarkan masing-masing Operator (OLO). Output yang dihasilkan berupa arsip ZIP berisi file Excel (.xlsx), dokumen Word (.docx), dan PDF siap cetak untuk setiap OLO.

---

## 🚀 Fitur Utama

- **Unggah & Konversi Cepat**: Cukup unggah file mentah Excel (.xlsx/.xls) dan sistem akan memprosesnya dalam hitungan detik.
- **Pengelompokan Otomatis (Grouping by OLO)**: Secara otomatis memisahkan data berdasarkan operator (OLO) ke dalam sheet terpisah.
- **Kategorisasi Cerdas**: 
  - **A. Layanan Existing**: Untuk entri yang sudah ada di bulan sebelumnya.
  - **B. Penambahan SSL Baru**: Untuk entri baru yang tidak ada di histori sebelumnya.
  - **C. Rapel/Adjustment**: Untuk penyesuaian khusus.
- **Deteksi Mutasi Otomatis (Upgrade/Downgrade/Cabut)**: Membandingkan tagihan bulan ini dengan histori bulan sebelumnya secara dinamis. Perubahan harga akan otomatis tercatat dan ditandai di kolom mutasi pada file Excel.
- **Export Multi-Format**: Mengunduh satu file `.zip` yang sudah berisi file rekapitulasi Excel gabungan, beserta file dokumen Word (`.docx`) dan PDF untuk setiap OLO (di-generate otomatis dari *template* yang telah disesuaikan agar ukurannya proporsional 100% pada kertas *Landscape*).
- **Manajemen Histori Cerdas**: Menyimpan riwayat tagihan bulan-bulan sebelumnya (dibatasi otomatis maksimum 5 riwayat terbaru untuk menghemat penyimpanan server). Histori ini menjadi acuan sistem dalam mendeteksi perubahan tagihan antar bulan.
- **Desain Premium**: Menggunakan antarmuka minimalis modern (glassmorphism/clean design) dengan tema warna korporat yang responsif.

---

## 🛠️ Tech Stack & Dependensi

- **Backend**: Python 3.x, Flask, Pandas, OpenPyXL (Excel), python-docx (Manipulasi Word), LibreOffice (Konversi ke PDF headless)
- **Frontend**: HTML5, Vanilla CSS3 (Custom design), JavaScript (Fetch API, Drag-and-Drop)
- **Fonts**: Inter & Outfit (Google Fonts)

---

## 📥 Prasyarat & Instalasi

Ikuti langkah-of-langkah berikut untuk menjalankan aplikasi ini secara lokal:

1. **Clone Repositori**:
   ```bash
   git clone https://github.com/faisalsuryasaputra/website-generate-tif.git
   cd website-generate-tif
   ```

2. **Buat & Aktifkan Virtual Environment** (Opsional tetapi disarankan):
   - **macOS/Linux**:
     ```bash
     python3 -m venv venv
     source venv/bin/activate
     ```
   - **Windows**:
     ```bash
     python -m venv venv
     venv\Scripts\activate
     ```

3. **Instal Dependensi**:
   ```bash
   pip install -r requirements.txt
   ```

---

## 🖥️ Cara Penggunaan

### 1. Menjalankan Aplikasi Web (Flask)

Jalankan perintah berikut untuk mengaktifkan web server lokal:

```bash
python app.py
```

Aplikasi akan berjalan secara lokal di: [http://127.0.0.1:5000](http://127.0.0.1:5000)

**Cara Penggunaan di Browser**:
1. Seret (Drag & Drop) atau klik area upload untuk memilih file Excel mentah yang ingin diolah.
2. Klik tombol **Mulai Pengolahan**.
3. Klik **Unduh Laporan (ZIP)** untuk mengunduh hasil konversi beserta file DOCX/PDF.
4. Anda dapat melihat riwayat pengolahan sebelumnya pada tab **History Laporan**.

### 2. Menggunakan Mode CLI (Command Line Interface)

Anda juga bisa melakukan konversi langsung tanpa antarmuka web menggunakan skrip `kode.py`:

```bash
python kode.py <file_mentah.xlsx> <file_output.xlsx>
```

Contoh:
```bash
python kode.py "TIF-4 Mei 2026 - Mentah.xlsx" "Hasil_TIF4_Mei_2026.xlsx"
```

---

## 📁 Struktur Direktori Proyek

```text
website-generate-tif/
│
├── app.py                  # Server utama Flask (Web router, logika upload & history limit)
├── kode.py                 # Logika pengolah data Excel & deteksi mutasi (Pandas & OpenPyXL)
├── word_helper.py          # Logika formatting, auto-fit, & generasi tabel di Word (python-docx)
├── requirements.txt        # Daftar library Python yang dibutuhkan
├── README.md               # Dokumentasi proyek (file ini)
│
├── templates/
│   └── index.html          # Halaman dashboard utama
│
└── static/
    ├── css/
    │   └── style.css       # File gaya tampilan (styling)
    ├── js/
    │   └── main.js         # Logika interaktivitas dashboard & API fetcher
    ├── images/
    │   ├── logo.png        # Logo aplikasi
    │   ├── favicon.png     # Favicon format PNG
    │   └── favicon.ico     # Favicon format ICO
    └── history/            # Folder penyimpanan riwayat tagihan & zip hasil laporan (Maks 5 file)
```

---

## 📝 Catatan Penting untuk Format Excel Mentah

Skrip pencarian secara otomatis mencari sheet dalam file mentah yang berisi keyword `"TIF-4"`. Pastikan nama sheet atau konten kolom di dalam file Excel Anda memenuhi kriteria berikut agar dapat diproses tanpa error:
- Kolom penting yang harus ada: `EXTERNAL ID`, `PAKET`, `BIAYA AKTIVASI`, `BIAYA BERLANGGANAN`, `SID`, `NO INTERNET`, `TANGGAL PS`, `BILL OTC`, `BILL MRC/PRORATED`, `NILAI TAGIHAN`, `DISTRICT`, `OLO`.

---

*Dikembangkan oleh Wholesale Service Division - Sales Support Kalimantan Area 4, PT Telekomunikasi Infrastruktur Indonesia.*