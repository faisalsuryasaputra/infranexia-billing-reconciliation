import os
import io
import tempfile
import re
import shutil
import json
import pandas as pd
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file, current_app
from flask_login import current_user
from service import ReconciliationService
from infrastructure.models import HistoryReport, MasterOlo, Pihak1Config, BaTemplate
from infrastructure.database import db
from infrastructure.doc_generator import BA_TEMPLATES_DIR
from domain.constants import load_dynamic_olo_list, get_olo_info, DEFAULT_PIHAK1
from domain.period import parse_period
from infrastructure.security import sanitize_input, validate_file_type, safe_error_response, log_security_event
from infrastructure.cache import app_cache, invalidate_report_caches
from infrastructure.report_storage import (
    validate_report_name, materialize, read_bytes, save_report, delete_report_group, find_summary,
)

api_bp = Blueprint('api', __name__, url_prefix='/api')

XLSX_MIME = 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
DOCX_MIME = 'application/vnd.openxmlformats-officedocument.wordprocessingml.document'
TEMPLATES_DIR = BA_TEMPLATES_DIR
_TEMPLATE_NAME_RE = re.compile(r'^TIF4_BA-REKON_[A-Z0-9_]+_TEMPLATE\.docx$')


def _invalidate_master_caches():
    for key in ('olos_list', 'domain_olos_list', 'templates_list'):
        app_cache.delete(key)


def _custom_template_path(filename):
    """Path template kustom di disk, hanya untuk nama berpola TIF4_BA-REKON_<ALIAS>_TEMPLATE.docx."""
    if not filename or not _TEMPLATE_NAME_RE.match(filename):
        return None
    return os.path.join(TEMPLATES_DIR, filename)

def _parse_selected_olos():
    if 'selected_olos' in request.form:
        raw = request.form.get('selected_olos', '[]')
        try:
            value = json.loads(raw)
        except ValueError:
            value = request.form.getlist('selected_olos')
    elif request.is_json:
        value = (request.get_json(silent=True) or {}).get('selected_olos', [])
    else:
        value = []
    if not isinstance(value, list):
        return []
    return [sanitize_input(v) for v in value if sanitize_input(v)]


@api_bp.route('/generate-ba', methods=['POST'])
def generate_ba_route():
    work_dir = tempfile.mkdtemp(prefix="ba_")
    try:
        selected_olos = _parse_selected_olos()
        upload = request.files.get('file')
        if upload and upload.filename:
            head = upload.stream.read(8)
            upload.stream.seek(0)
            if not validate_file_type(head, 'xlsx'):
                log_security_event('INVALID_FILE', f'Invalid BA source upload: {upload.filename}', request)
                return jsonify({'error': 'File harus berupa Excel hasil rekonsiliasi (.xlsx) atau ZIP riwayat.'}), 400
            source_name = upload.filename
            ext = '.zip' if source_name.lower().endswith('.zip') else '.xlsx'
            excel_path = os.path.join(work_dir, "ba_input" + ext)
            upload.save(excel_path)
        else:
            payload = request.get_json(silent=True) or {}
            source_name = validate_report_name(request.form.get('filename') or payload.get('filename'))
            if not source_name:
                return jsonify({'error': 'Silakan pilih file dari riwayat atau unggah file Excel hasil rekonsiliasi'}), 400
            excel_path = materialize(source_name)
            if not excel_path:
                return jsonify({'error': f'File {source_name} tidak ditemukan di riwayat'}), 404

        period = parse_period(source_name)
        period_label = period.billing_label if period else ""

        zip_path = ReconciliationService.generate_ba_for_report(
            excel_path=excel_path,
            selected_olos=selected_olos,
            period_label=period_label,
            out_dir=work_dir,
            output_basename=os.path.splitext(os.path.basename(source_name))[0],
        )
        zip_filename = os.path.basename(zip_path)
        save_report(zip_path, zip_filename, period_label=period_label)
        invalidate_report_caches()

        return jsonify({
            'success': True,
            'filename': zip_filename,
            'download_url': f'/api/download/{zip_filename}',
            'message': 'Berita Acara (Word & PDF) berhasil dibuat!'
        })
    except Exception as e:
        msg = safe_error_response(e, 'Gagal generate BA. Silakan coba lagi.')
        return jsonify({'error': msg}), 500
    finally:
        shutil.rmtree(work_dir, ignore_errors=True)


@api_bp.route('/download/<name>', methods=['GET'])
@api_bp.route('/history/download/<name>', methods=['GET'])
def download_file(name):
    name = validate_report_name(name)
    if not name or name.endswith('.json'):
        return jsonify({'error': 'Nama file tidak valid'}), 400
    content = read_bytes(name)
    if content is None:
        return jsonify({'error': 'File tidak ditemukan'}), 404
    mimetype = 'application/zip' if name.endswith('.zip') else XLSX_MIME
    return send_file(io.BytesIO(content), as_attachment=True, download_name=name, mimetype=mimetype)


