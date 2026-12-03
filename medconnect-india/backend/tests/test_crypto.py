import pytest
from app.core.crypto import (
    generate_symmetric_dek,
    encrypt_aes_gcm,
    decrypt_aes_gcm,
    generate_x25519_keypair,
    wrap_dek_for_recipient,
    unwrap_dek,
    generate_ed25519_keypair,
    sign_report_ed25519,
    verify_report_ed25519,
    compute_blind_index,
)


def test_aes_gcm_encryption_and_decryption():
    dek = generate_symmetric_dek()
    original_plaintext = b"Patient Hemoglobin: 14.2 g/dL. No clinical abnormalities."
    
    enc = encrypt_aes_gcm(original_plaintext, dek)
    assert "ciphertext" in enc
    assert "nonce" in enc
    assert enc["ciphertext"] != original_plaintext.decode("latin-1")
    
    decrypted = decrypt_aes_gcm(enc["ciphertext"], enc["nonce"], dek)
    assert decrypted == original_plaintext


def test_x25519_dek_encapsulation_and_decapsulation():
    dek = generate_symmetric_dek()
    recipient_priv, recipient_pub = generate_x25519_keypair()
    
    # Wrap DEK for recipient using their public key
    capsule = wrap_dek_for_recipient(dek, recipient_pub)
    assert "encrypted_dek" in capsule
    assert "nonce" in capsule
    assert "ephemeral_public_key" in capsule
    
    # Recipient unwraps DEK using their private key
    unwrapped_dek = unwrap_dek(
        capsule["encrypted_dek"],
        capsule["nonce"],
        capsule["ephemeral_public_key"],
        recipient_priv
    )
    assert unwrapped_dek == dek


def test_ed25519_digital_signature_certification():
    pathologist_priv, pathologist_pub = generate_ed25519_keypair()
    report_sha256 = b"e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    
    signature_b64 = sign_report_ed25519(report_sha256, pathologist_priv)
    assert len(signature_b64) > 0
    
    # Verify with valid public key
    is_valid = verify_report_ed25519(report_sha256, signature_b64, pathologist_pub)
    assert is_valid is True
    
    # Verification fails if data is tampered
    tampered_data = b"tampered_report_hash_content_00000000000000000000000000000000000"
    is_tampered_valid = verify_report_ed25519(tampered_data, signature_b64, pathologist_pub)
    assert is_tampered_valid is False


def test_blind_indexing_determinism_and_prevention_of_raw_search():
    phone1 = "+91 98765 43210"
    phone2 = "9876543210"  # Normalized
    idx1 = compute_blind_index(phone1)
    idx2 = compute_blind_index(phone2)
    
    assert len(idx1) == 64  # SHA-256 hex length
    assert idx1 != phone1   # Plaintext is not exposed
    assert idx1 != idx2     # Different inputs yield distinct hashes
    
    # Same input produces identical deterministic index
    assert compute_blind_index(phone1) == idx1
