import os
from flask import Flask, request, jsonify, redirect, url_for
from flask_login import LoginManager, current_user
from datetime import timedelta
from infrastructure.database import db, migrate

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'default-secret-key-for-local-dev-123')
app.config['TEMPLATES_AUTO_RELOAD'] = True
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=365)
app.config['REMEMBER_COOKIE_DURATION'] = timedelta(days=365)
app.config['REMEMBER_COOKIE_SECURE'] = False
app.config['REMEMBER_COOKIE_HTTPONLY'] = True

login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'auth.login'
login_manager.login_message = "Silakan login untuk mengakses halaman ini."

# Configure SQLAlchemy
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

# Import models so they are registered with SQLAlchemy
from infrastructure.models import User

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# Max content length: 16MB
app.config['MAX_CONTENT_LENGTH'] = 128 * 1024 * 1024  # 128 MB (multi-file rolling pipeline)

# Create static/history on startup
if not os.path.exists(app.static_folder):
    os.makedirs(app.static_folder)
history_dir = os.path.join(app.static_folder, 'history')
if not os.path.exists(history_dir):
    os.makedirs(history_dir)

@app.after_request
def add_cache_control_headers(response):
    response.headers['Cache-Control'] = 'no-store, no-cache, must-revalidate, max-age=0'
    response.headers['Pragma'] = 'no-cache'
    response.headers['Expires'] = '-1'
    return response

@app.before_request
def require_login():
    allowed_routes = ['auth.login', 'static', 'web.favicon']
    if request.endpoint not in allowed_routes and not current_user.is_authenticated:
        if request.path.startswith('/api/') or request.path == '/upload':
            return jsonify({'error': 'Unauthorized. Please login.'}), 401
        return redirect(url_for('auth.login'))

# Register Blueprints
from controllers.auth_controller import auth_bp
from controllers.web_controller import web_bp
from controllers.api_controller import api_bp

app.register_blueprint(auth_bp)
app.register_blueprint(web_bp)
app.register_blueprint(api_bp)

if __name__ == '__main__':
    # Running locally (menggunakan port 5052)
    app.run(debug=True, host='127.0.0.1', port=5052)
