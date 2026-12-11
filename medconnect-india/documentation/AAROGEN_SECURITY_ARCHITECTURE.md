# Security architecture

The FastAPI boundary authenticates bearer tokens or HttpOnly cookies against the current user and an active, unexpired server session. Unsafe browser-cookie requests require the matching CSRF header. The lab guard checks membership, lab activity and the permission for the requested operation. The doctor-report path also requires effective consent and a recipient key capsule.

Alembic provisions PostgreSQL policies and append-only audit permissions. Keep provisioning, migration and runtime credentials separate. Preserve tenant-scoped encryption, X25519 key capsules and Ed25519 verification during the port. Health IDs are public references. The database checks format and immutability; the web API authenticates access to private data.

Production acceptance still requires signing-key custody and rotation, private encrypted object storage, real delivery receipts, restore rehearsal and an independent review. Review the current [permission guard](../backend/app/api/deps.py), [crypto implementation](../backend/app/core/crypto.py) and [security test evidence](AAROGEN_TEST_REPORT.md).
