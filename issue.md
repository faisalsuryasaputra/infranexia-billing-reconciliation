# Laporan Analisis & Catatan Isu (Issue Log): Logika Mutasi (Upgrade, Downgrade, Delete / Cabut)
**Project**: Web Generate TIF-4 (Telkom Infranexia - Billing Reconciliation System)  
**Tanggal Update**: 28 Juli 2026  

---

## 1. Ringkasan Eksekutif

Dokumen ini mendeskripsikan arsitektur logika pemrosesan mutasi layanan—khususnya **Upgrade**, **Downgrade**, dan **Delete/Cabut (Deaktivasi)**—pada sistem otomatisasi rekonsiliasi TIF-4. Selain menjelaskan alur kerja saat ini (*current state*), dokumen ini juga menguraikan potensi isu (*edge cases*), keterbatasan logika eksisting, serta rekomendasi solusi teknis untuk peningkatan akurasi data.

> [!NOTE]
> Sistem saat ini bekerja secara **file-based** tanpa server database terpisah, di mana perbandingan mutasi didasarkan pada pencocokan data mentah bulan berjalan (**N**) dengan file riwayat arsip bulan sebelumnya (**N-1**) yang tersimpan di `static/history/`.

---

## 2. Logika Mutasi Saat Ini (Current Implementation Logic)

Dalam implementasi di [`kode.py`](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/kode.py), setiap baris layanan pada sheet OLO dievaluasi berdasarkan kunci utama **`NO INTERNET` (SID)**.

```mermaid
flowchart TD
    A[Baris Data Mentah Bulan N] --> B{Apakah SID ada di History N-1?}
    B -- Tidak --> C[Layanan Baru / AO]
    C --> C1[Label: 'Baru']
    B -- Ya --> D[Layanan Existing]
    D --> E{Apakah Nilai Tagihan == 0?}
    E -- Ya --> F[Label: 'Cek Manual Rp 0']
    E -- Tidak --> G{Bandingkan Tagihan N vs Sub-Total N-1}
    G -- "Tagihan N > Sub-Total N-1" --> H[Label: 'Upgrade']
    G -- "Tagihan N < Sub-Total N-1" --> I[Label: 'Downgrade']
    G -- "Tagihan N == Sub-Total N-1" --> J[Label: 'Tetap / Normal']
```

### 2.1 Rincian Logika Klasifikasi
| Jenis Mutasi | Kunci Kondisi di `kode.py` | Penjelasan Alur Kerja |
| :--- | :--- | :--- |
| **AO / Layanan Baru** | `TIPE LAYANAN == "Layanan Baru"` | SID tidak ditemukan pada file riwayat N-1. Masuk ke **Tabel B (Baru/AO)** pada sheet Excel. |
| **Upgrade** | `tagihan > hist_total` | SID ada di riwayat N-1, dan nominal `NILAI TAGIHAN` bulan berjalan lebih besar dari `SUB_TOTAL` bulan lalu. |
| **Downgrade** | `tagihan < hist_total` *(dan > 0)* | SID ada di riwayat N-1, dan nominal `NILAI TAGIHAN` bulan berjalan lebih kecil dari `SUB_TOTAL` bulan lalu. |
| **Cabut / Deaktivasi (Delete)** | `NILAI TAGIHAN == 0` *(Kondisional)* | Saat ini layanan dengan tagihan Rp 0 tidak langsung dilabeli `"Cabut"`, melainkan diberi label `"Cek Manual (Rp 0)"` agar dapat dikonfirmasi oleh rekonsiliator. |

---

## 3. Daftar Isu & Analisis Keterbatasan (Issue Analysis)

### Issue #1: *Silent Deletion* (Layanan Hilang Total dari File Mentah Bulan Berjalan)
- **Status**: `OPEN` (Need Enhancement)
- **Deskripsi**:
  Saat ini, loop pemrosesan utama hanya mengiterasi baris yang **hadir** pada file Excel mentah bulan berjalan (`df.iterrows()`).
- **Dampak / Edge Case**:
  Jika sebuah SID aktif di bulan N-1, namun di bulan N layanan tersebut dicabut total sehingga **tidak tercantum sama sekali di file Excel mentah**, layanan tersebut tidak terdeteksi oleh sistem. Akibatnya, pada ringkasan JSON nilai `deactivate: 0` dan tidak terdata di tabel mutasi.
- **Rekomendasi Perbaikan**:
  Menambahkan tahap rekonsiliasi terbalik (*reverse lookup / set difference*) setelah pemrosesan sheet selesai:
  $$\text{SID}_{\text{cabut}} = \text{SID}_{\text{history N-1}} - \text{SID}_{\text{current N}}$$
  SID yang masuk dalam daftar $\text{SID}_{\text{cabut}}$ harus ditambahkan secara otomatis ke bagian **Daftar Layanan Mutasi (Upgrade/Downgrade/Cabut)** dengan status **"Cabut"**.

---

