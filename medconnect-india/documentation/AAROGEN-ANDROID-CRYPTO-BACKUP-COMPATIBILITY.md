# AAROGEN Android encrypted backup compatibility

The Android vault uses the same envelope as the existing web keystore in `frontend-vite/src/lib/crypto/keystore.ts`. The JSON fields are `version`, `kdf`, `iterations`, `salt`, `iv`, `ciphertext`, `publicKey`, and `created_at`. The version is `1.0`. A 600,000-round PBKDF2-HMAC-SHA256 derivation from the passphrase and fresh salt supplies the AES-GCM key for the X25519 private seed.

First-time Android enrollment saves a passphrase-protected draft in Android secure storage before sending the public key. The server receives `public_key` and `create_only`. When a reply is lost after commit, Android resumes only if the local draft matches the registered public key. A different registered key requires the existing compatible backup.

The export is encrypted JSON. Closing the export, locking the vault, or leaving its workspace clears the presented backup. Android wipes owned mutable plaintext buffers after use. Managed runtime strings and platform channel buffers have their own lifetimes, so the implementation limits their use and does not claim guaranteed erasure of every copy.

The emulator passed first enrollment with the real FastAPI public-key endpoint, then recovered from an intentionally lost HTTP response without sending a second registration or replacing the committed key. It exported the encrypted backup, imported it on the same device, and rejected the wrong passphrase, changed ciphertext, unsupported version, and a backup for a different registered key. The Android importer also unlocked a backup created by the Vite keystore in isolated Chromium. [Closure test report](AAROGEN-ANDROID-003-FIX-TEST-REPORT.md)

Chromium imported the Android-produced JSON with the registered public key as its expected key. The existing Vite importer parsed the envelope and its keystore decrypted the 32-byte private seed in browser memory. The fixture checked all envelope fields and cleared the returned seed after verification. [Browser compatibility fixture](../frontend/e2e/android003-fix-browser.mjs)

The device was force-stopped and launched in a second Flutter test process. Android restored the protected refresh token, obtained a live session from FastAPI, imported the encrypted backup, reproduced the export, then locked the vault and signed out. Both selected Android cases and the isolated Chromium import passed.
