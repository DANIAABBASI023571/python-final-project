# Hospital Management System (HMS)
### University Software Engineering Project — Software Requirements Specification (SRS) v1.0 Implementation

A complete, production-ready **Hospital Management System** developed in Python and Flask following formal Software Engineering specifications. Designed with Role-Based Access Control (RBAC) across 6 distinct user roles, automated clinical workflows, dynamic appointment conflict prevention, and a responsive Bootstrap 5 interface.

---

## 🏥 System Architecture & Clinical Workflow (SRS Section 10)

```
[ 1. Patient Registration ] (FR-PAT-001)
            │
            ▼
[ 2. Appointment Booking ] (Conflict Prevention FR-APT-002)
            │
            ▼
[ 3. Doctor Consultation ] (Vitals & Clinical Evaluation)
            │
            ▼
[ 4. Medical Record Creation ] (Definitive Diagnosis)
            │
      ┌─────┴─────────────────────────┐
      ▼                               ▼
[ 5a. Prescription (Rx) ]     [ 5b. Diagnostic Lab Order ]
      │                               │
      │                               ▼
      │                       [ 6. Lab Specimen & Results Entry ]
      │                               │
      └──────────────┬────────────────┘
                     ▼
[ 7. Consolidated Patient Invoicing ] (Consultation + Lab + Meds)
                     │
                     ▼
[ 8. Payment Processing & Clearance ] (Cash/Card Receipt)
                     │
                     ▼
[ 9. Hospital Analytics & Audit Log Archive ]
```

---

## 🔑 Pre-Seeded Demonstration Accounts (All 6 SRS Roles)

The database includes ready-to-test accounts for every role specified in the SRS. On the login screen, click any **One-Click Quick-Fill** button or use the credentials below:

| Role | Username | Password | Designated Portal & Scope |
| :--- | :--- | :--- | :--- |
| **System Administrator** | `admin` | `admin123` | Full admin hub, user provisioning, role assignments, security audit logs |
| **Doctor** (Pediatric) | `dr.dania` | `doctor123` | Patient queue, consultation notes, diagnoses, prescriptions, lab orders |
| **Doctor** (Cardiology) | `dr.smith` | `doctor123` | Cardiac consultations, patient vitals, clinical evaluations |
| **Receptionist** | `reception` | `recep123` | Patient registration (`FR-PAT-001`), appointment bookings (`FR-APT-001`), cashier |
| **Laboratory Staff** | `labtech` | `lab123` | Specimen queue, diagnostic findings entry, printable lab reports |
| **Patient** | `john.doe` | `patient123` | Personal health portal, upcoming visits, prescriptions, bills, lab results |
| **Hospital Management** | `director` | `mgmt123` | Executive dashboard, revenue tracking, departmental volume analytics |

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- **Python 3.10+** (Tested on Python 3.14)
- Web Browser (Chrome, Edge, Firefox, Safari)

### 2. Database Initialization (Optional if already seeded)
To reset and re-seed the SQLite database with departments, doctors, diagnostic catalogs, patients, and sample records:
```powershell
python seed_data.py
```

### 3. Run the Application Server
Start the local development server:
```powershell
python app.py
```
Open your browser and navigate to:
```
http://127.0.0.1:5000/
```

---

## 🧪 Running the Automated Test Suite (SRS Section 13)

Run all unit, integration, and security tests verifying functional requirements and business rules:
```powershell
python -m unittest discover -s tests -p "test_*.py" -v
```

### Test Coverage Highlights:
- **`FR-AUTH-001`**: PBKDF2 password hashing and login authentication.
- **`FR-AUTH-002`**: Role-based access control (RBAC) preventing unauthorized access with HTTP 403.
- **`FR-PAT-001`**: Patient intake validation (personal, contact, emergency details).
- **`FR-APT-001` & `FR-APT-002`**: Dynamic slot booking and double-booking conflict prevention.
- **`SRS Section 10`**: Complete end-to-end clinical workflow from patient intake to payment clearance.
- **`SRS Section 11`**: Business rules compliance (patient medical privacy, doctor diagnosis exclusivity).

---

## 📦 Project Directory Structure

