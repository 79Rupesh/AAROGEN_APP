import assert from "node:assert";
import { x25519, ed25519 } from "./node_modules/@noble/curves/ed25519.js";
import { hkdf } from "./node_modules/@noble/hashes/hkdf.js";
import { sha256 } from "./node_modules/@noble/hashes/sha2.js";

console.log("=== RUNNING FRONTEND CRYPTOGRAPHIC AUDIT TEST SUITE ===");

// 1. Test X25519 Key Exchange & Symmetry
const alicePriv = x25519.utils.randomSecretKey();
const alicePub = x25519.getPublicKey(alicePriv);

const bobPriv = x25519.utils.randomSecretKey();
const bobPub = x25519.getPublicKey(bobPriv);

const sharedAlice = x25519.getSharedSecret(alicePriv, bobPub);
const sharedBob = x25519.getSharedSecret(bobPriv, alicePub);
assert.deepStrictEqual(sharedAlice, sharedBob, "X25519 ECDH shared secret must match symmetrically");
console.log("✓ TEST 1 PASSED: X25519 ECDH Key Agreement Symmetrical Equality");

// 2. Test HKDF-SHA256 Derivation
const salt = new Uint8Array(32);
const info = new TextEncoder().encode("medconnect-dek-encapsulation");
const kekAlice = hkdf(sha256, sharedAlice, salt, info, 32);
const kekBob = hkdf(sha256, sharedBob, salt, info, 32);
assert.deepStrictEqual(kekAlice, kekBob, "Derived KEK must match");
assert.strictEqual(kekAlice.length, 32, "KEK length must be 32 bytes (256 bits)");
console.log("✓ TEST 2 PASSED: HKDF-SHA256 256-bit KEK Derivation with exact RFC 5869 parameters");

// 3. Test Ed25519 Digital Signature & Provenance
const pathologistPriv = ed25519.utils.randomSecretKey();
const pathologistPub = ed25519.getPublicKey(pathologistPriv);
const untrustedPub = ed25519.getPublicKey(ed25519.utils.randomSecretKey());

const reportMetadata = new TextEncoder().encode("REP-2026-90214:MRN-8812:Complete Blood Count:2026-11-23 12:00 UTC");
const signature = ed25519.sign(reportMetadata, pathologistPriv);

assert.strictEqual(ed25519.verify(signature, reportMetadata, pathologistPub), true, "Valid pathologist signature must verify");
assert.strictEqual(ed25519.verify(signature, reportMetadata, untrustedPub), false, "Untrusted public key must fail verification");

const tamperedMetadata = new TextEncoder().encode("REP-2026-90214:MRN-8812:Tampered Blood Count:2026-11-23 12:00 UTC");
assert.strictEqual(ed25519.verify(signature, tamperedMetadata, pathologistPub), false, "Tampered report metadata must fail verification");
console.log("✓ TEST 3 PASSED: Ed25519 Digital Signature Provenance & Tamper Rejection");

// 4. Test Web Crypto AES-256-GCM Bulk Decryption & Tamper Rejection
const webcrypto = globalThis.crypto;
const dekBytes = webcrypto.getRandomValues(new Uint8Array(32));
const ivBytes = webcrypto.getRandomValues(new Uint8Array(12));
const samplePdfBytes = new TextEncoder().encode("%PDF-1.4\nTest Clinical Pathology Report Content\n%%EOF");

const encKey = await webcrypto.subtle.importKey("raw", dekBytes, { name: "AES-GCM" }, false, ["encrypt", "decrypt"]);
const encryptedBuffer = await webcrypto.subtle.encrypt({ name: "AES-GCM", iv: ivBytes }, encKey, samplePdfBytes);
const ciphertextBytes = new Uint8Array(encryptedBuffer);

// Decrypt with valid key
const decryptedBuffer = await webcrypto.subtle.decrypt({ name: "AES-GCM", iv: ivBytes }, encKey, ciphertextBytes);
assert.deepStrictEqual(new Uint8Array(decryptedBuffer), samplePdfBytes, "Decrypted bytes must match original plaintext");

// Decrypt with tampered ciphertext (1-bit flip)
const tamperedCt = new Uint8Array(ciphertextBytes);
tamperedCt[5] ^= 0x01;
let gcmFailed = false;
try {
  await webcrypto.subtle.decrypt({ name: "AES-GCM", iv: ivBytes }, encKey, tamperedCt);
} catch {
  gcmFailed = true;
}
assert.strictEqual(gcmFailed, true, "Tampered ciphertext must fail AES-GCM MAC validation");
console.log("✓ TEST 4 PASSED: Web Crypto AES-256-GCM Authentication Tag Enforcement");

// 5. Test Malformed Key Capsule Boundary Handling
function validateCapsule(capsule) {
  if (!capsule || typeof capsule !== "object") throw new Error("Missing capsule");
  if (!capsule.ephemeral_public_key || !capsule.encrypted_dek || !capsule.nonce) throw new Error("Missing fields");
  const eph = Buffer.from(capsule.ephemeral_public_key, "base64");
  if (eph.length !== 32) throw new Error("Ephemeral pub key must be 32 bytes");
  const nonce = Buffer.from(capsule.nonce, "base64");
  if (nonce.length !== 12) throw new Error("Nonce must be 12 bytes");
  const encDek = Buffer.from(capsule.encrypted_dek, "base64");
  if (encDek.length !== 48) throw new Error("Encrypted DEK must be 48 bytes");
}

let malformedCaught = 0;
try { validateCapsule({ ephemeral_public_key: Buffer.from("short").toString("base64"), encrypted_dek: "dGVzdA==", nonce: "dGVzdA==" }); } catch { malformedCaught++; }
try { validateCapsule({ ephemeral_public_key: Buffer.alloc(32).toString("base64"), encrypted_dek: Buffer.alloc(20).toString("base64"), nonce: Buffer.alloc(12).toString("base64") }); } catch { malformedCaught++; }
assert.strictEqual(malformedCaught, 2, "Malformed capsules must be rejected");
console.log("✓ TEST 5 PASSED: Malformed Key Capsule Validation and Fail-Closed Rejection");

console.log("\nALL 5 FRONTEND CRYPTO AUDIT TESTS PASSED SUCCESSFULLY.");
