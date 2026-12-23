# PERFORMANCE-001 | Endurance and recovery

**PARTIAL · TEST ONLY.** The intended 15-minute smoke run stopped at 690.724 seconds of measured work. It completed 11 intervals of 60 single-patient workflows, 660 workflows and 1,980 requests. Interval p95 ranged from 20.8 to 93.597 ms. Host CPU reached 99.3% while other local work was running. The final completed interval is stored in soak-run.json even though no separate minute file was emitted at the guard. The script completed normally but the endurance gate did not pass.

End snapshots show process RSS 43.65–50.46 MiB, 203–211 handles, 526–1,218 MiB available, two DB sessions including the observer, no outstanding pool checkouts, no observed ungranted locks, no pending notices or unexpected responses. OS paging can shrink the working set. No conclusion about long-term leaks, worker uptime or zero-failure reliability is supported. The 1, 4, 8 and 24 hour tests were not attempted.

## Session expiry on the quieter host

The quiet run reached 899.387 s after seeding. It completed 875 workflows, 2,626 successful reads and one HTTP 401 during the final interval. The bearer fixture in backend/tests/session_helpers.py created a one-hour session, but backend/app/core/security.py sets the access token lifetime to 15 minutes with integer-second expiration. The test did not rotate that token. The guard stopped correctly. This was one unexpected response for that workload and a failed endurance attempt. No authorization check was relaxed. Host CPU ranged from 8.2% to 63.8% and interval p95 from 22.94 to 31.542 ms. The Python harness completed collection with exit zero. The PowerShell wrapper separately returned 2 on the budget stop.

The corrected single-user endurance harness signs in using the test patient's real login route, keeps the resulting cookies in the process and calls the normal CSRF-protected refresh route after eight intervals. It checks the patient identity on each workflow, then logs out and requires an anonymous session check to fail. The application JWT lifetime and all access checks remain unchanged.

## Completed session with rotation

The renewed run completed all 15 intervals and 900 workflows over 1,071.542 seconds. All 2,700 reads succeeded. Session setup, refresh and logout returned 200 in 203.956, 45.842 and 33.170 ms respectively. The expected post-logout denial returned 401 in 1.954 ms. The largest observed request lasted 122.250 ms. Interval p95 ranged from 23.604 to 32.547 ms. No increase to token validity, refresh lifetime or allowed error rate was made.

One interval took 204.136 seconds instead of about 61–62 seconds. The longest timed workflow was 553.562 ms. The delay occurred outside the measured workflow spans, which exclude pacing. No root cause was established. This is a completed single-session smoke with a pacing gap, insufficient to establish uninterrupted throughput.

Host CPU was 4.7–43.4%, process CPU 2.14–7.93% of one logical core, sampled process RSS 51.36–127.39 MiB, available RAM 602–1,262 MiB and process handles 199–207. End snapshots had zero outstanding checkouts, zero lock waiters, two database sessions including the observer, no outbox backlog and 86,541 MiB free on the test drive. The interval table includes both failed attempts. Repeat with an independent sampler before extending duration.

|Fault or race|Observed check|Boundary|
|---|---|---|
|In-flight cancellation|Cancelled transaction with tenant set, empty tenant setting on next checkout|No OS-level disconnect|
|Slow database statement|Local 100 ms deadline and rollback checked in finance profile|No primary restart or failover|
|Lost acknowledgement / replay|64 local duplicate messages, queue reopen, synthetic overlapping gateway submits and signed finance replay|No physical disconnect|
|Session expiry / authorization|Post-logout denial, protected portal, role and tenant checks|No production identity provider|
|Clinical contention|Lab booking, clinical version and QC checks in isolated suites|No external clinical approval or mixed-load claim|
|Network and workers|Local TLS, mock providers and scoped regression cases|Shaped packet loss, process termination in flight, Redis reconnection, interrupted native PDFs, sleep/resume and 24-hour recovery still open|

Repeat on a quiet host, run only one load generator, preserve all intervals, check service process age, pooled connections, disk, queues, retries and response correctness. Stop on saturation, unsafe state or data mismatch. Require recovery checks before extending duration.
