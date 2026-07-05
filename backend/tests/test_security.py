"""Unit tests for password hashing and JWT handling."""

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_password_hash_roundtrip():
    hashed = hash_password("s3cret-password")
    assert hashed != "s3cret-password"
    assert verify_password("s3cret-password", hashed)
    assert not verify_password("wrong", hashed)


def test_hashes_are_salted():
    assert hash_password("same") != hash_password("same")


def test_verify_handles_garbage():
    assert not verify_password("x", "not-a-valid-hash")


def test_jwt_roundtrip():
    token = create_access_token("user@example.com", role="operator")
    payload = decode_access_token(token)
    assert payload is not None
    assert payload["sub"] == "user@example.com"
    assert payload["role"] == "operator"


def test_jwt_rejects_tampered():
    token = create_access_token("user@example.com")
    assert decode_access_token(token + "x") is None
