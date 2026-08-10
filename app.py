import tempfile
import os
import json
import re
import shutil
from flask import Flask, request, render_template, send_file, jsonify, after_this_request
from service import ReconciliationService, HistoryService

app = Flask(__name__)
# Max content length: 16MB
app.config['MAX_CONTENT_LENGTH'] = 128 * 1024 * 1024  # 128 MB (multi-file rolling pipeline)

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
            source_name = f.filename
        else:
            filename = request.form.get('filename') or (request.json.get('filename') if request.is_json else None)
            if not filename:
                return jsonify({'error': 'Silakan pilih file dari riwayat atau unggah file Excel hasil rekonsiliasi'}), 400
            excel_path = os.path.join(history_dir, os.path.basename(filename))
            if not os.path.exists(excel_path):
                return jsonify({'error': f'File {filename} tidak ditemukan di riwayat'}), 404
            source_name = filename

        # Parse period_label dari nama file (misal: Hasil_TIF4_Januari_2026.xlsx)
        import re
        match = re.search(r'(?:Hasil_TIF4_|Hasil_Rekon_TIF4_)?([A-Za-z]+)_(\d{4})', source_name)
        if match:
            months = ["", "Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
            try:
                curr_month_str = match.group(1).capitalize()
                curr_year = int(match.group(2))
                curr_month_idx = months.index(curr_month_str)
                
                if curr_month_idx == 11:
                    bill_month_str = "Januari"
                    bill_year = curr_year + 1
                else:
                    bill_month_str = months[curr_month_idx + 1]
                    bill_year = curr_year
                    
                period_label = f"PERIODE PENAGIHAN {bill_month_str.upper()} {bill_year} USAGE {curr_month_str.upper()} {curr_year}"
            except ValueError:
                pass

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

@app.route('/api/inspect-excel', methods=['POST'])
def inspect_excel():
    """
    API Endpoint: Membaca file Excel yang diunggah dan mengembalikan daftar OLO yang terdeteksi
    berdasarkan nama sheet-nya. Berguna untuk menu Generator BA.
    """
    if 'file' not in request.files:
        return jsonify({'error': 'Tidak ada file yang diunggah'}), 400
    
    f = request.files['file']
    if f.filename == '':
        return jsonify({'error': 'Nama file kosong'}), 400
        
    try:
        import pandas as pd
        from domain.constants import load_dynamic_olo_list, get_olo_info
        
        tmp_dir = tempfile.gettempdir()
        tmp_path = os.path.join(tmp_dir, f"inspect_{next(tempfile._get_candidate_names())}.xlsx")
        f.save(tmp_path)
        
        eng = "openpyxl" if str(tmp_path).endswith(".xlsx") else "calamine"
        xl = pd.ExcelFile(tmp_path, engine=eng)
        sheet_names = xl.sheet_names
        
        detected_olos = set()
        master_olos = load_dynamic_olo_list()
        for sname in sheet_names:
            sname_upper = sname.upper().strip()
            sname_clean = sname_upper.replace("TIF-4 ", "").strip()
            
            for olo_dict in master_olos:
                olo = olo_dict['name']
                info = get_olo_info(olo)
                aliases = [a.upper().strip() for a in info.get("aliases", [])]
                olo_name_upper = olo.upper().strip()
                
                if (sname_upper == olo_name_upper or 
                    sname_clean == olo_name_upper or 
                    olo_name_upper in sname_upper or 
                    sname_clean in olo_name_upper or
                    any(al in sname_upper for al in aliases) or
                    any(al in sname_clean for al in aliases)):
                    
                    detected_olos.add(olo)
                    break
                    
        if os.path.exists(tmp_path):
            try: os.remove(tmp_path)
            except: pass
            
        return jsonify({'success': True, 'olos': sorted(list(detected_olos))})
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'error': str(e)}), 500

