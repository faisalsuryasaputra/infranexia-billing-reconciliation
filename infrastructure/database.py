"""
infrastructure/database.py
Instans ekstensi Flask yang dipakai bersama (dibuat tanpa app, di-bind di create_app()).
Modul ini sengaja tidak mengimpor app.py agar tidak terjadi circular import.
"""
from flask_sqlalchemy import SQLAlchemy
from flask_migrate import Migrate
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address

db = SQLAlchemy()
migrate = Migrate()
login_manager = LoginManager()
csrf = CSRFProtect()
limiter = Limiter(key_func=get_remote_address, default_limits=["500 per minute"])
