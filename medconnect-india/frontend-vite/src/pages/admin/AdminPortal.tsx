import { useCallback, useEffect, useState } from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { PortalShell } from "@/components/layout/PortalShell";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { NavGroup } from "@/lib/auth/navigation";

const ADMIN_NAV_GROUPS: NavGroup[] = [
  {
    title: "Platform Operations",
    items: [
      { label: "Overview", href: "/admin" },
      { label: "Laboratories", href: "/admin/laboratories" },
      { label: "Branches", href: "/admin/branches" },
      { label: "Doctors", href: "/admin/doctors" },
      { label: "Users", href: "/admin/users" },
      { label: "Capabilities", href: "/admin/grants" },
      { label: "Finance Oversight", href: "/admin/finance" },
    ],
  },
  {
    title: "Trust, Support & Health",
    items: [
      { label: "Support Tickets", href: "/admin/support" },
      { label: "Privacy Governance", href: "/admin/privacy" },
      { label: "Security & Audit", href: "/admin/security" },
      { label: "System Health", href: "/admin/health" },
    ],
  },
];

interface OverviewResponse {
  counts: Record<string, number>;
  environment: string;
  infrastructure: {
    database_connected: boolean;
    wsl_status: string;
    docker_runtime: string;
    live_redis: string;
  };
}

function AdminOverviewPage() {
  const [data, setData] = useState<OverviewResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      setData(await apiFetch<OverviewResponse>(endpoints.admin.overview));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load platform overview.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void load();
  }, [load]);

  if (loading) return <LoadingState message="Loading platform administration overview..." />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;
  if (!data) return <EmptyState title="Unavailable" description="No overview data returned." />;

  return (
    <div className="space-y-6">
      <Card title="AAROGEN Platform Overview" subtitle={`Environment: ${data.environment}`}>
        <div className="grid gap-4 sm:grid-cols-3">
          <div className="rounded-xl bg-[#F5F9FC] p-4">
            <div className="text-xs text-slate-600">Active / Total Laboratories</div>
            <div className="text-xl font-bold text-[#102B4E]">
              {data.counts.active_laboratories ?? 0} / {data.counts.total_laboratories ?? 0}
            </div>
          </div>
          <div className="rounded-xl bg-[#F5F9FC] p-4">
            <div className="text-xs text-slate-600">Verified / Registered Doctors</div>
            <div className="text-xl font-bold text-[#0756B8]">
              {data.counts.verified_doctors ?? 0} / {data.counts.registered_doctors ?? 0}
            </div>
          </div>
          <div className="rounded-xl bg-[#F5F9FC] p-4">
            <div className="text-xs text-slate-600">Open Support / Privacy Queue</div>
            <div className="text-xl font-bold text-[#45B936]">
              {data.counts.open_support_tickets ?? 0} / {data.counts.pending_privacy_requests ?? 0}
            </div>
          </div>
        </div>
      </Card>
      <Card title="Infrastructure Status" subtitle="Honest runtime & blocked service state">
        <div className="grid gap-2 text-sm text-slate-700 sm:grid-cols-2">
          <div>PostgreSQL: <strong>{data.infrastructure.database_connected ? "CONNECTED" : "DEGRADED"}</strong></div>
          <div>WSL 2: <strong>{data.infrastructure.wsl_status}</strong></div>
          <div>Docker Runtime: <strong>{data.infrastructure.docker_runtime}</strong></div>
          <div>Live Redis: <strong>{data.infrastructure.live_redis}</strong></div>
        </div>
      </Card>
    </div>
  );
}

type AdminRow = Record<string, unknown>;

