# PERFORMANCE-002 | Synthetic laboratory gateway

**PASS within the local durable queue · end-to-end capacity PARTIAL.** scripts/performance002_host.py gateway uses the documented synthetic frame generator, local encrypted outbox and parser. Each run submits unique frames in reverse order, repeats each input, abandons one claim, reopens the queue, advances the supplied test clock beyond the lease, schedules a retry and verifies every original byte sequence and digest before acknowledgment. The last reopen must contain only acknowledged rows.

|Messages|Duplicates detected|Final ACK|Peak depth|Messages/s|Sampled peak RSS MiB|
|---:|---:|---:|---:|---:|---:|
|100|100|100|100|41.170|69.16|
|500|500|500|500|35.473|69.64|
|1000|1000|1000|1000|38.464|70.04|

The denominator includes setup and verification work within the measured batch. Per-operation distributions are in queue-batch*. Only one restart sample per size. Memory was sampled periodically and can miss transient peaks. The largest batch finished with one recovered lease and one retry. This tests durable queue identity and content preservation. It does not simulate a power cut or establish medical device throughput. The independent gateway suites check authorized mapping, clinical boundaries and replay handling at smaller scale. Repeat at staging scale through the full authenticated pipeline before assigning any equipment limit. No real analyzer was connected and no result was released.
