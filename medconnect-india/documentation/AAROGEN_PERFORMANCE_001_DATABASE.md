# PERFORMANCE-001 | PostgreSQL evidence

**PARTIAL · Tier 1 completed.** backend/tests/performance_history.py provisions 1,000 synthetic patients, 100 doctor users and three patient logins, ten laboratories with branches, 10,000 orders, 10,000 bookings and 10,000 report metadata rows. Placeholder metadata is explicitly TEST ONLY. No real signature, document or clinical release is generated. The heavier patient has 60 reports in one lab. Cross-lab ordering and 100-ID boundaries are exercised separately in backend/tests/test_performance001.py.

Fixture setup and ANALYZE use the disposable fixture role. The measured read uses medconnect_app_user, verifies a restricted tenant sees no other tenant's reports and checks response order, lifecycle, patient isolation, signed-in access, anonymous denial and inaccessible ciphertext. The post-change seed took 4.639 s and grew the database by 15,933,440 bytes to 30,684,863 bytes. The snapshot identified four groups of indexes on the same column sets. Constraint ownership, uniqueness and sort/usage differences require inspection before removal. The live/dead row estimator lagged fixture inserts. It is unsuitable for a bloat decision.

Health ID uses index access. The report join returns 60 records. The metadata plan includes a sequential scan within a hash join on a small fixture. No measured case justified another index or schema change. Keep constraints, RLS, WAL, durability and statistics settings. See [ledger](AAROGEN_PERFORMANCE_001_TEST_REPORT.md) for actual migration coverage. No new revision or production migration ran.

The configured pool is 10 plus 20 overflow per process with a 30 s checkout timeout. The repeat 10-user stage sampled ten concurrent checkouts. At 25 it sampled 21 while failing the latency budget. Keep the current single-process cap for further measurement. Increasing overflow could amplify contention. Reserve service, migration and administrative connections before multiplying workers. Monitor wait time separately from hold time. End-of-stage lock counts can miss brief contention.

Cancellation and the controlled 100 ms statement timeout on pg_sleep in a fresh test database checked rollback and the next tenant setting. Completed history and finance requests returned pool checkouts to zero. Lost network connections, DB failover and forced server restarts under load remain open. No benchmark against existing PostgreSQL data, Tier 2, Tier 3 or large-scale pagination was attempted.

## Query plan samples

EXPLAIN followed by eight EXPLAIN ANALYZE calls with buffers. Plan nodes and block counts refer to the last sample. These are subqueries representing the access patterns. Total request SQL and connection occupancy are in the backend report.

|Run|Query|Rows|Median ms|p95 ms|Shared hits / reads|Plan|
|---|---|---:|---:|---:|---|---|
|before|identity|1.0|0.044|0.065|3 / 0|Index Scan|
|before|report|60.0|0.632|0.896|203 / 0|Nested Loop → Nested Loop → Bitmap Heap Scan → Bitmap Index Scan → Bitmap Heap Scan → BitmapAnd → Bitmap Index Scan → Bitmap Index Scan → Index Scan|
|before|metadata|60.0|0.234|0.539|19 / 0|Result → Hash Join → Bitmap Heap Scan → Bitmap Index Scan → Hash → Seq Scan|
|after|identity|1.0|0.063|0.128|3 / 0|Index Scan|
|after|report|60.0|0.691|0.856|203 / 0|Nested Loop → Nested Loop → Bitmap Heap Scan → Bitmap Index Scan → Bitmap Heap Scan → BitmapAnd → Bitmap Index Scan → Bitmap Index Scan → Index Scan|
|after|metadata|60.0|0.618|0.7|19 / 0|Result → Hash Join → Bitmap Heap Scan → Bitmap Index Scan → Hash → Seq Scan|
