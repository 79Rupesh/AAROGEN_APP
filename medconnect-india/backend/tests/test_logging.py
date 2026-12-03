import pytest
from app.core.logging import redact_sensitive_text


def test_redact_phone_number():
    text = "Patient phone is +91 9876543210 and alternate is 8877665544"
    sanitized = redact_sensitive_text(text)
    assert "9876543210" not in sanitized
    assert "8877665544" not in sanitized
    assert "[REDACTED_PHONE]" in sanitized


def test_redact_aadhaar_number():
    text = "Aadhaar UID: 4567 8901 2345 registered to patient"
    sanitized = redact_sensitive_text(text)
    assert "4567 8901 2345" not in sanitized
    assert "[REDACTED_AADHAAR]" in sanitized


def test_redact_bearer_token():
    text = "Header Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.e30.t-IDcSemACt8x4iTMCda8Yhe3iZaWbvV5XKSTbuAn0M"
    sanitized = redact_sensitive_text(text)
    assert "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9" not in sanitized
    assert "[REDACTED_JWT]" in sanitized


def test_redact_password():
    text = '{"username": "dr_patel", "password": "SuperSecretPassword123"}'
    sanitized = redact_sensitive_text(text)
    assert "SuperSecretPassword123" not in sanitized
    assert "[REDACTED]" in sanitized
