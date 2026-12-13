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
from encryption import hash_cnic, hash_email
from hmac_middleware import HMACVerificationMiddleware
from security import hash_password, verify_password
from seed import seed_database
from auth_service import (
    validate_password_strength,
    is_valid_email,
    mask_email,
    generate_otp_code,
    send_otp_email,
    generate_captcha_challenge,
    generate_totp_secret,
    generate_totp_qr,
    verify_totp_code,
)

# Initialize database schema
try:
    init_db()
    seed_database()
except Exception as e:
    print(f"Warning during DB init/seed: {e}")

app = FastAPI(
    title="Pathology Laboratory Management System",
    description="Multi-role Pathology Portal with Argon2id, AES-256-GCM, HMAC-SHA256, Email 2FA & CAPTCHA",
    version="3.0.0"
)

app.add_middleware(HMACVerificationMiddleware)

# Mount static folder
STATIC_DIR = os.path.join(os.path.dirname(__file__), "static")
if os.path.exists(STATIC_DIR):
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")


# ================= FRONTEND PAGE ROUTES =================

@app.get("/", response_class=FileResponse)
def serve_home():
    return FileResponse(os.path.join(STATIC_DIR, "index.html"))

@app.get("/admin", response_class=FileResponse)
def serve_admin_portal():
    return FileResponse(os.path.join(STATIC_DIR, "admin.html"))

@app.get("/admin-dashboard", response_class=FileResponse)
def serve_admin_alias():
    return FileResponse(os.path.join(STATIC_DIR, "admin.html"))

@app.get("/doctor-dashboard", response_class=FileResponse)
def serve_doctor_dashboard():
    return FileResponse(os.path.join(STATIC_DIR, "doctor_dashboard.html"))

@app.get("/technician-dashboard", response_class=FileResponse)
def serve_technician_dashboard():
    return FileResponse(os.path.join(STATIC_DIR, "technician_dashboard.html"))

@app.get("/patient-dashboard", response_class=FileResponse)
def serve_patient_dashboard():
    return FileResponse(os.path.join(STATIC_DIR, "patient_dashboard.html"))


# ================= HELPER FOR 2FA CHALLENGE ISSUANCE =================

def _resolve_challenge_user(db: Session, challenge: models.LoginChallenge):
    if challenge.user_role == "doctor":
        return db.query(models.Doctor).filter(models.Doctor.id == challenge.user_id).first()
    if challenge.user_role == "patient":
        return db.query(models.Patient).filter(models.Patient.id == challenge.user_id).first()
    return None


def _resolve_user_by_role_id(db: Session, role: str, user_id: int):
    if role == "doctor":
        return db.query(models.Doctor).filter(models.Doctor.id == user_id).first()
    if role == "patient":
        return db.query(models.Patient).filter(models.Patient.id == user_id).first()
    return None


def _issue_2fa_challenge(db: Session, user_role: str, user_obj) -> schemas.AuthResponse:
    use_totp = bool(user_obj.totp_enabled and user_obj.totp_secret)
    if not use_totp and not user_obj.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"No Authenticator App or email is configured for this {user_role} account. Contact admin."
        )

    # Clear stale challenges for this user
    db.query(models.LoginChallenge).filter(
        models.LoginChallenge.user_role == user_role,
        models.LoginChallenge.user_id == user_obj.id,
    ).delete()

    challenge_id = secrets.token_urlsafe(24)
    masked = mask_email(user_obj.email) if user_obj.email else None

    if use_totp:
        challenge = models.LoginChallenge(
            challenge_id=challenge_id,
            user_role=user_role,
            user_id=user_obj.id,
            auth_method="authenticator",
            otp_code=None,
            otp_verified=False,
            expires_at=datetime.utcnow() + timedelta(minutes=5),
        )
        db.add(challenge)
        db.commit()

        return schemas.AuthResponse(
            status="2fa_required",
            message="Enter the 6-digit code from your Authenticator App.",
            role=user_role,
            challenge_id=challenge_id,
            auth_method="authenticator",
            totp_enabled=True,
            masked_email=masked,
        )

    otp_code = generate_otp_code()
    challenge = models.LoginChallenge(
        challenge_id=challenge_id,
        user_role=user_role,
        user_id=user_obj.id,
        auth_method="email",
        otp_code=otp_code,
        otp_verified=False,
        expires_at=datetime.utcnow() + timedelta(minutes=5),
    )
    db.add(challenge)
    db.commit()

    email_delivered, dev_otp = send_otp_email(user_obj.email, user_obj.name, otp_code)
    msg = (
        f"A 6-digit verification code has been sent to {masked}."
        if email_delivered
        else f"A 6-digit verification code was generated for {masked}."
    )

    return schemas.AuthResponse(
        status="2fa_required",
        message=msg,
        role=user_role,
        challenge_id=challenge_id,
        auth_method="email",
        totp_enabled=False,
        masked_email=masked,
        email_delivered=email_delivered,
        dev_otp=dev_otp,
    )


