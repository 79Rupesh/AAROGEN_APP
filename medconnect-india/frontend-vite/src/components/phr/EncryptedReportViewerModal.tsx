import React, { useCallback, useEffect, useRef, useState } from "react";
import { Download, KeyRound, ShieldAlert, ShieldCheck, X } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { ApiError, apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import {
  base64ToUint8Array,
  hexToUint8Array,
  verifyAndDecryptReportBundle,
  type EncryptedReportResponse,
} from "@/lib/crypto/reportCrypto";
import {
  getActivePrivateKey,
  loadVaultFromStorage,
  unlockPatientVault,
} from "@/lib/crypto/keystore";

interface EncryptedReportViewerModalProps {
  reportId: string;
  title: string;
  initialPrivateKey?: Uint8Array | null;
  onClose: () => void;
}

function parsePrivateKeyInput(raw: string): Uint8Array {
  const trimmed = raw.trim();
  if (/^(0x)?[0-9a-fA-F]{64}$/.test(trimmed)) {
    return hexToUint8Array(trimmed);
  }
  const bytes = base64ToUint8Array(trimmed);
  if (bytes.length !== 32) {
    throw new Error("Private key must decode to exactly 32 bytes (Base64 or 64-char hex).");
  }
  return bytes;
}

export function EncryptedReportViewerModal({
  reportId,
  title,
  initialPrivateKey = null,
  onClose,
}: EncryptedReportViewerModalProps) {
  const [bundle, setBundle] = useState<EncryptedReportResponse | null>(null);
  const [keyInput, setKeyInput] = useState("");
  const [passphraseInput, setPassphraseInput] = useState("");
  const [hasStoredVault, setHasStoredVault] = useState<boolean>(() => Boolean(loadVaultFromStorage()));
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const blobUrlRef = useRef<string | null>(null);
  const generation = useRef(0);
  const [loading, setLoading] = useState(true);
  const [decrypting, setDecrypting] = useState(false);
  const [error, setError] = useState<{ message: string; status?: number } | null>(null);

  const decryptWithKey = useCallback(
    async (targetBundle: EncryptedReportResponse, privateKey: Uint8Array) => {
      const active = generation.current;
      setDecrypting(true);
      setError(null);
      try {
        const pdfBlob = await verifyAndDecryptReportBundle(targetBundle, privateKey);
        if (active !== generation.current) return;
        const url = URL.createObjectURL(pdfBlob);
        if (blobUrlRef.current) URL.revokeObjectURL(blobUrlRef.current);
        blobUrlRef.current = url;
        setBlobUrl(url);
      } catch (err) {
        if (active !== generation.current) return;
        setError({
          message: err instanceof Error ? err.message : "Failed to verify and decrypt report.",
        });
      } finally {
        privateKey.fill(0);
        if (active === generation.current) setDecrypting(false);
      }
    },
    []
  );

  const loadBundle = useCallback(async () => {
    const active = generation.current;
    setBlobUrl(null);
    setBundle(null);
    setKeyInput("");
    setPassphraseInput("");
    setDecrypting(false);
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<EncryptedReportResponse>(
        endpoints.patients.encryptedReport(reportId)
      );
      if (active !== generation.current) return;
      if(data.report_id!==reportId)throw new Error("Unexpected report.");
      setBundle(data);
      const vaultKey = initialPrivateKey
        ? new Uint8Array(initialPrivateKey)
        : getActivePrivateKey();
      setHasStoredVault(Boolean(loadVaultFromStorage()));
      if (vaultKey) {
        await decryptWithKey(data, vaultKey);
      }
    } catch (err) {
      if (active !== generation.current) return;
      const status = err instanceof ApiError ? err.status : undefined;
      setError({
        message: err instanceof Error ? err.message : "Failed to fetch encrypted report bundle.",
        status,
      });
    } finally {
      if (active === generation.current) setLoading(false);
    }
  }, [reportId, initialPrivateKey, decryptWithKey]);

  const cancelPendingWork = useCallback(() => { generation.current++; }, []);
  useEffect(() => {
    void loadBundle();
    return () => {
      cancelPendingWork();
      if (blobUrlRef.current) {
        URL.revokeObjectURL(blobUrlRef.current);
        blobUrlRef.current = null;
      }
    };
  }, [loadBundle, cancelPendingWork]);

  const handlePassphraseUnlock = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bundle) return;
    const envelope = loadVaultFromStorage();
    if (!envelope) {
      setError({ message: "No encrypted browser keystore found for this account." });
      return;
    }
    try {
      const active = generation.current;
      const { privateKey } = await unlockPatientVault(passphraseInput, envelope);
      if (active !== generation.current) {privateKey.fill(0); return;}
      setPassphraseInput("");
      await decryptWithKey(bundle, privateKey);
    } catch (err) {
      setError({ message: err instanceof Error ? err.message : "Failed to unlock keystore." });
    }
  };

  const handleDecryptSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!bundle) return;
    try {
      const keyBytes = parsePrivateKeyInput(keyInput);
      setKeyInput("");
      await decryptWithKey(bundle, keyBytes);
    } catch (err) {
      setError({ message: err instanceof Error ? err.message : "Invalid private key format." });
    }
  };

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={`Encrypted Report Viewer: ${title}`}
      className="fixed inset-0 z-50 flex items-center justify-center bg-aarogen-deep-navy/60 p-4"
    >
      <div className="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-aarogen-border bg-white shadow-xl">
        <header className="flex items-center justify-between gap-3 border-b border-aarogen-border px-5 py-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-aarogen-green" aria-hidden="true" />
            <div>
              <h2 className="text-sm font-bold text-aarogen-navy">{title}</h2>
              <p className="text-[11px] text-aarogen-muted">
                X25519 + Ed25519 + SHA-256 Client-Side Zero-Knowledge Decryption
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {blobUrl && (
              <a
                href={blobUrl}
                download={`${title.replace(/[^a-z0-9-_]+/gi, "_")}.pdf`}
                className="inline-flex items-center gap-1.5 rounded-lg bg-aarogen-blue px-3 py-1.5 text-xs font-medium text-white hover:bg-aarogen-blue-hover"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Download PDF</span>
              </a>
            )}
            <Button variant="ghost" size="sm" onClick={onClose} aria-label="Close encrypted viewer">
              <X className="h-4 w-4" />
            </Button>
          </div>
        </header>

        <div className="flex-1 overflow-auto p-5 space-y-4">
          {loading && <LoadingState message="Fetching encrypted report envelope..." />}
          {decrypting && <LoadingState message="Verifying Ed25519 signature, decrypting AES-256-GCM, and checking SHA-256 digest..." />}

          {error && (
            <ErrorState
              title="Encrypted Report Verification Failed"
              message={error.message}
              statusCode={error.status}
              onRetry={loadBundle}
            />
          )}

          {!loading && !decrypting && bundle && !blobUrl && (
            <div className="space-y-4">
              {hasStoredVault && (
                <form onSubmit={handlePassphraseUnlock} className="space-y-3 rounded-xl border border-aarogen-border bg-sky-50/60 p-4">
                  <div className="flex items-center gap-2 text-xs font-semibold text-aarogen-navy">
                    <KeyRound className="h-4 w-4 text-aarogen-blue" aria-hidden="true" />
                    <span>Unlock Your Encrypted Browser Keystore</span>
                  </div>
                  <input
                    type="password"
                    aria-label="Keystore Passphrase"
                    value={passphraseInput}
                    onChange={(e) => setPassphraseInput(e.target.value)}
                    placeholder="Enter your keystore passphrase"
                    className="w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-xs"
                  />
                  <Button type="submit" size="sm" disabled={!passphraseInput}>
                    Unlock &amp; Decrypt Report
                  </Button>
                </form>
              )}

              <form onSubmit={handleDecryptSubmit} className="space-y-3 rounded-xl border border-aarogen-border bg-aarogen-surface-muted p-4">
                <div className="flex items-center gap-2 text-xs font-semibold text-aarogen-navy">
                  <KeyRound className="h-4 w-4 text-aarogen-blue" aria-hidden="true" />
                  <span>Or Paste Your X25519 Private Key (Never Sent to Server)</span>
                </div>
                <input
                  type="password"
                  aria-label="X25519 Private Key"
                  value={keyInput}
                  onChange={(e) => setKeyInput(e.target.value)}
                  placeholder="Paste 32-byte Base64 or 64-char hex private key"
                  className="w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-xs font-mono"
                />
                <Button type="submit" size="sm" disabled={!keyInput.trim()}>
                  Verify Signature &amp; Decrypt Report
                </Button>
              </form>
            </div>
          )}

          {!loading && !decrypting && !error && blobUrl && (
            <iframe
              src={blobUrl}
              title={title}
              className="h-[66vh] w-full rounded-lg border border-aarogen-border"
            />
          )}

          <p className="flex items-center gap-1.5 text-[11px] text-aarogen-muted">
            <ShieldAlert className="h-3.5 w-3.5" aria-hidden="true" />
            Private keys and decrypted PDFs remain strictly in ephemeral browser memory and are cleared on close.
          </p>
        </div>
      </div>
    </div>
  );
}
