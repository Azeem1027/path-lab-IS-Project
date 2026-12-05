"""Password hashing and verification utilities using Argon2id."""

from argon2 import PasswordHasher, Type
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError

ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,
    parallelism=4,
    hash_len=32,
    salt_len=16,
    type=Type.ID,
)


def hash_password(plain_password: str) -> str:
    """Hash a plaintext password with Argon2id and a unique 16-byte random salt."""
    return ph.hash(plain_password)


def verify_password(stored_hash: str, plain_password: str) -> bool:
    """Verify a plaintext password against a stored Argon2id hash in constant time."""
    if not stored_hash or not plain_password:
        return False
    try:
        return ph.verify(stored_hash, plain_password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        return False
