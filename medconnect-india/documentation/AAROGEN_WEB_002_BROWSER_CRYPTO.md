# AAROGEN — WEB-002 Browser Cryptography

## 1. Protocol Compatibility (`frontend-vite/src/lib/crypto/reportCrypto.ts`)
- **Packages:** `@noble/curves@^2.4.0` (`x25519`, `ed25519`) and `@noble/hashes@^2.4.0` (`hkdf`, `sha256`).
- **Key Encapsulation:** X25519 ECDH (`x25519.getSharedSecret`) -> HKDF-SHA256 (`salt = 32 zero bytes`, `info = "medconnect-dek-encapsulation"`) -> AES-256-GCM unwrap of 48-byte `encrypted_dek` (32-byte DEK + 16-byte tag) with 12-byte nonce and optional `aad_context`.
- **PDF Decryption & Integrity:** AES-256-GCM decryption of report `ciphertext` with 12-byte `nonce`, followed by SHA-256 digest verification (`computeBlobSha256Hex(blob) === content_sha256`).
- **Signature Verification:** Ed25519 verification (`ed25519.verify`) of `metadata_payload` against `signer_public_key_hex` (supports Base64 and 128-char hex signatures).
- **Fail-Closed Guarantees:**
  - Rejects missing `signer_public_key_hex`, missing `signature_ed25519`, or `signer_key_status === "REVOKED"`.
  - Never transmits private keys to the backend; zeroes transient `sharedSecret`, `kek`, `dek`, and private key buffers in `finally`.
  - Never persists plaintext PDFs in `localStorage`, `IndexedDB`, or `Cache Storage`; revokes `URL.createObjectURL` on modal close/unmount.
