# QA-FINAL-001 · Laboratory roles and custody

**PARTIAL · TEST ONLY.** All laboratory, branch, staff, specimen, device and billing objects are disposable. There is no physical collection, diagnostic interpretation or real analyzer connection.

| Role | Evidence and behavior | Work still open |
|---|---|---|
| Owner | Installed workspace selection and staff dashboard, independently authorized refund and reconciliation. Admin and branch runs exercise approval and membership boundaries. | Complete registration, invitation, pricing, facility settings, equipment, stock, analytics, branch suspension and all audit screens. |
| Branch administrator | Branch review, billing scope, account switch and role checks. QF09 removes an unusable verification link. QF10 exposes the existing finance route only to the admitted roles. | Exercise every permission combination, including inventory, assignments, branch pricing, site reporting and QA policy actions. |
| Reception | Booking, identification, check-in, invoice and refund initiation. Repeated cancellation before conversion cannot proceed to check-in, invoicing or worklist. | Physical label printing, long queues, scheduling and recovery after interruption. Check unauthorized result and signing controls on each UI. |
| Phlebotomist | test_field_custody rejects wrong identity, repeated collection and receipt before handoff. Access to the collection address ends after collection. After handoff the same order reaches the bench and patient report. | Device scanning, real field conditions, rejected or failed visit and reschedule controls on each platform. |
| Technician | test_named_bench_processing and the shared process_assigned_sample routine check assigned work, branch, bound analyzer, controls, prior failure, expiry, review and revocation. Gateway framework has 14 passing tests and gatewayagain 9. | Verify all correction, retest, rejection, manual entry, reagent use, supervisory and interruption paths. Hardware compatibility is unverified. |
| Pathologist | test_clinical_004, clinical005_acceptance and lab002_acceptance exercise restricted review, signatures, release, amendments and recall. Dashboard selection is distinct from permission to sign. | Independent clinical approval, real workstation attestation, approved SOPs, production identities, every viewer and replacement-signing path. |

## Financial boundary

The CHECKED_IN step precedes invoicing. Existing cancellation is limited to CONFIRMED. test_qa_final_booking_cancellation_boundary checks a retry returns CANCELLED, both conversion and invoicing fail with 409 and no order is attached. A separate checked-in booking cannot be cancelled. test_finance_e2e_payment_webhook_refund_ledger_and_reconciliation checks the financial lifecycle. Do not infer authorization to reverse a clinical order by refunding a payment.

## Scoped QC evidence

The laboratory fixture assigns separate branch grants to draft and approve policy changes. A policy list filtered by authority can be empty. The analyzer list requires DRAFT and the evaluation list requires APPROVE. A lab-wide request from either branch-only actor must not expose either protected dataset. When a valid site is selected the UI must distinguish authorized data, valid empty replies and unavailable evidence. The actual API remains the enforcement point. QF17 changes the display and cancels prior-scope reads. It does not change the authorization checks in backend/app/booking/quality.py.

## Evidence boundary

The initial gateway test failed retrieving samples in a long interrupted run. The original HTTP status was not recorded. The setup now asserts reservation, check-in, workflow status and nonempty samples before indexing. No payload is printed on failure. Repeat the isolated test on a stable clock before classifying any recurrence.
