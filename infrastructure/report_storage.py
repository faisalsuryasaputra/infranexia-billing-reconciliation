"""
infrastructure/report_storage.py
Penyimpanan berkas laporan (hasil rekonsiliasi .xlsx dan paket BA .zip).

Aturan:
- Database (ReportFile BLOB + HistoryReport metadata) adalah sumber kebenaran.
- static/history/ adalah cache lokal; bila berkas hilang dari disk (mis. container baru),
  `materialize()` memulihkannya dari BLOB.
- Semua nama file dari request divalidasi dengan `validate_report_name()` agar tidak bisa
  keluar dari folder history (path traversal) atau menyentuh berkas lain.
"""
import os
import re
from typing import Optional

from flask import current_app

from infrastructure.database import db
from infrastructure.models import HistoryReport, ReportFile

ALLOWED_EXTENSIONS = ('.xlsx', '.zip', '.json')
_NAME_RE = re.compile(r'^[A-Za-z0-9][A-Za-z0-9_\-. ]{0,200}$')


def history_dir() -> str:
    path = current_app.config.get('HISTORY_DIR') or os.path.join(current_app.static_folder, 'history')
    os.makedirs(path, exist_ok=True)
    return path


def validate_report_name(name: Optional[str]) -> Optional[str]:
    """Kembalikan nama file yang aman, atau None bila tidak valid."""
    if not name:
        return None
    name = str(name).strip()
    if name != os.path.basename(name) or '..' in name:
        return None
    if not _NAME_RE.match(name) or not name.lower().endswith(ALLOWED_EXTENSIONS):
        return None
    return name


def base_name(name: str) -> str:
    return os.path.splitext(name)[0]


def _file_type(name: str) -> str:
    return 'zip' if name.lower().endswith('.zip') else 'xlsx'


def save_report(src_path: str, filename: str, period_label: str = "", summary=None) -> HistoryReport:
    """Salin berkas ke static/history, simpan BLOB + metadata ke DB (upsert). Commit di sini."""
    with open(src_path, 'rb') as fp:
        content = fp.read()

    dest = os.path.join(history_dir(), filename)
    if os.path.abspath(src_path) != os.path.abspath(dest):
        with open(dest, 'wb') as out:
            out.write(content)

    report = HistoryReport.query.filter_by(filename=filename).first()
    if report is None:
        report = HistoryReport(filename=filename, file_type=_file_type(filename))
        db.session.add(report)
    report.period_label = period_label
    report.size_bytes = len(content)
    report.summary_data = summary if summary is not None else (report.summary_data or {})
    db.session.flush()

    rf = ReportFile.query.filter_by(filename=filename).first()
    if rf is None:
        rf = ReportFile(filename=filename, file_type=_file_type(filename))
        db.session.add(rf)
    rf.file_content = content
    rf.size_bytes = len(content)
    rf.history_report_id = report.id

    db.session.commit()
    return report


def materialize(filename: str) -> Optional[str]:
    """Path berkas di disk; dipulihkan dari BLOB DB bila belum ada. None bila tidak ada sama sekali."""
    path = os.path.join(history_dir(), filename)
    if os.path.exists(path):
        return path
    rf = ReportFile.query.filter_by(filename=filename).first()
    if rf and rf.file_content:
        with open(path, 'wb') as fp:
            fp.write(rf.file_content)
        return path
    return None


def read_bytes(filename: str) -> Optional[bytes]:
    """Isi berkas: disk dulu (selalu sinkron dengan DB lewat save_report), lalu BLOB DB."""
    path = os.path.join(history_dir(), filename)
    if os.path.exists(path):
        with open(path, 'rb') as fp:
            return fp.read()
    rf = ReportFile.query.filter_by(filename=filename).first()
    return rf.file_content if rf and rf.file_content else None


def find_previous_report(period) -> Optional[str]:
    """Cari berkas hasil bulan N-1 (xlsx lalu zip) untuk acuan rolling master."""
    if period is None:
        return None
    prev = period.previous
    for ext in ('.xlsx', '.zip'):
        path = materialize(f"Hasil_TIF4_{prev.slug}{ext}")
        if path:
            return path
    return None


def delete_report_group(filename: str) -> int:
    """
    Hapus satu laporan beserta pasangannya yang ber-basename sama (.xlsx/.zip/.json/.docx/.pdf)
    dari disk dan DB. Hanya mencocokkan basename persis — bukan prefix — agar
    'Hasil_TIF4_Januari_2026' tidak ikut menghapus berkas lain yang kebetulan berawalan sama.
    """
    base = base_name(filename)
    removed = 0

    hdir = history_dir()
    for fname in os.listdir(hdir):
        if base_name(fname) == base:
            try:
                os.remove(os.path.join(hdir, fname))
                removed += 1
            except OSError as e:
                current_app.logger.warning("Gagal menghapus %s: %s", fname, e)

    candidates = [base + ext for ext in ('.xlsx', '.zip', '.json')]
    for rf in ReportFile.query.filter(ReportFile.filename.in_(candidates)).all():
        db.session.delete(rf)
        removed += 1
    for r in HistoryReport.query.filter(HistoryReport.filename.in_(candidates)).all():
        db.session.delete(r)
        removed += 1
    db.session.commit()
    return removed


def find_summary(filename: str):
    """Ringkasan analitik untuk laporan dengan basename yang sama (DB dulu, lalu .json lama)."""
    import json

    base = base_name(filename)
    candidates = [base + ext for ext in ('.xlsx', '.zip', '.json')]
    for r in HistoryReport.query.filter(HistoryReport.filename.in_(candidates)).all():
        if r.summary_data:
            return r.summary_data

    json_path = os.path.join(history_dir(), f"{base}.json")
    if os.path.exists(json_path):
        try:
            with open(json_path, 'r', encoding='utf-8') as jf:
                return json.load(jf)
        except (OSError, ValueError) as e:
            current_app.logger.warning("Gagal membaca ringkasan %s: %s", json_path, e)
    return None
