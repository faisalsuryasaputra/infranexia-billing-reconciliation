# domain/models.py
# ==============================================================================
# CLEAN ARCHITECTURE: LAYER 1 - DOMAIN LAYER (MODELS & ENTITIES)
# ==============================================================================
# File ini berisi definisi struktur data inti (models) dan entitas bisnis.
# Layer ini bersifat independen (tidak bergantung pada database, Flask, atau library eksternal lainnya).
# Junior Programmer: Semua perubahan bentuk data utama (seperti struktur OLO atau hasil rekonsiliasi)
# harus didefinisikan terlebih dahulu di file ini.
# ==============================================================================

from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
from enum import Enum


class MutationType(str, Enum):
    """
    Enum untuk klasifikasi status mutasi pelanggan berulang (antara bulan N dan bulan N-1).
    - UPGRADE      : Nilai tagihan pelanggan naik dibanding bulan sebelumnya.
    - DOWNGRADE    : Nilai tagihan pelanggan turun dibanding bulan sebelumnya.
    - CABUT        : Pelanggan aktif di bulan lalu, tetapi sudah tidak ada di bulan ini.
    - BARU         : Pelanggan baru muncul di bulan ini (tidak ada di bulan lalu).
    - CEK_MANUAL_0 : Tagihan tercatat Rp 0 (memerlukan pengecekan manual oleh operator).
    - TETAP        : Tidak ada perubahan status/tagihan dari bulan lalu.
    """
    UPGRADE = "Upgrade"
    DOWNGRADE = "Downgrade"
    CABUT = "Cabut"
    BARU = "Baru"
    CEK_MANUAL_0 = "Cek Manual (Rp 0)"
    TETAP = ""


@dataclass
class OLOInfo:
    """
    Struktur data untuk menyimpan detail administrasi mitra OLO (Other Licensed Operator).
    
    Atribut:
        kontrak (str): Nomor kontrak kerjasama TIF dengan mitra OLO.
        account (str): Nomor akun bank/finansial terkait mitra.
        aliases (List[str]): Daftar nama alternatif/alias OLO yang sering muncul dalam file raw Excel.
    """
    kontrak: str
    account: str
    # Menggunakan default_factory=list agar list kosong dibuat unik untuk setiap instance
    aliases: List[str] = field(default_factory=list)


@dataclass
class OLOSummary:
    """
    Struktur data untuk merangkum ringkasan hasil pengolahan per OLO (operator mitra).
    Digunakan saat menghasilkan laporan rekapitulasi pada Excel dan Berita Acara (Word/PDF).
    """
    sheet: str                     # Nama worksheet Excel yang didedikasikan untuk OLO ini
    record_existing: int = 0       # Jumlah record pelanggan aktif existing
    record_ao: int = 0             # Jumlah record Add-On (AO)
    upgrade: int = 0               # Jumlah pelanggan yang mengalami Upgrade layanan
    downgrade: int = 0             # Jumlah pelanggan yang mengalami Downgrade layanan
    deactivate: int = 0            # Jumlah pelanggan yang berhenti/cabut (deactivate)
    cell_otc_a: str = ""           # Referensi sel Excel untuk One-Time Charge (OTC) kawasan A
    cell_mrc_a: str = ""           # Referensi sel Excel untuk Monthly Recurring Charge (MRC) kawasan A
    cell_sub_a: str = ""           # Referensi sel Excel untuk Subtotal kawasan A
    cell_otc_b: str = ""           # Referensi sel Excel untuk OTC kawasan B
    cell_mrc_b: str = ""           # Referensi sel Excel untuk MRC kawasan B
    cell_sub_b: str = ""           # Referensi sel Excel untuk Subtotal kawasan B
    olo: str = ""                  # Nama standar OLO
    dropped: int = 0               # Jumlah baris duplikat yang di-drop saat proses deduplikasi

    def to_dict(self) -> Dict[str, Any]:
        """
        Mengubah object OLOSummary menjadi dictionary Python standar.
        Berguna untuk keperluan serialisasi JSON (misalnya dikirim sebagai response API Flask).
        """
        return {
            "sheet": self.sheet,
            "record_existing": self.record_existing,
            "record_ao": self.record_ao,
            "upgrade": self.upgrade,
            "downgrade": self.downgrade,
            "deactivate": self.deactivate,
            "cell_otc_a": self.cell_otc_a,
            "cell_mrc_a": self.cell_mrc_a,
            "cell_sub_a": self.cell_sub_a,
            "cell_otc_b": self.cell_otc_b,
            "cell_mrc_b": self.cell_mrc_b,
            "cell_sub_b": self.cell_sub_b,
            "olo": self.olo,
            "dropped": self.dropped,
        }


@dataclass
class ReconciliationSummary:
    """
    Struktur data gabungan untuk menampung ringkasan akhir proses rekonsiliasi seluruh OLO.
    
    Atribut:
        total_mentah (float): Total nilai tagihan kotor sebelum deduplikasi.
        total_setelah_dedup (float): Total nilai tagihan setelah record duplikat dibersihkan.
        total_hasil (float): Total nilai akhir yang dikalkulasi.
        per_olo (List[OLOSummary]): Daftar ringkasan spesifik untuk setiap OLO.
    """
    total_mentah: float = 0.0
    total_setelah_dedup: float = 0.0
    total_hasil: float = 0.0
    per_olo: List[OLOSummary] = field(default_factory=list)

    def to_dict(self) -> Dict[str, Any]:
        """
        Mengonversi seluruh summary beserta nested per_olo menjadi format dictionary
        agar kompatibel untuk diekspor ke JSON atau diparse oleh frontend JavaScript.
        """
        return {
            "total_mentah": self.total_mentah,
            "total_setelah_dedup": self.total_setelah_dedup,
            "total_hasil": self.total_hasil,
            # Mengubah semua elemen per_olo menjadi dict jika object tersebut memiliki metode to_dict()
            "per_olo": [item.to_dict() if hasattr(item, "to_dict") else item for item in self.per_olo],
        }