@api_bp.route('/history/summary/<path:name>', methods=['GET'])
def get_history_summary(name):
    name = validate_report_name(name)
    if not name:
        return jsonify({'error': 'Nama file tidak valid'}), 400
    data = find_summary(name)
    if data is None:
        return jsonify({'error': 'Ringkasan laporan tidak ditemukan'}), 404
    return jsonify(data)


def _sheet_matches_olo(sheet_name, olo_name, aliases):
    sname_upper = sheet_name.upper().strip()
    sname_clean = sname_upper.replace("TIF-4 ", "").strip()
    olo_upper = olo_name.upper().strip()
    return (
        sname_clean == olo_upper
        or olo_upper in sname_upper
        or (len(sname_clean) >= 3 and sname_clean in olo_upper)
        or any(len(al) >= 3 and al in sname_upper for al in aliases)
    )


@api_bp.route('/inspect-excel', methods=['POST'])
def inspect_excel():
    f = request.files.get('file')
    if not f or not f.filename:
        return jsonify({'error': 'Tidak ada file yang diunggah'}), 400

    head = f.stream.read(8)
    f.stream.seek(0)
    if not validate_file_type(head, 'xlsx'):
        log_security_event('INVALID_FILE', f'Invalid file type uploaded: {f.filename}', request)
        return jsonify({'error': 'File bukan format Excel (.xlsx) yang valid'}), 400

    try:
        # Hanya membaca nama sheet: tidak perlu menyimpan ke disk
        xl = pd.ExcelFile(io.BytesIO(f.read()), engine="openpyxl")
        detected = set()
        for olo_dict in load_dynamic_olo_list():
            olo = olo_dict['name']
            aliases = [str(a).upper().strip() for a in (olo_dict.get('aliases') or [])]
            if any(_sheet_matches_olo(s, olo, aliases) for s in xl.sheet_names):
                detected.add(olo)
        return jsonify({'success': True, 'olos': sorted(detected)})
    except Exception as e:
        msg = safe_error_response(e, 'Gagal memproses file Excel.')
        return jsonify({'error': msg}), 500

@api_bp.route('/analytics', methods=['GET'])
def get_analytics():
    cached = app_cache.get('analytics_data')
    if cached is not None:
        return jsonify(cached)
    from service.analytics_service import get_live_analytics_data
    result = get_live_analytics_data()
    app_cache.set('analytics_data', result)
    return jsonify(result)

@api_bp.route('/history', methods=['GET'])
def get_history():
    cached = app_cache.get('history_list')
    if cached is not None:
        return jsonify(cached)
    reports = HistoryReport.query.order_by(HistoryReport.created_at.desc()).all()
    
    files = []
    for r in reports:
        files.append({
            'filename': r.filename,
            'size': r.size_bytes,
            'timestamp': r.created_at.timestamp() if r.created_at else 0,
            'url': f'/api/download/{r.filename}',
            'has_summary': bool(r.summary_data)
        })
        
    app_cache.set('history_list', files)
    return jsonify(files)

@api_bp.route('/history/delete/<path:name>', methods=['DELETE', 'POST'])
def delete_history(name):
    name = validate_report_name(name)
    if not name:
        return jsonify({'error': 'Nama file tidak valid'}), 400
    try:
        removed = delete_report_group(name)
    except Exception as e:
        db.session.rollback()
        msg = safe_error_response(e, 'Gagal menghapus laporan.')
        return jsonify({'error': msg}), 500
    finally:
        invalidate_report_caches()
    if not removed:
        return jsonify({'error': 'Laporan tidak ditemukan'}), 404
    log_security_event('REPORT_DELETED', f'Report {name} deleted', request)
    return jsonify({'success': True, 'message': 'Laporan berhasil dihapus'})

@api_bp.route('/olos', methods=['GET'])
def get_master_olos():
    cached = app_cache.get('olos_list')
    if cached is not None:
        return jsonify(cached)
    olos = load_dynamic_olo_list()
    res = {'success': True, 'olos': olos}
    app_cache.set('olos_list', res)
    return jsonify(res)

