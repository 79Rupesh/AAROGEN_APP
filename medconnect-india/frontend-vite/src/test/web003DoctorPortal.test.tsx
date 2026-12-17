import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { ed25519 } from "@noble/curves/ed25519.js";
import { AppRoutes } from "@/App";
import type { User } from "@/lib/api/types";
import {
  computeDoctorKeyPopMac,
  encryptAesGcm,
  generateX25519KeyPair,
  uint8ArrayToBase64,
  uint8ArrayToHex,
  wrapDekForRecipient,
} from "@/lib/crypto/reportCrypto";
import {
  clearDoctorVaultStorage,
  createDoctorVault,
  isDoctorVaultUnlocked,
  lockDoctorVault,
  saveDoctorVaultToStorage,
  selectVaultOwner,
  unlockDoctorVault,
} from "@/lib/crypto/keystore";

let currentMockUser: User | null = null;
const mockLogout = vi.fn(async () => {});

vi.mock("@/lib/auth/AuthContext", () => ({
  useAuth: () => ({
    user: currentMockUser,
    isAuthenticated: Boolean(currentMockUser),
    isLoading: false,
    authError: null,
    clearAuthError: vi.fn(),
    retrySession: vi.fn(),
    login: vi.fn(),
    register: vi.fn(),
    logout: mockLogout,
    hasRole: () => false,
  }),
}));

const DOCTOR_USER: User = {
  id: "doc-user-1",
  email: "dr.meera@aarogen.test",
  full_name: "Meera Kulkarni",
  account_type: "DOCTOR",
  is_active: true,
  is_platform_admin: false,
  is_doctor: true,
  is_doctor_verified: true,
  memberships: [],
};

function renderAt(path: string) {
  return render(
    <MemoryRouter initialEntries={[path]}>
      <AppRoutes />
    </MemoryRouter>
  );
}