# ================= UNIFIED AUTHENTICATION (ARGON2ID + 2FA + CAPTCHA) =================

@app.post("/api/auth/login", response_model=schemas.AuthResponse)
def unified_login(creds: schemas.LoginRequest, db: Session = Depends(get_db)):
    """
    Unified Login:
    - Verifies credentials using Argon2id across Doctors, Lab Technicians, and Patients.
    - Doctors & Patients receive a 6-digit Email 2FA code followed by a CAPTCHA challenge.
    - Lab Technicians log in directly.
    """
    # 1. Check Doctors table -> Initiate 2FA (Authenticator or Email)
    doctor = db.query(models.Doctor).filter(models.Doctor.username == creds.username).first()
    if doctor and verify_password(doctor.password, creds.password):
        return _issue_2fa_challenge(db, "doctor", doctor)

    # 2. Check Lab Technicians table -> Direct login
    technician = db.query(models.Technician).filter(models.Technician.username == creds.username).first()
    if technician and verify_password(technician.password, creds.password):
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

    # 3. Check Patients table -> Initiate 2FA (Authenticator or Email)
    patient = db.query(models.Patient).filter(models.Patient.username == creds.username).first()
    if patient and verify_password(patient.password, creds.password):
        return _issue_2fa_challenge(db, "patient", patient)

    # 4. None matched
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid username or password"
    )


@app.post("/api/auth/verify-2fa", response_model=schemas.AuthResponse)
def verify_2fa(payload: schemas.Verify2FARequest, db: Session = Depends(get_db)):
    """Step 2 of Doctor/Patient Login: Verify 6-digit Authenticator TOTP or Email OTP, then issue CAPTCHA."""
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
            detail="Verification session has expired. Please sign in again."
        )

    submitted_otp = payload.otp_code.strip().replace(" ", "")
    if challenge.auth_method == "authenticator":
        user = _resolve_challenge_user(db, challenge)
        if not user or not user.totp_enabled or not user.totp_secret:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Authenticator App is not configured for this account."
            )
        if not verify_totp_code(user.totp_secret, submitted_otp):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid 6-digit Authenticator code. Please check your app and try again."
            )
    else:
        if len(submitted_otp) != 6 or not challenge.otp_code or not hmac.compare_digest(submitted_otp, challenge.otp_code):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid 6-digit email verification code. Please check your email and try again."
            )

    captcha_text, captcha_image = generate_captcha_challenge()
    challenge.otp_verified = True
    challenge.captcha_text = captcha_text
    db.commit()

    return schemas.AuthResponse(
        status="captcha_required",
        message="2FA verified! Please complete the CAPTCHA below to access your portal.",
        role=challenge.user_role,
        challenge_id=challenge.challenge_id,
        auth_method=challenge.auth_method,
        captcha_image=captcha_image,
    )


@app.post("/api/auth/switch-2fa-method", response_model=schemas.AuthResponse)
def switch_2fa_method(payload: schemas.Switch2FARequest, db: Session = Depends(get_db)):
    """Switches an active login challenge between Authenticator App and Email OTP."""
    challenge = db.query(models.LoginChallenge).filter(
        models.LoginChallenge.challenge_id == payload.challenge_id
    ).first()

    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Login session expired. Please sign in again."
        )

    user = _resolve_challenge_user(db, challenge)
    if not user:
        raise HTTPException(status_code=404, detail="User account not found.")

    method = payload.method.strip().lower()
    masked = mask_email(user.email) if user.email else None

    if method == "authenticator":
        if not user.totp_enabled or not user.totp_secret:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Authenticator App is not enabled on this account yet. Enable it inside your dashboard."
            )
        challenge.auth_method = "authenticator"
        challenge.otp_code = None
        challenge.otp_verified = False
        challenge.captcha_text = None
        challenge.expires_at = datetime.utcnow() + timedelta(minutes=5)
        db.commit()

        return schemas.AuthResponse(
            status="2fa_required",
            message="Switched to Authenticator App. Enter the 6-digit code from your app.",
            role=challenge.user_role,
            challenge_id=challenge.challenge_id,
            auth_method="authenticator",
            totp_enabled=True,
            masked_email=masked,
        )

    if method == "email":
        if not user.email:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No email address is registered for this account."
            )
        new_otp = generate_otp_code()
        challenge.auth_method = "email"
        challenge.otp_code = new_otp
        challenge.otp_verified = False
        challenge.captcha_text = None
        challenge.expires_at = datetime.utcnow() + timedelta(minutes=5)
        db.commit()

        email_delivered, dev_otp = send_otp_email(user.email, user.name, new_otp)
        return schemas.AuthResponse(
            status="2fa_required",
            message=f"A 6-digit verification code has been sent to {masked}.",
            role=challenge.user_role,
            challenge_id=challenge.challenge_id,
            auth_method="email",
            totp_enabled=bool(user.totp_enabled),
            masked_email=masked,
            email_delivered=email_delivered,
            dev_otp=dev_otp,
        )

    raise HTTPException(status_code=400, detail="Unsupported 2FA method. Choose 'authenticator' or 'email'.")


