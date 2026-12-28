"""API keys and passwords."""

import hashlib
import secrets

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

_hasher = PasswordHasher()


def new_api_key() -> str:
    return "sk_" + secrets.token_urlsafe(32)


def new_widget_key() -> str:
    return "pk_" + secrets.token_urlsafe(32)


def new_session_token() -> str:
    return "st_" + secrets.token_urlsafe(32)


def hash_api_key(key: str) -> str:
    # API keys are long random strings, so a fast hash is enough (unlike passwords).
    return hashlib.sha256(key.encode()).hexdigest()


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_password(password_hash: str, password: str) -> bool:
    try:
        return _hasher.verify(password_hash, password)
    except (VerifyMismatchError, InvalidHashError):
        return False
