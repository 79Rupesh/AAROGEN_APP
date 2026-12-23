# PERFORMANCE-002 | SQL and connection lifecycle

**TEST ONLY · head 0037_clinical_acceptance · no schema change.** Authenticated history already batches metadata by laboratory. The separate per-lab context, origin assignment, branch joins, visibility, withdrawal, correction history and clinical restrictions stay in place. A global metadata join or response cache could mix visibility decisions. The repeated membership query was removable.

## Change and control

backend/app/api/deps.py fetches the one authenticated User with joined memberships and laboratories, then deduplicates ORM rows. The existing session validation, active-user, permission, consent, tenant and branch checks remain request-scoped. This can duplicate columns for staff with many memberships. Do a separate high-fan-out staff comparison before rollout. In the patient control, requests without memberships now avoid one query. No production index, query limit, isolation policy or checkout count was changed.

backend/tests/performance_history.py seeds 1,000 patients, 100 doctor accounts, 10 laboratories and 10,000 each of bookings, orders and report metadata. These are content-free test records. No real PDFs or usable clinical signatures. The separate history1 and history2 runs returned 31 and 30 statements, respectively, at 60 results. Independently timed median requests were **29.077 and 188.658 ms**. Fixture time rose from 2.669 to 16.618 seconds, so this pair records an adverse observation under variable contention. The matched profile alternates old and new eager loading in the same isolated process and database, discards the first pair and checks the complete parsed JSON on every pair for 60, one and zero results. It uses the same endpoint, session and authorization in each variant. Cross-laboratory and restricted cases have separate functional tests.

## Plans and growth

history2 grew the database by 15,933,440 bytes inclusive of 9,142,272 bytes of index growth. Final size 30,684,863 bytes. Eight synthetic EXPLAIN samples per query yielded the following p95 execution times.

|Query|Rows|ms|Observation|
|---|---:|---:|---|
|Identity lookup|1|0.077|Index scan|
|History|60|0.709|Nested loops and bitmap paths|
|Report page|20|0.555|Indexed path with sort and limit|
|Metadata|60|0.631|Hash join with small sequential input|
|Booking page|0|98.644|Bitmap intersection, filter and sort. Empty result limits this evidence.|

The plan totals exclude application latency. Four same-column index groups merit separate constraint, predicate, ordering and usage review. No evidence supports dropping them. Consent and ledger times in the mixed report use small fixtures. Neither demonstrates scaling of those tables. Backup sizing must include WAL, retention, private encrypted objects and verification copies in addition to this metadata.

## Connection faults

The failure run used a restricted one-connection pool with zero overflow. All 12 successive synthetic tenant transactions started with cleared tenant state. Connection acquisition median 2.313 ms and p95 168.755 ms including the cold open. A blocked second acquisition timed out, a statement timed out and an interrupted connection was replaced with a different backend PID. Only the runner's idle test transaction in the disposable database was interrupted. Rollback and reuse left zero outstanding checkouts. The reader harness also cancels a live request task and verifies cleanup. For active and idle estimates use peak checkouts and end-of-stage sessions separately. The latter includes the observer. Brief lock waits can be missed.

Continue to reserve slots for migration, monitoring, notification workers and administration. For W API processes the upper bound is W × (pool size + overflow) plus those other connections. Test the 20 + 10 profile on a single isolated process first. Retaining twenty on every worker without a database budget risks exhaustion.
