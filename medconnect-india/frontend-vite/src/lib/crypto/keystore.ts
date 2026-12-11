import {
  base64ToUint8Array,
  generateX25519KeyPair,
  publicKeyForVault,
  uint8ArrayToBase64,
} from "./reportCrypto";

export interface EncryptedVaultEnvelope {
  version: "1.0";
  kdf: "PBKDF2-HMAC-SHA256";
  iterations: number;
  salt: string; // Base64 16 bytes
  iv: string; // Base64 12 bytes
  ciphertext: string; // Base64 encrypted 32-byte private key + 16-byte GCM tag
  publicKey: string; // Base64 32-byte X25519 public key
  created_at: string;
}

export interface UnlockVaultOptions {
  expectedPublicKey?: string | null;
  keyStatus?: string | null;
}

const VAULT_STORAGE_KEY = "medconnect_patient_vault_envelope";
const DOCTOR_VAULT_STORAGE_KEY = "medconnect_doctor_vault_envelope";
const PBKDF2_ITERATIONS = 600000;

let vaultOwner: string | null = null;
let ownerGeneration = 0;

// Transient in-memory key buffers (never persisted in localStorage, sessionStorage, or IndexedDB)
let activeInMemoryPrivateKey: Uint8Array | null = null;
let activeInMemoryPublicKey: Uint8Array | null = null;
let activeDoctorPrivateKey: Uint8Array | null = null;
let activeDoctorPublicKey: Uint8Array | null = null;

export function selectVaultOwner(owner: string | null): void {
  if (vaultOwner !== owner) {
    lockVault();
    lockDoctorVault();
    vaultOwner = owner;
    ownerGeneration++;
  }
}

function requireCurrentOwner(started: number): void {
  if (vaultOwner === null || ownerGeneration !== started) {
    throw new Error("The signed-in account changed. Reopen the vault.");
  }
}

export function sameVaultKey(first: string, second: string): boolean {
  const normalize = (key: string): string | null => {
    const text = key.trim();
    if (!/^[A-Za-z0-9+/]{43}=?$/.test(text)) return null;
    try {
      const bytes = base64ToUint8Array(text);
      if (bytes.length !== 32) return null;
      const canonical = uint8ArrayToBase64(bytes);
      return bytes.some((b) => b !== 0) && (text === canonical || `${text}=` === canonical)
        ? canonical
        : null;
    } catch {
      return null;
    }
  };
  const a = normalize(first);
  const b = normalize(second);
  return a !== null && a === b;
}

export function adoptLegacyVaults(owner: string, patientKey?: string | null): void {
  if (vaultOwner !== owner || !patientKey || typeof localStorage === "undefined") return;
  try {
    const raw = localStorage.getItem(VAULT_STORAGE_KEY);
    if (
      raw &&
      sameVaultKey(importVaultJson(raw).publicKey, patientKey) &&
      !localStorage.getItem(`${VAULT_STORAGE_KEY}:${owner}`)
    ) {
      localStorage.setItem(`${VAULT_STORAGE_KEY}:${owner}`, raw);
      localStorage.removeItem(VAULT_STORAGE_KEY);
    }
  } catch {
    // Keep original encrypted backup if browser storage is unavailable or malformed.
  }
}

export async function deriveVaultKey(
  passphrase: string,
  salt: Uint8Array,
  iterations = PBKDF2_ITERATIONS
): Promise<CryptoKey> {
  const enc = new TextEncoder();
  const baseKey = await globalThis.crypto.subtle.importKey(
    "raw",
    enc.encode(passphrase),
    { name: "PBKDF2" },
    false,
    ["deriveKey"]
  );

  return await globalThis.crypto.subtle.deriveKey(
    {
      name: "PBKDF2",
      salt: salt as unknown as BufferSource,
      iterations,
      hash: "SHA-256",
    },
    baseKey,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"]
  );
}

/**
 * Creates a new PBKDF2-HMAC-SHA256 + AES-256-GCM encrypted patient keystore envelope
 * wrapping a freshly generated X25519 keypair.
 */
