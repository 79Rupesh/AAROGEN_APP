import { x25519, ed25519 } from "@noble/curves/ed25519.js";
import { hkdf } from "@noble/hashes/hkdf.js";
import { hmac } from "@noble/hashes/hmac.js";
import { sha256 } from "@noble/hashes/sha2.js";

export interface KeyCapsule {
  encrypted_dek: string;
  nonce: string;
  ephemeral_public_key: string;
  aad_context?: string;
}

export interface EncryptedReportResponse {
  lifecycle?: string;
  tenant_id?: string;
  order_id?: string;
  report_version?: number;
  patient_public_key?: string;
  issuance?: {id:string;number:number;source:string;key:string;site:string;challenge:string;issued:number;context:string};
  report_id: string;
  report_number: string;
  test_title: string;
  laboratory_name: string;
  ciphertext: string;
  nonce: string;
  key_capsule: KeyCapsule;
  content_sha256: string;
  signature_ed25519: string;
  signer_public_key_hex: string;
  metadata_payload: string;
  reported_at: string;
  signer_key_status?: string;
}

export function base64ToUint8Array(b64: string): Uint8Array {
  const binaryString = atob(b64.trim());
  const bytes = new Uint8Array(binaryString.length);
  for (let i = 0; i < binaryString.length; i++) {
    bytes[i] = binaryString.charCodeAt(i);
  }
  return bytes;
}

export function uint8ArrayToBase64(bytes: Uint8Array): string {
  let binaryString = "";
  for (let i = 0; i < bytes.byteLength; i++) {
    binaryString += String.fromCharCode(bytes[i]);
  }
  return btoa(binaryString);
}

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

export function uint8ArrayToHex(bytes: Uint8Array): string {
  return Array.from(bytes)
    .map((b) => b.toString(16).padStart(2, "0"))
    .join("");
}

export function generateX25519KeyPair(): { privateKey: Uint8Array; publicKey: Uint8Array } {
  const privateKey = x25519.utils.randomSecretKey();
  const publicKey = x25519.getPublicKey(privateKey);
  return { privateKey, publicKey };
}

export function generateEd25519KeyPair(): { privateKey: Uint8Array; publicKeyHex: string } {
  const privateKey = ed25519.utils.randomSecretKey();
  const publicKeyHex = uint8ArrayToHex(ed25519.getPublicKey(privateKey));
  return { privateKey, publicKeyHex };
}

export function signReportEd25519(payload: string | Uint8Array, privateKey: Uint8Array): string {
  if (privateKey.length !== 32) {
    throw new Error("Invalid Ed25519 private key length; expected 32 bytes.");
  }
  const msg = typeof payload === "string" ? new TextEncoder().encode(payload) : payload;
  return uint8ArrayToBase64(ed25519.sign(msg, privateKey));
}

export function publicKeyForVault(privateKey: Uint8Array): Uint8Array {
  if (privateKey.length !== 32) {
    throw new Error("Invalid X25519 private key length; expected exactly 32 bytes");
  }
  return x25519.getPublicKey(privateKey);
}

export function computeSharedSecret(privateKey: Uint8Array, peerPublicKey: Uint8Array): Uint8Array {
  if (privateKey.length !== 32 || peerPublicKey.length !== 32) {
    throw new Error("Invalid X25519 key length; expected exactly 32 bytes");
  }
  return x25519.getSharedSecret(privateKey, peerPublicKey);
}

/**
 * Derives a 256-bit Key Encryption Key (KEK) using HKDF-SHA256
 * matching backend parameters: salt=zeros(32), info="medconnect-dek-encapsulation".
 */
export function deriveKek(sharedSecret: Uint8Array): Uint8Array {
  const salt = new Uint8Array(32);
  const info = new TextEncoder().encode("medconnect-dek-encapsulation");
  return hkdf(sha256, sharedSecret, salt, info, 32);
}

/**
 * Computes X25519 ECDH Proof-of-Possession HMAC-SHA256 MAC matching backend
 * `compute_doctor_key_pop_mac` for `/doctors/encryption-key` enrollment.
 */
