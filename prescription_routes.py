from flask import Blueprint, render_template, request, redirect, url_for, flash
from datetime import date
from extensions import db
from models import Prescription, PrescriptionItem, MedicalRecord, Doctor, Patient
from utils.decorators import login_required, roles_required, log_audit_event, get_current_user
from utils.helpers import generate_prescription_number

prescription_bp = Blueprint('prescriptions', __name__, url_prefix='/prescriptions')

@prescription_bp.route('/')
@login_required
def index():
    """List prescriptions."""
    user = get_current_user()
    page = request.args.get('page', 1, type=int)
    query = Prescription.query

    if user.role == 'Doctor':
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        if doctor:
            query = query.filter_by(doctor_id=doctor.id)
    elif user.role == 'Patient':
        patient = Patient.query.filter(
            (Patient.user_id == user.id) | (Patient.email == user.email)
        ).first()
        if patient:
            query = query.filter_by(patient_id=patient.id)
        else:
            query = query.filter(Prescription.id == -1)

    pagination = query.order_by(Prescription.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template('prescriptions/index.html', pagination=pagination)

@prescription_bp.route('/create/<int:record_id>', methods=['GET', 'POST'])
@login_required
@roles_required('Doctor', 'System Administrator')
def create(record_id):
    """Create a new prescription from a medical record consultation."""
    user = get_current_user()
    record = db.session.get(MedicalRecord, record_id)
    if not record:
        flash('Medical record not found.', 'danger')
        return redirect(url_for('medical_records.index'))

    doctor = Doctor.query.filter_by(user_id=user.id).first() if user.role == 'Doctor' else record.doctor

    if request.method == 'POST':
        notes = request.form.get('notes', '').strip()
        medicine_names = request.form.getlist('medicine_name[]')
        dosages = request.form.getlist('dosage[]')
        frequencies = request.form.getlist('frequency[]')
        durations = request.form.getlist('duration[]')
        instructions = request.form.getlist('instructions[]')

        if not medicine_names or not any(m.strip() for m in medicine_names):
            flash('At least one medication item is required.', 'danger')
            return render_template('prescriptions/create.html', record=record)

        rx_num = generate_prescription_number()
        rx = Prescription(
            prescription_number=rx_num,
            medical_record_id=record.id,
            patient_id=record.patient_id,
            doctor_id=doctor.id if doctor else record.doctor_id,
            date_issued=date.today(),
            notes=notes,
            status='Active'
        )
        db.session.add(rx)
        db.session.flush()

        for m_name, dos, freq, dur, inst in zip(medicine_names, dosages, frequencies, durations, instructions):
            if m_name.strip():
                item = PrescriptionItem(
                    prescription_id=rx.id,
                    medicine_name=m_name.strip(),
                    dosage=dos.strip() if dos else 'Standard',
                    frequency=freq.strip() if freq else 'Once daily',
                    duration=dur.strip() if dur else '5 days',
                    instructions=inst.strip() if inst else ''
                )
                db.session.add(item)

        db.session.commit()
        log_audit_event('CREATE_PRESCRIPTION', 'Prescription', rx.id, f"Prescription {rx_num} created for Patient #{record.patient_id}")
        flash(f"Prescription {rx_num} generated successfully.", 'success')
        return redirect(url_for('prescriptions.view', id=rx.id))

    return render_template('prescriptions/create.html', record=record)

@prescription_bp.route('/<int:id>')
@login_required
def view(id):
    """View prescription."""
    user = get_current_user()
    prescription = db.session.get(Prescription, id)
    if not prescription:
        flash('Prescription not found.', 'danger')
        return redirect(url_for('prescriptions.index'))

    # Security check for patient
    if user.role == 'Patient':
        if not (prescription.patient.user_id == user.id or prescription.patient.email == user.email):
            flash('Access Denied: You may only view your own prescriptions.', 'danger')
            return redirect(url_for('portals.dashboard'))

    return render_template('prescriptions/view.html', prescription=prescription)

@prescription_bp.route('/<int:id>/print')
@login_required
def print_rx(id):
    """Clean printable layout for prescription."""
    user = get_current_user()
    prescription = db.session.get(Prescription, id)
    if not prescription:
        flash('Prescription not found.', 'danger')
        return redirect(url_for('prescriptions.index'))

    if user.role == 'Patient':
        if not (prescription.patient.user_id == user.id or prescription.patient.email == user.email):
            flash('Access Denied.', 'danger')
            return redirect(url_for('portals.dashboard'))

    return render_template('prescriptions/print.html', prescription=prescription)
