# AAROGEN — WEB-002 Remaining Work

1. **Mount PHR-001 & VAULT-002 Routes in Production Router:** Once production cutover is approved, mount `backend/app/phr/` under `/api/v1/phr/*` so timeline, patient document upload, and short-lived document download grants operate end-to-end against live PostgreSQL + S3/KMS.
2. **Client-Side Report Decryption Parity:** Port `@noble/curves` + `@noble/hashes` X25519 envelope decryption for `/patients/reports/{id}/encrypted` from `frontend/` into `frontend-vite/` in the next phase.
3. **Appointment Time-Slot & Home Collection Backend API:** Implement backend slot availability and home-collection endpoints (`LAB-002`) before enabling slot pickers in `PatientBookingPage`.
4. **Doctor & Laboratory Portals:** Dedicated `WEB-003` / `WEB-004` parity expansion (untouched in `WEB-002`).
