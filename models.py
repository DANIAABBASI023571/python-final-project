from datetime import datetime, date, time
from werkzeug.security import generate_password_hash, check_password_hash
from extensions import db

class User(db.Model):
    """User account model for authentication and role-based access control (FR-AUTH-001, FR-AUTH-002)."""
    __tablename__ = 'users'

    ROLES = [
        'System Administrator',
        'Doctor',
        'Receptionist',
        'Laboratory Staff',
        'Patient',
        'Hospital Management'
    ]

    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(50), nullable=False, default='Patient')
    full_name = db.Column(db.String(120), nullable=False)
    phone = db.Column(db.String(30), nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)

    # Relationships
    doctor_profile = db.relationship('Doctor', backref='user', uselist=False, cascade='all, delete-orphan')
    patient_profile = db.relationship('Patient', backref='user', uselist=False, cascade='all, delete-orphan')
    notifications = db.relationship('Notification', backref='recipient', lazy='dynamic', cascade='all, delete-orphan')
    audit_logs = db.relationship('AuditLog', backref='user', lazy='dynamic')

    def set_password(self, password):
        """Hash and store user password."""
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        """Verify stored password hash."""
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'full_name': self.full_name,
            'phone': self.phone,
            'is_active': self.is_active,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M:%S')
        }

    def __repr__(self):
        return f'<User {self.username} [{self.role}]>'


class Department(db.Model):
    """Hospital Department model."""
    __tablename__ = 'departments'

    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(20), unique=True, nullable=False)
    name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    doctors = db.relationship('Doctor', backref='department', lazy='dynamic')
    appointments = db.relationship('Appointment', backref='department', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'name': self.name,
            'description': self.description,
            'doctor_count': self.doctors.count()
        }

    def __repr__(self):
        return f'<Department {self.name}>'


class Doctor(db.Model):
    """Doctor profile model."""
    __tablename__ = 'doctors'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='SET NULL'), nullable=True)
    specialization = db.Column(db.String(120), nullable=False)
    qualification = db.Column(db.String(120), nullable=False)
    consultation_fee = db.Column(db.Float, default=50.0, nullable=False)
    room_number = db.Column(db.String(20), nullable=True)
    available_days = db.Column(db.String(100), default='Monday,Tuesday,Wednesday,Thursday,Friday')
    start_time = db.Column(db.String(10), default='09:00')
    end_time = db.Column(db.String(10), default='17:00')

    # Relationships
    appointments = db.relationship('Appointment', backref='doctor', lazy='dynamic')
    medical_records = db.relationship('MedicalRecord', backref='doctor', lazy='dynamic')
    prescriptions = db.relationship('Prescription', backref='doctor', lazy='dynamic')
    lab_reports_requested = db.relationship('LaboratoryReport', backref='doctor', lazy='dynamic')

    @property
    def full_name(self):
        return self.user.full_name if self.user else "Dr. Unknown"

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'name': self.full_name,
            'department': self.department.name if self.department else 'General',
            'specialization': self.specialization,
            'qualification': self.qualification,
            'consultation_fee': self.consultation_fee,
            'room_number': self.room_number,
            'available_days': self.available_days,
            'start_time': self.start_time,
            'end_time': self.end_time
        }

    def __repr__(self):
        return f'<Doctor {self.full_name} ({self.specialization})>'


class Patient(db.Model):
    """Patient registration model (FR-PAT-001)."""
    __tablename__ = 'patients'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True, unique=True)
    patient_id_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    first_name = db.Column(db.String(60), nullable=False)
    last_name = db.Column(db.String(60), nullable=False)
    date_of_birth = db.Column(db.Date, nullable=False)
    gender = db.Column(db.String(20), nullable=False)
    blood_group = db.Column(db.String(10), nullable=True)
    phone = db.Column(db.String(30), nullable=False)
    email = db.Column(db.String(120), nullable=True)
    address = db.Column(db.Text, nullable=False)
    emergency_contact_name = db.Column(db.String(120), nullable=False)
    emergency_contact_phone = db.Column(db.String(30), nullable=False)
    medical_history = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, default=True, nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    appointments = db.relationship('Appointment', backref='patient', lazy='dynamic', cascade='all, delete-orphan')
    medical_records = db.relationship('MedicalRecord', backref='patient', lazy='dynamic', cascade='all, delete-orphan')
    prescriptions = db.relationship('Prescription', backref='patient', lazy='dynamic', cascade='all, delete-orphan')
    lab_reports = db.relationship('LaboratoryReport', backref='patient', lazy='dynamic', cascade='all, delete-orphan')
    invoices = db.relationship('Invoice', backref='patient', lazy='dynamic', cascade='all, delete-orphan')

    @property
    def full_name(self):
        return f"{self.first_name} {self.last_name}"

    @property
    def age(self):
        if not self.date_of_birth:
            return 0
        today = date.today()
        return today.year - self.date_of_birth.year - ((today.month, today.day) < (self.date_of_birth.month, self.date_of_birth.day))

    def to_dict(self):
        return {
            'id': self.id,
            'patient_id_number': self.patient_id_number,
            'full_name': self.full_name,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'date_of_birth': self.date_of_birth.strftime('%Y-%m-%d') if self.date_of_birth else '',
            'age': self.age,
            'gender': self.gender,
            'blood_group': self.blood_group,
            'phone': self.phone,
            'email': self.email,
            'address': self.address,
            'emergency_contact_name': self.emergency_contact_name,
            'emergency_contact_phone': self.emergency_contact_phone,
            'medical_history': self.medical_history,
            'is_active': self.is_active
        }

    def __repr__(self):
        return f'<Patient {self.patient_id_number} - {self.full_name}>'