@api_bp.route('/olos', methods=['POST'])
def save_master_olo():
    try:
        data = request.json or {}
        original_name = sanitize_input(data.get('original_name', ''))
        name = sanitize_input(data.get('name', ''))
        area = sanitize_input(data.get('area', 'KALIMANTAN') or 'KALIMANTAN').upper()
        if not area: area = '-'
        kontrak = sanitize_input(data.get('kontrak', ''))
        account = sanitize_input(data.get('account', ''))
        aliases_raw = data.get('aliases', [])
        
        pihak2_nama = sanitize_input(data.get('pihak2_nama', ''))
        pihak2_jabatan = sanitize_input(data.get('pihak2_jabatan', ''))
        pihak2_perusahaan = sanitize_input(data.get('pihak2_perusahaan', ''))
        pihak2_alamat = sanitize_input(data.get('pihak2_alamat', ''))
        
        if not name:
            return jsonify({'error': 'Nama OLO wajib diisi'}), 400
            
        if area not in ['KALIMANTAN', 'KTI', '-']:
            area = '-'

        aliases = [name.upper()]
        if isinstance(aliases_raw, str) and aliases_raw.strip():
            aliases = [a.strip().upper() for a in aliases_raw.split(',') if a.strip()]
            if name.upper() not in aliases:
                aliases.insert(0, name.upper())
        elif isinstance(aliases_raw, list) and aliases_raw:
            aliases = [str(a).strip().upper() for a in aliases_raw if str(a).strip()]

        status = 'VERIFIED' if area in ['KALIMANTAN', 'KTI'] else 'PENDING_REVIEW'

        existing = None
        if original_name:
            existing = MasterOlo.query.filter_by(name=original_name).first()
        if not existing:
            existing = MasterOlo.query.filter_by(name=name).first()
            
        if existing:
            existing.name = name
            existing.area = area
            existing.status = status
            if kontrak: existing.kontrak = kontrak
            if account: existing.account = account
            if aliases: existing.aliases = aliases
            if pihak2_nama: existing.pihak2_nama = pihak2_nama
            if pihak2_jabatan: existing.pihak2_jabatan = pihak2_jabatan
            if pihak2_perusahaan: existing.pihak2_perusahaan = pihak2_perusahaan
            if pihak2_alamat: existing.pihak2_alamat = pihak2_alamat
        else:
            new_olo = MasterOlo(
                name=name,
                area=area,
                kontrak=kontrak or f"000/{area}/2026",
                account=account or "-",
                aliases=aliases,
                status=status,
                pihak2_nama=pihak2_nama,
                pihak2_jabatan=pihak2_jabatan,
                pihak2_perusahaan=pihak2_perusahaan,
                pihak2_alamat=pihak2_alamat
            )
            db.session.add(new_olo)
            
        db.session.commit()
        _invalidate_master_caches()
        return jsonify({'success': True, 'message': f'Mitra OLO {name} berhasil disimpan!'})
    except Exception as e:
        msg = safe_error_response(e, 'Gagal menyimpan OLO.')
        return jsonify({'error': msg}), 500

@api_bp.route('/pihak1', methods=['GET'])
def get_pihak1_config():
    try:
        config = Pihak1Config.query.first()
        if config:
            return jsonify({'success': True, 'pihak1': config.to_dict()})
        else:
            return jsonify({'success': True, 'pihak1': dict(DEFAULT_PIHAK1)})
    except Exception as e:
        msg = safe_error_response(e, 'Gagal membaca konfigurasi Pihak I.')
        return jsonify({'error': msg}), 500

@api_bp.route('/pihak1', methods=['POST'])
def save_pihak1_config():
    try:
        data = request.json or {}
        nama = sanitize_input(data.get('nama', ''))
        jabatan = sanitize_input(data.get('jabatan', ''))
        perusahaan = sanitize_input(data.get('perusahaan', ''))
        alamat = sanitize_input(data.get('alamat', ''))
        
        if not nama or not jabatan:
            return jsonify({'error': 'Nama dan Jabatan Pihak I wajib diisi'}), 400

        config = Pihak1Config.query.first()
        if config:
            config.nama = nama
            config.jabatan = jabatan
            config.perusahaan = perusahaan or DEFAULT_PIHAK1['perusahaan']
            config.alamat = alamat or DEFAULT_PIHAK1['alamat']
        else:
            config = Pihak1Config(
                nama=nama,
                jabatan=jabatan,
                perusahaan=perusahaan or DEFAULT_PIHAK1['perusahaan'],
                alamat=alamat or DEFAULT_PIHAK1['alamat']
            )
            db.session.add(config)
            
        db.session.commit()
        _invalidate_master_caches()
        return jsonify({'success': True, 'message': 'Pengaturan Pejabat Telkom (Pihak I) berhasil diperbarui!'})
    except Exception as e:
        msg = safe_error_response(e, 'Gagal menyimpan konfigurasi Pihak I.')
        return jsonify({'error': msg}), 500

@api_bp.route('/olos/<name>', methods=['DELETE'])
def delete_master_olo(name):
    try:
        olo = MasterOlo.query.filter_by(name=name.strip()).first()
        if not olo:
            return jsonify({'error': f'Mitra OLO {name} tidak ditemukan'}), 404
            
        db.session.delete(olo)
        db.session.commit()
        _invalidate_master_caches()
        return jsonify({'success': True, 'message': f'Mitra OLO {name} berhasil dihapus'})
    except Exception as e:
        msg = safe_error_response(e, 'Gagal menghapus OLO.')
        return jsonify({'error': msg}), 500

