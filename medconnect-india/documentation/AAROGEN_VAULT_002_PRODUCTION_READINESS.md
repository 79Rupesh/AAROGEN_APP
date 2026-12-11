# VAULT-002 production readiness

**Decision for 8 December 2026.** Submit the isolated implementation for independent security and platform review. Production activation requires a separate decision.

| Boundary | Evidence and remaining work |
| --- | --- |
| Application and database | The new endpoints exist only in the standalone PHR app factory. Tests bind to generated credentials and loopback on a random port. Sandbox DDL uses the separate PHR declarative base. The test runner checks the disposable public catalog and ACLs around the suite. The clinical writer, production entry point, existing crypto implementation and Alembic revisions received no milestone changes. |
| S3-compatible storage | SDK adapter and fault tests cover fail-closed preflight, scoped keys, multipart abort, conditional replay, metadata validation and exact-version deletion. Select a private provider and rehearse policy/ACL introspection, restricted identities, TLS trust, real transfers, Object Lock, lifecycle and replica deletion using isolated credentials. |
| KMS and recovery | Offline SDK requests and a cryptographic mock exercise context binding, key versions, rotation, revocation and recovery approvals. Provision separate workload and custodian roles, durable replay protection, provider audit and a verifiable key-recovery process in the authorized provider sandbox. |
| Antivirus | Two adapter contracts and quarantine transitions are tested. Validate a real engine's configuration, definition freshness, timeout behavior, supported file formats and safe test signatures in the approved scanning boundary. |
| Backup | PostgreSQL catalog and ciphertext recovery are rehearsed on synthetic data. Approve metadata-backup key custody, independent credentials, deletion/revocation replay, whole-system consistency, RPO, RTO and retention. |
| Operations | Establish outbox and purge reconciliation, quota/abuse limits, protected audit retention, deployment log redaction and per-tenant capacity tests. Configure retention and hold policy for the applicable document classes. Confirm provider and scanner agreements before transferring health data. |
| Authorization | Verified doctors need active scoped consent. Lab readers need source-matched consent and active authorized membership. Branch-specific laboratory grants and provider-record disposal remain gated pending explicit integration with the approved branch policy. |
| Migration/tooling | The disposable runner follows the existing 19-revision lineage. The unrelated orphan migration remains a release concern for any future production migration. Historical PHR data requires the legacy reader, its original tenant wrapping root and an available scanner. |

No public bucket, production database, production key or cloud endpoint was configured for this milestone. A credentialed provider sandbox acceptance run should precede any production change request. [Exact verification](AAROGEN_VAULT_002_SECURITY_TEST_REPORT.md) · [Architecture](AAROGEN_VAULT_002_ARCHITECTURE.md)