def cleanup_orphaned_history_json():
    """
    Otomatis membersihkan file metadata .json di static/history jika file utama (.xlsx / .zip)
    sudah pernah terhapus oleh user sebelumnya.
    """
    try:
        history_dir = os.path.join(app.static_folder, 'history')
        if not os.path.exists(history_dir):
            return
            
        for fname in os.listdir(history_dir):
            if fname.startswith("Hasil_TIF4_") and fname.endswith(".json"):
                base_name = fname[:-5]
                xlsx_path = os.path.join(history_dir, f"{base_name}.xlsx")
                zip_path = os.path.join(history_dir, f"{base_name}.zip")
                
                if not os.path.exists(xlsx_path) and not os.path.exists(zip_path):
                    try:
                        os.remove(os.path.join(history_dir, fname))
                        print(f"[Cleanup] Otomatis menghapus file metadata orphan: {fname}")
                    except Exception as e:
                        print(f"Gagal menghapus orphan {fname}: {e}")
    except Exception as e:
        print(f"Error pada cleanup_orphaned_history_json: {e}")


@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    """
    API Endpoint: Mengagregasi seluruh arsip metadata JSON dari direktori 'static/history'
    untuk ditampilkan pada Dashboard Live Analytics TIF-4 secara real-time.
    """
    from service.analytics_service import get_live_analytics_data
    result = get_live_analytics_data(app.static_folder)
    return jsonify(result)

@app.route('/api/history', methods=['GET'])
def get_history():
    """
    API Endpoint: Memindai folder 'static/history' dan mengembalikan daftar lengkap
    seluruh file laporan (ZIP & Excel) yang tersimpan beserta metadata ukuran dan waktu.
    """
    cleanup_orphaned_history_json()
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
    name = os.path.basename(name)
    history_dir = os.path.join(app.static_folder, 'history')
    base_prefix = name.replace('.xlsx', '').replace('.zip', '').replace('.json', '').replace('.xls', '')
    
    deleted = False
    if os.path.exists(history_dir):
        for fname in os.listdir(history_dir):
            if fname.startswith(base_prefix):
                fpath = os.path.join(history_dir, fname)
                try:
                    os.remove(fpath)
                    deleted = True
                except Exception as e:
                    print(f"Error deleting file {fname}: {e}")
        
    root_dir = os.path.dirname(os.path.abspath(__file__))
    path_root = os.path.join(root_dir, name)
    if os.path.exists(path_root):
        try:
            os.remove(path_root)
            deleted = True
        except Exception:
            pass
        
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
    """Menambah atau memperbarui entri OLO baru (Nama, Wilayah KALIMANTAN/KTI/-, Kontrak, Rekening, Metadata Pihak 2)."""
    try:
        data = request.json or {}
        original_name = str(data.get('original_name', '')).strip()
        name = str(data.get('name', '')).strip()
        area = str(data.get('area', 'KALIMANTAN') or 'KALIMANTAN').strip().upper()
        if not area: area = '-'
        kontrak = str(data.get('kontrak', '')).strip()
        account = str(data.get('account', '')).strip()
        aliases_raw = data.get('aliases', [])
        
        pihak2_nama = str(data.get('pihak2_nama', '')).strip()
        pihak2_jabatan = str(data.get('pihak2_jabatan', '')).strip()
        pihak2_perusahaan = str(data.get('pihak2_perusahaan', '')).strip()
        pihak2_alamat = str(data.get('pihak2_alamat', '')).strip()
        
        if not name:
            return jsonify({'error': 'Nama OLO wajib diisi'}), 400
            
        if area not in ['KALIMANTAN', 'KTI', '-']:
            area = '-'

        from domain.constants import MASTER_JSON_PATH, load_dynamic_olo_list
        olos = load_dynamic_olo_list()
        
        aliases = [name]
        if isinstance(aliases_raw, str) and aliases_raw.strip():
            aliases = [a.strip().upper() for a in aliases_raw.split(',') if a.strip()]
            if name.upper() not in aliases:
                aliases.insert(0, name.upper())
        elif isinstance(aliases_raw, list) and aliases_raw:
            aliases = [str(a).strip().upper() for a in aliases_raw if str(a).strip()]

        status = 'VERIFIED' if area in ['KALIMANTAN', 'KTI'] else 'PENDING_REVIEW'

        existing = False
        for item in olos:
            match_orig = (original_name and item.get('name', '').upper() == original_name.upper())
            match_curr = (item.get('name', '').upper() == name.upper())
            if match_orig or match_curr:
                item['name'] = name
                item['area'] = area
                item['status'] = status
                if kontrak: item['kontrak'] = kontrak
                if account: item['account'] = account
                if aliases: item['aliases'] = aliases
                if pihak2_nama: item['pihak2_nama'] = pihak2_nama
                if pihak2_jabatan: item['pihak2_jabatan'] = pihak2_jabatan
                if pihak2_perusahaan: item['pihak2_perusahaan'] = pihak2_perusahaan
                if pihak2_alamat: item['pihak2_alamat'] = pihak2_alamat
                existing = True
                break
                
        if not existing:
            entry = {
                'name': name,
                'area': area,
                'kontrak': kontrak or f"000/{area}/2026",
                'account': account or "-",
                'aliases': aliases,
                'status': status
            }
            if pihak2_nama: entry['pihak2_nama'] = pihak2_nama
            if pihak2_jabatan: entry['pihak2_jabatan'] = pihak2_jabatan
            if pihak2_perusahaan: entry['pihak2_perusahaan'] = pihak2_perusahaan
            if pihak2_alamat: entry['pihak2_alamat'] = pihak2_alamat
            olos.append(entry)

        os.makedirs(os.path.dirname(MASTER_JSON_PATH), exist_ok=True)
        tmp_json = MASTER_JSON_PATH + ".tmp"
        with open(tmp_json, 'w', encoding='utf-8') as f:
            json.dump({'olos': olos}, f, indent=2)
        os.replace(tmp_json, MASTER_JSON_PATH)

        return jsonify({'success': True, 'message': f'Mitra OLO {name} berhasil disimpan!'})
    except Exception as e:
        return jsonify({'error': f'Gagal menyimpan OLO: {str(e)}'}), 500


