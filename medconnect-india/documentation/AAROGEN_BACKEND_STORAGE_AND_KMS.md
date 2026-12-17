# AAROGEN BACKEND STORAGE AND KMS

## 1. Legacy & Encrypted Report Storage (`backend/app/services/storage.py`)

- Persists AES-256-GCM ciphertext, nonce, signer public key, and canonical signed payload in `data/reports/{report_id}.json`.
- Path traversal prevention enforces `file_path.relative_to(STORAGE_ROOT.resolve())`.

## 2. VAULT-002 KMS & Object Storage (`backend/app/phr/kms.py`, `object_store.py`)

- `ManagedKMS` wraps/unwraps 32-byte tenant DEKs via an injected HTTPS KMS client with `EncryptionContext={"vault2": context}` and versioned `TenantKeys`.
- Production KMS custody, S3 IAM prefix isolation, and live antivirus daemon readiness remain **BLOCKED** pending `PROVIDER-001` and infrastructure provisioning.
