import tempfile
import os
import re
import shutil
from flask import Blueprint, request, render_template, send_file, jsonify, current_app
from flask_login import login_required
from service import ReconciliationService
from infrastructure.models import HistoryReport
from infrastructure.database import db

web_bp = Blueprint('web', __name__)

@web_bp.route('/')
def index():
    """
    Rute Halaman Utama (Beranda).
    Menampilkan antarmuka web modern (Enterprise Design System Telkom Infranexia).
    """
    return render_template('index.html')

@web_bp.route('/favicon.ico')
def favicon():
    return send_file(os.path.join(current_app.static_folder, 'images', 'favicon.ico'), mimetype='image/x-icon')

@web_bp.route('/upload', methods=['POST'])
def upload_file():
    """
    API Endpoint: Menangani pengunggahan satu atau banyak file Excel raw tagihan OLO (Multi-File Upload)
    dan memproses rekonsiliasi secara cepat (tanpa generate Word/PDF Berita Acara) agar responsif.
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
                cand1 = os.path.join(current_app.static_folder, 'history', expected_history_file)
                cand2 = os.path.join(current_app.static_folder, 'history', expected_history_zip)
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

        # Cek apakah ada data adjustment manual atau file adjustment Excel
        adjustment_data_json = request.form.get('adjustment_data')
        temp_adj_file = None
        if 'adjustment_file' in request.files and request.files['adjustment_file'].filename != '':
            adj_f = request.files['adjustment_file']
            if adj_f.filename.endswith(('.xlsx', '.xls')):
                temp_adj_file = os.path.join(temp_dir, f"adj_{next(tempfile._get_candidate_names())}.xlsx")
                adj_f.save(temp_adj_file)

        # Proses rekonsiliasi Excel cepat tanpa generate BA Word/PDF (generate_ba=False)
        summary = ReconciliationService.process_reconciliation(
            temp_inputs, 
            temp_output, 
            history_path=history_path, 
            period_label=period_label, 
            generate_ba=False,
            adjustment_data=adjustment_data_json,
            adjustment_file=temp_adj_file
        )
            
        history_dir = os.path.join(current_app.static_folder, 'history')
        if not os.path.exists(history_dir):
            os.makedirs(history_dir)
        dest_path = os.path.join(history_dir, out_filename)
        
        if os.path.exists(temp_output):
            shutil.copy(temp_output, dest_path)
        
        existing = HistoryReport.query.filter_by(filename=out_filename).first()
        file_size = os.path.getsize(dest_path) if os.path.exists(dest_path) else 0
        if existing:
            existing.period_label = period_label
            existing.size_bytes = file_size
            existing.summary_data = summary
        else:
            report = HistoryReport(
                filename=out_filename,
                period_label=period_label,
                file_type='xlsx',
                size_bytes=file_size,
                summary_data=summary
            )
            db.session.add(report)
        db.session.commit()
        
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
