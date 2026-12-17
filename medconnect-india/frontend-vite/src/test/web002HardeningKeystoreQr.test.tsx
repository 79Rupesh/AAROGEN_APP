import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import {
  clearVaultStorage,
  createPatientVault,
  exportVaultJson,
  getActivePrivateKey,
  importVaultJson,
  isVaultUnlocked,
  loadVaultFromStorage,
  lockVault,
  saveVaultToStorage,
  selectVaultOwner,
  unlockPatientVault,
} from "@/lib/crypto/keystore";
import { uint8ArrayToBase64 } from "@/lib/crypto/reportCrypto";
import { validateQrPayload } from "@/lib/qr/healthCardQr";
import { PatientHealthCardPage } from "@/pages/patient/PatientHealthCardPage";
import { endpoints } from "@/lib/api/endpoints";

const mockAuthUser = {
  id: "patient-hardening-1",
  email: "patient@aarogen.test",
  full_name: "Aarav Sharma",
  account_type: "PATIENT" as const,
  is_active: true,
  is_platform_admin: false,
  global_patient_id: "12345678901234",
  memberships: [],
};

vi.mock("@/lib/auth/AuthContext", () => ({
  useAuth: () => ({
    user: mockAuthUser,
    isAuthenticated: true,
    isLoading: false,
    authError: null,
    clearAuthError: vi.fn(),
    retrySession: vi.fn(),
    login: vi.fn(),
    register: vi.fn(),
    logout: vi.fn(),
    hasRole: () => false,
  }),
}));

