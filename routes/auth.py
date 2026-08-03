"""
ResQLink - Authentication Routes
==================================
Handles login, logout, registration, and session management
for all 7 user roles: Citizen, Police, Fire, Hospital, NDRF,
District Admin, and Administrator.
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from database import hash_password
from models import (
    get_user_by_username, create_user, get_user_by_id,
    log_activity, create_notification
)

auth_bp = Blueprint('auth', __name__)


@auth_bp.route('/')
def index():
    """Landing page."""
    return render_template('index.html')


@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """
    Login page and authentication handler.
    Supports all 7 user roles with Flask session.
    """
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()

        if not username or not password:
            flash('Please enter both username and password.', 'danger')
            return render_template('login.html')

        user = get_user_by_username(username)

        if user and user['password_hash'] == hash_password(password):
            if not user['is_active']:
                flash('Your account has been deactivated. Contact administrator.', 'danger')
                return render_template('login.html')

            # Set session data
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['role'] = user['role']
            session['full_name'] = user['full_name']
            session['agency_id'] = user['agency_id']

            # Update last login
            from models import update_user
            from datetime import datetime
            update_user(user['id'], last_login=datetime.utcnow().strftime('%Y-%m-%d %H:%M:%S'))

            # Log activity
            log_activity(user['id'], 'Login', f'{user["full_name"]} logged in',
                        request.remote_addr)

            flash(f'Welcome back, {user["full_name"]}!', 'success')

            # Redirect based on role
            if user['role'] == 'citizen':
                return redirect(url_for('citizen.citizen_portal'))
            elif user['role'] in ('police', 'fire', 'hospital', 'ndrf'):
                return redirect(url_for('responder.response_center'))
            elif user['role'] in ('district_admin', 'administrator'):
                return redirect(url_for('admin.dashboard'))
            else:
                return redirect(url_for('auth.index'))
        else:
            flash('Invalid username or password.', 'danger')
            return render_template('login.html')

    return render_template('login.html')


@auth_bp.route('/register', methods=['GET', 'POST'])
def register():
    """Citizen registration handler."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '').strip()
        confirm_password = request.form.get('confirm_password', '').strip()
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()

        # Validation
        errors = []
        if not username or len(username) < 3:
            errors.append('Username must be at least 3 characters.')
        if not password or len(password) < 6:
            errors.append('Password must be at least 6 characters.')
        if password != confirm_password:
            errors.append('Passwords do not match.')
        if not full_name:
            errors.append('Full name is required.')

        # Check if username exists
        existing = get_user_by_username(username)
        if existing:
            errors.append('Username already exists.')

        if errors:
            for e in errors:
                flash(e, 'danger')
            return render_template('login.html', show_register=True)

        # Create user
        user_id = create_user(username, password, 'citizen', full_name, phone, email)

        # Create welcome notification
        create_notification(
            user_id, 'Welcome to ResQLink!',
            'Your citizen account has been created successfully. Stay safe!',
            'success'
        )

        # Log activity
        log_activity(user_id, 'Registration', f'New citizen registered: {full_name}',
                    request.remote_addr)

        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('auth.login'))

    return render_template('login.html', show_register=True)


@auth_bp.route('/logout')
def logout():
    """Clear session and logout."""
    user_id = session.get('user_id')
    if user_id:
        log_activity(user_id, 'Logout', 'User logged out', request.remote_addr)

    session.clear()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))


@auth_bp.route('/about')
def about():
    """About page."""
    return render_template('about.html')


# ── Helper: Login Required Decorator ──────────────

def login_required(f):
    """Decorator to require login for a route."""
    from functools import wraps
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def role_required(*roles):
    """Decorator to require specific roles for a route."""
    def decorator(f):
        from functools import wraps
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please login to access this page.', 'warning')
                return redirect(url_for('auth.login'))
            if session.get('role') not in roles:
                flash('You do not have permission to access this page.', 'danger')
                return redirect(url_for('auth.index'))
            return f(*args, **kwargs)
        return decorated_function
    return decorator
