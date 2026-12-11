import { x25519, ed25519 } from "@noble/curves/ed25519.js";
import { hkdf } from "@noble/hashes/hkdf.js";
import { sha256 } from "@noble/hashes/sha2.js";

export interface KeyCapsule {
  encrypted_dek: string;
  nonce: string;
  ephemeral_public_key: string;
  aad_context?: string;
}

export interface EncryptedReportBundle {
  report_id: string;
  report_number: string;
  ciphertext: string;
  nonce: string;
  key_capsule: KeyCapsule;
  ed25519_signature?: string;
  pathologist_public_key?: string;
}

/**
 * Base64 string to Uint8Array decoder (RFC 4648 compatible)
 */
export function base64ToUint8Array(b64: string): Uint8Array {
  const binaryString = atob(b64.trim());
  const bytes = new Uint8Array(binaryString.length);
  for (let i = 0; i < binaryString.length; i++) {
    bytes[i] = binaryString.charCodeAt(i);
  }
  return bytes;
}

/**
 * Uint8Array to Base64 string encoder
 */
export function uint8ArrayToBase64(bytes: Uint8Array): string {
  let binaryString = "";
  const len = bytes.byteLength;
  for (let i = 0; i < len; i++) {
    binaryString += String.fromCharCode(bytes[i]);
  }
  return btoa(binaryString);
}

/**
 * Hex string to Uint8Array
 */
export function hexToUint8Array(hex: string): Uint8Array {
  const cleanHex = hex.trim().replace(/^0x/, "");
  if (cleanHex.length % 2 !== 0) {
    throw new Error("Invalid hex string length");
  }
  const bytes = new Uint8Array(cleanHex.length / 2);
  for (let i = 0; i < cleanHex.length; i += 2) {
    bytes[i / 2] = parseInt(cleanHex.substring(i, i + 2), 16);
  }
  return bytes;
}

/**
 * Uint8Array to Hex string
 */
