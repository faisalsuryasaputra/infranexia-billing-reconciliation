# 📂 Pusat Dokumentasi Proyek Telkom InfraNexia (PRD & System Guides)
> **PT Telkom Infrastruktur Indonesia (TIF) • National Billing Reconciliation & BA Automation System**

Selamat datang di pusat dokumentasi resmi aplikasi **Telkom InfraNexia**. Di dalam direktori `prd/` ini, seluruh spesifikasi, panduan fitur visual, arsitektur database, dan dokumen referensi kontrak telah disusun secara terstruktur:

---

## 📑 Peta Dokumen Utama (Klik untuk Membuka):

| Dokumen | Deskripsi & Isi Dokumen | Format |
|:---|:---|:---:|
| 📘 [**DOKUMENTASI_SISTEM.md**](DOKUMENTASI_SISTEM.md) | **Panduan Master Teknis & Struktur Kode**: Penjelasan mendalam Clean Architecture 4-layer, tanggung jawab setiap folder/file, pipeline rekonsiliasi, dan panduan menjalankan aplikasi. | Markdown |
| 📑 [**PRD.md**](PRD.md) | **Product Requirement Document**: Latar belakang bisnis, analisis masalah penagihan wholesale, diagram ERD, skema fitur, dan roadmap pengembangan masa depan. | Markdown |
| 🖼️ [**FITUR_DAN_PANDUAN.md**](FITUR_DAN_PANDUAN.md) | **Katalog Fitur & Panduan Visual**: Bedah 11 fitur aplikasi lengkap dengan **12 gambar screenshot resolusi tinggi** dan penjelasan alur penggunaan per halaman. | Markdown + Screenshots |
| 🗄️ [**RELASI_ANTAR_TABEL.md**](RELASI_ANTAR_TABEL.md) | **Spesifikasi Basis Data & ERD**: Diagram relasi visual (ERD), kamus data lengkap (`users`, `master_olos`, `history_reports`), skema 4-tabel Excel, dan skrip DDL SQL PostgreSQL. | Markdown + ERD Image |
| ✨ [**erd_visualizer.html**](erd_visualizer.html) | **Visualizer Animasi Interaktif ERD**: Aplikasi web mandiri dengan animasi kartu 3D, glowing line, dan status koneksi live database (bisa dibuka langsung di browser). | Interactive HTML |
| 📂 [**adjustmen/**](adjustmen/) | **Arsip Kontrak Resmi**: 11 Dokumen PDF bertandatangan resmi Amandemen I PKS skema tarif baru Bitstream 2.0 per mitra OLO. | 12 Berkas PDF |
| 📸 [**screenshots/**](screenshots/) | **Repositori Gambar UI**: 13 Berkas gambar resolusi tinggi untuk seluruh modul antarmuka dan diagram visual ERD. | 13 Berkas PNG/SVG |

---

### 🚀 Menjalankan Aplikasi Secara Cepat:
```bash
# 1. Aktifkan Virtual Environment Python
source .venv/bin/activate

# 2. Jalankan Server Lokal
python app.py

# 3. Jalankan Test Suite (18/18 Unit Test)
pytest
```