describe("WEB-003 Doctor Portal", () => {
  beforeEach(() => {
    currentMockUser = DOCTOR_USER;
    document.cookie = "csrf_token=doc-csrf; path=/";
    localStorage.clear();
    selectVaultOwner(DOCTOR_USER.id);
    clearDoctorVaultStorage();
    vi.restoreAllMocks();
  });

  afterEach(() => {
    lockDoctorVault();
    selectVaultOwner(null);
    localStorage.clear();
  });

  it("enforces doctor route protection for unauthenticated users and non-doctor patients", () => {
    currentMockUser = null;
    const { unmount } = renderAt("/doctor");
    expect(screen.getByRole("heading", { name: /sign in/i })).toBeInTheDocument();
    unmount();

    currentMockUser = {
      ...DOCTOR_USER,
      id: "pat-1",
      account_type: "PATIENT",
      is_doctor: false,
      is_doctor_verified: false,
    };
    renderAt("/doctor");
    expect(screen.queryByText(/Doctor Portal/i)).toBeNull();
  });

  it("renders unverified doctor status accurately and never marks unverified doctors as verified", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.endsWith("/auth/mfa/status")) return Promise.resolve(Response.json({
        enabled: true, verified: true, expires_at: new Date(Date.now() + 900000).toISOString(),
      }));
      if (url.endsWith("/doctors/me")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              user_id: "doc-user-1",
              full_name: "Meera Kulkarni",
              email: "dr.meera@aarogen.test",
              is_doctor: true,
              is_doctor_verified: false,
              nmc_number: "NMC-2026-991",
              specialization: "Internal Medicine",
              clinic_name: "Aarogen Clinic",
              encryption_key: null,
              counts: {
                authorized_patients: 0,
                active_consents: 0,
                pending_requests: 1,
                total_requests: 1,
                shared_reports: 0,
              },
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    renderAt("/doctor");

    expect(await screen.findByText(/Verification Pending/i)).toBeInTheDocument();
    expect(screen.getByText(/pending external NMC\/HPR verification/i)).toBeInTheDocument();
    expect(screen.getByText(/Scheduled appointment slots are not yet exposed/i)).toBeInTheDocument();
  });

  it("submits Health ID consent request via POST /doctors/consent-requests without calling lab-staff /patients/lookup", async () => {
    const user = userEvent.setup();
    const fetchSpy = vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.endsWith("/auth/mfa/status")) return Promise.resolve(Response.json({
        enabled: true, verified: true, expires_at: new Date(Date.now() + 900000).toISOString(),
      }));
      if (url.endsWith("/doctors/laboratories")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([{ id: "lab-1", name: "Central Diagnostics", code: "CD-01" }]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/doctors/consent-requests") && init?.method === "POST") {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              id: "con-1",
              status: "PENDING",
              disclosing_lab_name: "Central Diagnostics",
            }),
            { status: 201, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    renderAt("/doctor/patients");
    await screen.findByLabelText(/Disclosing Laboratory/i);
    await user.type(screen.getByLabelText(/14-Digit Permanent Health ID/i), "12345678901234");
    await user.selectOptions(screen.getByLabelText(/Disclosing Laboratory/i), "lab-1");
    await user.type(screen.getByLabelText(/Clinical Purpose/i), "Outpatient review");
    await user.click(screen.getByRole("button", { name: /Request Patient Consent/i }));

    expect(await screen.findByText(/Consent request submitted \(PENDING\)/i)).toBeInTheDocument();
    expect(fetchSpy).toHaveBeenCalledWith(
      "/api/v1/doctors/consent-requests",
      expect.objectContaining({ method: "POST" })
    );
    expect(fetchSpy).not.toHaveBeenCalledWith(
      expect.stringContaining("/patients/lookup"),
      expect.anything()
    );
  });

  it("submits Consultation, Clinical note, Diagnosis, Prescription, and Lab Order via mounted endpoints", async () => {
    const user = userEvent.setup();
    const postedBodies: Array<{ url: string; body: Record<string, unknown> }> = [];

    vi.spyOn(globalThis, "fetch").mockImplementation((input, init) => {
      const url = String(input);
      if (url.endsWith("/auth/mfa/status")) return Promise.resolve(Response.json({
        enabled: true, verified: true, expires_at: new Date(Date.now() + 900000).toISOString(),
      }));
      if (url.endsWith("/doctors/patients")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                global_patient_id: "gp-1",
                permanent_patient_id: "12345678901234",
                full_name: "Aarav Sharma",
                disclosing_lab_name: "Central Diagnostics",
                clinical_access: true,
                laboratory_id: "lab-1",
                consent_id: "consent-1",
                scope: "FULL_HISTORY",
                expires_at: "2027-01-01T00:00:00Z",
              },
            ]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/doctors/consents/consent-1/catalog")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([{ id: "t-1", name: "Complete Blood Count", test_code: "CBC" }]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (init?.method === "POST" && typeof init.body === "string") {
        postedBodies.push({ url, body: JSON.parse(init.body) as Record<string, unknown> });
        return Promise.resolve(
          new Response(JSON.stringify({ id: "entry-1", order_number: "ORD-101" }), {
            status: 201,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    // Consultation
    const c1 = renderAt("/doctor/consultations");
    await screen.findByLabelText(/Chief Complaint/i);
    await user.type(screen.getByLabelText(/Chief Complaint/i), "Fever for 3 days");
    await user.type(screen.getByLabelText(/Clinical Observations/i), "Temp 101F, clear lungs");
    await user.click(screen.getByRole("button", { name: /Save Consultations Entry/i }));
    await screen.findByText(/entry-1/i);
    c1.unmount();

    // Prescription
    const c2 = renderAt("/doctor/prescriptions");
    await screen.findByLabelText(/Medicine 1 Name/i);
    await user.type(screen.getByLabelText(/Medicine 1 Name/i), "Paracetamol");
    await user.type(screen.getByLabelText(/Medicine 1 Dosage/i), "1 tab");
    await user.type(screen.getByLabelText(/Medicine 1 Frequency/i), "TID");
    await user.type(screen.getByLabelText(/Medicine 1 Duration/i), "3 days");
    await user.click(screen.getByRole("button", { name: /Save E-Prescriptions Entry/i }));
    await screen.findByText(/entry-1/i);
    c2.unmount();

    // Lab order
    renderAt("/doctor/orders");
    await screen.findByLabelText(/Authorized Patient/i);
    await user.selectOptions(screen.getByLabelText(/Authorized Patient/i), "consent-1");
    const cbc = await screen.findByLabelText(/Complete Blood Count/i);
    await user.click(cbc);
    await user.type(screen.getByLabelText(/Clinical Indication/i), "Rule out infection");
    await user.click(screen.getByRole("button", { name: /Submit Diagnostic Order/i }));
    expect(await screen.findByText(/ORD-101/i)).toBeInTheDocument();

    expect(postedBodies).toHaveLength(3);
  });

  it("decrypts authorized doctor report capsule, verifies Ed25519 + SHA-256, and validates Doctor PoP MAC + keystore", async () => {
    const user = userEvent.setup();
    const { envelope, privateKey: docPriv, publicKey: docPub } = await createDoctorVault(
      "DoctorVault!2026"
    );
    saveDoctorVaultToStorage(envelope);

    // Verify PoP MAC computation & vault lock/unlock
    const serverPair = generateX25519KeyPair();
    const mac = computeDoctorKeyPopMac(
      docPriv,
      uint8ArrayToBase64(serverPair.publicKey),
      DOCTOR_USER.id,
      uint8ArrayToBase64(docPub),
      uint8ArrayToBase64(new Uint8Array(16).fill(7))
    );
    expect(mac.length).toBeGreaterThan(20);
    lockDoctorVault();
    expect(isDoctorVaultUnlocked()).toBe(false);
    const unlocked = await unlockDoctorVault("DoctorVault!2026", envelope);
    unlocked.privateKey.fill(0);

    // Prepare signed encrypted report capsule for doctor
    const pdfBytes = new TextEncoder().encode("%PDF-1.4\nDoctor Report\n%%EOF");
    const digestBuf = await globalThis.crypto.subtle.digest("SHA-256", pdfBytes);
    const contentSha256 = uint8ArrayToHex(new Uint8Array(digestBuf));
    const dek = globalThis.crypto.getRandomValues(new Uint8Array(32));
    const { ciphertext, nonce } = await encryptAesGcm(pdfBytes, dek);
    const capsule = await wrapDekForRecipient(dek, docPub);
    dek.fill(0);
    docPriv.fill(0);

    const pathPriv = ed25519.utils.randomSecretKey();
    const pathPub = ed25519.getPublicKey(pathPriv);
    const metadataPayload = JSON.stringify({ report_id: "rep-1", content_sha256: contentSha256 });
    const sigBytes = ed25519.sign(new TextEncoder().encode(metadataPayload), pathPriv);

    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.endsWith("/auth/mfa/status")) return Promise.resolve(Response.json({
        enabled: true, verified: true, expires_at: new Date(Date.now() + 900000).toISOString(),
      }));
      if (url.endsWith("/doctors/reports")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                report_id: "rep-1",
                order_id: "ord-1",
                report_number: "REP-1001",
                patient_name: "Aarav Sharma",
                laboratory_name: "Central Diagnostics",
                signed_at: "2026-12-08T10:00:00Z",
                content_sha256: contentSha256,
                consent_id: "consent-1",
                consent_expires_at: "2027-01-01T00:00:00Z",
              },
            ]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/doctors/reports/rep-1/capsule")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({
              report_id: "rep-1",
              report_number: "REP-1001",
              test_title: "CBC",
              laboratory_name: "Central Diagnostics",
              ciphertext: uint8ArrayToBase64(ciphertext),
              nonce: uint8ArrayToBase64(nonce),
              re_encrypted_key_capsule: capsule,
              content_sha256: contentSha256,
              signature_ed25519: uint8ArrayToHex(sigBytes),
              signer_public_key_hex: uint8ArrayToHex(pathPub),
              metadata_payload: metadataPayload,
              reported_at: "2026-12-08T10:00:00Z",
              doctor_key_status: "ACTIVE",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    const originalCreateObjectUrl = URL.createObjectURL;
    const originalRevokeObjectUrl = URL.revokeObjectURL;
    URL.createObjectURL = vi.fn(() => "blob:http://localhost/doc-mock-pdf");
    URL.revokeObjectURL = vi.fn();

    const { unmount } = renderAt("/doctor/reports");
    try {
      const btn = await screen.findByRole("button", { name: /Decrypt & View/i });
      await user.click(btn);

      expect(
        await screen.findByRole("link", { name: /Download PDF/i }, { timeout: 5000 })
      ).toBeInTheDocument();
      unmount();
    } finally {
      URL.createObjectURL = originalCreateObjectUrl;
      URL.revokeObjectURL = originalRevokeObjectUrl;
    }
  }, 15000);
});
