from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, ConfigDict

# ================= AUTH SCHEMAS =================
class LoginRequest(BaseModel):
    username: str
    password: str

class AuthResponse(BaseModel):
    status: str = "authenticated"
    message: str
    role: Optional[str] = None
    user: Optional[Dict[str, Any]] = None
    challenge_id: Optional[str] = None
    auth_method: Optional[str] = None
    totp_enabled: Optional[bool] = None
    totp_secret: Optional[str] = None
    totp_qr: Optional[str] = None
    masked_email: Optional[str] = None
    email_delivered: Optional[bool] = None
    dev_otp: Optional[str] = None
    captcha_image: Optional[str] = None

class Verify2FARequest(BaseModel):
    challenge_id: str
    otp_code: str

class Switch2FARequest(BaseModel):
    challenge_id: str
    method: str  # 'authenticator' or 'email'

class ChallengeIdRequest(BaseModel):
    challenge_id: str

class TOTPSetupRequest(BaseModel):
    role: str
    user_id: int

class TOTPConfirmRequest(BaseModel):
    role: str
    user_id: int
    totp_code: str

class VerifyCaptchaRequest(BaseModel):
    challenge_id: str
    captcha_input: str

class PatientRegisterRequest(BaseModel):
    name: str
    cnic: str
    contact: str
    email: str
    medical_history: Optional[str] = ""
    username: str
    password: str
    twofa_method: Optional[str] = "authenticator"


# ================= DOCTOR SCHEMAS (ADMIN PROVISIONING) =================
class DoctorCreate(BaseModel):
    username: str
    password: str
    email: str
    name: str
    specialization: Optional[str] = "General Pathology"
    twofa_method: Optional[str] = "authenticator"

class DoctorResponse(BaseModel):
    id: int
    username: str
    email: Optional[str] = None
    name: str
    specialization: Optional[str] = "General Pathology"
    totp_enabled: Optional[bool] = False
    totp_secret: Optional[str] = None
    totp_qr: Optional[str] = None

    model_config = ConfigDict(from_attributes=True)


# ================= TECHNICIAN SCHEMAS (ADMIN PROVISIONING) =================
class TechnicianCreate(BaseModel):
    username: str
    password: str
    name: str
    department: Optional[str] = "Clinical Diagnostics & Testing"

class TechnicianResponse(BaseModel):
    id: int
    username: str
    name: str
    department: Optional[str] = "Clinical Diagnostics & Testing"

    model_config = ConfigDict(from_attributes=True)


# ================= PATIENT SCHEMAS =================
class PatientCreateDoctor(BaseModel):
    name: str
    cnic: str
    contact: str
    email: Optional[str] = None
    medical_history: Optional[str] = ""

class PatientResponse(BaseModel):
    id: int
    username: Optional[str] = None
    email: Optional[str] = None
    name: str
    cnic: str
    contact: str
    medical_history: Optional[str] = ""
    created_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)


# ================= APPOINTMENT & TEST RESULT SCHEMAS =================
class AppointmentCreate(BaseModel):
    patient_id: int
    test_name: str
    appointment_date: str  # e.g., '2026-11-20'
    appointment_time: str  # e.g., '10:00 AM'

class SampleStatusUpdate(BaseModel):
    sample_status: str

class TestResultCreate(BaseModel):
    appointment_id: int
    result_value: str
    unit: Optional[str] = ""
    reference_range: Optional[str] = ""
    remarks: Optional[str] = ""

class TestResultResponse(BaseModel):
    id: int
    appointment_id: int
    result_value: str
    unit: Optional[str] = ""
    reference_range: Optional[str] = ""
    remarks: Optional[str] = ""
    recorded_at: Optional[datetime] = None

    model_config = ConfigDict(from_attributes=True)

class AppointmentResponse(BaseModel):
    id: int
    patient_id: int
    patient_name: Optional[str] = None
    patient_cnic: Optional[str] = None
    test_name: str
    appointment_date: str
    appointment_time: str
    sample_status: str
    created_at: Optional[datetime] = None
    results: List[TestResultResponse] = []

    model_config = ConfigDict(from_attributes=True)
