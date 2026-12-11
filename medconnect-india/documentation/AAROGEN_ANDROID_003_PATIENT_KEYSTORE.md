# AAROGEN ANDROID-003 patient keystore

`patient_vault.dart` binds encrypted local JSON to the authenticated account ID and origin using Android-backed secure storage. `report_crypto.dart` implements the existing web v1.0 envelope with PBKDF2-HMAC-SHA256, a 16-byte salt and AES-GCM. Creation uses 600,000 iterations. Import validates envelope bounds, registered public key, decrypted seed/public key pair and current account. The app supports an explicit lock and encrypted JSON import and export. Express export is displayed as encrypted JSON.

First enrollment is a local/debug workflow. The encrypted backup is stored before public-only registration. Conditional creation in `PUT /api/v1/patients/me/public-key` refuses to overwrite a different key under the row lock. Scope changes and app backgrounding clear in-memory key state. Approved clinical key rotation, recovery if every backup is lost and automatically managed cross-device keys remain out of scope. Health ID recovery uses the separate ANDROID-002 workflow.

