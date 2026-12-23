import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, CreditCard, FileText, ShieldCheck } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { LabReportCard } from "@/components/phr/LabReportCard";
import { getEffectiveConsentStatus } from "@/components/phr/ConsentControls";
import { ApiError, apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type {
  ClinicalEntry,
  ConsentAccessEvent,
  ConsentRecord,
  PatientCard,
  PatientReportSummary,
  PatientTestOrder,
} from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";

export function PatientDashboardPage() {
  const { user } = useAuth();
  const [card, setCard] = useState<PatientCard | null>(null);
  const [reports, setReports] = useState<PatientReportSummary[]>([]);
  const [consents, setConsents] = useState<ConsentRecord[]>([]);
  const [clinicalEntries, setClinicalEntries] = useState<ClinicalEntry[]>([]);
  const [orders, setOrders] = useState<PatientTestOrder[]>([]);
  const [accessEvents, setAccessEvents] = useState<ConsentAccessEvent[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [cardRes, reportsRes, consentsRes, historyRes, ordersRes, accessRes] =
        await Promise.allSettled([
          apiFetch<PatientCard>(endpoints.patients.card),
          apiFetch<PatientReportSummary[]>(endpoints.patients.reports),
          apiFetch<ConsentRecord[]>(endpoints.consent.me),
          apiFetch<ClinicalEntry[]>(endpoints.patients.medicalHistory),
          apiFetch<PatientTestOrder[]>(endpoints.patients.testOrders),
          apiFetch<ConsentAccessEvent[]>(endpoints.consent.history),
        ]);

      if (cardRes.status === "fulfilled") setCard(cardRes.value);
      if (reportsRes.status === "fulfilled") setReports(reportsRes.value ?? []);
      if (consentsRes.status === "fulfilled") setConsents(consentsRes.value ?? []);
      if (historyRes.status === "fulfilled") setClinicalEntries(historyRes.value ?? []);
      if (ordersRes.status === "fulfilled") setOrders(ordersRes.value ?? []);
      if (accessRes.status === "fulfilled") setAccessEvents(accessRes.value ?? []);

      if (
        cardRes.status === "rejected" &&
        reportsRes.status === "rejected" &&
        consentsRes.status === "rejected"
      ) {
        const err = cardRes.reason;
        setError({
          message: err instanceof Error ? err.message : "Failed to load patient dashboard.",
          status: err instanceof ApiError ? err.status : undefined,
        });
      }
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  if (loading) return <LoadingState message="Loading your Patient Dashboard..." />;
  if (error) {
    return <ErrorState message={error.message} statusCode={error.status} onRetry={loadData} />;
  }

  const healthId = card?.permanent_patient_id || card?.global_patient_id || user?.global_patient_id;
  const pendingConsents = consents.filter((c) => getEffectiveConsentStatus(c) === "PENDING").length;
  const activeConsents = consents.filter((c) => {
    const s = getEffectiveConsentStatus(c);
    return s === "ACTIVE" || s === "APPROVED";
  }).length;
  const pendingVerificationCount = reports.filter(
    (r) => !r.verification_status || r.verification_status === "PENDING" || r.verification_status === "UNVERIFIED"
  ).length;

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-aarogen-border bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-aarogen-navy">
              Welcome, {card?.full_name || user?.full_name || "Patient"}
            </h1>
            <p className="mt-1 text-xs text-aarogen-muted">
              Unified Personal Health Record · Permanent 14-Digit Health ID
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge tone="info">
              Health ID: {healthId || "Pending Registration"}
            </StatusBadge>
            <Link
              to="/patient/health-id"
              className="inline-flex items-center gap-1.5 rounded-lg border border-aarogen-border px-3 py-1.5 text-xs font-semibold text-aarogen-blue hover:bg-aarogen-surface-muted"
            >
              <CreditCard className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Digital Card</span>
            </Link>
          </div>
        </div>
      </section>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card title="Diagnostic Reports">
          <p className="text-3xl font-bold text-aarogen-blue">{reports.length}</p>
          <p className="mt-1 text-xs text-aarogen-muted">
            {pendingVerificationCount} pending verification
          </p>
        </Card>
        <Card title="Clinical & Rx Entries">
          <p className="text-3xl font-bold text-aarogen-navy">{clinicalEntries.length}</p>
          <p className="mt-1 text-xs text-aarogen-muted">Consultations &amp; prescriptions</p>
        </Card>
        <Card title="Active Consents">
          <p className="text-3xl font-bold text-aarogen-green">{activeConsents}</p>
          <p className="mt-1 text-xs text-aarogen-muted">{pendingConsents} pending requests</p>
        </Card>
        <Card title="Diagnostic Orders">
          <p className="text-3xl font-bold text-aarogen-ink">{orders.length}</p>
          <p className="mt-1 text-xs text-aarogen-muted">Booked &amp; historical tests</p>
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card
          title="Recent Diagnostic Reports"
          subtitle="Latest reports linked to your Health ID"
          actions={
            <Link to="/patient/reports" className="text-xs font-semibold text-aarogen-blue hover:underline">
              View all
            </Link>
          }
        >
          {reports.length === 0 ? (
            <EmptyState
              title="No diagnostic reports yet"
              description="Completed laboratory reports linked to your Health ID will appear here."
            />
          ) : (
            <div className="space-y-3">
              {reports.slice(0, 3).map((report) => (
                <LabReportCard key={report.report_id || report.id} report={report} />
              ))}
            </div>
          )}
        </Card>

        <Card
          title="Recent Prescriptions &amp; Consultations"
          subtitle="Doctor-recorded clinical entries"
          actions={
            <Link
              to="/patient/prescriptions"
              className="text-xs font-semibold text-aarogen-blue hover:underline"
            >
              View all
            </Link>
          }
        >
          {clinicalEntries.length === 0 ? (
            <EmptyState
              title="No clinical entries yet"
              description="Prescriptions and consultations recorded by authorized doctors will appear here."
            />
          ) : (
            <ul className="divide-y divide-aarogen-border text-xs">
              {clinicalEntries.slice(0, 4).map((entry) => (
                <li key={entry.id} className="flex items-start justify-between gap-2 py-3">
                  <div>
                    <p className="font-semibold text-aarogen-navy">
                      {entry.details?.diagnosis || entry.diagnosis || entry.details?.kind || entry.entry_type || "Clinical Entry"}
                    </p>
                    <p className="text-aarogen-muted">
                      {entry.doctor || entry.doctor_name || entry.provider_name || "Doctor"}
                    </p>
                  </div>
                  <span className="text-aarogen-muted">
                    {new Date(entry.created_at).toLocaleDateString()}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card
          title="Consent Status"
          subtitle="Manage doctor & laboratory access permissions"
          actions={
            <Link to="/patient/consent" className="text-xs font-semibold text-aarogen-blue hover:underline">
              Manage
            </Link>
          }
        >
          {consents.length === 0 ? (
            <EmptyState
              title="No consent grants"
              description="You have no active or pending record access requests."
            />
          ) : (
            <div className="flex flex-wrap gap-3 text-xs">
              <StatusBadge tone="success">
                <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{activeConsents} Approved</span>
              </StatusBadge>
              <StatusBadge tone="warning">
                <FileText className="h-3.5 w-3.5" aria-hidden="true" />
                <span>{pendingConsents} Pending</span>
              </StatusBadge>
            </div>
          )}
        </Card>

        <Card
          title="Recent Account Activity"
          subtitle="Audit log of consent and record access events"
          actions={
            <Link
              to="/patient/access-history"
              className="text-xs font-semibold text-aarogen-blue hover:underline"
            >
              Full history
            </Link>
          }
        >
          {accessEvents.length === 0 ? (
            <EmptyState
              title="No recent activity"
              description="Record views, consent approvals, and revocations are logged here."
            />
          ) : (
            <ul className="divide-y divide-aarogen-border text-xs">
              {accessEvents.slice(0, 4).map((ev) => (
                <li key={ev.id} className="flex items-center justify-between gap-2 py-2.5">
                  <span className="inline-flex items-center gap-1.5 font-medium text-aarogen-navy">
                    <Activity className="h-3.5 w-3.5 text-aarogen-blue" aria-hidden="true" />
                    {ev.event_type || ev.action || "ACCESS_EVENT"}
                  </span>
                  <span className="text-aarogen-muted">
                    {new Date(ev.created_at || ev.occurred_at || "").toLocaleDateString()}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
