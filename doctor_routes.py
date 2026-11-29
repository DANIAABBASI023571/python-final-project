from flask import Blueprint, render_template, request, redirect, url_for, flash
from extensions import db
from models import Doctor, Department, User
from utils.decorators import login_required, roles_required, log_audit_event, get_current_user

doctor_bp = Blueprint('doctors', __name__, url_prefix='/doctors')

@doctor_bp.route('/')
@login_required
def index():
    """List of all hospital physicians/doctors."""
    department_id = request.args.get('department_id', type=int)
    departments = Department.query.order_by(Department.name.asc()).all()

    query = Doctor.query
    if department_id:
        query = query.filter_by(department_id=department_id)

    doctors = query.all()
    return render_template('doctors/index.html', doctors=doctors, departments=departments, selected_dept=department_id)

@doctor_bp.route('/<int:id>')
@login_required
def view(id):
    """View doctor profile and schedule."""
    doctor = db.session.get(Doctor, id)
    if not doctor:
        flash('Doctor not found.', 'danger')
        return redirect(url_for('doctors.index'))

    return render_template('doctors/view.html', doctor=doctor)

@doctor_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@roles_required('System Administrator', 'Doctor')
def edit(id):
    """Update doctor profile and consultation settings."""
    user = get_current_user()
    doctor = db.session.get(Doctor, id)
    if not doctor:
        flash('Doctor not found.', 'danger')
        return redirect(url_for('doctors.index'))

    # If role is doctor, make sure they only edit their own profile
    if user.role == 'Doctor' and doctor.user_id != user.id:
        flash('Access Denied: You cannot modify another doctor’s profile.', 'danger')
        return redirect(url_for('doctors.index'))

    departments = Department.query.order_by(Department.name.asc()).all()

    if request.method == 'POST':
        doctor.specialization = request.form.get('specialization', doctor.specialization).strip()
        doctor.qualification = request.form.get('qualification', doctor.qualification).strip()
        doctor.consultation_fee = float(request.form.get('consultation_fee', doctor.consultation_fee) or 50.0)
        doctor.room_number = request.form.get('room_number', doctor.room_number).strip()
        doctor.department_id = request.form.get('department_id', type=int)
        
        # Available days
        days = request.form.getlist('days')
        if days:
            doctor.available_days = ','.join(days)
        doctor.start_time = request.form.get('start_time', doctor.start_time)
        doctor.end_time = request.form.get('end_time', doctor.end_time)

        db.session.commit()
        log_audit_event('UPDATE_DOCTOR', 'Doctor', doctor.id, f"Updated profile for {doctor.full_name}")
        flash('Doctor profile updated successfully.', 'success')
        return redirect(url_for('doctors.view', id=doctor.id))

    return render_template('doctors/edit.html', doctor=doctor, departments=departments)
