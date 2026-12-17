# AAROGEN CLINICAL-004 — Database & Migration 0026

Revision: `0026_clinical_004` (Down Revision: `0025_security_001_mfa`)  
File: `backend/alembic/versions/0026_clinical_004.py`

## Schema Additions
1. `users.doctor_qualification` (`VARCHAR(128) NULL`)
2. `clinical_consultations` (`ENABLE` + `FORCE ROW LEVEL SECURITY`; `SELECT`/`INSERT`/`UPDATE` to `medconnect_app_user`; `DELETE` revoked; drafts/cancelled hidden from patients)
3. `doctor_signing_keys` (`ENABLE` + `FORCE ROW LEVEL SECURITY`; unique partial index `uq_doctor_signing_key_active` on `(user_id) WHERE status = 'ACTIVE'`)
4. `clinical_prescriptions` (`ENABLE` + `FORCE ROW LEVEL SECURITY`; drafts/cancelled hidden from patients; `clinical_verify_rx_lookup(TEXT)` for minimal-data QR verification scoped by `app.rx_verify_code`)
5. `doctor_availability_slots` (`CHECK (slot_end > slot_start)`, `UNIQUE (doctor_user_id, slot_start, slot_end)`, `ENABLE` + `FORCE ROW LEVEL SECURITY`)
6. `doctor_appointments` (`UNIQUE INDEX uq_active_slot_booking ON (slot_id) WHERE status = 'CONFIRMED'`, `UNIQUE INDEX uq_appt_idempotency ON (patient_user_id, idempotency_key) WHERE idempotency_key IS NOT NULL`, `ENABLE` + `FORCE ROW LEVEL SECURITY`)
