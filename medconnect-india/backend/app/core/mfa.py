"""RFC 6238 TOTP and recovery-code MFA utilities for privileged AAROGEN accounts."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import struct
import time
from typing import Iterable
from urllib.parse import quote

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import settings

TOTP_PERIOD_SECONDS = 30
TOTP_DIGITS = 6
MFA_MAX_ATTEMPTS = 5


def _mfa_kek() -> bytes:
    return hashlib.sha256(("aarogen-mfa-secret-v1:" + settings.SECRET_KEY).encode("utf-8")).digest()


def encrypt_totp_secret(secret_b32: str) -> str:
    nonce = os.urandom(12)
    ct = AESGCM(_mfa_kek()).encrypt(nonce, secret_b32.encode("ascii"), b"aarogen-totp-secret-v1")
    return base64.b64encode(nonce + ct).decode("ascii")


def decrypt_totp_secret(blob_b64: str) -> str:
    raw = base64.b64decode(blob_b64)
    nonce, ct = raw[:12], raw[12:]
    return AESGCM(_mfa_kek()).decrypt(nonce, ct, b"aarogen-totp-secret-v1").decode("ascii")


def generate_totp_secret() -> str:
    return base64.b32encode(os.urandom(20)).decode("ascii").rstrip("=")


def build_otpauth_uri(email: str, secret_b32: str, issuer: str = "AAROGEN") -> str:
    label = quote(f"{issuer}:{email}")
    return f"otpauth://totp/{label}?secret={secret_b32}&issuer={quote(issuer)}&digits={TOTP_DIGITS}&period={TOTP_PERIOD_SECONDS}"


def _totp_at_step(secret_b32: str, step: int) -> str:
    padded = secret_b32.upper() + "=" * ((8 - len(secret_b32) % 8) % 8)
    key = base64.b32decode(padded, casefold=True)
    msg = struct.pack(">Q", step)
    digest = hmac.new(key, msg, hashlib.sha1).digest()
    offset = digest[-1] & 0x0F
    code_int = (struct.unpack(">I", digest[offset : offset + 4])[0] & 0x7FFFFFFF) % (10**TOTP_DIGITS)
    return str(code_int).zfill(TOTP_DIGITS)


def verify_totp_code(
    secret_b32: str,
    code: str,
    *,
    last_used_step: int | None = None,
    now_ts: float | None = None,
    window: int = 1,
) -> int | None:
    """Verifies a 6-digit TOTP code and returns the matched time-step (enforcing replay prevention)."""
    clean = code.strip()
    if len(clean) != TOTP_DIGITS or not clean.isdigit():
        return None
    ts = time.time() if now_ts is None else now_ts
    current_step = int(ts // TOTP_PERIOD_SECONDS)
    for delta in range(-window, window + 1):
        step = current_step + delta
        if last_used_step is not None and step <= last_used_step:
            continue
        if hmac.compare_digest(_totp_at_step(secret_b32, step), clean):
            return step
    return None


def generate_recovery_codes(count: int = 8) -> list[str]:
    return [f"{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}-{secrets.token_hex(2).upper()}" for _ in range(count)]


def hash_recovery_code(code: str) -> str:
    norm = code.strip().upper()
    return hmac.new(settings.OTP_PEPPER.encode("utf-8"), norm.encode("utf-8"), hashlib.sha256).hexdigest()


def consume_recovery_code(code: str, stored_hashes: Iterable[str]) -> tuple[bool, list[str]]:
    candidate = hash_recovery_code(code)
    remaining: list[str] = []
    matched = False
    for h in stored_hashes:
        if not matched and hmac.compare_digest(h, candidate):
            matched = True
            continue
        remaining.append(h)
    return matched, remaining
