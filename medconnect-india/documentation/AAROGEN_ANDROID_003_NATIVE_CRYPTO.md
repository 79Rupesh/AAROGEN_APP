# AAROGEN ANDROID-003 native report cryptography

`apps/android/lib/features/patient/report_crypto.dart` uses `cryptography` 2.9.0. The LAB-002 payload is `aarogen-report:v1:<tenant>:<order>:<recipient>:<sha256>`. The app verifies the server-selected report identifier and version, recipient key and registered signer status before accepting the Ed25519 signature. It unwraps the AES-256 DEK with X25519, HKDF-SHA256 using a zero salt and `medconnect-dek-encapsulation`, and AES-GCM. It then authenticates the report ciphertext and checks SHA-256 of the PDF. A cryptographic failure stops the viewer.

The TEST ONLY case in `apps/android/test/fixtures/android003_test_only_report.json` was generated with `backend/app/core/crypto.py`. Negative tests cover wrong recipient, tampered ciphertext and signature, content digest, identity, invalid nonce, revoked signer and version mismatch. The opt-in live Android test consumes the artifact actually released from LAB-002 and a backup created by the existing Vite web keystore. Legacy signed records with unverifiable identity or version remain unavailable in the native viewer.