@api_bp.route('/templates', methods=['GET'])
def get_ba_templates():
    cached = app_cache.get('templates_list')
    if cached is not None:
        return jsonify(cached)
    try:
        olos = load_dynamic_olo_list()
        
        pihak1_global = {}
        try:
            p1_obj = Pihak1Config.query.first()
            if p1_obj:
                pihak1_global = p1_obj.to_dict()
        except Exception:
            pass
        if not pihak1_global:
            pihak1_global = dict(DEFAULT_PIHAK1)

        # Fetch lightweight template metadata (EXCLUDE heavy binary blob)
        db_templates = BaTemplate.query.with_entities(
            BaTemplate.id, BaTemplate.olo_alias, BaTemplate.filename,
            BaTemplate.file_size, BaTemplate.is_master, BaTemplate.updated_at
        ).all()
        db_tpl_map = {t.olo_alias.upper(): t for t in db_templates}

        # Master Template
        master_tpl = next((t for t in db_templates if t.is_master), None)
        master_size_kb = round(master_tpl.file_size / 1024, 1) if master_tpl else 45.2
        master_mtime = master_tpl.updated_at.strftime("%d-%m-%Y %H:%M") if (master_tpl and master_tpl.updated_at) else datetime.now().strftime("%d-%m-%Y %H:%M")

        template_list = []
        
        # 1. Master Template Row
        template_list.append({
            'olo': 'UNIVERSAL MASTER TEMPLATE',
            'alias': 'MASTER_BA',
            'filename': master_tpl.filename if master_tpl else 'MASTER_BA_TEMPLATE.docx',
            'is_master': True,
            'has_custom_file': False,
            'area': 'SEMUA AREA',
            'kontrak': 'Dinamis per OLO',
            'account': 'Dinamis per OLO',
            'pihak1_nama': pihak1_global.get('nama', '-'),
            'pihak1_jabatan': pihak1_global.get('jabatan', '-'),
            'pihak2_nama': 'Dinamis per OLO',
            'pihak2_jabatan': 'Direktur / Penanggung Jawab',
            'pihak2_perusahaan': 'Badan Usaha Mitra OLO',
            'pihak2_alamat': 'Alamat Resmi Mitra OLO',
            'size_kb': master_size_kb,
            'updated_at': master_mtime
        })

        # 2. Per-OLO Template Configuration Rows
        seen_olos = set()
        custom_olo_rows = []
        master_olo_rows = []

        templates_dir = TEMPLATES_DIR

        for o in olos:
            olo_name = str(o.get('name', '')).strip()
            if not olo_name or olo_name.upper() in seen_olos:
                continue
            seen_olos.add(olo_name.upper())
            
            aliases = list(o.get('aliases', []) or [])
            info = get_olo_info(olo_name)
            if info and info.get('aliases'):
                for a in info.get('aliases'):
                    if a not in aliases:
                        aliases.append(a)
                        
            candidate_names = [olo_name] + aliases
            has_custom_file = False
            custom_filename = ""
            matched_alias = re.sub(r'[^A-Z0-9_]', '', olo_name.upper().replace(" ", "_"))
            tpl_obj = None
            
            for cand in candidate_names:
                clean_cand = re.sub(r'[^A-Z0-9_]', '', str(cand).upper().replace(" ", "_"))
                if clean_cand in db_tpl_map:
                    tpl_obj = db_tpl_map[clean_cand]
                    has_custom_file = True
                    custom_filename = tpl_obj.filename
                    matched_alias = clean_cand
                    break
            
            # Disk fallback check
            if not has_custom_file:
                for cand in candidate_names:
                    clean_cand = re.sub(r'[^A-Z0-9_]', '', str(cand).upper().replace(" ", "_"))
                    cand_filename = f"TIF4_BA-REKON_{clean_cand}_TEMPLATE.docx"
                    cand_path = os.path.join(templates_dir, cand_filename)
                    if os.path.exists(cand_path):
                        has_custom_file = True
                        custom_filename = cand_filename
                        matched_alias = clean_cand
                        break

            if has_custom_file and tpl_obj:
                size_kb = round(tpl_obj.file_size / 1024, 1)
                mtime_str = tpl_obj.updated_at.strftime("%d-%m-%Y %H:%M") if tpl_obj.updated_at else datetime.now().strftime("%d-%m-%Y %H:%M")
                active_filename = custom_filename
            elif has_custom_file:
                size_kb = 35.0
                mtime_str = datetime.now().strftime("%d-%m-%Y %H:%M")
                active_filename = custom_filename
            else:
                size_kb = master_size_kb
                mtime_str = master_mtime
                active_filename = "MASTER_BA_TEMPLATE.docx"

            p2_pt = o.get('pihak2_perusahaan', '')
            if not p2_pt:
                p2_pt = olo_name if olo_name.upper().startswith("PT") else f"PT {olo_name}"

            row_data = {
                'olo': olo_name,
                'alias': matched_alias,
                'filename': active_filename,
                'is_master': False,
                'has_custom_file': has_custom_file,
                'area': o.get('area', 'KALIMANTAN'),
                'kontrak': o.get('kontrak', '-'),
                'account': o.get('account', '-'),
                'pihak1_nama': pihak1_global.get('nama', '-'),
                'pihak1_jabatan': pihak1_global.get('jabatan', '-'),
                'pihak2_nama': o.get('pihak2_nama', 'Direktur'),
                'pihak2_jabatan': o.get('pihak2_jabatan', 'Direktur'),
                'pihak2_perusahaan': p2_pt,
                'pihak2_alamat': o.get('pihak2_alamat', '-'),
                'size_kb': size_kb,
                'updated_at': mtime_str
            }
            if has_custom_file:
                custom_olo_rows.append(row_data)
            else:
                master_olo_rows.append(row_data)

        custom_olo_rows.sort(key=lambda x: x['olo'])
        master_olo_rows.sort(key=lambda x: x['olo'])

        template_list.extend(custom_olo_rows)
        template_list.extend(master_olo_rows)

        res = {'success': True, 'templates': template_list}
        app_cache.set('templates_list', res)
        return jsonify(res)
    except Exception as e:
        msg = safe_error_response(e, 'Gagal mengambil daftar template.')
        return jsonify({'error': msg}), 500

