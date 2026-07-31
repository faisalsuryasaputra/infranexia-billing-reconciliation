import tempfile
import os
import json
import re
import shutil
from flask import Flask, request, render_template, send_file, jsonify, after_this_request
from service import ReconciliationService, HistoryService

app = Flask(__name__)
# Max content length: 16MB
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

# Create static/history on startup
if not os.path.exists(app.static_folder):
    os.makedirs(app.static_folder)
history_dir = os.path.join(app.static_folder, 'history')
if not os.path.exists(history_dir):
    os.makedirs(history_dir)

@app.after_request
def add_cache_control_headers(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

@app.route('/')
def index():
    """
    Rute Halaman Utama (Beranda).
    Menampilkan antarmuka web modern (Enterprise Design System Telkom Infranexia).
    """
    return render_template('index.html')

@app.route('/favicon.ico')
def favicon():
    return send_file(os.path.join(app.static_folder, 'images', 'favicon.ico'), mimetype='image/x-icon')

@app.route('/api/olos', methods=['GET'])
def get_olos():
    """
    API Endpoint: Mengambil daftar nama seluruh mitra OLO resmi yang terdaftar
    pada master data (domain/constants.py -> OLO_INFO_MAP).
    Digunakan oleh frontend untuk menampilkan pilihan filter mitra di modal Berita Acara.
    """
    from domain.constants import OLO_INFO_MAP
    return jsonify(list(OLO_INFO_MAP.keys()))

@app.route('/upload', methods=['POST'])
def upload_file():
    """
    API Endpoint: Menangani pengunggahan satu atau banyak file Excel raw tagihan OLO (Multi-File Upload)
    dan memproses rekonsiliasi secara cepat (tanpa generate Word/PDF Berita Acara) agar responsif.
    
    Alur Kerja (Junior Programmer Workflow):
    1. Membaca daftar file yang diunggah ('files[]' atau 'file').
    2. Menyimpan file ke temporary directory (/tmp).
    3. Mendeteksi periode bulan & tahun dari format nama file (misal: 'April 2026').
    4. Mencari file riwayat bulan N-1 di folder 'static/history' untuk komparasi mutasi.
    5. Memanggil ReconciliationService.process_reconciliation() dari Service Layer.
    6. Menyimpan hasil olahan (.xlsx) dan metadata (.json) ke static/history.
    7. Mengembalikan link unduhan dan ringkasan KPI dalam bentuk JSON ke frontend.
    """
    uploaded_files = request.files.getlist('files[]') or request.files.getlist('file')
    if not uploaded_files or (len(uploaded_files) == 1 and uploaded_files[0].filename == ''):
        if 'file' in request.files and request.files['file'].filename != '':
            uploaded_files = [request.files['file']]
        else:
            return jsonify({'error': 'Tidak ada file yang dipilih.'}), 400

    for f in uploaded_files:
        if not f.filename or not f.filename.endswith(('.xlsx', '.xls')):
            return jsonify({'error': 'Tipe file tidak valid. Silakan unggah file Excel (.xlsx atau .xls).'}), 400
        
    temp_inputs = []
    temp_output = None
    try:
        temp_dir = tempfile.gettempdir()
        temp_output = os.path.join(temp_dir, next(tempfile._get_candidate_names()) + ".xlsx")
        
        orig_name = ""
        for idx, file in enumerate(uploaded_files):
            if not orig_name:
                orig_name = file.filename
            ext = os.path.splitext(file.filename)[1] or ".xlsx"
            tp = os.path.join(temp_dir, f"raw_{idx}_{next(tempfile._get_candidate_names())}{ext}")
            file.save(tp)
            temp_inputs.append(tp)
        
        match = re.search(r'(Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember)\s+\d{4}', orig_name, re.IGNORECASE)
        
        out_filename = "Hasil_TIF4_Olah.xlsx"
        history_path = None
        period_label = ""
        
        if match:
            period_part = match.group(0)
            parts = period_part.split()
            parts[0] = parts[0].capitalize()
            period_part = "_".join(parts)
            out_filename = f"Hasil_TIF4_{period_part}.xlsx"
            
            months = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
            curr_month_str = parts[0]
            curr_year = int(parts[1])
            try:
                curr_month_idx = months.index(curr_month_str)
                if curr_month_idx == 0:
                    prev_month_str = "Desember"
                    prev_year = curr_year - 1
                else:
                    prev_month_str = months[curr_month_idx - 1]
                    prev_year = curr_year
                
                expected_history_file = f"Hasil_TIF4_{prev_month_str}_{prev_year}.xlsx"
                expected_history_zip = f"Hasil_TIF4_{prev_month_str}_{prev_year}.zip"
                cand1 = os.path.join(app.static_folder, 'history', expected_history_file)
                cand2 = os.path.join(app.static_folder, 'history', expected_history_zip)
                if os.path.exists(cand1):
                    history_path = cand1
                elif os.path.exists(cand2):
                    history_path = cand2
                    
                if curr_month_idx == 11:
                    bill_month_str = "Januari"
                    bill_year = curr_year + 1
                else:
                    bill_month_str = months[curr_month_idx + 1]
                    bill_year = curr_year
                    
                period_label = f"PERIODE PENAGIHAN {bill_month_str.upper()} {bill_year} USAGE {curr_month_str.upper()} {curr_year}"
            except ValueError:
                pass
                
        # Proses rekonsiliasi Excel cepat tanpa generate BA Word/PDF (generate_ba=False)
        summary = ReconciliationService.process_reconciliation(temp_inputs, temp_output, history_path=history_path, period_label=period_label, generate_ba=False)
            
        history_dir = os.path.join(app.static_folder, 'history')
        if not os.path.exists(history_dir):
            os.makedirs(history_dir)
        dest_path = os.path.join(history_dir, out_filename)
        
        if os.path.exists(temp_output):
            shutil.copy(temp_output, dest_path)
        
        summary_json_path = os.path.join(history_dir, out_filename.replace('.xlsx', '.json').replace('.zip', '.json'))
        with open(summary_json_path, 'w') as f:
            import json
            json.dump(summary, f)
        
        for tp in temp_inputs:
            if os.path.exists(tp):
                try: os.remove(tp)
                except: pass
        if os.path.exists(temp_output):
            try: os.remove(temp_output)
            except: pass

        return jsonify({
            'success': True,
            'download_url': f'/api/download/{out_filename}',
            'filename': out_filename,
            'summary': summary
        })
        
    except Exception as e:
        import traceback
        traceback.print_exc()
        for tp in temp_inputs:
            if os.path.exists(tp):
                try: os.remove(tp)
                except: pass
        if temp_output and os.path.exists(temp_output):
            try: os.remove(temp_output)
            except: pass
        return jsonify({'error': f"Gagal memproses file: {str(e)}"}), 500


@app.route('/api/generate-ba', methods=['POST'])
def generate_ba_route():
    """
    API Endpoint (Tahap 2): Menghasilkan dokumen Berita Acara (.docx & .pdf) untuk mitra OLO
    yang dipilih user berdasarkan file Excel hasil rekonsiliasi sebelumnya.
    
    Cara Kerja:
    1. Menerima 'filename' (nama file di riwayat) atau file Excel baru yang diunggah.
    2. Menerima daftar 'selected_olos' (mitra mana saja yang ingin dibuatkan BA).
    3. Memanggil ReconciliationService.generate_ba_for_report().
    4. Mengemas semua BA ke dalam file arsip ZIP siap unduh.
    """
    try:
        import json
        history_dir = os.path.join(app.static_folder, 'history')
        selected_olos = []
        if 'selected_olos' in request.form:
            try:
                selected_olos = json.loads(request.form.get('selected_olos', '[]'))
            except Exception:
                selected_olos = request.form.getlist('selected_olos')
        elif request.is_json and 'selected_olos' in request.json:
            selected_olos = request.json.get('selected_olos', [])

        excel_path = None
        period_label = ""
        tmp_custom = None
        if 'file' in request.files and request.files['file'].filename != '':
            f = request.files['file']
            tmp_dir = tempfile.gettempdir()
            tmp_custom = os.path.join(tmp_dir, f"ba_input_{next(tempfile._get_candidate_names())}.xlsx")
            f.save(tmp_custom)
            excel_path = tmp_custom
        else:
            filename = request.form.get('filename') or (request.json.get('filename') if request.is_json else None)
            if not filename:
                return jsonify({'error': 'Silakan pilih file dari riwayat atau unggah file Excel hasil rekonsiliasi'}), 400
            excel_path = os.path.join(history_dir, os.path.basename(filename))
            if not os.path.exists(excel_path):
                return jsonify({'error': f'File {filename} tidak ditemukan di riwayat'}), 404

        zip_path = ReconciliationService.generate_ba_for_report(
            excel_path=excel_path,
            selected_olos=selected_olos,
            period_label=period_label,
            out_dir=history_dir
        )

        if tmp_custom and os.path.exists(tmp_custom):
            try: os.remove(tmp_custom)
            except: pass

        zip_filename = os.path.basename(zip_path)
        return jsonify({
            'success': True,
            'filename': zip_filename,
            'download_url': f'/api/download/{zip_filename}',
            'message': 'Berita Acara (Word & PDF) berhasil dibuat!'
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': f'Gagal generate BA: {str(e)}'}), 500

@app.route('/api/download/<name>', methods=['GET'])
def download_file(name):
    """
    API Endpoint: Mengunduh file hasil rekonsiliasi (.xlsx, .zip) dari folder static/history.
    Dilengkapi pengamanan os.path.basename untuk mencegah serangan Directory Traversal.
    """
    # Security check to prevent directory traversal
    name = os.path.basename(name)
    path_static = os.path.join(app.static_folder, 'history', name)
    if os.path.exists(path_static):
        mimetype = 'application/zip' if name.endswith('.zip') else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        return send_file(path_static, as_attachment=True, download_name=name, mimetype=mimetype)
    return jsonify({'error': 'File tidak ditemukan'}), 404

@app.route('/api/history/summary/<name>', methods=['GET'])
def get_history_summary(name):
    """
    API Endpoint: Mengambil isi file metadata JSON ringkasan kpi rekonsiliasi
    yang bersesuaian dengan nama file laporan Excel/ZIP di riwayat.
    """
    name = os.path.basename(name)
    json_name = name.replace('.xlsx', '.json').replace('.xls', '.json').replace('.zip', '.json')
    json_path = os.path.join(app.static_folder, 'history', json_name)
    if os.path.exists(json_path):
        import json
        with open(json_path, 'r') as f:
            summary = json.load(f)
        return jsonify(summary)
    return jsonify({'error': 'Summary not found'}), 404

@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    """
    API Endpoint: Mengagregasi seluruh arsip metadata JSON dari direktori 'static/history'
    untuk ditampilkan pada Dashboard Live Analytics TIF-4 secara real-time.
    
    Data yang dikalkulasi:
    - Total hasil tagihan per bulan & persentase pertumbuhannya (Growth vs bulan lalu).
    - Total layanan Existing, Add-On (AO), Upgrade, Downgrade, Cabut, dan Dropped (dedup).
    - Komposisi tagihan per mitra OLO (untuk grafik pie / leaderboard).
    """
    import json
    history_dir = os.path.join(app.static_folder, 'history')
    months_map = {"januari": 1, "februari": 2, "maret": 3, "april": 4, "mei": 5, "juni": 6, "juli": 7, "agustus": 8, "september": 9, "oktober": 10, "november": 11, "desember": 12}
    periods = []

    if os.path.exists(history_dir):
        for name in os.listdir(history_dir):
            if name.endswith(".json") and name.startswith("Hasil_TIF4_"):
                path = os.path.join(history_dir, name)
                try:
                    with open(path, "r", encoding="utf-8") as f:
                        data = json.load(f)
                    label = name.replace("Hasil_TIF4_", "").replace(".json", "").replace("_", " ")
                    m_num = 0
                    y_num = 0
                    parts = label.lower().split()
                    for p in parts:
                        if p in months_map:
                            m_num = months_map[p]
                        elif p.isdigit() and len(p) == 4:
                            y_num = int(p)
                    
                    tot_ex = sum(o.get("record_existing", 0) for o in data.get("per_olo", []))
                    tot_ao = sum(o.get("record_ao", 0) for o in data.get("per_olo", []))
                    tot_up = sum(o.get("upgrade", 0) for o in data.get("per_olo", []))
                    tot_dw = sum(o.get("downgrade", 0) for o in data.get("per_olo", []))
                    tot_de = sum(o.get("deactivate", 0) for o in data.get("per_olo", []))
                    tot_dr = sum(o.get("dropped", 0) for o in data.get("per_olo", []))

                    periods.append({
                        "filename": name,
                        "period_label": label,
                        "sort_key": [y_num, m_num],
                        "total_mentah": data.get("total_mentah", 0),
                        "total_hasil": data.get("total_hasil", 0),
                        "total_setelah_dedup": data.get("total_setelah_dedup", 0),
                        "total_existing": tot_ex,
                        "total_ao": tot_ao,
                        "total_upgrade": tot_up,
                        "total_downgrade": tot_dw,
                        "total_deactivate": tot_de,
                        "total_dropped": tot_dr,
                        "per_olo": data.get("per_olo", [])
                    })
                except Exception as e:
                    print(f"Error loading analytics from {name}: {e}")

    periods.sort(key=lambda x: x["sort_key"])

    latest_period = periods[-1] if periods else None
    prev_period = periods[-2] if len(periods) > 1 else None

    growth_pct = 0.0
    if latest_period and prev_period and prev_period["total_hasil"] > 0:
        growth_pct = round(((latest_period["total_hasil"] - prev_period["total_hasil"]) / prev_period["total_hasil"]) * 100, 2)

    return jsonify({
        "success": True,
        "periods": periods,
        "latest": latest_period,
        "previous": prev_period,
        "growth_pct": growth_pct
    })

@app.route('/api/history', methods=['GET'])
def get_history():
    """
    API Endpoint: Memindai folder 'static/history' dan mengembalikan daftar lengkap
    seluruh file laporan (ZIP & Excel) yang tersimpan beserta metadata ukuran dan waktu.
    """
    history_dir = os.path.join(app.static_folder, 'history')
    if not os.path.exists(history_dir):
        os.makedirs(history_dir)
        
    files = []
    
    # 1. Scan static/history
    for name in os.listdir(history_dir):
        if (name.endswith('.zip') or name.endswith('.xlsx')) and not name.startswith('~$') and name.startswith('Hasil_TIF4_'):
            path = os.path.join(history_dir, name)
            stat = os.stat(path)
            json_name = name.replace('.zip', '.json').replace('.xlsx', '.json')
            has_summary = os.path.exists(os.path.join(history_dir, json_name))
            files.append({
                'filename': name,
                'size': stat.st_size,
                'timestamp': stat.st_mtime,
                'url': f'/static/history/{name}',
                'has_summary': has_summary
            })
            
    # Sort by timestamp descending (newest first)
    files.sort(key=lambda x: x['timestamp'], reverse=True)
    return jsonify(files)

@app.route('/api/history/delete/<name>', methods=['DELETE'])
def delete_history(name):
    """
    API Endpoint: Menghapus arsip laporan dari sistem file lokal.
    Menghapus file .xlsx/.zip utama beserta file metadata .json yang berpasangan.
    """
    # Security check to prevent directory traversal
    name = os.path.basename(name)
    
    # Delete from static/history
    path_static = os.path.join(app.static_folder, 'history', name)
    json_static = os.path.join(app.static_folder, 'history', name.replace('.xlsx', '.json').replace('.xls', '.json'))
    
    deleted = False
    if os.path.exists(path_static):
        os.remove(path_static)
        deleted = True
    if os.path.exists(json_static):
        os.remove(json_static)
        deleted = True
        
    # Delete from project root
    root_dir = os.path.dirname(os.path.abspath(__file__))
    path_root = os.path.join(root_dir, name)
    if os.path.exists(path_root):
        os.remove(path_root)
        deleted = True
        
    if deleted:
        return jsonify({'success': True})
    return jsonify({'error': 'File tidak ditemukan'}), 404

# ==============================================================================
# API ENDPOINTS FOR MASTER DATA OLO MANAGEMENT (NON-IT FRIENDLY)
# ==============================================================================

@app.route('/api/olos', methods=['GET'])
def get_master_olos():
    """Mengambil daftar seluruh Master OLO beserta wilayahnya."""
    from domain.constants import load_dynamic_olo_list
    olos = load_dynamic_olo_list()
    return jsonify({'success': True, 'olos': olos})


@app.route('/api/olos', methods=['POST'])
def save_master_olo():
    """Menambah atau memperbarui entri OLO baru (Nama, Wilayah KALIMANTAN/KTI, Kontrak, Rekening)."""
    try:
        data = request.json or {}
        name = str(data.get('name', '')).strip()
        area = str(data.get('area', 'KALIMANTAN')).strip().upper()
        kontrak = str(data.get('kontrak', '')).strip()
        account = str(data.get('account', '')).strip()
        
        if not name:
            return jsonify({'error': 'Nama OLO wajib diisi'}), 400
            
        if area not in ['KALIMANTAN', 'KTI']:
            return jsonify({'error': 'Wilayah harus KALIMANTAN atau KTI'}), 400

        from domain.constants import MASTER_JSON_PATH, load_dynamic_olo_list
        olos = load_dynamic_olo_list()
        
        existing = False
        for item in olos:
            if item.get('name', '').upper() == name.upper():
                item['name'] = name
                item['area'] = area
                if kontrak: item['kontrak'] = kontrak
                if account: item['account'] = account
                existing = True
                break
                
        if not existing:
            olos.append({
                'name': name,
                'area': area,
                'kontrak': kontrak or f"000/{area}/2026",
                'account': account or "-",
                'aliases': [name]
            })

        os.makedirs(os.path.dirname(MASTER_JSON_PATH), exist_ok=True)
        with open(MASTER_JSON_PATH, 'w', encoding='utf-8') as f:
            json.dump({'olos': olos}, f, indent=2)

        return jsonify({'success': True, 'message': f'Mitra OLO {name} berhasil disimpan!'})
    except Exception as e:
        return jsonify({'error': f'Gagal menyimpan OLO: {str(e)}'}), 500


@app.route('/api/olos/<name>', methods=['DELETE'])
def delete_master_olo(name):
    """Menghapus entri Master OLO."""
    try:
        name = name.strip()
        from domain.constants import MASTER_JSON_PATH, load_dynamic_olo_list
        olos = load_dynamic_olo_list()
        
        new_olos = [item for item in olos if item.get('name', '').upper() != name.upper()]
        
        if len(new_olos) == len(olos):
            return jsonify({'error': f'Mitra OLO {name} tidak ditemukan'}), 404
            
        with open(MASTER_JSON_PATH, 'w', encoding='utf-8') as f:
            json.dump({'olos': new_olos}, f, indent=2)
            
        return jsonify({'success': True, 'message': f'Mitra OLO {name} berhasil dihapus'})
    except Exception as e:
        return jsonify({'error': f'Gagal menghapus OLO: {str(e)}'}), 500


if __name__ == '__main__':
    # Running locally (menggunakan port 5050 untuk menghindari konflik dengan macOS AirPlay Receiver di port 5000)
    app.run(debug=True, host='127.0.0.1', port=5050)
