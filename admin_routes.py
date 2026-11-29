from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import User, AuditLog, Doctor, Department
from utils.decorators import login_required, roles_required, log_audit_event, get_current_user

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.route('/users')
@login_required
@roles_required('System Administrator')
def users():
    """List system users and role assignments."""
    role_filter = request.args.get('role', '').strip()
    page = request.args.get('page', 1, type=int)

    query = User.query
    if role_filter:
        query = query.filter_by(role=role_filter)

    pagination = query.order_by(User.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template('admin/users.html', pagination=pagination, roles=User.ROLES, role_filter=role_filter)

@admin_bp.route('/users/create', methods=['GET', 'POST'])
@login_required
@roles_required('System Administrator')
def create_user():
    """Create a new user account with role assignment."""
    departments = Department.query.order_by(Department.name.asc()).all()

    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        email = request.form.get('email', '').strip()
        password = request.form.get('password', '')
        role = request.form.get('role', 'Patient')
        full_name = request.form.get('full_name', '').strip()
        phone = request.form.get('phone', '').strip()

        if not username or not email or not password or not full_name:
            flash('All required fields must be filled.', 'danger')
            return render_template('admin/create_user.html', roles=User.ROLES, departments=departments)

        if User.query.filter_by(username=username).first():
            flash('Username is already taken.', 'danger')
            return render_template('admin/create_user.html', roles=User.ROLES, departments=departments)

        if User.query.filter_by(email=email).first():
            flash('Email address is already in use.', 'danger')
            return render_template('admin/create_user.html', roles=User.ROLES, departments=departments)

        user = User(
            username=username,
            email=email,
            role=role,
            full_name=full_name,
            phone=phone,
            is_active=True
        )
        user.set_password(password)
        db.session.add(user)
        db.session.flush()

        # If role is Doctor, create linked Doctor record
        if role == 'Doctor':
            dept_id = request.form.get('department_id', type=int)
            spec = request.form.get('specialization', 'General Practitioner').strip()
            qual = request.form.get('qualification', 'MBBS').strip()
            fee = float(request.form.get('consultation_fee', 50.0) or 50.0)
            room = request.form.get('room_number', '101').strip()

            doc = Doctor(
                user_id=user.id,
                department_id=dept_id,
                specialization=spec,
                qualification=qual,
                consultation_fee=fee,
                room_number=room
            )
            db.session.add(doc)

        db.session.commit()

        log_audit_event('CREATE_USER', 'User', user.id, f"Admin created user '{username}' with role '{role}'")
        flash(f"User '{username}' with role '{role}' created successfully.", 'success')
        return redirect(url_for('admin.users'))

    return render_template('admin/create_user.html', roles=User.ROLES, departments=departments)

@admin_bp.route('/users/<int:id>/toggle-status', methods=['POST'])
@login_required
@roles_required('System Administrator')
def toggle_status(id):
    """Toggle user active/inactive status."""
    current_admin = get_current_user()
    user = db.session.get(User, id)
    if not user:
        flash('User not found.', 'danger')
        return redirect(url_for('admin.users'))

    if user.id == current_admin.id:
        flash('You cannot deactivate your own admin account.', 'danger')
        return redirect(url_for('admin.users'))

    user.is_active = not user.is_active
    db.session.commit()

    action = 'ACTIVATE_USER' if user.is_active else 'DEACTIVATE_USER'
    log_audit_event(action, 'User', user.id, f"Admin updated status of {user.username} to active={user.is_active}")
    flash(f"User '{user.username}' is now {'Active' if user.is_active else 'Deactivated'}.", 'info')
    return redirect(url_for('admin.users'))

@admin_bp.route('/audit-logs')
@login_required
@roles_required('System Administrator')
def audit_logs():
    """SRS Section 12: View system security audit logs."""
    action_filter = request.args.get('action', '').strip()
    page = request.args.get('page', 1, type=int)

    query = AuditLog.query
    if action_filter:
        query = query.filter(AuditLog.action.ilike(f"%{action_filter}%"))

    pagination = query.order_by(AuditLog.timestamp.desc()).paginate(page=page, per_page=20, error_out=False)
    return render_template('admin/audit_logs.html', pagination=pagination, action_filter=action_filter)