@app.route('/api/pihak1', methods=['GET'])
def get_pihak1_config():
    """Mengambil konfigurasi Pejabat Pihak I (Telkom Infranexia)."""
    try:
        from infrastructure.doc_generator import load_pihak1_config
        config = load_pihak1_config()
        return jsonify({'success': True, 'pihak1': config})
    except Exception as e:
        return jsonify({'error': f'Gagal membaca konfigurasi Pihak I: {str(e)}'}), 500


@app.route('/api/pihak1', methods=['POST'])
def save_pihak1_config():
    """Memperbarui konfigurasi Pejabat Pihak I (Telkom Infranexia)."""
    try:
        data = request.json or {}
        nama = str(data.get('nama', '')).strip()
        jabatan = str(data.get('jabatan', '')).strip()
        perusahaan = str(data.get('perusahaan', '')).strip()
        alamat = str(data.get('alamat', '')).strip()
        
        if not nama or not jabatan:
            return jsonify({'error': 'Nama dan Jabatan Pihak I wajib diisi'}), 400

        config_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        os.makedirs(config_dir, exist_ok=True)
        config_path = os.path.join(config_dir, "pihak1_config.json")

        new_config = {
            "nama": nama,
            "jabatan": jabatan,
            "perusahaan": perusahaan or "PT TELKOM INFRASTRUKTUR INDONESIA",
            "alamat": alamat or "Jl. MT Haryono No.169 Balikpapan"
        }

        with open(config_path, 'w', encoding='utf-8') as f:
            json.dump(new_config, f, indent=2)

        return jsonify({'success': True, 'message': 'Pengaturan Pejabat Telkom (Pihak I) berhasil diperbarui!'})
    except Exception as e:
        return jsonify({'error': f'Gagal menyimpan konfigurasi Pihak I: {str(e)}'}), 500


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


# ==============================================================================
# API ENDPOINTS FOR BA WORD (.DOCX) TEMPLATE MANAGEMENT (NON-IT FRIENDLY)
# ==============================================================================

