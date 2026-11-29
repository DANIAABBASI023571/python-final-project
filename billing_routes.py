from flask import Blueprint, render_template, request, redirect, url_for, flash
from datetime import datetime, date, timedelta
from extensions import db
from models import Invoice, Payment, Patient, Appointment, Doctor, LaboratoryReport
from utils.decorators import login_required, roles_required, log_audit_event, get_current_user
from utils.helpers import generate_invoice_number, generate_payment_number

billing_bp = Blueprint('billing', __name__, url_prefix='/billing')

@billing_bp.route('/')
@login_required
def index():
    """List billing invoices."""
    user = get_current_user()
    status_filter = request.args.get('status', '').strip()
    page = request.args.get('page', 1, type=int)

    query = Invoice.query

    if user.role == 'Patient':
        patient = Patient.query.filter(
            (Patient.user_id == user.id) | (Patient.email == user.email)
        ).first()
        if patient:
            query = query.filter_by(patient_id=patient.id)
        else:
            query = query.filter(Invoice.id == -1)

    if status_filter:
        query = query.filter_by(status=status_filter)

    pagination = query.order_by(Invoice.created_at.desc()).paginate(page=page, per_page=15, error_out=False)
    return render_template('billing/index.html', pagination=pagination, status_filter=status_filter)

@billing_bp.route('/generate', methods=['GET', 'POST'])
@login_required
@roles_required('System Administrator', 'Receptionist', 'Hospital Management')
def generate():
    """Generate invoice from patient visit (SRS: Only authorized staff)."""
    appointment_id = request.args.get('appointment_id', type=int)
    patient_id = request.args.get('patient_id', type=int)

    selected_appointment = db.session.get(Appointment, appointment_id) if appointment_id else None
    if selected_appointment:
        patient_id = selected_appointment.patient_id

    patients = Patient.query.filter_by(is_active=True).all()

    # Precalculate suggested fees if appointment is chosen
    suggested_consultation_fee = 0.0
    suggested_lab_fee = 0.0
    if selected_appointment:
        if selected_appointment.doctor:
            suggested_consultation_fee = selected_appointment.doctor.consultation_fee
        lab_reports = LaboratoryReport.query.filter_by(appointment_id=selected_appointment.id).all()
        suggested_lab_fee = sum(r.test.cost for r in lab_reports if r.test)

    if request.method == 'POST':
        p_id = request.form.get('patient_id', type=int)
        apt_id = request.form.get('appointment_id', type=int) or None
        consultation_fee = float(request.form.get('consultation_fee', 0.0) or 0.0)
        lab_fee = float(request.form.get('lab_fee', 0.0) or 0.0)
        pharmacy_fee = float(request.form.get('pharmacy_fee', 0.0) or 0.0)
        discount = float(request.form.get('discount', 0.0) or 0.0)
        tax = float(request.form.get('tax', 0.0) or 0.0)
        description = request.form.get('description', '').strip()

        if not p_id:
            flash('Patient selection is required.', 'danger')
            return render_template(
                'billing/generate.html',
                patients=patients,
                selected_appointment=selected_appointment,
                selected_patient=patient_id,
                consultation_fee=suggested_consultation_fee,
                lab_fee=suggested_lab_fee
            )

        subtotal = round(consultation_fee + lab_fee + pharmacy_fee, 2)
        total_amount = round(max(0.0, subtotal - discount + tax), 2)
        inv_number = generate_invoice_number()

        invoice = Invoice(
            invoice_number=inv_number,
            patient_id=p_id,
            appointment_id=apt_id,
            subtotal=subtotal,
            discount=discount,
            tax=tax,
            total_amount=total_amount,
            paid_amount=0.0,
            balance_due=total_amount,
            status=Invoice.STATUS_UNPAID,
            description=description or f"Consultation: ${consultation_fee:.2f} | Labs: ${lab_fee:.2f} | Meds: ${pharmacy_fee:.2f}",
            due_date=date.today() + timedelta(days=14)
        )
        db.session.add(invoice)
        db.session.commit()

        log_audit_event(
            action='GENERATE_INVOICE',
            entity='Invoice',
            entity_id=invoice.id,
            details=f"Generated invoice {inv_number} for Patient #{p_id}, Total: ${total_amount:.2f}"
        )

        flash(f"Invoice {inv_number} generated successfully! Amount: ${total_amount:.2f}", 'success')
        return redirect(url_for('billing.view', id=invoice.id))

    return render_template(
        'billing/generate.html',
        patients=patients,
        selected_appointment=selected_appointment,
        selected_patient=patient_id,
        consultation_fee=suggested_consultation_fee,
        lab_fee=suggested_lab_fee
    )

