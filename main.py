import os
import hmac
import secrets
from datetime import datetime, timedelta
from typing import List, Optional
from fastapi import FastAPI, Depends, HTTPException, status, Query
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session

from database import init_db, get_db
import models
import schemas
from seed import seed_database
from auth_service import (
    validate_password_strength,
    is_valid_email,
    mask_email,
    generate_otp_code,
    send_otp_email,
    generate_captcha_challenge,
)

# Initialize database schema
try:
    init_db()
    seed_database()
except Exception as e:
    print(f"Warning during DB init/seed: {e}")

app = FastAPI(
    title="Pathology Laboratory Management System",
    description="Multi-role Pathology Portal with Patient Email 2FA & CAPTCHA Verification",
    version="2.0.0"
)

# Mount static folder
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# ================= FRONTEND PAGE ROUTES =================

# 1. Main Home Page (Unified Login & Patient Sign-up)
@app.get("/", response_class=FileResponse)
def serve_home():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

# 2. Admin Portal (Separate link: .../admin)
@app.get("/admin", response_class=FileResponse)
def serve_admin_portal():
    return FileResponse(os.path.join(STATIC_DIR, "admin.html"))

@app.get("/admin-dashboard", response_class=FileResponse)
def serve_admin_alias():
    return FileResponse(os.path.join(STATIC_DIR, "admin.html"))

# 3. Doctor Dashboard
@app.get("/doctor-dashboard", response_class=FileResponse)
def serve_doctor_dashboard():
    return FileResponse(os.path.join(STATIC_DIR, "doctor_dashboard.html"))

# 4. Lab Technician Dashboard
@app.get("/technician-dashboard", response_class=FileResponse)
def serve_technician_dashboard():
    return FileResponse(os.path.join(STATIC_DIR, "technician_dashboard.html"))

# 5. Patient Dashboard
@app.get("/patient-dashboard", response_class=FileResponse)
def serve_patient_dashboard():
    return FileResponse(os.path.join(STATIC_DIR, "patient_dashboard.html"))


# ================= UNIFIED AUTHENTICATION & PATIENT 2FA + CAPTCHA =================

@app.post("/api/auth/login", response_model=schemas.AuthResponse)
def unified_login(creds: schemas.LoginRequest, db: Session = Depends(get_db)):
    """
    Unified Login:
    - Doctors & Lab Technicians log in directly.
    - Patients pass Step 1 (username/password) and receive a 6-digit 2FA OTP via email,
      followed by a CAPTCHA challenge after OTP verification.
    """
    # 1. Check Doctors table
    doctor = db.query(models.Doctor).filter(models.Doctor.username == creds.username).first()
    if doctor and doctor.password == creds.password:
        return schemas.AuthResponse(
            status="authenticated",
            message="Doctor login successful",
            role="doctor",
            user={
                "id": doctor.id,
                "username": doctor.username,
                "name": doctor.name,
                "specialization": doctor.specialization or "Pathology"
            }
        )

    # 2. Check Lab Technicians table
    technician = db.query(models.Technician).filter(models.Technician.username == creds.username).first()
    if technician and technician.password == creds.password:
        return schemas.AuthResponse(
            status="authenticated",
            message="Lab Technician login successful",
            role="technician",
            user={
                "id": technician.id,
                "username": technician.username,
                "name": technician.name,
                "department": technician.department or "Clinical Diagnostics Lab"
            }
        )

    # 3. Check Patients table -> Initiate Email 2FA
    patient = db.query(models.Patient).filter(models.Patient.username == creds.username).first()
    if patient and patient.password == creds.password:
        if not patient.email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No email address is registered for this patient account. Contact admin."
            )

        # Remove any stale challenges for this patient
        db.query(models.LoginChallenge).filter(
            models.LoginChallenge.patient_id == patient.id
        ).delete()

        otp_code = generate_otp_code()
        challenge_id = secrets.token_urlsafe(24)
        challenge = models.LoginChallenge(
            challenge_id=challenge_id,
            patient_id=patient.id,
            otp_code=otp_code,
            otp_verified=False,
            expires_at=datetime.utcnow() + timedelta(minutes=5),
        )
        db.add(challenge)
        db.commit()

        email_delivered, dev_otp = send_otp_email(patient.email, patient.name, otp_code)
        masked = mask_email(patient.email)
        msg = (
            f"A 6-digit verification code has been sent to {masked}."
            if email_delivered
            else f"A 6-digit verification code was generated for {masked}."
        )

        return schemas.AuthResponse(
            status="2fa_required",
            message=msg,
            role="patient",
            challenge_id=challenge_id,
            masked_email=masked,
            email_delivered=email_delivered,
            dev_otp=dev_otp,
        )

    # 4. None matched
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid username or password"
    )


