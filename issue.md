# [ENGINEERING WIKI & LOGIC SPECIFICATION] Arsitektur Sistem, Logika Fitur, & Panduan Pengembang (Telkom InfraNexia TIF-4)

Dokumen ini berfungsi sebagai **Engineering Wiki & Spesifikasi Rekayasa Teknikal** bagi para pengembang (*developers / software engineers*) yang akan memelihara, mengembangkan, atau melakukan audit pada kode repositori **Telkom InfraNexia TIF-4 Billing Reconciliation & Automation System**.

---

## 1. 🏗️ Prinsip Arsitektur (Clean Architecture 4-Layer)

Sistem ini menerapkan **Clean Architecture (4 Layer)** untuk menjamin keterpisahan kode (*Separation of Concerns*), kemudahan pengujian, dan skalabilitas jangka panjang.

```mermaid
flowchart TD
    subgraph Layer1 [Layer 1: Presentation Layer]
        A[app.py - Flask Web Controller]
        B[templates/index.html & static/js/main.js]
    end
    
    subgraph Layer2 [Layer 2: Application / Service Layer]
        C[service/reconciliation.py - ReconciliationService]
        D[service/analytics_service.py - AnalyticsService & Self-Healing]
        E[service/history_service.py - HistoryService]
    end
    
    subgraph Layer3 [Layer 3: Core Domain Layer]
        F[domain/constants.py - Master Data Loader & Business Rules]
        G[domain/models.py - Domain Entities]
    end
    
    subgraph Layer4 [Layer 4: Infrastructure Layer]
        H[infrastructure/excel_reader.py - Calamine/Openpyxl Engine]
        I[infrastructure/excel_writer.py - Excel Layout Builder]
        J[infrastructure/doc_generator.py - DocxTemplate Engine]
        K[infrastructure/word_helper.py - Table & Landscape Helper]
        L[infrastructure/history_repo.py - N-1 Archive Reader]
    end
    
    A --> C & D & E
    C & D & E --> F & G
    C --> H & I & J & L
    J --> K
```

---

## 2. ⚡ Spesifikasi & Logic Detil Setiap Fitur Utama

### 2.1 Logic Pipeline Rekonsiliasi Excel (`service/reconciliation.py`)
* **Deduplikasi SID**:
  - Mengelompokkan baris berdasarkan `SID` dan `OLO`.
  - Jika menemukan duplikat SID pada bulan yang sama, baris dengan nominal tagihan terbesar dipertahankan, sedangkan baris duplikat dibuang (*dropped*) dan dicatat jumlahnya untuk menghitung *Efisiensi Deduplikasi*.
* **Evaluasi Mutasi Bulan $N-1$**:
  - Membaca arsip data bulan sebelumnya ($N-1$) dari `infrastructure/history_repo.py`.
  - **Layanan Existing**: Jika `SID` ditemukan pada arsip $N-1$, baris diklasifikasikan sebagai *Existing*. Aturan bisnis: *Nilai OTC di-override menjadi Rp 0*, sedangkan nilai MRC mengikuti riwayat.
  - **Penambahan SSL Baru (AO)**: Jika `SID` tidak ada di arsip $N-1$, diklasifikasikan sebagai *Layanan Baru (AO)*.
  - **Upgrade / Downgrade**: Membandingkan MRC berjalan terhadap MRC bulan $N-1$. Jika `MRC_now > MRC_prev`, dicatat sebagai *Upgrade*. Jika `MRC_now < MRC_prev`, dicatat sebagai *Downgrade*.
  - **Deaktivasi / Cabut**: `SID` yang ada di bulan $N-1$ namun hilang di bulan berjalan dicatat sebagai *Cabut*.

---

### 2.2 Logic Dashboard Analytics Multi-Filter (`service/analytics_service.py`)
* **Multi-Filter Periode & Sub-Area**:
  - Periode Rekonsiliasi (Bulan Terkini atau Total Semua Periode).
  - Area Operasional (`ALL`, `KALIMANTAN`, `KTI`).
  - Ketika filter Area diset ke `KALIMANTAN` atau `KTI`, frontend (`static/js/main.js`) memfilter `per_olo` items secara instan dan merender ulang 4 Stat Cards, 3 Grafik Interaktif (Line Chart, Doughnut Chart, Bar Chart), dan Tabel Leaderboard OLO.

---

## 4. OLO Auto-Discovery & Dynamic Master Workflow

Sistem sekarang memiliki mekanisme **Dynamic OLO Master Management**:
  1. `domain/constants.py` membaca master OLO secara langsung dari database (`master_olo` table).
  2. Saat file Excel diolah atau di-inspect, sistem mendeteksi nama-nama sheet/kolom OLO.
  3. Jika ada mitra OLO yang belum terdaftar di tabel `master_olo`, sistem **secara otomatis mendaftarkannya** (nama dinormalisasi; karakter selain huruf/angka/tanda baca nama perusahaan dibuang) ke database dengan status `PENDING_REVIEW` dan Area `-`.
  4. Pengguna/Admin dapat mengklik tombol **Kelola OLO** di navbar web UI.
  5. Banner notifikasi kuning `⚠️ Terdapat N Mitra OLO baru terdeteksi dari Excel yang memerlukan penentuan Area & Kontrak` muncul di web modal **Kelola OLO**.
  6. Ketika Admin menyimpan Area (**KALIMANTAN** / **KTI**), `status` OLO otomatis diubah menjadi `"VERIFIED"`.