@billing_bp.route('/<int:id>')
@login_required
def view(id):
    """View invoice details and payment history."""
    user = get_current_user()
    invoice = db.session.get(Invoice, id)
    if not invoice:
        flash('Invoice not found.', 'danger')
        return redirect(url_for('billing.index'))

    if user.role == 'Patient':
        if not (invoice.patient.user_id == user.id or invoice.patient.email == user.email):
            flash('Access Denied: You may only view your own bills.', 'danger')
            return redirect(url_for('portals.dashboard'))

    payments = invoice.payments.order_by(Payment.payment_date.desc()).all()
    return render_template('billing/view.html', invoice=invoice, payments=payments)

@billing_bp.route('/<int:id>/pay', methods=['POST'])
@login_required
@roles_required('System Administrator', 'Receptionist', 'Hospital Management')
def record_payment(id):
    """Record payment for an invoice."""
    user = get_current_user()
    invoice = db.session.get(Invoice, id)
    if not invoice:
        flash('Invoice not found.', 'danger')
        return redirect(url_for('billing.index'))

    amount = float(request.form.get('amount_paid', 0.0) or 0.0)
    method = request.form.get('payment_method', 'Cash')
    ref = request.form.get('transaction_reference', '').strip()
    notes = request.form.get('notes', '').strip()

    if amount <= 0:
        flash('Payment amount must be greater than zero.', 'danger')
        return redirect(url_for('billing.view', id=invoice.id))

    if amount > invoice.balance_due:
        flash(f'Payment amount (${amount:.2f}) cannot exceed the balance due (${invoice.balance_due:.2f}).', 'danger')
        return redirect(url_for('billing.view', id=invoice.id))

    pay_num = generate_payment_number()
    payment = Payment(
        payment_number=pay_num,
        invoice_id=invoice.id,
        amount_paid=amount,
        payment_method=method,
        transaction_reference=ref,
        received_by=user.full_name,
        notes=notes
    )
    db.session.add(payment)
    db.session.flush()

    invoice.recalculate()
    db.session.commit()

    log_audit_event(
        action='RECORD_PAYMENT',
        entity='Payment',
        entity_id=payment.id,
        details=f"Recorded payment {pay_num} of ${amount:.2f} for Invoice {invoice.invoice_number}"
    )

    flash(f"Payment of ${amount:.2f} recorded successfully. Receipt #{pay_num}", 'success')
    return redirect(url_for('billing.view', id=invoice.id))

@billing_bp.route('/<int:id>/print')
@login_required
def print_invoice(id):
    """Printable official hospital invoice and receipt."""
    user = get_current_user()
    invoice = db.session.get(Invoice, id)
    if not invoice:
        flash('Invoice not found.', 'danger')
        return redirect(url_for('billing.index'))

    if user.role == 'Patient':
        if not (invoice.patient.user_id == user.id or invoice.patient.email == user.email):
            flash('Access Denied.', 'danger')
            return redirect(url_for('portals.dashboard'))

    payments = invoice.payments.all()
    return render_template('billing/print.html', invoice=invoice, payments=payments)
