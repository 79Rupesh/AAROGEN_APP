# RELEASE-001 · Release gates

Deployment is **BLOCKED**. The gate is offline and deterministic. A successful local check never authorizes deployment. No admin setting, environment assertion, manifest, local certificate or synthetic fixture counts as external approval.

| Target | Required runtime label | Decision |
|---|---|---|
| development | development | LOCAL_ONLY |
| demonstration | testing | LOCAL_ONLY, synthetic data |
| sandbox | testing | LOCAL_ONLY, disposable fixtures |
| staging | staging | BLOCKED pending protected approval, private infrastructure acceptance, rollback rehearsal and signed staging manifest |
| production | production | BLOCKED pending the evidence below and an independent verifier |

Run `python backend/app/core/release_gate.py <target>` with ENVIRONMENT explicitly set. Exit 0 means local checks only. Exit 2 rejects missing evidence or an invalid target. Main FastAPI startup enforces the same boundary and unapproved application instances omit protected route registration. The separate integration app continues to require TEST_ONLY, isolated host, role, providers, gateway keys and schema. A successful staging_preflight validates files and schema only.

Required production evidence includes qualified clinical approval, authorized laboratory policies, privacy and legal decisions, independent security assessment, live provider acceptance, payment acceptance, physical Android, Windows workstation and laboratory equipment acceptance, production infrastructure and backup/DR acceptance, authorized signing, controlled pilot and organizational release authorization. All remain outstanding.

An independent change review must design trusted evidence verification, including issuing authority, signature, scope, build digest, site, environment, expiry, revocation, supersession and independent approval history. Until then this revision has no production allow path. Do not treat a locally regenerated checksum as evidence of issuer identity. See [professional register](AAROGEN_PROFESSIONAL_APPROVAL_REGISTER.md).

Regression coverage lives in backend/tests/test_release_001.py. Unknown and mismatched labels, missing secrets, fake approval flags, startup denial and disabled API registration are exercised. The repository-root security workflow also checks staging and production refusal. The nested staging template checks the requested SHA before calling the gate. Neither workflow deploys the application.
