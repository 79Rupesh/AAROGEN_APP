"use client";

import React, { useState, useEffect, useCallback } from "react";
import { apiFetch } from "@/lib/api";
import {
  base64ToUint8Array,
  buildDoctorCapsuleAad,
  KeyCapsule,
  unwrapReportKey,
  wrapDekForRecipient,
} from "@/lib/crypto";
import {
  getActivePrivateKey,
  loadVaultFromStorage,
  unlockPatientVault,
} from "@/lib/keystore";
import {
  ShieldCheck,
  ShieldAlert,
  Clock,
  CheckCircle2,
  XCircle,
  Ban,
  History,
  KeyRound,
  FileText,
  Lock,
} from "lucide-react";

export interface ConsentSharedReportItem {
  report_id: string;
  order_id: string;
  report_number: string;
  order_number: string;
  reported_at: string;
  has_doctor_capsule: boolean;
}

export interface PatientConsentItem {
  id: string;
  global_patient_id: string;
  requesting_tenant_id?: string | null;
  requesting_lab_name?: string | null;
  requesting_doctor_user_id?: string | null;
  requesting_doctor_name?: string | null;
  requesting_doctor_verified: boolean;
  requesting_doctor_clinic?: string | null;
  requesting_doctor_public_key_b64?: string | null;
  requesting_doctor_key_fingerprint?: string | null;
  requesting_doctor_key_version?: number | null;
  requesting_doctor_key_id?: string | null;
  requesting_doctor_key_status?: string | null;
  shared_reports?: ConsentSharedReportItem[];
  disclosing_tenant_id: string;
  disclosing_lab_name: string;
  scope: string;
  order_id?: string | null;
  purpose?: string | null;
  status: "PENDING" | "ACTIVE" | "REJECTED" | "REVOKED" | "EXPIRED";
  expires_at: string;
  revoked_at?: string | null;
  rejected_at?: string | null;
  created_at: string;
}

interface ConsentAuditItem {
  id: string;
  event_type: string;
  created_at: string;
  details: Record<string, unknown>;
}

