# scripts_and_tests/test_db_storage.py
import os
import sys
import io

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app
from infrastructure.models import BaTemplate, ReportFile, HistoryReport, MasterOlo, Pihak1Config
from service import ReconciliationService

def test_storage():
    with app.app_context():
        print("=== TEST DATABASE STORAGE ===")
        
        # 1. Check templates in DB
        templates = BaTemplate.query.all()
        print(f"[+] Total templates in DB: {len(templates)}")
        for t in templates:
            print(f"   - {t.olo_alias}: {t.filename} ({t.file_size} bytes, master={t.is_master})")
        
        assert len(templates) > 0, "No templates found in DB!"

        # 2. Check report files in DB
        reports = ReportFile.query.all()
        print(f"\n[+] Total report files in DB: {len(reports)}")
        for r in reports:
            print(f"   - {r.filename} ({r.file_type}, {r.size_bytes} bytes)")
        
        assert len(reports) > 0, "No report files found in DB!"

        # 3. Test generating BA for AULIANET from DB template
        excel_sample = os.path.join(BASE_DIR, "static", "history", "Hasil_TIF4_Januari_2026.xlsx")
        if os.path.exists(excel_sample):
            print("\n[+] Testing BA Generation for AULIANET using DB template...")
            out_dir = os.path.join(BASE_DIR, "static", "history")
            zip_path = ReconciliationService.generate_ba_for_report(
                excel_path=excel_sample,
                selected_olos=["AULIANET"],
                period_label="PERIODE PENAGIHAN FEBRUARI 2026 USAGE JANUARI 2026",
                out_dir=out_dir
            )
            print(f"[+] BA Generated successfully: {zip_path}")
            assert os.path.exists(zip_path), "Generated zip does not exist!"

        print("\n🎉 ALL DATABASE STORAGE TESTS PASSED SUCCESSFULLY!")

if __name__ == '__main__':
    test_storage()
