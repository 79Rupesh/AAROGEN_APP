# ANDROID-005 | Quality and analyzers

backend/app/booking/quality.py owns the versioned policy. The Android projection displays the returned SOP reference and version, lifecycle stage, analyzer, parameter and review date where present. An empty response is explicitly inconclusive. A policy listing cannot establish release eligibility. Quality authority is distinct from laboratory membership.

The technician requests active lots linked to a current branch analyzer. A run requires OPERATE and the chosen lot with a finite observed value. The server resolves the binding, records provenance and audits the run. The screen shows the server outcome. Result entry passes the applicable sample, parameter and units and an optional analyzer serial. Unsupported associations cannot be treated as authorized evidence.

The lifecycle retains DRAFT, PENDING_APPROVAL, APPROVED, ACTIVE, SUPERSEDED and REVOKED. Independent policy review, bindings and approvals remain in the authorized controls. No production rules or values were introduced. Verification and release reevaluate policy and evidence. Missing, expired, invalid and failed evidence block release. Warning acceptance requires the approved policy. Decisions link the applicable version and evidence to a successful report.

test_qc_policy_levels_warnings_intervals_and_supersession, test_named_bench_processing and the browser acceptance in backend/tests/lab002_acceptance.py use synthetic policies. All fixture readings are TEST ONLY. No assertion is made about live hardware, real clinical validity, analyzer registration, ingestion reconciliation or gateway synchronization. GATEWAY-002 and independent SOP review are prerequisites for field use.


The native policy card also displays returned control levels, effective and review dates, frequency and validity in minutes, acceptance criteria, warning and failure dispositions and the approved interval when supplied. Missing optional fields are omitted. Widget assertions check the TEST ONLY warning and control-level presentation.
