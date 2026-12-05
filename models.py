from datetime import datetime
from sqlalchemy import Column, Integer, String, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.orm import relationship
from database import Base

class Admin(Base):
    __tablename__ = "admins"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    # Stored as plain text per baseline requirements
    password = Column(String, nullable=False)


class Doctor(Base):
    __tablename__ = "doctors"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    # Stored as plain text per baseline requirements
    password = Column(String, nullable=False)
    name = Column(String, nullable=False)
    specialization = Column(String, nullable=True, default="General Pathology")


class Technician(Base):
    __tablename__ = "technicians"

    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True, nullable=False)
    # Stored as plain text per baseline requirements
    password = Column(String, nullable=False)
    name = Column(String, nullable=False)
    department = Column(String, nullable=True, default="Clinical Diagnostics & Testing")


class Patient(Base):
    __tablename__ = "patients"

    id = Column(Integer, primary_key=True, index=True)
    # Credentials for patient online portal (plain text baseline)
    username = Column(String, unique=True, index=True, nullable=True)
    password = Column(String, nullable=True)
    email = Column(String, unique=True, index=True, nullable=True)

    # Demographic & Clinical Information (stored as plain text)
    name = Column(String, nullable=False)
    cnic = Column(String, index=True, nullable=False)
    contact = Column(String, nullable=False)
    medical_history = Column(Text, nullable=True, default="")
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    appointments = relationship("Appointment", back_populates="patient", cascade="all, delete-orphan")
    login_challenges = relationship("LoginChallenge", back_populates="patient", cascade="all, delete-orphan")


class LoginChallenge(Base):
    __tablename__ = "login_challenges"

    id = Column(Integer, primary_key=True, index=True)
    challenge_id = Column(String, unique=True, index=True, nullable=False)
    patient_id = Column(Integer, ForeignKey("patients.id", ondelete="CASCADE"), nullable=False)
    otp_code = Column(String(6), nullable=False)
    otp_verified = Column(Boolean, default=False, nullable=False)
    captcha_text = Column(String(16), nullable=True)
    expires_at = Column(DateTime, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    patient = relationship("Patient", back_populates="login_challenges")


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
    result_value = Column(String, nullable=False)
    unit = Column(String, nullable=True, default="")
    reference_range = Column(String, nullable=True, default="")
    remarks = Column(Text, nullable=True, default="")
    recorded_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    appointment = relationship("Appointment", back_populates="results")
