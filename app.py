"""
app.py — Entry point aplikasi Flask (application factory).

- `create_app()` membangun aplikasi dengan konfigurasi dari environment.
- `app` di level modul tetap disediakan untuk gunicorn (`app:app`) dan skrip lama.
"""
import logging
import os
import secrets
from datetime import timedelta

from flask import Flask, request, jsonify, redirect, url_for, flash
from flask_login import current_user
from flask_wtf.csrf import CSRFError

from infrastructure.database import db, migrate, login_manager, csrf, limiter

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:  # pragma: no cover
    pass

BASEDIR = os.path.abspath(os.path.dirname(__file__))
log = logging.getLogger("infranexia")

# Endpoint yang boleh diakses tanpa login
PUBLIC_ENDPOINTS = {
    'auth.login', 'static', 'web.favicon',
    'api.health_check', 'api.get_openapi_spec', 'api.swagger_ui',
}


def _env_bool(name, default=False):
    val = os.environ.get(name)
    if val is None or val == "":
        return default
    return val.strip().lower() in ("1", "true", "yes", "on")


def normalize_db_url(db_url):
    """Pakai driver eksplisit: SQLAlchemy 2.1 mengganti default postgresql:// ke psycopg (v3),
    sedangkan image memasang psycopg2-binary."""
    db_url = db_url.strip().strip('"').strip("'")
    for prefix in ('postgres://', 'postgresql://'):
        if db_url.startswith(prefix):
            return 'postgresql+psycopg2://' + db_url[len(prefix):]
    return db_url


def _database_url():
    db_url = (os.environ.get('DATABASE_URL') or '').strip().strip('"').strip("'")
    if db_url:
        return normalize_db_url(db_url)
    db_path = os.path.join(BASEDIR, 'data', 'infranexia.db')
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    return f'sqlite:///{db_path}'


def _secret_key():
    key = os.environ.get('SECRET_KEY', '').strip()
    if key:
        return key
    # Jangan pernah memakai secret key yang ter-hardcode di repo. Tanpa SECRET_KEY,
    # gunakan key acak per proses (sesi akan reset saat restart).
    log.warning("SECRET_KEY tidak di-set: memakai key acak sementara. Set SECRET_KEY di .env untuk produksi.")
    return secrets.token_hex(32)


def _wants_json():
    return (
        request.path.startswith('/api/')
        or request.path == '/upload'
        or request.headers.get('Accept') == 'application/json'
        or request.headers.get('X-Requested-With') == 'XMLHttpRequest'
    )


def create_app(config_overrides=None):
    app = Flask(__name__)

    cookie_secure = _env_bool('COOKIE_SECURE', False)
    db_url = _database_url()
    engine_options = {'pool_pre_ping': True}
    if not db_url.startswith('sqlite'):
        engine_options.update({'pool_recycle': 280, 'pool_timeout': 30})

    app.config.update(
        SECRET_KEY=_secret_key(),
        TEMPLATES_AUTO_RELOAD=_env_bool('FLASK_DEBUG', False),
        MAX_CONTENT_LENGTH=64 * 1024 * 1024,  # 64MB cukup untuk .xlsx/.docx
        # Session & cookie
        PERMANENT_SESSION_LIFETIME=timedelta(days=30),
        REMEMBER_COOKIE_DURATION=timedelta(days=30),
        REMEMBER_COOKIE_SECURE=cookie_secure,
        REMEMBER_COOKIE_HTTPONLY=True,
        REMEMBER_COOKIE_SAMESITE='Lax',
        SESSION_COOKIE_SECURE=cookie_secure,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE='Lax',
        # CSRF: token berlaku selama sesi (frontend mengirimnya via header X-CSRFToken)
        WTF_CSRF_TIME_LIMIT=None,
        # Database
        SQLALCHEMY_DATABASE_URI=db_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False,
        SQLALCHEMY_ENGINE_OPTIONS=engine_options,
        # Rate limiter (in-memory → jalankan gunicorn dengan 1 worker, lihat gunicorn.conf.py)
        RATELIMIT_STORAGE_URI=os.environ.get('RATELIMIT_STORAGE_URI', 'memory://'),
        # Buat tabel otomatis hanya untuk SQLite lokal; DB server memakai migrasi (flask init-db)
        AUTO_CREATE_TABLES=_env_bool('AUTO_CREATE_TABLES', db_url.startswith('sqlite')),
    )
    if config_overrides:
        app.config.update(config_overrides)

    # ── Extensions ────────────────────────────────────────────
    db.init_app(app)
    migrate.init_app(app, db, directory=os.path.join(BASEDIR, 'migrations'))
    csrf.init_app(app)
    limiter.init_app(app)
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = "Silakan login untuk mengakses halaman ini."

    from infrastructure.models import User  # noqa: E402  (registrasi model)

    @login_manager.user_loader
    def load_user(user_id):
        return db.session.get(User, int(user_id))

    app.config.setdefault('HISTORY_DIR', os.environ.get('HISTORY_DIR') or os.path.join(app.static_folder, 'history'))
    os.makedirs(app.config['HISTORY_DIR'], exist_ok=True)

    if app.config['AUTO_CREATE_TABLES']:
        with app.app_context():
            db.create_all()

    # ── Hooks & error handlers ────────────────────────────────
    @app.after_request
    def add_security_headers(response):
        response.headers['X-Frame-Options'] = 'DENY'
        response.headers['X-Content-Type-Options'] = 'nosniff'
        response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
        # Aset statis boleh di-cache browser (URL sudah memakai ?v=...), respons dinamis tidak.
        if request.endpoint != 'static':
            response.headers['Cache-Control'] = 'no-store'
        return response

    @app.errorhandler(CSRFError)
    def handle_csrf_error(e):
        from infrastructure.security import log_security_event
        log_security_event('CSRF_REJECT', f'CSRF validation failed: {e.description}', request)
        if _wants_json():
            return jsonify({'error': 'Sesi keamanan kedaluwarsa. Silakan refresh halaman.', 'success': False}), 400
        flash('Sesi keamanan kedaluwarsa. Silakan coba lagi.')
        return redirect(url_for('auth.login'))

    @app.errorhandler(429)
    def handle_rate_limit(e):
        from infrastructure.security import log_security_event
        log_security_event('RATE_LIMIT', f'Rate limit exceeded on {request.path}', request)
        if _wants_json():
            return jsonify({'error': 'Terlalu banyak permintaan. Silakan coba lagi nanti.', 'success': False}), 429
        flash('Terlalu banyak percobaan. Silakan tunggu beberapa menit.')
        return redirect(url_for('auth.login'))

    @app.errorhandler(413)
    def handle_too_large(e):
        return jsonify({'error': 'Ukuran file melebihi batas 64MB.', 'success': False}), 413

    @app.before_request
    def require_login():
        if request.endpoint in PUBLIC_ENDPOINTS or current_user.is_authenticated:
            return None
        if _wants_json():
            return jsonify({'error': 'Unauthorized. Sesi Anda telah berakhir. Silakan login kembali.', 'success': False}), 401
        return redirect(url_for('auth.login'))

    # ── Blueprints ────────────────────────────────────────────
    from controllers.auth_controller import auth_bp
    from controllers.web_controller import web_bp
    from controllers.api_controller import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(web_bp)
    app.register_blueprint(api_bp)

    # ── CLI ───────────────────────────────────────────────────
    from infrastructure.cli import register_cli
    register_cli(app)

    return app


app = create_app()

if __name__ == '__main__':
    app.run(debug=True, host='127.0.0.1', port=int(os.environ.get('PORT', 5052)))
