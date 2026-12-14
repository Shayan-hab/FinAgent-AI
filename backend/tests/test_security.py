"""Unit tests for password hashing and JWT."""

from uuid import uuid4

from app.core.security import (
    create_access_token,
    create_refresh_token,
    hash_password,
    parse_token,
    verify_password,
)


def test_password_hash_roundtrip() -> None:
    hashed = hash_password("ChangeMeAdmin123!")
    assert hashed != "ChangeMeAdmin123!"
    assert verify_password("ChangeMeAdmin123!", hashed)
    assert not verify_password("wrong-password", hashed)


def test_access_token_claims() -> None:
    user_id = uuid4()
    token = create_access_token(user_id=user_id, role="admin", email="admin@example.com")
    payload = parse_token(token, expected_type="access")
    assert payload["sub"] == str(user_id)
    assert payload["role"] == "admin"
    assert payload["email"] == "admin@example.com"


def test_refresh_token_type() -> None:
    user_id = uuid4()
    token = create_refresh_token(user_id=user_id)
    payload = parse_token(token, expected_type="refresh")
    assert payload["sub"] == str(user_id)
    assert payload["type"] == "refresh"
