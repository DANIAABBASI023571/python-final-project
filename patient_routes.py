from flask import Blueprint, render_template, request, redirect, url_for, flash
from datetime import datetime
from extensions import db
from models import Patient, User, Appointment, MedicalRecord, Prescription, LaboratoryReport, Invoice
from utils.decorators import login_required, roles_required, log_audit_event, get_current_user
from utils.helpers import generate_patient_id

patient_bp = Blueprint('patients', __name__, url_prefix='/patients')

@patient_bp.route('/')
@login_required
@roles_required('System Administrator', 'Receptionist', 'Doctor', 'Hospital Management', 'Laboratory Staff')
def index():
    """List and search registered patients."""
    search_query = request.args.get('q', '').strip()
    page = request.args.get('page', 1, type=int)

    query = Patient.query
    if search_query:
        query = query.filter(
            (Patient.patient_id_number.ilike(f"%{search_query}%")) |
            (Patient.first_name.ilike(f"%{search_query}%")) |
            (Patient.last_name.ilike(f"%{search_query}%")) |
            (Patient.phone.ilike(f"%{search_query}%")) |
            (Patient.email.ilike(f"%{search_query}%"))
        )

    pagination = query.order_by(Patient.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template('patients/index.html', pagination=pagination, search_query=search_query)

@patient_bp.route('/register', methods=['GET', 'POST'])
@login_required
@roles_required('System Administrator', 'Receptionist')
def register():
    """FR-PAT-001: Register a new patient."""
    if request.method == 'POST':
        first_name = request.form.get('first_name', '').strip()
        last_name = request.form.get('last_name', '').strip()
        dob_str = request.form.get('date_of_birth', '').strip()
        gender = request.form.get('gender', '').strip()
        blood_group = request.form.get('blood_group', '').strip()
        phone = request.form.get('phone', '').strip()
        email = request.form.get('email', '').strip()
        address = request.form.get('address', '').strip()
        emergency_contact_name = request.form.get('emergency_contact_name', '').strip()
        emergency_contact_phone = request.form.get('emergency_contact_phone', '').strip()
        medical_history = request.form.get('medical_history', '').strip()
        create_account = request.form.get('create_user_account') == '1'

        # Validation
        errors = []
        if not first_name or not last_name:
            errors.append('Patient first and last name are required.')
        if not dob_str:
            errors.append('Date of birth is required.')
        if not gender:
            errors.append('Gender is required.')
        if not phone:
            errors.append('Contact phone number is required.')
        if not address:
            errors.append('Residential address is required.')
        if not emergency_contact_name or not emergency_contact_phone:
            errors.append('Emergency contact name and phone number are required.')

        dob = None
        if dob_str:
            try:
                dob = datetime.strptime(dob_str, '%Y-%m-%d').date()
            except ValueError:
                errors.append('Invalid date format for Date of Birth. Use YYYY-MM-DD.')

        if errors:
            for err in errors:
                flash(err, 'danger')
            return render_template('patients/register.html', form_data=request.form)

        # Generate unique patient ID
        patient_id_number = generate_patient_id()

        # Optional portal account creation
        user_account = None
        if create_account and email:
            existing_user = User.query.filter((User.email == email) | (User.username == email)).first()
            if not existing_user:
                default_password = f"Patient@{datetime.now().year}"
                user_account = User(
                    username=email,
                    email=email,
                    role='Patient',
                    full_name=f"{first_name} {last_name}",
                    phone=phone
                )
                user_account.set_password(default_password)
                db.session.add(user_account)
                db.session.flush()

        patient = Patient(
            user_id=user_account.id if user_account else None,
            patient_id_number=patient_id_number,
            first_name=first_name,
            last_name=last_name,
            date_of_birth=dob,
            gender=gender,
            blood_group=blood_group,
            phone=phone,
            email=email,
            address=address,
            emergency_contact_name=emergency_contact_name,
            emergency_contact_phone=emergency_contact_phone,
            medical_history=medical_history,
            is_active=True
        )
        db.session.add(patient)
        db.session.commit()

        log_audit_event(
            action='REGISTER_PATIENT',
            entity='Patient',
            entity_id=patient.id,
            details=f"Registered patient {patient.full_name} ({patient.patient_id_number})"
        )

        flash(f"Patient {patient.full_name} registered successfully with ID: {patient.patient_id_number}", 'success')
        return redirect(url_for('patients.view', id=patient.id))

    return render_template('patients/register.html', form_data={})

@patient_bp.route('/<int:id>')
@login_required
def view(id):
    """View complete patient dossier."""
    user = get_current_user()
    patient = db.session.get(Patient, id)
    if not patient:
        flash('Patient not found.', 'danger')
        return redirect(url_for('patients.index'))

    # Patient privacy business rule: Patient can only view their own record
    if user.role == 'Patient':
        if not (patient.user_id == user.id or patient.email == user.email):
            log_audit_event('UNAUTHORIZED_PATIENT_VIEW', 'Patient', id, f"Patient {user.username} tried viewing patient {id}")
            flash('Access Denied: You may only view your own medical file.', 'danger')
            return redirect(url_for('portals.dashboard'))

    appointments = patient.appointments.order_by(Appointment.appointment_date.desc(), Appointment.created_at.desc()).all()
    medical_records = patient.medical_records.order_by(MedicalRecord.visit_date.desc()).all()
    prescriptions = patient.prescriptions.order_by(Prescription.created_at.desc()).all()
    lab_reports = patient.lab_reports.order_by(LaboratoryReport.created_at.desc()).all()
    invoices = patient.invoices.order_by(Invoice.created_at.desc()).all()

    return render_template(
        'patients/view.html',
        patient=patient,
        appointments=appointments,
        medical_records=medical_records,
        prescriptions=prescriptions,
        lab_reports=lab_reports,
        invoices=invoices
    )

@patient_bp.route('/<int:id>/edit', methods=['GET', 'POST'])
@login_required
@roles_required('System Administrator', 'Receptionist')
def edit(id):
    """Update patient personal and contact details."""
    patient = db.session.get(Patient, id)
    if not patient:
        flash('Patient not found.', 'danger')
        return redirect(url_for('patients.index'))

    if request.method == 'POST':
        patient.first_name = request.form.get('first_name', patient.first_name).strip()
        patient.last_name = request.form.get('last_name', patient.last_name).strip()
        dob_str = request.form.get('date_of_birth', '').strip()
        if dob_str:
            try:
                patient.date_of_birth = datetime.strptime(dob_str, '%Y-%m-%d').date()
            except ValueError:
                pass
        patient.gender = request.form.get('gender', patient.gender)
        patient.blood_group = request.form.get('blood_group', patient.blood_group)
        patient.phone = request.form.get('phone', patient.phone).strip()
        patient.email = request.form.get('email', patient.email).strip()
        patient.address = request.form.get('address', patient.address).strip()
        patient.emergency_contact_name = request.form.get('emergency_contact_name', patient.emergency_contact_name).strip()
        patient.emergency_contact_phone = request.form.get('emergency_contact_phone', patient.emergency_contact_phone).strip()
        patient.medical_history = request.form.get('medical_history', patient.medical_history).strip()

        db.session.commit()
        log_audit_event('UPDATE_PATIENT', 'Patient', patient.id, f"Updated record for {patient.full_name}")
        flash('Patient record updated successfully.', 'success')
        return redirect(url_for('patients.view', id=patient.id))

    return render_template('patients/edit.html', patient=patient)