class Appointment(db.Model):
    """Appointment model with conflict prevention (FR-APT-001, FR-APT-002)."""
    __tablename__ = 'appointments'

    STATUS_SCHEDULED = 'Scheduled'
    STATUS_COMPLETED = 'Completed'
    STATUS_CANCELLED = 'Cancelled'

    id = db.Column(db.Integer, primary_key=True)
    appointment_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id', ondelete='CASCADE'), nullable=False)
    department_id = db.Column(db.Integer, db.ForeignKey('departments.id', ondelete='SET NULL'), nullable=True)
    appointment_date = db.Column(db.Date, nullable=False, index=True)
    time_slot = db.Column(db.String(20), nullable=False)  # e.g., '09:00', '09:30', '10:00'
    status = db.Column(db.String(30), default=STATUS_SCHEDULED, nullable=False)
    reason = db.Column(db.String(255), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    medical_record = db.relationship('MedicalRecord', backref='appointment', uselist=False)
    invoice = db.relationship('Invoice', backref='appointment', uselist=False)
    lab_reports = db.relationship('LaboratoryReport', backref='appointment', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'appointment_number': self.appointment_number,
            'patient_name': self.patient.full_name if self.patient else 'Unknown',
            'doctor_name': self.doctor.full_name if self.doctor else 'Unknown',
            'department_name': self.department.name if self.department else 'General',
            'appointment_date': self.appointment_date.strftime('%Y-%m-%d'),
            'time_slot': self.time_slot,
            'status': self.status,
            'reason': self.reason
        }

    def __repr__(self):
        return f'<Appointment {self.appointment_number} on {self.appointment_date} @ {self.time_slot}>'


class MedicalRecord(db.Model):
    """Medical record created during doctor consultation."""
    __tablename__ = 'medical_records'

    id = db.Column(db.Integer, primary_key=True)
    record_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id', ondelete='CASCADE'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id', ondelete='SET NULL'), nullable=True, unique=True)
    visit_date = db.Column(db.Date, default=date.today, nullable=False)
    symptoms = db.Column(db.Text, nullable=False)
    diagnosis = db.Column(db.Text, nullable=False)
    treatment_plan = db.Column(db.Text, nullable=True)
    blood_pressure = db.Column(db.String(20), nullable=True)
    pulse_rate = db.Column(db.String(20), nullable=True)
    temperature = db.Column(db.String(20), nullable=True)
    weight = db.Column(db.String(20), nullable=True)
    notes = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    prescriptions = db.relationship('Prescription', backref='medical_record', lazy='dynamic', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'record_number': self.record_number,
            'patient_id': self.patient_id,
            'patient_name': self.patient.full_name if self.patient else 'Unknown',
            'doctor_name': self.doctor.full_name if self.doctor else 'Unknown',
            'visit_date': self.visit_date.strftime('%Y-%m-%d'),
            'symptoms': self.symptoms,
            'diagnosis': self.diagnosis,
            'treatment_plan': self.treatment_plan,
            'vitals': {
                'bp': self.blood_pressure,
                'pulse': self.pulse_rate,
                'temp': self.temperature,
                'weight': self.weight
            }
        }

    def __repr__(self):
        return f'<MedicalRecord {self.record_number} Patient #{self.patient_id}>'


class Prescription(db.Model):
    """Prescription model."""
    __tablename__ = 'prescriptions'

    id = db.Column(db.Integer, primary_key=True)
    prescription_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    medical_record_id = db.Column(db.Integer, db.ForeignKey('medical_records.id', ondelete='CASCADE'), nullable=False)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id', ondelete='CASCADE'), nullable=False)
    date_issued = db.Column(db.Date, default=date.today, nullable=False)
    notes = db.Column(db.Text, nullable=True)
    status = db.Column(db.String(20), default='Active', nullable=False)  # Active, Filled, Cancelled
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    items = db.relationship('PrescriptionItem', backref='prescription', lazy='dynamic', cascade='all, delete-orphan')

    def __repr__(self):
        return f'<Prescription {self.prescription_number}>'