```
Danias project/
├── config.py                      # Development, Testing, and Production configs
├── extensions.py                  # SQLAlchemy db extension instance
├── models.py                      # All 13 SQLAlchemy models (Users, Patients, Doctors, etc.)
├── app.py                         # Application factory and Blueprint registration
├── seed_data.py                   # Comprehensive database seeder with realistic data
├── README.md                      # Project manual and demonstration guide
│
├── DOCUMENTATION/
│   ├── Software_Requirements_Specification_SRS.md   # Formal 14-section IEEE 830 SRS
│   └── DATABASE_SCHEMA.md                           # ER Diagram & Data Dictionary
│
├── utils/
│   ├── __init__.py
│   ├── decorators.py              # @login_required, @roles_required, @log_audit_event
│   └── helpers.py                 # ID generators, slot calculator, notification dispatch
│
├── routes/
│   ├── auth_routes.py             # Login, logout, profile management
│   ├── portal_routes.py           # Dedicated dashboards for each of the 6 roles
│   ├── patient_routes.py          # FR-PAT-001 intake, search, dossier view, edit
│   ├── doctor_routes.py           # Doctor directory, schedule, consultation fees
│   ├── department_routes.py       # Clinical departments management
│   ├── appointment_routes.py      # FR-APT-001 booking, FR-APT-002 conflict prevention, AJAX slots
│   ├── medical_record_routes.py   # Consultations, vitals, diagnosis, clinical assessment
│   ├── prescription_routes.py     # Multi-item prescriptions, printable Rx sheet
│   ├── lab_routes.py              # Diagnostic catalog, lab orders, test results entry
│   ├── billing_routes.py          # Consolidated invoice generator, payment recording
│   ├── analytics_routes.py        # Executive charts & KPI metrics API
│   ├── admin_routes.py            # User management, role assignment, audit logs
│   └── notification_routes.py     # System notifications
│
├── templates/
│   ├── base.html                  # Responsive layout with role badge, sidebar, flash alerts
│   ├── auth/                      # Login (with quick role buttons), Profile
│   ├── dashboards/                # Admin, Doctor, Receptionist, Lab, Patient, Management
│   ├── patients/                  # Patient list, registration, 360 dossier, edit
│   ├── appointments/              # Schedule list, booking with slot picker, view
│   ├── medical_records/           # Consultation form, vitals, view, edit
│   ├── prescriptions/             # Builder, view, printable letterhead layout
│   ├── laboratory/                # Catalog, request, workstation, printable report
│   ├── billing/                   # Invoice list, generator, view, printable receipt
│   ├── analytics/                 # Interactive Chart.js graphs and KPIs
│   ├── admin/                     # User management, audit logs viewer
│   ├── notifications/             # Notification list
│   └── errors/                    # 403, 404, 500 error pages
│
├── static/
│   ├── css/style.css              # Custom medical styling, print stylesheets
│   └── js/main.js                 # Dynamic slot picker, prescription row adder
│
└── tests/
    └── test_hms.py                # Complete automated test suite
```

---

## 💡 Evaluation & Demonstration Walkthrough

1. **Step 1: Patient Registration (`FR-PAT-001`)**
   - Log in as **Receptionist** (`reception` / `recep123`).
   - Navigate to **Register New Patient**. Fill demographics, contact, and emergency contact.
   - Observe automatic generation of unique ID: `PAT-2026-XXXX`.

2. **Step 2: Appointment Booking & Conflict Prevention (`FR-APT-001`, `FR-APT-002`)**
   - Click **Book Appointment**. Choose doctor and date.
   - The system dynamically calculates and presents open 30-minute consultation slots.
   - Attempt to book the exact same doctor and slot again in another window: observe immediate rejection with **FR-APT-002 Conflict Warning**!

3. **Step 3: Doctor Consultation & Medical Record**
   - Log in as **Doctor** (`dr.dania` / `doctor123` or `dr.smith` / `doctor123`).
   - View today's consultation queue and click **Consult Now**.
   - Record blood pressure, pulse, temperature, symptoms, and definitive diagnosis.
   - Click **Issue Prescription** to dynamically add drugs and dosages.
   - Click **Order Lab Test** to request diagnostic assays (e.g. Complete Blood Count).

4. **Step 4: Laboratory Workstation**
   - Log in as **Laboratory Staff** (`labtech` / `lab123`).
   - View pending specimen queue and click **Enter Results**.
   - Input observed values and reference ranges. Note that doctor's diagnosis cannot be modified.
   - Click **Print Report** to inspect official diagnostic laboratory documentation.

5. **Step 5: Consolidated Billing & Cashier**
   - Log in as **Receptionist** (`reception` / `recep123`).
   - Click **Generate Invoice**: observe pre-calculated consultation fee + lab charges.
   - Record payment (Cash / Credit Card). Balance updates to $0.00 and status changes to **Paid**.
   - Click **Print Invoice** to review official receipt with hospital seal.

6. **Step 6: Patient Self-Service Portal**
   - Log in as **Patient** (`john.doe` / `patient123`).
   - Access personal appointments, view issued prescriptions, download lab results, and review cleared invoices.
   - Patient privacy is enforced: attempts to access other patient records are strictly forbidden.

7. **Step 7: Executive Management & Audit Logs**
   - Log in as **Hospital Management** (`director` / `mgmt123`) to view financial KPIs and department volume charts.
   - Log in as **System Administrator** (`admin` / `admin123`) to view immutable **Audit Logs** recording every action with timestamp, username, role, and client IP.

---

## 📜 Compliance & Software Engineering Standards
- **IEEE Std 830-1998**: Conforms to formal requirements specification structure.
- **NFR-SEC-001**: Salted PBKDF2 password cryptography and HTTP-only sessions.
- **Traceability**: Every feature is mapped directly to its respective Requirement ID.
