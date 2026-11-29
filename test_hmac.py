"""Standalone verification script for HMAC-SHA256 request verification middleware."""

import hashlib
import hmac
import json
import os
import time

import requests
from dotenv import load_dotenv

ENV_PATH = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=ENV_PATH)

BASE_URL = "http://127.0.0.1:8000"
ENDPOINT = f"{BASE_URL}/api/admin/login"
HMAC_SECRET = os.getenv("HMAC_SECRET", "")

if not HMAC_SECRET:
    raise RuntimeError("HMAC_SECRET not found in .env")


def sign_payload(secret: str, timestamp: int, raw_body: bytes) -> str:
    message = f"{timestamp}.".encode("utf-8") + raw_body
    return hmac.new(secret.encode("utf-8"), message, hashlib.sha256).hexdigest()


def run_tests():
    # 1. Validly signed request (should pass middleware)
    ts_valid = int(time.time())
    body_valid = json.dumps({"username": "admin", "password": "wrong-password"}).encode("utf-8")
    sig_valid = sign_payload(HMAC_SECRET, ts_valid, body_valid)

    r1 = requests.post(
        ENDPOINT,
        data=body_valid,
        headers={
            "Content-Type": "application/json",
            "X-Timestamp": str(ts_valid),
            "X-Signature": sig_valid,
        },
        timeout=5,
    )
    print(f"[1] Validly signed request -> HTTP {r1.status_code}: {r1.json()}")
    # Middleware must NOT reject with HMAC errors
    detail_1 = r1.json().get("detail", "")
    assert detail_1 not in {"Missing HMAC headers", "Request timestamp expired", "Invalid HMAC signature"}, (
        f"Middleware unexpectedly rejected valid request: {r1.text}"
    )

    # 2. Tampered request (body modified after signing -> must return 403)
    ts_tampered = int(time.time())
    original_body = json.dumps({"username": "admin", "password": "admin123"}).encode("utf-8")
    tampered_body = json.dumps({"username": "admin", "password": "hacked"}).encode("utf-8")
    sig_tampered = sign_payload(HMAC_SECRET, ts_tampered, original_body)

    r2 = requests.post(
        ENDPOINT,
        data=tampered_body,
        headers={
            "Content-Type": "application/json",
            "X-Timestamp": str(ts_tampered),
            "X-Signature": sig_tampered,
        },
        timeout=5,
    )
    print(f"[2] Tampered body request  -> HTTP {r2.status_code}: {r2.json()}")
    assert r2.status_code == 403, f"Expected 403, got {r2.status_code}"

    # 3. Replayed request (timestamp 120 seconds in the past -> must return 401)
    ts_old = int(time.time()) - 120
    body_old = json.dumps({"username": "admin", "password": "admin123"}).encode("utf-8")
    sig_old = sign_payload(HMAC_SECRET, ts_old, body_old)

    r3 = requests.post(
        ENDPOINT,
        data=body_old,
        headers={
            "Content-Type": "application/json",
            "X-Timestamp": str(ts_old),
            "X-Signature": sig_old,
        },
        timeout=5,
    )
    print(f"[3] Replayed (-120s) req   -> HTTP {r3.status_code}: {r3.json()}")
    assert r3.status_code == 401, f"Expected 401, got {r3.status_code}"

    print("\nALL HMAC TESTS PASSED!")


if __name__ == "__main__":
    run_tests()
