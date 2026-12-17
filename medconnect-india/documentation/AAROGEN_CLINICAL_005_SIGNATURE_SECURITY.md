# Publication signatures and private storage

The original Ed25519 V1 verification path is preserved. For amendments the ASCII message is an ordered colon-joined sequence.

```
aarogen-report | v2 | laboratory UUID | order UUID | patient public key | SHA-256 of PDF | draft/report UUID | number | prior report UUID | signing key UUID | site UUID | challenge UUID | UTC epoch seconds | context digest
```

The separators above illustrate field order. Use `versioning.signing_message` for the actual wire format. The context digest covers canonical JSON for source attribution, request reason, proposed changes, notice, reviewer, quality evidence, original ID and previous digest. The server stores preparation fingerprint, session, key and challenge in the protected ledger. Validity is less than 300 seconds. A fresh password confirmation and current session-bound workstation authority are independently required. A new preparation advances the revision and invalidates the earlier challenge.

The workstation holds the pathologist key and checks the returned digest and context before signing. The server reconstructs the PDF and message, verifies the active enrolled key and signature and binds the signature to the persisted envelope. Each version has a fresh AES-GCM key and nonce and its own patient X25519 wrapping. The patient grants a separate Doctor capsule bound to consent, identities, report, Doctor key version and fingerprint. No V1 capsule is reused for V2.

The backend processes the plaintext PDF and DEK in memory. Storage is encrypted in PostgreSQL under a unique db reference. The system cannot claim server-blind end-to-end encryption. The renderer escapes text, uses no remote resources, bounds the amendment inputs, source count and PDF size, and blocks unrepresentable standard-font characters. Full script support requires validated fonts and shaping. No server-side copy of a private signing key is required.
