import base64
import hashlib
import hmac
import json
import re
import secrets
import time
import uuid
from pathlib import Path
from typing import Callable, Optional, Tuple
from fastapi import HTTPException, status

from app.core.config import settings
from app.core.crypto import (
    decrypt_aes_gcm,
    encrypt_aes_gcm,
    generate_symmetric_dek,
    unwrap_tenant_dek,
    wrap_tenant_dek,
)

PHR_STORAGE_ROOT = Path(__file__).resolve().parent.parent.parent / "data" / "phr_objects"

MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 MB
ALLOWED_MIME_SIGNATURES = {
    "application/pdf": (b"%PDF-",),
    "image/jpeg": (b"\xff\xd8\xff",),
    "image/png": (b"\x89PNG\r\n\x1a\n",),
}


def validate_upload_bytes(content_type: str, raw_bytes: bytes, limit: int = MAX_UPLOAD_BYTES) -> str:
    """Validates MIME allowlist, size limits, and file magic signature; returns SHA-256 hex digest."""
    ct = (content_type or "").lower().strip()
    if ct not in ALLOWED_MIME_SIGNATURES:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"Unsupported document content type '{content_type}'. Allowed: PDF, JPEG, PNG.",
        )
    if not raw_bytes or len(raw_bytes) > limit:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Document is empty or exceeds the configured size limit.",
        )
    if not any(raw_bytes.startswith(sig) for sig in ALLOWED_MIME_SIGNATURES[ct]):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="File signature does not match declared content type.",
        )
    return hashlib.sha256(raw_bytes).hexdigest()


def run_malware_scan(raw_bytes: bytes, scanner: Optional[Callable[[bytes], str]] = None) -> str:
    """Malware scanning integration point (rejects EICAR test pattern or infected hook result)."""
    if b"EICAR-STANDARD-ANTIVIRUS-TEST-FILE" in raw_bytes:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Malware signature detected.")
    if scanner is not None:
        outcome = scanner(raw_bytes)
        if outcome != "CLEAN":
            raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail="Malware scan blocked upload.")
    return "CLEAN" if scanner is not None else "UNAVAILABLE"


def store_encrypted_phr_object(patient_id: uuid.UUID, raw_bytes: bytes) -> Tuple[str, str, str, str]:
    """Encrypts raw document bytes with a fresh AES-256-GCM DEK and stores under a random non-guessable key.

    Returns (object_key, nonce_b64, wrapped_dek_b64, sha256_digest).
    """
    digest = hashlib.sha256(raw_bytes).hexdigest()
    dek = generate_symmetric_dek()
    enc = encrypt_aes_gcm(raw_bytes, dek)
    ct_b64 = enc["ciphertext"]
    nonce_b64 = enc["nonce"]
    wrapped_dek = json.dumps(wrap_tenant_dek(dek, str(patient_id)))

    object_key = f"{patient_id}/{secrets.token_hex(24)}.enc"
    target = (PHR_STORAGE_ROOT / object_key).resolve()
    target.parent.mkdir(parents=True, exist_ok=True)
    if PHR_STORAGE_ROOT.resolve() not in target.parents:
        raise HTTPException(status_code=500, detail="Invalid object storage path.")

    with open(target, "w", encoding="utf-8") as f:
        json.dump({"ciphertext": ct_b64, "nonce": nonce_b64, "sha256": digest}, f)

    return object_key, nonce_b64, wrapped_dek, digest


def load_and_verify_phr_object(patient_id: uuid.UUID, object_key: str, wrapped_dek_b64: str, expected_sha256: str, expected_nonce: str | None = None) -> bytes:
    """Loads, decrypts, and verifies SHA-256 digest of a stored PHR object with path-traversal protection."""
    if not re.fullmatch(rf"{patient_id}/[0-9a-f]{{48}}[.]enc", object_key):
        raise HTTPException(status_code=403, detail="Invalid object key.")
    target = (PHR_STORAGE_ROOT / object_key).resolve()
    root = (PHR_STORAGE_ROOT / str(patient_id)).resolve()
    try:
        target.relative_to(root)
    except ValueError:
        raise HTTPException(status_code=403, detail="Invalid object key.")

    if root.parent != PHR_STORAGE_ROOT.resolve():
        raise HTTPException(status_code=403, detail="Invalid patient directory.")
    if not target.exists() or not target.is_file():
        raise HTTPException(status_code=404, detail="Encrypted document object not found.")

    if target.stat().st_size > 2 * MAX_UPLOAD_BYTES:
        raise ValueError("Oversized legacy object")
    with open(target, "r", encoding="utf-8") as f:
        payload = json.load(f)

    if payload.get("sha256") != expected_sha256 or (expected_nonce and payload.get("nonce") != expected_nonce):
        raise ValueError("Legacy metadata mismatch")
    dek = unwrap_tenant_dek(json.loads(wrapped_dek_b64), str(patient_id))
    plaintext = decrypt_aes_gcm(payload["ciphertext"], payload["nonce"], dek)
    actual_digest = hashlib.sha256(plaintext).hexdigest()
    if not hmac.compare_digest(actual_digest, expected_sha256):
        raise HTTPException(status_code=409, detail="Document integrity verification failed (SHA-256 mismatch).")
    return plaintext


def create_short_lived_download_token(document_id: uuid.UUID, actor_user_id: uuid.UUID, ttl_seconds: int = 60) -> str:
    """Generates a short-lived HMAC-signed token bound to document_id and actor_user_id."""
    exp = int(time.time()) + ttl_seconds
    msg = f"{document_id}:{actor_user_id}:{exp}".encode("utf-8")
    sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(f"{document_id}:{actor_user_id}:{exp}:{sig}".encode("utf-8")).decode("ascii")


def verify_short_lived_download_token(token: str, document_id: uuid.UUID, actor_user_id: uuid.UUID) -> bool:
    try:
        raw = base64.urlsafe_b64decode(token.encode("ascii")).decode("utf-8")
        doc_s, actor_s, exp_s, sig = raw.split(":")
        if doc_s != str(document_id) or actor_s != str(actor_user_id) or int(exp_s) <= int(time.time()):
            return False
        expected = hmac.new(
            settings.SECRET_KEY.encode("utf-8"),
            f"{doc_s}:{actor_s}:{exp_s}".encode("utf-8"),
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(sig, expected)
    except Exception:
        return False