class PrescriptionItem(db.Model):
    """Individual drug item on a prescription."""
    __tablename__ = 'prescription_items'

    id = db.Column(db.Integer, primary_key=True)
    prescription_id = db.Column(db.Integer, db.ForeignKey('prescriptions.id', ondelete='CASCADE'), nullable=False)
    medicine_name = db.Column(db.String(120), nullable=False)
    dosage = db.Column(db.String(60), nullable=False)        # e.g., '500mg'
    frequency = db.Column(db.String(60), nullable=False)     # e.g., 'Twice daily'
    duration = db.Column(db.String(60), nullable=False)      # e.g., '7 days'
    instructions = db.Column(db.String(255), nullable=True)  # e.g., 'Take after food'

    def to_dict(self):
        return {
            'id': self.id,
            'medicine_name': self.medicine_name,
            'dosage': self.dosage,
            'frequency': self.frequency,
            'duration': self.duration,
            'instructions': self.instructions
        }

    def __repr__(self):
        return f'<PrescriptionItem {self.medicine_name} {self.dosage}>'


class LaboratoryTest(db.Model):
    """Catalog of available diagnostic laboratory tests."""
    __tablename__ = 'laboratory_tests'

    id = db.Column(db.Integer, primary_key=True)
    test_code = db.Column(db.String(30), unique=True, nullable=False)
    test_name = db.Column(db.String(120), nullable=False)
    department = db.Column(db.String(80), default='Pathology', nullable=False)
    normal_range = db.Column(db.String(120), nullable=True)
    unit = db.Column(db.String(30), nullable=True)
    cost = db.Column(db.Float, default=30.0, nullable=False)
    description = db.Column(db.Text, nullable=True)

    # Relationships
    reports = db.relationship('LaboratoryReport', backref='test', lazy='dynamic')

    def to_dict(self):
        return {
            'id': self.id,
            'test_code': self.test_code,
            'test_name': self.test_name,
            'department': self.department,
            'normal_range': self.normal_range,
            'unit': self.unit,
            'cost': self.cost,
            'description': self.description
        }

    def __repr__(self):
        return f'<LaboratoryTest {self.test_name}>'


