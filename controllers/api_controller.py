import os
import tempfile
import re
import shutil
import json
import pandas as pd
from datetime import datetime
from flask import Blueprint, request, jsonify, send_file, current_app
from service import ReconciliationService
from infrastructure.models import HistoryReport, MasterOlo, Pihak1Config
from infrastructure.database import db
from domain.constants import load_dynamic_olo_list, get_olo_info

api_bp = Blueprint('api', __name__, url_prefix='/api')

@api_bp.route('/generate-ba', methods=['POST'])
def generate_ba_route():
    try:
        history_dir = os.path.join(current_app.static_folder, 'history')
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
        
        existing_zip = HistoryReport.query.filter_by(filename=zip_filename).first()
        file_size = os.path.getsize(zip_path) if os.path.exists(zip_path) else 0
        if existing_zip:
            existing_zip.period_label = period_label
            existing_zip.size_bytes = file_size
        else:
            report_zip = HistoryReport(
                filename=zip_filename,
                period_label=period_label,
                file_type='zip',
                size_bytes=file_size,
                summary_data={}
            )
            db.session.add(report_zip)
        db.session.commit()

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

@api_bp.route('/download/<name>', methods=['GET'])
def download_file(name):
    name = os.path.basename(name)
    path_static = os.path.join(current_app.static_folder, 'history', name)
    if os.path.exists(path_static):
        mimetype = 'application/zip' if name.endswith('.zip') else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        return send_file(path_static, as_attachment=True, download_name=name, mimetype=mimetype)
    return jsonify({'error': 'File tidak ditemukan'}), 404

@api_bp.route('/history/summary/<name>', methods=['GET'])
def get_history_summary(name):
    name = os.path.basename(name)
    base_name = name.replace('.xlsx', '').replace('.zip', '')
    
    report = HistoryReport.query.filter(HistoryReport.filename.startswith(base_name)).filter(HistoryReport.summary_data != None).first()
    if report and report.summary_data:
        return jsonify(report.summary_data)
        
    return jsonify({'error': 'Summary not found'}), 404

@api_bp.route('/inspect-excel', methods=['POST'])
def inspect_excel():
    if 'file' not in request.files:
        return jsonify({'error': 'Tidak ada file yang diunggah'}), 400
    
    f = request.files['file']
    if f.filename == '':
        return jsonify({'error': 'Nama file kosong'}), 400
        
    try:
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

@api_bp.route('/analytics', methods=['GET'])
def get_analytics():
    from service.analytics_service import get_live_analytics_data
    result = get_live_analytics_data()
    return jsonify(result)

@api_bp.route('/history', methods=['GET'])
def get_history():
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
        
    return jsonify(files)

@api_bp.route('/history/delete/<name>', methods=['DELETE'])
def delete_history(name):
    name = os.path.basename(name)
    history_dir = os.path.join(current_app.static_folder, 'history')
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
                    
    root_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    path_root = os.path.join(root_dir, name)
    if os.path.exists(path_root):
        try:
            os.remove(path_root)
            deleted = True
        except Exception:
            pass

    reports_to_delete = HistoryReport.query.filter(HistoryReport.filename.startswith(base_prefix)).all()
    if reports_to_delete:
        for r in reports_to_delete:
            db.session.delete(r)
        db.session.commit()
        deleted = True
        
    if deleted:
        return jsonify({'success': True})
    return jsonify({'error': 'File tidak ditemukan'}), 404

@api_bp.route('/olos', methods=['GET'])
def get_master_olos():
    olos = load_dynamic_olo_list()
    return jsonify({'success': True, 'olos': olos})

@api_bp.route('/olos', methods=['POST'])
def save_master_olo():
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
        return jsonify({'success': True, 'message': f'Mitra OLO {name} berhasil disimpan!'})
    except Exception as e:
        return jsonify({'error': f'Gagal menyimpan OLO: {str(e)}'}), 500

