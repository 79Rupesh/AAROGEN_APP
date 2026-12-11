import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Activity, FileText, ShieldCheck, Users } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { ApiError, apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type {
  DoctorClinicalEntryItem,
  DoctorNotificationItem,
  DoctorOverview,
  DoctorReportSummary,
} from "@/lib/api/types";

export function DoctorDashboardPage() {
  const [overview, setOverview] = useState<DoctorOverview | null>(null);
  const [reports, setReports] = useState<DoctorReportSummary[]>([]);
  const [entries, setEntries] = useState<DoctorClinicalEntryItem[]>([]);
  const [notifications, setNotifications] = useState<DoctorNotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(null);

  const loadData = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const [ovRes, repRes, entRes, notifRes] = await Promise.allSettled([
        apiFetch<DoctorOverview>(endpoints.doctors.overview),
        apiFetch<DoctorReportSummary[]>(endpoints.doctors.reports),
        apiFetch<DoctorClinicalEntryItem[]>(endpoints.doctors.clinicalEntries),
        apiFetch<DoctorNotificationItem[]>(endpoints.doctors.notifications),
      ]);

      if (ovRes.status === "rejected") {
        throw ovRes.reason;
      }
      setOverview(ovRes.value);
      setReports(repRes.status === "fulfilled" ? (repRes.value ?? []) : []);
      setEntries(entRes.status === "fulfilled" ? (entRes.value ?? []) : []);
      setNotifications(notifRes.status === "fulfilled" ? (notifRes.value ?? []) : []);
    } catch (err) {
      setError({
        message: err instanceof Error ? err.message : "Failed to load Doctor Portal.",
        status: err instanceof ApiError ? err.status : undefined,
      });
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadData();
  }, [loadData]);

  if (loading) return <LoadingState message="Loading Doctor Clinical Workspace..." />;
  if (error) {
    return <ErrorState message={error.message} statusCode={error.status} onRetry={loadData} />;
  }

  const counts = overview?.counts ?? {
    authorized_patients: 0,
    active_consents: 0,
    pending_requests: 0,
    total_requests: 0,
    shared_reports: 0,
  };

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-aarogen-border bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-aarogen-navy">
              Dr. {overview?.full_name || "Clinician"}
            </h1>
            <p className="mt-1 text-xs text-aarogen-muted">
              {overview?.specialization || "Specialization not enrolled"}
              {overview?.clinic_name ? ` · ${overview.clinic_name}` : ""}
              {overview?.nmc_number ? ` · NMC/HPR: ${overview.nmc_number}` : ""}
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <StatusBadge tone={overview?.is_doctor_verified ? "success" : "warning"}>
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              <span>
                {overview?.is_doctor_verified ? "Verified Clinician" : "Verification Pending"}
              </span>
            </StatusBadge>
            <StatusBadge
              tone={overview?.encryption_key?.status === "ACTIVE" ? "info" : "neutral"}
            >
              {overview?.encryption_key?.status === "ACTIVE"
                ? `X25519 Key v${overview.encryption_key.key_version}`
                : "No Active Vault Key"}
            </StatusBadge>
          </div>
        </div>

        {!overview?.is_doctor_verified && (
          <div
            role="status"
            className="mt-4 rounded-xl border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900"
          >
            Your medical registration is pending external NMC/HPR verification. You can submit
            patient consent requests, but clinical entries, lab orders, and encrypted PHI decryption
            remain blocked until verified.{" "}
            <Link to="/doctor/settings" className="font-semibold underline">
              Review Profile &amp; Keys
            </Link>
          </div>
        )}
      </section>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card title="Authorized Patients">
          <p className="text-3xl font-bold text-aarogen-blue">{counts.authorized_patients}</p>
          <p className="mt-1 text-xs text-aarogen-muted">Active non-expired patient consents</p>
        </Card>
        <Card title="Pending Access Requests">
          <p className="text-3xl font-bold text-aarogen-navy">{counts.pending_requests}</p>
          <p className="mt-1 text-xs text-aarogen-muted">Awaiting patient approval</p>
        </Card>
        <Card title="Shared Lab Reports">
          <p className="text-3xl font-bold text-aarogen-green">{counts.shared_reports}</p>
          <p className="mt-1 text-xs text-aarogen-muted">Reports accessible under consent</p>
        </Card>
        <Card title="Clinical Entries">
          <p className="text-3xl font-bold text-aarogen-navy">{entries.length}</p>
          <p className="mt-1 text-xs text-aarogen-muted">Recorded consultations, notes &amp; Rx</p>
        </Card>
      </div>

      <div className="rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-xs text-sky-900">
        Scheduled appointment slots are not yet exposed by the backend; only live consent-gated
        clinical encounters and diagnostic reports are shown.
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card
          title="Recent Shared Lab Reports"
          actions={
            <Link to="/doctor/reports" className="text-xs font-semibold text-aarogen-blue hover:underline">
              View All
            </Link>
          }
        >
          {reports.length === 0 ? (
            <EmptyState
              title="No shared reports"
              description="Diagnostic reports shared by consenting patients will appear here."
            />
          ) : (
            <ul className="divide-y divide-aarogen-border text-xs">
              {reports.slice(0, 5).map((r) => (
                <li key={r.report_id} className="flex items-center justify-between gap-3 py-2.5">
                  <div>
                    <p className="font-semibold text-aarogen-navy">
                      {r.report_number} · {r.patient_name}
                    </p>
                    <p className="text-aarogen-muted">
                      {r.laboratory_name} · {new Date(r.signed_at).toLocaleDateString()}
                    </p>
                  </div>
                  <StatusBadge tone="success">Signed</StatusBadge>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card
          title="Recent Clinical Activity"
          actions={
            <Link to="/doctor/consultations" className="text-xs font-semibold text-aarogen-blue hover:underline">
              New Encounter
            </Link>
          }
        >
          {entries.length === 0 && notifications.length === 0 ? (
            <EmptyState
              title="No recent clinical activity"
              description="Consultations, prescriptions, and consent audit events will appear here."
            />
          ) : (
            <ul className="divide-y divide-aarogen-border text-xs">
              {entries.slice(0, 3).map((e) => (
                <li key={e.id} className="flex items-center justify-between gap-2 py-2.5">
                  <div className="flex items-center gap-2">
                    <FileText className="h-4 w-4 text-aarogen-blue" aria-hidden="true" />
                    <div>
                      <p className="font-semibold text-aarogen-navy">
                        {e.details.kind} · {e.patient}
                      </p>
                      <p className="text-aarogen-muted">
                        {new Date(e.created_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                </li>
              ))}
              {notifications.slice(0, 3).map((n) => (
                <li key={n.id} className="flex items-center justify-between gap-2 py-2.5">
                  <div className="flex items-center gap-2">
                    {n.event_type.includes("CONSENT") ? (
                      <Users className="h-4 w-4 text-aarogen-cyan" aria-hidden="true" />
                    ) : (
                      <Activity className="h-4 w-4 text-aarogen-muted" aria-hidden="true" />
                    )}
                    <div>
                      <p className="font-semibold text-aarogen-navy">{n.event_type}</p>
                      <p className="text-aarogen-muted">
                        {new Date(n.created_at).toLocaleString()}
                      </p>
                    </div>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>
    </div>
  );
}
