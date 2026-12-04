from urllib.parse import urlparse

from flask import Blueprint, request, render_template, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user

from infrastructure.database import limiter
from infrastructure.models import User
from infrastructure.security import log_security_event, sanitize_input

auth_bp = Blueprint('auth', __name__)


def _safe_next_url(target):
    """Hanya izinkan redirect ke path relatif di aplikasi ini (cegah open redirect)."""
    if not target:
        return None
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc or not target.startswith('/') or target.startswith('//'):
        return None
    return target


@auth_bp.route('/login', methods=['GET', 'POST'])
@limiter.limit("10 per minute", methods=["POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('web.index'))
    if request.method == 'POST':
        username = sanitize_input(request.form.get('username') or request.form.get('email'))
        password = request.form.get('password') or ''
        user = User.query.filter_by(username=username).first() if username else None
        if user is None or not user.check_password(password):
            log_security_event('LOGIN_FAILED', f'Failed login attempt for user: {username}', request)
            flash('Username atau password salah. Silakan periksa kembali.')
            return redirect(url_for('auth.login'))
        login_user(user, remember=bool(request.form.get('remember-me')))
        log_security_event('LOGIN_SUCCESS', f'User {username} logged in', request)
        return redirect(_safe_next_url(request.args.get('next')) or url_for('web.index'))
    return render_template('login.html')


@auth_bp.route('/logout')
def logout():
    if current_user.is_authenticated:
        log_security_event('LOGOUT', f'User {current_user.username} logged out', request)
    logout_user()
    return redirect(url_for('auth.login'))
