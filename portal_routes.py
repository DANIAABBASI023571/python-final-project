from flask import Blueprint, render_template, redirect, url_for, session, request
from datetime import date, datetime
from extensions import db
from models import User, Patient, Doctor, Department, Appointment, MedicalRecord, Prescription, LaboratoryReport, Invoice, AuditLog
from utils.decorators import login_required, get_current_user

portals_bp = Blueprint('portals', __name__)

@portals_bp.route('/')
def index():
    """Landing route: redirect to dashboard if logged in, else to login page."""
    if 'user_id' in session:
        return redirect(url_for('portals.dashboard'))
    return redirect(url_for('auth.login'))

@portals_bp.route('/dashboard')
@login_required
def dashboard():
    """Role-aware dashboard routing (FR-AUTH-002)."""
    user = get_current_user()
    today = date.today()

    if user.role == 'System Administrator':
        total_users = User.query.count()
        total_patients = Patient.query.count()
        total_doctors = Doctor.query.count()
        total_appointments = Appointment.query.count()
        recent_logs = AuditLog.query.order_by(AuditLog.timestamp.desc()).limit(10).all()
        return render_template(
            'dashboards/admin_dashboard.html',
            user=user,
            total_users=total_users,
            total_patients=total_patients,
            total_doctors=total_doctors,
            total_appointments=total_appointments,
            recent_logs=recent_logs
        )

    elif user.role == 'Doctor':
        doctor = Doctor.query.filter_by(user_id=user.id).first()
        doctor_id = doctor.id if doctor else None
        
        today_appointments = []
        pending_records_count = 0
        total_consultations = 0
        
        if doctor:
            today_appointments = Appointment.query.filter(
                Appointment.doctor_id == doctor.id,
                Appointment.appointment_date == today,
                Appointment.status != Appointment.STATUS_CANCELLED
            ).order_by(Appointment.time_slot.asc()).all()
            
            pending_records_count = Appointment.query.filter(
                Appointment.doctor_id == doctor.id,
                Appointment.status == Appointment.STATUS_SCHEDULED
            ).count()
            
            total_consultations = MedicalRecord.query.filter_by(doctor_id=doctor.id).count()

        return render_template(
            'dashboards/doctor_dashboard.html',
            user=user,
            doctor=doctor,
            today_appointments=today_appointments,
            pending_count=pending_records_count,
            total_consultations=total_consultations,
            today=today
        )

    elif user.role == 'Receptionist':
        today_appointments = Appointment.query.filter(
            Appointment.appointment_date == today
        ).order_by(Appointment.time_slot.asc()).all()

        total_patients = Patient.query.count()
        scheduled_today = sum(1 for a in today_appointments if a.status == Appointment.STATUS_SCHEDULED)
        completed_today = sum(1 for a in today_appointments if a.status == Appointment.STATUS_COMPLETED)

        recent_patients = Patient.query.order_by(Patient.created_at.desc()).limit(5).all()

        return render_template(
            'dashboards/receptionist_dashboard.html',
            user=user,
            today_appointments=today_appointments,
            total_patients=total_patients,
            scheduled_today=scheduled_today,
            completed_today=completed_today,
            recent_patients=recent_patients,
            today=today
        )

    elif user.role == 'Laboratory Staff':
        pending_tests = LaboratoryReport.query.filter(
            LaboratoryReport.status.in_([LaboratoryReport.STATUS_PENDING, LaboratoryReport.STATUS_SAMPLE_COLLECTED, LaboratoryReport.STATUS_IN_PROGRESS])
        ).order_by(LaboratoryReport.created_at.desc()).all()

        completed_today_count = LaboratoryReport.query.filter(
            LaboratoryReport.status == LaboratoryReport.STATUS_COMPLETED,
            LaboratoryReport.report_date >= datetime.combine(today, datetime.min.time())
        ).count()

        total_tests_count = LaboratoryReport.query.count()

        return render_template(
            'dashboards/lab_dashboard.html',
            user=user,
            pending_tests=pending_tests,
            completed_today_count=completed_today_count,
            total_tests_count=total_tests_count
        )

    elif user.role == 'Patient':
        # Find patient record
        patient = Patient.query.filter(
            (Patient.user_id == user.id) | (Patient.email == user.email)
        ).first()

        upcoming_appointments = []
        medical_records = []
        prescriptions = []
        lab_reports = []
        invoices = []

        if patient:
            upcoming_appointments = Appointment.query.filter(
                Appointment.patient_id == patient.id,
                Appointment.appointment_date >= today,
                Appointment.status == Appointment.STATUS_SCHEDULED
            ).order_by(Appointment.appointment_date.asc(), Appointment.time_slot.asc()).all()

            medical_records = MedicalRecord.query.filter_by(patient_id=patient.id).order_by(MedicalRecord.visit_date.desc()).all()
            prescriptions = patient.prescriptions.order_by(Prescription.created_at.desc()).limit(5).all()
            lab_reports = LaboratoryReport.query.filter_by(patient_id=patient.id).order_by(LaboratoryReport.created_at.desc()).all()
            invoices = Invoice.query.filter_by(patient_id=patient.id).order_by(Invoice.created_at.desc()).all()

        return render_template(
            'dashboards/patient_dashboard.html',
            user=user,
            patient=patient,
            upcoming_appointments=upcoming_appointments,
            medical_records=medical_records,
            prescriptions=prescriptions,
            lab_reports=lab_reports,
            invoices=invoices
        )

    elif user.role == 'Hospital Management':
        total_patients = Patient.query.count()
        total_doctors = Doctor.query.count()
        total_appointments = Appointment.query.count()
        completed_appointments = Appointment.query.filter_by(status=Appointment.STATUS_COMPLETED).count()

        total_revenue = db.session.query(db.func.sum(Invoice.paid_amount)).scalar() or 0.0
        total_billed = db.session.query(db.func.sum(Invoice.total_amount)).scalar() or 0.0
        total_outstanding = db.session.query(db.func.sum(Invoice.balance_due)).scalar() or 0.0

        dept_data = db.session.query(
            Department.name, db.func.count(Appointment.id)
        ).outerjoin(Appointment, Department.id == Appointment.department_id)\
         .group_by(Department.name).all()

        return render_template(
            'dashboards/management_dashboard.html',
            user=user,
            total_patients=total_patients,
            total_doctors=total_doctors,
            total_appointments=total_appointments,
            completed_appointments=completed_appointments,
            total_revenue=round(total_revenue, 2),
            total_billed=round(total_billed, 2),
            total_outstanding=round(total_outstanding, 2),
            dept_data=dept_data
        )

    return render_template('dashboards/default_dashboard.html', user=user)
