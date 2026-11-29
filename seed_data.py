import os
from datetime import datetime, date, timedelta
from app import create_app
from extensions import db
from models import (
    User, Department, Doctor, Patient, Appointment,
    MedicalRecord, Prescription, PrescriptionItem,
    LaboratoryTest, LaboratoryReport, Invoice, Payment,
    Notification, AuditLog
)

def seed_database():
    app = create_app('development')
    with app.app_context():
        print("Initializing Hospital Management System Database...")
        db.drop_all()
        db.create_all()

        # ----------------------------------------------------
        # 1. Hospital Departments
        # ----------------------------------------------------
        print("Seeding clinical departments...")
        depts_data = [
            ("General Medicine", "GEN", "Primary health evaluation, preventative medicine, and acute care."),
            ("Cardiology", "CARD", "Diagnosis and treatment of coronary diseases, hypertension, and arrhythmias."),
            ("Pediatrics", "PEDI", "Medical care for infants, children, and adolescents."),
            ("Orthopedics", "ORTH", "Musculoskeletal trauma, spine diseases, sports injuries, and degenerative diseases."),
            ("Neurology", "NEUR", "Disorders of the nervous system, brain, and spinal cord."),
            ("Dermatology", "DERM", "Skin diseases, allergies, and dermatological conditions.")
        ]
        departments = {}
        for name, code, desc in depts_data:
            dept = Department(name=name, code=code, description=desc)
            db.session.add(dept)
            departments[name] = dept
        db.session.commit()

        # ----------------------------------------------------
        # 2. Diagnostic Laboratory Tests Catalog
        # ----------------------------------------------------
        print("Seeding diagnostic tests catalog...")
        tests_data = [
            ("CBC", "Complete Blood Count", "Hematology", "WBC: 4.5-11.0, RBC: 4.3-5.9, Hb: 13.5-17.5", "10^3/uL", 25.0, "Evaluates overall health and detects an array of disorders like anemia and infection."),
            ("LIPID", "Comprehensive Lipid Profile", "Biochemistry", "Chol: <200, HDL: >40, LDL: <100, Trig: <150", "mg/dL", 45.0, "Measures circulating lipids and cholesterol to determine cardiovascular risk."),
            ("FBS", "Fasting Blood Glucose", "Biochemistry", "70 - 99", "mg/dL", 20.0, "Determines baseline blood sugar level after overnight fasting."),
            ("LFT", "Liver Function Panel", "Biochemistry", "ALT: 7-56, AST: 10-40, Bilirubin: 0.1-1.2", "U/L", 50.0, "Assesses hepatic inflammation, cellular injury, and metabolic capacity."),
            ("UA", "Routine Urinalysis", "Clinical Microscopy", "Clear, Yellow, pH: 5.0-8.0, Spec. Gravity: 1.005-1.030", "-", 15.0, "Screens for urinary tract infections, kidney disorders, and metabolic diseases."),
            ("CXR", "Chest X-Ray (PA View)", "Radiology", "Normal cardiac silhouette, clear lung fields", "-", 65.0, "Plain film imaging of thorax, lungs, mediastinum, and cardiac contour.")
        ]
        lab_tests = {}
        for code, name, dept, norm, unit, cost, desc in tests_data:
            t = LaboratoryTest(
                test_code=code, test_name=name, department=dept,
                normal_range=norm, unit=unit, cost=cost, description=desc
            )
            db.session.add(t)
            lab_tests[code] = t
        db.session.commit()

        # ----------------------------------------------------
        # 3. User Accounts for all 6 SRS Roles
        # ----------------------------------------------------
        print("Seeding user accounts across all 6 roles...")
        
        # 1. System Administrator
        admin_user = User(
            username='admin',
            email='admin@hospital.com',
            role='System Administrator',
            full_name='Arthur Pendelton (Admin)',
            phone='+1 (555) 100-0001',
            is_active=True
        )
        admin_user.set_password('admin123')
        db.session.add(admin_user)

        # 2. Receptionist
        reception_user = User(
            username='reception',
            email='reception@hospital.com',
            role='Receptionist',
            full_name='Clara Barton',
            phone='+1 (555) 100-0002',
            is_active=True
        )
        reception_user.set_password('recep123')
        db.session.add(reception_user)

        # 3. Laboratory Staff
        lab_user = User(
            username='labtech',
            email='lab@hospital.com',
            role='Laboratory Staff',
            full_name='Marie Curie (Technologist)',
            phone='+1 (555) 100-0003',
            is_active=True
        )
        lab_user.set_password('lab123')
        db.session.add(lab_user)

        # 4. Hospital Management
        mgmt_user = User(
            username='director',
            email='management@hospital.com',
            role='Hospital Management',
            full_name='Dr. Gregory House (Director)',
            phone='+1 (555) 100-0004',
            is_active=True
        )
        mgmt_user.set_password('mgmt123')
        db.session.add(mgmt_user)

        # 5. Patient Account
        patient_user = User(
            username='john.doe',
            email='john.doe@patient.com',
            role='Patient',
            full_name='Johnathan Doe',
            phone='+1 (555) 234-5678',
            is_active=True
        )
        patient_user.set_password('patient123')
        db.session.add(patient_user)

        # 6. Doctors
        doc1_user = User(
            username='dr.smith',
            email='dr.smith@hospital.com',
            role='Doctor',
            full_name='Dr. Robert Smith',
            phone='+1 (555) 200-0001',
            is_active=True
        )
        doc1_user.set_password('doctor123')
        db.session.add(doc1_user)

        doc2_user = User(
            username='dr.dania',
            email='dr.dania@hospital.com',
            role='Doctor',
            full_name='Dr. Dania Al-Mansoor',
            phone='+1 (555) 200-0002',
            is_active=True
        )
        doc2_user.set_password('doctor123')
        db.session.add(doc2_user)

        doc3_user = User(
            username='dr.chen',
            email='dr.chen@hospital.com',
            role='Doctor',
            full_name='Dr. Michael Chen',
            phone='+1 (555) 200-0003',
            is_active=True
        )
        doc3_user.set_password('doctor123')
        db.session.add(doc3_user)

        db.session.commit()

        # ----------------------------------------------------
        # 4. Doctor Profiles
        # ----------------------------------------------------
        print("Seeding doctor profiles & clinical hours...")
        doctor1 = Doctor(
            user_id=doc1_user.id,
            department_id=departments["Cardiology"].id,
            specialization="Interventional Cardiology",
            qualification="MD, FACC, FSCAI",
            consultation_fee=85.0,
            room_number="Suite 201",
            available_days="Monday,Tuesday,Wednesday,Thursday,Friday",
            start_time="09:00",
            end_time="17:00"
        )
        doctor2 = Doctor(
            user_id=doc2_user.id,
            department_id=departments["Pediatrics"].id,
            specialization="Pediatric Pulmonology",
            qualification="MBBS, MD, FAAP",
            consultation_fee=75.0,
            room_number="Clinic 104",
            available_days="Monday,Tuesday,Wednesday,Thursday,Friday",
            start_time="09:00",
            end_time="16:30"
        )
        doctor3 = Doctor(
            user_id=doc3_user.id,
            department_id=departments["General Medicine"].id,
            specialization="Internal & Preventive Medicine",
            qualification="MBBS, MRCP",
            consultation_fee=60.0,
            room_number="Suite 102",
            available_days="Monday,Tuesday,Wednesday,Thursday,Friday,Saturday",
            start_time="08:30",
            end_time="16:00"
        )
        db.session.add_all([doctor1, doctor2, doctor3])
        db.session.commit()

        # ----------------------------------------------------
        # 5. Patient Demographics (FR-PAT-001)
        # ----------------------------------------------------
        print("Seeding registered patients...")
        pat1 = Patient(
            user_id=patient_user.id,
            patient_id_number="PAT-2026-1001",
            first_name="Johnathan",
            last_name="Doe",
            date_of_birth=date(1988, 6, 14),
            gender="Male",
            blood_group="O+",
            phone="+1 (555) 234-5678",
            email="john.doe@patient.com",
            address="742 Evergreen Terrace, Springfield, IL",
            emergency_contact_name="Mary Doe (Spouse)",
            emergency_contact_phone="+1 (555) 234-5679",
            medical_history="Mild intermittent asthma, seasonal allergic rhinitis. No drug allergies.",
            is_active=True
        )
        pat2 = Patient(
            patient_id_number="PAT-2026-1002",
            first_name="Sarah",
            last_name="Connor",
            date_of_birth=date(1975, 11, 28),
            gender="Female",
            blood_group="A+",
            phone="+1 (555) 456-7890",
            email="sarah.c@sky.net",
            address="45 Oak Ridge Lane, Pasadena, CA",
            emergency_contact_name="John Connor (Son)",
            emergency_contact_phone="+1 (555) 456-7899",
            medical_history="Hypertension treated with ACE-inhibitor (Lisinopril 10mg daily).",
            is_active=True
        )
        pat3 = Patient(
            patient_id_number="PAT-2026-1003",
            first_name="David",
            last_name="Miller",
            date_of_birth=date(2018, 4, 10),
            gender="Male",
            blood_group="B+",
            phone="+1 (555) 789-0123",
            email="dmiller.parents@mail.com",
            address="12 Blossom Way, Austin, TX",
            emergency_contact_name="Rebecca Miller (Mother)",
            emergency_contact_phone="+1 (555) 789-0124",
            medical_history="Childhood reactive airway disease, eczema.",
            is_active=True
        )
        db.session.add_all([pat1, pat2, pat3])
        db.session.commit()

        # ----------------------------------------------------
        # 6. Appointments & Scheduling (FR-APT-001, FR-APT-002)
        # ----------------------------------------------------
        print("Seeding appointments & clinical bookings...")
        today = date.today()

        apt1 = Appointment(
            appointment_number="APT-2026-00101",
            patient_id=pat1.id,
            doctor_id=doctor3.id,
            department_id=departments["General Medicine"].id,
            appointment_date=today,
            time_slot="09:00",
            status=Appointment.STATUS_COMPLETED,
            reason="Persistent dry cough, mild fatigue, and throat irritation for 5 days."
        )
        apt2 = Appointment(
            appointment_number="APT-2026-00102",
            patient_id=pat2.id,
            doctor_id=doctor1.id,
            department_id=departments["Cardiology"].id,
            appointment_date=today,
            time_slot="10:00",
            status=Appointment.STATUS_COMPLETED,
            reason="Routine cardiac evaluation, BP monitoring and cholesterol checkup."
        )
        apt3 = Appointment(
            appointment_number="APT-2026-00103",
            patient_id=pat3.id,
            doctor_id=doctor2.id,
            department_id=departments["Pediatrics"].id,
            appointment_date=today,
            time_slot="11:30",
            status=Appointment.STATUS_SCHEDULED,
            reason="Pediatric seasonal allergy checkup and chest auscultation."
        )
        apt4 = Appointment(
            appointment_number="APT-2026-00104",
            patient_id=pat1.id,
            doctor_id=doctor1.id,
            department_id=departments["Cardiology"].id,
            appointment_date=today + timedelta(days=2),
            time_slot="14:00",
            status=Appointment.STATUS_SCHEDULED,
            reason="Follow-up cardiovascular evaluation."
        )
        db.session.add_all([apt1, apt2, apt3, apt4])
        db.session.commit()

        # ----------------------------------------------------
        # 7. Medical Records (Doctor Consultations)
        # ----------------------------------------------------
        print("Seeding doctor consultation records...")
        rec1 = MedicalRecord(
            record_number="REC-2026-0001",
            patient_id=pat1.id,
            doctor_id=doctor3.id,
            appointment_id=apt1.id,
            visit_date=today,
            symptoms="Patient reports low-grade fever, sore throat, and productive nocturnal cough for 5 days. Mild headache.",
            diagnosis="Acute Bronchitis (Uncomplicated) & Viral Pharyngitis",
            treatment_plan="Course of oral Azithromycin, cough suppressant, warm saline gargle, hydration, and 3 days of rest.",
            blood_pressure="120/78 mmHg",
            pulse_rate="74 bpm",
            temperature="99.2 °F",
            weight="72 kg",
            notes="Lungs show bilateral rhonchi on lower bases. No consolidation or wheeze."
        )
        rec2 = MedicalRecord(
            record_number="REC-2026-0002",
            patient_id=pat2.id,
            doctor_id=doctor1.id,
            appointment_id=apt2.id,
            visit_date=today,
            symptoms="Follow-up for baseline essential hypertension. Patient reports mild occasional palpitations.",
            diagnosis="Essential Hypertension (Stage 1, Well Controlled) & Hyperlipidemia",
            treatment_plan="Maintain current ACE inhibitor dosage. Lifestyle modification, low-sodium dietary advice, follow-up in 3 months.",
            blood_pressure="132/84 mmHg",
            pulse_rate="68 bpm",
            temperature="98.6 °F",
            weight="65 kg",
            notes="S1 and S2 normal. No peripheral edema observed."
        )
        db.session.add_all([rec1, rec2])
        db.session.commit()

        # ----------------------------------------------------
        # 8. Prescriptions (Rx)
        # ----------------------------------------------------
        print("Seeding prescriptions & medication items...")
        rx1 = Prescription(
            prescription_number="RX-2026-0001",
            medical_record_id=rec1.id,
            patient_id=pat1.id,
            doctor_id=doctor3.id,
            date_issued=today,
            notes="Take antibiotics exactly as prescribed until finish. Avoid icy drinks.",
            status="Active"
        )
        db.session.add(rx1)
        db.session.flush()

        rx1_item1 = PrescriptionItem(
            prescription_id=rx1.id,
            medicine_name="Azithromycin Tablets",
            dosage="500 mg",
            frequency="Once daily",
            duration="5 days",
            instructions="Take 1 hour before or 2 hours after meals"
        )
        rx1_item2 = PrescriptionItem(
            prescription_id=rx1.id,
            medicine_name="Dextromethorphan Cough Syrup",
            dosage="10 ml",
            frequency="Every 8 hours as needed",
            duration="5 days",
            instructions="Take after meals for cough relief"
        )
        rx1_item3 = PrescriptionItem(
            prescription_id=rx1.id,
            medicine_name="Paracetamol Tablets",
            dosage="500 mg",
            frequency="Three times daily",
            duration="3 days",
            instructions="For fever and sore throat pain"
        )
        db.session.add_all([rx1_item1, rx1_item2, rx1_item3])

        rx2 = Prescription(
            prescription_number="RX-2026-0002",
            medical_record_id=rec2.id,
            patient_id=pat2.id,
            doctor_id=doctor1.id,
            date_issued=today,
            notes="Continue taking morning medication consistently with water.",
            status="Active"
        )
        db.session.add(rx2)
        db.session.flush()

        rx2_item1 = PrescriptionItem(
            prescription_id=rx2.id,
            medicine_name="Lisinopril",
            dosage="10 mg",
            frequency="Once daily (Morning)",
            duration="90 days",
            instructions="Take consistently with or without food"
        )
        rx2_item2 = PrescriptionItem(
            prescription_id=rx2.id,
            medicine_name="Atorvastatin",
            dosage="20 mg",
            frequency="Once daily (Bedtime)",
            duration="90 days",
            instructions="Take at night"
        )
        db.session.add_all([rx2_item1, rx2_item2])
        db.session.commit()

        # ----------------------------------------------------
        # 9. Diagnostic Laboratory Orders & Reports
        # ----------------------------------------------------
        print("Seeding diagnostic laboratory reports...")
        lab1 = LaboratoryReport(
            report_number="LAB-2026-0001",
            patient_id=pat1.id,
            doctor_id=doctor3.id,
            test_id=lab_tests["CBC"].id,
            appointment_id=apt1.id,
            requested_date=today,
            status=LaboratoryReport.STATUS_COMPLETED,
            test_result="WBC: 10.2 (Normal/Elevated reactive), RBC: 4.8, Hemoglobin: 14.8 g/dL, Platelets: 245,000",
            reference_range="WBC: 4.5-11.0 10^3/uL, Hb: 13.5-17.5 g/dL",
            comments="Mild neutrophilia consistent with acute bronchitis. No significant hematologic abnormality.",
            performed_by="Marie Curie (Technologist)",
            report_date=datetime.now()
        )
        lab2 = LaboratoryReport(
            report_number="LAB-2026-0002",
            patient_id=pat2.id,
            doctor_id=doctor1.id,
            test_id=lab_tests["LIPID"].id,
            appointment_id=apt2.id,
            requested_date=today,
            status=LaboratoryReport.STATUS_COMPLETED,
            test_result="Total Cholesterol: 198 mg/dL, HDL: 52 mg/dL, LDL: 118 mg/dL, Triglycerides: 140 mg/dL",
            reference_range="Total Chol <200, HDL >40, LDL <100 mg/dL",
            comments="Mildly borderline LDL; lipid levels show improvement under current statin regimen.",
            performed_by="Marie Curie (Technologist)",
            report_date=datetime.now()
        )
        lab3 = LaboratoryReport(
            report_number="LAB-2026-0003",
            patient_id=pat2.id,
            doctor_id=doctor1.id,
            test_id=lab_tests["FBS"].id,
            appointment_id=apt2.id,
            requested_date=today,
            status=LaboratoryReport.STATUS_PENDING,
            test_result=None,
            reference_range="70 - 99 mg/dL",
            comments=None,
            performed_by=None,
            report_date=None
        )
        db.session.add_all([lab1, lab2, lab3])
        db.session.commit()

        # ----------------------------------------------------
        # 10. Billing, Invoices & Payments (Consolidated)
        # ----------------------------------------------------
        print("Seeding patient invoices & payments...")
        inv1 = Invoice(
            invoice_number="INV-2026-0001",
            patient_id=pat1.id,
            appointment_id=apt1.id,
            subtotal=95.0,  # $60 consult + $25 CBC + $10 pharmacy
            discount=5.0,
            tax=0.0,
            total_amount=90.0,
            paid_amount=90.0,
            balance_due=0.0,
            status=Invoice.STATUS_PAID,
            description="Consultation ($60.00) + CBC Diagnostic ($25.00) + Pharmacy Dispensary ($10.00)",
            due_date=today + timedelta(days=14)
        )
        db.session.add(inv1)
        db.session.flush()

        pay1 = Payment(
            payment_number="PAY-2026-0001",
            invoice_id=inv1.id,
            amount_paid=90.0,
            payment_method="Credit Card",
            transaction_reference="AUTH-CC-998822",
            received_by="Clara Barton",
            notes="Paid in full at reception counter"
        )
        db.session.add(pay1)

        inv2 = Invoice(
            invoice_number="INV-2026-0002",
            patient_id=pat2.id,
            appointment_id=apt2.id,
            subtotal=150.0,  # $85 consult + $45 Lipid + $20 FBS
            discount=0.0,
            tax=0.0,
            total_amount=150.0,
            paid_amount=100.0,
            balance_due=50.0,
            status=Invoice.STATUS_PARTIAL,
            description="Specialist Cardiac Consultation ($85.00) + Lipid Profile ($45.00) + Glucose ($20.00)",
            due_date=today + timedelta(days=14)
        )
        db.session.add(inv2)
        db.session.flush()

        pay2 = Payment(
            payment_number="PAY-2026-0002",
            invoice_id=inv2.id,
            amount_paid=100.0,
            payment_method="Cash",
            transaction_reference="CASH-RCPT-4431",
            received_by="Clara Barton",
            notes="Partial cash copay received"
        )
        db.session.add(pay2)
        db.session.commit()

        # ----------------------------------------------------
        # 11. Initial Notifications
        # ----------------------------------------------------
        print("Seeding initial notifications...")
        n1 = Notification(
            user_id=patient_user.id,
            title="Appointment Confirmed",
            message="Your appointment #APT-2026-00104 with Dr. Robert Smith is confirmed for upcoming visit.",
            notification_type="Appointment",
            link="/appointments/4"
        )
        n2 = Notification(
            user_id=doc2_user.id,
            title="New Patient Scheduled",
            message="Patient David Miller booked an appointment with you today at 11:30.",
            notification_type="Appointment",
            link="/appointments/3"
        )
        db.session.add_all([n1, n2])

        # ----------------------------------------------------
        # 12. Security Audit Logs (SRS Section 12)
        # ----------------------------------------------------
        print("Seeding initial security audit logs...")
        logs = [
            AuditLog(username='admin', role='System Administrator', action='SYSTEM_INITIALIZED', entity='System', details='Database seeded with default clinical catalog, departments, and roles.', ip_address='127.0.0.1'),
            AuditLog(username='reception', role='Receptionist', action='REGISTER_PATIENT', entity='Patient', entity_id=str(pat1.id), details='Registered patient Johnathan Doe (PAT-2026-1001)', ip_address='127.0.0.1'),
            AuditLog(username='reception', role='Receptionist', action='BOOK_APPOINTMENT', entity='Appointment', entity_id=str(apt1.id), details='Booked appointment APT-2026-00101', ip_address='127.0.0.1'),
            AuditLog(username='dr.chen', role='Doctor', action='CREATE_MEDICAL_RECORD', entity='MedicalRecord', entity_id=str(rec1.id), details='Created medical record REC-2026-0001 for Johnathan Doe', ip_address='127.0.0.1'),
            AuditLog(username='labtech', role='Laboratory Staff', action='UPDATE_LAB_RESULTS', entity='LaboratoryReport', entity_id=str(lab1.id), details='Finalized CBC test results for LAB-2026-0001', ip_address='127.0.0.1'),
            AuditLog(username='reception', role='Receptionist', action='RECORD_PAYMENT', entity='Payment', entity_id=str(pay1.id), details='Processed payment of $90.00 for Invoice INV-2026-0001', ip_address='127.0.0.1')
        ]
        db.session.add_all(logs)
        db.session.commit()

        print("\n========================================================")
        print(" [SUCCESS] Hospital Management System Database Seeded!")
        print("========================================================")
        print(" Pre-seeded accounts ready to test (all 6 SRS roles):")
        print(" 1. System Admin:     Username: 'admin'       | Password: 'admin123'")
        print(" 2. Doctor (Pediatric): Username: 'dr.dania'   | Password: 'doctor123'")
        print(" 3. Doctor (Cardio):  Username: 'dr.smith'    | Password: 'doctor123'")
        print(" 4. Receptionist:     Username: 'reception'   | Password: 'recep123'")
        print(" 5. Lab Tech:         Username: 'labtech'     | Password: 'lab123'")
        print(" 6. Patient:          Username: 'john.doe'    | Password: 'patient123'")
        print(" 7. Management:       Username: 'director'   | Password: 'mgmt123'")
        print("========================================================\n")

if __name__ == '__main__':
    seed_database()
