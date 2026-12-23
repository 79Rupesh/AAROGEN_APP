# RELEASE-001 · Baseline and release audit

21 December 2026 · Local Windows host · Synthetic workloads only · Production BLOCKED

Git root is the parent of medconnect-india. The source started at c95153b with uncommitted work in 11 top-level areas. Preserve the source export digest with the manifest. Checking out that commit alone cannot reproduce this working tree. No existing verified installer, APK, signing identity or database was used as a source of clinical data.

| Area | Inspected evidence | Finding |
|---|---|---|
| Clinical | AAROGEN_CLINICAL_ACCEPTANCE_001_CLOSURE.md, AAROGEN_CLINICAL_ACCEPTANCE_001_DEFECT_REGISTER.md, AAROGEN_CLINICAL_SAFETY_REGISTER.md, AAROGEN_PROFESSIONAL_APPROVAL_REGISTER.md | Prior clinical decisions are scoped to synthetic software. The lab browser test invokes independent professional fixtures and recovery only under additional flags. A default LAB-002 pass alone cannot prove the combined scenario. |
| FastAPI 0.1.0 | backend/app/main.py, core/config.py, integration.py, api/v1, booking, phr and branch_sandbox | Authoritative API. Integration app requires an isolated testing environment. Historical main APIs and the unified test surface differ. No approved public host or production credentials. |
| PostgreSQL | backend/alembic/versions, integration_migrate.py, infrastructure/docker/postgres | PostgreSQL 18.4, head 0037_clinical_acceptance. Separate authenticated runtime, restricted reader, worker and migration paths. No new schema required. |
| Nest 0.1.0 | backend-nest/src/app.ts, auth/controller.ts, auth/session.ts and auth/tenant.ts | Read-only parity service. Retain FastAPI as external identity authority. |
| Android | apps/android/pubspec.yaml, pubspec.lock, android/app/build.gradle.kts, src/main, lib/app, lib/main.dart | Existing 0.10.5+17. Developer-only cleartext exceptions, signer and pin checks. Release origin handling needed an explicit distribution lock. |
| Windows | apps/desktop/package*.json, src-tauri/Cargo.*, tauri.conf.json, src/api.rs, security.rs and capabilities | 0.4.7 consistent except stale README. NSIS configured for current user, WebView2 provisioned separately. Rust accepts test transport only with debug assertions. |
| Web | frontend/next.config.mjs, frontend/src/app, frontend-vite/vite.config.ts, src/App.tsx, package locks | Both 0.1.0. Next previously fell back to localhost in built rewrites. Vite proxy belongs to development. Dependency audit findings tracked separately. |
| Gateway | lab-gateway/aarogen_gateway, requirements-gateway002.lock, scripts/package_gateway002.py | 0.3.0 deterministic simulator packaging. No physical interface approval. |
| Infrastructure | infrastructure/docker/docker-compose*.yml, nginx/nginx.staging.conf, monitoring, .env.example templates and Dockerfiles | Synthetic edge routes Vite and Next separately, forwards API operations to FastAPI, restricts Nest, docs and metrics. Template values do not constitute approved configuration. Do not distribute local environment files. |
| CI | Parent .github/workflows/security.yml and project .github/workflows/security.yml, staging-deploy.yml | Only workflows at the Git root run automatically in this layout. Nested staging template previously printed a notice. It must fail closed and compare the checked-out revision. Hosted runs and protected environment policy remain unverified. |
| Supply chain | npm locks, Cargo.lock, pubspec.lock, Python requirements, infrastructure/sbom, scripts/export_clean_source.py | New SBOMs read lockfiles or installed direct Python dependencies. Python backend ranges are not a full transitive hash lock. Review license and build provenance separately. |

The authoritative current summary is [project status](AAROGEN_PROJECT_CURRENT_STATUS.md). Earlier milestone records remain historical. No commercial entitlement, accredited equipment, clinical SOP, provider or legal status was assumed.
