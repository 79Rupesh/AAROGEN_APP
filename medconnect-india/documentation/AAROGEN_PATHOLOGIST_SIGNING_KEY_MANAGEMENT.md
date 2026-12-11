# Pathologist signing key management

The browser creates an Ed25519 key using the existing crypto library and wraps its private bytes using the existing PBKDF2 and AES-GCM primitives with user, laboratory and public key binding. The encrypted backup supports file export and import. Unlock rederives the public key and matches it against the currently enrolled key. Lock, account change, logout and page unmount clear signing buffers.

Enrollment uses the shared proof-of-possession challenge. An independently authorized laboratory owner confirms their session and registers the public key. Rotation requires the latest key ID. Revocation invalidates signing without changing the public key and signature embedded in historical report metadata. Review organization-specific hardware custody and recovery procedures before production.
