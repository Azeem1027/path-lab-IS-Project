"""
Seed script to insert initial database records:
- Hardcoded Admin credentials (Argon2id hashed)
- Hardcoded Doctor credentials (Argon2id hashed + 2FA email)
- Hardcoded Lab Technician credentials (Argon2id hashed)
- Sample Patient & Medical History record (Argon2id hashed + AES-256-GCM encrypted)
"""
from database import SessionLocal, init_db
import models
from encryption import hash_cnic, hash_email
from security import hash_password


def seed_database():
    print("Initializing database tables...")
    init_db()

    db = SessionLocal()
    try:
        # 1. Seed Admins
        admin = db.query(models.Admin).filter(models.Admin.username == "admin").first()
        if not admin:
            admin = models.Admin(
                username="admin",
                password=hash_password("admin123")
            )
            db.add(admin)
            print("✓ Admin seeded: username='admin'")
        else:
            admin.password = hash_password("admin123")

        admin_portal = db.query(models.Admin).filter(models.Admin.username == "admin123").first()
        if not admin_portal:
            admin_portal = models.Admin(
                username="admin123",
                password=hash_password("12345678#")
            )
            db.add(admin_portal)
            print("✓ Admin seeded: username='admin123'")
        else:
            admin_portal.password = hash_password("12345678#")

        # 2. Seed Doctor (with compliant password & 2FA email)
        doctor = db.query(models.Doctor).filter(models.Doctor.username == "dr_smith").first()
        if not doctor:
            doctor = models.Doctor(
                username="dr_smith",
                password=hash_password("Doctor@123"),
                email="dr.smith@pathocare.local",
                name="Dr. Sarah Smith",
                specialization="Hematopathology & Clinical Diagnostics"
            )
            db.add(doctor)
            print("✓ Doctor seeded: username='dr_smith', email='dr.smith@pathocare.local'")
        else:
            doctor.password = hash_password("Doctor@123")
            if not doctor.email:
                doctor.email = "dr.smith@pathocare.local"

        # 3. Seed Lab Technician
        technician = db.query(models.Technician).filter(models.Technician.username == "tech_alex").first()
        if not technician:
            technician = models.Technician(
                username="tech_alex",
                password=hash_password("tech123"),
                name="Alex Morgan",
                department="Hematology & Diagnostic Testing"
            )
            db.add(technician)
            print("✓ Technician seeded: username='tech_alex'")
        else:
            technician.password = hash_password("tech123")

        # 4. Seed Sample Patient (with compliant password, 2FA email, and encrypted PII)
        # patient = db.query(models.Patient).filter(models.Patient.username == "john_doe").first()
        # if not patient:
        #     patient = models.Patient(
        #         username="john_doe",
        #         password=hash_password("Patient@123"),
        #         email="john.doe@example.com",
        #         email_hash=hash_email("john.doe@example.com"),
        #         name="John Doe",
        #         cnic="42101-1234567-1",
        #         cnic_hash=hash_cnic("42101-1234567-1"),
        #         contact="+92 300 1234567",
        #         medical_history="Type 2 Diabetes (diagnosed 2021). Mild hypertension. Penicillin allergy."
        #     )
        #     db.add(patient)
        #     db.commit()
        #     db.refresh(patient)
        #     print("✓ Sample Patient seeded: 'John Doe' (email: john.doe@example.com)")
        #
        #     # Seed a sample appointment & result for John Doe
        #     sample_appt = models.Appointment(
        #         patient_id=patient.id,
        #         test_name="Complete Blood Count (CBC)",
        #         appointment_date="2026-11-20",
        #         appointment_time="10:00 AM",
        #         sample_status="Completed"
        #     )
        #     db.add(sample_appt)
        #     db.commit()
        #     db.refresh(sample_appt)
        #
        #     sample_res = models.TestResult(
        #         appointment_id=sample_appt.id,
        #         result_value="14.2",
        #         unit="g/dL",
        #         reference_range="13.5 - 17.5 g/dL",
        #         remarks="Hemoglobin is normal. Platelet counts adequate."
        #     )
        #     db.add(sample_res)
        #     db.commit()
        #     print("✓ Sample Appointment and Completed Test Result attached to John Doe.")
        # else:
        #     patient.password = hash_password("Patient@123")
        #     patient.email = "john.doe@example.com"
        #     patient.email_hash = hash_email("john.doe@example.com")
        #     patient.cnic = "42101-1234567-1"
        #     patient.cnic_hash = hash_cnic("42101-1234567-1")
        #     patient.contact = "+92 300 1234567"
        #     patient.medical_history = "Type 2 Diabetes (diagnosed 2021). Mild hypertension. Penicillin allergy."

        db.commit()
        print("\nSeed process completed successfully!")
    except Exception as e:
        db.rollback()
        print(f"Error seeding database: {e}")
    finally:
        db.close()


if __name__ == "__main__":
    seed_database()
