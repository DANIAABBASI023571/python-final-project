from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from datetime import datetime, date
from extensions import db
from models import Appointment, Doctor, Patient, Department
from utils.decorators import login_required, roles_required, log_audit_event, get_current_user
from utils.helpers import generate_appointment_number, get_doctor_available_slots, send_notification

appointment_bp = Blueprint('appointments', __name__, url_prefix='/appointments')

@appointment_bp.route('/')
@login_required
def index():
    """List appointments filtered by status, date, or role."""
    user = get_current_user()
    filter_date_str = request.args.get('date', '').strip()
    filter_status = request.args.get('status', '').strip()
    page = request.args.get('page', 1, type=int)

    query = Appointment.query

    # Role-based scoping
    if user.role == 'Doctor':
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if doctor:
            query = query.filter(Appointment.doctor_id == doctor.id)
        else:
            query = query.filter(Appointment.id == -1)
    elif user.role == 'Patient':
        patient = Patient.query.filter(
            (Patient.user_id == user.id) | (Patient.email == user.email)
        ).first()
        if patient:
            query = query.filter(Appointment.patient_id == patient.id)
        else:
            query = query.filter(Appointment.id == -1)

    if filter_date_str:
        try:
            f_date = datetime.strptime(filter_date_str, '%Y-%m-%d').date()
            query = query.filter(Appointment.appointment_date == f_date)
        except ValueError:
            pass

    if filter_status:
        query = query.filter(Appointment.status == filter_status)

    pagination = query.order_by(Appointment.appointment_date.desc(), Appointment.time_slot.asc()).paginate(
        page=page, per_page=15, error_out=False
    )

    return render_template(
        'appointments/index.html',
        pagination=pagination,
        filter_date=filter_date_str,
        filter_status=filter_status
    )

@appointment_bp.route('/book', methods=['GET', 'POST'])
@login_required
@roles_required('System Administrator', 'Receptionist', 'Patient', 'Doctor')
def book():
    """FR-APT-001 & FR-APT-002: Book appointment with double-booking conflict prevention."""
    user = get_current_user()
    doctors = Doctor.query.all()
    patients = Patient.query.filter_by(is_active=True).order_by(Patient.first_name.asc()).all()

    preselected_patient = None
    if user.role == 'Patient':
        preselected_patient = Patient.query.filter(
            (Patient.user_id == user.id) | (Patient.email == user.email)
        ).first()

    if request.method == 'POST':
        patient_id = request.form.get('patient_id', type=int)
        doctor_id = request.form.get('doctor_id', type=int)
        date_str = request.form.get('appointment_date', '').strip()
        time_slot = request.form.get('time_slot', '').strip()
        reason = request.form.get('reason', '').strip()

        # If logged in as patient, enforce own patient ID
        if user.role == 'Patient':
            if not preselected_patient:
                flash('Your user account is not linked to a patient profile. Please contact reception.', 'danger')
                return redirect(url_for('portals.dashboard'))
            patient_id = preselected_patient.id

        if not patient_id or not doctor_id or not date_str or not time_slot:
            flash('All fields (Patient, Doctor, Date, Time Slot) are required.', 'danger')
            return render_template('appointments/book.html', doctors=doctors, patients=patients, preselected_patient=preselected_patient)

        try:
            apt_date = datetime.strptime(date_str, '%Y-%m-%d').date()
        except ValueError:
            flash('Invalid date format. Use YYYY-MM-DD.', 'danger')
            return render_template('appointments/book.html', doctors=doctors, patients=patients, preselected_patient=preselected_patient)

        if apt_date < date.today():
            flash('Cannot schedule an appointment in the past.', 'danger')
            return render_template('appointments/book.html', doctors=doctors, patients=patients, preselected_patient=preselected_patient)

        # FR-APT-002 & Business Rule 1: A doctor cannot have two appointments at the same time
        existing_conflict = Appointment.query.filter(
            Appointment.doctor_id == doctor_id,
            Appointment.appointment_date == apt_date,
            Appointment.time_slot == time_slot,
            Appointment.status != Appointment.STATUS_CANCELLED
        ).first()

        if existing_conflict:
            flash(
                f"Appointment Conflict (FR-APT-002): Doctor is already booked on {date_str} at {time_slot}. "
                "Please select an alternate available time slot.",
                'danger'
            )
            log_audit_event(
                action='APPOINTMENT_CONFLICT_BLOCKED',
                entity='Appointment',
                details=f"Prevented double-booking for Doctor #{doctor_id} on {date_str} at {time_slot}"
            )
            return render_template('appointments/book.html', doctors=doctors, patients=patients, preselected_patient=preselected_patient)

        # Retrieve doctor for department reference
        doctor = db.session.get(Doctor, doctor_id)
        apt_number = generate_appointment_number()

        appointment = Appointment(
            appointment_number=apt_number,
            patient_id=patient_id,
            doctor_id=doctor_id,
            department_id=doctor.department_id if doctor else None,
            appointment_date=apt_date,
            time_slot=time_slot,
            reason=reason,
            status=Appointment.STATUS_SCHEDULED
        )
        db.session.add(appointment)
        db.session.commit()

        # Notification for doctor and patient
        patient = db.session.get(Patient, patient_id)
        if doctor and doctor.user_id:
            send_notification(
                user_id=doctor.user_id,
                title='New Appointment Scheduled',
                message=f"Appointment {apt_number} with patient {patient.full_name} on {apt_date} at {time_slot}.",
                notification_type='Appointment',
                link=url_for('appointments.view', id=appointment.id)
            )

        log_audit_event(
            action='BOOK_APPOINTMENT',
            entity='Appointment',
            entity_id=appointment.id,
            details=f"Booked {apt_number} for Patient #{patient_id} with Dr. #{doctor_id} on {apt_date} at {time_slot}"
        )

        flash(f"Appointment booked successfully! Reference Number: {apt_number}", 'success')
        return redirect(url_for('appointments.view', id=appointment.id))

    return render_template('appointments/book.html', doctors=doctors, patients=patients, preselected_patient=preselected_patient)

