import base64
import hashlib
import os
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional
import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError

from app.core.config import settings
from app.core.logging import logger

# Initialize Argon2id password hasher with production-grade parameters
password_hasher = PasswordHasher(
    time_cost=2,
    memory_cost=65536,  # 64 MB
    parallelism=4,
    hash_len=32,
    salt_len=16
)


def hash_password(password: str) -> str:
    """Hashes a plaintext password using Argon2id."""
    return password_hasher.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against an Argon2id hash."""
    try:
        return password_hasher.verify(hashed_password, plain_password)
    except (VerifyMismatchError, InvalidHashError):
        return False
    except Exception as exc:
        logger.error("Unexpected error during password verification: %s", str(exc))
        return False


def password_needs_rehash(hashed_password: str) -> bool:
    """Returns True if an Argon2id hash should be upgraded to current parameters."""
    try:
        return password_hasher.check_needs_rehash(hashed_password)
    except Exception:
        return False


def generate_secure_token(nbytes: int = 32) -> str:
    """Generates an opaque, cryptographically random url-safe token."""
    return secrets.token_urlsafe(nbytes)


def hash_token(token: str) -> str:
    """Computes SHA-256 digest of an opaque token for safe database indexing."""
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def create_access_token(
    subject: str,
    claims: Optional[Dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None
) -> str:
    """Generates a signed JWT access token with strict expiration."""
    now = datetime.now(timezone.utc)
    if expires_delta:
        expire = now + expires_delta
    else:
        # Default short-lived access token: 15 minutes
        expire = now + timedelta(minutes=15)

    payload: Dict[str, Any] = {
        "sub": subject,
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "type": "access",
        "jti": secrets.token_hex(16)
    }
    if claims:
        payload.update(claims)

    encoded_jwt = jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return encoded_jwt


def decode_access_token(token: str) -> Optional[Dict[str, Any]]:
    """Decodes and validates a signed JWT access token."""
    try:
        payload = jwt.decode(
            token,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
            options={"require": ["exp", "sub", "iat"]}
        )
        if payload.get("type") != "access" or payload.get("iss") is not None or payload.get("aud") is not None:
            return None
        return payload
    except (jwt.PyJWTError, Exception):
        return None


def extract_client_ip(request: Any) -> str:
    """Extracts client IP address safely without trusting unverified forwarding headers.
    
    Security Guarantee:
    - Never blindly trusts X-Forwarded-For or X-Real-IP from untrusted direct peers.
    - If direct peer (request.client.host) is NOT in settings.TRUSTED_PROXIES, returns request.client.host
      directly, preventing spoofing by untrusted clients.
    - If direct peer IS a trusted reverse proxy, safely traverses X-Forwarded-For to find the client IP.
    - Handles IPv4 ('127.0.0.1') and IPv6 ('::1', '2001:db8::1') uniformly.
    """
    if not request or not hasattr(request, "client") or not request.client:
        return "unknown"

    peer_ip = request.client.host
    if not peer_ip:
        return "unknown"

    trusted_proxies = getattr(settings, "TRUSTED_PROXIES", ["127.0.0.1", "::1"])
    if peer_ip in trusted_proxies and hasattr(request, "headers"):
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            ips = [ip.strip() for ip in forwarded.split(",") if ip.strip()]
            for address in reversed(ips):
                if address not in trusted_proxies:
                    return address
            if ips:
                return ips[0]
        real_ip = request.headers.get("x-real-ip")
        if real_ip and real_ip.strip():
            return real_ip.strip()

    return peer_ip