export async function createPatientVault(
  passphrase: string
): Promise<{ envelope: EncryptedVaultEnvelope; privateKey: Uint8Array; publicKey: Uint8Array }> {
  if (!passphrase || passphrase.length < 8) {
    throw new Error("Passphrase must be at least 8 characters long.");
  }

  const started = ownerGeneration;
  const { privateKey, publicKey } = generateX25519KeyPair();
  const salt = globalThis.crypto.getRandomValues(new Uint8Array(16));
  const iv = globalThis.crypto.getRandomValues(new Uint8Array(12));

  try {
    const vaultKey = await deriveVaultKey(passphrase, salt, PBKDF2_ITERATIONS);
    const encryptedBuffer = await globalThis.crypto.subtle.encrypt(
      { name: "AES-GCM", iv: iv as unknown as BufferSource },
      vaultKey,
      privateKey as unknown as BufferSource
    );

    const envelope: EncryptedVaultEnvelope = {
      version: "1.0",
      kdf: "PBKDF2-HMAC-SHA256",
      iterations: PBKDF2_ITERATIONS,
      salt: uint8ArrayToBase64(salt),
      iv: uint8ArrayToBase64(iv),
      ciphertext: uint8ArrayToBase64(new Uint8Array(encryptedBuffer)),
      publicKey: uint8ArrayToBase64(publicKey),
      created_at: new Date().toISOString(),
    };

    requireCurrentOwner(started);
    if (activeInMemoryPrivateKey) activeInMemoryPrivateKey.fill(0);
    activeInMemoryPrivateKey = new Uint8Array(privateKey);
    activeInMemoryPublicKey = new Uint8Array(publicKey);

    return { envelope, privateKey, publicKey };
  } catch (err) {
    privateKey.fill(0);
    throw err;
  }
}

/**
 * Unlocks an existing encrypted patient keystore envelope using the patient's passphrase.
 * Rejects wrong passphrases, malformed envelopes, key mismatches, and revoked keys.
 */
export async function unlockPatientVault(
  passphrase: string,
  envelope: EncryptedVaultEnvelope,
  options: UnlockVaultOptions = {}
): Promise<{ privateKey: Uint8Array; publicKey: Uint8Array }> {
  if (options.keyStatus && options.keyStatus.toUpperCase() === "REVOKED") {
    throw new Error("This patient encryption key has been revoked and cannot be unlocked.");
  }
  if (!passphrase) {
    throw new Error("Passphrase is required to unlock the keystore.");
  }
  if (
    options.expectedPublicKey &&
    !sameVaultKey(envelope.publicKey, options.expectedPublicKey)
  ) {
    throw new Error(
      "Local keystore public key does not match your registered backend public key."
    );
  }

  const started = ownerGeneration;
  const validated = importVaultJson(JSON.stringify(envelope));
  const salt = base64ToUint8Array(validated.salt);
  const iv = base64ToUint8Array(validated.iv);
  const ciphertextWithTag = base64ToUint8Array(validated.ciphertext);
  const iterations = validated.iterations || PBKDF2_ITERATIONS;

  const vaultKey = await deriveVaultKey(passphrase, salt, iterations);

  let privateKey: Uint8Array | null = null;
  try {
    const decryptedBuffer = await globalThis.crypto.subtle.decrypt(
      { name: "AES-GCM", iv: iv as unknown as BufferSource },
      vaultKey,
      ciphertextWithTag as unknown as BufferSource
    );

    privateKey = new Uint8Array(decryptedBuffer);
    if (privateKey.length !== 32) {
      throw new Error("Decrypted key length is invalid.");
    }
    const derivedPublic = publicKeyForVault(privateKey);
    if (!sameVaultKey(uint8ArrayToBase64(derivedPublic), validated.publicKey)) {
      throw new Error("Key mismatch between decrypted private key and envelope public key.");
    }
    const publicKey = base64ToUint8Array(validated.publicKey);

    requireCurrentOwner(started);
    if (activeInMemoryPrivateKey) activeInMemoryPrivateKey.fill(0);
    activeInMemoryPrivateKey = new Uint8Array(privateKey);
    activeInMemoryPublicKey = new Uint8Array(publicKey);

    return { privateKey, publicKey };
  } catch (err) {
    if (privateKey) privateKey.fill(0);
    if (err instanceof Error && err.message.includes("signed-in account changed")) {
      throw err;
    }
    throw new Error("Decryption failed: Incorrect passphrase or corrupted vault envelope.");
  }
}

