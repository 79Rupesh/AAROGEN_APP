# AAROGEN — SECURITY-002 Infrastructure & Runtime

- **Storage & Drive Hygiene:**
  - `C:` Drive: `~62+ GiB` free; `D:` Drive: `~114+ GiB` free (exact post-export values recorded in Closure).
  - Eight NTFS junctions + `scripts/Use-AarogenDev.ps1` keep caches, targets, and disposable PostgreSQL temp directories (`test-databases`) on `D:\AarogenDev\hp-local\`.
- **Blocked Infrastructure Components:**
  - **WSL:** Blocked (administrator installation canceled).
  - **Docker Engine:** Unavailable (`BLOCKED`).
  - **Live Redis:** `NOT EXECUTED` / `BLOCKED` (`No local redis-server binary` skipped in `test_backend_integration_001.py`).
  - **Production Deployment / Cloud:** `BLOCKED` (deferred to `SECURITY-003`).
