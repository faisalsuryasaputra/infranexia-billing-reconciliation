# Otomasi Laporan TIF-4 | InfraNexia

Aplikasi web berbasis Flask untuk melakukan pengolahan data mentah Excel layanan **TIF-4** menjadi lampiran Berita Acara Rekonsiliasi (rekapitulasi tagihan) secara otomatis dan rapi berdasarkan masing-masing Operator (OLO - Other Licensed Operator).

---

## 🚀 Fitur Utama

- **Unggah & Konversi Cepat**: Cukup unggah file mentah Excel (.xlsx/.xls) dan sistem akan memprosesnya dalam hitungan detik.
- **Pengelompokan Otomatis (Grouping by OLO)**: Secara otomatis memisahkan data berdasarkan operator (OLO) ke dalam sheet terpisah.
- **Kategorisasi Cerdas**: 
  - **A. Layanan Existing**: Untuk entri dengan biaya aktivasi (`BILL OTC`) bernilai 0.
  - **B. Penambahan SSL Baru**: Untuk entri baru dengan biaya aktivasi (`BILL OTC`) tidak bernilai 0.
  - **C. Rapel/Adjustment**: Untuk penyesuaian khusus.
- **Lembar Ringkasan (SUMMARY TIF 4)**: Menghasilkan sheet rekapitulasi di awal dokumen dengan formula Excel dinamis (`SUM`) yang terhubung langsung ke sheet masing-masing OLO.
- **Histori Hasil Pengolahan**: Riwayat laporan yang telah berhasil diproses disimpan di server, dapat diunduh kembali, atau dihapus kapan saja melalui antarmuka web.
- **Desain Premium**: Menggunakan antarmuka minimalis modern (glassmorphism/clean design) dengan tema warna korporat yang responsif.

---

## 🛠️ Tech Stack & Dependensi

- **Backend**: Python 3.x, Flask (Framework Web), Pandas (Analisis Data), OpenPyXL (Manipulasi Spreadsheet)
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
3. Klik **Unduh Laporan Excel** untuk mengunduh hasil konversi.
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
├── app.py                  # Server utama Flask (Web router & API endpoints)
├── kode.py                 # Logika pengolah data Excel (Pandas & OpenPyXL)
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
    └── history/            # Folder penyimpanan riwayat laporan terkompresi (.xlsx)
```

---

## 📝 Catatan Penting untuk Format Excel Mentah

Skrip pencarian secara otomatis mencari sheet dalam file mentah yang berisi keyword `"TIF-4"`. Pastikan nama sheet atau konten kolom di dalam file Excel Anda memenuhi kriteria berikut agar dapat diproses tanpa error:
- Kolom penting yang harus ada: `EXTERNAL ID`, `PAKET`, `BIAYA AKTIVASI`, `BIAYA BERLANGGANAN`, `SID`, `NO INTERNET`, `TANGGAL PS`, `BILL OTC`, `BILL MRC/PRORATED`, `NILAI TAGIHAN`, `DISTRICT`, `OLO`.

---

*Dikembangkan oleh Wholesale Service Division - Sales Support Kalimantan Area 4, PT Telekomunikasi Infrastruktur Indonesia.*