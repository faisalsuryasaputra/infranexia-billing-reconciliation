"""
infrastructure/cli.py
Perintah CLI Flask untuk operasional database:

    flask init-db                 # migrasi (aman untuk DB lama) + seed data awal
    flask seed                    # seed saja (idempoten)
    flask create-user <username>  # buat/reset user (password diminta interaktif)
"""
import json
import os
import secrets

import click
import sqlalchemy as sa
from flask import current_app
from flask_migrate import upgrade, stamp

from infrastructure.database import db

INITIAL_REVISION = '742bc284ea4c'


def _migrate_database():
    """
    - DB kosong                → `upgrade` penuh.
    - DB lama tanpa alembic_version (dibuat via db.create_all) → stamp ke revisi awal,
      lalu `upgrade` (migrasi berikutnya idempoten), sehingga tidak gagal "table already exists".
    - DB yang sudah ter-versi  → `upgrade`.
    """
    insp = sa.inspect(db.engine)
    if not insp.has_table('alembic_version') and insp.has_table('history_reports'):
        click.echo("Database lama tanpa riwayat migrasi terdeteksi → stamp ke revisi awal.")
        stamp(revision=INITIAL_REVISION)
    upgrade()
    _sync_postgres_sequences()


def _sync_postgres_sequences():
    if db.engine.dialect.name != 'postgresql':
        return
    for table in ("history_reports", "master_olo", "users", "ba_templates", "report_files", "pihak1_config"):
        try:
            db.session.execute(sa.text(
                f"SELECT setval(pg_get_serial_sequence('{table}', 'id'), "
                f"COALESCE((SELECT MAX(id) FROM {table}), 0) + 1, false)"
            ))
            db.session.commit()
        except Exception:
            db.session.rollback()


def seed_database(verbose=True):
    """Seed idempoten: admin user, Pihak I, master OLO, metadata riwayat lama (.json)."""
    from domain.constants import DEFAULT_PIHAK1
    from infrastructure.models import User, Pihak1Config, MasterOlo, HistoryReport

    log = click.echo if verbose else (lambda *a, **k: None)
    root = current_app.root_path

    # 0. Admin user — password dari env ADMIN_PASSWORD; bila kosong dibuat acak dan dicetak sekali.
    admin_username = os.environ.get('ADMIN_USERNAME', 'admin')
    if not User.query.filter_by(username=admin_username).first():
        password = os.environ.get('ADMIN_PASSWORD', '').strip()
        generated = not password
        if generated:
            password = secrets.token_urlsafe(12)
        user = User(username=admin_username)
        user.set_password(password)
        db.session.add(user)
        if generated:
            log(f"[seed] User '{admin_username}' dibuat dengan password acak: {password}")
            log("[seed] Simpan password ini, atau set ADMIN_PASSWORD di .env sebelum init-db.")
        else:
            log(f"[seed] User '{admin_username}' dibuat (password dari ADMIN_PASSWORD).")

    # 1. Pihak I
    if not Pihak1Config.query.first():
        data = dict(DEFAULT_PIHAK1)
        path = os.path.join(root, "data", "pihak1_config.json")
        if os.path.exists(path):
            with open(path, "r", encoding="utf-8") as f:
                data.update({k: v for k, v in json.load(f).items() if v})
        db.session.add(Pihak1Config(nama=data['nama'], jabatan=data['jabatan'],
                                    perusahaan=data['perusahaan'], alamat=data['alamat']))
        log("[seed] Konfigurasi Pihak I dibuat.")

    # 2. Master OLO
    path = os.path.join(root, "data", "olo_master.json")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            olos = json.load(f).get('olos', [])
        existing = {name for (name,) in db.session.query(MasterOlo.name).all()}
        added = 0
        for item in olos:
            name = item.get('name')
            if not name or name in existing:
                continue
            db.session.add(MasterOlo(
                name=name,
                area=item.get('area', '-'),
                kontrak=item.get('kontrak', '-'),
                account=item.get('account', '-'),
                aliases=item.get('aliases', []),
                status=item.get('status', 'PENDING_REVIEW'),
                pihak2_nama=item.get('pihak2_nama', ''),
                pihak2_jabatan=item.get('pihak2_jabatan', ''),
                pihak2_perusahaan=item.get('pihak2_perusahaan', ''),
                pihak2_alamat=item.get('pihak2_alamat', ''),
            ))
            existing.add(name)
            added += 1
        log(f"[seed] {added} Master OLO baru ditambahkan.")

    # 3. Metadata riwayat lama dari static/history/*.json (untuk dashboard analitik)
    history_dir = current_app.config.get('HISTORY_DIR') or os.path.join(current_app.static_folder, 'history')
    if os.path.isdir(history_dir):
        added = 0
        for name in sorted(os.listdir(history_dir)):
            if not (name.startswith('Hasil_TIF4_') and name.endswith('.json')):
                continue
            base = name[:-5]
            file_name = f"{base}.zip" if os.path.exists(os.path.join(history_dir, f"{base}.zip")) else f"{base}.xlsx"
            if HistoryReport.query.filter_by(filename=file_name).first():
                continue
            try:
                with open(os.path.join(history_dir, name), 'r', encoding='utf-8') as f:
                    summary = json.load(f)
            except (OSError, ValueError) as e:
                log(f"[seed] Lewati {name}: {e}")
                continue
            actual = os.path.join(history_dir, file_name)
            db.session.add(HistoryReport(
                filename=file_name,
                period_label=base.replace("Hasil_TIF4_", "").replace("_", " "),
                file_type='zip' if file_name.endswith('.zip') else 'xlsx',
                size_bytes=os.path.getsize(actual) if os.path.exists(actual) else 0,
                summary_data=summary,
            ))
            added += 1
        log(f"[seed] {added} metadata riwayat ditambahkan.")

    db.session.commit()


def register_cli(app):
    @app.cli.command('init-db')
    def init_db_command():
        """Jalankan migrasi database lalu seed data awal."""
        _migrate_database()
        seed_database()
        click.echo("Database siap.")

    @app.cli.command('seed')
    def seed_command():
        """Seed data awal (idempoten)."""
        seed_database()

    @app.cli.command('create-user')
    @click.argument('username')
    @click.password_option()
    def create_user_command(username, password):
        """Buat user baru atau reset password user yang ada."""
        from infrastructure.models import User
        user = User.query.filter_by(username=username).first()
        created = user is None
        if created:
            user = User(username=username)
            db.session.add(user)
        user.set_password(password)
        db.session.commit()
        click.echo(f"User '{username}' {'dibuat' if created else 'diperbarui'}.")
