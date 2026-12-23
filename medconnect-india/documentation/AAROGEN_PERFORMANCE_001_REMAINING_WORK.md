# PERFORMANCE-001 | Remaining acceptance

**PARTIAL · no rollout.** Recommended next milestone is PERFORMANCE-002, isolated staging and device acceptance.

1. Reproduce on a quiet dedicated runner and verify all packages, route recovery and login state transitions. Finish unresolved or skipped checks in the [ledger](AAROGEN_PERFORMANCE_001_TEST_REPORT.md). Confirm migration down/up on a fresh disposable cluster.
2. Establish real Redis failure/recovery and Prometheus rule checks and exercise a Grafana dashboard. Capture event loop lag, pool wait, query timing, CPU, storage and oldest pending work separately. Use correlation IDs in protected logs only.
3. Resolve the 25-user tail breach. Start with one and ten again. Increase only after passing latency, resource, error and integrity checks. Test concurrent role mixes and duplicates in appointment cancel/reschedule, edits, report changes, invoice, refunds, worker retry and analyzer flows. Do not extrapolate from ASGI reads.
4. Repeat 15 minutes on a quiet host, then 1 hour and 4 hours. Extend to 8 or 24 hours only after all gates hold. Include transient network failure, interrupted transfer, worker and database recovery, restoration and service restart. Check locks and confirmed records throughout.
5. Test larger data tiers, pagination and many-lab histories. Determine whether a smaller authorized first page or lower SQL count can help without relaxing consent, visibility, audit or tenant boundaries.
6. Run Flutter DevTools, device-specific package analysis, authorized handset and Windows profiling, authenticated web timing including reliable INP and measured PDF transfer/rendering. Confirm gateway hardware independently.
7. Retain all outstanding QA, clinical governance, real lab SOP review, provider contracts, privacy and release gates. Production activation, external testing, signing and distribution require separate authorization and verification.
