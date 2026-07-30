# service/history_service.py
# ==============================================================================
# CLEAN ARCHITECTURE: LAYER 2 - SERVICE LAYER (HISTORY & PERIOD MANAGEMENT)
# ==============================================================================
# File ini mengelola aturan bisnis terkait penyimpanan arsip riwayat laporan
# (seperti menemukan direktori history, mengurutkan arsip ZIP dari yang terbaru,
# dan mengambil arsip bulan sebelumnya/N-1 untuk komparasi mutasi).
# ==============================================================================

import os
import glob


class HistoryService:
    """
    Kelas layanan (service class) statis untuk memanajemen berkas riwayat rekonsiliasi.
    """

    @staticmethod
    def get_history_dir(app_static_folder="static"):
        """
        Mengembalikan path absolut/relatif direktori folder penyimpanan riwayat bulanan (static/history).
        
        Cara Kerja:
        1. Menggabungkan path folder static dengan sub-direktori 'history'.
        2. Jika folder 'history' belum ada di filesystem, buat direktori baru tersebut secara otomatis.
        
        Parameter:
            app_static_folder (str): Lokasi direktori statis aplikasi Flask (default: "static").
        
        Return:
            str: Path lengkap menuju folder history.
        """
        history_dir = os.path.join(app_static_folder, "history")
        if not os.path.exists(history_dir):
            os.makedirs(history_dir, exist_ok=True)
        return history_dir

    @staticmethod
    def get_all_history(history_dir):
        """
        Mengambil daftar seluruh berkas arsip ZIP riwayat ("Hasil_TIF4_*.zip") dari direktori history.
        
        Cara Kerja:
        1. Mengecek keberadaan direktori history. Jika tidak ada, kembalikan list kosong [].
        2. Menggunakan glob.glob() untuk mencari semua file dengan pola awalan 'Hasil_TIF4_' dan akhiran '.zip'.
        3. Mengurutkan hasil pencarian secara descending (reverse=True) berdasarkan nama/waktu (Terbaru -> Terlama).
        
        Parameter:
            history_dir (str): Path ke folder history.
        
        Return:
            list[str]: Daftar path file ZIP riwayat yang diurutkan dari terbaru.
        """
        if not os.path.exists(history_dir):
            return []
        # Cari semua file ZIP berawalan Hasil_TIF4_ dan urutkan terbalik (terbaru di index 0)
        zip_files = sorted(glob.glob(os.path.join(history_dir, "Hasil_TIF4_*.zip")), reverse=True)
        return zip_files

    @staticmethod
    def find_latest_history_path(history_dir):
        """
        Mencari file riwayat N-1 terbaru untuk digunakan sebagai acuan proses rekonsiliasi bulan berjalan.
        
        Cara Kerja:
        1. Memanggil get_all_history(history_dir) untuk mendapatkan daftar file ZIP yang diurutkan.
        2. Mengambil elemen pertama (index 0) jika list tidak kosong, karena index 0 adalah arsip paling baru.
        
        Parameter:
            history_dir (str): Path ke folder history.
        
        Return:
            Optional[str]: Path file ZIP N-1 terbaru, atau None jika belum ada riwayat sama sekali.
        """
        zip_files = HistoryService.get_all_history(history_dir)
        return zip_files[0] if zip_files else None