@api_bp.route('/templates/save-config', methods=['POST'])
def save_ba_template_config():
    try:
        data = request.json or {}
        olo_name = sanitize_input(data.get('olo', '')).upper()
        if not olo_name:
            return jsonify({'error': 'Nama Mitra OLO wajib diisi'}), 400

        area = sanitize_input(data.get('area', 'KALIMANTAN')).upper()
        kontrak = sanitize_input(data.get('kontrak', '-'))
        account = sanitize_input(data.get('account', '-'))
        pihak2_nama = sanitize_input(data.get('pihak2_nama', ''))
        pihak2_jabatan = sanitize_input(data.get('pihak2_jabatan', ''))
        pihak2_perusahaan = sanitize_input(data.get('pihak2_perusahaan', ''))
        pihak2_alamat = sanitize_input(data.get('pihak2_alamat', ''))

        # Update or Insert to MasterOlo
        olo_obj = MasterOlo.query.filter_by(name=olo_name).first()
        if not olo_obj:
            clean_alias = re.sub(r'[^A-Z0-9_]', '', olo_name.replace(" ", "_"))
            olo_obj = MasterOlo(
                name=olo_name,
                area=area,
                kontrak=kontrak or '-',
                account=account or '-',
                aliases=[olo_name, clean_alias],
                status='VERIFIED',
                pihak2_nama=pihak2_nama or 'Direktur',
                pihak2_jabatan=pihak2_jabatan or 'Direktur',
                pihak2_perusahaan=pihak2_perusahaan or f"PT {olo_name}",
                pihak2_alamat=pihak2_alamat or '-'
            )
            db.session.add(olo_obj)
        else:
            olo_obj.area = area
            olo_obj.kontrak = kontrak or '-'
            olo_obj.account = account or '-'
            olo_obj.status = 'VERIFIED'
            if pihak2_nama: olo_obj.pihak2_nama = pihak2_nama
            if pihak2_jabatan: olo_obj.pihak2_jabatan = pihak2_jabatan
            if pihak2_perusahaan: olo_obj.pihak2_perusahaan = pihak2_perusahaan
            if pihak2_alamat: olo_obj.pihak2_alamat = pihak2_alamat

        db.session.commit()
        _invalidate_master_caches()
        return jsonify({
            'success': True,
            'message': f'Konfigurasi Template BA untuk {olo_name} berhasil disimpan ke Daftar Template Terpasang!'
        })
    except Exception as e:
        msg = safe_error_response(e, 'Gagal menyimpan template OLO.')
        return jsonify({'error': msg}), 500

@api_bp.route('/templates/upload', methods=['POST'])
def upload_ba_template():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'Tidak ada berkas file yang diunggah'}), 400
        
        file = request.files['file']
        olo_alias = sanitize_input(request.form.get('olo_alias', '')).upper()
        
        if not file or not file.filename:
            return jsonify({'error': 'Berkas file tidak boleh kosong'}), 400
            
        if not file.filename.endswith('.docx'):
            return jsonify({'error': 'Berkas harus berformat Word (.docx)'}), 400

        # Validate file type via magic bytes
        first_bytes = file.read(4)
        file.seek(0)
        if not validate_file_type(first_bytes, 'docx'):
            log_security_event('INVALID_FILE', f'Invalid docx file uploaded: {file.filename}', request)
            return jsonify({'error': 'File bukan format Word (.docx) yang valid'}), 400
            
        if not olo_alias:
            return jsonify({'error': 'Alias / Nama OLO untuk template wajib ditentukan'}), 400
            
        clean_alias = re.sub(r'[^A-Z0-9_]', '', olo_alias.replace(" ", "_"))
        if not clean_alias:
            return jsonify({'error': 'Alias OLO hanya boleh berisi huruf, angka, dan underscore'}), 400
        target_filename = f"TIF4_BA-REKON_{clean_alias}_TEMPLATE.docx"

        content = file.read()
        file_size = len(content)

        # 1. Save to Database (BaTemplate)
        existing_tpl = BaTemplate.query.filter_by(olo_alias=clean_alias).first()
        if existing_tpl:
            existing_tpl.filename = target_filename
            existing_tpl.file_content = content
            existing_tpl.file_size = file_size
            existing_tpl.is_master = False
        else:
            new_tpl = BaTemplate(
                olo_alias=clean_alias,
                filename=target_filename,
                file_content=content,
                file_size=file_size,
                is_master=False
            )
            db.session.add(new_tpl)
        db.session.commit()
        app_cache.delete('templates_list')

        # 2. Also save to disk as local cache
        try:
            os.makedirs(TEMPLATES_DIR, exist_ok=True)
            with open(os.path.join(TEMPLATES_DIR, target_filename), 'wb') as fp:
                fp.write(content)
        except OSError as e_disk:
            current_app.logger.warning("Gagal menulis cache template ke disk: %s", e_disk)
        
        return jsonify({
            'success': True,
            'message': f'Template BA untuk OLO {clean_alias} ({target_filename}) berhasil disimpan ke database!',
            'filename': target_filename
        })
    except Exception as e:
        msg = safe_error_response(e, 'Gagal mengunggah template.')
        return jsonify({'error': msg}), 500

