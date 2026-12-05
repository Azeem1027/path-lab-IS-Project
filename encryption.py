"""AES-256-GCM field-level envelope encryption and SQLAlchemy TypeDecorator."""

import base64
import hashlib
import json
import os
from typing import Optional

from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from dotenv import load_dotenv
from sqlalchemy.types import Text, TypeDecorator

ENV_PATH = os.path.join(os.path.dirname(__file__), ".env")
load_dotenv(dotenv_path=ENV_PATH, override=False)


def _load_master_kek() -> bytes:
    """Load and validate the 32-byte (256-bit) Master KEK from MASTER_KEK."""
    raw_b64 = os.getenv("MASTER_KEK", "").strip()
    if not raw_b64:
        raise RuntimeError("MASTER_KEK is not set in environment or .env")
    try:
        kek = base64.b64decode(raw_b64, validate=True)
    except Exception as exc:
        raise RuntimeError("MASTER_KEK must be valid Base64") from exc
    if len(kek) != 32:
        raise RuntimeError(f"MASTER_KEK must decode to exactly 32 bytes (got {len(kek)})")
    return kek


_MASTER_KEK = _load_master_kek()


def hash_cnic(cnic: str) -> str:
    """Return deterministic SHA-256 hex digest of a normalized CNIC for exact-match lookups."""
    return hashlib.sha256(cnic.strip().encode("utf-8")).hexdigest()


def hash_email(email: str) -> str:
    """Return deterministic SHA-256 hex digest of a normalized email for exact-match lookups."""
    return hashlib.sha256(email.strip().lower().encode("utf-8")).hexdigest()


def encrypt_field(plaintext: str) -> str:
    """
    Encrypt plaintext using AES-256-GCM envelope encryption:
    - Generates a fresh 32-byte per-record DEK and 12-byte nonces.
    - Encrypts plaintext with the DEK, wraps the DEK with the Master KEK.
    - Returns a JSON envelope string.
    """
    dek = os.urandom(32)
    data_nonce = os.urandom(12)
    kek_nonce = os.urandom(12)

    ciphertext = AESGCM(dek).encrypt(data_nonce, plaintext.encode("utf-8"), None)
    wrapped_dek = AESGCM(_MASTER_KEK).encrypt(kek_nonce, dek, None)

    envelope = {
        "v": 1,
        "alg": "AES-256-GCM",
        "wrapped_dek": base64.b64encode(wrapped_dek).decode("ascii"),
        "kek_nonce": base64.b64encode(kek_nonce).decode("ascii"),
        "data_nonce": base64.b64encode(data_nonce).decode("ascii"),
        "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
    }
    return json.dumps(envelope, separators=(",", ":"))


def decrypt_field(envelope_json: str) -> str:
    """
    Unwrap the per-record DEK with the Master KEK and decrypt/authenticate the ciphertext.
    Raises cryptography.exceptions.InvalidTag if tampered.
    """
    envelope = json.loads(envelope_json)
    wrapped_dek = base64.b64decode(envelope["wrapped_dek"])
    kek_nonce = base64.b64decode(envelope["kek_nonce"])
    data_nonce = base64.b64decode(envelope["data_nonce"])
    ciphertext = base64.b64decode(envelope["ciphertext"])

    dek = AESGCM(_MASTER_KEK).decrypt(kek_nonce, wrapped_dek, None)
    plaintext_bytes = AESGCM(dek).decrypt(data_nonce, ciphertext, None)
    return plaintext_bytes.decode("utf-8")


class EncryptedString(TypeDecorator):
    """Transparent SQLAlchemy TypeDecorator for AES-256-GCM envelope-encrypted text columns."""

    impl = Text
    cache_ok = True

    def process_bind_param(self, value: Optional[str], dialect) -> Optional[str]:
        if value is None:
            return None
        return encrypt_field(str(value))

    def process_result_value(self, value: Optional[str], dialect) -> Optional[str]:
        if value is None:
            return None
        return decrypt_field(value)
