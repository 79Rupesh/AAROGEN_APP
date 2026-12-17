import React, { useCallback, useEffect, useRef, useState } from "react";
import { Download, KeyRound, ShieldAlert, ShieldCheck, X } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { ApiError, apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { DoctorReportSummary } from "@/lib/api/types";
import {
  base64ToUint8Array,
  hexToUint8Array,
  verifyAndDecryptReportBundle,
  type EncryptedReportResponse,
  type KeyCapsule,
} from "@/lib/crypto/reportCrypto";
import {
  getActiveDoctorPrivateKey,
  loadDoctorVaultFromStorage,
  unlockDoctorVault,
} from "@/lib/crypto/keystore";

interface DoctorCapsuleBundle extends Omit<EncryptedReportResponse, "key_capsule"> {
  key_capsule?: KeyCapsule;
  re_encrypted_key_capsule?: KeyCapsule;
  doctor_key_status?: string;
}

interface DoctorEncryptedReportModalProps {
  report: DoctorReportSummary;
  onClose: () => void;
}

function parseKeyInput(raw: string): Uint8Array {
  const trimmed = raw.trim();
  if (/^(0x)?[0-9a-fA-F]{64}$/.test(trimmed)) {
    return hexToUint8Array(trimmed);
  }
  const bytes = base64ToUint8Array(trimmed);
  if (bytes.length !== 32) {
    throw new Error("Private key must decode to 32 bytes (Base64 or 64-char hex).");
  }
  return bytes;
}

export function DoctorEncryptedReportModal({ report, onClose }: DoctorEncryptedReportModalProps) {
  const [bundle, setBundle] = useState<EncryptedReportResponse | null>(null);
  const [passphrase, setPassphrase] = useState("");
  const [keyInput, setKeyInput] = useState("");
  const [hasVault, setHasVault] = useState(() => Boolean(loadDoctorVaultFromStorage()));
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const blobUrlRef = useRef<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [decrypting, setDecrypting] = useState(false);
  const [error, setError] = useState<{ message: string; status?: number } | null>(null);

  const sequence=useRef(0);
  const cancel=useCallback(()=>{sequence.current++;},[]);
  const decryptWithKey = useCallback(async (target: EncryptedReportResponse, privKey: Uint8Array, refresh=true) => {
    const current=sequence.current;
    setDecrypting(true);
    setError(null);
    try {
      if(refresh){
        const raw=await apiFetch<DoctorCapsuleBundle>(endpoints.doctors.reportCapsule(report.report_id));
        const capsule=raw.re_encrypted_key_capsule || raw.key_capsule;
        if(!capsule || raw.doctor_key_status?.toUpperCase()==="REVOKED" ||
           raw.report_id!==target.report_id || raw.content_sha256!==target.content_sha256 ||
           raw.lifecycle!==target.lifecycle) throw new Error("Authorization or report status changed. Refresh history.");
        target={...raw,key_capsule:capsule};
      }
      if(target.report_id!==report.report_id) throw new Error("Unexpected report.");
      const pdfBlob = await verifyAndDecryptReportBundle(target, privKey);
      if(current!==sequence.current) return;
      const url = URL.createObjectURL(pdfBlob);
      if (blobUrlRef.current) URL.revokeObjectURL(blobUrlRef.current);
      blobUrlRef.current = url;
      setBlobUrl(url);
    } catch (err) {
      if(current!==sequence.current) return;
      setError({ message: err instanceof Error ? err.message : "Failed to decrypt report." });
    } finally {
      privKey.fill(0);
      if(current===sequence.current) setDecrypting(false);
    }
  }, [report.report_id]);

  const loadCapsule = useCallback(async () => {
    const current=++sequence.current;
    setBlobUrl(null);
    setBundle(null);
    setDecrypting(false);
    setLoading(true);
    setError(null);
    try {
      const raw = await apiFetch<DoctorCapsuleBundle>(endpoints.doctors.reportCapsule(report.report_id));
      if(current!==sequence.current) return;
      if(raw.report_id!==report.report_id || (report.lifecycle && raw.lifecycle!==report.lifecycle)) {
        throw new Error("Report version changed. Refresh history.");
      }
      const capsule = raw.re_encrypted_key_capsule || raw.key_capsule;
      if (!capsule) {
        throw new Error("No active doctor re-encrypted key capsule available for this report.");
      }
      if (raw.doctor_key_status && raw.doctor_key_status.toUpperCase() === "REVOKED") {
        throw new Error("Your doctor encryption key has been revoked.");
      }
      const normalized: EncryptedReportResponse = { ...raw, key_capsule: capsule };
      setBundle(normalized);
      setHasVault(Boolean(loadDoctorVaultFromStorage()));
      const memKey = getActiveDoctorPrivateKey();
      if (memKey) {
        await decryptWithKey(normalized, memKey, false);
      }
    } catch (err) {
      if(current!==sequence.current) return;
      setError({
        message: err instanceof Error ? err.message : "Unable to fetch authorized report capsule.",
        status: err instanceof ApiError ? err.status : undefined,
      });
    } finally {
      if(current===sequence.current)setLoading(false);
    }
  }, [report.report_id,report.lifecycle,decryptWithKey]);

  useEffect(() => {
    void loadCapsule();
    return () => {
      cancel();
      if (blobUrlRef.current) {
        URL.revokeObjectURL(blobUrlRef.current);
        blobUrlRef.current = null;
      }
    };
  }, [loadCapsule,cancel]);

  const handlePassphraseUnlock = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bundle) return;
    const envelope = loadDoctorVaultFromStorage();
    if (!envelope) {
      setError({ message: "No encrypted doctor keystore found in this browser." });
      return;
    }
    try {
      const { privateKey } = await unlockDoctorVault(passphrase, envelope);
      setPassphrase("");
      await decryptWithKey(bundle, privateKey);
    } catch (err) {
      setError({ message: err instanceof Error ? err.message : "Incorrect keystore passphrase." });
    }
  };

  const handleRawKeySubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bundle) return;
    try {
      const bytes = parseKeyInput(keyInput);
      setKeyInput("");
      await decryptWithKey(bundle, bytes);
    } catch (err) {
      setError({ message: err instanceof Error ? err.message : "Invalid private key format." });
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={`Doctor Encrypted Report Viewer: ${report.report_number}`}
      className="fixed inset-0 z-50 flex items-center justify-center bg-aarogen-deep-navy/60 p-4"
    >
      <div className="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-aarogen-border bg-white shadow-xl">
        <header className="flex items-center justify-between gap-3 border-b border-aarogen-border px-5 py-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-aarogen-green" aria-hidden="true" />
            <div>
              <h2 className="text-sm font-bold text-aarogen-navy">
                {report.report_number} · {report.patient_name}
              </h2>
              <p className="text-[11px] text-aarogen-muted">
                Doctor Re-Encrypted Capsule · Ed25519 + SHA-256 Verified
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {blobUrl && (
              <a
                href={blobUrl}
                download={`${report.report_number}.pdf`}
                className="inline-flex items-center gap-1.5 rounded-lg bg-aarogen-blue px-3 py-1.5 text-xs font-medium text-white hover:bg-aarogen-blue-hover"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Download PDF</span>
              </a>
            )}
            <Button variant="ghost" size="sm" onClick={onClose} aria-label="Close report viewer">
              <X className="h-4 w-4" />
            </Button>
          </div>
        </header>

        <div className="flex-1 space-y-4 overflow-auto p-5">
          {loading && <LoadingState message="Fetching consent-gated doctor key capsule..." />}
          {decrypting && <LoadingState message="Verifying pathologist signature and decrypting PDF..." />}
          {error && (
            <ErrorState
              title="Authorized Report Access Failed"
              message={error.message}
              statusCode={error.status}
              onRetry={loadCapsule}
            />
          )}

          {!loading && !decrypting && bundle && !blobUrl && (
            <div className="space-y-4">
              {hasVault && (
                <form onSubmit={handlePassphraseUnlock} className="space-y-3 rounded-xl border border-aarogen-border bg-sky-50/60 p-4">
                  <div className="flex items-center gap-2 text-xs font-semibold text-aarogen-navy">
                    <KeyRound className="h-4 w-4 text-aarogen-blue" aria-hidden="true" />
                    <span>Unlock Doctor Browser Keystore</span>
                  </div>
                  <input
                    type="password"
                    aria-label="Doctor Keystore Passphrase"
                    value={passphrase}
                    onChange={(e) => setPassphrase(e.target.value)}
                    placeholder="Enter doctor keystore passphrase"
                    className="w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-xs"
                  />
                  <Button type="submit" size="sm" disabled={!passphrase}>
                    Unlock &amp; Decrypt Report
                  </Button>
                </form>
              )}

              <form onSubmit={handleRawKeySubmit} className="space-y-3 rounded-xl border border-aarogen-border bg-aarogen-surface-muted p-4">
                <div className="flex items-center gap-2 text-xs font-semibold text-aarogen-navy">
                  <KeyRound className="h-4 w-4 text-aarogen-blue" aria-hidden="true" />
                  <span>Or Paste Doctor X25519 Private Key</span>
                </div>
                <input
                  type="password"
                  aria-label="Doctor X25519 Private Key"
                  value={keyInput}
                  onChange={(e) => setKeyInput(e.target.value)}
                  placeholder="Paste 32-byte Base64 or 64-char hex private key"
                  className="w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-xs font-mono"
                />
                <Button type="submit" size="sm" disabled={!keyInput.trim()}>
                  Verify &amp; Decrypt
                </Button>
              </form>
            </div>
          )}

          {!loading && !decrypting && !error && blobUrl && (
            <iframe
              src={blobUrl}
              title={report.report_number}
              className="h-[64vh] w-full rounded-lg border border-aarogen-border"
            />
          )}

          <p className="flex items-center gap-1.5 text-[11px] text-aarogen-muted">
            <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
            Doctor private keys and decrypted PHI remain in ephemeral browser memory only.
          </p>
        </div>
      </div>
    </div>
  );
}
