# PERFORMANCE-001 | Monitoring and operations

**PARTIAL · configuration and local instrumentation.** backend/app/main.py tracks requests, 5xx counts and elapsed milliseconds. backend/app/api/v1/health.py exposes private metrics, database, Redis and scanner gauges and provider counters. Keep structured access events on route templates with the existing correlation identifier. Do not copy IDs into metric labels. Never record headers, raw URLs, query strings, medical payloads, names, keys or payment data.

infrastructure/monitoring/alerts.yml adds two service-level warnings from existing counters. The local proposals use at least 100 requests in five minutes and a further five minutes of sustained violation. The first tests a 5xx ratio of at least 0.001. The second tests a mean above 300 ms. These operational warnings do not evaluate p95 or clinical quality. Multiple instances need reliable per-process counter collection. Averages can hide slow routes and failure counters exclude some unexpected errors.

|Signal|Evidence|Follow-up|
|---|---|---|
|Duration and status|Endpoint distributions, ASGI workflows and expected 4xx counts in results.json|Add fixed route-class histograms with bounds at the proposed budgets. Verify scrape and alert delivery.|
|SQL and pool|Statement durations, hold times, sampled peak checkouts, end locks and sessions|Separate pool wait from execution and measure lock duration, long transactions and replication lag.|
|Queue and gateway|Notice row count, simulated outbox depth, claim, duplicate and local ACK times|Alert on sustained oldest-age growth or retry exhaustion. Record heartbeat without device identifiers.|
|Host|Process CPU seconds, system CPU samples, available memory, handles, RSS and free storage|Monitor per-service working sets, disk latency, restarts and uptime. Investigate sustained 85% CPU, free storage under 20% or unexpected restart.|
|Cache and workers|Existing provider failures and Redis availability|Add bounded hit/miss, worker timeouts, retry/backlog and dead-letter gauges when provisioned.|

Prometheus configuration has a 15-second scrape interval. The YAML parsed and the metric names in both new rules matched the declared counters. promtool was unavailable. Grafana, Prometheus runtime, rule firing, remote delivery, live Redis and hardware telemetry remain unverified. No monitoring service was started. Review thresholds separately from clinical policy.
