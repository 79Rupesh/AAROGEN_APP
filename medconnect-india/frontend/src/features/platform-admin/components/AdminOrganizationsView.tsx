"use client";

import React, { useEffect, useMemo, useState } from "react";
import { platformAdminService } from "../services/platformAdmin.service";
import { AdminModuleHeader } from "./AdminModuleHeader";
import { DataTable, EmptyState, LoadingSkeleton, SearchInput, StatusBadge, UnavailableBanner } from "@/components/ui";
import { Building2 } from "lucide-react";
import type { AdminLaboratory } from "../types/platformAdmin.types";

export function AdminOrganizationsView() {
  const [labs, setLabs] = useState<AdminLaboratory[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [name, setName] = useState("");
  const [code, setCode] = useState("");
  const [ownerEmail, setOwnerEmail] = useState("");
  const [license, setLicense] = useState("");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  async function loadLabs() {
    setLoading(true);
    try {
      setLabs(await platformAdminService.getLaboratories());
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    loadLabs();
  }, []);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return labs.filter((l) => !q || l.name.toLowerCase().includes(q) || l.code.toLowerCase().includes(q));
  }, [labs, search]);

  async function handleOnboard(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setMsg(null);
    try {
      await platformAdminService.createLaboratory({
        name: name.trim(),
        code: code.trim().toUpperCase(),
        license_number: license.trim(),
        owner_email: ownerEmail.trim(),
      });
      setName("");
      setCode("");
      setLicense(""); setOwnerEmail("");
      setMsg({ type: "success", text: "Laboratory organization onboarded via backend API." });
      await loadLabs();
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Failed to onboard organization." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <AdminModuleHeader
        title="Organization Management"
        subtitle="Onboard and review multi-tenant diagnostic laboratories, suppliers, and printing partners."
        currentPage="Organizations"
      />

      <UnavailableBanner
        title="Supplier, Printing Partner & Suspension Endpoints Pending"
        detail="Diagnostic laboratory listing and onboarding (GET/POST /laboratories) are live below. Suspension, reactivation, and Supplier/Printing Partner organization tables await Phase 6 admin APIs."
        requirement="PATCH /api/v1/admin/organizations/{id}/status & /api/v1/admin/organizations"
      />

      <form onSubmit={handleOnboard} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
          <Building2 className="w-4 h-4 text-[#087E8B]" />
          Onboard Diagnostic Laboratory
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
          <input
            type="text"
            required
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Laboratory Name *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="text"
            required
            value={code}
            onChange={(e) => setCode(e.target.value)}
            placeholder="Unique Code (e.g. LAB-MUM-01) *"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs uppercase"
          />
          <input type="email" required aria-label="Owner’s registered email" value={ownerEmail} onChange={e => setOwnerEmail(e.target.value)} placeholder="Owner’s registered email" className="rounded-xl border px-3 py-2 text-xs" />
          <input
            type="text"
            required
            value={license}
            onChange={(e) => setLicense(e.target.value)}
            placeholder="Registration / License No. *"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
          />
        </div>
        {msg && (
          <div className={`p-3 rounded-xl text-xs border ${msg.type === "success" ? "bg-emerald-50 border-emerald-200 text-emerald-900" : "bg-rose-50 border-rose-200 text-rose-900"}`}>
            {msg.text}
          </div>
        )}
        <button
          type="submit"
          disabled={busy}
          className="px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
        >
          {busy ? "Onboarding..." : "Create Laboratory Tenant"}
        </button>
      </form>

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
        <SearchInput value={search} onChange={setSearch} placeholder="Search organization name or code..." />
      </div>

      {loading ? (
        <LoadingSkeleton rows={4} />
      ) : filtered.length === 0 ? (
        <EmptyState title="No Organizations Found" description="No laboratories match your search." />
      ) : (
        <DataTable
          rows={filtered}
          rowKey={(r) => r.id}
          columns={[
            { key: "name", header: "Organization", render: (r) => <span className="font-bold text-[#123D50]">{r.name}</span> },
            { key: "code", header: "Code", render: (r) => <code className="font-mono text-xs">{r.code}</code> },
            { key: "license", header: "License", render: (r) => r.license_number },
            { key: "status", header: "Status", render: (r) => <StatusBadge label={r.is_active ? "Active" : "Suspended"} tone={r.is_active ? "success" : "error"} /> },
          ]}
        />
      )}
    </div>
  );
}
