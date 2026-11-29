import random
import string
from datetime import datetime, time, timedelta
from extensions import db
from models import Patient, Appointment, MedicalRecord, Prescription, LaboratoryReport, Invoice, Payment, Notification, Doctor

def generate_random_digits(n=4):
    return ''.join(random.choices(string.digits, k=n))

def generate_patient_id():
    """Format: PAT-YYYY-XXXX"""
    year = datetime.now().year
    while True:
        candidate = f"PAT-{year}-{generate_random_digits(4)}"
        if not Patient.query.filter_by(patient_id_number=candidate).first():
            return candidate

def generate_appointment_number():
    """Format: APT-YYYY-XXXX"""
    year = datetime.now().year
    while True:
        candidate = f"APT-{year}-{generate_random_digits(5)}"
        if not Appointment.query.filter_by(appointment_number=candidate).first():
            return candidate

def generate_record_number():
    """Format: REC-YYYY-XXXX"""
    year = datetime.now().year
    while True:
        candidate = f"REC-{year}-{generate_random_digits(5)}"
        if not MedicalRecord.query.filter_by(record_number=candidate).first():
            return candidate

def generate_prescription_number():
    """Format: RX-YYYY-XXXX"""
    year = datetime.now().year
    while True:
        candidate = f"RX-{year}-{generate_random_digits(5)}"
        if not Prescription.query.filter_by(prescription_number=candidate).first():
            return candidate

def generate_lab_report_number():
    """Format: LAB-YYYY-XXXX"""
    year = datetime.now().year
    while True:
        candidate = f"LAB-{year}-{generate_random_digits(5)}"
        if not LaboratoryReport.query.filter_by(report_number=candidate).first():
            return candidate

def generate_invoice_number():
    """Format: INV-YYYY-XXXX"""
    year = datetime.now().year
    while True:
        candidate = f"INV-{year}-{generate_random_digits(5)}"
        if not Invoice.query.filter_by(invoice_number=candidate).first():
            return candidate

def generate_payment_number():
    """Format: PAY-YYYY-XXXX"""
    year = datetime.now().year
    while True:
        candidate = f"PAY-{year}-{generate_random_digits(5)}"
        if not Payment.query.filter_by(payment_number=candidate).first():
            return candidate

def send_notification(user_id, title, message, notification_type='General', link=None):
    """Create and dispatch in-app notification to a user."""
    try:
        notif = Notification(
            user_id=user_id,
            title=title,
            message=message,
            notification_type=notification_type,
            link=link
        )
        db.session.add(notif)
        db.session.commit()
        return notif
    except Exception as e:
        db.session.rollback()
        print(f"[Notification Error]: {e}")
        return None

def get_doctor_available_slots(doctor_id, target_date):
    """
    Generate available 30-minute appointment slots for a given doctor on a given date.
    Checks doctor's working hours and filters out already scheduled appointments (FR-APT-001, FR-APT-002).
    """
    doctor = db.session.get(Doctor, doctor_id)
    if not doctor:
        return []

    # Check day of week
    day_name = target_date.strftime('%A')
    available_days = [d.strip() for d in (doctor.available_days or '').split(',')]
    if available_days and day_name not in available_days:
        return []

    # Parse start and end times (default 09:00 to 17:00)
    try:
        start_h, start_m = map(int, doctor.start_time.split(':'))
        end_h, end_m = map(int, doctor.end_time.split(':'))
    except Exception:
        start_h, start_m = 9, 0
        end_h, end_m = 17, 0

    slots = []
    curr = datetime.combine(target_date, time(start_h, start_m))
    end_dt = datetime.combine(target_date, time(end_h, end_m))

    while curr < end_dt:
        time_str = curr.strftime('%H:%M')
        slots.append(time_str)
        curr += timedelta(minutes=30)

    # Fetch booked appointments for this doctor on this date (not cancelled)
    booked_appointments = Appointment.query.filter(
        Appointment.doctor_id == doctor_id,
        Appointment.appointment_date == target_date,
        Appointment.status != Appointment.STATUS_CANCELLED
    ).all()

    booked_slots = {apt.time_slot for apt in booked_appointments}

    return [s for s in slots if s not in booked_slots]