@appointment_bp.route('/<int:id>')
@login_required
def view(id):
    """View appointment details."""
    user = get_current_user()
    appointment = db.session.get(Appointment, id)
    if not appointment:
        flash('Appointment not found.', 'danger')
        return redirect(url_for('appointments.index'))

    # Security check for patient
    if user.role == 'Patient':
        if not (appointment.patient.user_id == user.id or appointment.patient.email == user.email):
            flash('Access Denied.', 'danger')
            return redirect(url_for('portals.dashboard'))

    return render_template('appointments/view.html', appointment=appointment)

@appointment_bp.route('/<int:id>/cancel', methods=['POST'])
@login_required
def cancel(id):
    """Cancel an existing appointment."""
    appointment = db.session.get(Appointment, id)
    if not appointment:
        flash('Appointment not found.', 'danger')
        return redirect(url_for('appointments.index'))

    appointment.status = Appointment.STATUS_CANCELLED
    db.session.commit()
    log_audit_event('CANCEL_APPOINTMENT', 'Appointment', appointment.id, f"Cancelled {appointment.appointment_number}")
    flash(f"Appointment {appointment.appointment_number} has been cancelled.", 'info')
    return redirect(url_for('appointments.view', id=appointment.id))

@appointment_bp.route('/<int:id>/complete', methods=['POST'])
@login_required
@roles_required('Doctor', 'System Administrator')
def complete(id):
    """Mark appointment as completed."""
    appointment = db.session.get(Appointment, id)
    if not appointment:
        flash('Appointment not found.', 'danger')
        return redirect(url_for('appointments.index'))

    appointment.status = Appointment.STATUS_COMPLETED
    db.session.commit()
    flash(f"Appointment {appointment.appointment_number} marked as Completed.", 'success')
    return redirect(url_for('appointments.view', id=appointment.id))

@appointment_bp.route('/api/available-slots')
@login_required
def available_slots():
    """AJAX endpoint: dynamically returns open appointment slots for a doctor and date."""
    doctor_id = request.args.get('doctor_id', type=int)
    date_str = request.args.get('date', '').strip()

    if not doctor_id or not date_str:
        return jsonify({'slots': []})

    try:
        target_date = datetime.strptime(date_str, '%Y-%m-%d').date()
    except ValueError:
        return jsonify({'error': 'Invalid date format', 'slots': []})

    slots = get_doctor_available_slots(doctor_id, target_date)
    return jsonify({'doctor_id': doctor_id, 'date': date_str, 'slots': slots})