@api_bp.route('/templates/download/<filename>', methods=['GET'])
def download_ba_template(filename):
    try:
        # 1. Try from Database BLOB
        clean_alias = re.sub(r'[^A-Z0-9_]', '', filename.replace('.docx', '').replace('TIF4_BA-REKON_', '').replace('_TEMPLATE', '').upper())
        tpl = BaTemplate.query.filter(
            (BaTemplate.filename == filename) | (BaTemplate.olo_alias == clean_alias) | (BaTemplate.olo_alias == filename.replace('.docx', '').upper())
        ).first()
        
        if tpl and tpl.file_content:
            return send_file(
                io.BytesIO(tpl.file_content),
                as_attachment=True,
                download_name=tpl.filename,
                mimetype=DOCX_MIME
            )

        # 2. Disk fallback (hanya nama template BA yang sah)
        target_path = (os.path.join(TEMPLATES_DIR, filename) if filename == "MASTER_BA_TEMPLATE.docx"
                       else _custom_template_path(filename))
        if target_path and os.path.exists(target_path):
            return send_file(target_path, as_attachment=True, download_name=filename, mimetype=DOCX_MIME)
        return jsonify({'error': 'File template tidak ditemukan'}), 404
    except Exception as e:
        msg = safe_error_response(e, 'Gagal mengunduh template.')
        return jsonify({'error': msg}), 500

@api_bp.route('/templates/<filename>', methods=['DELETE'])
def delete_ba_template(filename):
    try:
        if filename == "MASTER_BA_TEMPLATE.docx":
            return jsonify({'error': 'Universal Master Template tidak boleh dihapus'}), 400

        clean_name = re.sub(r'[^A-Z0-9_]', '', filename.replace('.docx', '').replace('TIF4_BA-REKON_', '').replace('_TEMPLATE', '').upper())
        
        # 1. Delete from Database
        deleted_db = False
        tpl = BaTemplate.query.filter(
            (BaTemplate.filename == filename) | (BaTemplate.olo_alias == clean_name)
        ).first()
        if tpl:
            db.session.delete(tpl)
            db.session.commit()
            deleted_db = True

        # 2. Delete from disk (hanya berkas berpola template kustom)
        target_path = _custom_template_path(filename)
        if target_path and os.path.exists(target_path):
            os.remove(target_path)
            deleted_db = True

        if deleted_db:
            app_cache.delete('templates_list')
            return jsonify({'success': True, 'message': f'Berkas template {filename} berhasil dihapus dari database'})
        return jsonify({'error': 'File template tidak ditemukan'}), 404
    except Exception as e:
        msg = safe_error_response(e, 'Gagal menghapus template.')
        return jsonify({'error': msg}), 500

@api_bp.route('/scmaps/status', methods=['GET'])
def get_scmaps_status():
    """
    API Endpoint: Mengecek status koneksi & jumlah record dari SC MAPS Retail Orders API.
    """
    try:
        from service.scmaps_api_service import SCMapsAPIService
        baseline = SCMapsAPIService.get_api_baseline_maps()
        return jsonify({
            'success': True,
            'status': baseline.get('stats', {})
        })
    except Exception as e:
        msg = safe_error_response(e, 'Gagal mengecek SC MAPS API.')
        return jsonify({'error': msg}), 500