export function computeDoctorKeyPopMac(
  doctorPrivateKey: Uint8Array,
  serverEphemeralPublicKeyB64: string,
  userId: string,
  doctorPublicKeyB64: string,
  challengeNonceB64: string
): string {
  const serverPub = base64ToUint8Array(serverEphemeralPublicKeyB64);
  const shared = computeSharedSecret(doctorPrivateKey, serverPub);
  const salt = base64ToUint8Array(challengeNonceB64);
  const info = new TextEncoder().encode("medconnect-doctor-key-pop");
  const popKey = hkdf(sha256, shared, salt, info, 32);
  const msg = new TextEncoder().encode(
    `enroll:${userId}:${doctorPublicKeyB64.trim()}:${challengeNonceB64.trim()}`
  );
  try {
    const mac = hmac(sha256, popKey, msg);
    return uint8ArrayToBase64(mac);
  } finally {
    shared.fill(0);
    popKey.fill(0);
  }
}

export async function encryptAesGcm(
  plaintext: Uint8Array,
  keyBytes: Uint8Array,
  aadBytes?: Uint8Array
): Promise<{ ciphertext: Uint8Array; nonce: Uint8Array }> {
  if (keyBytes.length !== 32) {
    throw new Error("Invalid AES key length; expected 256-bit (32 bytes)");
  }
  const nonce = globalThis.crypto.getRandomValues(new Uint8Array(12));
  const cryptoKey = await globalThis.crypto.subtle.importKey(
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
  const buf = await globalThis.crypto.subtle.encrypt(
    algo,
    cryptoKey,
    plaintext as unknown as BufferSource
  );
  return { ciphertext: new Uint8Array(buf), nonce };
}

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
  const cryptoKey = await globalThis.crypto.subtle.importKey(
    "raw",
    keyBytes as unknown as BufferSource,
    { name: "AES-GCM" },
    false,
    ["decrypt"]
  );
  const algo: AesGcmParams = {
    name: "AES-GCM",
    iv: nonce as unknown as BufferSource,
    tagLength: 128,
  };
  if (aadBytes && aadBytes.length > 0) {
    algo.additionalData = aadBytes as unknown as BufferSource;
  }
  return await globalThis.crypto.subtle.decrypt(
    algo,
    cryptoKey,
    ciphertextWithTag as unknown as BufferSource
  );
}

export async function wrapDekForRecipient(
  dekBytes: Uint8Array,
  recipientPublicKey: Uint8Array,
  aadContext?: string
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
  const aadBytes = aadContext ? new TextEncoder().encode(aadContext) : undefined;

  try {
    const { ciphertext, nonce } = await encryptAesGcm(dekBytes, kek, aadBytes);
    return {
      encrypted_dek: uint8ArrayToBase64(ciphertext),
      nonce: uint8ArrayToBase64(nonce),
      ephemeral_public_key: uint8ArrayToBase64(ephemeral.publicKey),
      ...(aadContext ? { aad_context: aadContext } : {}),
    };
  } finally {
    ephemeral.privateKey.fill(0);
    sharedSecret.fill(0);
    kek.fill(0);
  }
}

export async function unwrapReportKey(
  capsule: KeyCapsule,
  recipientPrivateKey: Uint8Array,
  expectedAad?: string
): Promise<Uint8Array> {
  if (!capsule || typeof capsule !== "object") {
    throw new Error("Malformed key capsule: capsule envelope is missing");
  }
  if (!capsule.ephemeral_public_key || !capsule.encrypted_dek || !capsule.nonce) {
    throw new Error("Malformed key capsule: required cryptographic fields missing");
  }
  if (recipientPrivateKey.length !== 32) {
    throw new Error("Invalid private key: expected exactly 32 bytes");
  }
  if (expectedAad && capsule.aad_context && capsule.aad_context !== expectedAad) {
    throw new Error("Key capsule AAD context mismatch");
  }

  const ephemeralPubKey = base64ToUint8Array(capsule.ephemeral_public_key);
  if (ephemeralPubKey.length !== 32) {
    throw new Error("Malformed key capsule: ephemeral public key must be 32 bytes");
  }
  const nonce = base64ToUint8Array(capsule.nonce);
  if (nonce.length !== 12) {
    throw new Error("Malformed key capsule: nonce must be 12 bytes");
  }
  const encryptedDek = base64ToUint8Array(capsule.encrypted_dek);
  if (encryptedDek.length !== 48) {
    throw new Error("Malformed key capsule: encrypted DEK must be 48 bytes");
  }

  const aadStr = expectedAad || capsule.aad_context;
  const aadBytes = aadStr ? new TextEncoder().encode(aadStr) : undefined;
  const sharedSecret = computeSharedSecret(recipientPrivateKey, ephemeralPubKey);
  const kek = deriveKek(sharedSecret);

  try {
    const rawDekBuffer = await decryptAesGcm(encryptedDek, nonce, kek, aadBytes);
    return new Uint8Array(rawDekBuffer);
  } finally {
    sharedSecret.fill(0);
    kek.fill(0);
  }
}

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
    throw new Error("Invalid document ciphertext: missing GCM authentication tag");
  }

  try {
    const plaintextBuffer = await decryptAesGcm(ciphertextBytes, nonceBytes, dek);
    return new Blob([plaintextBuffer], { type: "application/pdf" });
  } finally {
    dek.fill(0);
  }
}

