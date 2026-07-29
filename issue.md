# [FEATURE & UI/UX ENHANCEMENT] Perombakan Arsitektur Menu, Multi-Upload, Fitur Search/Filter History, & UI/UX Enterprise Telkom Infranexia

## 📋 Deskripsi Singkat
Issue ini merangkum serangkaian pembaruan besar (*major update*) pada aplikasi **Web Generate BA & Rekonsiliasi OLO Telkom Infranexia**. Pembaruan mencakup perombakan struktur navigasi menu, peningkatan fitur pemrosesan laporan, penambahan fitur pencarian & penyaringan riwayat, serta modernisasi tampilan antarmuka (UI/UX) agar profesional, elegan, dan sesuai dengan identitas visual korporat Telkom.

---

## 🚀 Ringkasan Perubahan & Fitur Baru

### 1. Restrukturisasi Menu Sidebar & Multi-File Upload Excel
- **Pemisahan Navigasi**: Menu aplikasi kini dibagi menjadi 4 bagian terfokus di Sidebar:
  - **Dashboard**: Menampilkan *Live Analytics* dan performa rekonsiliasi secara *real-time*.
  - **Otomasi Laporan (Excel)**: Khusus untuk pemrosesan dan rekonsiliasi data mentah tagihan OLO.
  - **Generator BA (Word/PDF)**: Khusus untuk pembuatan Berita Acara secara otomatis.
  - **History Laporan**: Manajemen arsip dan riwayat pemrosesan dokumen.
- **Multi-File Upload**: Fitur *upload* Excel kini mendukung multi-file (`multiple`), memungkinkan pengguna mengunggah beberapa file Excel sekaligus (misal per OLO secara terpisah).

### 2. Fitur Search & Filter pada Halaman History
- **Pencarian Cepat (Real-time Search)**: Menambahkan input pencarian instan berdasarkan nama file laporan tanpa perlu *reload* halaman.
- **Filter Tipe File**: Filter interaktif berdasarkan tipe dokumen (`Semua Tipe`, `XLSX / Excel`, `ZIP / Berita Acara`).
- **Pengurutan (Sorting)**: Fitur pengurutan data riwayat berdasarkan waktu (*Terbaru / Terlama*), abjad nama file (*A-Z*), serta ukuran file.

### 3. Modernisasi Desain Visual & Sistem Tokoh Warna (Enterprise Design System)
- **Palet Warna Corporate Telkom**:
  - Mengganti warna biru generik dengan **Telkom Crimson Red (`#e11d48`)** & gradien Ruby sebagai warna primer.
  - Menggunakan **Obsidian Midnight Slate (`#0b1120` hingga `#0f172a`)** pada tampilan Sidebar agar tampak kokoh dan elegan.
- **Frosted Glass Top Bar (Glassmorphism)**:
  - Header aplikasi menerapkan efek transparan *frosted glass* (`backdrop-filter: blur(16px)`) yang tetap halus ketika halaman digulir.
  - Tampilan nama pengguna diperbarui menjadi **Admin** dengan profil avatar bergradien modern.
- **Elevasi & Micro-Animations**:
  - Semua kartu (*kpi-card, stat-card, clean-card*) dilengkapi sudut melengkung modern (`16px`), bayangan lembut berganda, dan transisi angkat halus saat *hover*.
  - Menambahkan animasi masuk (*fade-in slide-up*) pada setiap elemen UI agar terasa dinamis dan responsif.

### 4. Perbaikan Kontras Teks & Diferensiasi Warna Aksi Tabel
- **Kontras Tombol Utama (`.btn-primary`)**:
  - Memastikan teks pada tombol utama seperti **"Mulai Pengolahan →"** menggunakan warna **putih murni (`#ffffff !important`)**, baik dalam kondisi aktif maupun nonaktif (*disabled*), sehingga sangat jelas dibaca di atas latar belakang merah.
- **Diferensiasi Warna Kolom AKSI di Tabel History**:
  - Membedakan skema warna 3 tombol aksi agar intuitif dan tidak tertukar:
    - 👁️ **Lihat Ringkasan (Preview)**: Menggunakan **Hijau Emerald (`#059669`)** dengan latar *mint* (`#ecfdf5`).
    - 📥 **Unduh File (Download)**: Menggunakan **Biru Royal (`#2563eb`)** dengan latar biru muda (`#eff6ff`).
    - 🗑️ **Hapus (Delete)**: Menggunakan **Merah Danger (`#ef4444`)** dengan latar merah muda (`#fef2f2`).
  - Setiap ikon SVG mewarisi warna spesifik tombol (`stroke: currentColor`) dan beralih menjadi putih saat kursor disorot (*hover*).

### 5. Sticky Sidebar & Filter Pemilihan Bulan pada Live Analytics
- **Sticky Sidebar Statis**: Menu **Sidebar** kini menerapkan properti `position: sticky; top: 0; height: 100vh; overflow-y: auto;` sehingga posisinya tetap statis di sebelah kiri layar ketika pengguna menggulir halaman panjang ke bawah.
- **Selector Periode Rekonsiliasi (Month Selector)**: Menambahkan *dropdown* interaktif pada header **Live Analytic TIF-4** (`#analytic-period-selector`).
  - Pengguna dapat memilih dan menampilkan data statistik pada bulan apa saja secara spesifik (misal *April 2026*, *Maret 2026*, *Februari 2026*, atau *Januari 2026*).
  - Pilihan bulan secara otomatis memperbarui seluruh 4 Kartu KPI (*Total Hasil Rekonsiliasi*, *Growth vs bulan lalu*, *Total SSL*, *Penghematan Dedup*, *Statistik Mutasi*), grafik *Doughnut* komposisi OLO, serta tabel *Leaderboard* per operator secara real-time tanpa latensi.

---

## 📁 Daftar File yang Dimodifikasi
- `app.py`: Penyempurnaan rute dan integrasi multi-file upload serta histori.
- `service/reconciliation.py` & `infrastructure/excel_reader.py`: Peningkatan logika pengolahan data OLO dan dukungan multi-sheet / multi-file.
- `templates/index.html`: Pembaruan struktur tata letak UI, navigasi sidebar, avatar Top Bar (`Admin`), input search/filter histori, dan kelas tombol aksi.
- `static/css/style.css`: Implementasi *Telkom Enterprise Design System*, *glassmorphism*, *micro-animations*, perbaikan kontras teks tombol, serta diferensiasi warna tombol aksi tabel.
- `static/js/main.js`: Logika interaktif filter/search riwayat, penanganan *multi-upload*, konfigurasi warna grafik *Chart.js* (Crimson & Slate), serta pelepasan style inline pada tombol aksi tabel.
- `word_helper.py`: Penyesuaian pendukung pembuatan dokumen Berita Acara.

---

## ✅ Checklist Verifikasi
- [x] Test multi-upload file Excel di menu Otomasi Laporan.
- [x] Validasi fungsi pencarian (*search*) dan penyaringan (*filter*) di tabel History Laporan.
- [x] Verifikasi kontras teks tombol utama (`Mulai Pengolahan`) berwarna putih pada mode *enabled* dan *disabled*.
- [x] Pastikan warna ketiga ikon aksi pada tabel History berbeda (Hijau untuk Lihat, Biru untuk Unduh, Merah untuk Hapus).
- [x] Verifikasi fitur Sticky Sidebar statis saat scroll ke bawah.
- [x] Verifikasi filter pemilihan bulan pada Dashboard Live Analytics.
- [x] Pemeriksaan sintaks Python (`py_compile`) dan responsivitas antarmuka.
