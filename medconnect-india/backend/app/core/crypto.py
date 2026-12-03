import base64
import hashlib
import hmac
import os
import secrets
from typing import Dict, Optional, Tuple
from cryptography.hazmat.primitives.asymmetric import ed25519, x25519
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.hkdf import HKDF
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.serialization import (
    Encoding,
    PublicFormat,
    PrivateFormat,
    NoEncryption,
)

from app.core.config import settings


def compute_blind_index(value: str, salt_pepper: str = "") -> str:
    """Computes a deterministic, one-way HMAC-SHA256 blind index for exact search lookups."""
    clean_val = value.strip().lower()
    secret = (salt_pepper or settings.SECRET_KEY).encode("utf-8")
    return hmac.new(secret, clean_val.encode("utf-8"), hashlib.sha256).hexdigest()


def generate_symmetric_dek() -> bytes:
    """Generates a random 256-bit AES-GCM Data Encryption Key (DEK)."""
    return AESGCM.generate_key(bit_length=256)


def encrypt_aes_gcm(plaintext: bytes, key: bytes, aad: Optional[bytes] = None) -> Dict[str, str]:
    """Encrypts plaintext with AES-256-GCM returning base64 encoded ciphertext and 96-bit nonce."""
    aesgcm = AESGCM(key)
    nonce = os.urandom(12)  # 96-bit nonce
    ciphertext = aesgcm.encrypt(nonce, plaintext, aad)
    return {
        "ciphertext": base64.b64encode(ciphertext).decode("ascii"),
        "nonce": base64.b64encode(nonce).decode("ascii"),
    }


def decrypt_aes_gcm(ciphertext_b64: str, nonce_b64: str, key: bytes, aad: Optional[bytes] = None) -> bytes:
    """Decrypts AES-256-GCM ciphertext using provided nonce and 256-bit key."""
    aesgcm = AESGCM(key)
    ciphertext = base64.b64decode(ciphertext_b64)
    nonce = base64.b64decode(nonce_b64)
    return aesgcm.decrypt(nonce, ciphertext, aad)


def generate_x25519_keypair() -> Tuple[bytes, bytes]:
    """Generates an X25519 key exchange pair (private_raw, public_raw)."""
    private_key = x25519.X25519PrivateKey.generate()
    public_key = private_key.public_key()
    priv_bytes = private_key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_bytes = public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv_bytes, pub_bytes


def generate_ed25519_keypair() -> Tuple[bytes, bytes]:
    """Generates an Ed25519 digital signature key pair (private_raw, public_raw)."""
    private_key = ed25519.Ed25519PrivateKey.generate()
    public_key = private_key.public_key()
    priv_bytes = private_key.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())
    pub_bytes = public_key.public_bytes(Encoding.Raw, PublicFormat.Raw)
    return priv_bytes, pub_bytes


def wrap_dek_for_recipient(
    dek: bytes,
    recipient_public_raw: bytes,
    aad: Optional[bytes] = None,
) -> Dict[str, str]:
    """Wraps symmetric DEK for a recipient using ephemeral ECDH (X25519) + HKDF + AES-GCM."""
    recipient_pub = x25519.X25519PublicKey.from_public_bytes(recipient_public_raw)
    ephemeral_priv = x25519.X25519PrivateKey.generate()
    ephemeral_pub = ephemeral_priv.public_key()
    
    shared_key = ephemeral_priv.exchange(recipient_pub)
    
    derived_kek = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b"medconnect-dek-encapsulation"
    ).derive(shared_key)
    
    encrypted = encrypt_aes_gcm(dek, derived_kek, aad=aad)
    ephemeral_pub_bytes = ephemeral_pub.public_bytes(Encoding.Raw, PublicFormat.Raw)
    
    return {
        "encrypted_dek": encrypted["ciphertext"],
        "nonce": encrypted["nonce"],
        "ephemeral_public_key": base64.b64encode(ephemeral_pub_bytes).decode("ascii"),
    }


def unwrap_dek(
    encrypted_dek_b64: str,
    nonce_b64: str,
    ephemeral_public_b64: str,
    recipient_private_raw: bytes,
    aad: Optional[bytes] = None,
) -> bytes:
    """Unwraps an encrypted DEK using recipient's X25519 private key and ephemeral public key."""
    recipient_priv = x25519.X25519PrivateKey.from_private_bytes(recipient_private_raw)
    ephemeral_pub_bytes = base64.b64decode(ephemeral_public_b64)
    ephemeral_pub = x25519.X25519PublicKey.from_public_bytes(ephemeral_pub_bytes)
    
    shared_key = recipient_priv.exchange(ephemeral_pub)
    derived_kek = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=None,
        info=b"medconnect-dek-encapsulation"
    ).derive(shared_key)
    
    return decrypt_aes_gcm(encrypted_dek_b64, nonce_b64, derived_kek, aad=aad)


