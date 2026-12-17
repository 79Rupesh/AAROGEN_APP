# CLINICAL-005 remaining work and release gate

**Production readiness is BLOCKED.** Keep the testing factory off production networks. Sandbox fixtures cannot establish real clinical authority.

* Obtain independent laboratory approval for the correction, addendum, withdrawal, replacement, identity incident and retention SOPs. Approve control criteria, review roles, multi-review requirements, patient and practitioner communication and any category-specific QC exceptions.
* Validate rendering with approved multilingual fonts and clinical layouts. Unsupported characters fail closed for amendments. Review incomplete provenance for legacy records using a governed process. No automatic backfill or patient transfer was implemented.
* Complete professional clinical validation, applicable licensed terminology, privacy, legal and explicit release approval. Verify escalation and acknowledgement for recall. Previously exported files cannot be recalled remotely.
* Complete independent security assessment, hosted scans, production MFA and Redis validation, production TLS and pin management, managed KMS and private object storage, live malware scanning, backup and restore and provider acceptance. Current local storage rollback evidence is specific to PostgreSQL.
* Check real authorized Android hardware, accessibility, memory and cold-start behavior. Repeat the complete correction and withdrawal journeys by tapping through each role. Validate browser compatibility beyond the tested Chromium flow. Live push, SMS and email provider delivery remains unverified.

After these remaining limitations have been reviewed, the recommended next engineering milestone is **ANDROID-006** for privacy-preserving notification and secure authenticated refresh work alongside the separately authorized PROVIDER-001 integration. Neither milestone was started. Clinical activation requires its own release decision.
