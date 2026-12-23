# PERFORMANCE-002 | Where the time went

**PARTIAL · TEST ONLY.** Local single-process ASGI with real PostgreSQL. Rows use the same 3-read mix. Durations are p95 milliseconds. Connection acquisition contains pool work and scheduling. Counters overlap and cannot be added as percentages of latency.

|Run|Users|Request|Acquire|Pool get|Loop late|New connections|Peak checked out|Statements|Host CPU %|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|before 10+20|20|330.635|192.422|192.338|45.858|33|19|1205|40.4|
|pooled 20+10|20|148.793|55.270|0.018|22.424|5|15|1205|28.5|
|pooled 20+10|25|350.285|200.738|0.019|31.510|12|23|1505|21.5|
|joined 20+10|20|161.590|31.307|0.015|26.786|5|17|965|24.6|
|joined 20+10|25|224.474|33.299|0.018|29.416|0|16|1205|35.2|

## What the comparison establishes

Retaining more pooled connections reduced repeated opens in the 20-reader trial with the same maximum of 30. At 25 the original membership fetch still missed the target. One joined load removes one SQL statement per patient request. That change removed exactly 300 statements at 25, including no change in fixture semantics. The 20-reader p95 actually rose from 148.793 to 161.590 on the joined run. CPU, scheduling, warmed pool state and query count all varied. The full latency difference cannot be assigned to one cause. No change to production pool limits.

For joined at 25, token decoding took 0.309 ms p95, response encoding 0.109, measured logging call 0.010, GC 1.946, checkout through the session query 52.289 and individual SQL 28.843. Eight process threads were observed. JWT validation, session lookup, request logging and access checks remain enabled. A separate actual login took 140.158 ms, refresh 13.398, session 12.461, logout 18.528 and denied follow-up 1.640. Password hashing is outside the reader loop. The login timing includes the full operation. Logging hooks do not measure later sink I/O. Process thread count does not establish executor utilization. No lock wait was captured at the joined stage boundary. Read counters cannot characterize audit write contention.

Two pre-settle probes recorded 99.1% and 99.8% host CPU and stopped after nine requests each. In the first, process CPU used about 8.4% of one core. Fixture settling and a resource gate now separate setup bursts from timed stages. Retain the failures and compare with the final confirmation in [load results](AAROGEN_PERFORMANCE_002_LOAD_TEST.md). Loopback TLS timings are in the web report. External network, worker saturation and multi-process deployment throughput remain unmeasured.
