# Clinical entries | supported subset

Only verified doctors with live MFA and an active FULL_HISTORY grant carrying clinical_access can read or write the clinical endpoint. The authority is backend/app/api/v1/clinical_entries.py. ClinicalEntry data is encrypted via wrap_tenant_dek and accessed with transaction-local actor identity. Patient history is served by GET /api/v1/patients/me/medical-history.

The UI offers Consultation (complaint and findings), Clinical note (assessment and advice), Diagnosis (diagnosis, optional code and notes) and unsigned Prescription. All text is manually entered. An explicit review step precedes the POST. Returning to the form edits the in-memory entry before submission. No background autosave or silent retry occurs.

The optional request_id is a random operation identifier. After locking and rechecking the consent, the server looks for an immutable audit receipt within the actor, grant, operation and branch. Matching retries return the prior ID. A changed body with that identifier fails with 409. Separate intentional requests have different IDs. Request identifiers are not persisted by the device across app destruction. A lost response after a restart requires consulting history.

CLINICAL-004 remains necessary for server drafts, concurrent revision checks, finalization, diagnosis coding catalogs, formal amendments and signed issuance. No historical edit endpoint was added.
