# Doctor consent

POST /api/v1/doctors/consent-requests accepts permanent_patient_id, disclosing_laboratory_id, purpose, duration_hours, scope and the order_id required for SINGLE_ORDER. The initial selection is single order. The clinician must explicitly choose FULL_HISTORY to request broader access. Purpose and duration are required. The server checks the patient, laboratory record, order and current user. Duplicate pending requests with matching scope, purpose and parties return 409.

Only the patient's authenticated account can approve or reject. Clinical permission is a separate affirmative choice during full-history approval. Consent status, scope and expiry come from the server. Approval does not supply a PDF key. The patient must also share a capsule for the registered doctor key. Expired or revoked grants cannot authorize retrieval or writing. Revocation invalidates the associated capsules.

Handlers are in backend/app/api/v1/doctors.py and consent.py. Audit events include DOCTOR_CONSENT_REQUESTED, CONSENT_GRANT_APPROVED and CONSENT_GRANT_REVOKED. The sandbox acceptance suite uses patient requests for new grants. The earlier LAB-002 setup grant is explicitly revoked before the new flow.
