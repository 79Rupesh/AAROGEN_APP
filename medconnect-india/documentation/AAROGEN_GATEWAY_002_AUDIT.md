# AAROGEN GATEWAY 002 AUDIT

13 December 2026 · TEST ONLY · Production BLOCKED

## C and D · Baseline and preservation

The repository contained existing changes before this task. Prior desktop, Android, clinical and laboratory documents and artifact hashes were compared with the handover. The audited migration head was 0028_android_006. Only disposable databases were migrated. Existing Android 0.9.2+11 and Windows 0.2.0 sizes and digests matched the handover. See [build report](AAROGEN_GATEWAY_002_BUILD_REPORT.md).

| Existing path under lab-gateway | Observed capability | Boundary |
| --- | --- | --- |
| main.py and config.py | Asynchronous demo entry point, typed settings, station IDs and optional bearer token with a production check | Console output, example strings and simulated input only |
| connectors/astm_driver.py | Record splitting and checksum helper | No qualified framing transport |
| connectors/hl7_driver.py | ORU field parsing | No vendor validation |
| buffer/sqlite_buffer.py | SQLite, deduplication, pending and synced records | Plaintext fields unsuitable for this path |
| sync/sync_agent.py | httpx posting, 200/201 and stop on 401/403 | Generic bearer and HTTP status alone cannot prove machine scope or receipt |
| print_agent/spooler.py | Generates example ZPL and local spool files | No authorization of specific documents or evidence of printing |
| backend/app/api/v1/diagnostics.py | Existing result writer with assigned booking and legacy order restrictions | Never exposed as a machine writer |

All listed legacy components remain. The new package under `lab-gateway/aarogen_gateway` reuses the Python gateway boundary with isolated storage and a staging contract. No production launch or legacy queue import was performed. No vendor fixtures or existing device qualification evidence were found.
