# Pathology Laboratory Management System

Full-stack Pathology Laboratory Management System built with **FastAPI**, **PostgreSQL**, and **Vanilla HTML/CSS/JS**, hardened with multi-layer Information Security controls.

---

## 1. Security Controls Implemented

1. **Argon2id Password Hashing (`security.py`):**
   - All passwords (`Admin`, `Doctor`, `Technician`, `Patient`) are hashed with **Argon2id** (`time_cost=3`, `memory_cost=65536`, `parallelism=4`, `salt_len=16`).
2. **AES-256-GCM Field-Level Envelope Encryption (`encryption.py`):**
   - Sensitive clinical and PII columns (`Patient.email`, `Patient.cnic`, `Patient.contact`, `Patient.medical_history`, `TestResult.result_value`, `unit`, `reference_range`, `remarks`) are transparently encrypted with per-record 256-bit DEKs wrapped by `MASTER_KEK`.
   - Deterministic SHA-256 blind indexes (`cnic_hash`, `email_hash`) support exact-match database lookups on encrypted columns.
3. **HMAC-SHA256 Request Signing & Anti-Replay Middleware (`hmac_middleware.py`, `static/hmac_client.js`):**
   - All `/api/*` requests require `X-Timestamp` (60-second anti-replay window) and `X-Signature` (`HMAC-SHA256(HMAC_SECRET, "{timestamp}.{body}")`).
4. **Password Complexity Enforcement (`auth_service.py`):**
   - Enforced on both **Patient Sign-Up** and **Doctor Provisioning** (minimum 8 characters + at least 1 special character).
5. **Dual Two-Factor Authentication (Authenticator App TOTP + Email OTP) & Distorted SVG CAPTCHA (`auth_service.py`):**
   - Both **Doctors** and **Patients** support **Authenticator App (RFC 6238 TOTP with scannable SVG QR codes for Google/Microsoft Authenticator & Authy)** AND **6-digit Email 2FA** (with runtime fallback switching between the two).
   - Login flow:
     1. Username & Argon2id password verification
     2. 6-digit Authenticator App TOTP *or* Email 2FA code verification
     3. Server-generated distorted SVG CAPTCHA challenge
   - Doctors and Patients can also enable, scan, reset, or disable their Authenticator App directly inside their dashboards.
6. **SPKI Public Key Pinning (`extract_spki.py`, `spki_client.py`):**
   - Utilities for extracting and verifying server certificate SPKI SHA-256 pins against MitM/rogue CAs.

---

## 2. Seeded Credentials

| Role | Username | Password | Auth Flow |
|---|---|---|---|
| **Admin** | `admin` | `admin123` | [http://localhost:8000/admin](http://localhost:8000/admin) |
| **Doctor** | `dr_smith` | `Doctor@123` | [http://localhost:8000](http://localhost:8000) (Email 2FA + CAPTCHA → Doctor Dashboard) |
| **Lab Technician** | `tech_alex` | `tech123` | [http://localhost:8000](http://localhost:8000) (Technician Dashboard) |
| **Patient** | `john_doe` | `Patient@123` | [http://localhost:8000](http://localhost:8000) (Email 2FA + CAPTCHA → Patient Dashboard) |

---

## 3. Database Management & Running

Reset and seed database with Argon2id + AES-256-GCM encrypted records:
```bash
python reset_db.py
```

Start the FastAPI server:
```bash
uvicorn main:app --reload
```