@app.route('/api/templates', methods=['GET'])
def get_ba_templates():
    """Mengambil daftar seluruh template Berita Acara Word (.docx) di folder templates."""
    try:
        from datetime import datetime
        from domain.constants import load_dynamic_olo_list
        templates_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
        olos = load_dynamic_olo_list()
        
        template_list = []
        if os.path.exists(templates_dir):
            for fname in sorted(os.listdir(templates_dir)):
                if (fname.startswith("TIF4_BA-REKON_") and fname.endswith("_TEMPLATE.docx")) or fname == "MASTER_BA_TEMPLATE.docx":
                    alias = fname.replace("TIF4_BA-REKON_", "").replace("_TEMPLATE.docx", "")
                    if fname == "MASTER_BA_TEMPLATE.docx":
                        alias = "MASTER_BA"
                    
                    fpath = os.path.join(templates_dir, fname)
                    size_bytes = os.path.getsize(fpath)
                    mtime = os.path.getmtime(fpath)
                    mtime_str = datetime.fromtimestamp(mtime).strftime("%d-%m-%Y %H:%M")
                    
                    matched_olo = "-"
                    if fname == "MASTER_BA_TEMPLATE.docx":
                        matched_olo = "✨ UNIVERSAL MASTER TEMPLATE"
                    else:
                        for o in olos:
                            name_str = str(o.get('name', '')).upper()
                            aliases = [str(a).upper() for a in o.get('aliases', [])]
                            if alias.upper() in aliases or alias.upper() == name_str:
                                matched_olo = o.get('name', alias)
                                break
                    
                    template_list.append({
                        'filename': fname,
                        'alias': alias,
                        'olo': matched_olo,
                        'size_bytes': size_bytes,
                        'size_kb': round(size_bytes / 1024, 1),
                        'updated_at': mtime_str
                    })
        
        return jsonify({'success': True, 'templates': template_list})
    except Exception as e:
        return jsonify({'error': f'Gagal mengambil daftar template: {str(e)}'}), 500


@app.route('/api/templates/upload', methods=['POST'])
def upload_ba_template():
    """Mengunggah template BA Word (.docx) baru atau memperbarui template yang ada."""
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'Tidak ada berkas file yang diunggah'}), 400
        
        file = request.files['file']
        olo_alias = str(request.form.get('olo_alias', '')).strip().upper()
        
        if not file or not file.filename:
            return jsonify({'error': 'Berkas file tidak boleh kosong'}), 400
            
        if not file.filename.endswith('.docx'):
            return jsonify({'error': 'Berkas harus berformat Word (.docx)'}), 400
            
        if not olo_alias:
            return jsonify({'error': 'Alias / Nama OLO untuk template wajib ditentukan'}), 400
            
        clean_alias = re.sub(r'[^A-Z0-9_]', '', olo_alias.replace(" ", "_"))
        target_filename = f"TIF4_BA-REKON_{clean_alias}_TEMPLATE.docx"
        
        templates_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
        os.makedirs(templates_dir, exist_ok=True)
        
        target_path = os.path.join(templates_dir, target_filename)
        file.save(target_path)
        
        return jsonify({
            'success': True,
            'message': f'Template BA untuk OLO {clean_alias} ({target_filename}) berhasil diunggah!',
            'filename': target_filename
        })
    except Exception as e:
        return jsonify({'error': f'Gagal mengunggah template: {str(e)}'}), 500


@app.route('/api/templates/download/<filename>', methods=['GET'])
def download_ba_template(filename):
    """Mengunduh berkas template BA Word (.docx) dari folder templates."""
    try:
        templates_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
        target_path = os.path.join(templates_dir, filename)
        if not os.path.exists(target_path):
            return jsonify({'error': 'File template tidak ditemukan'}), 404
        return send_file(target_path, as_attachment=True, download_name=filename)
    except Exception as e:
        return jsonify({'error': f'Gagal mengunduh template: {str(e)}'}), 500


@app.route('/api/templates/<filename>', methods=['DELETE'])
def delete_ba_template(filename):
    """Menghapus berkas template BA Word (.docx) dari folder templates."""
    try:
        templates_dir = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates")
        target_path = os.path.join(templates_dir, filename)
        if os.path.exists(target_path):
            os.remove(target_path)
            return jsonify({'success': True, 'message': f'Template {filename} berhasil dihapus'})
        return jsonify({'error': 'File template tidak ditemukan'}), 404
    except Exception as e:
        return jsonify({'error': f'Gagal menghapus template: {str(e)}'}), 500



if __name__ == '__main__':
    # Running locally (menggunakan port 5051)
    app.run(debug=True, host='127.0.0.1', port=5051)
