# PERFORMANCE-001 | Findings

**TEST ONLY.** Severity here describes engineering triage. Clinical harm, unauthorized disclosure, integrity failure or duplicate settlement would block release regardless of timing.

|ID|Observation and cause|Disposition and evidence|
|---|---|---|
|P01|Per-report enrichment reissued tenant, metadata and lifecycle reads.|Corrected locally. 209 to 31 statements on 60 rows, equivalent paired JSON. Recheck zero-row variance and many labs.|
|P02|Anonymous login loaded all portal modules.|Corrected for initial bytes. Lazy role chunks. Full ZIP grew ~1%. Browser latency did not consistently improve.|
|P03|Ten users hit 98% host CPU during an initial stage. On a quieter repeat 25 users exceeded the 300 ms p95 gate.|Open capacity blocker. Keep ten as highest passing short read stage only.|
|P04|Endurance hit CPU guard at 690.724 s.|A later refreshed session completed 2,700 reads. A 204.136 s interval warrants a dedicated host and independent pacing measurement.|
|P05|First role render and post-redirect offline simulation assumed an already loaded module.|Functional test readiness and a separate interrupted-chunk scenario added. Preserve prior failed runs in the ledger.|
|P06|The first packaging command shadowed its source variant with the log ID.|Reissued with distinct variable names. Three archives passed integrity checks. No previous archive overwritten.|
|P07|Ten active labs already cost 29 SQL statements for an empty clinical history.|Open. Study authorized pagination and tenant scan cost. No proposal to disable RLS.|
|P08|Large differences between emulator samples and test host saturation.|Open. Fresh independent Android and Windows performance certification required.|
|P09|Vault seal fixture p95 650.937 ms for a ~1 MiB PDF.|Open for attribution. Retain signing, scanning, protected storage and verification.|
|P10|Quiet endurance hit HTTP 401 at the 15-minute bearer lifetime.|Corrected the endurance client to perform login, refresh with CSRF, logout and denied replay. Retained the original failure. No authentication settings changed.|

No confirmed new clinical or financial integrity failure in completed checks. Unverified scopes remain blocked. No change to prior QF14 review or clinical release authorization.
