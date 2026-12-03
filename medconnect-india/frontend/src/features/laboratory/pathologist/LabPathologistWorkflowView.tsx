"use client";

import React, { useState } from "react";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { laboratoryService } from "../services/laboratory.service";
import { LabModuleHeader } from "../shared/LabModuleHeader";
import { FileCheck, FileSignature } from "lucide-react";

export function LabPathologistWorkflowView({
  mode,
}: {
  mode: "RESULT_REVIEW" | "DIGITAL_SIGNATURE";
}) {
  const { activeLab, labId } = useLaboratoryData();
  const [resultId, setResultId] = useState("");
  const [notes, setNotes] = useState("");
  const [orderId, setOrderId] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  async function handleVerify(e: React.FormEvent) {
    e.preventDefault();
    if (!labId || !resultId.trim()) return;
    setBusy(true);
    setMsg(null);
    try {
      await laboratoryService.verifyResult(labId, {
        result_id: resultId.trim(),
        notes: notes.trim() || undefined,
      });
      setMsg({ type: "success", text: "Result verified by Pathologist via backend authorization." });
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Verification failed." });
    } finally {
      setBusy(false);
    }
  }

  async function handleSign(e: React.FormEvent) {
    e.preventDefault();
    if (!labId || !orderId.trim()) return;
    setBusy(true);
    setMsg(null);
    try {
      await laboratoryService.signReport(labId, { order_id: orderId.trim() });
      setMsg({ type: "success", text: "Report digitally signed with Pathologist Ed25519 key and encrypted." });
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Digital signing failed." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle="Pathologist"
        baseHref="/dashboard/pathologist"
        title={mode === "RESULT_REVIEW" ? "Clinical Result Review & Verification" : "Ed25519 Digital Report Signing"}
        subtitle={
          mode === "RESULT_REVIEW"
            ? "Verify technician-entered analytical results and record clinical review notes."
            : "Sign verified diagnostic reports using your authoritative Ed25519 Pathologist key."
        }
        currentPage={mode === "RESULT_REVIEW" ? "Result Review" : "Digital Signature"}
        labName={activeLab?.laboratory_name}
      />

      {msg && (
        <div
          className={`p-4 rounded-xl text-xs border ${
            msg.type === "success"
              ? "bg-emerald-50 border-emerald-200 text-emerald-900"
              : "bg-rose-50 border-rose-200 text-rose-900"
          }`}
        >
          {msg.text}
        </div>
      )}

      {mode === "RESULT_REVIEW" ? (
        <form onSubmit={handleVerify} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4 max-w-xl">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <FileCheck className="w-4 h-4 text-[#087E8B]" />
            Verify Result by Result ID
          </div>
          <input
            type="text"
            required
            value={resultId}
            onChange={(e) => setResultId(e.target.value)}
            placeholder="Result UUID"
            className="w-full px-3 py-2.5 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <textarea
            rows={2}
            value={notes}
            onChange={(e) => setNotes(e.target.value)}
            placeholder="Clinical review notes (optional)"
            className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <button
            type="submit"
            disabled={busy}
            className="px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
          >
            {busy ? "Verifying..." : "Verify Clinical Result"}
          </button>
        </form>
      ) : (
        <form onSubmit={handleSign} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4 max-w-xl">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <FileSignature className="w-4 h-4 text-[#087E8B]" />
            Sign &amp; Release Encrypted Report
          </div>
          <input
            type="text"
            required
            value={orderId}
            onChange={(e) => setOrderId(e.target.value)}
            placeholder="Diagnostic Order UUID"
            className="w-full px-3 py-2.5 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <button
            type="submit"
            disabled={busy}
            className="px-5 py-2.5 rounded-xl bg-[#123D50] hover:bg-[#0D2F3F] disabled:opacity-50 text-white text-xs font-semibold"
          >
            {busy ? "Signing..." : "Digitally Sign Report (Ed25519)"}
          </button>
        </form>
      )}
    </div>
  );
}
