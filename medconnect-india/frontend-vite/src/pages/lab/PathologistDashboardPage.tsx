import { useCallback, useEffect, useState } from "react";
import { AlertTriangle, CheckCircle2, KeyRound, ShieldCheck } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { LabCriticalAlertItem, LabWorklistItem } from "@/lib/api/types";
import {
  base64ToUint8Array,
  encryptAesGcm,
  generateEd25519KeyPair,
  signReportEd25519,
  uint8ArrayToBase64,
  uint8ArrayToHex,
  wrapDekForRecipient,
} from "@/lib/crypto/reportCrypto";
import { useActiveLab } from "./labUtils";

export function PathologistDashboardPage() {
  const { user, membership, labId } = useActiveLab();
  const [worklist, setWorklist] = useState<LabWorklistItem[]>([]);
  const [alerts, setAlerts] = useState<LabCriticalAlertItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  // Ephemeral in-memory Ed25519 signing key (never persisted to localStorage or sent to backend)
  const [signingPrivKey, setSigningPrivKey] = useState<Uint8Array | null>(null);
  const [signingPubHex, setSigningPubHex] = useState<string | null>(null);

  const loadPathologistData = useCallback(async () => {
    if (!labId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [workRes, alertRes] = await Promise.allSettled([
        apiFetch<{ items?: LabWorklistItem[] }>(endpoints.laboratories.worklist(labId)),
        apiFetch<LabCriticalAlertItem[]>(endpoints.laboratories.criticalAlerts(labId)),
      ]);
      if (workRes.status === "fulfilled") setWorklist(workRes.value?.items ?? []);
      if (alertRes.status === "fulfilled") setAlerts(alertRes.value ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Pathologist workspace.");
    } finally {
      setLoading(false);
    }
  }, [labId]);

  useEffect(() => {
    void loadPathologistData();
    return () => {
      if (signingPrivKey) signingPrivKey.fill(0);
    };
  }, [loadPathologistData, signingPrivKey]);

  const handleEnrollSigningKey = async () => {
    if (!labId || !user?.id) return;
    setError(null);
    setMsg(null);
    const { privateKey, publicKeyHex } = generateEd25519KeyPair();
    try {
      const pop = signReportEd25519(
        `aarogen-signing-key:${labId}:${user.id}:${publicKeyHex}`,
        privateKey
      );
      await apiFetch(endpoints.laboratories.enrollSigningKey(labId), {
        method: "POST",
        body: JSON.stringify({
          pathologist_user_id: user.id,
          public_key_hex: publicKeyHex,
          proof_of_possession_b64: pop,
        }),
      });
      if (signingPrivKey) signingPrivKey.fill(0);
      setSigningPrivKey(privateKey);
      setSigningPubHex(publicKeyHex);
      setMsg(`Active Ed25519 signing key enrolled (${publicKeyHex.slice(0, 12)}…). Private key held in memory only.`);
    } catch (err) {
      privateKey.fill(0);
      setError(err instanceof Error ? err.message : "Signing key enrollment failed.");
    }
  };

  const handleVerifyResult = async (resultId: string) => {
    if (!labId) return;
    setError(null);
    setMsg(null);
    try {
      await apiFetch(endpoints.laboratories.verifyResult(labId), {
        method: "POST",
        body: JSON.stringify({ result_ids: [resultId] }),
      });
      setMsg("Result verified by Pathologist.");
      await loadPathologistData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to verify result.");
    }
  };

  const handleAcknowledgeAlert = async (alertId: string) => {
    if (!labId) return;
    setError(null);
    try {
      await apiFetch(endpoints.laboratories.acknowledgeAlert(labId, alertId), { method: "POST" });
      await loadPathologistData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to acknowledge critical alert.");
    }
  };

  const handleSignAndReleaseOrder = async (orderId: string) => {
    if (!labId) return;
    if (!signingPrivKey) {
      setError("Enroll or unlock your personal Ed25519 signing key before certifying reports.");
      return;
    }
    setError(null);
    setMsg(null);
    try {
      const [{ public_key: recipientPublicKey }, pdfRes] = await Promise.all([
        apiFetch<{ public_key: string }>(endpoints.laboratories.orderRecipient(labId, orderId)),
        fetch(`/api/v1${endpoints.laboratories.verifiedPdf(labId, orderId)}`, {
          credentials: "include",
        }),
      ]);
      if (!pdfRes.ok) {
        throw new Error(`Unable to fetch verified PDF (HTTP ${pdfRes.status}).`);
      }
      const pdfBytes = new Uint8Array(await pdfRes.arrayBuffer());
      const hashBuf = await globalThis.crypto.subtle.digest(
        "SHA-256",
        pdfBytes as unknown as BufferSource
      );
      const reportPdfHash = uint8ArrayToHex(new Uint8Array(hashBuf));

      const dek = globalThis.crypto.getRandomValues(new Uint8Array(32));
      const { ciphertext, nonce } = await encryptAesGcm(pdfBytes, dek);
      const keyCapsule = await wrapDekForRecipient(dek, base64ToUint8Array(recipientPublicKey));
      dek.fill(0);

      const signedPayload = `aarogen-report:v1:${labId}:${orderId}:${recipientPublicKey}:${reportPdfHash}`;
      const signature = signReportEd25519(signedPayload, signingPrivKey);

      await apiFetch(endpoints.laboratories.signReport(labId), {
        method: "POST",
        body: JSON.stringify({
          order_id: orderId,
          recipient_public_key: recipientPublicKey,
          report_pdf_hash: reportPdfHash,
          signature_ed25519: signature,
          ciphertext: uint8ArrayToBase64(ciphertext),
          nonce: uint8ArrayToBase64(nonce),
          key_capsule: keyCapsule,
        }),
      });
      setMsg(`Report for order ${orderId.slice(0, 8)} signed with Ed25519 and released.`);
      await loadPathologistData();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Report certification failed.");
    }
  };

  if (loading) return <LoadingState message="Loading Pathologist Clinical Review..." />;

  const uniqueVerifiedOrders = Array.from(
    new Map(
      worklist
        .filter((w) => w.status === "PATHOLOGIST_VERIFIED")
        .map((w) => [w.order_id, w])
    ).values()
  );

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-aarogen-border bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-aarogen-navy">
              Pathologist Clinical Review · {membership?.laboratory_name}
            </h1>
            <p className="mt-1 text-xs text-aarogen-muted">
              Personal Ed25519 signing custody · Unverified results cannot be certified or released
            </p>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge tone={signingPrivKey ? "success" : "warning"}>
              <KeyRound className="h-3.5 w-3.5" aria-hidden="true" />
              <span>
                {signingPubHex ? `Key ${signingPubHex.slice(0, 10)}…` : "No In-Memory Signing Key"}
              </span>
            </StatusBadge>
            <Button size="sm" variant="outline" onClick={() => void handleEnrollSigningKey()}>
              Enroll Personal Signing Key
            </Button>
          </div>
        </div>
      </section>

      {error && <ErrorState message={error} onRetry={loadPathologistData} />}
      {msg && (
        <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
          {msg}
        </div>
      )}

      {alerts.length > 0 && (
        <Card title="Critical &amp; Delta Alerts">
          <ul className="divide-y divide-aarogen-border text-xs">
            {alerts.map((a) => (
              <li key={a.id} className="flex items-center justify-between py-2.5">
                <span className="flex items-center gap-2 font-semibold text-red-800">
                  <AlertTriangle className="h-4 w-4" aria-hidden="true" />
                  {a.order_number || "Order"} · {a.parameter_name}: {a.clinical_value}
                </span>
                {!a.acknowledged && (
                  <Button size="sm" variant="outline" onClick={() => void handleAcknowledgeAlert(a.id)}>
                    Acknowledge
                  </Button>
                )}
              </li>
            ))}
          </ul>
        </Card>
      )}

      <Card title="Pending Clinical Verification Worklist" subtitle="TECH_REVIEWED and PATHOLOGIST_VERIFIED parameters">
        {worklist.length === 0 ? (
          <EmptyState title="Worklist clear" description="Tech-reviewed parameters awaiting pathologist verification appear here." />
        ) : (
          <ul className="divide-y divide-aarogen-border text-xs">
            {worklist.map((item) => (
              <li key={item.result_id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                <div>
                  <p className="font-semibold text-aarogen-navy">
                    {item.order_number} · {item.parameter_name}: {item.clinical_value} {item.unit || ""}
                  </p>
                  <p className="font-mono text-aarogen-muted">Barcode: {item.barcode}</p>
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge tone={item.status === "PATHOLOGIST_VERIFIED" ? "success" : "warning"}>
                    {item.status}
                  </StatusBadge>
                  {item.status === "TECH_REVIEWED" && (
                    <Button size="sm" onClick={() => void handleVerifyResult(item.result_id)}>
                      <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Verify Result</span>
                    </Button>
                  )}
                </div>
              </li>
            ))}
          </ul>
        )}
      </Card>

      <Card title="Ed25519 Report Certification &amp; Release" subtitle="Encrypts PDF with patient X25519 key and signs with your Ed25519 key">
        {uniqueVerifiedOrders.length === 0 ? (
          <EmptyState
            title="No verified orders ready for signature"
            description="All parameters on an order must reach PATHOLOGIST_VERIFIED before signing."
          />
        ) : (
          <ul className="divide-y divide-aarogen-border text-xs">
            {uniqueVerifiedOrders.map((ord) => (
              <li key={ord.order_id} className="flex items-center justify-between py-2.5">
                <span className="font-semibold text-aarogen-navy">Order #{ord.order_number}</span>
                <Button size="sm" onClick={() => void handleSignAndReleaseOrder(ord.order_id)}>
                  <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Sign &amp; Release Report</span>
                </Button>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