@app.post("/api/auth/verify-2fa", response_model=schemas.AuthResponse)
def verify_patient_2fa(payload: schemas.Verify2FARequest, db: Session = Depends(get_db)):
    """Step 2 of Patient Login: Verify 6-digit Email OTP and issue CAPTCHA challenge."""
    challenge = db.query(models.LoginChallenge).filter(
        models.LoginChallenge.challenge_id == payload.challenge_id
    ).first()

    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Login session not found or expired. Please sign in again."
        )

    if datetime.utcnow() > challenge.expires_at:
        db.delete(challenge)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Verification code has expired. Please sign in again."
        )

    submitted_otp = payload.otp_code.strip()
    if len(submitted_otp) != 6 or not hmac.compare_digest(submitted_otp, challenge.otp_code):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid 6-digit verification code. Please check your email and try again."
        )

    # OTP verified -> generate CAPTCHA challenge
    captcha_text, captcha_image = generate_captcha_challenge()
    challenge.otp_verified = True
    challenge.captcha_text = captcha_text
    db.commit()

    return schemas.AuthResponse(
        status="captcha_required",
        message="Email 2FA verified! Please complete the CAPTCHA below to access your portal.",
        role="patient",
        challenge_id=challenge.challenge_id,
        captcha_image=captcha_image,
    )


@app.post("/api/auth/resend-2fa", response_model=schemas.AuthResponse)
def resend_patient_2fa(payload: schemas.ChallengeIdRequest, db: Session = Depends(get_db)):
    """Resends a fresh 6-digit 2FA code to the patient's email."""
    challenge = db.query(models.LoginChallenge).filter(
        models.LoginChallenge.challenge_id == payload.challenge_id
    ).first()

    if not challenge or not challenge.patient:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Login session expired. Please sign in again."
        )

    new_otp = generate_otp_code()
    challenge.otp_code = new_otp
    challenge.otp_verified = False
    challenge.captcha_text = None
    challenge.expires_at = datetime.utcnow() + timedelta(minutes=5)
    db.commit()

    patient = challenge.patient
    email_delivered, dev_otp = send_otp_email(patient.email, patient.name, new_otp)
    masked = mask_email(patient.email)

    return schemas.AuthResponse(
        status="2fa_required",
        message=f"A new 6-digit verification code has been sent to {masked}.",
        role="patient",
        challenge_id=challenge.challenge_id,
        masked_email=masked,
        email_delivered=email_delivered,
        dev_otp=dev_otp,
    )


@app.post("/api/auth/refresh-captcha", response_model=schemas.AuthResponse)
def refresh_patient_captcha(payload: schemas.ChallengeIdRequest, db: Session = Depends(get_db)):
    """Generates a new distorted CAPTCHA image after 2FA has been verified."""
    challenge = db.query(models.LoginChallenge).filter(
        models.LoginChallenge.challenge_id == payload.challenge_id
    ).first()

    if not challenge or datetime.utcnow() > challenge.expires_at:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Login session expired. Please sign in again."
        )

    if not challenge.otp_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Email 2FA must be verified before requesting a CAPTCHA."
        )

    captcha_text, captcha_image = generate_captcha_challenge()
    challenge.captcha_text = captcha_text
    db.commit()

    return schemas.AuthResponse(
        status="captcha_required",
        message="CAPTCHA refreshed.",
        role="patient",
        challenge_id=challenge.challenge_id,
        captcha_image=captcha_image,
    )


