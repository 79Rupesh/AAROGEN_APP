# AAROGEN CLINICAL-004 — Consultation Lifecycle, Drafts & Versioning

- **States:** `DRAFT` -> `FINALIZED` -> `AMENDED` (new `version = prev + 1` created; prior version marked `AMENDED` with original payload preserved) or `DRAFT` -> `CANCELLED` (discarded).
- **Optimistic Concurrency:** `PUT /doctors/consultations/{id}` and `POST .../finalize` check `expected_version` under `SELECT ... FOR UPDATE`, returning `409 Conflict` on stale writes.
- **Immutability:** Any `PUT` on `FINALIZED` or `AMENDED` returns `409 Conflict`.
- **Patient Visibility:** `DRAFT` and `CANCELLED` consultations are excluded at both API and PostgreSQL RLS layers.
