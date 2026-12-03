# MedConnect India — Complete Testing Guide & Quality Assurance

## Overview

The MedConnect India test suite verifies backend security, multi-tenant row-level isolation, cryptographic primitives, OTP workflows, rate limiting, and frontend builds.

---

## Test Suites Summary

| Test Module | Tests | Focus Area |
| :--- | :--- | :--- |
| `test_phase5_patient_identity.py` | 10 | Permanent Patient Health ID, Crockford Base32 check characters, brute force lockout, replay attacks, self-service recovery, recycled SIM challenge, shared family phones, QR payload resolution, production guards, pepper rotation. |
| `test_auth.py` | 4 | Staff registration, login, generic error responses, brute-force lockout, refresh token rotation & reuse detection. |
| `test_bom_consumption.py` | 1 | Bill of Materials (BOM) automated FIFO reagent consumption on order validation. |
| `test_clinical_core.py` | 1 | Complete clinical LIS workflow: doctor order, sample collection, technician result entry, pathologist review. |
| `test_crypto.py` | 4 | AES-256-GCM encryption/decryption, X25519 DEK encapsulation, Ed25519 digital signature certification, HMAC blind indexing. |
| `test_gateway.py` | 4 | ASTM 1381/1394 parser and frame checksums, HL7 v2.5 ORU^R01 parser, SQLite durable buffer, ZPL thermal barcode generation. |
| `test_health.py` | 2 | Root endpoint and database health check probes. |
| `test_inventory_and_consent.py` | 1 | Reagent inventory tracking, critical threshold alerts, and dynamic patient consent grants. |
| `test_logging.py` | 4 | Automated redaction of phone numbers, Aadhaar numbers, Bearer tokens, and passwords in log streams. |
| `test_multitenant_rls.py` | 3 | Scenarios 1-7 tenant isolation, direct DB queries through restricted role, connection/transaction reuse context leakage prevention. |
| `test_patient_decryption.py` | 10 | End-to-end client-side report decryption, wrong key rejection, tampered ciphertext detection, cross-patient access rejection, path traversal prevention. |
| `test_qc_and_westgard.py` | 2 | Westgard pure statistical rules engine ($1_{3s}, 2_{2s}, R_{4s}, 4_{1s}, 10_x$) and QC run API. |
| `test_rbac.py` | 1 | Multi-tenant laboratory role and permission enforcement. |
| `test_report_generator.py` | 1 | Clinical PDF report generation and Ed25519 digital signature stamping. |
| **Total Backend Tests** | **48** | **100% Passing** |

---

## Running the Automated Test Suite

### 1. Backend Tests (Pytest)
Ensure PostgreSQL is running on port 5433, then execute:
```bash
cd backend
python -m pytest -v
```

To run Phase 5 Patient Identity tests exclusively:
```bash
python -m pytest tests/test_phase5_patient_identity.py -v
```

### 2. Frontend Typechecking & Production Build
```bash
cd frontend
# TypeScript validation
npx tsc --noEmit

# Production build
npm run build
```
Expected output:
- `✓ Compiled successfully`
- `✓ Generating static pages (10/10)`
- `0 errors`
