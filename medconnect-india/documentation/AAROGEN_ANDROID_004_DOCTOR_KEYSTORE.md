# Doctor report keys

DoctorVault uses the existing version 1.0 browser-compatible encrypted envelope. PBKDF2-HMAC-SHA256 and AES-GCM protect the X25519 seed. New envelopes use the existing 600000 iteration implementation. The storage slot contains the environment, API origin and doctor user ID and is distinct from patient storage. Only an encrypted envelope is written through FlutterSecureStorage.

For initial registration the device keeps the encrypted candidate, requests a one-use challenge, derives the existing proof with X25519, HKDF and HMAC, and submits the public key and proof with create_only. The backend serializes enrollment and rejects replacing any prior registration through this route option. Registration never transmits a private key.

Import checks the active server registration and re-derives the public key after authenticated decryption. Corrupt, mismatched and wrong-passphrase inputs cannot unlock the vault. Export presents the encrypted JSON for explicit private transfer. The user must protect it and the passphrase separately. There is no recovery bypass. Android key rotation remains unavailable pending an approved rewrapping procedure. The existing server/browser key lifecycle is preserved.

Locking, timeout, backgrounding and workspace disposal clear owned seed buffers. Managed strings, platform copies and previously exported backups cannot be guaranteed erased.
