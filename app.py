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
        
        # Process the excel file
        process_excel(temp_input, temp_output)
        
        # Clean up temp files after sending the response
        @after_this_request
        def cleanup(response):
            try:
                if temp_input and os.path.exists(temp_input):
                    os.remove(temp_input)
                if temp_output and os.path.exists(temp_output):
                    os.remove(temp_output)
            except Exception as e:
                app.logger.error(f"Gagal menghapus file temp: {e}")
            return response
            
        # Determine output filename based on original filename (e.g. TIF-4 Maret 2026 - Mentah.xlsx -> Hasil_TIF4_Maret_2026.xlsx)
        orig_name = file.filename
        match = re.search(r'(Januari|Februari|Maret|April|Mei|Juni|Juli|Agustus|September|Oktober|November|Desember)\s+\d{4}', orig_name, re.IGNORECASE)
        if match:
            # Capitalize first letter of month
            period_part = match.group(0)
            parts = period_part.split()
            parts[0] = parts[0].capitalize()
            period_part = "_".join(parts)
            out_filename = f"Hasil_TIF4_{period_part}.xlsx"
        else:
            out_filename = "Hasil_TIF4_Olah.xlsx"
            
        # Save a copy to static history
        history_dir = os.path.join(app.static_folder, 'history')
        if not os.path.exists(history_dir):
            os.makedirs(history_dir)
        dest_path = os.path.join(history_dir, out_filename)
        shutil.copy(temp_output, dest_path)
            
        return send_file(temp_output, as_attachment=True, download_name=out_filename, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
        
    except Exception as e:
        # Cleanup immediately if error occurs
        if temp_input and os.path.exists(temp_input):
            try: os.remove(temp_input)
            except: pass
        if temp_output and os.path.exists(temp_output):
            try: os.remove(temp_output)
            except: pass
        return jsonify({'error': f"Gagal memproses file: {str(e)}"}), 500

@app.route('/api/history', methods=['GET'])
def get_history():
    history_dir = os.path.join(app.static_folder, 'history')
    if not os.path.exists(history_dir):
        os.makedirs(history_dir)
        
    seen_filenames = set()
    files = []
    
    # 1. Scan static/history
    for name in os.listdir(history_dir):
        if name.endswith('.xlsx') and not name.startswith('~$') and name.startswith('Hasil_TIF4_'):
            path = os.path.join(history_dir, name)
            stat = os.stat(path)
            seen_filenames.add(name)
            files.append({
                'filename': name,
                'size': stat.st_size,
                'timestamp': stat.st_mtime,
                'url': f'/static/history/{name}'
            })
            
    # 2. Scan project root directory for Hasil_TIF4_*.xlsx
    root_dir = os.path.dirname(os.path.abspath(__file__))
    for name in os.listdir(root_dir):
        if name.endswith('.xlsx') and not name.startswith('~$') and name.startswith('Hasil_TIF4_'):
            if name not in seen_filenames:
                path = os.path.join(root_dir, name)
                stat = os.stat(path)
                seen_filenames.add(name)
                # Copy to static/history so it can be served/downloaded via URL
                shutil.copy(path, os.path.join(history_dir, name))
                files.append({
                    'filename': name,
                    'size': stat.st_size,
                    'timestamp': stat.st_mtime,
                    'url': f'/static/history/{name}'
                })
                
    # Sort by timestamp descending (newest first)
    files.sort(key=lambda x: x['timestamp'], reverse=True)
    return jsonify(files)

@app.route('/api/history/delete/<name>', methods=['DELETE'])
def delete_history(name):
    # Security check to prevent directory traversal
    name = os.path.basename(name)
    deleted = False
    
    # Delete from static/history
    path_static = os.path.join(app.static_folder, 'history', name)
    if os.path.exists(path_static):
        os.remove(path_static)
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