@app.post("/api/auth/verify-captcha", response_model=schemas.AuthResponse)
def verify_patient_captcha(payload: schemas.VerifyCaptchaRequest, db: Session = Depends(get_db)):
    """Step 3 of Patient Login: Verify CAPTCHA and finalize authentication."""
    challenge = db.query(models.LoginChallenge).filter(
        models.LoginChallenge.challenge_id == payload.challenge_id
    ).first()

    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Login session not found or expired. Please sign in again."
        )

    if datetime.utcnow() > challenge.expires_at:
        db.delete(challenge)
        db.commit()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Login session expired. Please sign in again."
        )

    if not challenge.otp_verified or not challenge.captcha_text:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Two-factor authentication must be completed first."
        )

    user_input = payload.captcha_input.strip().upper()
    expected = challenge.captcha_text.strip().upper()

    if not user_input or not hmac.compare_digest(user_input, expected):
        # Rotate CAPTCHA on failed attempt to prevent automated guessing
        new_text, new_image = generate_captcha_challenge()
        challenge.captcha_text = new_text
        db.commit()
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content={
                "detail": "Incorrect CAPTCHA characters. Please try the new CAPTCHA.",
                "captcha_image": new_image,
            }
        )

    patient = challenge.patient
    # Consume challenge so it cannot be replayed
    db.delete(challenge)
    db.commit()

    return schemas.AuthResponse(
        status="authenticated",
        message="Patient login verified successfully",
        role="patient",
        user={
            "id": patient.id,
            "username": patient.username,
            "name": patient.name,
            "cnic": patient.cnic,
            "email": patient.email,
        }
    )


# Patient Sign-Up (Only Patients can register themselves)
@app.post("/api/auth/signup", response_model=schemas.AuthResponse, status_code=status.HTTP_201_CREATED)
@app.post("/api/auth/patient/register", response_model=schemas.AuthResponse, status_code=status.HTTP_201_CREATED)
def signup_patient(data: schemas.PatientRegisterRequest, db: Session = Depends(get_db)):
    clean_email = data.email.strip().lower()
    clean_username = data.username.strip()

    # 1. Validate email format
    if not is_valid_email(clean_email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid email address."
        )

    # 2. Enforce password policy (min 8 chars + at least 1 special character)
    password_error = validate_password_strength(data.password)
    if password_error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=password_error
        )

    # 3. Verify username uniqueness across patients, doctors, and technicians
    if (db.query(models.Patient).filter(models.Patient.username == clean_username).first() or
        db.query(models.Doctor).filter(models.Doctor.username == clean_username).first() or
        db.query(models.Technician).filter(models.Technician.username == clean_username).first()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is already taken. Please choose another username."
        )

    # 4. Verify email uniqueness among patients
    if db.query(models.Patient).filter(models.Patient.email == clean_email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists."
        )

    new_patient = models.Patient(
        name=data.name.strip(),
        cnic=data.cnic.strip(),
        contact=data.contact.strip(),
        email=clean_email,
        medical_history=data.medical_history or "",
        username=clean_username,
        password=data.password  # Plain text baseline
    )
    db.add(new_patient)
    db.commit()
    db.refresh(new_patient)

    return schemas.AuthResponse(
        status="created",
        message="Patient account created successfully! Please sign in to verify your email (2FA) and CAPTCHA.",
        role="patient",
        user={
            "id": new_patient.id,
            "username": new_patient.username,
            "name": new_patient.name,
            "cnic": new_patient.cnic,
            "email": new_patient.email,
        }
    )


# ================= ADMIN PORTAL ROUTES (/admin) =================

# Admin Login
@app.post("/api/admin/login", response_model=schemas.AuthResponse)
@app.post("/api/auth/admin/login", response_model=schemas.AuthResponse)
def login_admin(creds: schemas.LoginRequest, db: Session = Depends(get_db)):
    admin = db.query(models.Admin).filter(models.Admin.username == creds.username).first()
    if not admin or admin.password != creds.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid Admin username or password"
        )
    return schemas.AuthResponse(
        status="authenticated",
        message="Admin authenticated successfully",
        role="admin",
        user={"id": admin.id, "username": admin.username}
    )


# Admin: Provision New Doctor
@app.post("/api/admin/doctors", response_model=schemas.DoctorResponse, status_code=status.HTTP_201_CREATED)
def admin_create_doctor(doctor_data: schemas.DoctorCreate, db: Session = Depends(get_db)):
    if (db.query(models.Doctor).filter(models.Doctor.username == doctor_data.username).first() or
        db.query(models.Technician).filter(models.Technician.username == doctor_data.username).first() or
        db.query(models.Patient).filter(models.Patient.username == doctor_data.username).first()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Username '{doctor_data.username}' is already in use."
        )

    new_doctor = models.Doctor(
        username=doctor_data.username,
        password=doctor_data.password,  # Plain text baseline
        name=doctor_data.name,
        specialization=doctor_data.specialization or "General Pathology"
    )
    db.add(new_doctor)
    db.commit()
    db.refresh(new_doctor)
    return new_doctor


