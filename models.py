from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from database import Base
from encryption import EncryptedString

class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    email = Column(String, unique=True, index=True, nullable=True)
    name = Column(String, nullable=False)
    specialization = Column(String, nullable=True, default="General Pathology")
    totp_secret = Column(EncryptedString, nullable=True)
    totp_enabled = Column(Boolean, default=False, nullable=False)


class Technician(Base):
    __tablename__ = "technicians"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    password = Column(String(255), nullable=False)
    name = Column(String, nullable=False)
    department = Column(String, nullable=True, default="Clinical Diagnostics & Testing")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    # Credentials for patient online portal (Argon2id hashed password)
    username = Column(String, unique=True, index=True, nullable=True)
    password = Column(String(255), nullable=True)

    # Demographic & Clinical Information (AES-256-GCM envelope encrypted)
    name = Column(String, nullable=False)
    email = Column(EncryptedString, nullable=True)
    email_hash = Column(String(64), index=True, nullable=True)
    cnic = Column(EncryptedString, nullable=False)
    cnic_hash = Column(String(64), index=True, nullable=True)
    contact = Column(EncryptedString, nullable=False)
    medical_history = Column(EncryptedString, nullable=True, default="")
    totp_secret = Column(EncryptedString, nullable=True)
    totp_enabled = Column(Boolean, default=False, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    appointments = relationship("Appointment", back_populates="patient", cascade="all, delete-orphan")


class LoginChallenge(Base):
    __tablename__ = "login_challenges"

    id = Column(Integer, primary_key=True, index=True)
    challenge_id = Column(String, unique=True, index=True, nullable=False)
    user_role = Column(String(20), nullable=False)  # 'doctor' or 'patient'
    user_id = Column(Integer, nullable=False)
    auth_method = Column(String(20), default="email", nullable=False)  # 'authenticator' or 'email'
    otp_code = Column(String(6), nullable=True)
    otp_verified = Column(Boolean, default=False, nullable=False)
    captcha_text = Column(String(16), nullable=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)


class Appointment(Base):
    __tablename__ = "appointments"

    id = Column(Integer, primary_key=True, index=True)
    patient_id = Column(Integer, ForeignKey("patients.id"), nullable=False)
    test_name = Column(String, nullable=False)
    appointment_date = Column(String, nullable=False)  # e.g., '2026-11-20'
    appointment_time = Column(String, nullable=False)  # e.g., '10:00 AM'
    # Status: 'Scheduled', 'Sample Collected', 'In Testing', 'Completed'
    sample_status = Column(String, default="Scheduled", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    patient = relationship("Patient", back_populates="appointments")
    results = relationship("TestResult", back_populates="appointment", cascade="all, delete-orphan")


class TestResult(Base):
    __tablename__ = "test_results"

    id = Column(Integer, primary_key=True, index=True)
    appointment_id = Column(Integer, ForeignKey("appointments.id"), nullable=False)
    result_value = Column(EncryptedString, nullable=False)
    unit = Column(EncryptedString, nullable=True, default="")
    reference_range = Column(EncryptedString, nullable=True, default="")
    remarks = Column(EncryptedString, nullable=True, default="")
    recorded_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    appointment = relationship("Appointment", back_populates="results")
