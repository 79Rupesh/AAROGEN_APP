import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { ed25519 } from "@noble/curves/ed25519.js";
import { AppRoutes } from "@/App";
import type { User } from "@/lib/api/types";
import {
  encryptAesGcm,
  generateX25519KeyPair,
  uint8ArrayToBase64,
  uint8ArrayToHex,
  wrapDekForRecipient,
} from "@/lib/crypto/reportCrypto";
import {
  clearDoctorVaultStorage,
  createDoctorVault,
  lockDoctorVault,
  saveDoctorVaultToStorage,
  selectVaultOwner,
} from "@/lib/crypto/keystore";

let currentMockUser: User | null = null;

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
    logout: vi.fn(async () => {}),
    hasRole: () => false,
  }),
}));

const DOCTOR_USER: User = {
  id: "doc-verify-1",
  email: "doc.verify@aarogen.test",
  full_name: "Dr. Vikram Joshi",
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

describe("WEB-003-VERIFY Negative Security & Clinical Workflow Verification", () => {
  beforeEach(() => {
    currentMockUser = DOCTOR_USER;
    document.cookie = "csrf_token=verify-csrf; path=/";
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

  it("isolates Patient A vs Patient B records and blocks unauthorized/cross-doctor report access (403)", async () => {
    const user = userEvent.setup();
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.endsWith("/auth/mfa/status")) return Promise.resolve(Response.json({
        enabled: true, verified: true, expires_at: new Date(Date.now() + 900000).toISOString(),
      }));
      if (url.endsWith("/doctors/patients")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                global_patient_id: "gp-a",
                permanent_patient_id: "11111111111111",
                full_name: "Patient Alpha",
                disclosing_lab_name: "Lab A",
                clinical_access: true,
                laboratory_id: "lab-a",
                consent_id: "consent-a",
                scope: "FULL_HISTORY",
                expires_at: "2027-01-01T00:00:00Z",
              },
            ]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/doctors/reports")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                report_id: "rep-a",
                order_id: "ord-a",
                report_number: "REP-A",
                patient_name: "Patient Alpha",
                laboratory_name: "Lab A",
                signed_at: "2026-12-08T10:00:00Z",
                content_sha256: "abc",
                consent_id: "consent-a",
                consent_expires_at: "2027-01-01T00:00:00Z",
              },
              {
                report_id: "rep-b",
                order_id: "ord-b",
                report_number: "REP-B-OTHER",
                patient_name: "Patient Beta",
                laboratory_name: "Lab B",
                signed_at: "2026-12-08T10:00:00Z",
                content_sha256: "def",
                consent_id: "consent-b",
                consent_expires_at: "2027-01-01T00:00:00Z",
              },
            ]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/doctors/reports/rep-a/capsule")) {
        return Promise.resolve(
          new Response(
            JSON.stringify({ detail: "Access denied: no active consent grant covers this report." }),
            { status: 403, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } } )
      );
    });

    renderAt("/doctor/records");
    expect(await screen.findByText(/REP-A/)).toBeInTheDocument();
    expect(screen.queryByText(/REP-B-OTHER/)).toBeNull();

    await user.click(screen.getByRole("button", { name: /Decrypt & View/i }));
    expect(await screen.findByText(/no active consent grant covers this report/i)).toBeInTheDocument();
  });

  it("displays EXPIRED and REVOKED consent statuses and surfaces 401 session revocation", async () => {
    vi.spyOn(globalThis, "fetch").mockImplementation((input) => {
      const url = String(input);
      if (url.endsWith("/auth/mfa/status")) return Promise.resolve(Response.json({
        enabled: true, verified: true, expires_at: new Date(Date.now() + 900000).toISOString(),
      }));
      if (url.endsWith("/doctors/consent-requests")) {
        return Promise.resolve(
          new Response(
            JSON.stringify([
              {
                id: "c-exp",
                permanent_patient_id: "PROTECTED-UNTIL-APPROVED",
                patient_name: "Pending Patient Approval",
                disclosing_lab_name: "Lab A",
                scope: "FULL_HISTORY",
                purpose: "Review",
                status: "EXPIRED",
                expires_at: "2025-01-01T00:00:00Z",
                created_at: "2024-12-01T00:00:00Z",
              },
              {
                id: "c-rev",
                permanent_patient_id: "PROTECTED-UNTIL-APPROVED",
                patient_name: "Pending Patient Approval",
                disclosing_lab_name: "Lab B",
                scope: "SINGLE_ORDER",
                purpose: "Follow-up",
                status: "REVOKED",
                expires_at: "2027-01-01T00:00:00Z",
                created_at: "2026-12-01T00:00:00Z",
              },
            ]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/doctors/me")) {
        return Promise.resolve(
          new Response(JSON.stringify({ detail: "Session revoked" }), {
            status: 401,
            headers: { "Content-Type": "application/json" },
          })
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    const { unmount } = renderAt("/doctor/consent");
    expect(await screen.findByText("EXPIRED")).toBeInTheDocument();
    expect(screen.getByText("REVOKED")).toBeInTheDocument();
    unmount();

    renderAt("/doctor");
    expect(await screen.findByText(/Session revoked/i)).toBeInTheDocument();
  });

  it("rejects invalid Ed25519 signature, corrupted document digest, and revoked/wrong doctor key", async () => {
    const user = userEvent.setup();
    const { envelope, privateKey: docPriv, publicKey: docPub } = await createDoctorVault(
      "VerifyDoc!2026"
    );
    saveDoctorVaultToStorage(envelope);

    const pdfBytes = new TextEncoder().encode("%PDF-1.4\nValid\n%%EOF");
    const digestBuf = await globalThis.crypto.subtle.digest("SHA-256", pdfBytes);
    const contentSha256 = uint8ArrayToHex(new Uint8Array(digestBuf));
    const dek = globalThis.crypto.getRandomValues(new Uint8Array(32));
    const { ciphertext, nonce } = await encryptAesGcm(pdfBytes, dek);
    const capsule = await wrapDekForRecipient(dek, docPub);
    dek.fill(0);
    docPriv.fill(0);

    const pathPriv = ed25519.utils.randomSecretKey();
    const pathPub = ed25519.getPublicKey(pathPriv);
    const metadataPayload = JSON.stringify({ report_id: "rep-1" });
    const validSig = ed25519.sign(new TextEncoder().encode(metadataPayload), pathPriv);
    const badSig = new Uint8Array(validSig);
    badSig[0] ^= 0xff;

    let scenario: "badsig" | "corrupt" | "revoked" = "badsig";

    const wrongCapsule = await wrapDekForRecipient(
      globalThis.crypto.getRandomValues(new Uint8Array(32)),
      generateX25519KeyPair().publicKey
    );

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
                report_number: "REP-SEC",
                patient_name: "Patient Alpha",
                laboratory_name: "Lab A",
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
              report_number: "REP-SEC",
              test_title: "CBC",
              laboratory_name: "Lab A",
              ciphertext: uint8ArrayToBase64(ciphertext),
              nonce: uint8ArrayToBase64(nonce),
              re_encrypted_key_capsule:
                scenario === "revoked" ? wrongCapsule : capsule,
              content_sha256: scenario === "corrupt" ? "0".repeat(64) : contentSha256,
              signature_ed25519: uint8ArrayToHex(scenario === "badsig" ? badSig : validSig),
              signer_public_key_hex: uint8ArrayToHex(pathPub),
              metadata_payload: metadataPayload,
              reported_at: "2026-12-08T10:00:00Z",
              doctor_key_status: scenario === "revoked" ? "REVOKED" : "ACTIVE",
            }),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    // 1. Invalid signature
    const v1 = renderAt("/doctor/reports");
    await user.click(await screen.findByRole("button", { name: /Decrypt & View/i }));
    expect(await screen.findByText(/Ed25519 pathologist signature verification failed/i)).toBeInTheDocument();
    v1.unmount();

    // 2. Corrupted digest
    scenario = "corrupt";
    const v2 = renderAt("/doctor/reports");
    await user.click(await screen.findByRole("button", { name: /Decrypt & View/i }));
    expect(await screen.findByText(/SHA-256 digest mismatch/i)).toBeInTheDocument();
    v2.unmount();

    // 3. Revoked doctor key
    scenario = "revoked";
    renderAt("/doctor/reports");
    await user.click(await screen.findByRole("button", { name: /Decrypt & View/i }));
    expect(await screen.findByText(/doctor encryption key has been revoked/i)).toBeInTheDocument();
  });

  it("prevents duplicate consultation submissions, discloses unsigned Rx status, and surfaces audit/write failures", async () => {
    const user = userEvent.setup();
    let resolvePost: ((r: Response) => void) | null = null;
    let postCount = 0;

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
                full_name: "Patient Alpha",
                disclosing_lab_name: "Lab A",
                clinical_access: true,
                laboratory_id: "lab-a",
                consent_id: "consent-1",
                scope: "FULL_HISTORY",
                expires_at: "2027-01-01T00:00:00Z",
              },
            ]),
            { status: 200, headers: { "Content-Type": "application/json" } }
          )
        );
      }
      if (url.endsWith("/doctors/clinical-entries") && init?.method === "POST") {
        postCount += 1;
        return new Promise<Response>((resolve) => {
          resolvePost = resolve;
        });
      }
      return Promise.resolve(
        new Response("[]", { status: 200, headers: { "Content-Type": "application/json" } })
      );
    });

    // 1. Duplicate submission & audit failure
    const c1 = renderAt("/doctor/consultations");
    await user.type(await screen.findByLabelText(/Chief Complaint/i), "Chest pain");
    await user.type(screen.getByLabelText(/Clinical Observations/i), "Normal ECG");
    const saveBtn = screen.getByRole("button", { name: /Save Consultations Entry/i });
    await user.click(saveBtn);
    await user.click(saveBtn); // second click while in-flight must be ignored
    expect(postCount).toBe(1);

    resolvePost!(
      new Response(JSON.stringify({ detail: "Audit persistence failure" }), {
        status: 500,
        headers: { "Content-Type": "application/json" },
      })
    );
    expect(await screen.findByText(/Audit persistence failure/i)).toBeInTheDocument();
    c1.unmount();

    // 2. Unsigned prescription disclosure
    renderAt("/doctor/prescriptions");
    expect(
      await screen.findByText(/clinician Ed25519 prescription signing endpoint is not exposed/i)
    ).toBeInTheDocument();
  });
});
