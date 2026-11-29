from flask import Blueprint, render_template, request, redirect, url_for, flash
from datetime import date, datetime
from extensions import db
from models import MedicalRecord, Appointment, Patient, Doctor
from utils.decorators import login_required, roles_required, log_audit_event, get_current_user
from utils.helpers import generate_record_number

medical_record_bp = Blueprint('medical_records', __name__, url_prefix='/medical-records')

@medical_record_bp.route('/')
@login_required
@roles_required('System Administrator', 'Doctor', 'Hospital Management')
def index():
    """List medical records."""
    user = get_current_user()
    page = request.args.get('page', 1, type=int)
    query = MedicalRecord.query

    if user.role == 'Doctor':
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if doctor:
            query = query.filter_by(doctor_id=doctor.id)
        else:
            query = query.filter(MedicalRecord.id == -1)

    pagination = query.order_by(MedicalRecord.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template('medical_records/index.html', pagination=pagination)

@medical_record_bp.route('/create', methods=['GET', 'POST'])
@login_required
@roles_required('Doctor', 'System Administrator')
def create():
    """Doctor Consultation: Create new medical record (Business Rule: Only authorized doctors)."""
    user = get_current_user()
    doctor = Doctor.query.filter_by(user_id=user.id).first() if user.role == 'Doctor' else None

    appointment_id = request.args.get('appointment_id', type=int)
    patient_id = request.args.get('patient_id', type=int)

    selected_appointment = db.session.get(Appointment, appointment_id) if appointment_id else None
    if selected_appointment:
        patient_id = selected_appointment.patient_id
        if not doctor and selected_appointment.doctor_id:
            doctor = db.session.get(Doctor, selected_appointment.doctor_id)

    selected_patient = db.session.get(Patient, patient_id) if patient_id else None

    if request.method == 'POST':
        p_id = request.form.get('patient_id', type=int)
        d_id = request.form.get('doctor_id', type=int)
        apt_id = request.form.get('appointment_id', type=int) or None
        symptoms = request.form.get('symptoms', '').strip()
        diagnosis = request.form.get('diagnosis', '').strip()
        treatment_plan = request.form.get('treatment_plan', '').strip()
        blood_pressure = request.form.get('blood_pressure', '').strip()
        pulse_rate = request.form.get('pulse_rate', '').strip()
        temperature = request.form.get('temperature', '').strip()
        weight = request.form.get('weight', '').strip()
        notes = request.form.get('notes', '').strip()

        if not p_id or not symptoms or not diagnosis:
            flash('Patient, Symptoms, and Diagnosis are required.', 'danger')
            return render_template(
                'medical_records/create.html',
                patient=selected_patient,
                appointment=selected_appointment,
                doctor=doctor
            )

        # Enforce authorized doctor rule
        if user.role == 'Doctor' and doctor:
            d_id = doctor.id

        record_num = generate_record_number()
        record = MedicalRecord(
            record_number=record_num,
            patient_id=p_id,
            doctor_id=d_id,
            appointment_id=apt_id,
            visit_date=date.today(),
            symptoms=symptoms,
            diagnosis=diagnosis,
            treatment_plan=treatment_plan,
            blood_pressure=blood_pressure,
            pulse_rate=pulse_rate,
            temperature=temperature,
            weight=weight,
            notes=notes
        )
        db.session.add(record)

        # Mark appointment as completed if linked
        if apt_id:
            apt = db.session.get(Appointment, apt_id)
            if apt:
                apt.status = Appointment.STATUS_COMPLETED

        db.session.commit()

        log_audit_event(
            action='CREATE_MEDICAL_RECORD',
            entity='MedicalRecord',
            entity_id=record.id,
            details=f"Doctor #{d_id} created medical record {record_num} for Patient #{p_id}"
        )

        flash(f"Medical Record {record_num} created successfully.", 'success')
        return redirect(url_for('medical_records.view', id=record.id))

    return render_template(
        'medical_records/create.html',
        patient=selected_patient,
        appointment=selected_appointment,
        doctor=doctor
    )

@medical_record_bp.route('/<int:id>')
@login_required
def view(id):
    """View medical record."""
    user = get_current_user()
    record = db.session.get(MedicalRecord, id)
    if not record:
        flash('Medical record not found.', 'danger')
        return redirect(url_for('medical_records.index'))

    # Patient privacy business rule: Patient can only view their own medical record
    if user.role == 'Patient':
        if not (record.patient.user_id == user.id or record.patient.email == user.email):
            log_audit_event('UNAUTHORIZED_RECORD_ACCESS', 'MedicalRecord', id, f"Patient {user.username} tried reading record {id}")
            flash('Access Denied: You may only view your own medical records.', 'danger')
            return redirect(url_for('portals.dashboard'))

    return render_template('medical_records/view.html', record=record)

@medical_record_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@roles_required('Doctor', 'System Administrator')
def edit(id):
    """Edit existing medical record (Only authorized doctors / admin)."""
    user = get_current_user()
    record = db.session.get(MedicalRecord, id)
    if not record:
        flash('Medical record not found.', 'danger')
        return redirect(url_for('medical_records.index'))

    # Doctor check
    if user.role == 'Doctor':
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if not doctor or record.doctor_id != doctor.id:
            flash('Access Denied: You can only edit medical records you authored.', 'danger')
            return redirect(url_for('medical_records.view', id=record.id))

    if request.method == 'POST':
        record.symptoms = request.form.get('symptoms', record.symptoms).strip()
        record.diagnosis = request.form.get('diagnosis', record.diagnosis).strip()
        record.treatment_plan = request.form.get('treatment_plan', record.treatment_plan).strip()
        record.blood_pressure = request.form.get('blood_pressure', record.blood_pressure).strip()
        record.pulse_rate = request.form.get('pulse_rate', record.pulse_rate).strip()
        record.temperature = request.form.get('temperature', record.temperature).strip()
        record.weight = request.form.get('weight', record.weight).strip()
        record.notes = request.form.get('notes', record.notes).strip()

        db.session.commit()
        log_audit_event('UPDATE_MEDICAL_RECORD', 'MedicalRecord', record.id, f"Updated record {record.record_number}")
        flash('Medical record updated successfully.', 'success')
        return redirect(url_for('medical_records.view', id=record.id))

    return render_template('medical_records/edit.html', record=record)