---

### 2.4 Logic Universal Master BA Template System (`infrastructure/doc_generator.py`)
* **Fallback Template Otomatis**:
  - Saat menerbitkan Berita Acara (BA), `doc_generator.py` memeriksa apakah file `TIF4_BA-REKON_<ALIAS>_TEMPLATE.docx` ada untuk OLO tersebut (digunakan oleh 10 OLO Kalimantan existing).
  - Jika file template khusus **tidak ditemukan** (untuk OLO baru ke-11, ke-12, dst.), sistem secara otomatis beralih menggunakan **`ba_templates/MASTER_BA_TEMPLATE.docx`**.
* **Dynamic Variable Injection (`docxtpl`)**:
  - Menyuntikkan variabel terpusat:
    - `PIHAK1_*`: Nama, Jabatan, Perusahaan, Alamat Pejabat Telkom (diambil dari `data/pihak1_config.json`).
    - `PIHAK2_*`: Nama Pejabat OLO, Jabatan, Nama PT, Alamat Kantor (diambil dari `data/olo_master.json`).
    - `NOMOR_KONTRAK` & `CUSTOMER_ACCOUNT`: Diambil dari `data/olo_master.json`.
    - `TANGGAL_SENIN_PERTAMA`: Hitungan otomatis hari Senin pertama bulan penagihan.
  - Memanggil `replace_dates_in_doc` untuk merender kalimat hari/tanggal resmi dan `append_excel_layout_to_docx` untuk menyuntikkan tabel rincian layanan landscape.

---

### 2.5 Logic Penyimpanan & Penghapusan Riwayat (`infrastructure/report_storage.py`)
* **Satu sumber kebenaran**:
  - Setiap hasil rekonsiliasi (.xlsx) dan paket BA (.zip) disimpan ke database (`report_files` BLOB + `history_reports` metadata) sekaligus ke `static/history/` sebagai cache lokal.
  - Bila berkas hilang dari disk (mis. container baru), `materialize()` memulihkannya dari database; acuan bulan $N-1$ dicari dengan cara yang sama.
* **Penghapusan berpasangan**:
  - `DELETE /api/history/delete/<nama>` memvalidasi nama file, lalu menghapus semua berkas dengan *basename* yang persis sama (`.xlsx`, `.zip`, `.json`, ...) dari disk dan database (termasuk BLOB).
  - Frontend memanggil `loadLiveAnalytics()`, sehingga Dashboard langsung ter-update tanpa perlu *refresh* browser.

---

## 3. 🎨 Integrasi Sistem AI Agent Skills (`.agents/skills/`)

Repositori ini terintegrasi dengan **15 AI Agent Skills** pada folder `.agents/skills/` untuk menjamin kualitas antarmuka dan kode enterprise:

1. **`design-taste-frontend`**: Standardisasi desain anti-*AI-slop* untuk UI landing page & dasbor.
2. **`high-end-visual-design`**: Penggunaan tipografi modern, *shadows*, dan bayangan berganda ala agensi kelas atas.
3. **`minimalist-ui`**: Desain editorial bersih dengan kontras tipografi tinggi dan layout *bento grid*.
4. **`industrial-brutalist-ui`**: Antarmuka mekanikal padat untuk visualisasi data teknis.
5. **`stitch-design-taste`**: Sistem desain semantik untuk Google Stitch.
6. **`full-output-enforcement`**: Melarang penggunaan *placeholder* (`// TODO`), mewajibkan kode utuh.
7. **`no-ai-slop`**: Menghilangkan pola penulisan generik AI agar pesan terasa alami.
8. **`redesign-existing-projects`**: Panduan *upgrade* UI aplikasi tanpa merusak fungsionalitas backend.
9. **`brandkit`**: Pembuatan papan panduan merek dan identitas visual korporat Telkom InfraNexia.
10. **`image-to-code`**: Ekstraksi dan konversi presisi dari gambar desain ke kode HTML/CSS.
11. **`imagegen-frontend-web`**: Pengarahan elemen visual landing page per seksi.
12. **`imagegen-frontend-mobile`**: Pengarahan konsep layar *mobile-native* (iOS/Android).
13. **`gpt-taste`**: Perancangan struktur AIDA, tipografi lebar, dan *micro-animation* GSAP.
14. **`hallmark`**: Skill audit dan rekonstruksi tampilan dari URL/screenshot.
15. **`design-taste-frontend-v1`**: Versi v1 skill desain untuk kompatibilitas ke belakang.

---

*Spesifikasi Rekayasa Teknikal ini disusun untuk memastikan pemeliharaan dan pengawasan kode Telkom InfraNexia TIF-4 berjalan sesuai standar enterprise.*  
*Lead Architect & Author: **Faisal Surya Saputra - Divisi Sales Support Kalimantan Area 4**.*