@api_bp.route('/adjustment/template', methods=['GET'])
def download_adjustment_template():
    """
    Mengunduh berkas Excel template kosong berformat standar untuk pengisian data Tabel C (Rapel/Adjustment).
    """
    import io
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    ws = wb.active
    ws.title = "Data Adjustment"
    ws.sheet_view.showGridLines = True

    headers = [
        "OLO", "NO_ORDER", "LAYANAN", "BW_MBPS", "OTC", "MRC", 
        "SID", "NO_INTERNET", "TANGGAL_AKTIVASI", "TAGIHAN_OTC", 
        "TAGIHAN_MRC", "ADD_ON", "SUB_TOTAL", "LOKASI", "ALAMAT", 
        "BULAN", "KETERANGAN"
    ]

    header_fill = PatternFill("solid", fgColor="1F4E78")
    header_font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
    thin = Side(style="thin", color="D3D3D3")
    border = Border(left=thin, right=thin, top=thin, bottom=thin)

    for col_idx, h in enumerate(headers, 1):
        cell = ws.cell(row=1, column=col_idx, value=h)
        cell.fill = header_fill
        cell.font = header_font
        cell.alignment = Alignment(horizontal="center", vertical="center")
        cell.border = border

    # Sample Guidance Rows
    sample_rows = [
        ["AULIANET", "ORD-2026-001", "Bitstream Standard", 50, 500000, 290000, "1029381", "1223344556", "2026-01-15", 0, 290000, 0, 290000, "Pontianak", "Jl. Gajah Mada No. 12", "Januari 2026", "Rapel Invoice Jan 2026"],
        ["JEFFNET", "ORD-2026-002", "Bitstream Standard", 20, 500000, 175000, "1029382", "1223344557", "2026-01-20", 500000, 175000, 0, 675000, "Banjarmasin", "Jl. A. Yani Km 5", "Januari 2026", "Aktivasi Telat Terbit SID"]
    ]

    for row_idx, r_data in enumerate(sample_rows, 2):
        for col_idx, val in enumerate(r_data, 1):
            cell = ws.cell(row=row_idx, column=col_idx, value=val)
            cell.border = border
            if col_idx in [5, 6, 10, 11, 12, 13]:
                cell.number_format = "#,##0"
                cell.alignment = Alignment(horizontal="right", vertical="center")
            elif col_idx in [1, 4, 7, 8, 9, 16]:
                cell.alignment = Alignment(horizontal="center", vertical="center")

    # Column Widths
    widths = [14, 16, 20, 10, 12, 12, 14, 16, 16, 14, 14, 10, 14, 16, 30, 14, 25]
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w

    output = io.BytesIO()
    wb.save(output)
    output.seek(0)

    return send_file(
        output,
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        as_attachment=True,
        download_name="Template_Adjustment_TIF4.xlsx"
    )


@api_bp.route('/adjustment/tarifs', methods=['GET'])
def get_adjustment_tarifs():
    """
    Mengembalikan daftar paket layanan standar dan tarif kontrak per OLO.
    """
    packages = [
        {"name": "Bitstream Standard 10 Mbps",  "layanan": "Bitstream Standard", "bw": 10,  "mrc": 160000, "otc": 500000},
        {"name": "Bitstream Standard 20 Mbps",  "layanan": "Bitstream Standard", "bw": 20,  "mrc": 175000, "otc": 500000},
        {"name": "Bitstream Standard 30 Mbps",  "layanan": "Bitstream Standard", "bw": 30,  "mrc": 200000, "otc": 500000},
        {"name": "Bitstream Standard 40 Mbps",  "layanan": "Bitstream Standard", "bw": 40,  "mrc": 220000, "otc": 500000},
        {"name": "Bitstream Standard 50 Mbps",  "layanan": "Bitstream Standard", "bw": 50,  "mrc": 290000, "otc": 500000},
        {"name": "Bitstream Standard 100 Mbps", "layanan": "Bitstream Standard", "bw": 100, "mrc": 400000, "otc": 500000},
        {"name": "Bitstream Standard 200 Mbps", "layanan": "Bitstream Standard", "bw": 200, "mrc": 600000, "otc": 500000},
        {"name": "Bitstream Lite 50 Mbps",      "layanan": "Bitstream Lite",     "bw": 50,  "mrc": 235000, "otc": 500000},
        {"name": "Bitstream Lite 100 Mbps",     "layanan": "Bitstream Lite",     "bw": 100, "mrc": 310000, "otc": 500000},
        {"name": "Bitstream Lite 200 Mbps",     "layanan": "Bitstream Lite",     "bw": 200, "mrc": 500000, "otc": 500000},
        {"name": "VULA Lite (1G)",              "layanan": "VULA Lite",          "bw": 1000,"mrc": 160000, "otc": 350000},
        {"name": "VULA Standard (2.5G)",        "layanan": "VULA Standard",      "bw": 2500,"mrc": 180000, "otc": 350000},
    ]
    return jsonify({
        "success": True,
        "packages": packages
    })


@api_bp.route('/health', methods=['GET'])
def health_check():
    """
    Health check untuk Docker/monitoring (publik). Detail internal (jumlah record,
    runtime, cache) hanya ditampilkan untuk pengguna yang sudah login.
    """
    import time
    from infrastructure.models import User
    from infrastructure.pdf import find_soffice

    t0 = time.time()
    db_ok = False
    db_latency_ms = None
    try:
        db_ok = db.session.execute(db.text('SELECT 1')).scalar() == 1
        db_latency_ms = round((time.time() - t0) * 1000, 2)
    except Exception as e:
        db.session.rollback()
        current_app.logger.error("Health check DB error: %s", e)

    body = {
        'status': 'healthy' if db_ok else 'degraded',
        'service': 'Infranexia Billing Reconciliation API',
        'version': '2.1.0',
        'timestamp': datetime.utcnow().isoformat() + 'Z',
        'database': {'status': 'connected' if db_ok else 'disconnected'},
    }

    if db_ok and current_user.is_authenticated:
        db_uri = str(current_app.config.get('SQLALCHEMY_DATABASE_URI', ''))
        dialect = db_uri.split(':', 1)[0].split('+', 1)[0]
        body['database'].update({
            'type': {'postgresql': 'PostgreSQL', 'mysql': 'MySQL', 'sqlite': 'SQLite'}.get(dialect, dialect),
            'latency_ms': db_latency_ms,
            'records': {
                'users': User.query.count(),
                'olos': MasterOlo.query.count(),
                'templates': BaTemplate.query.count(),
                'history_reports': HistoryReport.query.count(),
            },
        })
        body['cache'] = app_cache.stats()
        body['runtime'] = {'libreoffice_pdf_engine': 'available' if find_soffice() else 'not_found'}

    return jsonify(body), (200 if db_ok else 503)