export function uint8ArrayToHex(bytes: Uint8Array): string {
  return Array.from(bytes)
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

/**
 * Generates an X25519 key exchange pair (Curve25519)
 */
export function generateX25519KeyPair(): { privateKey: Uint8Array; publicKey: Uint8Array } {
  const privateKey = x25519.utils.randomSecretKey();
  const publicKey = x25519.getPublicKey(privateKey);
  return { privateKey, publicKey };
}

export function publicKeyForVault(privateKey: Uint8Array): Uint8Array {
  return x25519.getPublicKey(privateKey);
}

/**
 * Computes raw ECDH shared secret using X25519
 */
export function computeSharedSecret(privateKey: Uint8Array, peerPublicKey: Uint8Array): Uint8Array {
  if (privateKey.length !== 32 || peerPublicKey.length !== 32) {
    throw new Error("Invalid X25519 key length; expected exactly 32 bytes");
  }
  return x25519.getSharedSecret(privateKey, peerPublicKey);
}

/**
 * Derives a 256-bit Key Encryption Key (KEK) using HKDF-SHA256
 * Matching backend parameters: salt=zeros(32), info="medconnect-dek-encapsulation"
 */
export function deriveKek(sharedSecret: Uint8Array): Uint8Array {
  const salt = new Uint8Array(32); // RFC 5869 null salt maps to HashLen zeros
  const info = new TextEncoder().encode("medconnect-dek-encapsulation");
  return hkdf(sha256, sharedSecret, salt, info, 32);
}

/**
 * Symmetrically encrypts plaintext using Web Crypto API hardware-accelerated AES-256-GCM
 */
export async function encryptAesGcm(
  plaintext: Uint8Array,
  keyBytes: Uint8Array,
  aadBytes?: Uint8Array
): Promise<{ ciphertext: Uint8Array; nonce: Uint8Array }> {
  if (keyBytes.length !== 32) {
    throw new Error("Invalid AES key length; expected 256-bit (32 bytes)");
  }
  const nonce = window.crypto.getRandomValues(new Uint8Array(12));
  const cryptoKey = await window.crypto.subtle.importKey(
    "raw",
    keyBytes as unknown as BufferSource,
    { name: "AES-GCM" },
    false,
    ["encrypt"]
  );
  const algo: AesGcmParams = {
    name: "AES-GCM",
    iv: nonce as unknown as BufferSource,
    tagLength: 128,
  };
  if (aadBytes && aadBytes.length > 0) {
    algo.additionalData = aadBytes as unknown as BufferSource;
  }
  const ciphertextBuffer = await window.crypto.subtle.encrypt(
    algo,
    cryptoKey,
    plaintext as unknown as BufferSource
  );
  return { ciphertext: new Uint8Array(ciphertextBuffer), nonce };
}

/**
 * Symmetrically decrypts ciphertext using Web Crypto API hardware-accelerated AES-256-GCM
 */
export async function decryptAesGcm(
  ciphertextWithTag: Uint8Array,
  nonce: Uint8Array,
  keyBytes: Uint8Array,
  aadBytes?: Uint8Array
): Promise<ArrayBuffer> {
  if (keyBytes.length !== 32) {
    throw new Error("Invalid AES key length; expected 256-bit (32 bytes)");
  }
  if (nonce.length !== 12) {
    throw new Error("Invalid GCM nonce length; expected 96-bit (12 bytes)");
  }

  const cryptoKey = await window.crypto.subtle.importKey(
    "raw",
    keyBytes as unknown as BufferSource,
    { name: "AES-GCM" },
    false,
    ["decrypt"]
  );

  const algo: AesGcmParams = {
    name: "AES-GCM",
    iv: nonce as unknown as BufferSource,
    tagLength: 128, // standard 16-byte authentication tag
  };
  if (aadBytes && aadBytes.length > 0) {
    algo.additionalData = aadBytes as unknown as BufferSource;
  }

  return await window.crypto.subtle.decrypt(
    algo,
    cryptoKey,
    ciphertextWithTag as unknown as BufferSource
  );
}

/**
 * Unwraps an encrypted Data Encryption Key (DEK) from a KeyCapsule with strict envelope validation
 */
export async function unwrapReportKey(
  capsule: KeyCapsule,
  recipientPrivateKey: Uint8Array,
  expectedAad?: string
): Promise<Uint8Array> {
  if (!capsule || typeof capsule !== "object") {
    throw new Error("Malformed key capsule: capsule envelope is missing or invalid");
  }
  if (!capsule.ephemeral_public_key || !capsule.encrypted_dek || !capsule.nonce) {
    throw new Error("Malformed key capsule: required cryptographic fields missing");
  }
  if (recipientPrivateKey.length !== 32) {
    throw new Error("Invalid private key: expected exactly 32 bytes");
  }
  if (expectedAad && capsule.aad_context && capsule.aad_context !== expectedAad) {
    throw new Error("Key capsule AAD context mismatch: capsule does not match authorized scope.");
  }

  const ephemeralPubKey = base64ToUint8Array(capsule.ephemeral_public_key);
  if (ephemeralPubKey.length !== 32) {
    throw new Error("Malformed key capsule: ephemeral public key must be exactly 32 bytes");
  }

  const nonce = base64ToUint8Array(capsule.nonce);
  if (nonce.length !== 12) {
    throw new Error("Malformed key capsule: nonce must be exactly 12 bytes");
  }

  const encryptedDek = base64ToUint8Array(capsule.encrypted_dek);
  if (encryptedDek.length !== 48) {
    throw new Error("Malformed key capsule: encrypted DEK must be 48 bytes (32-byte key + 16-byte authentication tag)");
  }

  const aadStr = expectedAad || capsule.aad_context;
  const aadBytes = aadStr ? new TextEncoder().encode(aadStr) : undefined;

  const sharedSecret = computeSharedSecret(recipientPrivateKey, ephemeralPubKey);
  const kek = deriveKek(sharedSecret);

  try {
    const rawDekBuffer = await decryptAesGcm(encryptedDek, nonce, kek, aadBytes);
    return new Uint8Array(rawDekBuffer);
  } finally {
    // Zero-out transient cryptographic key material (reduces typed array memory window)
    sharedSecret.fill(0);
    kek.fill(0);
  }
}

/**
 * Wraps a plaintext DEK for a target X25519 recipient public key using ephemeral ECDH + HKDF + AES-GCM + AAD
 */
export async function wrapDekForRecipient(
  dekBytes: Uint8Array,
  recipientPublicKey: Uint8Array,
  aadContext: string
): Promise<KeyCapsule> {
  if (dekBytes.length !== 32) {
    throw new Error("Invalid DEK length; expected 32 bytes");
  }
  if (recipientPublicKey.length !== 32) {
    throw new Error("Invalid recipient public key length; expected 32 bytes");
  }
  const ephemeral = generateX25519KeyPair();
  const sharedSecret = computeSharedSecret(ephemeral.privateKey, recipientPublicKey);
  const kek = deriveKek(sharedSecret);
  const aadBytes = new TextEncoder().encode(aadContext);

  try {
    const { ciphertext, nonce } = await encryptAesGcm(dekBytes, kek, aadBytes);
    return {
      encrypted_dek: uint8ArrayToBase64(ciphertext),
      nonce: uint8ArrayToBase64(nonce),
      ephemeral_public_key: uint8ArrayToBase64(ephemeral.publicKey),
      aad_context: aadContext,
    };
  } finally {
    ephemeral.privateKey.fill(0);
    sharedSecret.fill(0);
    kek.fill(0);
  }
}

/**
 * Computes canonical colon-separated SHA-256 fingerprint of a 32-byte X25519 public key
 */
export async function computeX25519Fingerprint(publicKey: Uint8Array): Promise<string> {
  const hashBuf = await window.crypto.subtle.digest("SHA-256", publicKey as unknown as BufferSource);
  const hex = uint8ArrayToHex(new Uint8Array(hashBuf)).toUpperCase();
  const parts: string[] = [];
  for (let i = 0; i < 32; i += 4) {
    parts.push(hex.slice(i, i + 4));
  }
  return parts.join(":");
}

/**
 * Builds canonical AES-GCM AAD matching backend build_doctor_capsule_aad
 */
export function buildDoctorCapsuleAad(params: {
  consentId: string;
  globalPatientId: string;
  doctorUserId: string;
  reportId: string;
  doctorKeyVersion: number;
  doctorKeyFingerprint: string;
}): string {
  return (
    `medconnect:v1:consent=${params.consentId}:patient=${params.globalPatientId}:` +
    `doctor=${params.doctorUserId}:report=${params.reportId}:dkey_ver=${params.doctorKeyVersion}:` +
    `dkey_fp=${params.doctorKeyFingerprint}`
  );
}

/**
 * Computes X25519 ECDH Proof-of-Possession HMAC-SHA256 MAC matching backend compute_doctor_key_pop_mac
 */
export async function computeDoctorKeyPopMac(
  doctorPrivateKey: Uint8Array,
  serverEphemeralPublicB64: string,
  userId: string,
  doctorPublicB64: string,
  challengeNonceB64: string
): Promise<string> {
  const serverPub = base64ToUint8Array(serverEphemeralPublicB64);
  const nonceBytes = base64ToUint8Array(challengeNonceB64);
  const shared = computeSharedSecret(doctorPrivateKey, serverPub);
  const popKey = hkdf(sha256, shared, nonceBytes, new TextEncoder().encode("medconnect-doctor-key-pop"), 32);

  try {
    const hmacKey = await window.crypto.subtle.importKey(
      "raw",
      popKey as unknown as BufferSource,
      { name: "HMAC", hash: "SHA-256" },
      false,
      ["sign"]
    );
    const msg = new TextEncoder().encode(`enroll:${userId}:${doctorPublicB64}:${challengeNonceB64}`);
    const sigBuf = await window.crypto.subtle.sign("HMAC", hmacKey, msg);
    return uint8ArrayToBase64(new Uint8Array(sigBuf));
  } finally {
    shared.fill(0);
    popKey.fill(0);
  }
}

/**
 * Decrypts a full encrypted medical report PDF inside the browser sandbox
 * Returns an in-memory application/pdf Blob
 */
export async function decryptReportPdf(
  ciphertextB64: string,
  nonceB64: string,
  capsule: KeyCapsule,
  recipientPrivateKey: Uint8Array,
  expectedAad?: string
): Promise<Blob> {
  if (!ciphertextB64 || !nonceB64) {
    throw new Error("Invalid decryption request: missing ciphertext or nonce");
  }

  const dek = await unwrapReportKey(capsule, recipientPrivateKey, expectedAad);
  const ciphertextBytes = base64ToUint8Array(ciphertextB64);
  const nonceBytes = base64ToUint8Array(nonceB64);

  if (nonceBytes.length !== 12) {
    throw new Error("Invalid document nonce length: expected 12 bytes");
  }
  if (ciphertextBytes.length < 17) {
    throw new Error("Invalid document ciphertext: payload too short to contain 16-byte GCM authentication tag");
  }

  try {
    const plaintextBuffer = await decryptAesGcm(ciphertextBytes, nonceBytes, dek);
    return new Blob([plaintextBuffer], { type: "application/pdf" });
  } finally {
    dek.fill(0);
  }
}

/**
 * Computes SHA-256 hex digest of a Blob or ArrayBuffer using Web Crypto API
 */
export async function computeBlobSha256Hex(blob: Blob): Promise<string> {
  const buf = await blob.arrayBuffer();
  const hashBuf = await window.crypto.subtle.digest("SHA-256", buf);
  return uint8ArrayToHex(new Uint8Array(hashBuf));
}

/**
 * Verifies the pathologist's Ed25519 digital signature against canonical report payload.
 * Supports both Base64 (backend standard) and Hex signature encodings.
 */
export function verifyReportSignature(
  metadataPayload: string,
  signatureInput: string,
  pathologistPublicKeyHex: string
): boolean {
  try {
    const cleanSig = signatureInput.trim();
    const sigBytes = /^[0-9a-fA-F]{128}$/.test(cleanSig)
      ? hexToUint8Array(cleanSig)
      : base64ToUint8Array(cleanSig);
    const pubBytes = hexToUint8Array(pathologistPublicKeyHex);
    const dataBytes = new TextEncoder().encode(metadataPayload);
    return ed25519.verify(sigBytes, dataBytes, pubBytes);
  } catch {
    return false;
  }
}
