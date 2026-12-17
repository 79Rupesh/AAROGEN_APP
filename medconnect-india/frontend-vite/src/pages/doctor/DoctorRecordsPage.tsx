import { recalled } from "@/lib/reportLifecycle";
import { VersionNotice } from "@/components/VersionNotice";
import { useCallback, useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Lock } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { Button } from "@/components/ui/Button";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type {
  DoctorAuthorizedPatient,
  DoctorClinicalEntryItem,
  DoctorReportSummary,
} from "@/lib/api/types";
import { DoctorEncryptedReportModal } from "./DoctorEncryptedReportModal";

export function DoctorRecordsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [patients, setPatients] = useState<DoctorAuthorizedPatient[]>([]);
  const [reports, setReports] = useState<DoctorReportSummary[]>([]);
  const [entries, setEntries] = useState<DoctorClinicalEntryItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeReport, setActiveReport] = useState<DoctorReportSummary | null>(null);

  const selectedConsentId = searchParams.get("consentId") || "";

  const loadWorkspace = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [patRes, repRes, entRes] = await Promise.allSettled([
        apiFetch<DoctorAuthorizedPatient[]>(endpoints.doctors.patients),
        apiFetch<DoctorReportSummary[]>(endpoints.doctors.reports),
        apiFetch<DoctorClinicalEntryItem[]>(endpoints.doctors.clinicalEntries),
      ]);
      if (patRes.status === "rejected") throw patRes.reason;
      const patList = patRes.value ?? [];
      setPatients(patList);
      setReports(repRes.status === "fulfilled" ? (repRes.value ?? []) : []);
      setEntries(entRes.status === "fulfilled" ? (entRes.value ?? []) : []);
      if (!selectedConsentId && patList.length > 0) {
        setSearchParams({ consentId: patList[0].consent_id }, { replace: true });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load patient records workspace.");
    } finally {
      setLoading(false);
    }
  }, [selectedConsentId, setSearchParams]);

  useEffect(() => {
    void loadWorkspace();
  }, [loadWorkspace]);

  if (loading) return <LoadingState message="Loading authorized patient records..." />;
  if (error) return <ErrorState message={error} onRetry={loadWorkspace} />;

  const activePatient = patients.find((p) => p.consent_id === selectedConsentId) ?? null;
  const patientReports = activePatient
    ? reports.filter((r) => r.consent_id === activePatient.consent_id)
    : [];
  const patientEntries = activePatient
    ? entries.filter((e) => e.patient === activePatient.full_name)
    : [];

  return (
    <div className="space-y-6">
      <Card
        title="Authorized Patient Record Workspace"
        subtitle="Displays only clinical data and signed lab reports covered by active, non-expired consent"
      >
        {patients.length === 0 ? (
          <EmptyState
            title="No authorized patients"
            description="Only patients with ACTIVE non-expired consent can be opened here."
          />
        ) : (
          <div className="space-y-4">
            <div>
              <label htmlFor="workspace-patient" className="block text-xs font-semibold text-aarogen-navy">
                Select Authorized Patient
              </label>
              <select
                id="workspace-patient"
                value={selectedConsentId}
                onChange={(e) => setSearchParams({ consentId: e.target.value })}
                className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
              >
                {patients.map((p) => (
                  <option key={p.consent_id} value={p.consent_id}>
                    {p.full_name} · {p.permanent_patient_id} ({p.disclosing_lab_name})
                  </option>
                ))}
              </select>
            </div>

            {activePatient && (
              <dl className="grid gap-3 rounded-xl border border-aarogen-border bg-aarogen-surface-muted p-4 text-xs sm:grid-cols-4">
                <div>
                  <dt className="text-aarogen-muted">Patient Name</dt>
                  <dd className="font-semibold text-aarogen-navy">{activePatient.full_name}</dd>
                </div>
                <div>
                  <dt className="text-aarogen-muted">Permanent Health ID</dt>
                  <dd className="font-mono font-semibold text-aarogen-blue">
                    {activePatient.permanent_patient_id}
                  </dd>
                </div>
                <div>
                  <dt className="text-aarogen-muted">Scope</dt>
                  <dd>{activePatient.scope}</dd>
                </div>
                <div>
                  <dt className="text-aarogen-muted">Consent Expires</dt>
                  <dd>{new Date(activePatient.expires_at).toLocaleString()}</dd>
                </div>
              </dl>
            )}
          </div>
        )}
      </Card>

      {activePatient && (
        <>
          <div className="rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-xs text-sky-900">
            PHR-001 longitudinal timeline &amp; VAULT-002 patient-uploaded historical documents remain
            sandboxed (`/phr/*` unmounted in production router); mounted lab reports and clinical
            entries are displayed below.
          </div>

          <Card title="Authorized Diagnostic Lab Reports">
            {patientReports.length === 0 ? (
              <EmptyState
                title="No signed lab reports under this consent"
                description="Final signed reports from the disclosing laboratory will appear here."
              />
            ) : (
              <ul className="divide-y divide-aarogen-border text-xs">
                {patientReports.map((rep) => (
                  <li key={rep.report_id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                    <div>
                      <p className="font-semibold text-aarogen-navy">
                        {rep.report_number} · Order #{rep.order_number || rep.order_id.slice(0, 8)}
                      </p>
                      <p className="text-aarogen-muted">
                        {rep.laboratory_name} · Signed {new Date(rep.signed_at).toLocaleString()}
                      </p>
                    </div>
                    <VersionNotice item={rep}/>
                    <Button disabled={recalled(rep)} size="sm" variant="outline" onClick={() => setActiveReport(rep)}>
                      <Lock className="h-3.5 w-3.5" aria-hidden="true" />
                      <span>Decrypt &amp; View</span>
                    </Button>
                  </li>
                ))}
              </ul>
            )}
          </Card>

          <Card title="Clinical History (Consultations, Notes, Diagnoses &amp; Prescriptions)">
            {patientEntries.length === 0 ? (
              <EmptyState
                title="No recorded clinical entries"
                description="Append-only consultations, diagnoses, notes, and prescriptions for this patient appear here."
              />
            ) : (
              <ul className="divide-y divide-aarogen-border text-xs">
                {patientEntries.map((entry) => (
                  <li key={entry.id} className="space-y-1 py-3">
                    <div className="flex items-center justify-between gap-2">
                      <StatusBadge tone="info">{entry.details.kind}</StatusBadge>
                      <span className="text-aarogen-muted">
                        {new Date(entry.created_at).toLocaleString()}
                      </span>
                    </div>
                    {entry.details.complaint && (
                      <p><strong>Complaint:</strong> {entry.details.complaint}</p>
                    )}
                    {entry.details.findings && (
                      <p><strong>Findings:</strong> {entry.details.findings}</p>
                    )}
                    {entry.details.assessment && (
                      <p><strong>Assessment:</strong> {entry.details.assessment}</p>
                    )}
                    {entry.details.diagnosis && (
                      <p>
                        <strong>Diagnosis:</strong> {entry.details.diagnosis}
                        {entry.details.code ? ` (${entry.details.code})` : ""}
                      </p>
                    )}
                    {entry.details.medicines && entry.details.medicines.length > 0 && (
                      <p>
                        <strong>Medicines:</strong>{" "}
                        {entry.details.medicines.map((m) => `${m.name} (${m.dosage}, ${m.frequency})`).join("; ")}
                      </p>
                    )}
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </>
      )}

      {activeReport && (
        <DoctorEncryptedReportModal
          report={activeReport}
          onClose={() => setActiveReport(null)}
        />
      )}
    </div>
  );
}
