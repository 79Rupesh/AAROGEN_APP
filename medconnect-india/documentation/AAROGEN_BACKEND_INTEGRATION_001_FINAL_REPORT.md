# AAROGEN BACKEND-INTEGRATION-001 FINAL REPORT

15 December 2026 · **PARTIAL (Host Verified / Container & Live Redis BLOCKED)** · Production: **BLOCKED**

## 1. Execution Summary

| Scope / Suite | Outcome | Observed Evidence |
| --- | --- | --- |
| `--backend-integration` | **PASS (with 1 skip)** | `40 passed, 1 skipped, 6 warnings` in `149.52s` (exit `0`). Skipped: live `redis-server` test (executable absent). Verified Nginx 1.30.9 HTTPS, 429, host validation, `FORCE RLS`, backup/restore & policy canonicalization. |
| `--auth004` | **PASS** | `197 passed, 32 schema skips, 9 warnings` in `268.79s`; independent diagnostic `1 passed` in `1.36s`; NestJS parity `32 passed, 0 failed` (exit `0`). |
| `--lab002` (`ANDROID006`) | **PASS** | `10 passed` in `17.48s` (exit `0`). |
| `--lab002` (`CLINICAL004`) | **PASS** | `1 passed` in `13.81s` (exit `0`). |
| `--vault002` | **PASS** | `98 passed` in `97.03s` (exit `0`); public relation/column/ACL snapshot unchanged. |
| `--android002` | **PASS** | `30 passed` + 2 live Flutter contract tests (exit `0`). |
| `frontend-vite` | **PASS** | `66 passed` across 16 test files (`npm run test -- --no-file-parallelism`). |
| `apps/android` (offline D profile) | **PASS** | `flutter pub get --offline --enforce-lockfile` + `gateway002_startup_test.dart` (`2 passed`), plus `flutter analyze` (0 issues) and `flutter test` (`81 passed, 2 skipped`). |
| `apps/desktop` (offline D profile) | **PASS** | `cargo metadata --offline --locked`, `vitest` (`5 passed` at `0.3.1`), and `cargo test` (`8 passed` + Clippy). |
| `lab-gateway` | **PASS** | `6 passed` (`test_gateway002.py`). |
| `docker compose config` | **PASS (static only)** | `docker compose ... config --format json` exit `0` across 9 services. |
| WSL 2 & Docker Engine | **BLOCKED** | User-canceled Windows UAC on both approved elevation requests. `wsl --status` exit `50`; Docker engine pipe unavailable (exit `1`). |
| Live Redis Server | **BLOCKED** | No `redis-server` binary on host and no Docker Linux engine. Outage, fail-closed, and PostgreSQL fallback paths passed on host. |
| External Providers (`PROVIDER-001`) | **PARTIAL / BLOCKED** | Offline transport contracts, generic SMS/data-only push envelopes, and mock-rejection in prod/staging verified; live credentials and external accounts remain blocked. |

## 2. Final Verdicts

- **Storage optimization:** **VERIFIED WITH LIMITATIONS** (`C:` at `59.38 GiB` free, `D:` at `116.66 GiB` free, 8 junctions + `Use-AarogenDev.ps1` + D Git snapshot verified).
- **Toolchain integrity:** **VERIFIED** (Flutter 3.50.2, Dart 3.14.2, Gradle 9.5.0, Rust/Cargo 1.100.1, Python 3.14.6, Node 24.19.0, PostgreSQL 18.4, Nginx 1.30.9).
- **WSL:** **BLOCKED** (canceled UAC; `wsl --status` exit `50`).
- **Docker runtime:** **BLOCKED** (CLI 29.10.1 & Compose 5.8.1 installed; engine unavailable without WSL 2).
- **Redis runtime:** **BLOCKED** (no `redis-server` binary or Docker engine; outage/fallback verified).
- **Backend integration:** **PARTIAL** (host PostgreSQL 18.4 + Nginx HTTPS + cross-platform suites verified; containerized Linux runtime blocked).
- **Provider readiness:** **PARTIAL** (interfaces, boundaries, and synthetic/offline contracts hardened; live providers blocked).
- **Production readiness:** **BLOCKED** (requires `PROVIDER-001` authorization, container/Redis runtime acceptance, hardware/device acceptance, clinical SOP sign-off, and code signing).
