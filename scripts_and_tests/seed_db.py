import os
import sys
import json

# Add parent directory to path so we can import app and infrastructure
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from infrastructure.database import db
from infrastructure.models import MasterOlo, Pihak1Config, User

def seed_database():
    with app.app_context():
        db.create_all()
        print("Membaca data lama dari file JSON...")
        
        # 0. User Default
        if not User.query.filter_by(username='admin').first():
            default_user = User(username='admin')
            default_user.set_password('admin123')
            db.session.add(default_user)
            print("Seeding Default User (admin / admin123)...")

        
        # 1. Pihak1 Config
        config_path = os.path.join(app.root_path, "data", "pihak1_config.json")
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                data = json.load(f)
                
            existing_config = Pihak1Config.query.first()
            if not existing_config:
                new_config = Pihak1Config(
                    nama=data.get('nama', ''),
                    jabatan=data.get('jabatan', ''),
                    perusahaan=data.get('perusahaan', ''),
                    alamat=data.get('alamat', '')
                )
                db.session.add(new_config)
                print("Seeding Pihak 1 Config...")
        else:
            # default
            existing_config = Pihak1Config.query.first()
            if not existing_config:
                new_config = Pihak1Config(
                    nama="Affandhi Arief",
                    jabatan="Manager Sales Support & Commercial Kalimantan",
                    perusahaan="PT TELKOM INFRASTRUKTUR INDONESIA",
                    alamat="Jl. MT Haryono No.169 Balikpapan"
                )
                db.session.add(new_config)
                print("Seeding Pihak 1 Config (Default)...")

        # 2. Master OLO
        master_json_path = os.path.join(app.root_path, "data", "olo_master.json")
        if os.path.exists(master_json_path):
            with open(master_json_path, "r", encoding="utf-8") as f:
                olo_data = json.load(f)
                
            olos = olo_data.get('olos', [])
            for item in olos:
                existing_olo = MasterOlo.query.filter_by(name=item.get('name')).first()
                if not existing_olo:
                    new_olo = MasterOlo(
                        name=item.get('name', ''),
                        area=item.get('area', '-'),
                        kontrak=item.get('kontrak', '-'),
                        account=item.get('account', '-'),
                        aliases=item.get('aliases', []),
                        status=item.get('status', 'PENDING_REVIEW'),
                        pihak2_nama=item.get('pihak2_nama', ''),
                        pihak2_jabatan=item.get('pihak2_jabatan', ''),
                        pihak2_perusahaan=item.get('pihak2_perusahaan', ''),
                        pihak2_alamat=item.get('pihak2_alamat', '')
                    )
                    db.session.add(new_olo)
            print(f"Seeding {len(olos)} Master OLO...")
            
        # 3. History Reports (Analytics Metadata)
        from infrastructure.models import HistoryReport
        history_dir = os.path.join(app.static_folder, 'history')
        if os.path.exists(history_dir):
            history_count = 0
            for name in os.listdir(history_dir):
                if name.endswith('.json') and name.startswith('Hasil_TIF4_'):
                    base_name = name.replace('.json', '')
                    xlsx_name = f"{base_name}.xlsx"
                    zip_name = f"{base_name}.zip"
                    
                    # Assume xlsx as default file_type if not found, it doesn't matter too much
                    file_name = xlsx_name if os.path.exists(os.path.join(history_dir, xlsx_name)) else zip_name
                    if not os.path.exists(os.path.join(history_dir, file_name)):
                        file_name = xlsx_name # Fallback
                        
                    existing_report = HistoryReport.query.filter_by(filename=file_name).first()
                    if not existing_report:
                        json_path = os.path.join(history_dir, name)
                        try:
                            with open(json_path, 'r', encoding='utf-8') as f:
                                summary_data = json.load(f)
                                
                            # Extract period label from name if possible
                            label = name.replace("Hasil_TIF4_", "").replace(".json", "").replace("_", " ")
                            
                            file_size = 0
                            actual_path = os.path.join(history_dir, file_name)
                            if os.path.exists(actual_path):
                                file_size = os.path.getsize(actual_path)
                                
                            new_report = HistoryReport(
                                filename=file_name,
                                period_label=label,
                                file_type='xlsx' if file_name.endswith('.xlsx') else 'zip',
                                size_bytes=file_size,
                                summary_data=summary_data
                            )
                            db.session.add(new_report)
                            history_count += 1
                        except Exception as e:
                            print(f"Failed to seed history {name}: {e}")
            
            print(f"Seeding {history_count} History Reports...")

        db.session.commit()
        print("Database berhasil disemai (seeded).")

if __name__ == '__main__':
    seed_database()
