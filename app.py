import os
from flask import Flask, request, jsonify, redirect, url_for
from flask_login import LoginManager, current_user
from flask_wtf.csrf import CSRFProtect, CSRFError
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from datetime import timedelta
from infrastructure.database import db, migrate

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'infranexia-telkom-secret-key-2026')
app.config['TEMPLATES_AUTO_RELOAD'] = True

# ──────────────────────────────────────────────────────────────
# Session & Cookie Security
# ──────────────────────────────────────────────────────────────
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=30)
app.config['REMEMBER_COOKIE_DURATION'] = timedelta(days=30)
app.config['REMEMBER_COOKIE_SECURE'] = False  # Set True in production with HTTPS
app.config['REMEMBER_COOKIE_HTTPONLY'] = True
app.config['REMEMBER_COOKIE_SAMESITE'] = 'Lax'
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# ──────────────────────────────────────────────────────────────
# CSRF Protection (Flask-WTF)
# ──────────────────────────────────────────────────────────────
app.config['WTF_CSRF_TIME_LIMIT'] = 86400  # 24 hours token validity
csrf = CSRFProtect(app)

# ──────────────────────────────────────────────────────────────
# Rate Limiting (Flask-Limiter)
# ──────────────────────────────────────────────────────────────
limiter = Limiter(
    app=app,
    key_func=get_remote_address,
    default_limits=["500 per minute"],
    storage_uri="memory://",
)

# ──────────────────────────────────────────────────────────────
# Flask-Login
# ──────────────────────────────────────────────────────────────
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = "Silakan login untuk mengakses halaman ini."

# ──────────────────────────────────────────────────────────────
# SQLAlchemy Database Configuration (Supabase PostgreSQL Cloud / SQLite)
# ──────────────────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

basedir = os.path.abspath(os.path.dirname(__file__))

# Read from DATABASE_URL environment variable if deployed with Docker/Supabase, else use local SQLite
db_url = os.environ.get('DATABASE_URL')
if db_url:
    if db_url.startswith('postgres://'):
        db_url = db_url.replace('postgres://', 'postgresql://', 1)
else:
    db_path = os.path.join(basedir, 'data', 'infranexia.db')
    os.makedirs(os.path.dirname(db_path), exist_ok=True)
    db_url = f'sqlite:///{db_path}'

app.config['SQLALCHEMY_DATABASE_URI'] = db_url
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['SQLALCHEMY_ENGINE_OPTIONS'] = {
    'pool_pre_ping': True,
    'pool_recycle': 280,
    'pool_timeout': 30,
}

db.init_app(app)
migrate.init_app(app, db)

with app.app_context():
    db.create_all()
    # Auto-sync PostgreSQL sequences to avoid duplicate key errors on insert
    if 'postgresql' in str(app.config.get('SQLALCHEMY_DATABASE_URI', '')):
        try:
            from sqlalchemy import text
            for t in ["history_reports", "master_olo", "users", "ba_templates"]:
                try:
                    db.session.execute(text(f"SELECT setval('{t}_id_seq', COALESCE((SELECT MAX(id) FROM {t}), 0) + 1, false)"))
                except Exception:
                    db.session.rollback()
            db.session.commit()
        except Exception:
            db.session.rollback()

# Import models so they are registered with SQLAlchemy
from infrastructure.models import User

@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))

# ──────────────────────────────────────────────────────────────
# Max Content Length: 64MB (enough for .xlsx and .docx files)
# ──────────────────────────────────────────────────────────────
app.config['MAX_CONTENT_LENGTH'] = 64 * 1024 * 1024

# Create static/history on startup
if not os.path.exists(app.static_folder):
    os.makedirs(app.static_folder)
history_dir = os.path.join(app.static_folder, 'history')
if not os.path.exists(history_dir):
    os.makedirs(history_dir)

# ──────────────────────────────────────────────────────────────
# Security Headers & Cache Control
# ──────────────────────────────────────────────────────────────
@app.after_request
def add_security_headers(response):
    # Core Security Headers (Anti-Clickjacking, MIME-sniffing, XSS)
    response.headers['X-Frame-Options'] = 'DENY'
    response.headers['X-Content-Type-Options'] = 'nosniff'
    response.headers['X-XSS-Protection'] = '1; mode=block'
    response.headers['Referrer-Policy'] = 'strict-origin-when-cross-origin'
    
    # Always prevent stale cache in development for clean data delivery
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'

    return response

# ──────────────────────────────────────────────────────────────
# CSRF Error Handler
# ──────────────────────────────────────────────────────────────
@app.errorhandler(CSRFError)
def handle_csrf_error(e):
    from infrastructure.security import log_security_event
    log_security_event('CSRF_REJECT', f'CSRF validation failed: {e.description}', request)
    if request.path.startswith('/api/') or request.path == '/upload' or request.headers.get('Accept') == 'application/json' or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'error': 'Sesi keamanan kedaluwarsa. Silakan refresh halaman.', 'success': False}), 400
    from flask import flash
    flash('Sesi keamanan kedaluwarsa. Silakan coba lagi.')
    return redirect(url_for('auth.login'))

# ──────────────────────────────────────────────────────────────
# Rate Limit Error Handler
# ──────────────────────────────────────────────────────────────
@app.errorhandler(429)
def handle_rate_limit(e):
    from infrastructure.security import log_security_event
    log_security_event('RATE_LIMIT', f'Rate limit exceeded on {request.path}', request)
    if request.path.startswith('/api/') or request.path == '/upload' or request.headers.get('Accept') == 'application/json' or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({'error': 'Terlalu banyak permintaan. Silakan coba lagi nanti.', 'success': False}), 429
    from flask import flash
    flash('Terlalu banyak percobaan. Silakan tunggu beberapa menit.')
    return redirect(url_for('auth.login'))

# ──────────────────────────────────────────────────────────────
# Login Required Middleware
# ──────────────────────────────────────────────────────────────
@app.before_request
def require_login():
    allowed_routes = ['auth.login', 'static', 'web.favicon', 'api.health_check', 'api.get_openapi_spec', 'api.swagger_ui']
    if request.endpoint not in allowed_routes and not current_user.is_authenticated:
        if request.path.startswith('/api/') or request.path == '/upload' or request.headers.get('Accept') == 'application/json' or request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'error': 'Unauthorized. Sesi Anda telah berakhir. Silakan login kembali.', 'success': False}), 401
        return redirect(url_for('auth.login'))

# ──────────────────────────────────────────────────────────────
# Register Blueprints
# ──────────────────────────────────────────────────────────────
from controllers.auth_controller import auth_bp
from controllers.web_controller import web_bp
from controllers.api_controller import api_bp

app.register_blueprint(auth_bp)
app.register_blueprint(web_bp)
app.register_blueprint(api_bp)

# Exempt API and Web upload endpoints from CSRF (uses session auth + same-origin protection)
csrf.exempt(api_bp)
csrf.exempt(web_bp)

if __name__ == '__main__':
    # Running locally (menggunakan port 5052)
    app.run(debug=True, host='127.0.0.1', port=5052)
