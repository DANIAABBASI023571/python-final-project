from functools import wraps
from flask import session, redirect, url_for, flash, request, abort
from extensions import db
from models import User, AuditLog

def get_current_user():
    """Retrieve the currently logged-in user from session."""
    user_id = session.get('user_id')
    if not user_id:
        return None
    return db.session.get(User, user_id)

def login_required(view_func):
    """Decorator to require authenticated user session."""
    @wraps(view_func)
    def decorated_view(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please log in to access this page.', 'warning')
            return redirect(url_for('auth.login', next=request.url))
        user = get_current_user()
        if not user or not user.is_active:
            session.clear()
            flash('Your account has been deactivated or does not exist.', 'danger')
            return redirect(url_for('auth.login'))
        return view_func(*args, **kwargs)
    return decorated_view

def roles_required(*allowed_roles):
    """
    Decorator to enforce Role-Based Access Control (FR-AUTH-002).
    Allowed roles can be any of:
    - 'System Administrator'
    - 'Doctor'
    - 'Receptionist'
    - 'Laboratory Staff'
    - 'Patient'
    - 'Hospital Management'
    """
    def decorator(view_func):
        @wraps(view_func)
        def decorated_view(*args, **kwargs):
            if 'user_id' not in session:
                flash('Please log in to access this page.', 'warning')
                return redirect(url_for('auth.login', next=request.url))
            user = get_current_user()
            if not user or not user.is_active:
                session.clear()
                flash('Access denied: Account inactive.', 'danger')
                return redirect(url_for('auth.login'))
            if user.role not in allowed_roles:
                # Log unauthorized attempt
                log_audit_event(
                    action='UNAUTHORIZED_ACCESS_ATTEMPT',
                    entity=request.endpoint,
                    details=f"User '{user.username}' with role '{user.role}' attempted to access restricted endpoint '{request.endpoint}'"
                )
                flash(f"Access Denied: You do not have permission to access this resource. Required role(s): {', '.join(allowed_roles)}.", 'danger')
                return redirect(url_for('portals.dashboard'))
            return view_func(*args, **kwargs)
        return decorated_view
    return decorator

def log_audit_event(action, entity=None, entity_id=None, details=None):
    """Log system actions to AuditLog table for compliance and security tracking (SRS Section 12)."""
    try:
        user = get_current_user()
        user_id = user.id if user else None
        username = user.username if user else 'anonymous'
        role = user.role if user else 'guest'

        ip = request.remote_addr if request else '127.0.0.1'

        log_entry = AuditLog(
            user_id=user_id,
            username=username,
            role=role,
            action=action,
            entity=str(entity) if entity else None,
            entity_id=str(entity_id) if entity_id else None,
            details=str(details) if details else None,
            ip_address=ip
        )
        db.session.add(log_entry)
        db.session.commit()
    except Exception as e:
        db.session.rollback()
        # Non-blocking failure for logging
        print(f"[AuditLog Error]: {e}")
