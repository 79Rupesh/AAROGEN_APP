# PERFORMANCE-001 | Source and safety audit

**PARTIAL · TEST ONLY · 22–23 December 2026.** No production, distribution, external traffic or clinical authorization.

The starting checkout was c95153b9fb973b0b66f3ebe1ed93ea0e0f1296be with pre-existing local work. Git connectivity passed. The QA-FINAL-001 source archive SHA-256 was acaf9654be12b4175bfd19bd95b8ab31c0fdc5f7b2da01ca71ce62b1d086e2b0. All 1,747 archived inputs matched the working tree before changes. The export compares against that archive because a Git diff also contains earlier work. The release inventory verified 13 packages and the QA checksum index verified six entries.

[Release closure](AAROGEN_RELEASE_001_CLOSURE.md) and [QA closure](AAROGEN_QA_FINAL_001_CLOSURE.md) remain PARTIAL. QA counted 214 surfaces including 16 verified with limitations, 185 partial and 13 without mapped execution. The register recorded four P1 and thirteen P2 scoped corrections. No unresolved confirmed P0/P1 surfaced in the tested scope. QF14 still needs independent clinical review. Unexecuted surfaces retain unknown risk.

## Scope

|Area|Evidence and boundary|
|---|---|
|FastAPI and PostgreSQL|backend/app/main.py, core/database.py, api/v1/patients.py, booking/app.py and booking/versioning.py. Measured the authenticated owner filter and clinical list, transaction cleanup, financial, booking and integration contracts. Only the isolated booking app's list enrichment changed.|
|Governance|[Clinical safety register](AAROGEN_CLINICAL_SAFETY_REGISTER.md) and backend/app/core/release_gate.py remain authoritative. Keep activation denied. No invented SOP, clinical threshold or patient data.|
|Integration|backend-nest/test/run_parity.py, backend/tests/integration_stage.py and backend/app/integration.py. FastAPI retains clinical authority. NestJS is a restricted reader.|
|Web|frontend/src/app, frontend-vite/src/App.tsx and components/layout/ProtectedRoute.tsx. Version 0.1.0. Preserve existing user and lab guards.|
|Native|apps/android 0.10.6+18, apps/desktop 0.4.8, lab-gateway 0.3.0. Existing test packages preserved. No new native source, signing or installer changes.|
|Operations|infrastructure/docker/docker-compose.staging.yml, infrastructure/docker/nginx/nginx.staging.conf and infrastructure/monitoring. Local TLS and synthetic adapters only. No changes to deployment or worker counts.|

The new profiles run in a disposable parity cluster, with separate fixture and application credentials. The load generator does not accept an external URL. No personal PHR files, report contents, production keys or existing database directories are inputs. Do not confuse coverage of selected paths with exhaustive module, security or clinical certification.

See [baseline](AAROGEN_PERFORMANCE_001_BASELINE.md), [test ledger](AAROGEN_PERFORMANCE_001_TEST_REPORT.md) and the evidence archive's source-delta.json for exact file changes.
