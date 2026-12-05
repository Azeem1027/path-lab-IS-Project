"""
Authentication Helpers for Patient Registration & Login Security:
- Password policy validation (8+ characters, at least 1 special character)
- 6-digit Email OTP generation and SMTP delivery (with local dev fallback)
- Distorted SVG CAPTCHA generation (pure Python)
"""
import os
import re
import io
import base64
import secrets
import smtplib
from email.message import EmailMessage
from typing import Optional, Tuple

import pyotp
import qrcode
import qrcode.image.svg


# ================= PASSWORD & EMAIL VALIDATION =================

SPECIAL_CHAR_PATTERN = re.compile(r'[!@#$%^&*(),.?":{}|<>\-_=+\[\]\\/;\'`~]')
EMAIL_PATTERN = re.compile(r'^[^@\s]+@[^@\s]+\.[^@\s]+$')


def validate_password_strength(password: str) -> Optional[str]:
    """
    Validates that password is at least 8 characters long and contains
    at least one special character. Returns an error message or None if valid.
    """
    if not password or len(password) < 8:
        return "Password must be at least 8 characters long and contain at least one special character."
    if not SPECIAL_CHAR_PATTERN.search(password):
        return "Password must be at least 8 characters long and contain at least one special character (e.g. !@#$%^&*)."
    return None


def is_valid_email(email: str) -> bool:
    return bool(email and EMAIL_PATTERN.match(email.strip()))


def mask_email(email: str) -> str:
    """Masks an email address for UI display (e.g. j***e@gmail.com)."""
    if not email or "@" not in email:
        return "***"
    local, domain = email.split("@", 1)
    if len(local) <= 2:
        masked_local = local[0] + "***"
    else:
        masked_local = local[0] + "***" + local[-1]
    return f"{masked_local}@{domain}"


# ================= 2FA EMAIL OTP SERVICE =================

def generate_otp_code() -> str:
    """Generates a cryptographically random 6-digit numeric OTP code."""
    return f"{secrets.randbelow(1000000):06d}"


def send_otp_email(recipient_email: str, patient_name: str, otp_code: str) -> Tuple[bool, Optional[str]]:
    """
    Sends the 6-digit 2FA verification code via SMTP if configured in .env.
    Returns (email_delivered, dev_otp_fallback).
    If SMTP is not configured, logs the code clearly to the terminal and
    returns dev_otp_fallback so local testing can proceed smoothly.
    """
    smtp_host = os.getenv("SMTP_HOST", "").strip()
    smtp_port = int(os.getenv("SMTP_PORT", "587"))
    smtp_user = os.getenv("SMTP_USER", "").strip()
    smtp_password = os.getenv("SMTP_PASSWORD", "").strip()
    smtp_from = os.getenv("SMTP_FROM", smtp_user).strip() or "noreply@pathocare.local"

    subject = "PathoCare Laboratory - Your 6-Digit Login Verification Code"
    body = (
        f"Hello {patient_name},\n\n"
        f"Your 6-digit Two-Factor Authentication (2FA) verification code is:\n\n"
        f"    {otp_code}\n\n"
        f"This code expires in 5 minutes. Do not share it with anyone.\n\n"
        f"- PathoCare Laboratory Management System"
    )

    if smtp_host and smtp_user and smtp_password:
        try:
            msg = EmailMessage()
            msg["Subject"] = subject
            msg["From"] = smtp_from
            msg["To"] = recipient_email
            msg.set_content(body)

            if smtp_port == 465:
                with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=10) as server:
                    server.login(smtp_user, smtp_password)
                    server.send_message(msg)
            else:
                with smtplib.SMTP(smtp_host, smtp_port, timeout=10) as server:
                    server.starttls()
                    server.login(smtp_user, smtp_password)
                    server.send_message(msg)

            print(f"[2FA EMAIL SENT] To: {recipient_email}")
            return True, None
        except Exception as exc:
            print(f"[2FA EMAIL ERROR] Failed to send SMTP email to {recipient_email}: {exc}")
            print(f"[2FA DEV FALLBACK] Patient: {patient_name} | Email: {recipient_email} | Code: {otp_code}")
            return False, otp_code

    # Local development fallback when SMTP is not configured
    print("\n" + "=" * 56)
    print("  [2FA EMAIL - LOCAL DEV MODE (SMTP NOT CONFIGURED)]")
    print(f"  To:      {recipient_email}")
    print(f"  Patient: {patient_name}")
    print(f"  OTP:     {otp_code}")
    print("=" * 56 + "\n")
    return False, otp_code


