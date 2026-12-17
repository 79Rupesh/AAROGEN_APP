import { describe, it, expect, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { ed25519 } from "@noble/curves/ed25519.js";
import {
  computeBlobSha256Hex,
  encryptAesGcm,
  generateX25519KeyPair,
  readBlobAsArrayBuffer,
  uint8ArrayToBase64,
  uint8ArrayToHex,
  verifyAndDecryptReportBundle,
  wrapDekForRecipient,
  type EncryptedReportResponse,
} from "@/lib/crypto/reportCrypto";
import { EncryptedReportViewerModal } from "@/components/phr/EncryptedReportViewerModal";

async function createValidBundle(): Promise<{
  bundle: EncryptedReportResponse;
  patientPrivateKey: Uint8Array;
  pdfBytes: Uint8Array;
}> {
  const patientKeys = generateX25519KeyPair();
  const pathologistPriv = ed25519.utils.randomSecretKey();
  const pathologistPubHex = uint8ArrayToHex(ed25519.getPublicKey(pathologistPriv));

  const pdfBytes = new TextEncoder().encode("%PDF-1.4\n1 0 obj\n<< /Type /Catalog >>\nendobj\n");
  const dek = globalThis.crypto.getRandomValues(new Uint8Array(32));
  const { ciphertext, nonce } = await encryptAesGcm(pdfBytes, dek);
  const keyCapsule = await wrapDekForRecipient(dek, patientKeys.publicKey);
  const contentSha256 = await computeBlobSha256Hex(new Blob([pdfBytes], { type: "application/pdf" }));

  const metadataPayload = `REP-001:v1:MRN-1:CBC:2026-12-08 10:00 UTC:${contentSha256}`;
  const sigBytes = ed25519.sign(new TextEncoder().encode(metadataPayload), pathologistPriv);

  return {
    patientPrivateKey: patientKeys.privateKey,
    pdfBytes,
    bundle: {
      report_id: "rep-1",
      report_number: "REP-001",
      test_title: "Complete Blood Count",
      laboratory_name: "AAROGEN Central",
      ciphertext: uint8ArrayToBase64(ciphertext),
      nonce: uint8ArrayToBase64(nonce),
      key_capsule: keyCapsule,
      content_sha256: contentSha256,
      signature_ed25519: uint8ArrayToBase64(sigBytes),
      signer_public_key_hex: pathologistPubHex,
      metadata_payload: metadataPayload,
      reported_at: "2026-12-08T10:00:00Z",
    },
  };
}

describe("WEB-002-INTEGRATION X25519 + Ed25519 + SHA-256 browser crypto", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("verifies Ed25519 signature, decrypts X25519+AES-GCM bundle, and validates SHA-256 digest", async () => {
    const { bundle, patientPrivateKey, pdfBytes } = await createValidBundle();
    const blob = await verifyAndDecryptReportBundle(bundle, patientPrivateKey);
    expect(blob.type).toBe("application/pdf");
    const decrypted = new Uint8Array(await readBlobAsArrayBuffer(blob));
    expect(Array.from(decrypted)).toEqual(Array.from(pdfBytes));
  });

  it("TEST ONLY binds the V2 identity, lineage, digest, patient key and lifecycle", async () => {
    const {bundle,patientPrivateKey}=await createValidBundle();
    const signing=ed25519.utils.randomSecretKey();
    const {x25519}=await import("@noble/curves/ed25519.js");
    const recipient=uint8ArrayToBase64(x25519.getPublicKey(patientPrivateKey));
    const issuance={id:"rep-2",number:2,source:bundle.report_id,key:"key",site:"site",challenge:"proof",issued:1,context:"c".repeat(64)};
    const message=["aarogen-report","v2","lab","order",recipient,bundle.content_sha256,...Object.values(issuance)].join(":");
    const valid={...bundle,issuance,report_id:issuance.id,report_version:2,tenant_id:"lab",order_id:"order",
      signer_key_status:"ACTIVE",lifecycle:"CURRENT",metadata_payload:message,
      signer_public_key_hex:uint8ArrayToHex(ed25519.getPublicKey(signing)),
      signature_ed25519:uint8ArrayToBase64(ed25519.sign(new TextEncoder().encode(message),signing))};
    await expect(verifyAndDecryptReportBundle(valid,patientPrivateKey)).resolves.toBeInstanceOf(Blob);
    for(const changes of [{report_id:"rep-1"},{report_version:1},{order_id:"other"},{lifecycle:"WITHDRAWN"},
      {issuance:{...issuance,source:"another"}},{tenant_id:"other"},{issuance:{...issuance,challenge:"replay"}}]){
      await expect(verifyAndDecryptReportBundle({...valid,...changes},patientPrivateKey)).rejects.toThrow();
    }
  });

  it("rejects invalid Ed25519 signature (fail-closed)", async () => {
    const { bundle, patientPrivateKey } = await createValidBundle();
    const tampered = { ...bundle, metadata_payload: `${bundle.metadata_payload}:tampered` };
    await expect(verifyAndDecryptReportBundle(tampered, patientPrivateKey)).rejects.toThrow(
      /Ed25519 pathologist signature verification failed/i
    );
  });

  it("rejects corrupted PDF SHA-256 digest (fail-closed)", async () => {
    const { bundle, patientPrivateKey } = await createValidBundle();
    const tampered = { ...bundle, content_sha256: "0".repeat(64) };
    await expect(verifyAndDecryptReportBundle(tampered, patientPrivateKey)).rejects.toThrow(
      /SHA-256 digest mismatch/i
    );
  });

  it("rejects missing public key and revoked signing key", async () => {
    const { bundle, patientPrivateKey } = await createValidBundle();
    await expect(
      verifyAndDecryptReportBundle({ ...bundle, signer_public_key_hex: "" }, patientPrivateKey)
    ).rejects.toThrow(/missing pathologist public key/i);

    await expect(
      verifyAndDecryptReportBundle({ ...bundle, signer_key_status: "REVOKED" }, patientPrivateKey)
    ).rejects.toThrow(/revoked/i);
  });

  it("rejects wrong / rotated recipient X25519 private key", async () => {
    const { bundle } = await createValidBundle();
    const wrongKeys = generateX25519KeyPair();
    await expect(verifyAndDecryptReportBundle(bundle, wrongKeys.privateKey)).rejects.toThrow();
  });

  it("decrypts in EncryptedReportViewerModal and revokes Blob URL on close", async () => {
    const user = userEvent.setup();
    const { bundle, patientPrivateKey } = await createValidBundle();
    const createObjUrl = vi.fn(() => "blob:http://localhost/decrypted-1");
    const revokeObjUrl = vi.fn();
    vi.stubGlobal("URL", {
      ...URL,
      createObjectURL: createObjUrl,
      revokeObjectURL: revokeObjUrl,
    });
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(JSON.stringify(bundle), {
          status: 200,
          headers: { "content-type": "application/json" },
        })
      )
    );

    const onClose = vi.fn();
    const { unmount } = render(
      <EncryptedReportViewerModal
        reportId="rep-1"
        title="Complete Blood Count"
        onClose={onClose}
      />
    );

    await waitFor(() => {
      expect(screen.getByLabelText("X25519 Private Key")).toBeInTheDocument();
    });

    await user.type(
      screen.getByLabelText("X25519 Private Key"),
      uint8ArrayToBase64(patientPrivateKey)
    );
    await user.click(screen.getByRole("button", { name: /Verify Signature & Decrypt Report/i }));

    await waitFor(() => {
      expect(screen.getByRole("link", { name: /Download PDF/i })).toHaveAttribute(
        "href",
        "blob:http://localhost/decrypted-1"
      );
    });

    unmount();
    expect(revokeObjUrl).toHaveBeenCalledWith("blob:http://localhost/decrypted-1");
  });

  it("shows explicit error when encrypted report endpoint is unavailable (503)", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () =>
        new Response(JSON.stringify({ detail: "Vault storage unavailable" }), {
          status: 503,
          headers: { "content-type": "application/json" },
        })
      )
    );

    render(
      <EncryptedReportViewerModal reportId="rep-1" title="CBC" onClose={() => {}} />
    );

    await waitFor(() => {
      expect(screen.getByText(/Encrypted Report Verification Failed/i)).toBeInTheDocument();
    });
    expect(screen.getByText(/Vault storage unavailable/i)).toBeInTheDocument();
  });
});
