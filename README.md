# Pathology Laboratory Management System (Foundational Baseline)

Foundational, unencrypted, and unhashed baseline web application for the Pathology Laboratory Management System.

---

## 1. System Architecture Overview

### 🌐 1. Public Portal (`/`)
- **Unified Login:** A single sign-in interface for **Doctors**, **Lab Technicians**, and **Patients**.
  - Checks credentials in plain text across:
    1. `doctors` table → Redirects to `/doctor-dashboard`
    2. `technicians` table → Redirects to `/technician-dashboard`
    3. `patients` table → Redirects to `/patient-dashboard`
- **Patient Sign-Up:** Only patients can register new accounts online (Name, CNIC, Contact, Medical History, Username, Password).
- **Admin Link:** Separate link in footer pointing to `/admin`.

### 🛡️ 2. Administrator Portal (`/admin`)
- Accessible via a dedicated separate URL: [http://localhost:8000/admin](http://localhost:8000/admin).
- **Staff Provisioning:** Admin assigns usernames and passwords to:
  - **Doctors:** (Name, Specialization, Username, Password).
  - **Lab Technicians:** (Name, Department, Username, Password).
- **Directory Monitoring:** View all Doctors, Lab Technicians, and Patients in the database.

### 🔬 3. Lab Technician Portal (`/technician-dashboard`)
- Specimen tracking worklist with status updates (`Scheduled` → `Sample Collected` → `In Testing` → `Completed`).
- Uploads test findings (Value, Unit, Reference Range, Remarks) which publish directly to the patient's portal.

### 🩺 4. Doctor Portal (`/doctor-dashboard`)
- **Existing Patient Lookup:** Search patients by Name and CNIC (`GET /api/patients/search?name=x&cnic=y`).
- **Add New Patient:** Register walk-in patients with clinical Medical History notes.
- **Patient Directory:** Live table of all registered patients.

### 👤 5. Patient Portal (`/patient-dashboard`)
- **Test Booking:** Schedule appointments for laboratory investigations.
- **Results & Reports:** View live sample tracking status and diagnostic reports.

---

## 2. Seeded Baseline Credentials (Plain Text)

| Role | Username | Password | Default Portal Access |
|---|---|---|---|
| **Admin** | `admin` | `admin123` | [http://localhost:8000/admin](http://localhost:8000/admin) |
| **Doctor** | `dr_smith` | `doctor123` | [http://localhost:8000](http://localhost:8000) (routes to Doctor Dashboard) |
| **Lab Technician** | `tech_alex` | `tech123` | [http://localhost:8000](http://localhost:8000) (routes to Technician Dashboard) |
| **Patient** | `john_doe` | `patient123` | [http://localhost:8000](http://localhost:8000) (routes to Patient Dashboard) |

---

## 3. Database Management

To reset all tables and seed fresh plain text data:
```bash
python reset_db.py
```

To run standard seed data:
```bash
python seed.py
```

---

## 4. Running the Application

```bash
uvicorn main:app --reload
```

- **Main Login & Sign Up:** [http://localhost:8000](http://localhost:8000)
- **Admin Console:** [http://localhost:8000/admin](http://localhost:8000/admin)
- **Swagger Documentation:** [http://localhost:8000/docs](http://localhost:8000/docs)