/**
 * Persists ONLY the PBKDF2+AES-GCM encrypted envelope JSON (never plaintext keys).
 */
export function saveVaultToStorage(envelope: EncryptedVaultEnvelope): void {
  if (typeof window === "undefined" || !vaultOwner) return;
  localStorage.setItem(`${VAULT_STORAGE_KEY}:${vaultOwner}`, JSON.stringify(envelope));
}

export function stagePatientVault(owner: string, envelope: EncryptedVaultEnvelope): void {
  if (typeof window === "undefined" || owner !== vaultOwner) {
    throw new Error("The signed-in account changed.");
  }
  localStorage.setItem(
    `${VAULT_STORAGE_KEY}:${owner}:candidate:${envelope.publicKey}`,
    JSON.stringify(envelope)
  );
}

export function confirmPatientVault(owner: string, publicKey: string): void {
  if (typeof window === "undefined" || owner !== vaultOwner) return;
  const currentKey = `${VAULT_STORAGE_KEY}:${owner}`;
  const pendingKey = `${currentKey}:candidate:${publicKey}`;
  const raw = localStorage.getItem(pendingKey);
  if (!raw || !sameVaultKey(importVaultJson(raw).publicKey, publicKey)) return;
  const old = localStorage.getItem(currentKey);
  if (old && old !== raw) {
    localStorage.setItem(`${currentKey}:previous:${importVaultJson(old).publicKey}`, old);
  }
  localStorage.setItem(currentKey, raw);
  localStorage.removeItem(pendingKey);
}

export function loadVaultFromStorage(): EncryptedVaultEnvelope | null {
  if (typeof window === "undefined" || !vaultOwner) return null;
  const raw = localStorage.getItem(`${VAULT_STORAGE_KEY}:${vaultOwner}`);
  if (!raw) return null;
  try {
    return importVaultJson(raw);
  } catch {
    return null;
  }
}

export function clearVaultStorage(): void {
  if (typeof window !== "undefined" && vaultOwner) {
    localStorage.removeItem(`${VAULT_STORAGE_KEY}:${vaultOwner}`);
  }
  lockVault();
}

export function isVaultUnlocked(): boolean {
  return activeInMemoryPrivateKey !== null;
}

export function getActivePrivateKey(): Uint8Array | null {
  return activeInMemoryPrivateKey ? new Uint8Array(activeInMemoryPrivateKey) : null;
}

export function getActivePublicKey(): Uint8Array | null {
  return activeInMemoryPublicKey ? new Uint8Array(activeInMemoryPublicKey) : null;
}

export function setActivePrivateKey(key: Uint8Array | null, pubKey?: Uint8Array): void {
  if (activeInMemoryPrivateKey) {
    activeInMemoryPrivateKey.fill(0);
  }
  activeInMemoryPrivateKey = key ? new Uint8Array(key) : null;
  activeInMemoryPublicKey = pubKey ? new Uint8Array(pubKey) : null;
}

export function lockVault(): void {
  if (activeInMemoryPrivateKey) {
    activeInMemoryPrivateKey.fill(0);
    activeInMemoryPrivateKey = null;
  }
  activeInMemoryPublicKey = null;
}

export function exportVaultJson(envelope: EncryptedVaultEnvelope): string {
  return JSON.stringify(envelope, null, 2);
}