# Admin: Provision New Lab Technician
@app.post("/api/admin/technicians", response_model=schemas.TechnicianResponse, status_code=status.HTTP_201_CREATED)
def admin_create_technician(tech_data: schemas.TechnicianCreate, db: Session = Depends(get_db)):
    if (db.query(models.Technician).filter(models.Technician.username == tech_data.username).first() or
        db.query(models.Doctor).filter(models.Doctor.username == tech_data.username).first() or
        db.query(models.Patient).filter(models.Patient.username == tech_data.username).first()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Username '{tech_data.username}' is already in use."
        )

    new_technician = models.Technician(
        username=tech_data.username,
        password=tech_data.password,  # Plain text baseline
        name=tech_data.name,
        department=tech_data.department or "Clinical Diagnostics Lab"
    )
    db.add(new_technician)
    db.commit()
    db.refresh(new_technician)
    return new_technician


# Admin: View All Doctors
@app.get("/api/admin/doctors", response_model=List[schemas.DoctorResponse])
def admin_list_doctors(db: Session = Depends(get_db)):
    return db.query(models.Doctor).order_by(models.Doctor.id.desc()).all()


# Admin: View All Technicians
@app.get("/api/admin/technicians", response_model=List[schemas.TechnicianResponse])
def admin_list_technicians(db: Session = Depends(get_db)):
    return db.query(models.Technician).order_by(models.Technician.id.desc()).all()


# Admin: View All Patients
@app.get("/api/admin/patients", response_model=List[schemas.PatientResponse])
def admin_list_patients(db: Session = Depends(get_db)):
    return db.query(models.Patient).order_by(models.Patient.id.desc()).all()


# ================= LAB TECHNICIAN PORTAL ROUTES =================

# Get all appointments across all patients for lab technician worklist
@app.get("/api/technician/appointments", response_model=List[schemas.AppointmentResponse])
def technician_get_appointments(db: Session = Depends(get_db)):
    appointments = db.query(models.Appointment).order_by(models.Appointment.id.desc()).all()
    output = []
    for appt in appointments:
        res_list = [
            schemas.TestResultResponse(
                id=r.id,
                appointment_id=r.appointment_id,
                result_value=r.result_value,
                unit=r.unit,
                reference_range=r.reference_range,
                remarks=r.remarks,
                recorded_at=r.recorded_at
            ) for r in appt.results
        ]
        output.append(schemas.AppointmentResponse(
            id=appt.id,
            patient_id=appt.patient_id,
            patient_name=appt.patient.name if appt.patient else f"Patient #{appt.patient_id}",
            patient_cnic=appt.patient.cnic if appt.patient else "",
            test_name=appt.test_name,
            appointment_date=appt.appointment_date,
            appointment_time=appt.appointment_time,
            sample_status=appt.sample_status,
            created_at=appt.created_at,
            results=res_list
        ))
    return output


# Update sample status (Scheduled -> Sample Collected -> In Testing -> Completed)
@app.patch("/api/technician/appointments/{appointment_id}/status", response_model=schemas.AppointmentResponse)
def technician_update_status(appointment_id: int, status_data: schemas.SampleStatusUpdate, db: Session = Depends(get_db)):
    appt = db.query(models.Appointment).filter(models.Appointment.id == appointment_id).first()
    if not appt:
        raise HTTPException(status_code=404, detail="Appointment not found")

    appt.sample_status = status_data.sample_status
    db.commit()
    db.refresh(appt)

    return schemas.AppointmentResponse(
        id=appt.id,
        patient_id=appt.patient_id,
        patient_name=appt.patient.name if appt.patient else "",
        patient_cnic=appt.patient.cnic if appt.patient else "",
        test_name=appt.test_name,
        appointment_date=appt.appointment_date,
        appointment_time=appt.appointment_time,
        sample_status=appt.sample_status,
        created_at=appt.created_at,
        results=[]
    )


# Technician Uploads Test Results
@app.post("/api/technician/results", response_model=schemas.TestResultResponse, status_code=status.HTTP_201_CREATED)
@app.post("/api/results", response_model=schemas.TestResultResponse, status_code=status.HTTP_201_CREATED)
def technician_upload_results(data: schemas.TestResultCreate, db: Session = Depends(get_db)):
    appt = db.query(models.Appointment).filter(models.Appointment.id == data.appointment_id).first()
    if not appt:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Appointment #{data.appointment_id} not found."
        )

    appt.sample_status = "Completed"

    new_result = models.TestResult(
        appointment_id=data.appointment_id,
        result_value=data.result_value,
        unit=data.unit or "",
        reference_range=data.reference_range or "",
        remarks=data.remarks or ""
    )
    db.add(new_result)
    db.commit()
    db.refresh(new_result)

    return schemas.TestResultResponse(
        id=new_result.id,
        appointment_id=new_result.appointment_id,
        result_value=new_result.result_value,
        unit=new_result.unit,
        reference_range=new_result.reference_range,
        remarks=new_result.remarks,
        recorded_at=new_result.recorded_at
    )


