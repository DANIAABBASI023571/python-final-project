from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from extensions import db
from models import User, Patient
from utils.decorators import login_required, log_audit_event, get_current_user
from utils.helpers import generate_patient_id

auth_bp = Blueprint('auth', __name__, url_prefix='/auth')

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    """User authentication endpoint (FR-AUTH-001)."""
    if request.method == 'GET' and 'user_id' in session:
        return redirect(url_for('portals.dashboard'))

    if request.method == 'POST':
        identifier = request.form.get('identifier', '').strip()
        password = request.form.get('password', '')

        if not identifier or not password:
            flash('Please provide both username/email and password.', 'warning')
            return render_template('auth/login.html')

        user = User.query.filter(
            (User.username == identifier) | (User.email == identifier)
        ).first()

        if user and user.check_password(password):
            if not user.is_active:
                flash('Your account has been deactivated. Please contact an administrator.', 'danger')
                return render_template('auth/login.html')

            # Session establishment
            session.clear()
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            session['full_name'] = user.full_name

            # Audit log
            log_audit_event(
                action='USER_LOGIN',
                entity='User',
                entity_id=user.id,
                details=f"Successful login for user '{user.username}' with role '{user.role}'."
            )

            flash(f"Welcome back, {user.full_name}!", 'success')
            next_url = request.args.get('next')
            if next_url and next_url.startswith('/'):
                return redirect(next_url)
            return redirect(url_for('portals.dashboard'))

        # Audit log failed login
        log_audit_event(
            action='LOGIN_FAILED',
            entity='User',
            details=f"Failed login attempt for identifier '{identifier}'."
        )
        flash('Invalid credentials. Please verify your username/password and try again.', 'danger')

    return render_template('auth/login.html')

@auth_bp.route('/logout')
def logout():
    """Terminate user session."""
    user = get_current_user()
    if user:
        log_audit_event(
            action='USER_LOGOUT',
            entity='User',
            entity_id=user.id,
            details=f"User '{user.username}' logged out."
        )
    session.clear()
    flash('You have been successfully logged out.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """View and update current user profile & password."""
    user = get_current_user()
    if request.method == 'POST':
        full_name = request.form.get('full_name', '').strip()
        email = request.form.get('email', '').strip()
        phone = request.form.get('phone', '').strip()
        new_password = request.form.get('new_password', '')
        confirm_password = request.form.get('confirm_password', '')

        if not full_name or not email:
            flash('Full Name and Email are required.', 'danger')
            return render_template('auth/profile.html', user=user)

        # Check email conflict
        existing = User.query.filter(User.email == email, User.id != user.id).first()
        if existing:
            flash('This email address is already in use by another account.', 'danger')
            return render_template('auth/profile.html', user=user)

        user.full_name = full_name
        user.email = email
        user.phone = phone

        if new_password:
            if new_password != confirm_password:
                flash('New passwords do not match.', 'danger')
                return render_template('auth/profile.html', user=user)
            if len(new_password) < 6:
                flash('Password must be at least 6 characters long.', 'danger')
                return render_template('auth/profile.html', user=user)
            user.set_password(new_password)
            flash('Password updated successfully.', 'success')

        db.session.commit()
        session['full_name'] = user.full_name
        log_audit_event('PROFILE_UPDATE', 'User', user.id, f"Profile updated for user {user.username}")
        flash('Profile updated successfully.', 'success')
        return redirect(url_for('auth.profile'))

    return render_template('auth/profile.html', user=user)