@api_bp.route('/pihak1', methods=['GET'])
def get_pihak1_config():
    try:
        config = Pihak1Config.query.first()
        if config:
            return jsonify({'success': True, 'pihak1': config.to_dict()})
        else:
            defaults = {
                "nama": "Affandhi Arief",
                "jabatan": "Manager Sales Support & Commercial Kalimantan",
                "perusahaan": "PT TELKOM INFRASTRUKTUR INDONESIA",
                "alamat": "Jl. MT Haryono No.169 Balikpapan"
            }
            return jsonify({'success': True, 'pihak1': defaults})
    except Exception as e:
        return jsonify({'error': f'Gagal membaca konfigurasi Pihak I: {str(e)}'}), 500

@api_bp.route('/pihak1', methods=['POST'])
def save_pihak1_config():
    try:
        data = request.json or {}
        nama = str(data.get('nama', '')).strip()
        jabatan = str(data.get('jabatan', '')).strip()
        perusahaan = str(data.get('perusahaan', '')).strip()
        alamat = str(data.get('alamat', '')).strip()
        
        if not nama or not jabatan:
            return jsonify({'error': 'Nama dan Jabatan Pihak I wajib diisi'}), 400

        config = Pihak1Config.query.first()
        if config:
            config.nama = nama
            config.jabatan = jabatan
            config.perusahaan = perusahaan or "PT TELKOM INFRASTRUKTUR INDONESIA"
            config.alamat = alamat or "Jl. MT Haryono No.169 Balikpapan"
        else:
            config = Pihak1Config(
                nama=nama,
                jabatan=jabatan,
                perusahaan=perusahaan or "PT TELKOM INFRASTRUKTUR INDONESIA",
                alamat=alamat or "Jl. MT Haryono No.169 Balikpapan"
            )
            db.session.add(config)
            
        db.session.commit()
        return jsonify({'success': True, 'message': 'Pengaturan Pejabat Telkom (Pihak I) berhasil diperbarui!'})
    except Exception as e:
        return jsonify({'error': f'Gagal menyimpan konfigurasi Pihak I: {str(e)}'}), 500

@api_bp.route('/olos/<name>', methods=['DELETE'])
def delete_master_olo(name):
    try:
        olo = MasterOlo.query.filter_by(name=name.strip()).first()
        if not olo:
            return jsonify({'error': f'Mitra OLO {name} tidak ditemukan'}), 404
            
        db.session.delete(olo)
        db.session.commit()
        return jsonify({'success': True, 'message': f'Mitra OLO {name} berhasil dihapus'})
    except Exception as e:
        return jsonify({'error': f'Gagal menghapus OLO: {str(e)}'}), 500

@api_bp.route('/templates', methods=['GET'])
def get_ba_templates():
    try:
        templates_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")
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
                        matched_olo = "UNIVERSAL MASTER TEMPLATE"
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

@api_bp.route('/templates/upload', methods=['POST'])
def upload_ba_template():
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
        
        templates_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")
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

@api_bp.route('/templates/download/<filename>', methods=['GET'])
def download_ba_template(filename):
    try:
        templates_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")
        target_path = os.path.join(templates_dir, filename)
        if not os.path.exists(target_path):
            return jsonify({'error': 'File template tidak ditemukan'}), 404
        return send_file(target_path, as_attachment=True, download_name=filename)
    except Exception as e:
        return jsonify({'error': f'Gagal mengunduh template: {str(e)}'}), 500

@api_bp.route('/templates/<filename>', methods=['DELETE'])
def delete_ba_template(filename):
    try:
        templates_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "templates")
        target_path = os.path.join(templates_dir, filename)
        if os.path.exists(target_path):
            os.remove(target_path)
            return jsonify({'success': True, 'message': f'Template {filename} berhasil dihapus'})
        return jsonify({'error': 'File template tidak ditemukan'}), 404
    except Exception as e:
        return jsonify({'error': f'Gagal menghapus template: {str(e)}'}), 500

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
        return jsonify({'error': f'Gagal mengecek SC MAPS API: {str(e)}'}), 500

