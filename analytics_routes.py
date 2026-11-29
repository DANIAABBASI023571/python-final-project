from flask import Blueprint, render_template, jsonify
from extensions import db
from models import Patient, Doctor, Appointment, Department, Invoice, LaboratoryReport
from utils.decorators import login_required, roles_required

analytics_bp = Blueprint('analytics', __name__, url_prefix='/analytics')

@analytics_bp.route('/')
@login_required
@roles_required('Hospital Management', 'System Administrator')
def index():
    """Reporting and analytics dashboard."""
    total_patients = Patient.query.count()
    total_doctors = Doctor.query.count()
    total_appointments = Appointment.query.count()
    total_revenue = db.session.query(db.func.sum(Invoice.paid_amount)).scalar() or 0.0
    total_billed = db.session.query(db.func.sum(Invoice.total_amount)).scalar() or 0.0
    total_outstanding = db.session.query(db.func.sum(Invoice.balance_due)).scalar() or 0.0
    total_labs = LaboratoryReport.query.count()

    return render_template(
        'analytics/index.html',
        total_patients=total_patients,
        total_doctors=total_doctors,
        total_appointments=total_appointments,
        total_revenue=round(total_revenue, 2),
        total_billed=round(total_billed, 2),
        total_outstanding=round(total_outstanding, 2),
        total_labs=total_labs
    )

@analytics_bp.route('/api/stats')
@login_required
@roles_required('Hospital Management', 'System Administrator')
def chart_data():
    """Return JSON metrics for Chart.js rendering."""
    # Appointment status distribution
    statuses = ['Scheduled', 'Completed', 'Cancelled']
    apt_counts = []
    for s in statuses:
        count = Appointment.query.filter_by(status=s).count()
        apt_counts.append(count)

    # Department appointments
    dept_rows = db.session.query(
        Department.name, db.func.count(Appointment.id)
    ).outerjoin(Appointment, Department.id == Appointment.department_id)\
     .group_by(Department.name).all()

    dept_labels = [row[0] for row in dept_rows]
    dept_counts = [row[1] for row in dept_rows]

    # Invoices summary
    paid_sum = db.session.query(db.func.sum(Invoice.paid_amount)).scalar() or 0.0
    balance_sum = db.session.query(db.func.sum(Invoice.balance_due)).scalar() or 0.0

    return jsonify({
        'appointment_status': {
            'labels': statuses,
            'data': apt_counts
        },
        'departments': {
            'labels': dept_labels,
            'data': dept_counts
        },
        'financials': {
            'labels': ['Collected Revenue', 'Outstanding Balance'],
            'data': [round(paid_sum, 2), round(balance_sum, 2)]
        }
    })
