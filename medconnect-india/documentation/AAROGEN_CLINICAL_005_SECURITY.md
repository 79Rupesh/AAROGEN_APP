# Security evidence and trust boundaries

The isolated factory rejects non-testing environments and checks the database role. Existing JWT, opaque refresh, session validation, MFA, browser request protections and mobile origin policy remain in force. Device-only step-up cannot substitute for the laboratory signing workstation. No release mode, TLS, pin or signing configuration has been relaxed.

Role checks bind live membership, tenant, verified site, assignment and expiry. The approval chain separates author from reviewer. The current signer is checked again on publication. Request UUID, source digest, revision, time-bound preparation and transaction serialization restrict stale changes and replay. RLS and immutable enforcement supplement application validation. Version notice rows contain identifiers and state, with patient ownership or consent enforced by the server before exposing summaries. No direct database access is provided to clients.

Correction history is sensitive clinical data. It remains inside restricted PostgreSQL tables. Audits contain event type, actor, scope, object references, revision and outcome. Signing failures and assignment denials do not record private keys, report bodies or factor values. PDF contents, synthetic credentials, local service output and session material must stay out of exported source. In-process decryption, browser memory, OS snapshots, endpoint compromise and previously downloaded documents remain risks. Revocation acts on subsequent requests.

The regression evidence is local. Independent assessment, production TLS and pin operations, hosted scans, Redis, KMS and object storage, disaster recovery, physical devices and privacy review remain mandatory. No guarantee against compromise is made.