### Issue #2: *False Positive* Upgrade/Downgrade Akibat Prorata, Restitusi, atau Promo
- **Status**: `OPEN` (Logic Refinement)
- **Deskripsi**:
  Logika mutasi eksisting hanya membandingkan angka **`NILAI TAGIHAN` vs `SUB_TOTAL`** history N-1 ([kode.py:L739-L742](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/kode.py#L739-L742)).
- **Dampak / Edge Case**:
  - Jika bulan N-1 pelanggan terkena tagihan prorata (karena baru aktif pertengahan bulan), lalu di bulan N membayar penuh (1 bulan normal), sistem akan menganggapnya sebagai **"Upgrade"**.
  - Sebaliknya, jika bulan N ada pemotongan restitusi/diskon sementara, sistem akan melabelinya sebagai **"Downgrade"**, padahal paket bandwidth/layanan tidak berubah.
- **Rekomendasi Perbaikan**:
  Selain membandingkan nilai akhir tagihan, tambahkan verifikasi lapis kedua pada kolom **`BIAYA BERLANGGANAN` (MRC Normal)** atau perbandingan kapasitas bandwidth (jika kolom kapasitas tersedia):
  - **True Upgrade**: `MRC_N > MRC_N1` (Tarif dasar bulanan naik).
  - **True Downgrade**: `MRC_N < MRC_N1` (Tarif dasar bulanan turun).
  - **Adjustment/Prorata**: `MRC_N == MRC_N1` namun `TAGIHAN_N != TAGIHAN_N1`.

---

### Issue #3: Ambiguitas Tagihan Rp 0 (Cabut vs Isolir Sementara)
- **Status**: `OPEN` (UI / Workflow Consideration)
- **Deskripsi**:
  Layanan dengan `NILAI TAGIHAN == 0` saat ini diberi label **`"Cek Manual (Rp 0)"`** ([kode.py:L735](file:///Users/faisalsuryasaputra/Desktop/MAGANG-TELKOM-INFRANEXIA/WEB%20GENERATE/kode.py#L735)).
- **Dampak / Edge Case**:
  Angka Rp 0 bisa berarti dua hal:
  1. Pelanggan telah **Cabut / Deaktif permanen**.
  2. Pelanggan sedang dalam masa **Isolir sementara** (suspended) atau mendapat bebas biaya 100%.
- **Rekomendasi Perbaikan**:
  1. Pertahankan label peringatan di Excel agar rekonsiliator tetap waspada.
  2. Pada tabel antarmuka web (Dasbor / Preview), sediakan tombol atau *dropdown filter* cepat agar pengguna bisa menandai baris Rp 0 tersebut sebagai **"Cabut"** atau **"Isolir"** sebelum mendownload hasil akhir.

---

### Issue #4: OLO Template Terlewat (*Skipped Templates*) — `RESOLVED`
- **Status**: `RESOLVED` (Commit `7243591`)
- **Deskripsi**:
  Sebelumnya, **TEENNET** dan **TIGA PILAR** tidak menghasilkan dokumen Word dan PDF karena ketidakcocokan urutan array `aliases` dengan nama file di folder `templates/`.
- **Penyelesaian**:
  Daftar alias pada `OLO_INFO_MAP` telah disesuaikan dan mekanisme pencarian template fallback (*reversed alias search*) telah diterapkan pada `kode.py`.

---

### Issue #5: Error Pembacaan Format Excel (`File is not a zip file`) — `RESOLVED`
- **Status**: `RESOLVED` (Commit `7243591`)
- **Deskripsi**:
  File upload `.xls` (OLE2 binary) yang disimpan sebagai `.xlsx` menyebabkan library `openpyxl` gagal membuka file.
- **Penyelesaian**:
  Ditambahkan pendeteksian format file otomatis berbasis *magic bytes* (`PK` vs `\xd0\xcf\x11\xe0`) di fungsi `get_excel_engine()` dengan dukungan engine ganda (`openpyxl` dan `python-calamine`).

---

## 4. Rencana Implementasi Perbaikan Lanjutan (Proposed Action Plan)

Jika disetujui, perbaikan untuk **Issue #1 (Silent Deletion)** dan **Issue #2 (True Upgrade/Downgrade via MRC)** dapat diimplementasikan dengan modifikasi berikut pada `kode.py`:

```python
# Contoh usulan logika untuk pemutakhiran di kode.py

def detect_mutation_status(row_n, hist_n1):
    """
    Menentukan status mutasi dengan akurasi lebih tinggi berdasarkan MRC dan Tagihan.
    """
    if not hist_n1:
        return "Baru"
        
    tagihan_n = pd.to_numeric(row_n.get("NILAI TAGIHAN", 0), errors='coerce') or 0
    if tagihan_n == 0:
        return "Cek Manual (Rp 0 / Potensi Cabut)"
        
    mrc_n = pd.to_numeric(row_n.get("BIAYA BERLANGGANAN", 0), errors='coerce') or 0
    mrc_n1 = pd.to_numeric(hist_n1.get("MRC", 0), errors='coerce') or 0
    
    # Prioritaskan perbandingan MRC Normal (Biaya Berlangganan)
    if mrc_n1 > 0 and mrc_n > 0:
        if mrc_n > mrc_n1:
            return "Upgrade"
        elif mrc_n < mrc_n1:
            return "Downgrade"
            
    # Fallback ke perbandingan total tagihan jika MRC tidak berubah
    total_n1 = pd.to_numeric(hist_n1.get("SUB_TOTAL", 0), errors='coerce') or 0
    if tagihan_n > total_n1:
        return "Upgrade (Adjustment/Prorata)"
    elif tagihan_n < total_n1:
        return "Downgrade (Adjustment/Restitusi)"
        
    return ""  # Normal / Tetap
```

> [!TIP]
> Dokumentasi ini dapat dijadikan referensi utama bagi pengembang maupun tim bisnis saat melakukan verifikasi hasil rekonsiliasi bulanan TIF-4.
