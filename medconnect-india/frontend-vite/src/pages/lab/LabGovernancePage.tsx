import React, { useCallback, useEffect, useState } from "react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type {
  LabMember,
  LabOperationsResponse,
  LabReagentItem,
  LabResourceItem,
  LabTestCatalogItem,
} from "@/lib/api/types";
import { todayIsoDate, useActiveLab } from "./labUtils";

export type GovernanceSection = "governance" | "catalog" | "inventory" | "audit";

export function LabGovernancePage({ section }: { section: GovernanceSection }) {
  const { labId } = useActiveLab();
  const [members, setMembers] = useState<LabMember[]>([]);
  const [catalog, setCatalog] = useState<LabTestCatalogItem[]>([]);
  const [reagents, setReagents] = useState<LabReagentItem[]>([]);
  const [resources, setResources] = useState<LabResourceItem[]>([]);
  const [ops, setOps] = useState<LabOperationsResponse | null>(null);
  const [auditDay, setAuditDay] = useState(todayIsoDate());

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  // Add catalog test form
  const [testCode, setTestCode] = useState("");
  const [testName, setTestName] = useState("");
  const [testPrice, setTestPrice] = useState("");
  const [sampleType, setSampleType] = useState("Blood");

  const loadSection = useCallback(async () => {
    if (!labId) {
      setLoading(false);
      return;
    }
    setLoading(true);
    setError(null);
    try {
      if (section === "governance") {
        const res = await apiFetch<LabMember[]>(endpoints.laboratories.members(labId));
        setMembers(res ?? []);
      } else if (section === "catalog") {
        const res = await apiFetch<LabTestCatalogItem[]>(endpoints.laboratories.catalog(labId));
        setCatalog(res ?? []);
      } else if (section === "inventory") {
        const [reag, resList] = await Promise.all([
          apiFetch<LabReagentItem[]>(endpoints.laboratories.reagents(labId)),
          apiFetch<LabResourceItem[]>(endpoints.laboratories.resources(labId)),
        ]);
        setReagents(reag ?? []);
        setResources(resList ?? []);
      } else {
        const op = await apiFetch<LabOperationsResponse>(
          endpoints.laboratories.operations(labId, auditDay)
        );
        setOps(op);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load governance module.");
    } finally {
      setLoading(false);
    }
  }, [labId, section, auditDay]);

  useEffect(() => {
    void loadSection();
  }, [loadSection]);

  const handleToggleMember = async (m: LabMember) => {
    if (!labId) return;
    setMsg(null);
    setError(null);
    try {
      await apiFetch(endpoints.laboratories.member(labId, m.user_id), {
        method: "PATCH",
        body: JSON.stringify({ is_active: !m.is_active }),
      });
      setMsg(`Updated membership status for ${m.full_name || m.email || m.user_id}.`);
      await loadSection();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update staff membership.");
    }
  };

  const handleAddTest = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!labId || !testCode.trim() || !testName.trim()) return;
    setMsg(null);
    setError(null);
    try {
      await apiFetch(endpoints.laboratories.catalog(labId), {
        method: "POST",
        body: JSON.stringify({
          code: testCode.trim().toUpperCase(),
          name: testName.trim(),
          price_inr: Number(testPrice) || 0,
          sample_type: sampleType.trim() || "Blood",
        }),
      });
      setTestCode("");
      setTestName("");
      setTestPrice("");
      setMsg("Diagnostic assay added to catalog.");
      await loadSection();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add catalog item.");
    }
  };

  if (loading) return <LoadingState message="Loading laboratory administration..." />;

  return (
    <div className="space-y-6">
      {error && <ErrorState message={error} onRetry={loadSection} />}
      {msg && (
        <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
          {msg}
        </div>
      )}

      {section === "governance" && (
        <>
          <div className="rounded-xl border border-sky-200 bg-sky-50 p-3 text-xs text-sky-900">
            Branch activation, site verification, and dual-approval ownership transfers (`BRANCH-002`)
            are isolated in sandbox until production cutover approval.
          </div>
          <Card title="Staff &amp; Role Management" subtitle="Manage active laboratory staff memberships">
            {members.length === 0 ? (
              <EmptyState title="No staff members found" description="Enrolled laboratory staff appear here." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-aarogen-border text-aarogen-muted">
                    <tr>
                      <th className="py-2 pr-4">Staff Member</th>
                      <th className="py-2 pr-4">Role</th>
                      <th className="py-2 pr-4">Status</th>
                      <th className="py-2 text-right">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-aarogen-border">
                    {members.map((m) => (
                      <tr key={m.id}>
                        <td className="py-3 pr-4">
                          <p className="font-semibold text-aarogen-navy">{m.full_name || m.user_id}</p>
                          <p className="text-aarogen-muted">{m.email || "—"}</p>
                        </td>
                        <td className="py-3 pr-4"><StatusBadge tone="info">{m.role}</StatusBadge></td>
                        <td className="py-3 pr-4">
                          <StatusBadge tone={m.is_active ? "success" : "danger"}>
                            {m.is_active ? "ACTIVE" : "INACTIVE"}
                          </StatusBadge>
                        </td>
                        <td className="py-3 text-right">
                          <Button size="sm" variant="outline" onClick={() => void handleToggleMember(m)}>
                            {m.is_active ? "Revoke Access" : "Activate"}
                          </Button>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </>
      )}

      {section === "catalog" && (
        <>
          <Card title="Add Diagnostic Assay" subtitle="Authoritative backend catalog and pricing">
            <form onSubmit={handleAddTest} className="grid gap-3 sm:grid-cols-4">
              <input
                aria-label="Test Code"
                placeholder="Code (e.g., CBC)"
                value={testCode}
                onChange={(e) => setTestCode(e.target.value)}
                required
                className="rounded-lg border border-aarogen-border px-3 py-2 text-sm font-mono"
              />
              <input
                aria-label="Test Name"
                placeholder="Assay Name"
                value={testName}
                onChange={(e) => setTestName(e.target.value)}
                required
                className="rounded-lg border border-aarogen-border px-3 py-2 text-sm"
              />
              <input
                aria-label="Price INR"
                type="number"
                min={0}
                placeholder="Price (INR)"
                value={testPrice}
                onChange={(e) => setTestPrice(e.target.value)}
                className="rounded-lg border border-aarogen-border px-3 py-2 text-sm"
              />
              <div className="flex gap-2">
                <input
                  aria-label="Sample Type"
                  placeholder="Sample"
                  value={sampleType}
                  onChange={(e) => setSampleType(e.target.value)}
                  className="flex-1 rounded-lg border border-aarogen-border px-3 py-2 text-sm"
                />
                <Button type="submit" size="sm">Add</Button>
              </div>
            </form>
          </Card>

          <Card title="Active Test Catalog">
            {catalog.length === 0 ? (
              <EmptyState title="Empty catalog" description="Add diagnostic tests above." />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead className="border-b border-aarogen-border text-aarogen-muted">
                    <tr>
                      <th className="py-2 pr-4">Code</th>
                      <th className="py-2 pr-4">Assay Name</th>
                      <th className="py-2 pr-4">Specimen</th>
                      <th className="py-2 text-right">Price (INR)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-aarogen-border">
                    {catalog.map((c) => (
                      <tr key={c.id}>
                        <td className="py-2.5 pr-4 font-mono font-semibold">{c.code}</td>
                        <td className="py-2.5 pr-4">{c.name}</td>
                        <td className="py-2.5 pr-4">{c.sample_type || "—"}</td>
                        <td className="py-2.5 text-right">
                          {c.price_inr !== undefined ? `₹${c.price_inr}` : "—"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </>
      )}

      {section === "inventory" && (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card title="Reagents &amp; Consumables">
            {reagents.length === 0 ? (
              <EmptyState title="No reagents" description="Configured reagent inventory appears here." />
            ) : (
              <ul className="divide-y divide-aarogen-border text-xs">
                {reagents.map((r) => (
                  <li key={r.id} className="flex justify-between py-2.5">
                    <span className="font-semibold text-aarogen-navy">{r.name}</span>
                    <span className="text-aarogen-muted">
                      {r.quantity ?? 0} {r.unit || "units"}
                    </span>
                  </li>
                ))}
              </ul>
            )}
          </Card>
          <Card title="Analyzers &amp; Resources">
            {resources.length === 0 ? (
              <EmptyState title="No analyzers registered" description="Laboratory equipment and analyzers appear here." />
            ) : (
              <ul className="divide-y divide-aarogen-border text-xs">
                {resources.map((res) => (
                  <li key={res.id} className="flex justify-between py-2.5">
                    <span className="font-semibold text-aarogen-navy">{res.name}</span>
                    <StatusBadge tone="info">{res.status || res.resource_type || "ACTIVE"}</StatusBadge>
                  </li>
                ))}
              </ul>
            )}
          </Card>
        </div>
      )}

      {section === "audit" && (
        <Card
          title="Laboratory Audit History"
          subtitle="Immutable operations and audit log"
          actions={
            <input
              type="date"
              aria-label="Audit Date"
              value={auditDay}
              onChange={(e) => setAuditDay(e.target.value)}
              className="rounded-lg border border-aarogen-border px-2.5 py-1 text-xs"
            />
          }
        >
          {!ops?.audit || ops.audit.length === 0 ? (
            <EmptyState title="No audit events" description="No recorded events for the selected date." />
          ) : (
            <ul className="divide-y divide-aarogen-border text-xs">
              {ops.audit.map((ev) => (
                <li key={ev.id} className="flex justify-between py-2.5">
                  <div>
                    <p className="font-semibold text-aarogen-navy">{ev.event_type}</p>
                    <p className="text-aarogen-muted">{ev.actor || "System"}</p>
                  </div>
                  <span className="text-aarogen-muted">{new Date(ev.created_at).toLocaleString()}</span>
                </li>
              ))}
            </ul>
          )}
        </Card>
      )}
    </div>
  );
}
