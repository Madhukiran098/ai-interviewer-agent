"""Local account creation and password verification."""

import base64
import hashlib
import hmac
import re
import secrets

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models.database import User


_PASSWORD_ITERATIONS = 600_000
_MIN_PASSWORD_LENGTH = 8
_MAX_PASSWORD_LENGTH = 128
_EMAIL_PATTERN = re.compile(
    r"^[A-Z0-9.!#$%&'*+/=?^_`{|}~-]+@"
    r"[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?"
    r"(?:\.[A-Z0-9](?:[A-Z0-9-]{0,61}[A-Z0-9])?)+$",
    re.IGNORECASE,
)


class AccountAlreadyExistsError(ValueError):
    """Raised when an account already uses the requested email."""


def normalize_email(email: str) -> str:
    normalized = email.strip().casefold()
    if len(normalized) > 254 or not _EMAIL_PATTERN.fullmatch(normalized):
        raise ValueError("Enter a valid email address.")
    return normalized


def hash_password(password: str) -> str:
    if not _MIN_PASSWORD_LENGTH <= len(password) <= _MAX_PASSWORD_LENGTH:
        raise ValueError(
            f"Password must be between {_MIN_PASSWORD_LENGTH} and {_MAX_PASSWORD_LENGTH} characters."
        )
    salt = secrets.token_bytes(16)
    digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, _PASSWORD_ITERATIONS
    )
    return "$".join(
        (
            "pbkdf2_sha256",
            str(_PASSWORD_ITERATIONS),
            base64.urlsafe_b64encode(salt).decode("ascii"),
            base64.urlsafe_b64encode(digest).decode("ascii"),
        )
    )


def verify_password(password: str, stored_hash: str) -> bool:
    if len(password) > _MAX_PASSWORD_LENGTH:
        return False
    try:
        algorithm, rounds_text, salt_text, digest_text = stored_hash.split("$")
        rounds = int(rounds_text)
        if algorithm != "pbkdf2_sha256" or not 100_000 <= rounds <= 1_000_000:
            return False
        salt = base64.urlsafe_b64decode(salt_text.encode("ascii"))
        expected_digest = base64.urlsafe_b64decode(digest_text.encode("ascii"))
    except (ValueError, UnicodeError):
        return False
    actual_digest = hashlib.pbkdf2_hmac(
        "sha256", password.encode("utf-8"), salt, rounds
    )
    return hmac.compare_digest(actual_digest, expected_digest)


_DUMMY_PASSWORD_HASH = hash_password("unknown-account-password")


def create_account(db: Session, full_name: str, email: str, password: str) -> User:
    name = full_name.strip()
    if not name or len(name) > 100:
        raise ValueError("Enter your name (up to 100 characters).")
    normalized_email = normalize_email(email)
    password_hash = hash_password(password)
    user = User(
        full_name=name,
        email=normalized_email,
        password_hash=password_hash,
    )
    db.add(user)
    try:
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise AccountAlreadyExistsError(
            "An account with this email already exists. Please log in instead."
        ) from exc
    db.refresh(user)
    return user


def authenticate_user(db: Session, email: str, password: str) -> User | None:
    try:
        normalized_email = normalize_email(email)
    except ValueError:
        return None
    user = db.query(User).filter(User.email == normalized_email).first()
    stored_hash = user.password_hash if user else _DUMMY_PASSWORD_HASH
    password_matches = verify_password(password, stored_hash)
    if user and password_matches:
        return user
    return None
