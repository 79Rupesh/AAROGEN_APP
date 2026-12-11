# AAROGEN — WEB-003-VERIFY Remaining Work

1. **HIGH — Align Doctor Patient Lookup UX (`DoctorPatientsPage.tsx`):** Remove or gate the `GET /patients/lookup?query=...` call in `DoctorPatientsPage.tsx` (since `patients.py` `/lookup` is a `POST` phone lookup restricted to `is_lab_staff`), and direct doctors to `POST /doctors/consent-requests` by 14-digit Health ID unless a dedicated doctor-scoped Health ID verification endpoint is added.
2. **BLOCKED BY BACKEND — Consultation Drafts, Amendments, Diagnosis Catalog & Ed25519 Rx Signing:** Pending backend implementation.
3. **BLOCKED BY BACKEND — Doctor Lab Order History, Pricing, Branches & Slots (`LAB-002` / `BRANCH-002`):** Pending backend implementation.
4. **BLOCKED BY BACKEND — PHR-001 & VAULT-002 Production Router Mount:** Pending production KMS/S3/AV/migration readiness.
5. **NEXT MILESTONE — Laboratory Portal (`WEB-004`):** Not started.