@app.post("/api/auth/resend-2fa", response_model=schemas.AuthResponse)
def resend_2fa(payload: schemas.ChallengeIdRequest, db: Session = Depends(get_db)):
    """Resends a fresh 6-digit 2FA code to the user's email."""
    challenge = db.query(models.LoginChallenge).filter(
        models.LoginChallenge.challenge_id == payload.challenge_id
    ).first()

    if not challenge:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Login session expired. Please sign in again."
        )

    user = _resolve_challenge_user(db, challenge)
    if not user or not user.email:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Associated account or email not found. Please sign in again."
        )

    new_otp = generate_otp_code()
    challenge.auth_method = "email"
    challenge.otp_code = new_otp
    challenge.otp_verified = False
    challenge.captcha_text = None
    challenge.expires_at = datetime.utcnow() + timedelta(minutes=5)
    db.commit()

    email_delivered, dev_otp = send_otp_email(user.email, user.name, new_otp)
    masked = mask_email(user.email)

    return schemas.AuthResponse(
        status="2fa_required",
        message=f"A new 6-digit verification code has been sent to {masked}.",
        role=challenge.user_role,
        challenge_id=challenge.challenge_id,
        auth_method="email",
        totp_enabled=bool(user.totp_enabled),
        masked_email=masked,
        email_delivered=email_delivered,
        dev_otp=dev_otp,
    )


@app.post("/api/auth/refresh-captcha", response_model=schemas.AuthResponse)
def refresh_captcha(payload: schemas.ChallengeIdRequest, db: Session = Depends(get_db)):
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
        role=challenge.user_role,
        challenge_id=challenge.challenge_id,
        captcha_image=captcha_image,
    )


@app.post("/api/auth/verify-captcha", response_model=schemas.AuthResponse)
def verify_captcha(payload: schemas.VerifyCaptchaRequest, db: Session = Depends(get_db)):
    """Step 3 of Doctor/Patient Login: Verify CAPTCHA and finalize authentication."""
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

    user = _resolve_challenge_user(db, challenge)
    role = challenge.user_role
    db.delete(challenge)
    db.commit()

    if not user:
        raise HTTPException(status_code=404, detail="User account no longer exists.")

    if role == "doctor":
        return schemas.AuthResponse(
            status="authenticated",
            message="Doctor login verified successfully",
            role="doctor",
            user={
                "id": user.id,
                "username": user.username,
                "name": user.name,
                "email": user.email,
                "specialization": user.specialization or "Pathology",
            }
        )

    return schemas.AuthResponse(
        status="authenticated",
        message="Patient login verified successfully",
        role="patient",
        user={
            "id": user.id,
            "username": user.username,
            "name": user.name,
            "cnic": user.cnic,
            "email": user.email,
        }
    )


