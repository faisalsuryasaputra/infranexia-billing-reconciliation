# 📖 Katalog Fitur & Panduan Visual Aplikasi Telkom InfraNexia
> **Panduan Lengkap Fitur, Alur Kerja, dan Dokumentasi Visual untuk Tim PT Telkom Infrastruktur Indonesia (TIF)**

---

## 📑 Daftar Isi Fitur
1. [Fitur 1: Dashboard Analitik & KPI Nasional](#1-dashboard-analitik--kpi-nasional)
2. [Fitur 2: Visualisasi Grafik Tren & Komparasi Area Nasional](#2-visualisasi-grafik-tren--komparasi-area-nasional)
3. [Fitur 3: Tabel Leaderboard Pendapatan OLO Eksak](#3-tabel-leaderboard-pendapatan-olo-eksak)
4. [Fitur 4: Modul Ingestion & Upload Rekonsiliasi Otomatis](#4-modul-ingestion--upload-rekonsiliasi-otomatis)
5. [Fitur 5: Input Data Rapel & Penyesuaian Tarif (Tabel C)](#5-input-data-rapel--penyesuaian-tarif-tabel-c)
6. [Fitur 6: Template Berita Acara (BA) 3-Section Terpadu](#6-template-berita-acara-ba-3-section-terpadu)
7. [Fitur 7: Direktori Master 150 Mitra OLO & Edit PIC](#7-direktori-master-150-mitra-olo--edit-pic)
8. [Fitur 8: Repositori Riwayat Laporan & Download Cloud BLOB](#8-repositori-riwayat-laporan--download-cloud-blob)
9. [Fitur 9: Modal Rincian Finansial per OLO](#9-modal-rincian-finansial-per-olo)
10. [Fitur 10: Buku Panduan Interaktif Sistem (4 Tab)](#10-buku-panduan-interaktif-sistem-4-tab)
11. [Fitur 11: Pengaturan Sistem, Koneksi Supabase & API SC MAPS](#11-pengaturan-sistem-koneksi-supabase--api-sc-maps)

---

## 1. Dashboard Analitik & KPI Nasional

Halaman beranda utama yang memberikan visibilitas performa bisnis penagihan Telkom Infra di seluruh Indonesia secara instan dan interaktif.

![Dashboard Analitik Nasional](screenshots/01_dashboard.png)

### 📌 Penjelasan & Kegunaan Fitur:
* **Filter Area Nasional**: Pengguna dapat memilah data berdasarkan wilayah operasional:
  * *Semua Area*
  * *Area 1 Sumatra* (Kode 11)
  * *Area 2 Jakarta Jabar Banten* (Kode 12 & 13)
  * *Area 3 Jateng DIY* (Kode 14)
  * *Area 3 Jatim Balnus* (Kode 15)
  * *Area 4 Kalimantan* (Kode 16)
  * *Area 4 KTI* (Kode 17)
* **Filter Periode Bulan**: Memungkinkan melihat data bulan spesifik (e.g. *Juni 2026*) atau melihat total keseluruhan bulan (*Total Semua Bulan*).
* **Kartu Total Pendapatan Terverifikasi**: Menampilkan total rupiah riil tagihan (e.g. `Rp 641.879.771`) beserta persentase pertumbuhan MoM (`+2.4%`).
* **Kartu Total Sambungan Layanan (SID)**: Menampilkan total sambungan aktif (`1.400 SID`) beserta rincian penambahan pasang baru (`+31 AO`).
* **Kartu Efisiensi Deduplikasi**: Menampilkan jumlah data sampah duplikat yang berhasil dibersihkan (`795 Log`) dan nominal estimasi potensi salah tagih yang berhasil dicegah (`Rp 364.5 jt`).
* **Kartu Mutasi & Penyesuaian**: Menampilkan pergerakan pergantian bandwidth (`3 Upgrade`, `0 Downgrade`) dan deaktivasi resmi.
* **Kartu Validitas Rekonsiliasi**: Mengukur tingkat integritas data bersih hasil deduplikasi ($63.8\%$) terhadap total 2.195 log mentah hulu.

---

## 2. Visualisasi Grafik Tren & Komparasi Area Nasional

Panel visualisasi grafis untuk memantau tren pertumbuhan pendapatan dan perbandingan volume antar-wilayah regional di Indonesia.

![Grafik Tren dan Komparasi Wilayah](screenshots/02_leaderboard_charts.png)

### 📌 Penjelasan & Kegunaan Fitur:
* **Grafik Tren Pertumbuhan Bulanan (Line Chart)**: Memperlihatkan kurva kenaikan omset pendapatan tagihan dari Januari 2026 hingga periode berjalan secara berkesinambungan.
* **Grafik Komparasi Area Nasional (Horizontal Bar Chart)**: Membandingkan kontribusi jumlah SID aktif antara Area 1 Sumatra, Area 2 Jakarta Jabar Banten, Area 3 Jateng DIY, Area 3 Jatim Balnus, Area 4 Kalimantan, dan Area 4 KTI.
* **Statistik Mutasi & Penambahan Layanan Baru**: Diagram batang yang merinci komposisi Layanan Lama (*Existing*), Pasang Baru (*AO*), dan Upgrade per bulan.

---

## 3. Tabel Leaderboard Pendapatan OLO Eksak

Tabel pemeringkatan mitra operator (*Other Licensed Operator / OLO*) yang menyajikan rincian pendapatan dari formula matematis lembar kerja Excel secara presisi 100%.

![Tabel Leaderboard OLO](screenshots/02_leaderboard_charts.png)

### 📌 Penjelasan & Kegunaan Fitur:
* **Peringkat Berdasarkan Kontribusi**: Mengurutkan mitra OLO dari total tagihan terbesar hingga terkecil.
* **Badge Wilayah Nasional**: Memberikan label warna khusus penanda area operasional masing-masing mitra (e.g. `Area 4 Kalimantan`, `Area 4 KTI`, dll).
* **Pencarian Cepat (*Live Search*)**: Kolom pencarian instan untuk memfilter nama mitra (misal: mengetik `BAGUSNET` atau `AULIANET`).
* **Nilai Tagihan Eksak**: Mengambil nilai total tagihan langsung dari formula penjumlahan Subtotal A + Subtotal B + Subtotal C pada sheet OLO terkait.

---

## 4. Modul Ingestion & Upload Rekonsiliasi Otomatis

Modul utama untuk mengolah berkas data tagihan mentah (*Raw Data Excel/CSV*) menjadi berkas hasil rekonsiliasi dan dokumen Berita Acara (BA) Word.

![Modul Upload dan Rekonsiliasi](screenshots/03_upload_reconciliation.png)

### 📌 Penjelasan & Kegunaan Fitur:
* **Kotak Drag & Drop Upload**: Tempat mengunggah berkas Excel/CSV mentah dengan validasi keamanan otomatis (*Magic Bytes Validation*).
* **Pemilih Periode Laporan**: Dropdown pemilihan bulan (Januari–Desember) dan input tahun (e.g. `2026`) untuk standardisasi nama berkas keluaran (`Hasil_TIF4_[Bulan]_[Tahun].xlsx`).
* **Opsi Pembuatan BA**: Checkbox untuk memilih apakah ingin otomatis membuat berkas Berita Acara Word (`.docx`) atau hanya berkas Excel (`.xlsx`).
* **Tombol Eksekusi Instan**: Menjalankan pipeline rekonsiliasi, deduplikasi, pemisahan 4-tabel, dan pembuatan BA dalam waktu 3–8 detik.

---

## 5. Input Data Rapel & Penyesuaian Tarif (Tabel C)

Fitur pendukung pada halaman Pengolahan Sheet untuk memasukkan penyesuaian khusus (seperti rapel selisih tarif Amandemen I PKS, sewa tiang/port, atau diskon SLA).

![Section Data Rapel dan Adjustment](screenshots/03_upload_reconciliation.png)

### 📌 Penjelasan & Kegunaan Fitur:
* **Upload Template Excel Adjustment**: Tombol untuk mengunduh template Excel penyesuaian (`/api/adjustment/template`), mengisi nominal di Excel, lalu mengunggahnya sekali klik.
* **Tambah Baris Manual di Web**: Tombol `+ Tambah Baris Adjustment` untuk menginput data secara langsung pada form tabel di website (Nama OLO, SID, No Internet, Tagihan OTC, Recurring Rapel, dan Keterangan).
* **Kalkulasi Otomatis**: Menampilkan akumulasi `Total Adjustment` secara otomatis sebelum proses rekonsiliasi dijalankan.

---

## 6. Template Berita Acara (BA) 3-Section Terpadu

Halaman konfigurasi data formal penandatanganan dokumen Berita Acara Rekonsiliasi sesuai tata naskah dinas resmi PT Telkom Infrastruktur Indonesia.

![Template Berita Acara 3-Section](screenshots/04_template_ba.png)

### 📌 Penjelasan & Kegunaan Fitur:
* **Section I: Data Projek**:
  * Mengatur judul pekerjaan Berita Acara.
  * Mengatur nomor surat dinas resmi BA.
  * Mengatur kota pelaksanaan dan tanggal penandatanganan.
* **Section II: Pihak 1 (Telkom Infra)**:
  * Mengatur nama pejabat internal Telkom Infra yang berwenang bertindak sebagai Pihak Pertama.
  * Mengatur jabatan resmi (e.g. *General Manager Regional*).
  * Mengatur unit kerja operasional.
* **Section III: Pihak 2 (Mitra OLO)**:
  * Dropdown pemilihan mitra OLO yang otomatis mengisi nama direktur, jabatan penanggung jawab, alamat kantor operasional, nomor PKS amandemen, dan nomor rekening akun.
* **Tombol Simpan Semua Perubahan (3 Section)**:
  * Tombol aksi tunggal di pojok kanan atas untuk menyimpan seluruh data Section I, II, dan III ke database PostgreSQL Supabase secara instan.

---

## 7. Direktori Master 150 Mitra OLO & Edit PIC

Pusat basis data seluruh mitra telekomunikasi nasional untuk menjaga konsistensi legalitas kontrak PKS, nomor rekening, dan alias pencocokan nama.

![Tabel Kelola Master OLO](screenshots/05_kelola_olo.png)
*(Tampilan Master Data 150 Mitra OLO)*

![Modal Edit Data Mitra OLO](screenshots/10_modal_edit_olo.png)
*(Tampilan Form Modal Edit Profil Mitra OLO)*

### 📌 Penjelasan & Kegunaan Fitur:
* **Tabel Master OLO**: Menampilkan nama mitra, area penugasan nasional, nomor kontrak PKS, nomor rekening akun, dan status verifikasi (`VERIFIED`).
* **Fitur Pencarian & Filter Status**: Memfilter mitra berdasarkan nama atau status verifikasi.
* **Modal Edit Data OLO**:
  * Mengubah nama resmi perusahaan mitra.
  * Menambah/mengedit nama pendek (*aliases*) untuk pencocokan otomatis di file Excel.
  * Memperbarui nomor kontrak PKS amandemen dan rekening bank.
  * Memperbarui nama penanggung jawab (Direktur/PIC) dan alamat kantor.

---

## 8. Repositori Riwayat Laporan & Download Cloud BLOB

Pusat arsip permanen seluruh berkas hasil rekonsiliasi yang telah diproses, tersimpan aman di database cloud Supabase.

![Riwayat Laporan Bulanan](screenshots/06_history_laporan.png)

### 📌 Penjelasan & Kegunaan Fitur:
* **Daftar Arsip Lengkap**: Menampilkan seluruh laporan bulanan (Januari 2026 s.d Juni 2026) lengkap dengan ukuran file, jumlah SID, total omset pendapatan, dan waktu pemrosesan.
* **Download Excel (`.xlsx`)**: Tombol untuk mengunduh ulang file Excel hasil rekonsiliasi 4-tabel kapan saja.
* **Download BA (ZIP)**: Tombol untuk mengunduh paket seluruh dokumen Berita Acara Word (`.docx`) siap cetak/tanda tangan.
* **Penyimpanan Biner Cloud (*Cloud BLOB Storage*)**: File disimpan dalam bentuk biner langsung di database sehingga tidak akan hilang saat server di-restart.

---

## 9. Modal Rincian Finansial per OLO

Pop-up rekapitulasi finansial yang dapat diakses dari menu History Laporan untuk menginspeksi rincian tagihan per sheet OLO.

![Modal Detail Rekapitulasi Finansial](screenshots/11_modal_detail_rekap_history.png)

### 📌 Penjelasan & Kegunaan Fitur:
* **Breakdown Finansial Terperinci**: Menampilkan nilai Subtotal A (Layanan Existing), Subtotal B (Pasang Baru AO), Subtotal C (Rapel/Adjustment), dan Total Tagihan per masing-masing OLO.
* **Indikator Volume**: Menampilkan jumlah baris pelanggan Existing, AO, dan mutasi layanan untuk tiap sheet mitra.

---

## 10. Buku Panduan Interaktif Sistem (4 Tab)

Knowledge base bawaan di dalam aplikasi untuk memandu staf baru memahami alur operasional, arti kolom, dan standar naskah dinas.

![Panduan Tab 1: Alur Kerja Rekonsiliasi](screenshots/07_panduan_sistem.png)
*(Tab 1: Alur Kerja Rekonsiliasi Bulanan)*

![Panduan Tab 2: Struktur 4 Tabel Excel](screenshots/08_panduan_4_tabel.png)
*(Tab 2: Logika Pembagian 4 Tabel Excel)*

![Panduan Tab 3: Tata Naskah Berita Acara](screenshots/09_panduan_ba.png)
*(Tab 3: Format Penomoran dan Tata Naskah Berita Acara)*

### 📌 Penjelasan & Kegunaan Fitur:
* **Tab 1 (Alur Kerja Rekonsiliasi)**: Panduan 4 tahap dari upload data mentah, verifikasi hasil olah, generate BA Word, hingga pengarsipan.
* **Tab 2 (Struktur 4 Tabel Excel)**: Penjelasan fungsi dan rumus Tabel A (Existing), Tabel B (Pasang Baru), Tabel C (Rapel/Adjustment), dan Sheet Pelanggan Cabut (*Churn*).
* **Tab 3 (Panduan Berita Acara)**: Format baku penomoran surat dinas Telkom Infra dan petunjuk pengisian data Pihak 1 & Pihak 2.
* **Tab 4 (Format File & Template)**: Standar format nama kolom Excel dan panduan troubleshooting error.

---

## 11. Pengaturan Sistem, Koneksi Supabase & API SC MAPS

Panel konfigurasi untuk mengelola parameter sistem, koneksi database, dan integrasi API eksternal.

![Modal Pengaturan Sistem](screenshots/12_modal_pengaturan_sistem.png)

### 📌 Penjelasan & Kegunaan Fitur:
* **Status Koneksi Database Cloud**: Memonitor koneksi aktif ke PostgreSQL Supabase.
* **Integrasi API SC MAPS Telkom**: Konfigurasi URL endpoint, Client ID, dan Secret Key untuk verifikasi status aktivasi/deaktivasi riil pelanggan di lapangan.
* **Status Cache Cepat**: Memonitor status in-memory caching engine untuk menjamin performa respons dashboard di bawah 500 ms.

---

## 💡 Rangkuman Alur Kerja Operasional Bulanan (Quick Flow)

```
[1. Upload Raw Data] ➔ [2. Input Adjustment (Opsional)] ➔ [3. Eksekusi Rekonsiliasi] ➔ [4. Download Excel & BA ZIP] ➔ [5. Arsip Otomatis di History]
```

Dokumen ini dapat digunakan sebagai buku panduan (*Standard Operating Procedure / SOP*) bagi seluruh tim operasional dan pengembangan PT Telkom Infrastruktur Indonesia.