function AdminSectionListPage({
  title,
  endpoint,
  dataKey,
  actionType,
}: {
  title: string;
  endpoint: string;
  dataKey: string;
  actionType?: "lab" | "branch" | "doctor" | "user" | "grant" | "support" | "privacy" | "aggregates";
}) {
  const [rows, setRows] = useState<AdminRow[]>([]);
  const [aggregates, setAggregates] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [query, setQuery] = useState("");
  const [page, setPage] = useState(0);
  const [noteById, setNoteById] = useState<Record<string, string>>({});
  const [actionNotice, setActionNotice] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const pageSize = 20;

  const load = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<Record<string, unknown>>(endpoint);
      if (actionType === "aggregates") {
        const agg = res[dataKey];
        setAggregates(agg && typeof agg === "object" && !Array.isArray(agg) ? (agg as Record<string, unknown>) : {});
        setRows([]);
      } else {
        const list = res[dataKey];
        setRows(Array.isArray(list) ? (list as AdminRow[]) : []);
        setAggregates(null);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to load ${title}.`);
    } finally {
      setLoading(false);
    }
  }, [endpoint, dataKey, title, actionType]);

  useEffect(() => {
    void load();
  }, [load]);

  const submitDecision = async (_rowId: string, url: string, body: Record<string, unknown>, label: string) => {
    setActionNotice(null);
    setActionError(null);
    try {
      await apiFetch(url, { method: "POST", body: JSON.stringify(body) });
      setActionNotice(`${label} recorded.`);
      await load();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : `${label} failed.`);
    }
  };

  if (loading) return <LoadingState message={`Loading ${title}...`} />;
  if (error) return <ErrorState message={error} onRetry={() => void load()} />;

  if (actionType === "aggregates" && aggregates) {
    return (
      <Card title={title} subtitle="Server-authorized, MFA-verified financial oversight (read-only)">
        <div className="grid gap-3 sm:grid-cols-3">
          {Object.entries(aggregates).map(([k, v]) => (
            <div key={k} className="rounded-xl border border-slate-200 bg-[#F5F9FC] p-3">
              <div className="text-xs uppercase tracking-wide text-slate-500">{k.replace(/_/g, " ")}</div>
              <div className="mt-1 text-lg font-bold text-[#102B4E]">{String(v ?? 0)}</div>
            </div>
          ))}
        </div>
      </Card>
    );
  }

  const term = query.trim().toLowerCase();
  const filtered = term
    ? rows.filter((r) => Object.values(r).some((v) => v != null && String(v).toLowerCase().includes(term)))
    : rows;
  const pageRows = filtered.slice(page * pageSize, (page + 1) * pageSize);

  return (
    <Card title={title} subtitle="Server-authorized, MFA-verified administrative view">
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <input
          type="search"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value);
            setPage(0);
          }}
          placeholder="Search records..."
          className="w-full max-w-xs rounded-lg border border-slate-300 px-3 py-1.5 text-xs"
        />
        <div className="text-xs text-slate-500">
          Showing {pageRows.length} of {filtered.length}
        </div>
      </div>
      {actionNotice && <p className="mb-3 rounded bg-emerald-50 p-2 text-xs text-emerald-800">{actionNotice}</p>}
      {actionError && <p className="mb-3 rounded bg-red-50 p-2 text-xs text-red-800">{actionError}</p>}

      {pageRows.length === 0 ? (
        <EmptyState title={`No ${title}`} description="No records match the current filter." />
      ) : (
        <div className="space-y-3 text-xs">
          {pageRows.map((row, idx) => {
            const id = String(row.id ?? idx);
            const heading = String(
              row.laboratory_name ?? row.full_name ?? row.email ?? row.subject ?? row.action ?? row.provider ?? id
            );
            const statusText = row.status != null ? String(row.status) : row.is_active != null ? (row.is_active ? "ACTIVE" : "SUSPENDED") : null;
            const note = noteById[id] ?? "";
            return (
              <div key={id} data-admin-row={id} className="rounded-xl border border-slate-200 bg-white p-3">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="font-semibold text-[#102B4E]">{heading}</div>
                  {statusText && (
                    <span className="rounded-full bg-[#F5F9FC] px-2.5 py-0.5 text-[11px] font-semibold text-[#0756B8]">
                      {statusText}
                    </span>
                  )}
                </div>
                <dl className="mt-2 grid gap-x-4 gap-y-1 text-slate-600 sm:grid-cols-2">
                  {Object.entries(row)
                    .filter(([k, v]) => v != null && !["id", "laboratory_name", "full_name", "subject", "status"].includes(k))
                    .slice(0, 6)
                    .map(([k, v]) => (
                      <div key={k} className="truncate">
                        <span className="font-medium text-slate-500">{k.replace(/_/g, " ")}: </span>
                        <span>{String(v)}</span>
                      </div>
                    ))}
                </dl>

                {actionType && ["lab", "branch", "doctor", "user", "grant", "support", "privacy"].includes(actionType) && (
                  <div className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-2">
                    <input
                      type="text"
                      placeholder="Decision / audit reason (min 5 chars)"
                      value={note}
                      onChange={(e) => setNoteById((prev) => ({ ...prev, [id]: e.target.value }))}
                      className="min-w-[200px] flex-1 rounded border border-slate-300 px-2 py-1 text-xs"
                    />
                    {actionType === "lab" && (
                      <>
                        <button
                          type="button"
                          onClick={() => void submitDecision(id, endpoints.admin.decideLabApplication(id), { action: "INFO_REQUESTED", decision_note: note || "Additional compliance evidence requested" }, "Info Requested")}
                          className="rounded border border-slate-300 px-2.5 py-1 font-medium text-[#102B4E]"
                        >
                          Request Info
                        </button>
                        <button
                          type="button"
                          onClick={() => void submitDecision(id, endpoints.admin.decideLabApplication(id), { action: "APPROVED", decision_note: note || "Verified laboratory license and compliance" }, "Approve Lab")}
                          className="rounded bg-[#45B936] px-2.5 py-1 font-medium text-white"
                        >
                          Approve
                        </button>
                        <button
                          type="button"
                          onClick={() => void submitDecision(id, endpoints.admin.decideLabApplication(id), { action: "REJECTED", decision_note: note || "Verification requirements unmet" }, "Reject Lab")}
                          className="rounded bg-red-600 px-2.5 py-1 font-medium text-white"
                        >
                          Reject
                        </button>
                      </>
                    )}
                    {actionType === "branch" && (
                      <>
                        <button
                          type="button"
                          onClick={() => void submitDecision(id, endpoints.admin.decideBranchApplication(id), { action: "APPROVED", decision_note: note || "Site verification approved" }, "Approve Branch")}
                          className="rounded bg-[#45B936] px-2.5 py-1 font-medium text-white"
                        >
                          Approve Branch
                        </button>
                        <button
                          type="button"
                          onClick={() => void submitDecision(id, endpoints.admin.decideBranchApplication(id), { action: "REJECTED", decision_note: note || "Site verification rejected" }, "Reject Branch")}
                          className="rounded bg-red-600 px-2.5 py-1 font-medium text-white"
                        >
                          Reject
                        </button>
                      </>
                    )}
                    {actionType === "doctor" && (
                      <button
                        type="button"
                        onClick={() => void submitDecision(id, endpoints.admin.decideDoctorApplication(id), { action: "VERIFIED", decision_note: note || "Verified NMC registration" }, "Verify Doctor")}
                        className="rounded bg-[#0756B8] px-2.5 py-1 font-medium text-white"
                      >
                        Verify Doctor
                      </button>
                    )}
                    {actionType === "user" && (
                      <>
                        <button
                          type="button"
                          onClick={() => void submitDecision(id, endpoints.admin.updateUserStatus(id), { is_active: !row.is_active, reason: note || "Administrative status review" }, row.is_active ? "Suspend User" : "Reinstate User")}
                          className="rounded bg-[#102B4E] px-2.5 py-1 font-medium text-white"
                        >
                          {row.is_active ? "Suspend" : "Reinstate"}
                        </button>
                        <button
                          type="button"
                          onClick={() => void submitDecision(id, endpoints.admin.revokeUserSessions(id), { reason: note || "Administrative session revocation" }, "Revoke Sessions")}
                          className="rounded border border-amber-400 px-2.5 py-1 font-medium text-amber-800"
                        >
                          Revoke Sessions
                        </button>
                      </>
                    )}
                    {actionType === "grant" && row.revoked_at == null && (
                      <button
                        type="button"
                        onClick={() => void submitDecision(id, endpoints.admin.revokeGrant(id), { reason: note || "Capability revoked via admin portal" }, "Revoke Capability")}
                        className="rounded bg-red-600 px-2.5 py-1 font-medium text-white"
                      >
                        Revoke Grant
                      </button>
                    )}
                    {actionType === "support" && (
                      <button
                        type="button"
                        onClick={() => void submitDecision(id, endpoints.admin.resolveSupportTicket(id), { status: "RESOLVED", resolution_note: note || "Resolved via admin queue" }, "Resolve Ticket")}
                        className="rounded bg-[#45B936] px-2.5 py-1 font-medium text-white"
                      >
                        Resolve
                      </button>
                    )}
                    {actionType === "privacy" && (
                      <button
                        type="button"
                        onClick={() => void submitDecision(id, endpoints.admin.decidePrivacyRequest(id), { status: "APPROVED", decision_note: note || "Privacy governance approved" }, "Approve Privacy Request")}
                        className="rounded bg-[#0756B8] px-2.5 py-1 font-medium text-white"
                      >
                        Approve Request
                      </button>
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}

      {filtered.length > pageSize && (
        <div className="mt-4 flex justify-end gap-2 text-xs">
          <button type="button" disabled={page === 0} onClick={() => setPage((p) => p - 1)} className="rounded border px-3 py-1 disabled:opacity-40">
            Previous
          </button>
          <button type="button" disabled={(page + 1) * pageSize >= filtered.length} onClick={() => setPage((p) => p + 1)} className="rounded border px-3 py-1 disabled:opacity-40">
            Next
          </button>
        </div>
      )}
    </Card>
  );
}

export function AdminPortal() {
  return (
    <PortalShell portalTitle="Platform Administration" navGroups={ADMIN_NAV_GROUPS}>
      <Routes>
        <Route index element={<AdminOverviewPage />} />
        <Route
          path="laboratories"
          element={
            <AdminSectionListPage
              title="Laboratory Verification Applications"
              endpoint={endpoints.admin.labApplications}
              dataKey="applications"
              actionType="lab"
            />
          }
        />
        <Route
          path="doctors"
          element={
            <AdminSectionListPage
              title="Doctor Verification Applications"
              endpoint={endpoints.admin.doctorApplications}
              dataKey="applications"
              actionType="doctor"
            />
          }
        />
        <Route
          path="users"
          element={
            <AdminSectionListPage
              title="Account Administration"
              endpoint={endpoints.admin.users}
              dataKey="users"
              actionType="user"
            />
          }
        />
        <Route
          path="finance"
          element={
            <AdminSectionListPage
              title="Platform Financial Oversight"
              endpoint={endpoints.admin.financeOverview}
              dataKey="aggregates"
              actionType="aggregates"
            />
          }
        />
        <Route
          path="branches"
          element={
            <AdminSectionListPage
              title="Branch Verification Queue"
              endpoint={endpoints.admin.branchApplications}
              dataKey="applications"
              actionType="branch"
            />
          }
        />
        <Route
          path="grants"
          element={
            <AdminSectionListPage
              title="Administrative Capability Grants"
              endpoint={endpoints.admin.grants}
              dataKey="grants"
              actionType="grant"
            />
          }
        />
        <Route
          path="support"
          element={
            <AdminSectionListPage
              title="Support Tickets"
              endpoint={endpoints.admin.supportTickets}
              dataKey="tickets"
              actionType="support"
            />
          }
        />
        <Route
          path="privacy"
          element={
            <AdminSectionListPage
              title="Privacy Governance Queue"
              endpoint={endpoints.admin.privacyRequests}
              dataKey="requests"
              actionType="privacy"
            />
          }
        />
        <Route
          path="security"
          element={
            <AdminSectionListPage
              title="Administrative Audit Log"
              endpoint={endpoints.admin.audit}
              dataKey="entries"
            />
          }
        />
        <Route
          path="health"
          element={
            <AdminSectionListPage
              title="System & Provider Health"
              endpoint={endpoints.admin.systemHealth}
              dataKey="providers"
            />
          }
        />
        <Route path="*" element={<Navigate to="/admin" replace />} />
      </Routes>
    </PortalShell>
  );
}
