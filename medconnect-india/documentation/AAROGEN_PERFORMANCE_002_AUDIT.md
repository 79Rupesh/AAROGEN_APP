# PERFORMANCE-002 | Independent resume audit

**23 December 2026 · TEST ONLY · PARTIAL.** The working tree contains changes beyond Git c95153b9fb973b0b66f3ebe1ed93ea0e0f1296be. The reference is the actual PERFORMANCE-001 export. Before editing, all 1,776 archived source entries matched working files. Reviewed the 510 benchmark rows, AUDIT context, CLOSURE, TEST_REPORT, REMAINING_WORK, LOAD_TEST, STABILITY, DEFECT_REGISTER, current status, QA-FINAL-001 and RELEASE-001 evidence. Source and evidence passed ZIP CRC and checksum comparison. The new export checks both pins again and reports additions and modifications relative to these files.

|Prior input under D:/AarogenDev/hp-local|Bytes|SHA-256|
|---|---:|---|
|AAROGEN-PERFORMANCE-001-source.zip|7078676|76595d75312a6bb4877b5b8e9929dd67e38f9029dc63581c86219877eaf2af0d|
|performance-001/AAROGEN-PERFORMANCE-001-evidence.zip|72624|2269825e3a4b549cd73dc853957afcf78766734620a2e4406deb6427bd080d5b|

## Prior evidence reproduced from records

|Metric|Earlier|PERFORMANCE-001|
|---|---:|---:|
|60-report SQL count|209|31|
|Median request ms|156.367|48.464|
|Median cumulative SQL ms|92.558|25.703|
|Median connection hold ms|153.396|46.265|
|Login JS decoded bytes|600756|356825|
|Login JS transfer bytes|175517|115384|

The earlier authenticated comparison checked response equivalence. Reader p95 was 31.173, 179.760 and 350.864 ms at 1, 10 and 25. The 900-workflow session completed 2,700 requests in 1,071.542 s with a timing gap. It established neither a 30-minute run nor a capacity level above ten.

## Boundaries carried forward

The test database is created and retired by backend-nest/test/run_parity.py. PERFORMANCE-002 requires testing mode, mock delivery, matching nonstandard loopback ports, expected roles, isolated data directory and Alembic 0037_clinical_acceptance. Only synthetic fixtures and observers use privileged connections. The app uses its original restricted writer. No shared database, migration, clinical approval, security setting, distribution target, paid host or real device was changed. No production enablement.

Open questions at entry were authenticated tail latency, pool churn, interval seven, concurrent state integrity, a real Redis lifecycle, higher data tiers, long duration, physical Android and complete native acceptance. See [closure](AAROGEN_PERFORMANCE_002_CLOSURE.md) for this run. All 25 historical package digests were recomputed against prior results.json. Their paths below are relative to the same private root.
