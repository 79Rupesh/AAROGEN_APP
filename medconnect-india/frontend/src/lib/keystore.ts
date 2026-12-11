import {
  base64ToUint8Array,
  uint8ArrayToBase64,
  generateX25519KeyPair,
  publicKeyForVault,
} from "./crypto";

export interface EncryptedVaultEnvelope {
  version: "1.0";
  kdf: "PBKDF2-HMAC-SHA256";
  iterations: number;
  salt: string; // Base64 16 bytes
  iv: string; // Base64 12 bytes
  ciphertext: string; // Base64 encrypted 32-byte private key + 16-byte tag
  publicKey: string; // Base64 32-byte public key
  created_at: string;
}

const VAULT_STORAGE_KEY = "medconnect_patient_vault_envelope";
const DOCTOR_VAULT_STORAGE_KEY = "medconnect_doctor_vault_envelope";
let vaultOwner: string | null = null;
let ownerGeneration = 0;

export function selectVaultOwner(owner: string | null) {
  if (vaultOwner !== owner) {
    lockVault();
    lockDoctorVault();
    vaultOwner = owner;
    ownerGeneration++;
  }
}

function requireCurrentOwner(started: number) {
  if (vaultOwner === null || ownerGeneration !== started) throw new Error("The signed-in account changed. Reopen the vault.");
}

export function adoptLegacyVaults(owner: string, patientKey?: string | null, doctorKey?: string | null) {
  if (vaultOwner !== owner) return;
  try {
    if (doctorKey) confirmDoctorVault(owner, doctorKey);
  } catch { /* An unavailable or damaged local vault must not prevent sign-in. */ }
  for (const [legacy, expected] of [[VAULT_STORAGE_KEY, patientKey], [DOCTOR_VAULT_STORAGE_KEY, doctorKey]]) {
    if (!legacy || !expected) continue;
    try {
      const raw = localStorage.getItem(legacy);
      if (raw && sameVaultKey(importVaultJson(raw).publicKey, expected) && !localStorage.getItem(`${legacy}:${owner}`)) {
        localStorage.setItem(`${legacy}:${owner}`, raw);
        localStorage.removeItem(legacy);
      }
    } catch { /* Keep the original encrypted backup if browser storage is unavailable. */ }
  }
}

export function sameVaultKey(first: string, second: string): boolean {
  const normalize = (key: string) => {
    const text = key.trim();
    if (!/^[A-Za-z0-9+/]{43}=?$/.test(text)) return null;
    const bytes = base64ToUint8Array(text);
    const canonical = uint8ArrayToBase64(bytes);
    return bytes.some(b => b !== 0) && (text === canonical || text + "=" === canonical) ? canonical : null;
  };
  const key = normalize(first);
  return key !== null && key === normalize(second);
}

// Persist only the encrypted candidate before the request, so an interrupted rotation is recoverable.
export function stageDoctorVault(owner: string, envelope: EncryptedVaultEnvelope) {
  if (owner !== vaultOwner) throw new Error("The signed-in account changed.");
  localStorage.setItem(`${DOCTOR_VAULT_STORAGE_KEY}:${owner}:candidate:${envelope.publicKey}`, JSON.stringify(envelope));
}

export function confirmDoctorVault(owner: string, publicKey: string) {
  if (owner !== vaultOwner) return;
  const current = `${DOCTOR_VAULT_STORAGE_KEY}:${owner}`;
  const pending = `${current}:candidate:${publicKey}`;
  const raw = localStorage.getItem(pending);
  if (!raw || !sameVaultKey(importVaultJson(raw).publicKey, publicKey)) return;
  const old = localStorage.getItem(current);
  if (old && old !== raw) localStorage.setItem(`${current}:previous:${importVaultJson(old).publicKey}`, old);
  localStorage.setItem(current, raw);
  localStorage.removeItem(pending);
}

const PBKDF2_ITERATIONS = 600000;

