# PERFORMANCE-002 | Clinical, business and concurrency checks

**TEST ONLY · integrity assertions within tested fixtures.** Separate lightweight reads from operations that mutate state. The mixed harness first reuses the synthetic payment E2E with concurrent calls. It then runs four rounds of ten simultaneous reads, followed by paired booking writes and consent races. Different phases have different endpoints and cardinalities. They do not add to a single throughput figure.

## Concurrent operations

|Case|Assertion and outcome|
|---|---|
|Same signed event|The initial mixed run failed the expected one-original and one-duplicate assertion. Both requests had been accepted. A duplicate debit was not established. After the fix mixed2 passed both response and reconciliation checks.|
|Concurrent refund|Check one completed refund identity or a conflict. When both succeed, exactly one reports already completed. A replay has a separate audit action. The journal, balance and reconciliation assertions passed.|
|Booking|The same idempotent create produced one identical booking. Rescheduling was accepted or conflicted within the test. Both cancels returned cancelled. The full slot list was restored. The LAB-002 suite also tests competing reservations.|
|Stock|From 85 units, two competing debits of 80 generated exactly one success and one insufficient-stock denial. Both lot and item finished at 5. backend/tests/test_inventory_and_consent.py ran in auth.|
|Consent and suspension|A read racing revocation may complete on the prior snapshot or be denied. The next read must be 403. Suspension after successful reads made the same active staff session return 403.|
|Orders and results|LAB-002 checks competing clinical entries, orders, sample processing, QC, verification and release including a concurrent policy change. CLINICAL-005 exercises simultaneous correction writes and version approval, recall and withdrawal.|
|Gateway|Reverse order, duplicate detection, expired lease, retry and byte identity passed in separate local batches. Backend mapping has separate gateway tests.|

## Transactional correction

backend/app/api/v1/finance.py had a check-then-act gap. Two transactions could miss the initial read before either committed. A verified synthetic provider event now claims the unique provider/event key with INSERT ON CONFLICT DO NOTHING RETURNING in the same transaction as its effects. A competing writer must match the scoped order and payload digest before receiving duplicate success. A mismatch is rejected. Existing signature, time window, order, amount, currency, nonce, RLS and commit checks remain. Refund replays no longer emit another completion audit. Retain the initial failure for traceability.

## Role and timing limits

The directory and catalogue reads run alongside patient bookings, consented doctor entries, laboratory operations, four separate staff identities and an MFA-authorized platform overview. The fixture combines laboratory owner and branch administrator capabilities. Reception, collection, technician and pathologist checks in the timed waves cover identity. LAB-002 exercises their actual protected writes separately. These are distinct from a nine-role concurrent end-to-end clinic.

The corrected mixed2 financial run counted 17 successful responses and nine asserted rejections (2 × 409, 4 × 403, 2 × 401, 1 × 422). Its callback and refund p95 were 155.359 and 154.615 ms, ledger 37.580 ms and slowest grouped finance read 1,858.345 ms. The last misses the one-second objective. The small mixed2 directory, patient and operations p95 values were 775.804, 716.205 and 819.746 ms. The simultaneous lightweight target was missed. Four platform calls in mixed2 were also recorded by the generic finance read timer. Do not count that nested timer twice. The follow-up excludes the platform route from that timer.

## Background processing

backend/app/integration_worker.py checks the restricted worker identity, handles SIGTERM and polls the synthetic transport. backend/app/services/notifications.py handles one lease per call, rechecks dispatch authorization, reuses a stable job ID, records outcomes and waits interruptibly when idle. The publisher is role-restricted. Report release and financial reconciliation remain guarded transactions. No measured reason justified increasing worker parallelism, moving report decisions to background tasks or adding retries to side effects. The stage outbox count is a point sample. Queue age, unattended maintenance, prolonged worker saturation, provider SLA and crash-at-commit remain open.
