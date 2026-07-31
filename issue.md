# [FEATURE & ARCHITECTURE] Integrasi Sistem AI Agent Skills (`.agents/skills`) untuk Standardisasi Desain, Anti-AI-Slop, & Kualitas Kode Enterprise

## 📋 Deskripsi Singkat
Issue ini mendokumentasikan penambahan dan integrasi **15 AI Agent Skills** ke dalam repositori pada direktori `.agents/skills/`. Integrasi ini bertujuan untuk memberikan panduan, aturan, serta kapabilitas khusus bagi AI coding assistant dalam mengembangkan antarmuka (UI/UX), arsitektur sistem, sintaks kode tanpa *placeholder*, hingga standardisasi identitas visual korporat Telkom InfraNexia yang premium dan anti-*AI slop*.

---

## 🚀 Daftar AI Agent Skills yang Ditambahkan

### 1. 🎨 UI/UX & Design Systems
- **`design-taste-frontend`**: Panduan *anti-slop frontend* untuk pembangunan landing page, aplikasi web, dan *redesign* yang konsisten dengan sistem desain nyata.
- **`design-taste-frontend-v1`**: Versi preserved dari v1 taste skill untuk kompatibilitas ke belakang.
- **`high-end-visual-design`**: Standardisasi desain ala agensi kelas atas (tipografi premium, *spacing*, bayangan berganda, kartu melengkung, serta animasi halus).
- **`minimalist-ui`**: Desain bersih bergaya editorial dengan palet monokrom hangat, kontras tipografi, dan *bento grid*.
- **`industrial-brutalist-ui`**: Antarmuka bertema mekanikal dan terminal militer untuk dasbor data padat.
- **`stitch-design-taste`**: Sistem desain semantik untuk Google Stitch yang mengenerasi panduan `DESIGN.md`.

### 2. ⚡ Kualitas Kode & Anti-AI-Slop
- **`full-output-enforcement`**: Melarang penggunaan *placeholder* (seperti `// TODO` atau kode terpotong), memaksakan keluaran kode utuh dan siap pakai.
- **`no-ai-slop`**: Menghilangkan pola penulisan generik khas AI agar bahasa dan pesan terasa lebih alami dan langsung.
- **`redesign-existing-projects`**: Panduan *upgrade* aplikasi eksisting ke standar UI agensi premium tanpa merusak fungsionalitas utama backend.

### 3. 🖼️ Generasi Visual, Image-to-Code, & Visual Identity
- **`brandkit`**: Pembuatan papan panduan merek, identitas visual, dan sistem logo korporat yang minimalis dan sinematik.
- **`image-to-code`**: Analisis gambar desain dan konversi presisi dari gambar ke kode antarmuka web.
- **`imagegen-frontend-web`**: Pengarahan gambar landing page dan elemen visual per seksi secara konsisten.
- **`imagegen-frontend-mobile`**: Pengarahan konsep layar aplikasi *mobile-native* (iOS/Android).
- **`gpt-taste`**: Perancangan struktur tata letak AIDA, tipografi editorial lebar, dan *micro-animation* tingkat tinggi.
- **`hallmark`**: Skill audit dan ekstraksi desain dari URL/screenshot untuk rekonstruksi tampilan yang konsisten.

---

## 📁 Struktur Direktori Tambahan
- `.agents/skills/`
  - `brandkit/SKILL.md`
  - `design-taste-frontend/SKILL.md`
  - `design-taste-frontend-v1/SKILL.md`
  - `full-output-enforcement/SKILL.md`
  - `gpt-taste/SKILL.md`
  - `hallmark/SKILL.md`
  - `high-end-visual-design/SKILL.md`
  - `image-to-code/SKILL.md`
  - `imagegen-frontend-mobile/SKILL.md`
  - `imagegen-frontend-web/SKILL.md`
  - `industrial-brutalist-ui/SKILL.md`
  - `minimalist-ui/SKILL.md`
  - `no-ai-slop/SKILL.md`
  - `redesign-existing-projects/SKILL.md`
  - `stitch-design-taste/SKILL.md`