// Transient in-memory key buffers (never written to localStorage, sessionStorage, or IndexedDB)
let activeInMemoryPrivateKey: Uint8Array | null = null;
let activeInMemoryPublicKey: Uint8Array | null = null;
let activeDoctorPrivateKey: Uint8Array | null = null;
let activeDoctorPublicKey: Uint8Array | null = null;

/**
 * Derives an AES-256-GCM vault wrapping key from patient's passphrase using PBKDF2
 */
async function deriveVaultKey(
  passphrase: string,
  salt: Uint8Array,
  iterations = PBKDF2_ITERATIONS
): Promise<CryptoKey> {
  const enc = new TextEncoder();
  const baseKey = await window.crypto.subtle.importKey(
    "raw",
    enc.encode(passphrase),
    { name: "PBKDF2" },
    false,
    ["deriveKey"]
  );

  return await window.crypto.subtle.deriveKey(
    {
      name: "PBKDF2",
      salt: salt as unknown as BufferSource,
      iterations: iterations,
      hash: "SHA-256",
    },
    baseKey,
    { name: "AES-GCM", length: 256 },
    false,
    ["encrypt", "decrypt"]
  );
}

/**
 * Initializes a new cryptographic patient vault with a newly generated X25519 keypair
 */
export async function createPatientVault(
  passphrase: string
): Promise<{ envelope: EncryptedVaultEnvelope; privateKey: Uint8Array; publicKey: Uint8Array }> {
  if (!passphrase || passphrase.length < 8) {
    throw new Error("Passphrase must be at least 8 characters long.");
  }

  const started = ownerGeneration;
  const { privateKey, publicKey } = generateX25519KeyPair();
  const salt = window.crypto.getRandomValues(new Uint8Array(16));
  const iv = window.crypto.getRandomValues(new Uint8Array(12));

  const vaultKey = await deriveVaultKey(passphrase, salt);

  const encryptedBuffer = await window.crypto.subtle.encrypt(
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

  // Cache in active session memory
  requireCurrentOwner(started);
  activeInMemoryPrivateKey = new Uint8Array(privateKey);
  activeInMemoryPublicKey = new Uint8Array(publicKey);

  return { envelope, privateKey, publicKey };
}

/**
 * Unlocks an existing patient vault envelope using the user's passphrase
 */
export async function unlockPatientVault(
  passphrase: string,
  envelope: EncryptedVaultEnvelope
): Promise<{ privateKey: Uint8Array; publicKey: Uint8Array }> {
  const started = ownerGeneration;
  const salt = base64ToUint8Array(envelope.salt);
  const iv = base64ToUint8Array(envelope.iv);
  const ciphertextWithTag = base64ToUint8Array(envelope.ciphertext);
  const iterations = envelope.iterations || PBKDF2_ITERATIONS;

  const vaultKey = await deriveVaultKey(passphrase, salt, iterations);

  try {
    const decryptedBuffer = await window.crypto.subtle.decrypt(
      { name: "AES-GCM", iv: iv as unknown as BufferSource },
      vaultKey,
      ciphertextWithTag as unknown as BufferSource
    );

    const privateKey = new Uint8Array(decryptedBuffer);
    const publicKey = base64ToUint8Array(envelope.publicKey);
    if (!sameVaultKey(uint8ArrayToBase64(publicKeyForVault(privateKey)), envelope.publicKey)) throw new Error("Key mismatch");

    // Cache in volatile memory
    requireCurrentOwner(started);
    activeInMemoryPrivateKey = new Uint8Array(privateKey);
    activeInMemoryPublicKey = new Uint8Array(publicKey);

    return { privateKey, publicKey };
  } catch {
    throw new Error("Decryption failed: Incorrect passphrase or corrupted vault envelope.");
  }
}

/**
 * Saves encrypted envelope to browser local storage (safe because private key is encrypted with PBKDF2)
 */
export function saveVaultToStorage(envelope: EncryptedVaultEnvelope): void {
  if (typeof window !== "undefined") {
    localStorage.setItem(`${VAULT_STORAGE_KEY}:${vaultOwner}`, JSON.stringify(envelope));
  }
}

/**
 * Loads encrypted envelope from browser local storage
 */
export function loadVaultFromStorage(): EncryptedVaultEnvelope | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem(`${VAULT_STORAGE_KEY}:${vaultOwner}`);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as EncryptedVaultEnvelope;
  } catch {
    return null;
  }
}

