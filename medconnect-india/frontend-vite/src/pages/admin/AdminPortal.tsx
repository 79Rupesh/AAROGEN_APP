import { useCallback, useEffect, useRef, useState } from "react";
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
      <Card title="Clinical governance" subtitle="Aggregate review queues. Professional approval remains blocked.">
        <dl className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
          {([
            ["pending_doctor_verifications","Doctor applications"],
            ["pending_lab_verifications","Laboratory applications"],
            ["pending_branch_verifications","Branch applications"],
            ["qualification_review_required","Doctor evidence or review due"],
            ["unresolved_clinical_exceptions","Open safety reviews"],
            ["pending_report_corrections","Open report changes"],
            ["pending_privacy_requests","Privacy requests awaiting action"]
          ] as const).map(([key,label]) => <div key={key} className="rounded-xl bg-slate-50 p-3">
            <dt className="text-sm text-slate-700">{label}</dt>
            <dd className="font-semibold text-slate-900">{data.counts[key] ?? "Unavailable"}</dd>
          </div>)}
        </dl>
        <p className="mt-3 text-sm">Staff qualifications require separate branch review. Release authorization is blocked.</p>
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
  const [reviewById, setReviewById] = useState<Record<string, string>>({});
  const [actionNotice, setActionNotice] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const pageSize = 20;
  const pending = useRef(false);
  const [saving, setSaving] = useState(false);
  const epoch = useRef(0);

  const load = useCallback(async () => {
    const ticket = ++epoch.current;
    setLoading(true);
    setError(null);
    try {
      const res = await apiFetch<Record<string, unknown>>(endpoint);
      if (ticket !== epoch.current) return;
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
      if (ticket !== epoch.current) return;
      setError(err instanceof Error ? err.message : `Failed to load ${title}.`);
    } finally {
      if (ticket === epoch.current) setLoading(false);
    }
  }, [endpoint, dataKey, title, actionType]);

  useEffect(() => {
    void load();
    return () => { ++epoch.current; };
  }, [load]);

  const submitDecision = async (_rowId: string, url: string, body: Record<string, unknown>, label: string) => {
    if (pending.current) return;
    const reason = noteById[_rowId]?.trim() || "";
    if (reason.length < 5) {
      setActionError("Enter a decision reason of at least five characters.");
      return;
    }
    const target = rows.find(row => row.id === _rowId);
    const who = String(target?.email ?? target?.laboratory_name ?? target?.full_name ?? target?.subject ?? _rowId);
    if (!window.confirm([label, who, body.capability, reason].filter(Boolean).join("\n"))) return;
    const ticket = epoch.current;
    pending.current = true;
    setSaving(true);
    setActionNotice(null);
    setActionError(null);
    try {
      await apiFetch(url, { method: "POST", body: JSON.stringify(body) });
      if (ticket !== epoch.current) return;
      setNoteById({});
      setReviewById({});
      setActionNotice(`${label} recorded.`);
      await load();
    } catch (err) {
      setActionError(err instanceof Error ? err.message : `${label} failed.`);
    } finally {
      pending.current = false;
      setSaving(false);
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
      {actionError && <p role="alert" className="mb-3 rounded bg-red-50 p-2 text-xs text-red-800">{actionError}</p>}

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
                  <fieldset disabled={saving} className="mt-3 flex flex-wrap items-center gap-2 border-t border-slate-100 pt-2">
                    <input
                      type="text"
                      aria-label="Decision or audit reason" maxLength={240}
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
                      <>
                        {["PENDING", "INFO_REQUESTED", "SUSPENDED"].includes(String(row.status)) && (
                          <>
                            <label>Review due (local time)
                              <input type="datetime-local" className="ml-2 rounded border p-1"
                                value={reviewById[id] || ""}
                                onChange={e => setReviewById({ ...reviewById, [id]: e.target.value })} />
                            </label>
                            <button type="button" className="rounded bg-[#0756B8] px-2.5 py-1 text-white"
                              onClick={() => void submitDecision(id, endpoints.admin.decideDoctorApplication(id), {
                                action: "VERIFIED", decision_note: note.trim(),
                                review_due: reviewById[id] ? new Date(reviewById[id]).toISOString() : null
                              }, "Verify Doctor")}>Verify Doctor</button>
                            <button type="button" className="rounded border px-2.5 py-1"
                              onClick={() => void submitDecision(id, endpoints.admin.decideDoctorApplication(id),
                                { action: "REJECTED", decision_note: note.trim() }, "Reject Doctor")}>Reject</button>
                          </>
                        )}
                        {row.status === "VERIFIED" && <button type="button" className="rounded border px-2.5 py-1"
                          onClick={() => void submitDecision(id, endpoints.admin.decideDoctorApplication(id),
                            { action: "SUSPENDED", decision_note: note.trim() }, "Suspend Doctor")}>Suspend Doctor</button>}
                      </>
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
                    {actionType === "user" && row.is_platform_admin === true && row.is_active === true && (
                      <form className="flex flex-wrap gap-2" onSubmit={event => {
                        event.preventDefault();
                        const capability = String(new FormData(event.currentTarget).get("capability"));
                        void submitDecision(id, endpoints.admin.grants,
                          { user_id: id, capability, reason: note.trim() }, "Grant capability");
                      }}>
                        <select aria-label="Administrative capability" required name="capability" defaultValue="">
                          <option value="" disabled>Choose capability</option>
                          {["PLATFORM_OVERVIEW",
                            "LAB_VERIFICATION",
                            "BRANCH_VERIFICATION",
                            "DOCTOR_VERIFICATION",
                            "USER_MANAGEMENT",
                            "FINANCE_OVERSIGHT",
                            "SUPPORT_OPERATIONS",
                            "PRIVACY_GOVERNANCE",
                            "SECURITY_OPERATIONS",
                            "AUDIT_REVIEW",
                            "SYSTEM_HEALTH",
                            "FEATURE_FLAGS",].map(c => <option key={c} value={c}>{c.replace(/_/g," ")}</option>)}
                        </select>
                        <button disabled={saving || note.trim().length < 5}
                          className="rounded border border-slate-400 px-2 py-1 disabled:opacity-50">
                          Grant capability
                        </button>
                      </form>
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
                    {actionType === "privacy" && row.status === "PENDING" && (
                      <button
                        type="button"
                        onClick={() => void submitDecision(id, endpoints.admin.decidePrivacyRequest(id), { status: "APPROVED", decision_note: note.trim() }, "Approve Privacy Request")}
                        className="rounded bg-[#0756B8] px-2.5 py-1 font-medium text-white"
                      >
                        Approve Request
                      </button>
                    )}
                    {actionType === "privacy" && row.status === "APPROVED" &&
                      <button type="button" className="rounded border px-2.5 py-1"
                        onClick={() => void submitDecision(id, endpoints.admin.decidePrivacyRequest(id),
                          { status: "COMPLETED", decision_note: note.trim() }, "Record fulfillment")}>Record fulfillment</button>}
                    {actionType === "privacy" && ["PENDING","APPROVED"].includes(String(row.status)) &&
                      <button type="button" className="rounded border px-2.5 py-1"
                        onClick={() => void submitDecision(id, endpoints.admin.decidePrivacyRequest(id),
                          { status: "REJECTED", decision_note: note.trim() }, "Reject Privacy Request")}>Reject</button>}
                  </fieldset>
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
              key="lab"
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
              key="doctor"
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
              key="user"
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
              key="branch"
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
              key="grant"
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
              key="support"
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
              key="privacy"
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
