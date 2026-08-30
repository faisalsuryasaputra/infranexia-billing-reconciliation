from flask import Blueprint, request, render_template, redirect, url_for, flash
from flask_login import login_user, logout_user, current_user
from infrastructure.models import User
from infrastructure.security import log_security_event, sanitize_input

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('web.index'))
    if request.method == 'POST':
        username = sanitize_input(request.form.get('username') or request.form.get('email'))
        password = request.form.get('password')
        user = User.query.filter_by(username=username).first()
        if user is None or not user.check_password(password):
            log_security_event('LOGIN_FAILED', f'Failed login attempt for user: {username}', request)
            flash('Username atau password salah. Silakan periksa kembali.')
            return redirect(url_for('auth.login'))
        login_user(user, remember=True)
        log_security_event('LOGIN_SUCCESS', f'User {username} logged in', request)
        return redirect(url_for('web.index'))
    return render_template('login.html')

@auth_bp.route('/logout')
def logout():
    if current_user.is_authenticated:
        log_security_event('LOGOUT', f'User {current_user.username} logged out', request)
    logout_user()
    return redirect(url_for('auth.login'))