/**
 * Purges the encrypted vault envelope from storage
 */
export function clearVaultStorage(): void {
  if (typeof window !== "undefined") {
    localStorage.removeItem(`${VAULT_STORAGE_KEY}:${vaultOwner}`);
  }
  lockVault();
}

/**
 * Checks if the vault is currently unlocked in active memory
 */
export function isVaultUnlocked(): boolean {
  return activeInMemoryPrivateKey !== null;
}

/**
 * Gets the active private key from memory (null if locked)
 */
export function getActivePrivateKey(): Uint8Array | null {
  return activeInMemoryPrivateKey;
}

/**
 * Gets the active public key from memory (null if locked)
 */
export function getActivePublicKey(): Uint8Array | null {
  return activeInMemoryPublicKey;
}

/**
 * Manually sets the active private key (e.g. from file import or direct entry)
 */
export function setActivePrivateKey(key: Uint8Array | null, pubKey?: Uint8Array): void {
  if (activeInMemoryPrivateKey) {
    activeInMemoryPrivateKey.fill(0);
  }
  activeInMemoryPrivateKey = key ? new Uint8Array(key) : null;
  activeInMemoryPublicKey = pubKey ? new Uint8Array(pubKey) : null;
}

/**
 * Locks the vault, actively zeroing out private key bytes from memory.
 * 
 * Note on JavaScript Memory Hygiene:
 * While typedArray.fill(0) scrubs the underlying ArrayBuffer memory in place,
 * string primitives and V8 JIT frames cannot be deterministically garbage collected immediately.
 * Memory wiping reduces the exposure window for heap inspection but does not guarantee
 * complete RAM erasure at the operating system or hardware level.
 */
export function lockVault(): void {
  if (activeInMemoryPrivateKey) {
    activeInMemoryPrivateKey.fill(0);
    activeInMemoryPrivateKey = null;
  }
  activeInMemoryPublicKey = null;
}

/**
 * Exports vault as a downloadable JSON string
 */
export function exportVaultJson(envelope: EncryptedVaultEnvelope): string {
  return JSON.stringify(envelope, null, 2);
}

/**
 * Imports and strictly validates a vault JSON backup
 * Rejects tampered structures, invalid field lengths, or excessive iteration counts (DoS prevention)
 */
