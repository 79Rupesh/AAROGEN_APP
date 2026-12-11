# VAULT-002 architecture

The isolated PHR FastAPI application accepts synthetic patient uploads and authorized attachments to released provider records. A configured Vault supplies a tenant-scoped object store, a key manager and a scanner. Construction in a production environment is rejected. The production FastAPI and Nest routers have no mount for these operations.

## Custody and publication

1. The platform authentication dependency verifies the JWT and database session. The sandbox sets a transaction-local patient RLS context and verifies the source and actor. A verified doctor needs active consent and must be the source author to attach a prescription or discharge document. A laboratory publisher needs applicable consent and active membership at the issuing lab. The submitted lab PDF must match the indexed released report digest. Branch-specific lab delegation is deferred.
2. The upload request supplies a UUID in `Idempotency-Key`. Its scope is the patient and authenticated uploader. The sandbox validates the bounded body, media type and file signature, then asks the configured scanner for a verdict. A patient upload starts clinically unverified.
3. The sandbox reuses the PHR source, record, immutable version, document and access-log models. A single extra table in `phr_sandbox`, `vault_objects`, holds the KMS capsule, ciphertext digest, request fingerprint, retention data and transient encrypted upload. RLS covers all six patient-scoped tables. The source catalog is accessed through the patient-scoped record.
4. One database transaction stages ciphertext, metadata and the upload audit. A second transaction locks the intent, writes the same immutable ciphertext to its private object key and clears the staged bytes. An interruption leaves enough information to retry with the original request. A different request using the same idempotency key returns 409. A staged document cannot be downloaded.
5. A signed 60-second grant is issued by `POST .../documents/{id}/download-authorization`. The client sends it in `X-Document-Token` to the authenticated download endpoint. The service checks the source, current consent, scan status and document before decryption. After provider I/O it refreshes the authorization state, takes shared locks, checks the grant and session again, and commits the access audit before returning bytes. A revocation committed during I/O denies release. Revocation after the release decision cannot recall delivered bytes.

## Data boundaries

The tenant for a patient or independent doctor attachment is the patient's vault. An issuing lab uses its laboratory UUID as the storage/KMS tenant and the patient's UUID as a separate encryption binding. A Health ID is a record identifier. Access requires an authenticated owner or the applicable active grant and provider role. PHR-001 lab links also check the underlying order's lab patient record against the requested patient.

The sandbox returns attachment bytes with `Cache-Control: no-store` and `X-Content-Type-Options: nosniff`. It issues no object URLs. Grant tokens belong in headers and response bodies. Object metadata excludes patient names, clinical titles and plaintext document digests. The restricted audit table keeps identifiers and fixed operation purposes. Request validation and database failures return generic messages.

The unit of confidentiality is a complete bounded document. The service buffers it in memory for scan and authenticated decryption. New writes never touch a plaintext temporary file. The encrypted outbox temporarily duplicates ciphertext in PostgreSQL and WAL. Memory, WAL and stalled-outbox budgets need capacity testing before cutover.

[Sandbox routes](../backend/app/phr/documents.py) · [PHR app factory](../backend/app/phr/app.py) · [Security test evidence](AAROGEN_VAULT_002_SECURITY_TEST_REPORT.md)

## Review documents

- [Private S3 storage](AAROGEN_VAULT_002_STORAGE_ADAPTER.md)
- [KMS and recovery](AAROGEN_VAULT_002_KMS_DESIGN.md)
- [Encryption and compatibility](AAROGEN_VAULT_002_ENCRYPTION_REVIEW.md)
- [Antivirus integration](AAROGEN_VAULT_002_ANTIVIRUS_INTEGRATION.md)
- [Backup and restore](AAROGEN_VAULT_002_BACKUP_RESTORE.md)
- [Security test report](AAROGEN_VAULT_002_SECURITY_TEST_REPORT.md)
- [Production readiness](AAROGEN_VAULT_002_PRODUCTION_READINESS.md)
