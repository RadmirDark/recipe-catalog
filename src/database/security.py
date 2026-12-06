"""Security hashing helpers shared across seeding and authentication."""
import hashlib
import secrets
from typing import Tuple


def hash_secret(secret: str, salt: str = "") -> Tuple[str, str]:
    """Hash a password or security answer using PBKDF2-HMAC-SHA256."""
    used_salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256",
        secret.encode("utf-8"),
        used_salt.encode("utf-8"),
        100_000,
    ).hex()
    return digest, used_salt


def verify_secret(secret: str, expected_hash: str, salt: str) -> bool:
    """Verify a plaintext secret against its stored PBKDF2 hash and salt."""
    computed, _ = hash_secret(secret, salt)
    return secrets.compare_digest(computed, expected_hash)
