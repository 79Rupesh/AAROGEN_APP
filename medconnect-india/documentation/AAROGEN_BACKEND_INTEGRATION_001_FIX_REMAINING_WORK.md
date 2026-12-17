# AAROGEN BACKEND INTEGRATION 001 FIX REMAINING WORK

15 December 2026 · TEST ONLY · Production BLOCKED

## Priority and ownership

| Priority | Status | Evidence or dependency | Next accepted action |
| --- | --- | --- | --- |
| 1 | BLOCKED | Windows cancelled both WSL elevation attempts and the signed all-users Docker Desktop setup. Per-user Desktop was removed at the owner's request. CLI and Compose on D validated config only | Complete approved installation with interactive Windows consent, without automatic reboot, automatic license acceptance or changing security settings. See [host report](AAROGEN_STAGING_RUNTIME_REPORT.md) |
| 2 | NOT EXECUTED | Container image builds, dependency ordering, volume initialization, service DNS and read-only Nest runtime inside Linux | Rehearse one fresh, isolated Compose project. Confirm the 18.4 data path, the one-shot migration, restricted DB identities and internal-only services. Do not attach any user data volume |
| 3 | BLOCKED | No real Redis executable and no Docker engine. A bounded outage test and fallback test passed | Run authenticated Redis, counter contention from multiple processes, fail-closed and restart persistence on loopback. Exercise the live test in backend/tests/integration_redis.py |
| 4 | PARTIAL | The coordinated emulator, Windows and browser scenario passed in 345.12 s. Some grant and clinical mutations use authenticated repositories. See [device ledger](AAROGEN_BACKEND_INTEGRATION_001_FIX_E2E_REPORT.md) | Exercise remaining manual UI paths with synthetic data. Cover all roles on supported hardware, production-like trust rotation, lifecycle, camera and printer behavior. Retain browser-only laboratory signing |
| 5 | PARTIAL | Web proxy integration exercised the Vite portal. The Next listener and build do not establish workflow parity | Exercise built HTTPS portals in a browser with approved trust including CSP, camera controls, body limits, inbox and cookie lifecycle |
| 6 | PARTIAL | Populated same-host PostgreSQL replay passed, plus a separate Vault rehearsal | Verify isolated disaster recovery across clean hosts, storage objects, permissions and patient-held key boundaries. Obtain retention decisions |
| 7 | BLOCKED | Live providers, independent security review, actual clinical approval and signed release process | Require separate authority for providers and clinical configuration. Keep delivery, production systems and analyzer controls disabled |

## Workspace continuity

The existing source tree remains in the user's workspace. The new D paths and checked junctions are listed in the [checkpoint](AAROGEN_DEVELOPMENT_CHECKPOINT.md). Do not remove the D targets behind those junctions. The Windows SDK, Visual Studio Build Tools, Flutter and Android SDK, other virtual device, user projects, independent package caches and backup locations were left in place. Moving shared system-managed components needs an installer-supported migration with an independent impact assessment.

Stop at BACKEND-INTEGRATION-001-FIX. PROVIDER-001 should only be considered after the technical blockers have been addressed and accepted. The current TEST ONLY endpoints cannot be used as a public deployment profile.
