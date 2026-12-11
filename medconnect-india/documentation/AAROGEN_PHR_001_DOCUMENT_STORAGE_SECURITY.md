# AAROGEN PHR-001 — Document Storage Security

Implemented in `backend/app/phr/storage.py`:
- **Allowlist & Magic-Byte Signature Validation:** Restricts uploads to `application/pdf` (`%PDF-`), `image/jpeg` (`\xff\xd8\xff`), and `image/png` (`\x89PNG\r\n\x1a\n`), max `10 MB`.
- **Malware Scanning Hook:** `run_malware_scan()` rejects EICAR signatures and supports external AV scanner callbacks.
- **Encryption at Rest & Random Keys:** Generates a fresh 256-bit AES-GCM DEK per object (`generate_symmetric_dek`), encrypts with `encrypt_aes_gcm`, wraps the DEK with `wrap_tenant_dek(..., str(patient_id))`, and writes to a non-guessable key (`{patient_id}/{48-hex}.enc`).
- **Integrity & Path-Traversal Guard:** `load_and_verify_phr_object()` resolves against `PHR_STORAGE_ROOT` and verifies SHA-256 digest (`409` on mismatch).
- **Short-Lived Authorized Access:** `create_short_lived_download_token()` / `verify_short_lived_download_token()` bind an HMAC-SHA256 token to `document_id`, `actor_user_id`, and a 60-second expiry. Responses set `Cache-Control: no-store`.
