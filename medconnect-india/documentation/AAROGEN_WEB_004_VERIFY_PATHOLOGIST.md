# AAROGEN — WEB-004-VERIFY Pathologist Verification

- **Worklist (`GET /{id}/worklist`):** Backend filters `ResultStatus.TECH_REVIEWED` and `PATHOLOGIST_VERIFIED` for `LaboratoryRole.PATHOLOGIST` (`diagnostics.py:360`).
- **Verification (`POST /{id}/results/verify`):** Fixed to `{ result_ids: [resultId] }`; enforces `TECH_REVIEWED` precondition (`409` otherwise).
- **Ed25519 Signing Key Custody:** `generateEd25519KeyPair()` generates keys in volatile browser memory; `POST /{id}/signing-keys/enroll` receives `public_key_hex` + PoP signature only (private key never transmitted or logged).
- **Report Signing & Release (`POST /{id}/reports/sign`):** Verified in `web004VerifySecurity.test.tsx` against exact `public_key` (`/recipient`), binary PDF (`/verified-pdf`), SHA-256 hash, AES-256-GCM + X25519 DEK capsule, and Ed25519 signature over `aarogen-report:v1:{labId}:{orderId}:{recipientPublicKey}:{hash}`. Live browser-to-PostgreSQL full-stack E2E signing was not executed (backend crypto/signing is verified separately in `test_crypto.py` / `test_doctor_key_rewrapping.py` under `run_parity.py --vault002`).
