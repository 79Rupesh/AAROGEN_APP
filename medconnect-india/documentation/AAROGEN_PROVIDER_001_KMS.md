# AAROGEN PROVIDER-001 KMS

- **Implementation:** `backend/app/phr/kms.py` (`ManagedKMS`, `TenantKeys`).
- **Cryptographic Boundaries:** Server-side envelope DEKs are wrapped/unwrapped with `EncryptionContext={"vault2": context}` and immutable versioned `TenantKeys`. Patient-held X25519 private keys and Pathologist Ed25519 signing keys are never transferred to cloud KMS. No universal recovery key exists.
- **Live Status:** **BLOCKED** (no live AWS/Cloud KMS key custody provisioned).