export function importVaultJson(jsonStr: string): EncryptedVaultEnvelope {
  let envelope: Record<string, unknown>;
  try {
    envelope = JSON.parse(jsonStr);
  } catch {
    throw new Error("Invalid vault backup file: JSON parsing failed.");
  }

  if (!envelope || typeof envelope !== "object") {
    throw new Error("Invalid vault backup format: root must be a JSON object.");
  }

  if (!envelope.salt || !envelope.iv || !envelope.ciphertext || !envelope.publicKey) {
    throw new Error("Invalid vault envelope format: missing required cryptographic fields.");
  }

  // Validate iteration count bounds (prevent ReDoS / CPU exhaustion attacks)
  const iterations = Number(envelope.iterations);
  if (isNaN(iterations) || iterations < 100000 || iterations > 2000000) {
    throw new Error("Invalid vault parameters: iteration count must be between 100,000 and 2,000,000.");
  }

  // Validate exact binary lengths
  try {
    const salt = base64ToUint8Array(String(envelope.salt));
    if (salt.length !== 16) {
      throw new Error("Invalid vault parameters: salt must be exactly 16 bytes.");
    }

    const iv = base64ToUint8Array(String(envelope.iv));
    if (iv.length !== 12) {
      throw new Error("Invalid vault parameters: IV must be exactly 12 bytes.");
    }

    const pub = base64ToUint8Array(String(envelope.publicKey));
    if (pub.length !== 32) {
      throw new Error("Invalid vault parameters: public key must be exactly 32 bytes.");
    }

    const ct = base64ToUint8Array(String(envelope.ciphertext));
    if (ct.length < 48) {
      throw new Error("Invalid vault parameters: ciphertext too short (must contain 32-byte key + 16-byte tag).");
    }
  } catch (err: unknown) {
    const msg = err instanceof Error ? err.message : String(err);
    throw new Error(`Corrupted vault envelope fields: ${msg}`);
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
  const salt = window.crypto.getRandomValues(new Uint8Array(16));
  const iv = window.crypto.getRandomValues(new Uint8Array(12));
  const vaultKey = await deriveVaultKey(passphrase, salt);

  const encryptedBuffer = await window.crypto.subtle.encrypt(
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
}

export async function unlockDoctorVault(
  passphrase: string,
  envelope: EncryptedVaultEnvelope
): Promise<{ privateKey: Uint8Array; publicKey: Uint8Array }> {
  const started = ownerGeneration;
  const salt = base64ToUint8Array(envelope.salt);
  const iv = base64ToUint8Array(envelope.iv);
  const ciphertextWithTag = base64ToUint8Array(envelope.ciphertext);
  const iterations = envelope.iterations || PBKDF2_ITERATIONS;
  const vaultKey = await deriveVaultKey(passphrase, salt, iterations);

  try {
    const decryptedBuffer = await window.crypto.subtle.decrypt(
      { name: "AES-GCM", iv: iv as unknown as BufferSource },
      vaultKey,
      ciphertextWithTag as unknown as BufferSource
    );
    const privateKey = new Uint8Array(decryptedBuffer);
    const publicKey = base64ToUint8Array(envelope.publicKey);
    if (!sameVaultKey(uint8ArrayToBase64(publicKeyForVault(privateKey)), envelope.publicKey)) throw new Error("Key mismatch");
    requireCurrentOwner(started);
    if (activeDoctorPrivateKey) activeDoctorPrivateKey.fill(0);
    activeDoctorPrivateKey = new Uint8Array(privateKey);
    activeDoctorPublicKey = new Uint8Array(publicKey);
    return { privateKey, publicKey };
  } catch {
    throw new Error("Decryption failed: Incorrect passphrase or corrupted doctor vault envelope.");
  }
}

export function saveDoctorVaultToStorage(envelope: EncryptedVaultEnvelope): void {
  if (typeof window !== "undefined") {
    localStorage.setItem(`${DOCTOR_VAULT_STORAGE_KEY}:${vaultOwner}`, JSON.stringify(envelope));
  }
}

export function loadDoctorVaultFromStorage(): EncryptedVaultEnvelope | null {
  if (typeof window === "undefined") return null;
  const raw = localStorage.getItem(`${DOCTOR_VAULT_STORAGE_KEY}:${vaultOwner}`);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as EncryptedVaultEnvelope;
  } catch {
    return null;
  }
}

export function clearDoctorVaultStorage(): void {
  if (typeof window !== "undefined") {
    localStorage.removeItem(`${DOCTOR_VAULT_STORAGE_KEY}:${vaultOwner}`);
  }
  lockDoctorVault();
}

export function isDoctorVaultUnlocked(): boolean {
  return activeDoctorPrivateKey !== null;
}

export function getActiveDoctorPrivateKey(): Uint8Array | null {
  return activeDoctorPrivateKey;
}

export function getActiveDoctorPublicKey(): Uint8Array | null {
  return activeDoctorPublicKey;
}

export function lockDoctorVault(): void {
  if (activeDoctorPrivateKey) {
    activeDoctorPrivateKey.fill(0);
    activeDoctorPrivateKey = null;
  }
  activeDoctorPublicKey = null;
}
