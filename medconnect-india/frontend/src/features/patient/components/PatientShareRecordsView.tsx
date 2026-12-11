"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import { patientService } from "../services/patient.service";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { EmptyState, LoadingSkeleton, StatusBadge, UnavailableBanner } from "@/components/ui";
import { CheckCircle2, FileSignature, ShieldCheck } from "lucide-react";
import type { LaboratorySummary } from "../types/patient.types";

export function PatientShareRecordsView() {
  const { user, reports, consents, isLoading, refresh } = usePatientPortalData({ reports: true, consents: true });
  const [labs, setLabs] = useState<LaboratorySummary[]>([]);
  const [labsLoading, setLabsLoading] = useState(true);
  const [selectedLabId, setSelectedLabId] = useState("");
  const [scope, setScope] = useState<"SINGLE_ORDER" | "FULL_HISTORY">("SINGLE_ORDER");
  const [selectedOrderId, setSelectedOrderId] = useState("");
  const [durationHours, setDurationHours] = useState<number>(48);
  const [confirmed, setConfirmed] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [resultMsg, setResultMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    patientService
      .getLaboratories()
      .then((data) => setLabs(data.filter((l) => l.is_active)))
      .catch(() => setLabs([]))
      .finally(() => setLabsLoading(false));
  }, []);

  const pendingDoctorRequests = consents.filter((c) => c.status === "PENDING");
  const selectedLab = labs.find((l) => l.id === selectedLabId);
  const selectedReport = reports.find((r) => r.order_id === selectedOrderId);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setResultMsg(null);

    if (!user?.global_patient_id) {
      setResultMsg({ type: "error", text: "A verified Global Patient ID is required to create a consent grant." });
      return;
    }
    if (!selectedLabId) {
      setResultMsg({ type: "error", text: "Please select a verified receiving laboratory." });
      return;
    }
    if (scope === "SINGLE_ORDER" && !selectedOrderId) {
      setResultMsg({ type: "error", text: "Please select a specific diagnostic report/order to share." });
      return;
    }
    if (!confirmed) {
      setResultMsg({ type: "error", text: "Please check the explicit confirmation box before submitting." });
      return;
    }

    setSubmitting(true);
    try {
      await patientService.createConsent({
        global_patient_id: user.global_patient_id,
        requesting_tenant_id: selectedLabId,
        scope,
        order_id: scope === "SINGLE_ORDER" ? selectedOrderId : undefined,
        duration_hours: durationHours,
      });
      setResultMsg({
        type: "success",
        text: "Consent grant created successfully via AAROGEN backend. You can review or revoke it anytime in Consent Management.",
      });
      setConfirmed(false);
      await refresh();
    } catch (err: unknown) {
      setResultMsg({
        type: "error",
        text: err instanceof Error ? err.message : "Failed to create consent grant.",
      });
    } finally {
      setSubmitting(false);
    }
  }

  if (isLoading || labsLoading) return <LoadingSkeleton rows={5} />;

  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="Share Medical Records"
        subtitle="Authorize time-bound, least-privilege access to selected medical records."
        currentPage="Share Records"
        actions={
          <Link
            href="/patient/consent"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-slate-200 hover:bg-[#F3F8FA] text-xs font-semibold text-[#123D50]"
          >
            Consent Management
          </Link>
        }
      />

      {/* Pending Doctor Requests Shortcut */}
      {pendingDoctorRequests.length > 0 && (
        <section className="bg-amber-50/80 border border-amber-200 rounded-2xl p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
          <div>
            <div className="text-sm font-bold text-amber-950">
              {pendingDoctorRequests.length} Doctor Access Request(s) Pending
            </div>
            <p className="text-xs text-amber-900 mt-0.5">
              Verified doctors have requested access to your encrypted reports. Approve and re-wrap X25519 keys securely in Consent Management.
            </p>
          </div>
          <Link
            href="/patient/consent"
            className="px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold shrink-0 text-center"
          >
            Review Doctor Requests
          </Link>
        </section>
      )}

      <UnavailableBanner
        title="Direct Patient-Initiated Doctor Directory Search Pending Backend API"
        detail="Currently, doctors initiate access requests via the Doctor Portal (which you approve in Consent Management with X25519 key re-wrapping). Below, you can directly authorize cross-laboratory sharing via the live consent API."
        requirement="GET /api/v1/doctors/directory & POST /api/v1/consent/doctor-share"
      />

      {reports.length === 0 ? (
        <EmptyState
          title="No Published Reports Available to Share"
          description="Once a laboratory publishes a diagnostic report to your Health ID, you can selectively share it here."
        />
      ) : (
        <form onSubmit={handleSubmit} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-6">
          {/* Step 1: Select Verified Receiving Laboratory */}
          <div className="space-y-2">
            <label className="block text-xs font-bold uppercase tracking-wider text-[#123D50]">
              Step 1: Select Verified Receiving Laboratory
            </label>
            <select
              value={selectedLabId}
              onChange={(e) => setSelectedLabId(e.target.value)}
              className="w-full px-3 py-2.5 rounded-xl border border-slate-300 text-sm text-[#172B36] bg-white"
            >
              <option value="">Choose a verified AAROGEN laboratory...</option>
              {labs.map((lab) => (
                <option key={lab.id} value={lab.id}>
                  {lab.name} ({lab.code}) {lab.city ? `- ${lab.city}` : ""}
                </option>
              ))}
            </select>
          </div>

          {/* Step 2: Select Records */}
          <div className="space-y-3">
            <div className="text-xs font-bold uppercase tracking-wider text-[#123D50]">
              Step 2: Select Records Scope (Least Privilege)
            </div>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <label className="p-3.5 rounded-xl border border-slate-200 bg-[#F3F8FA] flex items-start gap-2.5 cursor-pointer">
                <input
                  type="radio"
                  name="scope"
                  checked={scope === "SINGLE_ORDER"}
                  onChange={() => setScope("SINGLE_ORDER")}
                  className="mt-1"
                />
                <div>
                  <div className="text-xs font-bold text-[#123D50]">Single Diagnostic Report (Recommended)</div>
                  <div className="text-[11px] text-[#647782]">Share only one selected report order.</div>
                </div>
              </label>
              <label className="p-3.5 rounded-xl border border-slate-200 bg-[#F3F8FA] flex items-start gap-2.5 cursor-pointer">
                <input
                  type="radio"
                  name="scope"
                  checked={scope === "FULL_HISTORY"}
                  onChange={() => setScope("FULL_HISTORY")}
                  className="mt-1"
                />
                <div>
                  <div className="text-xs font-bold text-[#123D50]">All Available Lab Records</div>
                  <div className="text-[11px] text-[#647782]">Authorize access to all published reports for the chosen duration.</div>
                </div>
              </label>
            </div>

            {scope === "SINGLE_ORDER" && (
              <select
                value={selectedOrderId}
                onChange={(e) => setSelectedOrderId(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-300 text-sm text-[#172B36] bg-white"
              >
                <option value="">Select specific report to share...</option>
                {reports.map((rep) => (
                  <option key={rep.report_id} value={rep.order_id || ""}>
                    {rep.report_number} — {rep.test_title} ({rep.laboratory_name})
                  </option>
                ))}
              </select>
            )}
          </div>

          {/* Step 3: Access Duration */}
          <div className="space-y-2">
            <label className="block text-xs font-bold uppercase tracking-wider text-[#123D50]">
              Step 3: Select Access Duration
            </label>
            <select
              value={durationHours}
              onChange={(e) => setDurationHours(Number(e.target.value))}
              className="w-full sm:w-64 px-3 py-2.5 rounded-xl border border-slate-300 text-sm text-[#172B36] bg-white"
            >
              <option value={24}>24 Hours</option>
              <option value={48}>48 Hours (Default)</option>
              <option value={168}>7 Days</option>
              <option value={720}>30 Days (Maximum)</option>
            </select>
          </div>

          {/* Step 4: Review & Confirm */}
          <div className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 space-y-2 text-xs">
            <div className="font-bold text-[#123D50] flex items-center gap-1.5">
              <ShieldCheck className="w-4 h-4 text-[#087E8B]" />
              Step 4: Authorization Summary
            </div>
            <div>Recipient: <strong>{selectedLab ? selectedLab.name : "Not selected"}</strong></div>
            <div>
              Scope: <StatusBadge label={scope} tone="info" />{" "}
              {scope === "SINGLE_ORDER" && selectedReport ? `(${selectedReport.report_number})` : ""}
            </div>
            <div>Duration: <strong>{durationHours} hours</strong> (revocable anytime)</div>
          </div>

          <label className="flex items-start gap-2.5 text-xs text-[#172B36] cursor-pointer">
            <input
              type="checkbox"
              checked={confirmed}
              onChange={(e) => setConfirmed(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              I explicitly confirm that I want to grant time-bound, revocable access to the selected medical records above.
            </span>
          </label>

          {resultMsg && (
            <div
              className={`p-3.5 rounded-xl text-xs border flex items-start gap-2 ${
                resultMsg.type === "success"
                  ? "bg-emerald-50 border-emerald-200 text-emerald-900"
                  : "bg-rose-50 border-rose-200 text-rose-900"
              }`}
            >
              <CheckCircle2 className="w-4 h-4 shrink-0 mt-0.5" />
              <span>{resultMsg.text}</span>
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
          >
            <FileSignature className="w-4 h-4" />
            {submitting ? "Submitting Consent..." : "Create Authorization Grant"}
          </button>
        </form>
      )}
    </div>
  );
}