# Patient Sign-Up (Only Patients can register themselves)
@app.post("/api/auth/signup", response_model=schemas.AuthResponse, status_code=status.HTTP_201_CREATED)
@app.post("/api/auth/patient/register", response_model=schemas.AuthResponse, status_code=status.HTTP_201_CREATED)
def signup_patient(data: schemas.PatientRegisterRequest, db: Session = Depends(get_db)):
    clean_email = data.email.strip().lower()
    clean_username = data.username.strip()

    if not is_valid_email(clean_email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid email address."
        )

    password_error = validate_password_strength(data.password)
    if password_error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=password_error
        )

    if (db.query(models.Patient).filter(models.Patient.username == clean_username).first() or
        db.query(models.Doctor).filter(models.Doctor.username == clean_username).first() or
        db.query(models.Technician).filter(models.Technician.username == clean_username).first()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username is already taken. Please choose another username."
        )

    clean_email_hash = hash_email(clean_email)
    if db.query(models.Patient).filter(models.Patient.email_hash == clean_email_hash).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="An account with this email address already exists."
        )

    use_totp = (data.twofa_method or "authenticator").strip().lower() == "authenticator"
    totp_secret = None
    totp_qr = None
    if use_totp:
        totp_secret = generate_totp_secret()
        _, totp_qr = generate_totp_qr(totp_secret, f"{clean_username} ({clean_email})")

    new_patient = models.Patient(
        name=data.name.strip(),
        cnic=data.cnic.strip(),
        cnic_hash=hash_cnic(data.cnic),
        contact=data.contact.strip(),
        email=clean_email,
        email_hash=clean_email_hash,
        medical_history=data.medical_history or "",
        username=clean_username,
        password=hash_password(data.password),
        totp_secret=totp_secret,
        totp_enabled=use_totp,
    )
    db.add(new_patient)
    db.commit()
    db.refresh(new_patient)

    msg = (
        "Patient account created! Scan the QR code below in your Authenticator App, then sign in."
        if use_totp
        else "Patient account created successfully! Please sign in to verify your email (2FA) and CAPTCHA."
    )

    return schemas.AuthResponse(
        status="created",
        message=msg,
        role="patient",
        totp_enabled=use_totp,
        totp_secret=totp_secret,
        totp_qr=totp_qr,
        user={
            "id": new_patient.id,
            "username": new_patient.username,
            "name": new_patient.name,
            "cnic": new_patient.cnic,
            "email": new_patient.email,
        }
    )


# ================= 2FA AUTHENTICATOR SETUP ROUTES (DOCTOR & PATIENT) =================

@app.get("/api/2fa/status")
def get_2fa_status(role: str = Query(...), user_id: int = Query(...), db: Session = Depends(get_db)):
    user = _resolve_user_by_role_id(db, role.strip().lower(), user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    return {
        "role": role,
        "user_id": user_id,
        "totp_enabled": bool(user.totp_enabled),
        "email": mask_email(user.email) if user.email else None,
    }


@app.post("/api/2fa/totp/setup")
def setup_totp(payload: schemas.TOTPSetupRequest, db: Session = Depends(get_db)):
    role = payload.role.strip().lower()
    user = _resolve_user_by_role_id(db, role, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")

    secret = generate_totp_secret()
    account_label = f"{role}:{user.username}"
    uri, qr_image = generate_totp_qr(secret, account_label)

    # Save secret; keep totp_enabled False until user confirms with a live 6-digit code
    user.totp_secret = secret
    user.totp_enabled = False
    db.commit()

    return {
        "message": "Scan this QR code with Google Authenticator, Microsoft Authenticator, or Authy, then enter the 6-digit code to activate.",
        "secret": secret,
        "qr_image": qr_image,
        "otpauth_uri": uri,
    }


@app.post("/api/2fa/totp/confirm")
def confirm_totp(payload: schemas.TOTPConfirmRequest, db: Session = Depends(get_db)):
    role = payload.role.strip().lower()
    user = _resolve_user_by_role_id(db, role, payload.user_id)
    if not user or not user.totp_secret:
        raise HTTPException(status_code=400, detail="No pending Authenticator setup found. Click Setup first.")

    if not verify_totp_code(user.totp_secret, payload.totp_code):
        raise HTTPException(
            status_code=400,
            detail="Invalid 6-digit Authenticator code. Please check your app and try again."
        )

    user.totp_enabled = True
    db.commit()
    return {
        "message": "Authenticator App (TOTP) 2FA is now active on your account!",
        "totp_enabled": True,
    }


@app.post("/api/2fa/totp/disable")
def disable_totp(payload: schemas.TOTPSetupRequest, db: Session = Depends(get_db)):
    role = payload.role.strip().lower()
    user = _resolve_user_by_role_id(db, role, payload.user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found.")
    if not user.email:
        raise HTTPException(status_code=400, detail="Cannot disable Authenticator App without a fallback email address.")

    user.totp_enabled = False
    user.totp_secret = None
    db.commit()
    return {
        "message": "Authenticator App disabled. Your account will use Email 2FA on next login.",
        "totp_enabled": False,
    }


# ================= ADMIN PORTAL ROUTES (/admin) =================

@app.post("/api/admin/login", response_model=schemas.AuthResponse)
@app.post("/api/auth/admin/login", response_model=schemas.AuthResponse)
def login_admin(creds: schemas.LoginRequest, db: Session = Depends(get_db)):
    admin = db.query(models.Admin).filter(models.Admin.username == creds.username).first()
    if not admin or not verify_password(admin.password, creds.password):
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


@app.post("/api/admin/doctors", response_model=schemas.DoctorResponse, status_code=status.HTTP_201_CREATED)
def admin_create_doctor(doctor_data: schemas.DoctorCreate, db: Session = Depends(get_db)):
    clean_email = doctor_data.email.strip().lower()
    clean_username = doctor_data.username.strip()

    if not is_valid_email(clean_email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please enter a valid doctor email address."
        )

    password_error = validate_password_strength(doctor_data.password)
    if password_error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=password_error
        )

    if (db.query(models.Doctor).filter(models.Doctor.username == clean_username).first() or
        db.query(models.Technician).filter(models.Technician.username == clean_username).first() or
        db.query(models.Patient).filter(models.Patient.username == clean_username).first()):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Username '{clean_username}' is already in use."
        )

    if db.query(models.Doctor).filter(models.Doctor.email == clean_email).first():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"A doctor with email '{clean_email}' already exists."
        )

    use_totp = (doctor_data.twofa_method or "authenticator").strip().lower() == "authenticator"
    totp_secret = None
    totp_qr = None
    if use_totp:
        totp_secret = generate_totp_secret()
        _, totp_qr = generate_totp_qr(totp_secret, f"doctor:{clean_username}")

    new_doctor = models.Doctor(
        username=clean_username,
        password=hash_password(doctor_data.password),
        email=clean_email,
        name=doctor_data.name.strip(),
        specialization=doctor_data.specialization or "General Pathology",
        totp_secret=totp_secret,
        totp_enabled=use_totp,
    )
    db.add(new_doctor)
    db.commit()
    db.refresh(new_doctor)

    return schemas.DoctorResponse(
        id=new_doctor.id,
        username=new_doctor.username,
        email=new_doctor.email,
        name=new_doctor.name,
        specialization=new_doctor.specialization,
        totp_enabled=bool(new_doctor.totp_enabled),
        totp_secret=totp_secret,
        totp_qr=totp_qr,
    )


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
        password=hash_password(tech_data.password),
        name=tech_data.name,
        department=tech_data.department or "Clinical Diagnostics Lab"
    )
    db.add(new_technician)
    db.commit()
    db.refresh(new_technician)
    return new_technician