@api_bp.route('/openapi.json', methods=['GET'])
def get_openapi_spec():
    """
    Returns OpenAPI 3.0.3 Specification for Infranexia REST API.
    """
    spec = {
        "openapi": "3.0.3",
        "info": {
            "title": "Infranexia Billing Reconciliation REST API",
            "description": "Executive Revenue Intelligence & Automated TIF-4 Billing Reconciliation System API",
            "version": "2.1.0",
            "contact": {
                "name": "Faisal Surya Saputra (Sales Support & Commercial Kalimantan)",
                "email": "commercial@telkominfra.co.id"
            }
        },
        "servers": [{"url": "/", "description": "Server ini"}],
        "paths": {
            "/api/health": {
                "get": {
                    "summary": "Health Check & System Status",
                    "description": "Returns status of Database, In-Memory Cache, and LibreOffice PDF runtime.",
                    "responses": {
                        "200": {"description": "Service is healthy"},
                        "503": {"description": "Service is degraded / DB unavailable"}
                    }
                }
            },
            "/api/olos": {
                "get": {
                    "summary": "Get All Master OLOs",
                    "description": "Returns directory of 150+ licensed operators with area and signing authority.",
                    "responses": {"200": {"description": "List of OLOs"}}
                },
                "post": {
                    "summary": "Create or Update Master OLO",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {
                                    "type": "object",
                                    "properties": {
                                        "name": {"type": "string"},
                                        "area": {"type": "string"},
                                        "kontrak": {"type": "string"},
                                        "account": {"type": "string"},
                                        "pihak2_nama": {"type": "string"},
                                        "pihak2_jabatan": {"type": "string"},
                                        "pihak2_perusahaan": {"type": "string"},
                                        "pihak2_alamat": {"type": "string"}
                                    }
                                }
                            }
                        }
                    },
                    "responses": {"200": {"description": "OLO saved successfully"}}
                }
            },
            "/api/templates": {
                "get": {
                    "summary": "Get All BA Templates",
                    "description": "Returns metadata of Universal Master and custom Word templates.",
                    "responses": {"200": {"description": "List of templates"}}
                }
            },
            "/api/analytics": {
                "get": {
                    "summary": "Get Revenue Analytics & KPI Data",
                    "responses": {"200": {"description": "Live KPI and mutation metrics"}}
                }
            },
            "/api/history": {
                "get": {
                    "summary": "Get Report History",
                    "responses": {"200": {"description": "List of reconciliation output files"}}
                }
            },
            "/api/pihak1": {
                "get": {
                    "summary": "Get Pihak I (Telkom Infra) Configuration",
                    "responses": {"200": {"description": "Pihak I details"}}
                },
                "post": {
                    "summary": "Update Pihak I Configuration",
                    "responses": {"200": {"description": "Pihak I updated"}}
                }
            },
            "/api/generate-ba": {
                "post": {
                    "summary": "Generate Mass Berita Acara (Word & PDF)",
                    "responses": {"200": {"description": "ZIP file generated with Word and PDF"}}
                }
            }
        }
    }
    return jsonify(spec)


@api_bp.route('/docs', methods=['GET'])
def swagger_ui():
    """
    Renders interactive Swagger UI for Infranexia API documentation.
    """
    html = """<!DOCTYPE html>
<html lang="id">
<head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Infranexia API Documentation — Swagger UI</title>
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css">
    <link rel="shortcut icon" href="/static/images/favicon.ico">
    <style>
        body { margin: 0; background: #fafafa; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; }
        .topbar { background-color: #1e3a8a !important; padding: 10px 20px; }
        .topbar-wrapper img { content: url('/static/images/logo_white.png'); height: 32px; width: auto; }
        .swagger-ui .info .title { color: #1e3a8a; }
    </style>
</head>
<body>
    <div id="swagger-ui"></div>
    <script src="https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js"></script>
    <script>
        window.onload = () => {
            window.ui = SwaggerUIBundle({
                url: '/api/openapi.json',
                dom_id: '#swagger-ui',
                presets: [
                    SwaggerUIBundle.presets.apis,
                    SwaggerUIBundle.SwaggerUIStandalonePreset
                ],
                layout: "BaseLayout",
                deepLinking: true,
                docExpansion: "list"
            });
        };
    </script>
</body>
</html>"""
    return html, 200, {'Content-Type': 'text/html; charset=utf-8'}