# ================= DOCTOR PORTAL ROUTES =================

# Doctor registers a patient
@app.post("/api/patients", response_model=schemas.PatientResponse, status_code=status.HTTP_201_CREATED)
def doctor_create_patient(data: schemas.PatientCreateDoctor, db: Session = Depends(get_db)):
    new_patient = models.Patient(
        name=data.name,
        cnic=data.cnic,
        contact=data.contact,
        email=data.email.strip().lower() if data.email else None,
        medical_history=data.medical_history or ""
    )
    db.add(new_patient)
    db.commit()
    db.refresh(new_patient)
    return new_patient


# Existing Patient Medical History Lookup
@app.get("/api/patients/search", response_model=schemas.PatientResponse)
def search_patient(
    name: Optional[str] = Query(None, description="Patient full name"),
    cnic: Optional[str] = Query(None, description="Patient CNIC"),
    db: Session = Depends(get_db)
):
    if not name and not cnic:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please provide at least a Name or CNIC to search."
        )

    query = db.query(models.Patient)
    
    # Direct case-insensitive search
    if cnic:
        query = query.filter(models.Patient.cnic.ilike(f"%{cnic.strip()}%"))

    if name:
        query = query.filter(models.Patient.name.ilike(f"%{name.strip()}%"))

    patient = query.first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found with the provided Name and CNIC."
        )

    return patient


# List Patients
@app.get("/api/patients", response_model=List[schemas.PatientResponse])
def get_all_patients(db: Session = Depends(get_db)):
    return db.query(models.Patient).order_by(models.Patient.id.desc()).all()


# ================= PATIENT PORTAL ROUTES =================

# Book Lab Appointment
@app.post("/api/appointments", response_model=schemas.AppointmentResponse, status_code=status.HTTP_201_CREATED)
def book_appointment(data: schemas.AppointmentCreate, db: Session = Depends(get_db)):
    patient = db.query(models.Patient).filter(models.Patient.id == data.patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient ID {data.patient_id} not found."
        )

    new_appointment = models.Appointment(
        patient_id=data.patient_id,
        test_name=data.test_name,
        appointment_date=data.appointment_date,
        appointment_time=data.appointment_time,
        sample_status="Scheduled"
    )
    db.add(new_appointment)
    db.commit()
    db.refresh(new_appointment)

    return schemas.AppointmentResponse(
        id=new_appointment.id,
        patient_id=new_appointment.patient_id,
        patient_name=patient.name,
        patient_cnic=patient.cnic,
        test_name=new_appointment.test_name,
        appointment_date=new_appointment.appointment_date,
        appointment_time=new_appointment.appointment_time,
        sample_status=new_appointment.sample_status,
        created_at=new_appointment.created_at,
        results=[]
    )


# Get Patient Appointments & Results
@app.get("/api/patients/{patient_id}/appointments", response_model=List[schemas.AppointmentResponse])
def get_patient_appointments(patient_id: int, db: Session = Depends(get_db)):
    patient = db.query(models.Patient).filter(models.Patient.id == patient_id).first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Patient ID {patient_id} not found."
        )

    appointments = db.query(models.Appointment).filter(
        models.Appointment.patient_id == patient_id
    ).order_by(models.Appointment.id.desc()).all()

    output = []
    for appt in appointments:
        res_list = [
            schemas.TestResultResponse(
                id=r.id,
                appointment_id=r.appointment_id,
                result_value=r.result_value,
                unit=r.unit,
                reference_range=r.reference_range,
                remarks=r.remarks,
                recorded_at=r.recorded_at
            ) for r in appt.results
        ]
        output.append(schemas.AppointmentResponse(
            id=appt.id,
            patient_id=appt.patient_id,
            patient_name=patient.name,
            patient_cnic=patient.cnic,
            test_name=appt.test_name,
            appointment_date=appt.appointment_date,
            appointment_time=appt.appointment_time,
            sample_status=appt.sample_status,
            created_at=appt.created_at,
            results=res_list
        ))
    return output