def compute_x25519_fingerprint(public_raw: bytes) -> str:
    """Returns canonical colon-separated SHA-256 fingerprint of a 32-byte X25519 public key."""
    digest = hashlib.sha256(public_raw).hexdigest().upper()
    return ":".join(digest[i:i + 4] for i in range(0, 32, 4))


def build_doctor_capsule_aad(
    consent_id: object,
    global_patient_id: object,
    doctor_user_id: object,
    report_id: object,
    doctor_key_version: int,
    doctor_key_fingerprint: str,
) -> str:
    """Builds canonical AES-GCM AAD binding a doctor key capsule to its exact authorization context."""
    return (
        f"medconnect:v1:consent={consent_id}:patient={global_patient_id}:"
        f"doctor={doctor_user_id}:report={report_id}:dkey_ver={doctor_key_version}:"
        f"dkey_fp={doctor_key_fingerprint}"
    )


def compute_doctor_key_pop_mac(
    private_raw: bytes,
    peer_public_raw: bytes,
    user_id: object,
    doctor_public_b64: str,
    challenge_nonce_b64: str,
) -> str:
    """Computes X25519 ECDH Proof-of-Possession HMAC-SHA256 MAC for doctor key enrollment."""
    priv = x25519.X25519PrivateKey.from_private_bytes(private_raw)
    peer_pub = x25519.X25519PublicKey.from_public_bytes(peer_public_raw)
    shared = priv.exchange(peer_pub)
    nonce_bytes = base64.b64decode(challenge_nonce_b64)
    pop_key = HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=nonce_bytes,
        info=b"medconnect-doctor-key-pop",
    ).derive(shared)
    msg = f"enroll:{user_id}:{doctor_public_b64}:{challenge_nonce_b64}".encode("utf-8")
    return base64.b64encode(hmac.new(pop_key, msg, hashlib.sha256).digest()).decode("ascii")


def sign_report_ed25519(data: bytes, private_raw: bytes) -> str:
    """Signs clinical data or PDF hash with Pathologist's Ed25519 private key."""
    priv = ed25519.Ed25519PrivateKey.from_private_bytes(private_raw)
    signature = priv.sign(data)
    return base64.b64encode(signature).decode("ascii")


def verify_report_ed25519(data: bytes, signature_b64: str, public_raw: bytes) -> bool:
    """Verifies an Ed25519 digital signature against report content."""
    try:
        pub = ed25519.Ed25519PublicKey.from_public_bytes(public_raw)
        signature = base64.b64decode(signature_b64)
        pub.verify(signature, data)
        return True
    except Exception:
        return False


CURRENT_TENANT_KEK_VERSION = 1


def derive_tenant_kek(tenant_id: object, key_version: int = CURRENT_TENANT_KEK_VERSION) -> bytes:
    """Derives a 256-bit versioned tenant-scoped Key Encryption Key (KEK) from master SECRET_KEY."""
    if key_version < 1:
        raise ValueError("Invalid tenant KEK version")
    return HKDF(
        algorithm=hashes.SHA256(),
        length=32,
        salt=str(tenant_id).encode("utf-8"),
        info=f"medconnect-tenant-demographic-kek-v{key_version}".encode("utf-8")
    ).derive(settings.SECRET_KEY.encode("utf-8"))


def wrap_tenant_dek(dek: bytes, tenant_id: object, key_version: int = CURRENT_TENANT_KEK_VERSION) -> Dict[str, object]:
    """Wraps a demographic DEK with the versioned tenant-scoped KEK so DEKs are never discarded."""
    kek = derive_tenant_kek(tenant_id, key_version=key_version)
    enc = encrypt_aes_gcm(dek, kek)
    return {
        "version": key_version,
        "ciphertext": enc["ciphertext"],
        "nonce": enc["nonce"],
    }


def unwrap_tenant_dek(wrapped: Dict[str, object], tenant_id: object) -> bytes:
    """Unwraps a tenant-wrapped demographic DEK using its recorded key version (supports rotation)."""
    if not wrapped or "ciphertext" not in wrapped or "nonce" not in wrapped:
        raise ValueError("Malformed wrapped DEK capsule")
    key_version = int(wrapped.get("version", 1))
    kek = derive_tenant_kek(tenant_id, key_version=key_version)
    return decrypt_aes_gcm(str(wrapped["ciphertext"]), str(wrapped["nonce"]), kek)
