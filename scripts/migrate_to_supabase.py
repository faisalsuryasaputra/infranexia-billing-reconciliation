import os
import sys
import sqlite3
import json
from datetime import datetime
from dotenv import load_dotenv

PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)
from infrastructure.database import db
from infrastructure.models import User, MasterOlo, HistoryReport, Pihak1Config, BaTemplate, ReportFile
from app import app

load_dotenv()

def migrate():
    db_url = os.environ.get('DATABASE_URL')
    if not db_url or 'YOUR-PASSWORD' in db_url:
        print("[!] Mohon isi DATABASE_URL dengan password Supabase Anda di file .env terlebih dahulu.")
        return

    print(f"[*] Menghubungkan ke Supabase PostgreSQL...")
    with app.app_context():
        # Buat tabel di Supabase jika belum ada
        db.create_all()
        print("[+] Tabel di Supabase terverifikasi.")

        # Buka database SQLite lokal
        sqlite_path = os.path.join(PROJECT_ROOT, 'data', 'infranexia.db')
        if not os.path.exists(sqlite_path):
            print("[-] File SQLite data/infranexia.db tidak ditemukan.")
            return

        conn = sqlite3.connect(sqlite_path)
        conn.row_factory = sqlite3.Row
        cur = conn.cursor()

        # 1. Bersihkan & Migrasi Users
        User.query.delete()
        cur.execute("SELECT * FROM users")
        users = cur.fetchall()
        for u in users:
            new_u = User(
                id=u['id'],
                username=u['username'],
                password_hash=u['password_hash']
            )
            db.session.add(new_u)
        print(f"[+] Migrasi {len(users)} pengguna (Users) selesai.")

        # 2. Bersihkan & Migrasi Master OLO (Lengkap dengan aliases)
        MasterOlo.query.delete()
        cur.execute("SELECT * FROM master_olo")
        olos = cur.fetchall()
        for o in olos:
            aliases_val = None
            if o['aliases']:
                try:
                    aliases_val = json.loads(o['aliases']) if isinstance(o['aliases'], str) else o['aliases']
                except Exception:
                    aliases_val = []

            new_olo = MasterOlo(
                id=o['id'],
                name=o['name'],
                area=o['area'],
                kontrak=o['kontrak'],
                account=o['account'],
                aliases=aliases_val,
                status=o['status'],
                pihak2_nama=o['pihak2_nama'],
                pihak2_jabatan=o['pihak2_jabatan'],
                pihak2_perusahaan=o['pihak2_perusahaan'],
                pihak2_alamat=o['pihak2_alamat']
            )
            db.session.add(new_olo)
        print(f"[+] Migrasi {len(olos)} Master OLO selesai.")

        # 3. Bersihkan & Migrasi Pihak 1 Config
        Pihak1Config.query.delete()
        try:
            cur.execute("SELECT * FROM pihak1_config")
            p1_rows = cur.fetchall()
            for p in p1_rows:
                new_p1 = Pihak1Config(
                    id=p['id'],
                    nama=p['nama'],
                    jabatan=p['jabatan'],
                    perusahaan=p['perusahaan'],
                    alamat=p['alamat']
                )
                db.session.add(new_p1)
            print(f"[+] Migrasi {len(p1_rows)} Pihak I Config selesai.")
        except Exception as e:
            print(f"[-] Pihak 1 error: {e}")

        # 4. Bersihkan & Migrasi History Reports
        HistoryReport.query.delete()
        try:
            cur.execute("SELECT * FROM history_reports")
            reports = cur.fetchall()
            for r in reports:
                summary_val = None
                if r['summary_data']:
                    try:
                        summary_val = json.loads(r['summary_data']) if isinstance(r['summary_data'], str) else r['summary_data']
                    except Exception:
                        summary_val = {}

                new_r = HistoryReport(
                    id=r['id'],
                    filename=r['filename'],
                    period_label=r['period_label'],
                    file_type=r['file_type'],
                    size_bytes=r['size_bytes'],
                    summary_data=summary_val
                )
                db.session.add(new_r)
            print(f"[+] Migrasi {len(reports)} History Reports selesai.")
        except Exception as e:
            print(f"[-] History report error: {e}")

        # 5. Bersihkan & Migrasi BaTemplates (Dokumen Word .docx BLOB)
        BaTemplate.query.delete()
        try:
            cur.execute("SELECT * FROM ba_templates")
            tpl_rows = cur.fetchall()
            for t in tpl_rows:
                new_tpl = BaTemplate(
                    id=t['id'],
                    olo_alias=t['olo_alias'],
                    filename=t['filename'],
                    file_content=t['file_content'],
                    file_size=t['file_size'],
                    is_master=bool(t['is_master'])
                )
                db.session.add(new_tpl)
            print(f"[+] Migrasi {len(tpl_rows)} Template Word (.docx BLOB) selesai.")
        except Exception as e:
            print(f"[-] BaTemplate error: {e}")

        # 6. Bersihkan & Migrasi ReportFiles (.xlsx & .zip BLOB)
        ReportFile.query.delete()
        try:
            cur.execute("SELECT * FROM report_files")
            rf_rows = cur.fetchall()
            for rf in rf_rows:
                new_rf = ReportFile(
                    id=rf['id'],
                    filename=rf['filename'],
                    file_type=rf['file_type'],
                    file_content=rf['file_content'],
                    size_bytes=rf['size_bytes'],
                    history_report_id=rf['history_report_id']
                )
                db.session.add(new_rf)
            print(f"[+] Migrasi {len(rf_rows)} Berkas Laporan (.xlsx & .zip BLOB) selesai.")
        except Exception as e:
            print(f"[-] ReportFile error: {e}")

        db.session.commit()
        print("\n🎉 SELURUH DATA & FILE DOKUMEN BERHASIL DIMIGRASIKAN KE SUPABASE POSTGRESQL!")

if __name__ == '__main__':
    migrate()
