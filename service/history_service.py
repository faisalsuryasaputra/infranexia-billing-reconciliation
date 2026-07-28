# service/history_service.py
# Clean Architecture: Layer 2 - Service (History & Period Management Rules)
import os
import glob


class HistoryService:
    @staticmethod
    def get_history_dir(app_static_folder="static"):
        """
        Mengembalikan path folder penyimpanan riwayat bulanan (static/history).
        """
        history_dir = os.path.join(app_static_folder, "history")
        if not os.path.exists(history_dir):
            os.makedirs(history_dir, exist_ok=True)
        return history_dir

    @staticmethod
    def get_all_history(history_dir):
        """
        Mengambil daftar seluruh riwayat (file .zip dan metadata .json) tanpa batasan jumlah file.
        """
        if not os.path.exists(history_dir):
            return []
        zip_files = sorted(glob.glob(os.path.join(history_dir, "Hasil_TIF4_*.zip")), reverse=True)
        return zip_files

    @staticmethod
    def find_latest_history_path(history_dir):
        """
        Mencari file riwayat N-1 terbaru untuk proses rekonsiliasi bulan berjalan.
        """
        zip_files = HistoryService.get_all_history(history_dir)
        return zip_files[0] if zip_files else None
