# scripts_and_tests/migrate_disk_to_db.py
import os
import sys
import re

# Add project root to sys.path
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import app
from infrastructure.database import db
from infrastructure.models import BaTemplate, ReportFile, HistoryReport, MasterOlo, Pihak1Config

def migrate_all_to_db():
    print("=" * 60)
    print("MIGRASI DATA DAN DOKUMEN DISK KE DATABASE")
    print("=" * 60)

    with app.app_context():
        # 1. Create tables if not exist
        db.create_all()
        print("[+] Tabel database (ba_templates, report_files, dll) siap.")

        # 2. Migrasi Template BA dari folder templates/
        templates_dir = os.path.join(BASE_DIR, "templates")
        tpl_count = 0
        if os.path.exists(templates_dir):
            for f in os.listdir(templates_dir):
                if f.endswith('.docx') and not f.startswith('~$') and not f.startswith('TEST_'):
                    f_path = os.path.join(templates_dir, f)
                    with open(f_path, 'rb') as fp:
                        content = fp.read()
                    
                    is_master = (f == 'MASTER_BA_TEMPLATE.docx')
                    if is_master:
                        alias = 'MASTER'
                    else:
                        match = re.search(r'TIF4_BA-REKON_([A-Za-z0-9_]+)_TEMPLATE\.docx', f, re.IGNORECASE)
                        alias = match.group(1).upper() if match else f.replace('.docx', '').upper()

                    existing = BaTemplate.query.filter_by(olo_alias=alias).first()
                    if existing:
                        existing.filename = f
                        existing.file_content = content
                        existing.file_size = len(content)
                        existing.is_master = is_master
                    else:
                        new_tpl = BaTemplate(
                            olo_alias=alias,
                            filename=f,
                            file_content=content,
                            file_size=len(content),
                            is_master=is_master
                        )
                        db.session.add(new_tpl)
                    tpl_count += 1
            db.session.commit()
            print(f"[+] Berhasil memigrasikan {tpl_count} Template Word (.docx) ke database tabel 'ba_templates'.")

        # 3. Migrasi History Reports & Files dari folder static/history/
        history_dir = os.path.join(BASE_DIR, "static", "history")
        hist_count = 0
        file_count = 0
        if os.path.exists(history_dir):
            for f in os.listdir(history_dir):
                if (f.endswith('.xlsx') or f.endswith('.zip')) and not f.startswith('~$'):
                    f_path = os.path.join(history_dir, f)
                    with open(f_path, 'rb') as fp:
                        content = fp.read()

                    ftype = 'zip' if f.endswith('.zip') else 'xlsx'
                    fsize = len(content)

                    # Check or create HistoryReport
                    report = HistoryReport.query.filter_by(filename=f).first()
                    if not report:
                        report = HistoryReport(
                            filename=f,
                            period_label=f.replace('.xlsx', '').replace('.zip', ''),
                            file_type=ftype,
                            size_bytes=fsize,
                            summary_data={}
                        )
                        db.session.add(report)
                        db.session.flush()
                        hist_count += 1

                    # Check or create ReportFile
                    rf = ReportFile.query.filter_by(filename=f).first()
                    if rf:
                        rf.file_content = content
                        rf.size_bytes = fsize
                        rf.history_report_id = report.id
                    else:
                        rf = ReportFile(
                            filename=f,
                            file_type=ftype,
                            file_content=content,
                            size_bytes=fsize,
                            history_report_id=report.id
                        )
                        db.session.add(rf)
                    file_count += 1

            db.session.commit()
            print(f"[+] Berhasil memigrasikan {file_count} Berkas Laporan (.xlsx & .zip) ke database tabel 'report_files'.")

        print("=" * 60)
        print("🎉 SELURUH DATA & BERKAS BERHASIL DISIMPAN KE DATABASE!")
        print("=" * 60)

if __name__ == '__main__':
    migrate_all_to_db()
