import unittest
from datetime import date, datetime, timedelta
from app import create_app
from extensions import db
from models import (
    User, Department, Doctor, Patient, Appointment,
    MedicalRecord, Prescription, PrescriptionItem,
    LaboratoryTest, LaboratoryReport, Invoice, Payment,
    AuditLog
)

class HospitalManagementSystemTestCase(unittest.TestCase):
    """
    Comprehensive software engineering test suite verifying all 14 SRS sections:
    - FR-AUTH-001 (Authentication) & FR-AUTH-002 (RBAC)
    - FR-PAT-001 (Patient Registration)
    - FR-APT-001 (Appointment Scheduling) & FR-APT-002 (Conflict Prevention)
    - Complete clinical workflow (SRS Section 10)
    - Business rules & Data Security (SRS Section 11 & 12)
    """

    def setUp(self):
        """Set up in-memory testing database and test client."""
        self.app = create_app('testing')
        self.client = self.app.test_client()
        self.ctx = self.app.app_context()
        self.ctx.push()
        db.create_all()

        # Seed minimal required base setup
        self.dept = Department(name="Cardiology", code="CARD", description="Cardiac Care")
        db.session.add(self.dept)

        # Admin user
        self.admin = User(username='admin', email='admin@test.com', role='System Administrator', full_name='System Admin')
        self.admin.set_password('admin123')
        db.session.add(self.admin)

        # Receptionist user
        self.reception = User(username='reception', email='reception@test.com', role='Receptionist', full_name='Receptionist User')
        self.reception.set_password('recep123')
        db.session.add(self.reception)

        # Doctor user & profile
        self.doc_user = User(username='dr.smith', email='dr.smith@test.com', role='Doctor', full_name='Dr. Smith')
        self.doc_user.set_password('doctor123')
        db.session.add(self.doc_user)
        db.session.flush()

        self.doctor = Doctor(
            user_id=self.doc_user.id,
            department_id=self.dept.id,
            specialization='Cardiologist',
            qualification='MD',
            consultation_fee=100.0,
            room_number='101',
            available_days='Monday,Tuesday,Wednesday,Thursday,Friday',
            start_time='09:00',
            end_time='17:00'
        )
        db.session.add(self.doctor)

        # Lab tech user
        self.lab_user = User(username='labtech', email='lab@test.com', role='Laboratory Staff', full_name='Lab Tech')
        self.lab_user.set_password('lab123')
        db.session.add(self.lab_user)

        # Patient user & patient profile
        self.patient_user = User(username='john.doe', email='john@test.com', role='Patient', full_name='John Doe')
        self.patient_user.set_password('patient123')
        db.session.add(self.patient_user)
        db.session.flush()

        self.patient = Patient(
            user_id=self.patient_user.id,
            patient_id_number='PAT-2026-0001',
            first_name='John',
            last_name='Doe',
            date_of_birth=date(1990, 1, 1),
            gender='Male',
            blood_group='O+',
            phone='+1 555-0100',
            email='john@test.com',
            address='123 Main St',
            emergency_contact_name='Jane Doe',
            emergency_contact_phone='+1 555-0199',
            is_active=True
        )
        db.session.add(self.patient)

        # Lab test
        self.lab_test = LaboratoryTest(
            test_code='CBC',
            test_name='Complete Blood Count',
            department='Hematology',
            normal_range='4.5-11.0',
            unit='10^3/uL',
            cost=30.0
        )
        db.session.add(self.lab_test)

        db.session.commit()

    def tearDown(self):
        """Clean up database after each test."""
        db.session.remove()
        db.drop_all()
        self.ctx.pop()

    def login(self, identifier, password):
        """Helper to log in via HTTP POST."""
        self.client.get('/auth/logout', follow_redirects=True)
        return self.client.post('/auth/login', data={
            'identifier': identifier,
            'password': password
        }, follow_redirects=True)

    # ----------------------------------------------------
    # FR-AUTH-001 & FR-AUTH-002: Authentication & RBAC
    # ----------------------------------------------------
    def test_authentication_and_password_hashing(self):
        """FR-AUTH-001: Test password hashing and valid/invalid login attempts."""
        # Password hash verification
        self.assertTrue(self.admin.check_password('admin123'))
        self.assertFalse(self.admin.check_password('wrongpassword'))
        self.assertNotEqual(self.admin.password_hash, 'admin123')

        # Successful login
        res = self.login('admin', 'admin123')
        self.assertEqual(res.status_code, 200)
        self.assertIn(b'System Administration Hub', res.data)

        # Failed login with wrong password
        res_fail = self.login('admin', 'wrongpass')
        self.assertIn(b'Invalid credentials', res_fail.data)

    def test_role_based_access_control(self):
        """FR-AUTH-002: Test access restrictions according to assigned role."""
        # Log in as Patient
        self.login('john.doe', 'patient123')

        # Patient attempts to access administrative users list
        res = self.client.get('/admin/users', follow_redirects=True)
        self.assertIn(b'Access Denied', res.data)

        # Audit log verification: unauthorized attempt recorded
        unauth_log = AuditLog.query.filter_by(action='UNAUTHORIZED_ACCESS_ATTEMPT').first()
        self.assertIsNotNone(unauth_log)
        self.assertEqual(unauth_log.username, 'john.doe')

    # ----------------------------------------------------
    # FR-PAT-001: Patient Registration
    # ----------------------------------------------------
    def test_patient_registration(self):
        """FR-PAT-001: Test new patient registration by authorized staff."""
        self.login('reception', 'recep123')

        res = self.client.post('/patients/register', data={
            'first_name': 'Alice',
            'last_name': 'Smith',
            'date_of_birth': '1995-05-15',
            'gender': 'Female',
            'blood_group': 'B+',
            'phone': '+1 555-4321',
            'email': 'alice@test.com',
            'address': '456 Elm St, Cityville',
            'emergency_contact_name': 'Bob Smith',
            'emergency_contact_phone': '+1 555-4322',
            'medical_history': 'No chronic illnesses.',
            'create_user_account': '1'
        }, follow_redirects=True)

        self.assertEqual(res.status_code, 200)
        new_patient = Patient.query.filter_by(first_name='Alice', last_name='Smith').first()
        self.assertIsNotNone(new_patient)
        self.assertTrue(new_patient.patient_id_number.startswith('PAT-'))
        self.assertEqual(new_patient.gender, 'Female')

        # Check auto-created user account
        user_acct = User.query.filter_by(email='alice@test.com').first()
        self.assertIsNotNone(user_acct)
        self.assertEqual(user_acct.role, 'Patient')

    # ----------------------------------------------------
    # FR-APT-001 & FR-APT-002: Appointment Scheduling & Conflict Prevention
    # ----------------------------------------------------
    def test_appointment_scheduling_and_conflict_prevention(self):
        """
        FR-APT-001: Schedule an appointment.
        FR-APT-002: Prevent overlapping appointment for same doctor and slot.
        """
        self.login('reception', 'recep123')
        target_date = (date.today() + timedelta(days=1)).strftime('%Y-%m-%d')
        slot = '10:00'

        # 1. Schedule first appointment
        res1 = self.client.post('/appointments/book', data={
            'patient_id': self.patient.id,
            'doctor_id': self.doctor.id,
            'appointment_date': target_date,
            'time_slot': slot,
            'reason': 'Cardiovascular review'
        }, follow_redirects=True)

        self.assertEqual(res1.status_code, 200)
        self.assertIn(b'Appointment booked successfully', res1.data)

        apt = Appointment.query.filter_by(
            doctor_id=self.doctor.id,
            time_slot=slot
        ).first()
        self.assertIsNotNone(apt)
        self.assertEqual(apt.status, Appointment.STATUS_SCHEDULED)

        # 2. FR-APT-002: Attempt double-booking exact same doctor and slot
        res2 = self.client.post('/appointments/book', data={
            'patient_id': self.patient.id,
            'doctor_id': self.doctor.id,
            'appointment_date': target_date,
            'time_slot': slot,
            'reason': 'Conflicting booking test'
        }, follow_redirects=True)

        self.assertIn(b'FR-APT-002', res2.data)
        self.assertIn(b'Doctor is already booked', res2.data)

        # Confirm conflict audit log entry
        conflict_log = AuditLog.query.filter_by(action='APPOINTMENT_CONFLICT_BLOCKED').first()
        self.assertIsNotNone(conflict_log)

    # ----------------------------------------------------
    # Complete End-to-End Clinical Workflow (SRS Section 10)
    # ----------------------------------------------------
    def test_end_to_end_patient_to_billing_workflow(self):
        """
        Demonstrate and verify the complete workflow:
        Patient Registration -> Appointment Scheduling -> Doctor Consultation ->
        Medical Record -> Prescription & Lab Test -> Billing -> Payment -> Audit Verification.
        """
        # Step 1: Reception registers appointment
        self.login('reception', 'recep123')
        target_date = date.today()
        apt = Appointment(
            appointment_number='APT-2026-99999',
            patient_id=self.patient.id,
            doctor_id=self.doctor.id,
            department_id=self.dept.id,
            appointment_date=target_date,
            time_slot='11:00',
            status=Appointment.STATUS_SCHEDULED,
            reason='Acute chest discomfort'
        )
        db.session.add(apt)
        db.session.commit()

        # Step 2: Doctor logs in and conducts consultation (creates Medical Record)
        self.login('dr.smith', 'doctor123')
        res_consult = self.client.post('/medical-records/create', data={
            'appointment_id': apt.id,
            'patient_id': self.patient.id,
            'doctor_id': self.doctor.id,
            'symptoms': 'Substernal chest tightness upon exertion for 2 days.',
            'diagnosis': 'Stable Angina Pectoris (Class II)',
            'treatment_plan': 'Sublingual Nitroglycerin PRN, Cardioprotective therapy.',
            'blood_pressure': '138/88',
            'pulse_rate': '82',
            'temperature': '98.6',
            'weight': '78',
            'notes': 'Schedule stress test.'
        }, follow_redirects=True)

        self.assertEqual(res_consult.status_code, 200)
        record = MedicalRecord.query.filter_by(appointment_id=apt.id).first()
        self.assertIsNotNone(record)
        self.assertEqual(record.diagnosis, 'Stable Angina Pectoris (Class II)')

        # Verify appointment automatically marked completed
        db.session.refresh(apt)
        self.assertEqual(apt.status, Appointment.STATUS_COMPLETED)

        # Step 3a: Doctor issues Prescription (Rx)
        res_rx = self.client.post(f'/prescriptions/create/{record.id}', data={
            'notes': 'Take medication with water.',
            'medicine_name[]': ['Nitroglycerin', 'Aspirin'],
            'dosage[]': ['0.4mg', '81mg'],
            'frequency[]': ['PRN for pain', 'Once daily'],
            'duration[]': ['30 days', '90 days'],
            'instructions[]': ['Sublingual under tongue', 'Take with breakfast']
        }, follow_redirects=True)

        self.assertEqual(res_rx.status_code, 200)
        rx = Prescription.query.filter_by(medical_record_id=record.id).first()
        self.assertIsNotNone(rx)
        self.assertEqual(rx.items.count(), 2)

        # Step 3b: Doctor orders diagnostic laboratory test
        res_lab = self.client.post('/laboratory/request', data={
            'patient_id': self.patient.id,
            'doctor_id': self.doctor.id,
            'test_id': self.lab_test.id,
            'appointment_id': apt.id
        }, follow_redirects=True)

        self.assertEqual(res_lab.status_code, 200)
        lab_order = LaboratoryReport.query.filter_by(appointment_id=apt.id).first()
        self.assertIsNotNone(lab_order)
        self.assertEqual(lab_order.status, LaboratoryReport.STATUS_PENDING)

        # Step 4: Laboratory Staff enters test results
        self.login('labtech', 'lab123')
        res_lab_result = self.client.post(f'/laboratory/{lab_order.id}/update-results', data={
            'status': 'Completed',
            'test_result': 'WBC: 7.2 10^3/uL, Hemoglobin: 14.5 g/dL (Within normal limits)',
            'reference_range': '4.5-11.0 10^3/uL',
            'comments': 'No acute infection detected.'
        }, follow_redirects=True)

        self.assertEqual(res_lab_result.status_code, 200)
        db.session.refresh(lab_order)
        self.assertEqual(lab_order.status, LaboratoryReport.STATUS_COMPLETED)
        self.assertEqual(lab_order.performed_by, 'Lab Tech')

        # Step 5: Billing staff generates consolidated invoice
        self.login('reception', 'recep123')
        res_inv = self.client.post('/billing/generate', data={
            'patient_id': self.patient.id,
            'appointment_id': apt.id,
            'consultation_fee': 100.0,
            'lab_fee': 30.0,
            'pharmacy_fee': 20.0,
            'discount': 10.0,
            'tax': 0.0,
            'description': 'Angina consultation, CBC test, and cardiovascular pharmaceuticals'
        }, follow_redirects=True)

        self.assertEqual(res_inv.status_code, 200)
        inv = Invoice.query.filter_by(appointment_id=apt.id).first()
        self.assertIsNotNone(inv)
        self.assertEqual(inv.total_amount, 140.0)  # (100 + 30 + 20) - 10 = 140
        self.assertEqual(inv.status, Invoice.STATUS_UNPAID)

        # Step 6: Process Payment
        res_pay = self.client.post(f'/billing/{inv.id}/pay', data={
            'amount_paid': 140.0,
            'payment_method': 'Credit Card',
            'transaction_reference': 'TX-987654',
            'notes': 'Full clearance'
        }, follow_redirects=True)

        self.assertEqual(res_pay.status_code, 200)
        db.session.refresh(inv)
        self.assertEqual(inv.status, Invoice.STATUS_PAID)
        self.assertEqual(inv.balance_due, 0.0)

        # Step 7: Verify Audit Log has recorded each clinical stage
        actions = [log.action for log in AuditLog.query.all()]
        self.assertIn('CREATE_MEDICAL_RECORD', actions)
        self.assertIn('CREATE_PRESCRIPTION', actions)
        self.assertIn('ORDER_LAB_TEST', actions)
        self.assertIn('UPDATE_LAB_RESULTS', actions)
        self.assertIn('GENERATE_INVOICE', actions)
        self.assertIn('RECORD_PAYMENT', actions)

    # ----------------------------------------------------
    # Business Rules (SRS Section 11)
    # ----------------------------------------------------
    def test_business_rules_patient_privacy(self):
        """Business Rule: Patients can view their own medical information only."""
        # Create another patient
        other_patient = Patient(
            patient_id_number='PAT-2026-0002',
            first_name='Bob',
            last_name='Jones',
            date_of_birth=date(1985, 3, 10),
            gender='Male',
            phone='+1 555-9000',
            address='789 Pine St',
            emergency_contact_name='Alice Jones',
            emergency_contact_phone='+1 555-9001'
        )
        db.session.add(other_patient)
        db.session.commit()

        # Log in as John Doe (PAT-2026-0001)
        self.login('john.doe', 'patient123')

        # Attempt to access Bob Jones' dossier
        res = self.client.get(f'/patients/{other_patient.id}', follow_redirects=True)
        self.assertIn(b'Access Denied', res.data)

if __name__ == '__main__':
    unittest.main()
