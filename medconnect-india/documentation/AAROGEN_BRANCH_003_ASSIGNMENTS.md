# AAROGEN BRANCH-003 — Staff & Pathologist Assignments (D3, D4, D5)

- **D3 Explicit Branch Assignments:** Staff (`BRANCH_ADMIN`, `RECEPTIONIST`, `TECHNICIAN`, `PHLEBOTOMIST`) require an active, non-revoked `SandboxBranchMembership` for `(laboratory_id, branch_id)`. Revocation immediately blocks subsequent requests on the same session.
- **D3 Delegated Mandates:** `Branch Admin` cannot appoint `BRANCH_ADMIN` and requires explicit `SandboxBranchAdminMandate` (`ROSTER_ROUTINE`, `WORK_DISPATCH`, `BRANCH_PROFILE`) backed by an active `SandboxOwnerTenure`.
- **D4 Pathologist Assignments:** Temporary appointments cannot exceed `7` days (`422`), cannot exceed `credential_valid_until` (`409`), require `workstation_attested=True` + active personal Ed25519 signing key for `cases/sign`, and can be revoked immediately via `POST .../pathologist-assignments/{assignment_id}/revoke`.
- **D5 Invoice Voiding:** `Branch Admin` can void **only** `UNPAID` (`paid_amount == 0`) invoices on their explicitly assigned branch with a mandatory reason (`>= 5` chars) and atomic `INVOICE_VOIDED` audit. Paid/partially paid (`409`), cross-branch (`403`), and refunds (`403`) remain blocked.