export function ManageDoctorAccess() {
  const [consents, setConsents] = useState<PatientConsentItem[]>([]);
  const [history, setHistory] = useState<ConsentAuditItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [actionBusyId, setActionBusyId] = useState<string | null>(null);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [confirmAction, setConfirmAction] = useState<{
    item: PatientConsentItem;
    action: "approve" | "reject" | "revoke" | "share_keys";
    label: string;
  } | null>(null);
  const [careConsentId, setCareConsentId] = useState<string | null>(null);
  const [vaultPassphrase, setVaultPassphrase] = useState("");
  const [vaultUnlockError, setVaultUnlockError] = useState<string | null>(null);

  const loadConsentData = useCallback(async () => {
    setLoading(true);
    try {
      const [cRes, hRes] = await Promise.all([
        apiFetch("/consent/me"),
        apiFetch("/consent/me/history"),
      ]);
      if (cRes.ok) {
        setConsents(await cRes.json());
      }
      if (hRes.ok) {
        setHistory(await hRes.json());
      }
    } catch {
      setFeedback({ type: "error", text: "Failed to load consent grants from server." });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadConsentData();
  }, [loadConsentData]);

  async function rewrapAndUploadCapsules(item: PatientConsentItem, patientPrivKey: Uint8Array): Promise<number> {
    if (
      !item.requesting_doctor_user_id ||
      !item.requesting_doctor_public_key_b64 ||
      !item.requesting_doctor_key_id ||
      !item.requesting_doctor_key_version ||
      !item.requesting_doctor_key_fingerprint ||
      !item.shared_reports ||
      item.shared_reports.length === 0
    ) {
      return 0;
    }

    const docPubBytes = base64ToUint8Array(item.requesting_doctor_public_key_b64);
    const capsulesPayload = [];

    for (const rep of item.shared_reports) {
      const repRes = await apiFetch(`/patients/reports/${rep.report_id}/encrypted`);
      if (!repRes.ok) {
        throw new Error(`Unable to fetch encrypted report ${rep.report_number} for key re-wrapping.`);
      }
      const bundle = await repRes.json();
      const dek = await unwrapReportKey(bundle.key_capsule as KeyCapsule, patientPrivKey);
      try {
        const aadContext = buildDoctorCapsuleAad({
          consentId: item.id,
          globalPatientId: item.global_patient_id,
          doctorUserId: item.requesting_doctor_user_id,
          reportId: rep.report_id,
          doctorKeyVersion: item.requesting_doctor_key_version,
          doctorKeyFingerprint: item.requesting_doctor_key_fingerprint,
        });
        const wrapped = await wrapDekForRecipient(dek, docPubBytes, aadContext);
        capsulesPayload.push({
          report_id: rep.report_id,
          doctor_key_id: item.requesting_doctor_key_id,
          doctor_key_version: item.requesting_doctor_key_version,
          patient_key_version: 1,
          encrypted_dek: wrapped.encrypted_dek,
          nonce: wrapped.nonce,
          ephemeral_public_key: wrapped.ephemeral_public_key,
          aad_context: aadContext,
        });
      } finally {
        dek.fill(0);
      }
    }

    if (capsulesPayload.length === 0) return 0;

    const upRes = await apiFetch(`/consent/${item.id}/capsules`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ capsules: capsulesPayload }),
    });
    const upData = await upRes.json();
    if (!upRes.ok) {
      throw new Error(upData.detail || "Failed to upload re-encrypted key capsules.");
    }
    return upData.capsules_stored || capsulesPayload.length;
  }

  async function executeConfirmedAction() {
    if (!confirmAction) return;
    const { item, action } = confirmAction;
    setVaultUnlockError(null);

    let patientPrivKey = getActivePrivateKey();
    const needsKeyRewrap =
      (action === "approve" || action === "share_keys") &&
      Boolean(item.requesting_doctor_public_key_b64) &&
      Boolean(item.shared_reports && item.shared_reports.length > 0);

    if (needsKeyRewrap && !patientPrivKey) {
      const env = loadVaultFromStorage();
      if (env && vaultPassphrase) {
        try {
          const unlocked = await unlockPatientVault(vaultPassphrase, env);
          patientPrivKey = unlocked.privateKey;
        } catch {
          setVaultUnlockError("Incorrect vault passphrase. Please try again to re-wrap report keys.");
          return;
        }
      } else if (action === "share_keys") {
        setVaultUnlockError(
          env
            ? "Enter your Patient Vault passphrase to unlock your private key for re-wrapping."
            : "No Patient Vault found on this device. Unlock or import your vault in the Security Vault tab first."
        );
        return;
      }
    }

    setActionBusyId(item.id);
    setFeedback(null);
    setCareConsentId(null);
      setConfirmAction(null);
    setVaultPassphrase("");

    try {
      if (action !== "share_keys") {
        const res = await apiFetch(`/consent/${item.id}/${action}`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: action === "approve" ? JSON.stringify({ clinical_access: careConsentId === item.id }) : undefined,
        });
        const data = await res.json();
        if (!res.ok) {
          throw new Error(data.detail || `Failed to ${action} consent.`);
        }
      }

      let wrappedCount = 0;
      if (needsKeyRewrap && patientPrivKey) {
        wrappedCount = await rewrapAndUploadCapsules(item, patientPrivKey);
      }

      if (action === "approve") {
        setFeedback({
          type: "success",
          text:
            wrappedCount > 0
              ? `Consent approved and ${wrappedCount} zero-knowledge key capsule(s) encrypted in your browser for the doctor.`
              : "Consent approved. Note: No encrypted key capsules were uploaded yet (unlock your Patient Vault and click 'Share Key Capsules' if needed).",
        });
      } else if (action === "share_keys") {
        setFeedback({
          type: "success",
          text: `${wrappedCount} zero-knowledge key capsule(s) encrypted in your browser and uploaded securely.`,
        });
      } else if (action === "reject") {
        setFeedback({ type: "success", text: "Consent request rejected." });
      } else {
        setFeedback({
          type: "success",
          text: "Consent revoked immediately. All future capsule and report access is blocked.",
        });
      }
      await loadConsentData();
    } catch (err: unknown) {
      setFeedback({
        type: "error",
        text: err instanceof Error ? err.message : "Action failed.",
      });
    } finally {
      setActionBusyId(null);
    }
  }

  const pending = consents.filter((c) => c.status === "PENDING");
  const active = consents.filter((c) => c.status === "ACTIVE");
  const past = consents.filter((c) => ["REJECTED", "REVOKED", "EXPIRED"].includes(c.status));

  const modalNeedsVaultUnlock =
    confirmAction &&
    (confirmAction.action === "approve" || confirmAction.action === "share_keys") &&
    Boolean(confirmAction.item.requesting_doctor_public_key_b64) &&
    Boolean(confirmAction.item.shared_reports && confirmAction.item.shared_reports.length > 0) &&
    !getActivePrivateKey();

  return (
    <div className="space-y-6">
      {/* Privacy & Revocation Notice */}
      <div className="p-4 bg-sky-50 border border-sky-200 rounded-xl text-xs text-sky-900 space-y-1">
        <div className="font-bold flex items-center gap-1.5">
          <ShieldCheck className="w-4 h-4 text-sky-700" />
          <span>Zero-Knowledge Patient Consent &amp; Key Sharing</span>
        </div>
        <p>
          You decide which doctor or laboratory can access your diagnostic reports, for what purpose, and for how long.
          When you approve, your browser unwraps each report key locally and creates a recipient-specific encrypted capsule for the doctor&apos;s X25519 key.
          Revoking active consent immediately blocks all future capsule and report access, though it cannot retrieve copies already downloaded by an authorized recipient.
        </p>
      </div>

      {feedback && (
        <div
          role="alert"
          className={`p-4 rounded-xl border text-sm font-medium ${
            feedback.type === "success"
              ? "bg-emerald-50 border-emerald-200 text-emerald-800"
              : "bg-rose-50 border-rose-200 text-rose-800"
          }`}
        >
          {feedback.text}
        </div>
      )}

      {/* Confirmation Modal */}
      {confirmAction && (
        <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
          <div className="bg-white max-w-lg w-full rounded-2xl border border-slate-200 p-6 shadow-xl space-y-4">
            <h3 className="text-lg font-bold text-slate-900">Confirm Consent &amp; Key Sharing</h3>
            <p className="text-sm text-slate-600">{confirmAction.label}</p>

            {confirmAction.action === "approve" && confirmAction.item.requesting_doctor_verified && confirmAction.item.scope === "FULL_HISTORY" && (
              <label className="flex items-start gap-3 rounded-xl border border-teal-200 p-3 text-sm">
                <input type="checkbox" checked={careConsentId === confirmAction.item.id} onChange={e => setCareConsentId(e.target.checked ? confirmAction.item.id : null)} />
                Also allow this doctor to record consultations, diagnoses and prescriptions and order tests at this laboratory until consent expires.
              </label>
            )}
            {(confirmAction.action === "approve" || confirmAction.action === "share_keys") && (
              <div className="p-3.5 bg-slate-50 border border-slate-200 rounded-xl text-xs space-y-2">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-slate-700">Doctor Verification:</span>
                  {confirmAction.item.requesting_doctor_verified ? (
                    <span className="text-emerald-700 font-semibold">Verified Medical Practitioner</span>
                  ) : (
                    <span className="text-amber-700 font-semibold">Unverified Identity (External NMC/HPR Pending)</span>
                  )}
                </div>
                <div>
                  <span className="font-semibold text-slate-700">Doctor Key Fingerprint:</span>{" "}
                  <span className="font-mono text-slate-900 break-all">
                    {confirmAction.item.requesting_doctor_key_fingerprint || "Not enrolled"}
                  </span>
                  {confirmAction.item.requesting_doctor_key_version && (
                    <span className="ml-1.5 text-slate-500">(v{confirmAction.item.requesting_doctor_key_version})</span>
                  )}
                </div>
                {confirmAction.item.shared_reports && confirmAction.item.shared_reports.length > 0 && (
                  <div>
                    <div className="font-semibold text-slate-700 mb-1">Reports Covered ({confirmAction.item.shared_reports.length}):</div>
                    <ul className="space-y-1 max-h-28 overflow-y-auto">
                      {confirmAction.item.shared_reports.map((rep) => (
                        <li key={rep.report_id} className="font-mono text-[11px] text-slate-700">
                          &bull; {rep.report_number} ({rep.order_number})
                        </li>
                      ))}
                    </ul>
                  </div>
                )}
              </div>
            )}

            {modalNeedsVaultUnlock && (
              <div className="p-3.5 bg-amber-50 border border-amber-200 rounded-xl space-y-2">
                <div className="text-xs font-semibold text-amber-900 flex items-center gap-1.5">
                  <Lock className="w-3.5 h-3.5" />
                  <span>Unlock Patient Vault to Re-Wrap Report Keys</span>
                </div>
                <input
                  type="password"
                  value={vaultPassphrase}
                  onChange={(e) => setVaultPassphrase(e.target.value)}
                  placeholder="Enter your Patient Vault passphrase"
                  className="w-full px-3 py-2 border border-amber-300 rounded-lg text-sm bg-white"
                />
                {vaultUnlockError && <p className="text-xs text-rose-700 font-medium">{vaultUnlockError}</p>}
              </div>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <button
                type="button"
                onClick={() => {
                  setCareConsentId(null);
      setConfirmAction(null);
                  setVaultPassphrase("");
                  setVaultUnlockError(null);
                }}
                className="px-4 py-2 text-xs font-semibold rounded-lg border border-slate-200 text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="button"
                onClick={executeConfirmedAction}
                className={`px-4 py-2 text-xs font-semibold rounded-lg text-white ${
                  confirmAction.action === "approve" || confirmAction.action === "share_keys"
                    ? "bg-emerald-600 hover:bg-emerald-700"
                    : "bg-rose-600 hover:bg-rose-700"
                }`}
              >
                Confirm {confirmAction.action === "share_keys" ? "KEY SHARING" : confirmAction.action.toUpperCase()}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* 1. Pending Consent Requests */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center justify-between">
          <h2 className="font-bold text-slate-900 flex items-center gap-2">
            <Clock className="w-4 h-4 text-amber-600" />
            <span>Pending Consent Requests ({pending.length})</span>
          </h2>
        </div>

        {loading ? (
          <div className="p-8 text-center text-xs text-slate-400">Loading consent requests...</div>
        ) : pending.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No pending doctor or laboratory access requests.</div>
        ) : (
          <div className="divide-y divide-slate-100">
            {pending.map((item) => (
              <div key={item.id} className="p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                <div className="space-y-1.5">
                  <div className="flex flex-wrap items-center gap-2">
                    <span className="font-bold text-slate-900">
                      {item.requesting_doctor_name ? `Dr. ${item.requesting_doctor_name}` : item.requesting_lab_name || "External Requestor"}
                    </span>
                    {item.requesting_doctor_user_id && (
                      item.requesting_doctor_verified ? (
                        <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
                          Verified Doctor
                        </span>
                      ) : (
                        <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-amber-50 text-amber-800 border border-amber-200 flex items-center gap-1">
                          <ShieldAlert className="w-3 h-3" /> Unverified Identity
                        </span>
                      )
                    )}
                  </div>
                  <div className="text-xs text-slate-600 space-y-0.5">
                    {item.requesting_doctor_clinic && <div>Clinic: {item.requesting_doctor_clinic}</div>}
                    <div>Disclosing Laboratory: <span className="font-medium text-slate-800">{item.disclosing_lab_name}</span></div>
                    <div>Scope: <span className="font-mono font-semibold">{item.scope}</span> {item.order_id ? `(Order: ${item.order_id.slice(0, 8)}...)` : ""}</div>
                    <div>Purpose: <span className="text-slate-800">{item.purpose || "Clinical evaluation"}</span></div>
                    <div>Expires: {new Date(item.expires_at).toLocaleString()}</div>
                    {item.requesting_doctor_user_id && (
                      <div className="pt-1 flex flex-wrap items-center gap-1.5 text-[11px]">
                        <KeyRound className="w-3.5 h-3.5 text-slate-500" />
                        <span className="font-semibold text-slate-700">Key Fingerprint:</span>
                        <span className="font-mono text-slate-800">
                          {item.requesting_doctor_key_fingerprint || "Not enrolled"}
                        </span>
                        {item.requesting_doctor_key_version && (
                          <span className="px-1.5 py-0.5 rounded bg-slate-100 text-slate-600 font-mono">
                            v{item.requesting_doctor_key_version} ({item.requesting_doctor_key_status})
                          </span>
                        )}
                      </div>
                    )}
                    {item.shared_reports && item.shared_reports.length > 0 && (
                      <div className="pt-1 flex flex-wrap items-center gap-1 text-[11px] text-slate-700">
                        <FileText className="w-3.5 h-3.5 text-slate-500" />
                        <span>Reports: {item.shared_reports.map((r) => r.report_number).join(", ")}</span>
                      </div>
                    )}
                  </div>
                </div>
                <div className="flex items-center gap-2 shrink-0">
                  <button
                    type="button"
                    disabled={actionBusyId === item.id}
                    onClick={() =>
                      setConfirmAction({
                        item,
                        action: "approve",
                        label: `Approve access for ${item.requesting_doctor_name ? `Dr. ${item.requesting_doctor_name}` : item.requesting_lab_name || "requestor"} (${item.scope}) and re-wrap ${item.shared_reports?.length || 0} report key(s)?`,
                      })
                    }
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold rounded-lg min-h-[40px]"
                  >
                    <CheckCircle2 className="w-4 h-4" /> Approve
                  </button>
                  <button
                    type="button"
                    disabled={actionBusyId === item.id}
                    onClick={() =>
                      setConfirmAction({
                        item,
                        action: "reject",
                        label: `Reject this access request from ${item.requesting_doctor_name || item.requesting_lab_name || "requestor"}?`,
                      })
                    }
                    className="inline-flex items-center gap-1.5 px-4 py-2 bg-white border border-rose-200 text-rose-700 hover:bg-rose-50 text-xs font-semibold rounded-lg min-h-[40px]"
                  >
                    <XCircle className="w-4 h-4" /> Reject
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* 2. Active Access Grants */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100">
          <h2 className="font-bold text-slate-900">Active Doctor &amp; Lab Access ({active.length})</h2>
        </div>
        {active.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No active third-party access grants.</div>
        ) : (
          <div className="divide-y divide-slate-100">
            {active.map((item) => {
              const missingCapsules = (item.shared_reports || []).some((r) => !r.has_doctor_capsule);
              return (
                <div key={item.id} className="p-5 flex flex-col lg:flex-row lg:items-center justify-between gap-4">
                  <div className="space-y-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <span className="font-bold text-slate-900">
                        {item.requesting_doctor_name ? `Dr. ${item.requesting_doctor_name}` : item.requesting_lab_name}
                      </span>
                      {item.requesting_doctor_user_id && (
                        item.requesting_doctor_verified ? (
                          <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-emerald-50 text-emerald-700 border border-emerald-200">
                            Verified Doctor
                          </span>
                        ) : (
                          <span className="px-2 py-0.5 text-[10px] font-semibold rounded bg-amber-50 text-amber-800 border border-amber-200">
                            Unverified Identity
                          </span>
                        )
                      )}
                    </div>
                    <div className="text-xs text-slate-600">
                      Lab: {item.disclosing_lab_name} &bull; Scope: <span className="font-mono">{item.scope}</span> &bull; Expires: {new Date(item.expires_at).toLocaleString()}
                    </div>
                    {item.purpose && <div className="text-xs text-slate-500">Purpose: {item.purpose}</div>}
                    {item.requesting_doctor_key_fingerprint && (
                      <div className="text-[11px] font-mono text-slate-600">
                        Doctor Key: {item.requesting_doctor_key_fingerprint} (v{item.requesting_doctor_key_version})
                      </div>
                    )}
                    {item.shared_reports && item.shared_reports.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {item.shared_reports.map((r) => (
                          <span
                            key={r.report_id}
                            className={`px-2 py-0.5 rounded text-[10px] font-mono border ${
                              r.has_doctor_capsule
                                ? "bg-emerald-50 border-emerald-200 text-emerald-800"
                                : "bg-amber-50 border-amber-200 text-amber-800"
                            }`}
                          >
                            {r.report_number}: {r.has_doctor_capsule ? "Key Capsule Shared" : "Capsule Pending"}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                  <div className="flex flex-wrap items-center gap-2 shrink-0">
                    {missingCapsules && item.requesting_doctor_public_key_b64 && (
                      <button
                        type="button"
                        disabled={actionBusyId === item.id}
                        onClick={() =>
                          setConfirmAction({
                            item,
                            action: "share_keys",
                            label: `Encrypt and upload missing report key capsules for Dr. ${item.requesting_doctor_name}?`,
                          })
                        }
                        className="inline-flex items-center gap-1.5 px-3.5 py-2 bg-brand-600 hover:bg-brand-700 text-white text-xs font-semibold rounded-lg min-h-[40px]"
                      >
                        <KeyRound className="w-4 h-4" /> Share Key Capsules
                      </button>
                    )}
                    <button
                      type="button"
                      disabled={actionBusyId === item.id}
                      onClick={() =>
                        setConfirmAction({
                          item,
                          action: "revoke",
                          label: `Immediately revoke access for ${item.requesting_doctor_name || item.requesting_lab_name}? All shared key capsules will be invalidated and future report downloads will be blocked.`,
                        })
                      }
                      className="inline-flex items-center gap-1.5 px-4 py-2 bg-rose-600 hover:bg-rose-700 text-white text-xs font-semibold rounded-lg min-h-[40px]"
                    >
                      <Ban className="w-4 h-4" /> Revoke Access
                    </button>
                  </div>
                </div>
              );
            })}
          </div>
        )}
      </div>

      {/* 3. Consent History & Audit Trail */}
      <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
        <div className="px-6 py-4 border-b border-slate-100 flex items-center gap-2">
          <History className="w-4 h-4 text-slate-500" />
          <h2 className="font-bold text-slate-900">Consent History &amp; Access Audit ({past.length + history.length})</h2>
        </div>
        {past.length === 0 && history.length === 0 ? (
          <div className="p-8 text-center text-sm text-slate-500">No historical consent or access records yet.</div>
        ) : (
          <div className="divide-y divide-slate-100 text-xs">
            {past.map((item) => (
              <div key={item.id} className="px-6 py-3 flex flex-wrap items-center justify-between gap-2">
                <div>
                  <span className="font-semibold text-slate-800">
                    {item.requesting_doctor_name ? `Dr. ${item.requesting_doctor_name}` : item.requesting_lab_name}
                  </span>{" "}
                  &bull; {item.disclosing_lab_name} ({item.scope})
                </div>
                <span className="px-2 py-0.5 rounded font-semibold bg-slate-100 text-slate-700">{item.status}</span>
              </div>
            ))}
            {history.map((ev) => (
              <div key={ev.id} className="px-6 py-3 flex flex-wrap items-center justify-between gap-2 bg-slate-50/60">
                <span className="font-mono font-semibold text-slate-700">{ev.event_type}</span>
                <span className="text-slate-500">{new Date(ev.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
