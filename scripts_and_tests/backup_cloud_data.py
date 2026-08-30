#!/usr/bin/env python3
"""
scripts_and_tests/backup_cloud_data.py
Enterprise Disaster Recovery & Cloud Data Backup Utility for Infranexia.
Exports all PostgreSQL Supabase Cloud records, metadata, Word templates (BLOB),
and Report files (BLOB) into a timestamped portable .zip archive.
"""

import os
import sys
import io
import json
import zipfile
from datetime import datetime

# Add project root to sys.path
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app import app
from infrastructure.database import db
from infrastructure.models import MasterOlo, Pihak1Config, User, BaTemplate, ReportFile, HistoryReport

def create_backup():
    print("=" * 70)
    print("  INFRANEXIA CLOUD DATA BACKUP & DISASTER RECOVERY UTILITY")
    print("=" * 70)

    with app.app_context():
        timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")
        backup_dir = os.path.join(PROJECT_ROOT, "backups")
        os.makedirs(backup_dir, exist_ok=True)
        backup_zip_path = os.path.join(backup_dir, f"infranexia_cloud_backup_{timestamp_str}.zip")

        print(f"[*] Target Archive: {backup_zip_path}")
        print(f"[*] Connecting to database...")

        with zipfile.ZipFile(backup_zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
            # 1. Backup Master OLOs
            olos = MasterOlo.query.all()
            olo_data = [o.to_dict() for o in olos]
            zf.writestr("metadata/master_olos.json", json.dumps(olo_data, indent=2, ensure_ascii=False))
            print(f" [+] Exported {len(olo_data)} Master OLO records.")

            # 2. Backup Pihak 1 Config
            p1 = Pihak1Config.query.first()
            p1_data = p1.to_dict() if p1 else {}
            zf.writestr("metadata/pihak1_config.json", json.dumps(p1_data, indent=2, ensure_ascii=False))
            print(f" [+] Exported Pihak I Pejabat Telkom configuration.")

            # 3. Backup Users (Sanitized metadata, no plaintext passwords)
            users = User.query.all()
            user_data = [{"id": u.id, "username": u.username, "password_hash": u.password_hash} for u in users]
            zf.writestr("metadata/users.json", json.dumps(user_data, indent=2))
            print(f" [+] Exported {len(user_data)} User credentials (bcrypt hashed).")

            # 4. Backup History Reports Metadata
            reports = HistoryReport.query.all()
            rep_data = [{
                "id": r.id,
                "filename": r.filename,
                "period_label": r.period_label,
                "file_type": r.file_type,
                "size_bytes": r.size_bytes,
                "summary_data": r.summary_data,
                "created_at": r.created_at.isoformat() if r.created_at else None
            } for r in reports]
            zf.writestr("metadata/history_reports.json", json.dumps(rep_data, indent=2, ensure_ascii=False))
            print(f" [+] Exported {len(rep_data)} History Report metadata records.")

            # 5. Backup Word Templates (BLOB)
            templates = BaTemplate.query.all()
            tpl_count = 0
            for tpl in templates:
                if tpl.file_content:
                    zf.writestr(f"templates_word/{tpl.filename}", tpl.file_content)
                    tpl_count += 1
            print(f" [+] Exported {tpl_count} Word Templates (.docx BLOBs).")

            # 6. Backup Stored Report Files (BLOB)
            report_files = ReportFile.query.all()
            rf_count = 0
            for rf in report_files:
                if rf.file_content:
                    zf.writestr(f"reports_files/{rf.filename}", rf.file_content)
                    rf_count += 1
            print(f" [+] Exported {rf_count} Output Report Files (.xlsx/.zip BLOBs).")

            # 7. Backup Manifest Info
            manifest = {
                "system": "Infranexia Revenue Intelligence & Billing Reconciliation",
                "version": "2.0.0",
                "backup_timestamp": timestamp_str,
                "created_at": datetime.utcnow().isoformat() + "Z",
                "stats": {
                    "master_olos_count": len(olo_data),
                    "templates_count": tpl_count,
                    "history_reports_count": len(rep_data),
                    "report_files_count": rf_count
                }
            }
            zf.writestr("manifest.json", json.dumps(manifest, indent=2))

        file_size_mb = os.path.getsize(backup_zip_path) / (1024 * 1024)
        print("=" * 70)
        print(f"✅ SUCCESS: Disaster Recovery Backup completed!")
        print(f"📦 Archive Size: {file_size_mb:.2f} MB")
        print(f"📍 Location: {backup_zip_path}")
        print("=" * 70)
        return backup_zip_path

if __name__ == "__main__":
    create_backup()
