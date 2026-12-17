# CLINICAL-005 architecture | 12 December 2026

**TEST ONLY**. The loopback booking application in `backend/app/booking/app.py` registers `corrections.router` and marks its request database sessions with `clinical005`. The production router list has no correction endpoints. No new NestJS writer or second Flutter application exists.

1. LAB-002 verifies sample, result, professional assignment and applicable QC. The initial release stores a digest of the ordered source records alongside its existing signed envelope. The original V1 signature format is unchanged.
2. `backend/app/booking/corrections.py` handles the assigned work list, comparison, draft and command transitions. The actor dependency establishes tenant, session, MFA and mutation lock. A change is scoped by lab, site, order, source, request and revision.
3. The reviewer revalidates and prepares deterministic bytes. The enrolled workstation signs the exact message. Release reconstructs the bytes and rechecks the caller, key, challenge and evidence.
4. `backend/app/api/v1/diagnostics.py` inserts a separate signed object and capsule. The ledger, quality decisions, operational event, recipient notice and audit commit in the same database transaction.
5. `backend/app/booking/versioning.py` projects the current state onto authorized summaries and protected reads. Doctor access also requires a current grant and a separately wrapped key for this version.

The events form an in-app inbox. Staff retrieve the latest assignment state, administrators receive counts and recipients see the status on history refresh. The next authorized read retries delivery after an interrupted fetch. No external messages, delivery confirmations, background push retries or plaintext links are generated. Acknowledgement and external delivery require a separately reviewed provider.
