from datetime import datetime
from typing import Optional, List, Any, Dict
from pydantic import BaseModel, ConfigDict

# ================= AUTH SCHEMAS =================
class LoginRequest(BaseModel):
    username: str
    password: str

class AuthResponse(BaseModel):
    message: str
    role: str
    user: Dict[str, Any]

class PatientRegisterRequest(BaseModel):
    name: str
    cnic: str
    contact: str
    medical_history: Optional[str] = ""
    username: str
    password: str


# ================= DOCTOR SCHEMAS (ADMIN PROVISIONING) =================
class DoctorCreate(BaseModel):
    username: str
    password: str
    name: str
    specialization: Optional[str] = "General Pathology"

class DoctorResponse(BaseModel):
    id: int
    username: str
    name: str
    specialization: Optional[str] = "General Pathology"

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
    medical_history: Optional[str] = ""

class PatientResponse(BaseModel):
    id: int
    username: Optional[str] = None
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
