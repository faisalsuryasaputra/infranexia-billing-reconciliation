# Catatan Rilis & Ringkasan Penggabungan (Release v2.0.0)

**Repositori**: [github.com/faisalsuryasaputra/website-generate-tif](https://github.com/faisalsuryasaputra/website-generate-tif)  
**Branch Utama**: `main`  
**Tag Rilis**: `v2.0.0`  
**Pengembang**: Faisal Surya Saputra (Sales Support & Commercial Kalimantan Area 4)

---

## 🌟 Ikhtisar Rilis (Release Highlights)

### 1. ☁️ Database Full Cloud (Supabase PostgreSQL)
- Seluruh data (150+ Master OLO, Pengaturan Pihak I & II, Riwayat Laporan) telah bermigrasi 100% ke Cloud PostgreSQL di Supabase.
- **Penyimpanan BLOB Database**: 11 template Word (`.docx`) dan 8 file output (`.xlsx` & `.zip`) tersimpan secara biner di database, menghilangkan ketergantungan pada disk lokal.

### 2. 🛡️ Keamanan Sistem Enterprise (Security Hardening)
- **CSRF Protection**: Form login dilindungi token CSRF via `Flask-WTF`.
- **Rate Limiting**: Pencegahan serangan brute-force dengan `Flask-Limiter`.
- **Sanitasi Anti-XSS**: Semua input pengguna difilter dari tag HTML dan karakter berbahaya.
- **Validasi Magic Bytes**: Integritas berkas upload `.xlsx` dan `.docx` diverifikasi otomatis sebelum diproses.
- **Security Audit Trail**: Log keamanan otomatis tercatat di `data/security_audit.log`.

### 3. ⚡ Optimasi Performa Ekstrem (Sub-Detik)
- **In-Memory Caching (`infrastructure/cache.py`)**: Respon API dipercepat hingga **40x lebih cepat** (< 450 ms).
- **Eliminasi N+1 Query**: Query berulang dalam loop 150 OLO telah dihilangkan sepenuhnya.

### 4. 🎨 Pembaruan Antarmuka & UX
- **Struktur 3 Section Template BA**: Form konfigurasi terbagi rapi menjadi (I) Data Projek, (II) Pihak 1, (III) Pihak 2.
- **Tombol Aksi Tunggal**: Seluruh konfigurasi BA dapat disimpan sekaligus dengan satu tombol terpadu.
- **Dialog Minimalis**: Penggantian alert pop-up generik dengan modal konfirmasi bertema monokrom modern.

### 5. 👥 Dukungan Multi-Pengguna
- Arsitektur tersinkronisasi cloud mendukung penggunaan bersamaan oleh 2 orang atau lebih tanpa konflik.
