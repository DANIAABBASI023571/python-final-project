from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Department, Doctor
from utils.decorators import login_required, roles_required, log_audit_event

department_bp = Blueprint('departments', __name__, url_prefix='/departments')

@department_bp.route('/')
@login_required
def index():
    """List all hospital departments."""
    departments = Department.query.order_by(Department.name.asc()).all()
    return render_template('departments/index.html', departments=departments)

@department_bp.route('/create', methods=['GET', 'POST'])
@login_required
@roles_required('System Administrator', 'Hospital Management')
def create():
    """Create a new hospital department."""
    if request.method == 'POST':
        name = request.form.get('name', '').strip()
        code = request.form.get('code', '').strip().upper()
        description = request.form.get('description', '').strip()

        if not name or not code:
            flash('Department Name and Code are required.', 'danger')
            return render_template('departments/create.html')

        existing = Department.query.filter((Department.name == name) | (Department.code == code)).first()
        if existing:
            flash('A department with this name or code already exists.', 'danger')
            return render_template('departments/create.html')

        dept = Department(name=name, code=code, description=description)
        db.session.add(dept)
        db.session.commit()

        log_audit_event('CREATE_DEPARTMENT', 'Department', dept.id, f"Created department {dept.name}")
        flash(f"Department '{dept.name}' created successfully.", 'success')
        return redirect(url_for('departments.index'))

    return render_template('departments/create.html')

@department_bp.route('/<int:id>')
@login_required
def view(id):
    """View department details and affiliated medical staff."""
    department = db.session.get(Department, id)
    if not department:
        flash('Department not found.', 'danger')
        return redirect(url_for('departments.index'))

    doctors = department.doctors.all()
    return render_template('departments/view.html', department=department, doctors=doctors)
