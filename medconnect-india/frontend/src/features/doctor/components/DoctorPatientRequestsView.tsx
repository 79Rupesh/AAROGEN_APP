"use client";

import React, { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "next/navigation";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { doctorService } from "../services/doctor.service";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";
import { Send } from "lucide-react";

export function DoctorPatientRequestsView() {
  const searchParams = useSearchParams();
  const { overview, labs, requests, isLoading, error, refresh } = useDoctorPortalData({ overview: true, labs: true, requests: true });
  const [patientIdInput, setPatientIdInput] = useState("");
  const [labIdInput, setLabIdInput] = useState("");
  const [scopeInput, setScopeInput] = useState<"FULL_HISTORY" | "SINGLE_ORDER">("FULL_HISTORY");
  const [orderId, setOrderId] = useState("");
  const [purposeInput, setPurposeInput] = useState("");
  const [durationInput, setDurationInput] = useState(72);
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [submitting, setSubmitting] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    const pid = searchParams.get("pid");
    if (pid) setPatientIdInput(pid);
  }, [searchParams]);

  useEffect(() => {
    if (labs.length > 0 && !labIdInput) {
      setLabIdInput(labs[0].id);
    }
  }, [labs, labIdInput]);

  const filteredRequests = useMemo(() => {
    if (statusFilter === "ALL") return requests;
    return requests.filter((r) => r.status === statusFilter);
  }, [requests, statusFilter]);

  async function handleCreateRequest(e: React.FormEvent) {
    e.preventDefault();
    setFeedback(null);
    if (!overview?.is_doctor) {
      setFeedback({ type: "error", text: "Enroll your doctor profile before requesting patient access." });
      return;
    }
    setSubmitting(true);
    try {
      await doctorService.createConsentRequest({
        permanent_patient_id: patientIdInput.trim().toUpperCase(),
        disclosing_laboratory_id: labIdInput,
        scope: scopeInput,
        order_id: scopeInput === "SINGLE_ORDER" ? orderId.trim() : undefined,
        purpose: purposeInput.trim(),
        duration_hours: durationInput,
      });
      setFeedback({
        type: "success",
        text: "Access request submitted as PENDING. Records remain locked until the patient explicitly approves.",
      });
      setPatientIdInput("");
      setOrderId("");
      setPurposeInput("");
      await refresh();
    } catch (err: unknown) {
      setFeedback({ type: "error", text: err instanceof Error ? err.message : "Failed to submit consent request." });
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Patient Access Requests"
        subtitle="Request time-bound consent from patients and track authorization status."
        currentPage="Access Requests"
      />

      {/* Create Access Request Form */}
      <form onSubmit={handleCreateRequest} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <h2 className="text-sm font-bold text-[#123D50]">Create New Patient Access Request</h2>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Patient Health ID</label>
            <input
              type="text"
              required
              minLength={10}
              value={patientIdInput}
              onChange={(e) => setPatientIdInput(e.target.value)}
              placeholder="14-digit Health ID or legacy card ID"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs text-[#172B36]"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Disclosing Laboratory</label>
            <select
              required
              value={labIdInput}
              onChange={(e) => setLabIdInput(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
            >
              {labs.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.name} ({l.code})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Requested Scope</label>
            <select
              value={scopeInput}
              onChange={(e) => setScopeInput(e.target.value as "FULL_HISTORY" | "SINGLE_ORDER")}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
            >
              <option value="FULL_HISTORY">FULL_HISTORY</option>
              <option value="SINGLE_ORDER">SINGLE_ORDER</option>
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Duration (Hours)</label>
            <input
              type="number"
              min={1}
              max={720}
              value={durationInput}
              onChange={(e) => setDurationInput(Number(e.target.value))}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
            />
          </div>
          {scopeInput === "SINGLE_ORDER" && (
            <label className="block text-xs font-semibold">Diagnostic order ID
              <input required value={orderId} onChange={(e) => setOrderId(e.target.value)}
                placeholder="Order UUID provided by the patient or laboratory"
                className="mt-1 w-full rounded-xl border border-slate-300 p-2 text-sm" />
            </label>
          )}
          <div className="sm:col-span-2 lg:col-span-4">
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Clinical Purpose</label>
            <input
              type="text"
              required
              minLength={5}
              value={purposeInput}
              onChange={(e) => setPurposeInput(e.target.value)}
              placeholder="e.g. Reviewing CBC & lipid profile for clinical follow-up"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
            />
          </div>
        </div>

        {feedback && (
          <div
            className={`p-3 rounded-xl text-xs border ${
              feedback.type === "success"
                ? "bg-emerald-50 border-emerald-200 text-emerald-900"
                : "bg-rose-50 border-rose-200 text-rose-900"
            }`}
          >
            {feedback.text}
          </div>
        )}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={submitting}
            className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
          >
            <Send className="w-3.5 h-3.5" />
            {submitting ? "Sending..." : "Submit Access Request"}
          </button>
        </div>
      </form>

      {/* Sent Requests List */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-3">
          <h2 className="text-sm font-bold text-[#123D50]">Sent Access Requests</h2>
          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-1.5 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
          >
            <option value="ALL">All Statuses</option>
            <option value="PENDING">PENDING</option>
            <option value="ACTIVE">ACTIVE</option>
            <option value="REJECTED">REJECTED</option>
            <option value="REVOKED">REVOKED</option>
            <option value="EXPIRED">EXPIRED</option>
          </select>
        </div>

        {isLoading ? (
          <LoadingSkeleton rows={4} />
        ) : error ? (
          <ErrorState title="Unable to load consent requests" message={error} onRetry={refresh} />
        ) : filteredRequests.length === 0 ? (
          <EmptyState
            title="No Access Requests Found"
            description="Submit a patient Health ID above to request consent-governed access to diagnostic reports."
          />
        ) : (
          <div className="space-y-3">
            {filteredRequests.map((req) => (
              <div key={req.id} className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex items-center gap-2 flex-wrap">
                    <span className="text-sm font-bold text-[#123D50]">{req.patient_name}</span>
                    <code className="text-[11px] font-mono text-[#647782]">{req.permanent_patient_id}</code>
                  </div>
                  <div className="text-xs text-[#647782]">
                    {req.disclosing_lab_name} &bull; Scope: {req.scope} &bull; Created {new Date(req.created_at).toLocaleDateString("en-IN")}
                  </div>
                  {req.purpose && <div className="text-xs text-[#172B36]">Purpose: {req.purpose}</div>}
                </div>
                <div className="flex items-center gap-2">
                  <StatusBadge
                    label={req.status}
                    tone={req.status === "ACTIVE" ? "success" : req.status === "PENDING" ? "warning" : "neutral"}
                  />
                </div>
              </div>
            ))}
          </div>
        )}
      </section>
    </div>
  );
}
