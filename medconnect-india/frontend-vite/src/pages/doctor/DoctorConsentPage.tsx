import React, { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Send } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { DoctorConsentRequestItem, LaboratorySummary } from "@/lib/api/types";

function statusTone(status: string): "success" | "warning" | "danger" | "neutral" {
  switch (status.toUpperCase()) {
    case "ACTIVE":
      return "success";
    case "PENDING":
      return "warning";
    case "REJECTED":
    case "REVOKED":
    case "EXPIRED":
      return "danger";
    default:
      return "neutral";
  }
}

export function DoctorConsentPage() {
  const [searchParams] = useSearchParams();
  const [requests, setRequests] = useState<DoctorConsentRequestItem[]>([]);
  const [labs, setLabs] = useState<LaboratorySummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [patientId, setPatientId] = useState(searchParams.get("pid") || "");
  const [labId, setLabId] = useState("");
  const [scope, setScope] = useState<"FULL_HISTORY" | "SINGLE_ORDER">("FULL_HISTORY");
  const [purpose, setPurpose] = useState("");
  const [durationHours, setDurationHours] = useState(72);
  const [submitting, setSubmitting] = useState(false);
  const [submitMsg, setSubmitMsg] = useState<string | null>(null);
  const [submitErr, setSubmitErr] = useState<string | null>(null);

  const loadAll = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [reqList, labList] = await Promise.all([
        apiFetch<DoctorConsentRequestItem[]>(endpoints.doctors.consentRequests),
        apiFetch<LaboratorySummary[]>(endpoints.doctors.laboratories),
      ]);
      setRequests(reqList ?? []);
      setLabs(labList ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load consent workflow.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadAll();
  }, [loadAll]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setSubmitMsg(null);
    setSubmitErr(null);

    if (!patientId.trim() || !labId || !purpose.trim()) {
      setSubmitErr("Permanent Health ID, disclosing laboratory, and clinical purpose are required.");
      return;
    }

    setSubmitting(true);
    try {
      await apiFetch(endpoints.doctors.consentRequests, {
        method: "POST",
        body: JSON.stringify({
          permanent_patient_id: patientId.trim().toUpperCase(),
          disclosing_laboratory_id: labId,
          scope,
          purpose: purpose.trim(),
          duration_hours: durationHours,
        }),
      });
      setSubmitMsg("Consent request submitted (PENDING patient approval).");
      setPurpose("");
      await loadAll();
    } catch (err) {
      setSubmitErr(err instanceof Error ? err.message : "Failed to submit consent request.");
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) return <LoadingState message="Loading patient access & consent grants..." />;
  if (error) return <ErrorState message={error} onRetry={loadAll} />;

  return (
    <div className="space-y-6">
      <Card
        title="Request Patient Access"
        subtitle="Submit a PENDING consent request; only the patient can approve or grant access"
      >
        {submitErr && <ErrorState message={submitErr} />}
        {submitMsg && (
          <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
            {submitMsg}
          </div>
        )}

        <form onSubmit={handleSubmit} className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="consent-pid" className="block text-xs font-semibold text-aarogen-navy">
              Permanent 14-Digit Health ID
            </label>
            <input
              id="consent-pid"
              type="text"
              value={patientId}
              onChange={(e) => setPatientId(e.target.value)}
              placeholder="14-digit Health ID"
              className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm font-mono"
            />
          </div>

          <div>
            <label htmlFor="consent-lab" className="block text-xs font-semibold text-aarogen-navy">
              Disclosing Laboratory
            </label>
            <select
              id="consent-lab"
              value={labId}
              onChange={(e) => setLabId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
            >
              <option value="">Select laboratory...</option>
              {labs.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.name} ({l.code})
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="consent-scope" className="block text-xs font-semibold text-aarogen-navy">
              Consent Scope
            </label>
            <select
              id="consent-scope"
              value={scope}
              onChange={(e) => setScope(e.target.value as "FULL_HISTORY" | "SINGLE_ORDER")}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
            >
              <option value="FULL_HISTORY">FULL_HISTORY (Longitudinal &amp; Clinical Care)</option>
              <option value="SINGLE_ORDER">SINGLE_ORDER (Diagnostic Order Only)</option>
            </select>
          </div>

          <div>
            <label htmlFor="consent-duration" className="block text-xs font-semibold text-aarogen-navy">
              Requested Duration (Hours)
            </label>
            <input
              id="consent-duration"
              type="number"
              min={1}
              max={720}
              value={durationHours}
              onChange={(e) => setDurationHours(Number(e.target.value) || 72)}
              className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="consent-purpose" className="block text-xs font-semibold text-aarogen-navy">
              Clinical Purpose
            </label>
            <input
              id="consent-purpose"
              type="text"
              value={purpose}
              onChange={(e) => setPurpose(e.target.value)}
              placeholder="e.g., Outpatient consultation & longitudinal diagnostic review"
              className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <Button type="submit" isLoading={submitting}>
              <Send className="h-4 w-4" aria-hidden="true" />
              <span>Submit Consent Request</span>
            </Button>
          </div>
        </form>
      </Card>

      <Card
        title="Consent Requests &amp; Permissions"
        subtitle="Patient identity stays masked until the patient approves your request"
      >
        {requests.length === 0 ? (
          <EmptyState
            title="No consent requests submitted"
            description="Submitted patient access requests will appear here with real-time status."
          />
        ) : (
          <ul className="divide-y divide-aarogen-border text-xs">
            {requests.map((r) => (
              <li key={r.id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div>
                  <p className="font-semibold text-aarogen-navy">
                    {r.patient_name} · {r.permanent_patient_id}
                  </p>
                  <p className="text-aarogen-muted">
                    {r.disclosing_lab_name} · Scope: {r.scope} · Purpose: {r.purpose}
                  </p>
                  <p className="text-[11px] text-aarogen-muted">
                    Created {new Date(r.created_at).toLocaleString()} · Expires{" "}
                    {new Date(r.expires_at).toLocaleString()}
                  </p>
                </div>
                <StatusBadge tone={statusTone(r.status)}>{r.status}</StatusBadge>
              </li>
            ))}
          </ul>
        )}
      </Card>
    </div>
  );
}
