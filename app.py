import tempfile
import os
import re
import shutil
from flask import Flask, request, render_template, send_file, jsonify, after_this_request
from kode import main as process_excel

app = Flask(__name__)
# Max content length: 16MB
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024

# Create static/history on startup
if not os.path.exists(app.static_folder):
    os.makedirs(app.static_folder)
history_dir = os.path.join(app.static_folder, 'history')
if not os.path.exists(history_dir):
    os.makedirs(history_dir)

@app.route('/')
def index():
    return render_template('index.html')

@app.route('/favicon.ico')
def favicon():
    return send_file(os.path.join(app.static_folder, 'images', 'favicon.ico'), mimetype='image/x-icon')

@app.route('/upload', methods=['POST'])
def upload_file():
    if 'file' not in request.files:
        return jsonify({'error': 'Tidak ada bagian file di dalam request.'}), 400
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': 'Tidak ada file yang dipilih.'}), 400
    if not file.filename.endswith(('.xlsx', '.xls')):
        return jsonify({'error': 'Tipe file tidak valid. Silakan unggah file Excel (.xlsx atau .xls).'}), 400
        
    temp_input = None
    temp_output = None
    try:
        # Create temp files
        temp_dir = tempfile.gettempdir()
        temp_input = os.path.join(temp_dir, next(tempfile._get_candidate_names()) + ".xlsx")
        temp_output = os.path.join(temp_dir, next(tempfile._get_candidate_names()) + ".xlsx")
        
        file.save(temp_input)
        
        # Determine output filename based on original filename (e.g. TIF-4 Maret 2026 - Mentah.xlsx -> Hasil_TIF4_Maret_2026.xlsx)
        orig_name = file.filename
        match = re.search(r'(Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember)\s+\d{4}', orig_name, re.IGNORECASE)
        
        out_filename = "Hasil_TIF4_Olah.zip"
        history_path = None
        period_label = ""
        
        if match:
            period_part = match.group(0)
            parts = period_part.split()
            parts[0] = parts[0].capitalize()
            period_part = "_".join(parts)
            out_filename = f"Hasil_TIF4_{period_part}.zip"
            
            # Determine previous month (N-1) for history checking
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
                
                expected_history_file = f"Hasil_TIF4_{prev_month_str}_{prev_year}.zip"
                candidate_path = os.path.join(app.static_folder, 'history', expected_history_file)
                if os.path.exists(candidate_path):
                    # We might need to read the excel file inside the zip, but since we are just passing path,
                    # let's modify history reading logic in kode.py if needed, or pass the expected .zip path.
                    history_path = candidate_path
                    
                # Determine billing month (N+1) for period_label
                if curr_month_idx == 11: # Desember
                    bill_month_str = "Januari"
                    bill_year = curr_year + 1
                else:
                    bill_month_str = months[curr_month_idx + 1]
                    bill_year = curr_year
                    
                period_label = f"PERIODE PENAGIHAN {bill_month_str.upper()} {bill_year} USAGE {curr_month_str.upper()} {curr_year}"
            except ValueError:
                pass
                
        # Process the excel file, passing history_path if available
        summary = process_excel(temp_input, temp_output, history_path=history_path, period_label=period_label)
            
        # Save a copy to static history
        history_dir = os.path.join(app.static_folder, 'history')
        if not os.path.exists(history_dir):
            os.makedirs(history_dir)
        dest_path = os.path.join(history_dir, out_filename)
        
        # The output from process_excel is now a zip file with the same base name
        temp_output_zip = temp_output.replace('.xlsx', '.zip')
        if os.path.exists(temp_output_zip):
            shutil.copy(temp_output_zip, dest_path)
        else:
            shutil.copy(temp_output, dest_path)
        
        # Save summary JSON
        summary_json_path = os.path.join(history_dir, out_filename.replace('.zip', '.json'))
        with open(summary_json_path, 'w') as f:
            import json
            json.dump(summary, f)
        
        # Clean up temp files
        if os.path.exists(temp_input):
            os.remove(temp_input)
        if os.path.exists(temp_output):
            os.remove(temp_output)
        if os.path.exists(temp_output_zip):
            os.remove(temp_output_zip)
            
        # Enforce max 5 history items
        history_files = []
        for name in os.listdir(history_dir):
            if name.endswith('.zip') and name.startswith('Hasil_TIF4_'):
                history_files.append(os.path.join(history_dir, name))
        history_files.sort(key=lambda x: os.stat(x).st_mtime, reverse=True)
        if len(history_files) > 5:
            for old_file in history_files[5:]:
                try: os.remove(old_file)
                except: pass
                old_json = old_file.replace('.zip', '.json')
                try: os.remove(old_json)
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
        # Cleanup immediately if error occurs
        if temp_input and os.path.exists(temp_input):
            try: os.remove(temp_input)
            except: pass
        if temp_output and os.path.exists(temp_output):
            try: os.remove(temp_output)
            except: pass
        if temp_output and os.path.exists(temp_output.replace('.xlsx', '.zip')):
            try: os.remove(temp_output.replace('.xlsx', '.zip'))
            except: pass
        return jsonify({'error': f"Gagal memproses file: {str(e)}"}), 500

@app.route('/api/download/<name>', methods=['GET'])
def download_file(name):
    # Security check to prevent directory traversal
    name = os.path.basename(name)
    path_static = os.path.join(app.static_folder, 'history', name)
    if os.path.exists(path_static):
        mimetype = 'application/zip' if name.endswith('.zip') else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        return send_file(path_static, as_attachment=True, download_name=name, mimetype=mimetype)
    return jsonify({'error': 'File tidak ditemukan'}), 404

@app.route('/api/history/summary/<name>', methods=['GET'])
def get_history_summary(name):
    name = os.path.basename(name)
    json_name = name.replace('.xlsx', '.json').replace('.xls', '.json').replace('.zip', '.json')
    json_path = os.path.join(app.static_folder, 'history', json_name)
    if os.path.exists(json_path):
        import json
        with open(json_path, 'r') as f:
            summary = json.load(f)
        return jsonify(summary)
    return jsonify({'error': 'Summary not found'}), 404

@app.route('/api/history', methods=['GET'])
def get_history():
    history_dir = os.path.join(app.static_folder, 'history')
    if not os.path.exists(history_dir):
        os.makedirs(history_dir)
        
    files = []
    
    # 1. Scan static/history
    for name in os.listdir(history_dir):
        if name.endswith('.zip') and not name.startswith('~$') and name.startswith('Hasil_TIF4_'):
            path = os.path.join(history_dir, name)
            stat = os.stat(path)
            json_name = name.replace('.zip', '.json')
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

if __name__ == '__main__':
    # Running locally
    app.run(debug=True, host='127.0.0.1', port=5000)
