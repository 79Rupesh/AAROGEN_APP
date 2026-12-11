import React, { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Send, ShieldAlert } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { DoctorAuthorizedPatient, LaboratorySummary } from "@/lib/api/types";

const HEALTH_ID_PATTERN = /^(\d{14}|MC-[A-Z0-9-]{4,})$/;

export function DoctorPatientsPage() {
  const [authorized, setAuthorized] = useState<DoctorAuthorizedPatient[]>([]);
  const [labs, setLabs] = useState<LaboratorySummary[]>([]);
  const [filterText, setFilterText] = useState("");
  const [loading, setLoading] = useState(true);
  const [loadErr, setLoadErr] = useState<string | null>(null);

  const [healthId, setHealthId] = useState("");
  const [labId, setLabId] = useState("");
  const [scope, setScope] = useState<"FULL_HISTORY" | "SINGLE_ORDER">("FULL_HISTORY");
  const [purpose, setPurpose] = useState("");
  const [durationHours, setDurationHours] = useState(72);
  const [submitting, setSubmitting] = useState(false);
  const [submitErr, setSubmitErr] = useState<string | null>(null);
  const [createdNotice, setCreatedNotice] = useState<{
    id: string;
    status: string;
    disclosing_lab_name: string;
  } | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setLoadErr(null);
    try {
      const [patList, labList] = await Promise.all([
        apiFetch<DoctorAuthorizedPatient[]>(endpoints.doctors.patients),
        apiFetch<LaboratorySummary[]>(endpoints.doctors.laboratories),
      ]);
      setAuthorized(patList ?? []);
      setLabs(labList ?? []);
    } catch (err) {
      setLoadErr(err instanceof Error ? err.message : "Failed to load authorized patients.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  const handleRequestAccess = async (e: React.FormEvent) => {
    e.preventDefault();
    if (submitting) return;
    setSubmitErr(null);
    setCreatedNotice(null);

    const normalizedPid = healthId.trim().toUpperCase();
    if (!normalizedPid) {
      setSubmitErr("Enter the patient's 14-digit Permanent Health ID.");
      return;
    }
    if (!HEALTH_ID_PATTERN.test(normalizedPid)) {
      setSubmitErr("Health ID must be a 14-digit numeric ID (or valid legacy MC- card ID).");
      return;
    }
    if (!labId) {
      setSubmitErr("Select the disclosing laboratory.");
      return;
    }
    if (purpose.trim().length < 5) {
      setSubmitErr("Clinical purpose must be at least 5 characters.");
      return;
    }
    if (durationHours < 1 || durationHours > 720) {
      setSubmitErr("Duration must be between 1 and 720 hours.");
      return;
    }

    setSubmitting(true);
    try {
      const res = await apiFetch<{
        id: string;
        status: string;
        disclosing_lab_name: string;
      }>(endpoints.doctors.consentRequests, {
        method: "POST",
        body: JSON.stringify({
          permanent_patient_id: normalizedPid,
          disclosing_laboratory_id: labId,
          scope,
          purpose: purpose.trim(),
          duration_hours: durationHours,
        }),
      });
      setCreatedNotice(res);
      setHealthId("");
      setPurpose("");
    } catch (err) {
      setSubmitErr(
        err instanceof Error
          ? err.message
          : "Unable to submit consent request for the specified patient and laboratory."
      );
    } finally {
      setSubmitting(false);
    }
  };

  const filteredAuthorized = authorized.filter((p) => {
    const q = filterText.trim().toLowerCase();
    if (!q) return true;
    return (
      p.full_name.toLowerCase().includes(q) ||
      p.permanent_patient_id.toLowerCase().includes(q)
    );
  });

  return (
    <div className="space-y-6">
      <Card
        title="Authorized Patients (Active Consent)"
        subtitle="Only patients with active, non-expired consent grants appear here"
      >
        {loading && <LoadingState message="Loading authorized patients..." />}
        {loadErr && <ErrorState message={loadErr} onRetry={loadData} />}
        {!loading && !loadErr && authorized.length === 0 && (
          <EmptyState
            title="No active patient consents"
            description="Request patient access below using their 14-digit Health ID."
          />
        )}
        {!loading && !loadErr && authorized.length > 0 && (
          <div className="space-y-3">
            <input
              type="search"
              aria-label="Filter authorized patients"
              value={filterText}
              onChange={(e) => setFilterText(e.target.value)}
              placeholder="Filter authorized patients by name or Health ID..."
              className="w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
            />
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead className="border-b border-aarogen-border text-aarogen-muted">
                  <tr>
                    <th className="py-2 pr-4">Patient</th>
                    <th className="py-2 pr-4">14-Digit Health ID</th>
                    <th className="py-2 pr-4">Disclosing Lab</th>
                    <th className="py-2 pr-4">Scope</th>
                    <th className="py-2 pr-4">Expires</th>
                    <th className="py-2 text-right">Records</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-aarogen-border">
                  {filteredAuthorized.map((p) => (
                    <tr key={p.consent_id}>
                      <td className="py-3 pr-4 font-semibold text-aarogen-navy">{p.full_name}</td>
                      <td className="py-3 pr-4 font-mono">{p.permanent_patient_id}</td>
                      <td className="py-3 pr-4">{p.disclosing_lab_name}</td>
                      <td className="py-3 pr-4">
                        <StatusBadge tone="info">
                          {p.scope}
                          {p.clinical_access ? " · Clinical Care" : ""}
                        </StatusBadge>
                      </td>
                      <td className="py-3 pr-4">{new Date(p.expires_at).toLocaleDateString()}</td>
                      <td className="py-3 text-right">
                        <Link
                          to={`/doctor/records?consentId=${encodeURIComponent(p.consent_id)}`}
                          className="font-semibold text-aarogen-blue hover:underline"
                        >
                          Open Workspace
                        </Link>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        )}
      </Card>

      <Card
        title="Request Patient Access by 14-Digit Health ID"
        subtitle="Submits a PENDING consent request directly via /doctors/consent-requests without exposing unconsented records"
      >
        <div className="mb-4 flex items-start gap-2 rounded-lg border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
          <ShieldAlert className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            A 14-digit Health ID is not an authentication credential and never grants access to
            medical records on its own. Patient identity and records remain protected until the
            patient explicitly approves your request.
          </span>
        </div>

        {submitErr && <ErrorState message={submitErr} />}
        {createdNotice && (
          <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
            Consent request submitted ({createdNotice.status}) for {createdNotice.disclosing_lab_name}.
            Track approval under{" "}
            <Link to="/doctor/consent" className="font-semibold underline">
              Access &amp; Consent
            </Link>
            .
          </div>
        )}

        <form onSubmit={handleRequestAccess} className="grid gap-4 sm:grid-cols-2">
          <div>
            <label htmlFor="patient-health-id" className="block text-xs font-semibold text-aarogen-navy">
              14-Digit Permanent Health ID
            </label>
            <input
              id="patient-health-id"
              type="text"
              value={healthId}
              onChange={(e) => setHealthId(e.target.value)}
              placeholder="Enter 14-digit Health ID"
              className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm font-mono"
            />
          </div>

          <div>
            <label htmlFor="patient-disclosing-lab" className="block text-xs font-semibold text-aarogen-navy">
              Disclosing Laboratory
            </label>
            <select
              id="patient-disclosing-lab"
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
            <label htmlFor="patient-consent-scope" className="block text-xs font-semibold text-aarogen-navy">
              Consent Scope
            </label>
            <select
              id="patient-consent-scope"
              value={scope}
              onChange={(e) => setScope(e.target.value as "FULL_HISTORY" | "SINGLE_ORDER")}
              className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
            >
              <option value="FULL_HISTORY">FULL_HISTORY (Longitudinal &amp; Clinical Care)</option>
              <option value="SINGLE_ORDER">SINGLE_ORDER (Diagnostic Order Only)</option>
            </select>
          </div>

          <div>
            <label htmlFor="patient-consent-duration" className="block text-xs font-semibold text-aarogen-navy">
              Duration (1–720 Hours)
            </label>
            <input
              id="patient-consent-duration"
              type="number"
              min={1}
              max={720}
              value={durationHours}
              onChange={(e) => setDurationHours(Number(e.target.value) || 72)}
              className="mt-1 w-full rounded-lg border border-aarogen-border px-3 py-2 text-sm"
            />
          </div>

          <div className="sm:col-span-2">
            <label htmlFor="patient-consent-purpose" className="block text-xs font-semibold text-aarogen-navy">
              Clinical Purpose (min 5 characters)
            </label>
            <input
              id="patient-consent-purpose"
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
              <span>Request Patient Consent</span>
            </Button>
          </div>
        </form>
      </Card>
    </div>
  );
}