export function importVaultJson(jsonStr: string): EncryptedVaultEnvelope {
  let envelope: Record<string, unknown>;
  try {
    envelope = JSON.parse(jsonStr) as Record<string, unknown>;
  } catch {
    throw new Error("Invalid vault backup file: JSON parsing failed.");
  }

  if (!envelope || typeof envelope !== "object" || Array.isArray(envelope)) {
    throw new Error("Invalid vault backup format: root must be a JSON object.");
  }

  if (envelope.version !== "1.0" || envelope.kdf !== "PBKDF2-HMAC-SHA256") {
    throw new Error("Unsupported vault envelope version or KDF.");
  }

  if (!envelope.salt || !envelope.iv || !envelope.ciphertext || !envelope.publicKey) {
    throw new Error("Invalid vault envelope format: missing required cryptographic fields.");
  }

  const iterations = Number(envelope.iterations);
  if (Number.isNaN(iterations) || iterations < 100000 || iterations > 2000000) {
    throw new Error(
      "Invalid vault parameters: iteration count must be between 100,000 and 2,000,000."
    );
  }

  const salt = base64ToUint8Array(String(envelope.salt));
  if (salt.length !== 16) {
    throw new Error("Invalid vault parameters: salt must be exactly 16 bytes.");
  }

  const iv = base64ToUint8Array(String(envelope.iv));
  if (iv.length !== 12) {
    throw new Error("Invalid vault parameters: IV must be exactly 12 bytes.");
  }

  const pub = base64ToUint8Array(String(envelope.publicKey));
  if (pub.length !== 32 || !pub.some((b) => b !== 0)) {
    throw new Error("Invalid vault parameters: public key must be a non-zero 32-byte X25519 key.");
  }

  const ct = base64ToUint8Array(String(envelope.ciphertext));
  if (ct.length < 48) {
    throw new Error(
      "Invalid vault parameters: ciphertext too short (must contain 32-byte key + 16-byte tag)."
    );
  }

  return envelope as unknown as EncryptedVaultEnvelope;
}

// ----------------- DOCTOR CRYPTOGRAPHIC VAULT -----------------

export async function createDoctorVault(
  passphrase: string
): Promise<{ envelope: EncryptedVaultEnvelope; privateKey: Uint8Array; publicKey: Uint8Array }> {
  if (!passphrase || passphrase.length < 8) {
    throw new Error("Passphrase must be at least 8 characters long.");
  }

  const started = ownerGeneration;
  const { privateKey, publicKey } = generateX25519KeyPair();
  const salt = globalThis.crypto.getRandomValues(new Uint8Array(16));
  const iv = globalThis.crypto.getRandomValues(new Uint8Array(12));

  try {
    const vaultKey = await deriveVaultKey(passphrase, salt, PBKDF2_ITERATIONS);
    const encryptedBuffer = await globalThis.crypto.subtle.encrypt(
      { name: "AES-GCM", iv: iv as unknown as BufferSource },
      vaultKey,
      privateKey as unknown as BufferSource
    );

    const envelope: EncryptedVaultEnvelope = {
      version: "1.0",
      kdf: "PBKDF2-HMAC-SHA256",
      iterations: PBKDF2_ITERATIONS,
      salt: uint8ArrayToBase64(salt),
      iv: uint8ArrayToBase64(iv),
      ciphertext: uint8ArrayToBase64(new Uint8Array(encryptedBuffer)),
      publicKey: uint8ArrayToBase64(publicKey),
      created_at: new Date().toISOString(),
    };

    requireCurrentOwner(started);
    if (activeDoctorPrivateKey) activeDoctorPrivateKey.fill(0);
    activeDoctorPrivateKey = new Uint8Array(privateKey);
    activeDoctorPublicKey = new Uint8Array(publicKey);

    return { envelope, privateKey, publicKey };
  } catch (err) {
    privateKey.fill(0);
    throw err;
  }
}

