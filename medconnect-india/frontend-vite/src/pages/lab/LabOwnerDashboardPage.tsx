import { useCallback, useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Building2, FlaskConical, ShieldCheck, Users } from "lucide-react";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { ApiError, apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type {
  LabDashboardSummary,
  LabOperationsResponse,
  LabReleasedReportItem,
} from "@/lib/api/types";
import { formatSmallCellCount, todayIsoDate, useActiveLab } from "./labUtils";
import { BranchDirectoryCard } from "./BranchDirectoryCard";

export function LabOwnerDashboardPage() {
  const { membership, labId } = useActiveLab();
  const [summary, setSummary] = useState<LabDashboardSummary | null>(null);
  const [ops, setOps] = useState<LabOperationsResponse | null>(null);
  const [reports, setReports] = useState<LabReleasedReportItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(null);

  const loadOwnerDashboard = useCallback(async () => {
    if (!labId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      const [sumRes, opsRes, repRes] = await Promise.allSettled([
        apiFetch<LabDashboardSummary>(endpoints.laboratories.dashboardSummary(labId)),
        apiFetch<LabOperationsResponse>(endpoints.laboratories.operations(labId, todayIsoDate())),
        apiFetch<LabReleasedReportItem[]>(endpoints.laboratories.releasedReports(labId)),
      ]);
      if (sumRes.status === "rejected" && opsRes.status === "rejected") {
        const err = sumRes.reason;
        throw err;
      }
      if (sumRes.status === "fulfilled") setSummary(sumRes.value);
      if (opsRes.status === "fulfilled") setOps(opsRes.value);
      if (repRes.status === "fulfilled") setReports(repRes.value ?? []);
    } catch (err) {
      setError({
        message: err instanceof Error ? err.message : "Failed to load Lab Owner overview.",
        status: err instanceof ApiError ? err.status : undefined,
      });
    } finally {
      setLoading(false);
    }
  }, [labId]);

  useEffect(() => {
    void loadOwnerDashboard();
  }, [loadOwnerDashboard]);

  if (loading) return <LoadingState message="Loading Laboratory Owner Console..." />;
  if (error) {
    return <ErrorState message={error.message} statusCode={error.status} onRetry={loadOwnerDashboard} />;
  }

  return (
    <div className="space-y-6">
      <section className="rounded-2xl border border-aarogen-border bg-white p-6 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div>
            <h1 className="text-2xl font-bold text-aarogen-navy">
              {ops?.name || membership?.laboratory_name || "Laboratory Owner Console"}
            </h1>
            <p className="mt-1 text-xs text-aarogen-muted">
              Code: {ops?.code || membership?.laboratory_code}
              {ops?.license ? ` · License: ${ops.license}` : ""}
            </p>
          </div>
          <div className="flex items-center gap-2">
            <StatusBadge tone="info">Lab Owner / Admin</StatusBadge>
            <StatusBadge tone="success">
              <ShieldCheck className="h-3.5 w-3.5" aria-hidden="true" />
              <span>Tenant Isolated (RLS)</span>
            </StatusBadge>
          </div>
        </div>
      </section>

      <div className="rounded-xl border border-sky-200 bg-sky-50 px-4 py-3 text-xs text-sky-900">
        <strong>Governance &amp; Privacy Boundary:</strong> Aggregate patient counts below 5 are
        suppressed (`&lt;5 (Suppressed)`). Multi-branch creation, site-verification activation, and
        dual-approval ownership transfers (`BRANCH-002`) remain isolated in sandbox until production
        cutover approval.
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card title="Registered Patients">
          <p className="text-3xl font-bold text-aarogen-blue" data-testid="owner-patient-count">
            {formatSmallCellCount(summary?.patients)}
          </p>
          <p className="mt-1 text-xs text-aarogen-muted">Small-cell suppressed (&lt;5)</p>
        </Card>
        <Card title="Active Staff">
          <p className="text-3xl font-bold text-aarogen-navy">{summary?.active_members ?? "—"}</p>
          <p className="mt-1 text-xs text-aarogen-muted">Active laboratory memberships</p>
        </Card>
        <Card title="Test Catalog &amp; QC">
          <p className="text-3xl font-bold text-aarogen-green">{summary?.catalog ?? "—"}</p>
          <p className="mt-1 text-xs text-aarogen-muted">
            {summary?.qc_lots ?? 0} QC lots · {summary?.reagents ?? 0} reagents
          </p>
        </Card>
        <Card title="Today's Billed Revenue">
          <p className="text-3xl font-bold text-aarogen-navy">
            {ops?.totals ? `₹${ops.totals.billed}` : "—"}
          </p>
          <p className="mt-1 text-xs text-aarogen-muted">
            {ops?.totals ? `${ops.totals.invoices} non-void invoices today` : "Daily ledger"}
          </p>
        </Card>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Link
          to="/lab/governance"
          className="flex items-center gap-3 rounded-xl border border-aarogen-border bg-white p-4 text-xs font-semibold text-aarogen-navy hover:bg-aarogen-surface-muted"
        >
          <Users className="h-5 w-5 text-aarogen-blue" aria-hidden="true" />
          <span>Branches &amp; Staff Governance</span>
        </Link>
        <Link
          to="/lab/catalog"
          className="flex items-center gap-3 rounded-xl border border-aarogen-border bg-white p-4 text-xs font-semibold text-aarogen-navy hover:bg-aarogen-surface-muted"
        >
          <FlaskConical className="h-5 w-5 text-aarogen-cyan" aria-hidden="true" />
          <span>Test Catalog &amp; Packages</span>
        </Link>
        <Link
          to="/lab/orders"
          className="flex items-center gap-3 rounded-xl border border-aarogen-border bg-white p-4 text-xs font-semibold text-aarogen-navy hover:bg-aarogen-surface-muted"
        >
          <Building2 className="h-5 w-5 text-aarogen-green" aria-hidden="true" />
          <span>Billing &amp; Collections</span>
        </Link>
        <Link
          to="/lab/audit"
          className="flex items-center gap-3 rounded-xl border border-aarogen-border bg-white p-4 text-xs font-semibold text-aarogen-navy hover:bg-aarogen-surface-muted"
        >
          <ShieldCheck className="h-5 w-5 text-aarogen-navy" aria-hidden="true" />
          <span>Operations &amp; Audit Logs</span>
        </Link>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <Card title="Released Reports Summary">
          {reports.length === 0 ? (
            <EmptyState
              title="No released reports"
              description="Certified pathology reports released by authorized pathologists appear here."
            />
          ) : (
            <ul className="divide-y divide-aarogen-border text-xs">
              {reports.slice(0, 6).map((r) => (
                <li key={r.id} className="flex items-center justify-between py-2.5">
                  <div>
                    <p className="font-semibold text-aarogen-navy">
                      Order #{r.order_number || r.order_id.slice(0, 8)} (v{r.version})
                    </p>
                    <p className="text-aarogen-muted">
                      Signed {new Date(r.signed_at).toLocaleString()}
                    </p>
                  </div>
                  <StatusBadge tone={r.status === "AMENDED" ? "warning" : "success"}>
                    {r.status}
                  </StatusBadge>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card title="Recent Audit Events (Today)">
          {!ops?.audit || ops.audit.length === 0 ? (
            <EmptyState
              title="No audit events today"
              description="Privileged laboratory, billing, and clinical actions are logged here."
            />
          ) : (
            <ul className="divide-y divide-aarogen-border text-xs">
              {ops.audit.slice(0, 6).map((ev) => (
                <li key={ev.id} className="flex items-center justify-between py-2.5">
                  <div>
                    <p className="font-semibold text-aarogen-navy">{ev.event_type}</p>
                    <p className="text-aarogen-muted">{ev.actor || "System"}</p>
                  </div>
                  <span className="text-aarogen-muted">
                    {new Date(ev.created_at).toLocaleTimeString()}
                  </span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      </div>

      <BranchDirectoryCard labId={labId} mode="all" />
    </div>
  );
}
