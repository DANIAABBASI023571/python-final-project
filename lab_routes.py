from flask import Blueprint, render_template, request, redirect, url_for, flash
from datetime import datetime, date
from extensions import db
from models import LaboratoryTest, LaboratoryReport, Patient, Doctor, Appointment
from utils.decorators import login_required, roles_required, log_audit_event, get_current_user
from utils.helpers import generate_lab_report_number

lab_bp = Blueprint('laboratory', __name__, url_prefix='/laboratory')

@lab_bp.route('/')
@login_required
def index():
    """List laboratory orders and reports."""
    user = get_current_user()
    status_filter = request.args.get('status', '').strip()
    page = request.args.get('page', 1, type=int)

    query = LaboratoryReport.query

    if user.role == 'Patient':
        patient = Patient.query.filter(
            (Patient.user_id == user.id) | (Patient.email == user.email)
        ).first()
        if patient:
            query = query.filter_by(patient_id=patient.id)
        else:
            query = query.filter(LaboratoryReport.id == -1)

    if status_filter:
        query = query.filter_by(status=status_filter)

    pagination = query.order_by(LaboratoryReport.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template('laboratory/index.html', pagination=pagination, status_filter=status_filter)

@lab_bp.route('/tests')
@login_required
def test_catalog():
    """View diagnostic lab test price catalog."""
    tests = LaboratoryTest.query.order_by(LaboratoryTest.test_name.asc()).all()
    return render_template('laboratory/catalog.html', tests=tests)

@lab_bp.route('/request', methods=['GET', 'POST'])
@login_required
@roles_required('Doctor', 'System Administrator', 'Receptionist')
def request_test():
    """Doctor or staff orders a laboratory test for a patient."""
    user = get_current_user()
    doctor = Doctor.query.filter_by(user_id=user.id).first() if user.role == 'Doctor' else None

    patient_id = request.args.get('patient_id', type=int)
    appointment_id = request.args.get('appointment_id', type=int)

    tests = LaboratoryTest.query.order_by(LaboratoryTest.test_name.asc()).all()
    patients = Patient.query.filter_by(is_active=True).order_by(Patient.first_name.asc()).all()
    doctors = Doctor.query.all()

    if request.method == 'POST':
        p_id = request.form.get('patient_id', type=int)
        d_id = request.form.get('doctor_id', type=int)
        t_id = request.form.get('test_id', type=int)
        apt_id = request.form.get('appointment_id', type=int) or None

        if user.role == 'Doctor' and doctor:
            d_id = doctor.id

        if not p_id or not d_id or not t_id:
            flash('Patient, Doctor, and Test selection are required.', 'danger')
            return render_template(
                'laboratory/request.html',
                tests=tests,
                patients=patients,
                doctors=doctors,
                selected_patient=patient_id,
                selected_appointment=appointment_id,
                current_doctor=doctor
            )

        test_obj = db.session.get(LaboratoryTest, t_id)
        report_num = generate_lab_report_number()

        lab_report = LaboratoryReport(
            report_number=report_num,
            patient_id=p_id,
            doctor_id=d_id,
            test_id=t_id,
            appointment_id=apt_id,
            requested_date=date.today(),
            status=LaboratoryReport.STATUS_PENDING,
            reference_range=test_obj.normal_range if test_obj else None
        )
        db.session.add(lab_report)
        db.session.commit()

        log_audit_event(
            action='ORDER_LAB_TEST',
            entity='LaboratoryReport',
            entity_id=lab_report.id,
            details=f"Ordered {test_obj.test_name if test_obj else ''} for Patient #{p_id}"
        )

        flash(f"Laboratory test requested successfully! Report Reference: {report_num}", 'success')
        return redirect(url_for('laboratory.view', id=lab_report.id))

    return render_template(
        'laboratory/request.html',
        tests=tests,
        patients=patients,
        doctors=doctors,
        selected_patient=patient_id,
        selected_appointment=appointment_id,
        current_doctor=doctor
    )

@lab_bp.route('/<int:id>')
@login_required
def view(id):
    """View laboratory report and results."""
    user = get_current_user()
    report = db.session.get(LaboratoryReport, id)
    if not report:
        flash('Laboratory report not found.', 'danger')
        return redirect(url_for('laboratory.index'))

    # Security check for patient
    if user.role == 'Patient':
        if not (report.patient.user_id == user.id or report.patient.email == user.email):
            flash('Access Denied: You may only view your own lab reports.', 'danger')
            return redirect(url_for('portals.dashboard'))

    return render_template('laboratory/view.html', report=report)

@lab_bp.route('/<int:id>/update-results', methods=['GET', 'POST'])
@login_required
@roles_required('Laboratory Staff', 'System Administrator')
def update_results(id):
    """
    Laboratory staff enters/updates test results (SRS Business Rule:
    Laboratory staff can update laboratory results but cannot modify doctor's diagnosis).
    """
    user = get_current_user()
    report = db.session.get(LaboratoryReport, id)
    if not report:
        flash('Laboratory report not found.', 'danger')
        return redirect(url_for('laboratory.index'))

    if request.method == 'POST':
        test_result = request.form.get('test_result', '').strip()
        reference_range = request.form.get('reference_range', report.reference_range).strip()
        comments = request.form.get('comments', '').strip()
        status = request.form.get('status', LaboratoryReport.STATUS_COMPLETED)

        if not test_result and status == LaboratoryReport.STATUS_COMPLETED:
            flash('Test result value is required to complete the report.', 'danger')
            return render_template('laboratory/update_results.html', report=report)

        report.test_result = test_result
        report.reference_range = reference_range
        report.comments = comments
        report.status = status
        report.performed_by = user.full_name
        if status == LaboratoryReport.STATUS_COMPLETED:
            report.report_date = datetime.utcnow()

        db.session.commit()

        log_audit_event(
            action='UPDATE_LAB_RESULTS',
            entity='LaboratoryReport',
            entity_id=report.id,
            details=f"Updated test results for {report.report_number} by {user.username}"
        )

        flash(f"Laboratory report {report.report_number} updated successfully.", 'success')
        return redirect(url_for('laboratory.view', id=report.id))

    return render_template('laboratory/update_results.html', report=report)

@lab_bp.route('/<int:id>/print')
@login_required
def print_report(id):
    """Printable diagnostic laboratory report."""
    user = get_current_user()
    report = db.session.get(LaboratoryReport, id)
    if not report:
        flash('Laboratory report not found.', 'danger')
        return redirect(url_for('laboratory.index'))

    if user.role == 'Patient':
        if not (report.patient.user_id == user.id or report.patient.email == user.email):
            flash('Access Denied.', 'danger')
            return redirect(url_for('portals.dashboard'))

    return render_template('laboratory/print.html', report=report)