export async function unlockDoctorVault(
  passphrase: string,
  envelope: EncryptedVaultEnvelope,
  options: UnlockVaultOptions = {}
): Promise<{ privateKey: Uint8Array; publicKey: Uint8Array }> {
  if (options.keyStatus && options.keyStatus.toUpperCase() === "REVOKED") {
    throw new Error("This doctor encryption key has been revoked and cannot be unlocked.");
  }
  if (!passphrase) {
    throw new Error("Passphrase is required to unlock the doctor keystore.");
  }
  if (
    options.expectedPublicKey &&
    !sameVaultKey(envelope.publicKey, options.expectedPublicKey)
  ) {
    throw new Error(
      "Local doctor keystore public key does not match your registered backend public key."
    );
  }

  const started = ownerGeneration;
  const validated = importVaultJson(JSON.stringify(envelope));
  const salt = base64ToUint8Array(validated.salt);
  const iv = base64ToUint8Array(validated.iv);
  const ciphertextWithTag = base64ToUint8Array(validated.ciphertext);
  const iterations = validated.iterations || PBKDF2_ITERATIONS;
  const vaultKey = await deriveVaultKey(passphrase, salt, iterations);

  let privateKey: Uint8Array | null = null;
  try {
    const decryptedBuffer = await globalThis.crypto.subtle.decrypt(
      { name: "AES-GCM", iv: iv as unknown as BufferSource },
      vaultKey,
      ciphertextWithTag as unknown as BufferSource
    );
    privateKey = new Uint8Array(decryptedBuffer);
    if (privateKey.length !== 32) {
      throw new Error("Decrypted key length is invalid.");
    }
    const derivedPublic = publicKeyForVault(privateKey);
    if (!sameVaultKey(uint8ArrayToBase64(derivedPublic), validated.publicKey)) {
      throw new Error("Key mismatch between decrypted private key and envelope public key.");
    }
    const publicKey = base64ToUint8Array(validated.publicKey);
    requireCurrentOwner(started);
    if (activeDoctorPrivateKey) activeDoctorPrivateKey.fill(0);
    activeDoctorPrivateKey = new Uint8Array(privateKey);
    activeDoctorPublicKey = new Uint8Array(publicKey);
    return { privateKey, publicKey };
  } catch (err) {
    if (privateKey) privateKey.fill(0);
    if (err instanceof Error && err.message.includes("signed-in account changed")) {
      throw err;
    }
    throw new Error("Decryption failed: Incorrect passphrase or corrupted doctor vault envelope.");
  }
}

export function saveDoctorVaultToStorage(envelope: EncryptedVaultEnvelope): void {
  if (typeof window === "undefined" || !vaultOwner) return;
  localStorage.setItem(`${DOCTOR_VAULT_STORAGE_KEY}:${vaultOwner}`, JSON.stringify(envelope));
}

export function loadDoctorVaultFromStorage(): EncryptedVaultEnvelope | null {
  if (typeof window === "undefined" || !vaultOwner) return null;
  const raw = localStorage.getItem(`${DOCTOR_VAULT_STORAGE_KEY}:${vaultOwner}`);
  if (!raw) return null;
  try {
    return importVaultJson(raw);
  } catch {
    return null;
  }
}

export function clearDoctorVaultStorage(): void {
  if (typeof window !== "undefined" && vaultOwner) {
    localStorage.removeItem(`${DOCTOR_VAULT_STORAGE_KEY}:${vaultOwner}`);
  }
  lockDoctorVault();
}

export function isDoctorVaultUnlocked(): boolean {
  return activeDoctorPrivateKey !== null;
}

export function getActiveDoctorPrivateKey(): Uint8Array | null {
  return activeDoctorPrivateKey ? new Uint8Array(activeDoctorPrivateKey) : null;
}

export function getActiveDoctorPublicKey(): Uint8Array | null {
  return activeDoctorPublicKey ? new Uint8Array(activeDoctorPublicKey) : null;
}

export function lockDoctorVault(): void {
  if (activeDoctorPrivateKey) {
    activeDoctorPrivateKey.fill(0);
    activeDoctorPrivateKey = null;
  }
  activeDoctorPublicKey = null;
}
