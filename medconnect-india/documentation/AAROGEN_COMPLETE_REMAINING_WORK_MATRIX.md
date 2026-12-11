# AAROGEN — Complete Remaining Work Matrix (12 December 2026)

Classification definitions:
- **VERIFIED**: Exercised end-to-end against its target runtime with no open software blockers for that scope.
- **VERIFIED WITH LIMITATIONS**: Software/sandbox/emulator checks pass, with explicit environment, hardware, or production-boundary limitations.
- **PARTIAL**: Core functionality exists, but key workflows or acceptance tests remain incomplete.
- **MISSING**: Not yet implemented.
- **BLOCKED**: Cannot proceed to production/acceptance without external approvals, credentials, SOPs, or upstream deliverables.

| Module | Status | Evidence & Remaining Work |
| --- | --- | --- |
| **FastAPI backend** (`backend/app/`) | **VERIFIED WITH LIMITATIONS** | Core clinical, auth, consent, doctors, labs, diagnostics, QC, billing, and `CRITICAL_ALERT_ACK` UUID preservation verified (`--auth004`, `--lab002`). Missing draft-save/amendment/diagnosis-catalog/Ed25519 Rx-signing APIs and live SMS/SMTP providers. |
| **NestJS backend** (`backend-nest/`) | **VERIFIED WITH LIMITATIONS** | `AUTH-002` read-only profile, health, session guard, and pooled RLS parity (`32/32` tests) verified. Clinical parity cutover not started; FastAPI remains sole clinical writer. |
| **PostgreSQL migrations** (`0001`–`0023`) | **VERIFIED WITH LIMITATIONS** | Linear chain `0001`→`0023_booking_publication` verified on disposable PostgreSQL 18.4 (`upgrade`, `downgrade`, `re-upgrade`). Not applied to production; `docker-compose.yml` still specifies `postgres:16-alpine`. |
| **Patient Web Portal** (`frontend-vite/` + `frontend/`) | **VERIFIED WITH LIMITATIONS** | `WEB-002-HARDENING` (`63/63` Vitest, `typecheck`, `lint`, `build`) verified with PBKDF2/AES-GCM keystore & strict Health Card QR. Production PHR/VAULT/booking routes remain sandboxed. |
| **Doctor Web Portal** (`frontend-vite/src/pages/doctor/`) | **VERIFIED WITH LIMITATIONS** | `WEB-003-FIX` verified (`POST /doctors/consent-requests`, consultations, notes, Rx, lab orders, X25519 PoP report decryption). Blocked on backend draft/amendment/diagnosis-catalog/Ed25519 Rx signing APIs. |
| **Laboratory Web Portal** (`frontend-vite/src/pages/lab/`) | **VERIFIED WITH LIMITATIONS** | All 5 roles (`LAB_ADMIN`, `BRANCH_ADMIN`, `RECEPTIONIST`, `TECHNICIAN`, `PATHOLOGIST`), `BranchDirectoryCard`, and `QualityPolicies` verified (`63/63` Vitest, `--lab002` `8/8`). Production activation blocked on branch/booking router mount and approved QC SOPs. |
| **Android Patient App** (`apps/android/` `0.3.1+4`) | **VERIFIED WITH LIMITATIONS** | `ANDROID-003-FIX` verified on API 30 + API 37 emulators (`cce656cc...`). Physical-device testing (`NOT EXECUTED`), live camera-frame QR scan, and release signing remain open. |
| **Android Doctor App** | **MISSING** | Not yet implemented (`ANDROID-004` is the next milestone; no `apps/android/lib/features/doctor/` module exists). |
| **Android Laboratory App** | **PARTIAL** | Only `apps/android/lib/features/lab/health_card_scanner.dart` exists; full technician/pathologist/receptionist mobile workflows (`ANDROID-005`) not started. |
| **Windows Desktop App** (Tauri) | **MISSING** | Not started (`Phase 13: NOT_STARTED`); depends on `frontend-vite/` cutover and Windows printing/security decisions. |
| **Analyzer gateway** (`lab-gateway/`) | **PARTIAL** | Parser, buffer, and QC processing tests exist; physical analyzer device acceptance and server-side reconciliation remain open (`GATE-002`). |
| **Notification delivery** | **PARTIAL** | Synthetic/mock SMS & SMTP exercised in tests; live Twilio/SMTP credentials, outbox retries, and delivery receipt reconciliation remain open (`MSG-002`). |
| **Payment and refund workflows** | **PARTIAL** | Invoice creation, payment recording, and Branch Admin unpaid-only void (`D5`) verified; authorized refunds and payment-gateway settlement reconciliation remain missing (`BIL-002`). |
| **PHR and VAULT** (`backend/app/phr/`) | **VERIFIED WITH LIMITATIONS** | `98/98` `--vault002` tests and forced RLS verified in `phr_sandbox` with synthetic KMS/S3/AV. Blocked for production on live KMS, S3 IAM prefix isolation, live AV scanner, and router mount. |
| **Clinical amendments** | **MISSING** | Versioned report amendment workflow and doctor clinical-note/Rx amendment endpoints remain missing (`CLIN-002` / `LAB-002-FINAL`). |
| **Production infrastructure** (`infrastructure/`) | **BLOCKED** | Blocked pending PostgreSQL 16 vs 18.4 alignment, KMS/S3/AV/Twilio/SMTP secrets, TLS certificates, backup/restore RPO/RTO rehearsal, Nginx log/error-log review, and explicit release approval. |
