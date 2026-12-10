import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.models.database import Base
from app.services.auth_service import (
    AccountAlreadyExistsError,
    authenticate_user,
    create_account,
    verify_password,
)


@pytest.fixture
def auth_db():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    session = sessionmaker(bind=engine)()
    try:
        yield session
    finally:
        session.close()
        engine.dispose()


def test_account_creation_normalizes_email_and_hashes_password(auth_db):
    user = create_account(
        auth_db,
        "Test Candidate",
        "Candidate@Example.com",
        "correct horse battery",
    )

    assert user.email == "candidate@example.com"
    assert user.password_hash != "correct horse battery"
    assert verify_password("correct horse battery", user.password_hash)
    assert authenticate_user(auth_db, "CANDIDATE@example.com", "correct horse battery") == user
    assert authenticate_user(auth_db, user.email, "incorrect password") is None


def test_duplicate_email_is_rejected_case_insensitively(auth_db):
    create_account(auth_db, "First Person", "same@example.com", "correct horse battery")

    with pytest.raises(AccountAlreadyExistsError):
        create_account(auth_db, "Second Person", "SAME@example.com", "another strong password")


def test_account_creation_rejects_short_password(auth_db):
    with pytest.raises(ValueError, match="between 8 and 128"):
        create_account(auth_db, "Test Candidate", "candidate@example.com", "short")
