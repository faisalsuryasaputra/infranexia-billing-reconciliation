import os
import shutil
import tempfile

from flask import Blueprint, request, render_template, send_file, jsonify, current_app

from domain.period import parse_period, report_filename
from infrastructure.cache import invalidate_report_caches
from infrastructure.report_storage import save_report, find_previous_report
from infrastructure.security import validate_file_type, log_security_event, safe_error_response
from service import ReconciliationService

web_bp = Blueprint('web', __name__)

EXCEL_EXTENSIONS = ('.xlsx', '.xls')


def _is_valid_excel(file_storage) -> bool:
    """Cek ekstensi + magic bytes (OOXML 'PK' atau OLE2 .xls)."""
    name = (file_storage.filename or '').lower()
    if not name.endswith(EXCEL_EXTENSIONS):
        return False
    head = file_storage.stream.read(8)
    file_storage.stream.seek(0)
    return validate_file_type(head, 'xlsx') or validate_file_type(head, 'xls')


@web_bp.route('/')
def index():
    """Halaman utama (SPA dashboard)."""
    return render_template('index.html')


@web_bp.route('/favicon.ico')
def favicon():
    return send_file(os.path.join(current_app.static_folder, 'images', 'favicon.ico'), mimetype='image/x-icon')


@web_bp.route('/upload', methods=['POST'])
def upload_file():
    """
    Unggah satu/banyak file Excel mentah tagihan OLO, jalankan rekonsiliasi cepat
    (tanpa generate BA Word/PDF), lalu simpan hasilnya ke riwayat.
    """
    uploaded_files = [f for f in request.files.getlist('files[]') if f and f.filename]
    if not uploaded_files and request.files.get('file') and request.files['file'].filename:
        uploaded_files = [request.files['file']]
    if not uploaded_files:
        return jsonify({'error': 'Tidak ada file yang dipilih.'}), 400

    for f in uploaded_files:
        if not _is_valid_excel(f):
            log_security_event('INVALID_FILE', f'Invalid upload: {f.filename}', request)
            return jsonify({'error': f'File "{f.filename}" bukan Excel yang valid (.xlsx atau .xls).'}), 400

    adj_file = request.files.get('adjustment_file')
    if adj_file and adj_file.filename and not _is_valid_excel(adj_file):
        return jsonify({'error': 'File adjustment harus berupa Excel (.xlsx atau .xls).'}), 400

    work_dir = tempfile.mkdtemp(prefix="rekon_")
    try:
        temp_inputs = []
        for idx, f in enumerate(uploaded_files):
            ext = os.path.splitext(f.filename)[1].lower() or ".xlsx"
            path = os.path.join(work_dir, f"raw_{idx}{ext}")
            f.save(path)
            temp_inputs.append(path)

        temp_adj_file = None
        if adj_file and adj_file.filename:
            temp_adj_file = os.path.join(work_dir, "adjustment" + os.path.splitext(adj_file.filename)[1].lower())
            adj_file.save(temp_adj_file)

        # Periode diambil dari nama file pertama yang memuat "<Bulan> <Tahun>"
        period = next((p for p in (parse_period(f.filename) for f in uploaded_files) if p), None)
        out_filename = report_filename(period)
        period_label = period.billing_label if period else ""
        history_path = find_previous_report(period)

        temp_output = os.path.join(work_dir, out_filename)
        summary = ReconciliationService.process_reconciliation(
            temp_inputs,
            temp_output,
            history_path=history_path,
            period_label=period_label,
            generate_ba=False,
            adjustment_data=request.form.get('adjustment_data'),
            adjustment_file=temp_adj_file,
        )

        if not os.path.exists(temp_output):
            raise RuntimeError("Proses rekonsiliasi tidak menghasilkan file output.")
        save_report(temp_output, out_filename, period_label=period_label, summary=summary)
        invalidate_report_caches()

        return jsonify({
            'success': True,
            'download_url': f'/api/download/{out_filename}',
            'filename': out_filename,
            'period_detected': bool(period),
            'used_previous_month': bool(history_path),
            'summary': summary,
        })
    except Exception as e:
        msg = safe_error_response(e, 'Gagal memproses file. Pastikan format Excel sesuai template data mentah.')
        return jsonify({'error': msg}), 500
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)