describe("WEB-002-HARDENING Browser Keystore & Digital Card QR Security", () => {
  beforeEach(() => {
    localStorage.clear();
    selectVaultOwner(mockAuthUser.id);
    clearVaultStorage();
    vi.restoreAllMocks();
  });

  afterEach(() => {
    lockVault();
    selectVaultOwner(null);
    localStorage.clear();
  });

  it("creates and unlocks a valid PBKDF2/AES-GCM X25519 keystore without persisting plaintext private keys", async () => {
    const { envelope, privateKey, publicKey } = await createPatientVault("StrongPass!2026");
    const privB64 = uint8ArrayToBase64(privateKey);
    saveVaultToStorage(envelope);

    // Private key must NEVER appear in localStorage
    const storedRaw = localStorage.getItem(`medconnect_patient_vault_envelope:${mockAuthUser.id}`);
    expect(storedRaw).toBeTruthy();
    expect(storedRaw).not.toContain(privB64);

    // Lock clears volatile memory
    lockVault();
    expect(isVaultUnlocked()).toBe(false);
    expect(getActivePrivateKey()).toBeNull();

    // Unlock restores matching private/public keypair
    const loaded = loadVaultFromStorage();
    expect(loaded).not.toBeNull();
    const unlocked = await unlockPatientVault("StrongPass!2026", loaded!);
    expect(uint8ArrayToBase64(unlocked.publicKey)).toBe(uint8ArrayToBase64(publicKey));
    expect(uint8ArrayToBase64(unlocked.privateKey)).toBe(privB64);
    expect(isVaultUnlocked()).toBe(true);

    privateKey.fill(0);
    unlocked.privateKey.fill(0);
  });

  it("rejects wrong passphrase when unlocking keystore", async () => {
    const { envelope, privateKey } = await createPatientVault("CorrectPass!2026");
    privateKey.fill(0);
    lockVault();

    await expect(unlockPatientVault("WrongPassphrase!", envelope)).rejects.toThrow(
      /Incorrect passphrase/i
    );
    expect(isVaultUnlocked()).toBe(false);
  });

  it("rejects malformed encrypted keystore envelopes", () => {
    expect(() => importVaultJson("not-json")).toThrow(/JSON parsing failed/i);
    expect(() =>
      importVaultJson(
        JSON.stringify({
          version: "1.0",
          kdf: "PBKDF2-HMAC-SHA256",
          iterations: 500, // below 100,000 minimum
          salt: uint8ArrayToBase64(new Uint8Array(16)),
          iv: uint8ArrayToBase64(new Uint8Array(12)),
          ciphertext: uint8ArrayToBase64(new Uint8Array(48)),
          publicKey: uint8ArrayToBase64(new Uint8Array(32).fill(1)),
        })
      )
    ).toThrow(/iteration count/i);
  });

  it("rejects missing key and revoked key states", async () => {
    expect(loadVaultFromStorage()).toBeNull();
    const { envelope, privateKey } = await createPatientVault("ValidPass!2026");
    privateKey.fill(0);
    lockVault();

    await expect(
      unlockPatientVault("ValidPass!2026", envelope, { keyStatus: "REVOKED" })
    ).rejects.toThrow(/revoked/i);
  });

  it("supports encrypted JSON backup export/restore and key rotation", async () => {
    const first = await createPatientVault("BackupPass!2026");
    const firstPub = uint8ArrayToBase64(first.publicKey);
    first.privateKey.fill(0);

    const exported = exportVaultJson(first.envelope);
    clearVaultStorage();
    expect(loadVaultFromStorage()).toBeNull();

    const restored = importVaultJson(exported);
    saveVaultToStorage(restored);
    const unlocked = await unlockPatientVault("BackupPass!2026", restored, {
      expectedPublicKey: firstPub,
    });
    expect(uint8ArrayToBase64(unlocked.publicKey)).toBe(firstPub);
    unlocked.privateKey.fill(0);

    // Rotate to a fresh X25519 keypair
    const rotated = await createPatientVault("RotatedPass!2026");
    const rotatedPub = uint8ArrayToBase64(rotated.publicKey);
    rotated.privateKey.fill(0);
    expect(rotatedPub).not.toBe(firstPub);
  });

  it("validates secure backend QR payloads and rejects unsafe or invalid payloads", () => {
    const ok = validateQrPayload(
      {
        v: 1,
        type: "MEDCONNECT_PATIENT_CARD",
        pid: "12345678901234",
        issuer: "MedConnect India National Network",
      },
      "12345678901234"
    );
    expect(ok.valid).toBe(true);

    // Rejects forbidden sensitive fields
    const withSecret = validateQrPayload({
      v: 1,
      type: "MEDCONNECT_PATIENT_CARD",
      pid: "12345678901234",
      issuer: "MedConnect India National Network",
      private_key: "leaked",
    });
    expect(withSecret.valid).toBe(false);

    // Rejects PID mismatch and malformed JSON
    const mismatch = validateQrPayload(
      {
        v: 1,
        type: "MEDCONNECT_PATIENT_CARD",
        pid: "99999999999999",
        issuer: "MedConnect India National Network",
      },
      "12345678901234"
    );
    expect(mismatch.valid).toBe(false);
    expect(validateQrPayload("{bad-json").valid).toBe(false);
    expect(validateQrPayload(null).valid).toBe(false);
  });

  it("renders a real scannable QR image only when backend returns a valid qr_payload and uses /patients/qr/resolve contract", async () => {
    expect(endpoints.patients.qrResolve).toBe("/patients/qr/resolve");

    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          permanent_patient_id: "12345678901234",
          full_name: "Aarav Sharma",
          card_status: "ACTIVE",
          qr_payload: {
            v: 1,
            type: "MEDCONNECT_PATIENT_CARD",
            pid: "12345678901234",
            issuer: "MedConnect India National Network",
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(
      <MemoryRouter>
        <PatientHealthCardPage />
      </MemoryRouter>
    );

    const qrImg = await screen.findByAltText(
      /Scannable Digital Health Card QR code for Health ID 12345678901234/i,
      {},
      // The real PNG encoder completes asynchronously on a shared CI host.
      { timeout: 5000 }
    );
    expect(qrImg.getAttribute("src")).toMatch(/^data:image\/png;base64,/);
  });

  it("shows unavailable state when backend qr_payload is missing and error alert when qr_payload is invalid", async () => {
    // 1. Missing qr_payload
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          permanent_patient_id: "12345678901234",
          full_name: "Aarav Sharma",
          card_status: "ACTIVE",
          qr_payload: null,
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    const { unmount } = render(
      <MemoryRouter>
        <PatientHealthCardPage />
      </MemoryRouter>
    );

    await screen.findByText(/QR payload has not been issued by the backend yet/i);
    expect(screen.queryByAltText(/Scannable Digital Health Card QR/i)).toBeNull();
    unmount();

    // 2. Invalid qr_payload (contains forbidden medical_records)
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          permanent_patient_id: "12345678901234",
          full_name: "Aarav Sharma",
          card_status: "ACTIVE",
          qr_payload: {
            v: 1,
            type: "MEDCONNECT_PATIENT_CARD",
            pid: "12345678901234",
            issuer: "MedConnect India National Network",
            medical_records: ["secret"],
          },
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(
      <MemoryRouter>
        <PatientHealthCardPage />
      </MemoryRouter>
    );

    await waitFor(() => {
      expect(screen.getByRole("alert").textContent).toMatch(/forbidden field/i);
    });
    expect(screen.queryByAltText(/Scannable Digital Health Card QR/i)).toBeNull();
  });
});