@app.get("/api/admin/doctors", response_model=List[schemas.DoctorResponse])
def admin_list_doctors(db: Session = Depends(get_db)):
    return db.query(models.Doctor).order_by(models.Doctor.id.desc()).all()


@app.get("/api/admin/technicians", response_model=List[schemas.TechnicianResponse])
def admin_list_technicians(db: Session = Depends(get_db)):
    return db.query(models.Technician).order_by(models.Technician.id.desc()).all()


@app.get("/api/admin/patients", response_model=List[schemas.PatientResponse])
def admin_list_patients(db: Session = Depends(get_db)):
    print("Getting pateint dtails")
    patients = db.query(models.Patient).order_by(models.Patient.id.desc()).all()

    # Print each patient's attributes to the console
    print("Printing pateint dtails")
    for patient in patients:
        print(patient.__dict__)

    return patients


# ================= LAB TECHNICIAN PORTAL ROUTES =================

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

@app.post("/api/patients", response_model=schemas.PatientResponse, status_code=status.HTTP_201_CREATED)
def doctor_create_patient(data: schemas.PatientCreateDoctor, db: Session = Depends(get_db)):
    clean_email = data.email.strip().lower() if data.email else None
    new_patient = models.Patient(
        name=data.name,
        cnic=data.cnic,
        cnic_hash=hash_cnic(data.cnic),
        contact=data.contact,
        email=clean_email,
        email_hash=hash_email(clean_email) if clean_email else None,
        medical_history=data.medical_history or ""
    )
    db.add(new_patient)
    db.commit()
    db.refresh(new_patient)
    return new_patient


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

    # Exact-match lookup on deterministic CNIC hash (since cnic column is encrypted)
    if cnic:
        query = query.filter(models.Patient.cnic_hash == hash_cnic(cnic))

    if name:
        query = query.filter(models.Patient.name.ilike(f"%{name.strip()}%"))

    patient = query.first()
    if not patient:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Patient not found with the provided Name and CNIC."
        )

    return patient


@app.get("/api/patients", response_model=List[schemas.PatientResponse])
def get_all_patients(db: Session = Depends(get_db)):
    return db.query(models.Patient).order_by(models.Patient.id.desc()).all()


# ================= PATIENT PORTAL ROUTES =================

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