export async function readBlobAsArrayBuffer(blob: Blob): Promise<ArrayBuffer> {
  if (typeof blob.arrayBuffer === "function") {
    return await blob.arrayBuffer();
  }
  return await new Promise<ArrayBuffer>((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result as ArrayBuffer);
    reader.onerror = () => reject(reader.error || new Error("Failed to read Blob"));
    reader.readAsArrayBuffer(blob);
  });
}

export async function computeBlobSha256Hex(blob: Blob): Promise<string> {
  const buf = await readBlobAsArrayBuffer(blob);
  const hashBuf = await globalThis.crypto.subtle.digest("SHA-256", buf);
  return uint8ArrayToHex(new Uint8Array(hashBuf));
}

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

/**
 * Fail-closed verification & decryption pipeline for EncryptedReportResponse.
 * Rejects missing/revoked signer keys, invalid Ed25519 signatures, GCM failures,
 * and SHA-256 digest mismatches before returning an in-memory PDF Blob.
 */
export async function verifyAndDecryptReportBundle(
  bundle: EncryptedReportResponse,
  recipientPrivateKey: Uint8Array,
  expectedAad?: string
): Promise<Blob> {
  if (bundle.signer_key_status && bundle.signer_key_status.toUpperCase() === "REVOKED") {
    throw new Error("Pathologist signing key has been revoked; report cannot be trusted.");
  }
  if (!bundle.signer_public_key_hex || !bundle.signature_ed25519 || !bundle.metadata_payload) {
    throw new Error("Report is missing pathologist public key or Ed25519 signature.");
  }

  if (bundle.lifecycle && !["CURRENT","SUPERSEDED"].includes(bundle.lifecycle)) {
    throw new Error("Report withdrawn or on hold.");
  }
  if (bundle.issuance || bundle.metadata_payload.startsWith("aarogen-report:v2:")) {
    const meta=bundle.issuance;
    const recipient=bundle.patient_public_key || uint8ArrayToBase64(x25519.getPublicKey(recipientPrivateKey));
    if (!meta || meta.number<2 || meta.number!==bundle.report_version || meta.id!==bundle.report_id ||
        !bundle.tenant_id || !bundle.order_id || bundle.signer_key_status!=="ACTIVE" ||
        bundle.metadata_payload!==["aarogen-report","v2",bundle.tenant_id,bundle.order_id,recipient,
          bundle.content_sha256,meta.id,meta.number,meta.source,meta.key,meta.site,meta.challenge,meta.issued,meta.context].join(":")) {
      throw new Error("Signed report version mismatch.");
    }
  }
  const sigValid = verifyReportSignature(
    bundle.metadata_payload,
    bundle.signature_ed25519,
    bundle.signer_public_key_hex
  );
  if (!sigValid) {
    throw new Error("Ed25519 pathologist signature verification failed.");
  }

  const fields=bundle.metadata_payload.split(":");
  let bound=fields[0]==="aarogen-report" ? fields[5]===bundle.content_sha256 :
    fields.at(-1)===bundle.content_sha256;
  if(bundle.metadata_payload.trimStart().startsWith("{")){
    try{
      const legacy=JSON.parse(bundle.metadata_payload);
      bound=legacy.report_id===bundle.report_id && legacy.content_sha256===bundle.content_sha256;
    }catch{bound=false;}
  }
  if (!bound) {
    throw new Error("Signed SHA-256 digest mismatch.");
  }
  const pdfBlob = await decryptReportPdf(
    bundle.ciphertext,
    bundle.nonce,
    bundle.key_capsule,
    recipientPrivateKey,
    expectedAad
  );

  if (!bundle.content_sha256) {
    throw new Error("Report bundle missing expected SHA-256 content digest.");
  }
  const actualDigest = await computeBlobSha256Hex(pdfBlob);
  if (actualDigest.toLowerCase() !== bundle.content_sha256.trim().toLowerCase()) {
    throw new Error("Decrypted PDF SHA-256 digest mismatch; file integrity compromised.");
  }

  return pdfBlob;
}