---

## ✅ Manfaat Integrasi
1. **Konsistensi Visual**: Mencegah tampilan antarmuka terlihat generik atau murah.
2. **Kualitas Kode**: Memastikan AI selalu menghasilkan kode lengkap (*unabridged*) tanpa bagian yang terpotong.
3. **Efisiensi Pengembangan**: Mempercepat proses iterasi fitur baru, *redesign*, serta otomatisasi pembuatan dokumen Berita Acara (BA) dan Rekonsiliasi TIF-4.

---

# [FEATURE & ARCHITECTURE] Pengelolaan Master Data Mitra OLO Terpadu (Non-IT Friendly) via GUI Web & Storage JSON

## 📋 Deskripsi Singkat
Issue ini mendokumentasikan penambahan fitur **Kelola Master Data Mitra OLO** berbasis antarmuka website (GUI) yang memfasilitasi pengguna non-IT untuk mengelola daftar mitra OLO, menentukan wilayah operasional (**KALIMANTAN** vs **KTI**), nomor kontrak Berita Acara (BA), dan nomor rekening secara mandiri tanpa perlu mengubah kode sumber Python.

---

## 🎯 Masalah & Latar Belakang
- **Masalah Pengelompokan Wilayah**: Sebelumnya, 10 OLO Existing dikodekan (*hardcoded*) sebagai `KALIMANTAN` dan OLO baru di luar 10 OLO tersebut secara otomatis ter-fallback ke `KTI`.
- **Keterbatasan Pengguna Non-IT**: Pengguna operasional dari divisi Sales Support & Commercial tidak memiliki akses atau latar belakang pemrograman untuk mengedit file kode Python saat terjadi penambahan atau perubahan wilayah kerja mitra OLO baru.

---

## 🚀 Solusi & Arsitektur yang Diterapkan

### 1. Persistent Data Store (`data/olo_master.json`)
Penyimpanan file konfigurasi JSON terpusat yang menyimpan 21 data OLO default (10 OLO Kalimantan Existing & 11 OLO KTI) beserta metadata kontrak, rekening account, dan nama alias.

### 2. Dynamic Domain Engine (`domain/constants.py`)
- Memperbarui fungsi `get_olo_info()` dan `get_olo_area()` untuk membaca data dari `data/olo_master.json` secara dinamis.
- Hasil rekonsiliasi Excel, pengelompokan wilayah, leaderboard, serta pembuatan dokumen Berita Acara (BA) secara otomatis menyesuaikan dengan data OLO terdaftar.

### 3. REST API Endpoints (`app.py`)
- `GET /api/olos`: Mengambil seluruh daftar Master OLO terdaftar.
- `POST /api/olos`: Menambah OLO baru atau memperbarui wilayah/kontrak OLO yang ada.
- `DELETE /api/olos/<name>`: Menghapus entri OLO dari master data.

### 4. Interactive Web UI (`templates/index.html` & `static/js/main.js`)
- Menu sidebar **"Kelola OLO"**.
- Modal popup interaktif `#olo-master-modal` dengan form tambah OLO, tabel daftar OLO dengan badge warna khas wilayah (`KALIMANTAN` vs `KTI`), fitur *live search*, serta aksi **Edit** dan **Hapus**.

---

## ✅ Manfaat Fungsional
1. **Otonomi Operasional Tim Non-IT**: Penambahan dan penyesuaian wilayah OLO dapat dilakukan 100% dari browser web.
2. **Kesesuaian Otomatisasi BA & Excel**: OLO baru asal Kalimantan yang ditambahkan di web akan otomatis di-generatekan Berita Acara DOCX/PDF lengkap dengan nomor kontraknya.
3. **Fleksibilitas Jangka Panjang**: Mendukung pertumbuhan kemitraan OLO baru Telkom InfraNexia di masa mendatang tanpa *code churn*.