class LaboratoryReport(db.Model):
    """Patient laboratory test order and results."""
    __tablename__ = 'laboratory_reports'

    STATUS_PENDING = 'Pending'
    STATUS_SAMPLE_COLLECTED = 'Sample Collected'
    STATUS_IN_PROGRESS = 'In-Progress'
    STATUS_COMPLETED = 'Completed'

    id = db.Column(db.Integer, primary_key=True)
    report_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    doctor_id = db.Column(db.Integer, db.ForeignKey('doctors.id', ondelete='CASCADE'), nullable=False)
    test_id = db.Column(db.Integer, db.ForeignKey('laboratory_tests.id', ondelete='RESTRICT'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id', ondelete='SET NULL'), nullable=True)
    requested_date = db.Column(db.Date, default=date.today, nullable=False)
    status = db.Column(db.String(30), default=STATUS_PENDING, nullable=False)
    test_result = db.Column(db.Text, nullable=True)
    reference_range = db.Column(db.String(100), nullable=True)
    comments = db.Column(db.Text, nullable=True)
    performed_by = db.Column(db.String(100), nullable=True)
    report_date = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'report_number': self.report_number,
            'patient_name': self.patient.full_name if self.patient else 'Unknown',
            'test_name': self.test.test_name if self.test else 'Unknown',
            'doctor_name': self.doctor.full_name if self.doctor else 'Unknown',
            'status': self.status,
            'test_result': self.test_result,
            'reference_range': self.reference_range,
            'performed_by': self.performed_by,
            'report_date': self.report_date.strftime('%Y-%m-%d %H:%M') if self.report_date else None
        }

    def __repr__(self):
        return f'<LaboratoryReport {self.report_number} ({self.status})>'


class Invoice(db.Model):
    """Consolidated billing invoice for consultations, lab tests, and medications."""
    __tablename__ = 'invoices'

    STATUS_UNPAID = 'Unpaid'
    STATUS_PARTIAL = 'Partially Paid'
    STATUS_PAID = 'Paid'
    STATUS_CANCELLED = 'Cancelled'

    id = db.Column(db.Integer, primary_key=True)
    invoice_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    patient_id = db.Column(db.Integer, db.ForeignKey('patients.id', ondelete='CASCADE'), nullable=False)
    appointment_id = db.Column(db.Integer, db.ForeignKey('appointments.id', ondelete='SET NULL'), nullable=True, unique=True)
    subtotal = db.Column(db.Float, default=0.0, nullable=False)
    discount = db.Column(db.Float, default=0.0, nullable=False)
    tax = db.Column(db.Float, default=0.0, nullable=False)
    total_amount = db.Column(db.Float, default=0.0, nullable=False)
    paid_amount = db.Column(db.Float, default=0.0, nullable=False)
    balance_due = db.Column(db.Float, default=0.0, nullable=False)
    status = db.Column(db.String(30), default=STATUS_UNPAID, nullable=False)
    description = db.Column(db.Text, nullable=True)
    due_date = db.Column(db.Date, nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationships
    payments = db.relationship('Payment', backref='invoice', lazy='dynamic', cascade='all, delete-orphan')

    def recalculate(self):
        """Update balance and payment status based on payments."""
        total_paid = sum(p.amount_paid for p in self.payments)
        self.paid_amount = round(total_paid, 2)
        self.balance_due = round(max(0.0, self.total_amount - self.paid_amount), 2)
        if self.paid_amount >= self.total_amount and self.total_amount > 0:
            self.status = self.STATUS_PAID
        elif self.paid_amount > 0:
            self.status = self.STATUS_PARTIAL
        else:
            self.status = self.STATUS_UNPAID

    def to_dict(self):
        return {
            'id': self.id,
            'invoice_number': self.invoice_number,
            'patient_name': self.patient.full_name if self.patient else 'Unknown',
            'total_amount': self.total_amount,
            'paid_amount': self.paid_amount,
            'balance_due': self.balance_due,
            'status': self.status,
            'created_at': self.created_at.strftime('%Y-%m-%d')
        }

    def __repr__(self):
        return f'<Invoice {self.invoice_number} [{self.status}]>'


class Payment(db.Model):
    """Payment transaction model."""
    __tablename__ = 'payments'

    id = db.Column(db.Integer, primary_key=True)
    payment_number = db.Column(db.String(30), unique=True, nullable=False, index=True)
    invoice_id = db.Column(db.Integer, db.ForeignKey('invoices.id', ondelete='CASCADE'), nullable=False)
    amount_paid = db.Column(db.Float, nullable=False)
    payment_method = db.Column(db.String(50), default='Cash', nullable=False)  # Cash, Credit Card, Insurance, etc.
    transaction_reference = db.Column(db.String(100), nullable=True)
    payment_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    received_by = db.Column(db.String(100), nullable=False)
    notes = db.Column(db.Text, nullable=True)

    def to_dict(self):
        return {
            'id': self.id,
            'payment_number': self.payment_number,
            'amount_paid': self.amount_paid,
            'payment_method': self.payment_method,
            'payment_date': self.payment_date.strftime('%Y-%m-%d %H:%M:%S'),
            'received_by': self.received_by
        }

    def __repr__(self):
        return f'<Payment {self.payment_number} - ${self.amount_paid}>'


class Notification(db.Model):
    """System notification model."""
    __tablename__ = 'notifications'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), nullable=False)
    title = db.Column(db.String(120), nullable=False)
    message = db.Column(db.Text, nullable=False)
    notification_type = db.Column(db.String(50), default='General', nullable=False)  # Appointment, Lab, Billing, General
    is_read = db.Column(db.Boolean, default=False, nullable=False)
    link = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'message': self.message,
            'notification_type': self.notification_type,
            'is_read': self.is_read,
            'link': self.link,
            'created_at': self.created_at.strftime('%Y-%m-%d %H:%M')
        }

    def __repr__(self):
        return f'<Notification {self.title}>'


class AuditLog(db.Model):
    """Audit logging for tracking sensitive actions and complying with security requirements (SRS Section 12)."""
    __tablename__ = 'audit_logs'

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id', ondelete='SET NULL'), nullable=True)
    username = db.Column(db.String(80), nullable=True)
    role = db.Column(db.String(50), nullable=True)
    action = db.Column(db.String(100), nullable=False)  # e.g., 'LOGIN', 'CREATE_PATIENT', 'BOOK_APPOINTMENT', 'UPDATE_LAB'
    entity = db.Column(db.String(80), nullable=True)    # e.g., 'Patient', 'MedicalRecord', 'Invoice'
    entity_id = db.Column(db.String(80), nullable=True)
    details = db.Column(db.Text, nullable=True)
    ip_address = db.Column(db.String(60), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, nullable=False, index=True)

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'role': self.role,
            'action': self.action,
            'entity': self.entity,
            'entity_id': self.entity_id,
            'details': self.details,
            'ip_address': self.ip_address,
            'timestamp': self.timestamp.strftime('%Y-%m-%d %H:%M:%S')
        }

    def __repr__(self):
        return f'<AuditLog {self.action} by {self.username}>'
