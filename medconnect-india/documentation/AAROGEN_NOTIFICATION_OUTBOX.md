# ANDROID-006 | Durable event and delivery lifecycle

See `backend/alembic/versions/0028_android_006.sql`, `backend/app/services/notifications.py` and `backend/tests/android006_acceptance.py`. TEST ONLY. There is no scheduled live daemon.

* A committed authorized event creates an inbox row, regardless of push permission. Channel opt-ins create separate jobs. One push job per installation and one email or SMS job per notice are enforced by UNIQUE NULLS NOT DISTINCT. Use PostgreSQL 15+ for this constraint. The test cluster uses 18.
* `take()` checks at most 32 due jobs using FOR UPDATE SKIP LOCKED. It validates recipient, assignment, current preference, expiry and push session again. An advisory transaction lock controls per-owner attempts, limited to 20/minute. An eligible claim records a 60 second lease and a numbered attempt. The transport runs outside that transaction.
* QUEUED or a due FAILED job enters PROCESSING. Retry intervals start at 15 seconds and double with a 900 second ceiling. The fifth failed attempt, invalid device or permanent rejection goes to DEAD_LETTER. Abandoned leases are recorded and reclaimed. An obsolete lease cannot finalize a newer attempt. A stale invalid-token response cannot remove a newer registration.
* A provider identifier only establishes PROVIDER_ACCEPTED. DELIVERED requires a separate trusted confirmation. The isolated HMAC exercise checks freshness, signature and one-way transition. This contract is not a real provider callback. Use each provider's approved verification protocol before enabling it. Reuse job UUID as idempotency key on retries. Crash recovery is at least once. Ambiguous network acceptance requires provider reconciliation.
* Reminders store timezone-aware due and expiry instants. Lead time comes from the server, 60 minutes in tests. Reminders become visible at due time and expire at the scheduled start. Cancellation/rescheduling closes the previous reminder. Ordinary external jobs expire after one day. A closed or ineligible job is suppressed at claim. Never promise device delivery time.
* The worker waits two seconds when idle. One worker handles one lease per pass. Restricted synthetic workers have execute grants only. Use fresh disposable data for replay and never copy provider addresses into test logs.

## Retention

Logout removes bound devices. Expired sessions cannot receive push. Discard the disposable cluster after each run. Clinical recall history stays intact within its database. There is no approved production deletion schedule. Before deployment define retention, legal holds, access, archive, recovery and erasure with the responsible operator. Do not purge correction history or treat expired delivery as a successful recall.
