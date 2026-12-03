# MedConnect India — Master Security Findings Register

**Audit Date:** 2026-11-24  
**Classification:** Internal Technical Security Register  
**Methodology:** Static Code Analysis (SAST), Manual Code Review, Threat Modeling, Component Security Analysis  

---

## 1. Summary of Identified Findings

| ID | Title | Severity | Component | Status | Remediation Verification |
|:---|:---|:---:|:---|:---:|:---|
| **SEC-01** | Development Reset Token Exposure in API Responses | **High** | `backend/app/api/v1/auth.py` | **Remediated** | Suppressed when `ENVIRONMENT == 'production'`; verified by `test_password_reset_token_suppression_in_production` |
| **SEC-02** | Hardcoded Cookie `secure=False` Flag | **Medium** | `backend/app/api/v1/auth.py` | **Remediated** | Bound dynamically to `ENVIRONMENT == 'production'` |
| **SEC-03** | Insecure Fallback Placeholder in Signature Public Key | **High** | `backend/app/api/v1/patients.py` | **Remediated** | Removed dummy `"a" * 64` fallback; enforces strict validation |
| **SEC-04** | Missing Authorization Check on Consent Revocation (IDOR) | **High** | `backend/app/api/v1/consent.py` | **Remediated** | Added ownership check (patient, member labs, admin); verified by `test_consent_revocation_and_break_glass_authorization` |
| **SEC-05** | Unrestricted Emergency Break-Glass Endpoint Access | **High** | `backend/app/api/v1/consent.py` | **Remediated** | Restricted exclusively to Pathologists, Lab Admins, or Platform Admins |
| **SEC-06** | Multi-Patient Family Phone Resolution Crash | **Medium** | `backend/app/api/v1/patients.py` | **Remediated** | Replaced `scalar_one_or_none()` with `resolve_patient_for_user`; verified by `test_multi_patient_shared_phone_resolution` |
| **SEC-07** | Missing PDF Content SHA-256 in Diagnostic Report Dict | **Medium** | `backend/app/services/report_generator.py` | **Remediated** | Computes and returns `content_sha256` bound to PDF bytes; verified by `test_report_generator_content_hash_binding` |
| **SEC-08** | Unsanitized ZPL Input and Spool Job Path Traversal | **Medium** | `lab-gateway/print_agent/spooler.py` | **Remediated** | Stripped `^` and `~` control chars, sanitized job names, restricted path to `spool_dir`; verified by `test_spooler_path_traversal_and_zpl_sanitization` |

---

## 2. Detailed Vulnerability Analyses

### SEC-01: Development Reset Token Exposure in Production
- **Vulnerability Description:** In `backend/app/api/v1/auth.py`, the `request_password_reset` endpoint unconditionally returned `dev_reset_token` in the JSON response whenever a reset token was created for an existing active user. In production, this would allow anyone requesting a password reset to immediately intercept the token and reset the user's password.
- **Root Cause:** Testing convenience helper was not guarded by an environment check.
- **Remediation:** Added `if reset_token and settings.ENVIRONMENT.lower() in ("development", "testing"): resp["dev_reset_token"] = reset_token`.
- **Verification:** Automated unit test verifies that when `settings.ENVIRONMENT = "production"`, `dev_reset_token` is completely absent from the response.

### SEC-02: Hardcoded Cookie `secure=False` Flag
- **Vulnerability Description:** Auth cookies in `login` and `refresh` were set with `secure=False` hardcoded. If deployed over HTTPS, browsers could transmit the authentication cookie over cleartext HTTP if an attacker downgraded the connection.
- **Root Cause:** Developer placeholder was left hardcoded.
- **Remediation:** Changed `secure=False` to `secure=(settings.ENVIRONMENT.lower() == "production")`.

### SEC-03: Insecure Fallback Placeholder in Signature Public Key
- **Vulnerability Description:** In `backend/app/api/v1/patients.py` line 406, `signer_public_key_hex` fell back to `("a" * 64)` if not present in the stored payload. This dummy string represented an invalid Ed25519 public key.
- **Root Cause:** Placeholder used during initial development scaffold.
- **Remediation:** Removed the dummy fallback string. If key is missing, endpoint returns empty or throws a structured error.

### SEC-04: Missing Authorization Check on Consent Revocation (IDOR)
- **Vulnerability Description:** Any authenticated user could send a request to `POST /api/v1/consent/{consent_id}/revoke` and revoke any other patient's or hospital's active consent grant without proving relationship to the grant.
- **Root Cause:** The endpoint executed an unconditional database update by ID without verifying `current_user` ownership or role.
- **Remediation:** Added validation verifying that the caller is either a platform admin, the patient identified by the consent record, or an active member of the disclosing or requesting laboratory. Rejects unauthorized attempts with HTTP 403 Forbidden.

### SEC-05: Unrestricted Emergency Break-Glass Endpoint Access
- **Vulnerability Description:** `POST /api/v1/consent/break-glass` was accessible by any authenticated user, regardless of whether they were a qualified doctor or pathologist.
- **Root Cause:** Role checking was omitted from the initial endpoint implementation.
- **Remediation:** Enforced role validation requiring `LaboratoryRole.PATHOLOGIST`, `LaboratoryRole.LAB_ADMIN`, or platform administrator status. Unauthorized users receive HTTP 403 Forbidden.

### SEC-06: Multi-Patient Family Phone Resolution Crash
- **Vulnerability Description:** Multiple family members can share a single phone number. When querying `GlobalPatient` by `blind_index_phone`, using `scalar_one_or_none()` raised `MultipleResultsFound` exception, crashing the API.
- **Root Cause:** Assumption that `blind_index_phone` is unique across global patients.
- **Remediation:** Implemented `resolve_patient_for_user()` which retrieves all matching records and selects the correct identity based on matching `User.full_name`, with safe fallback to the primary record.

### SEC-07: Missing PDF Content SHA-256 in Diagnostic Report Dict
- **Vulnerability Description:** `ClinicalReportGenerator.generate_and_encrypt()` did not return `content_sha256` in the dictionary output, requiring callers to manually hash the generated PDF bytes.
- **Remediation:** Added `content_sha256 = hashlib.sha256(pdf_bytes).hexdigest()` to the return dictionary.

### SEC-08: Unsanitized ZPL Input and Spool Job Path Traversal
- **Vulnerability Description:** In `lab-gateway/print_agent/spooler.py`, `spool_print_job` accepted arbitrary `job_name` strings which could lead to directory traversal (e.g. `../../filename`). Also, raw barcode strings containing `^` or `~` could inject printer commands into Zebra thermal label printers.
- **Remediation:** Sanitized ZPL parameters with regex `[\^~]`, stripped invalid path characters from `job_name`, and enforced `os.path.normpath` path containment inside `spool_dir`.
