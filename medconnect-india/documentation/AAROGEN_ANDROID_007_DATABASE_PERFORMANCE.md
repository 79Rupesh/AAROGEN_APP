# ANDROID-007 | FastAPI and PostgreSQL

No migration. The verified head remains 0028_android_006. The LAB harness exercises snapshots and analyzer binding, downgrade and re-upgrade on a disposable cluster. No production data, DDL or session caches were used.

## Isolated count benchmark

Run `AAROGEN_ANDROID006_ONLY=1 PYTEST_ADDOPTS=-s python -u backend-nest/test/run_parity.py --lab002` with the local PostgreSQL binary directory in PG_BINDIR. The extra case in backend/tests/android006_acceptance.py seeds 512 TEST ONLY notices, 64 unread. Measurements use medconnect_app_user with row_security_active asserted, the authorized actor, session and workspace, and the same SQL as backend/app/booking/mobile.py. The owner connection only seeds fixtures. Both statements returned the same count. A different account got zero. The HTTP response included no-store.

| Statement | EXPLAIN ANALYZE execution ms, 5 pairs | Median ms |
|---|---|---:|
| Page of one with total and JSON | 19.576, 20.148, 21.638, 30.431, 29.079 | 21.638 |
| Unread count only | 3.287, 3.198, 4.582, 4.098, 3.288 | 3.288 |

The median fell 18.350 ms or 84.8% in this workload. These are database execution times after a correctness read, always page first. Network, authorization dependencies, pool waits and cold cache are outside the sample. The badge avoids materializing, sorting and serializing the page. The full inbox query, category filter, scopes, FORCE RLS and controls are preserved. The existing inbox_scope index leads with owner and workspace. The scheduling and due indexes serve separate work. There was insufficient evidence for an additional write-time index.

The asynchronous pool in backend/app/core/database.py remains configured through settings with pre-ping. Multiple workspace reads can raise pool demand. The isolated branch, booking, timeline, consent, report-version and staff workflows check functional behavior. Their query counts, potential N+1 reads, full plans under representative cardinality, sustained saturation and tenant-specific tail latencies have **PARTIAL** evidence. Before pool or index changes, collect redacted statement counts, pool wait time and restricted-role plans per route.