# ================= DISTORTED SVG CAPTCHA GENERATOR =================

# Avoid ambiguous characters (0/O, 1/I/L) for better readability
CAPTCHA_ALPHABET = "ABCDEFGHJKMNPQRSTUVWXYZ23456789"


def generate_captcha_challenge(length: int = 6) -> Tuple[str, str]:
    """
    Generates a random CAPTCHA string and a distorted SVG image encoded as
    a base64 data URI.
    """
    code = "".join(secrets.choice(CAPTCHA_ALPHABET) for _ in range(length))
    width = 230
    height = 72

    colors = ["#0f172a", "#0369a1", "#0f766e", "#7c2d12", "#4338ca", "#be123c"]
    noise_elements = []

    # Background interference lines
    for _ in range(7):
        x1 = secrets.randbelow(width)
        y1 = secrets.randbelow(height)
        x2 = secrets.randbelow(width)
        y2 = secrets.randbelow(height)
        stroke = secrets.choice(["#94a3b8", "#cbd5e1", "#7dd3fc", "#99f6e4"])
        stroke_w = 1 + secrets.randbelow(2)
        noise_elements.append(
            f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{stroke}" stroke-width="{stroke_w}" opacity="0.85"/>'
        )

    # Background noise dots
    for _ in range(30):
        cx = secrets.randbelow(width)
        cy = secrets.randbelow(height)
        r = 1 + secrets.randbelow(2)
        fill = secrets.choice(["#64748b", "#94a3b8", "#0284c7"])
        noise_elements.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" opacity="0.5"/>')

    # Render each character with random offset, rotation, and color
    char_elements = []
    start_x = 22
    step_x = 32
    for idx, ch in enumerate(code):
        x = start_x + idx * step_x + (secrets.randbelow(7) - 3)
        y = 46 + (secrets.randbelow(13) - 6)
        angle = secrets.randbelow(41) - 20  # -20 to +20 deg
        font_size = 26 + secrets.randbelow(7)
        color = secrets.choice(colors)
        char_elements.append(
            f'<text x="{x}" y="{y}" fill="{color}" font-family="monospace, sans-serif" '
            f'font-size="{font_size}" font-weight="bold" '
            f'transform="rotate({angle} {x} {y})">{ch}</text>'
        )

    # Foreground strike-through wave line
    curve_y1 = 20 + secrets.randbelow(30)
    curve_y2 = 20 + secrets.randbelow(30)
    fg_line = (
        f'<path d="M 5 {curve_y1} Q {width // 2} {curve_y2} {width - 5} {40}" '
        f'stroke="#475569" stroke-width="1.5" fill="none" opacity="0.55"/>'
    )

    svg = (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">'
        f'<rect width="100%" height="100%" rx="8" fill="#f1f5f9"/>'
        f'{"".join(noise_elements)}'
        f'{"".join(char_elements)}'
        f'{fg_line}'
        f'</svg>'
    )
    b64_svg = base64.b64encode(svg.encode("utf-8")).decode("utf-8")
    return code, f"data:image/svg+xml;base64,{b64_svg}"


# ================= TOTP AUTHENTICATOR APP (RFC 6238) =================

def generate_totp_secret() -> str:
    """Generates a cryptographically random Base32 TOTP secret."""
    return pyotp.random_base32()


def generate_totp_qr(secret: str, account_name: str, issuer: str = "PathoCare Lab") -> Tuple[str, str]:
    """
    Generates an otpauth:// provisioning URI and a base64 SVG QR code data URI
    for Google Authenticator, Microsoft Authenticator, Authy, etc.
    """
    uri = pyotp.TOTP(secret).provisioning_uri(name=account_name, issuer_name=issuer)
    qr = qrcode.QRCode(
        version=None,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
        image_factory=qrcode.image.svg.SvgPathImage,
    )
    qr.add_data(uri)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#0f172a", back_color="#ffffff")
    buf = io.BytesIO()
    img.save(buf)
    b64_qr = base64.b64encode(buf.getvalue()).decode("utf-8")
    return uri, f"data:image/svg+xml;base64,{b64_qr}"


def verify_totp_code(secret: str, code: str) -> bool:
    """
    Verifies a 6-digit TOTP code against the stored Base32 secret.
    Allows +/- 1 time step (30s) for minor clock skew.
    """
    if not secret or not code:
        return False
    clean_code = code.strip().replace(" ", "")
    if not (len(clean_code) == 6 and clean_code.isdigit()):
        return False
    return bool(pyotp.TOTP(secret).verify(clean_code, valid_window=1))


