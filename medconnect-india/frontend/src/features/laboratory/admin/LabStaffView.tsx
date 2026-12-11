"use client";

import React, { useState } from "react";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { laboratoryService } from "../services/laboratory.service";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { LabModuleHeader } from "../shared/LabModuleHeader";
import { DataTable, EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";

export function LabStaffView() {
  const { activeLab, members, isLoading, error, refresh } = useLaboratoryData({ members: true });
  const [email, setEmail] = useState("");
  const [role, setRole] = useState("RECEPTIONIST");
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  async function addMember(e: React.FormEvent) {
    e.preventDefault();
    if (!activeLab) return;
    setBusy(true);
    setMessage("");
    try {
      await laboratoryService.addMember(activeLab.laboratory_id, email.trim(), role);
      setEmail("");
      setMessage("Staff member added.");
      await refresh();
    } catch (err) {
      setMessage(err instanceof Error ? err.message : "Unable to add staff member.");
    } finally { setBusy(false); }
  }
  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle="Lab Admin"
        baseHref="/dashboard/lab-admin"
        title="Laboratory Staff Management"
        subtitle="Role assignments and active status for personnel inside your laboratory tenant."
        currentPage="Staff"
        labName={activeLab?.laboratory_name}
      />
      <form onSubmit={addMember} className="flex flex-wrap items-end gap-4 rounded-2xl border bg-white p-5">
        <label className="flex-1 text-sm font-medium">Registered work email
          <input type="email" required value={email} onChange={(e) => setEmail(e.target.value)} className="mt-1 w-full rounded-lg border p-2" />
        </label>
        <label className="text-sm font-medium">Laboratory role
          <select value={role} onChange={(e) => setRole(e.target.value)} className="mt-1 block rounded-lg border p-2">
            {["RECEPTIONIST", "PHLEBOTOMIST", "TECHNICIAN", "PATHOLOGIST", "LAB_ADMIN"].map((r) => <option key={r} value={r}>{r.replace("_", " ")}</option>)}
          </select>
        </label>
        <button disabled={busy || !activeLab} className="rounded-lg bg-teal-700 px-5 py-2 text-white">{busy ? "Adding…" : "Add member"}</button>
        {message && <p role="status" className="w-full text-sm">{message}</p>}
      </form>
      {activeLab && <details className="rounded-xl border bg-white p-4">
        <summary className="cursor-pointer font-medium">Enroll a pathologist signing key</summary>
        <p className="my-2 text-sm">Select the public enrollment request supplied by the pathologist after verifying their identity.</p>
        <input aria-label="Public signing key request" type="file" accept=".json" disabled={busy} onChange={async e => {
          const file = e.target.files?.[0]; e.target.value = ""; if (!file) return;
          setBusy(true);
          try {
            if (file.size > 4096) throw new Error("Choose a public enrollment request under 4 KB.");
            const { pathologist_user_id, public_key_hex, proof_of_possession_b64 } = JSON.parse(await file.text());
            const res = await apiFetch(`/laboratories/${activeLab.laboratory_id}/signing-keys/enroll`, {
              method: "POST", headers: { "Content-Type": "application/json" },
              body: JSON.stringify({ pathologist_user_id, public_key_hex, proof_of_possession_b64 }),
            });
            if (!res.ok) throw new Error(await getApiErrorMessage(res));
            setMessage("Pathologist signing key enrolled.");
          } catch (err) { setMessage(err instanceof Error ? err.message : "Unable to enroll key."); }
          finally { setBusy(false); }
        }} />
      </details>}
      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load laboratory staff" message={error} onRetry={refresh} />
      ) : members.length === 0 ? (
        <EmptyState title="No Staff Members Listed" description="Laboratory memberships for this tenant will appear here." />
      ) : (
        <DataTable
          rows={members}
          rowKey={(m) => m.user_id}
          columns={[
            { key: "name", header: "Name", render: (m) => <span className="font-bold text-[#123D50]">{m.user_full_name}</span> },
            { key: "email", header: "Email", render: (m) => m.user_email },
            { key: "role", header: "Role", render: (m) => <StatusBadge label={m.role} tone="info" /> },
            { key: "status", header: "Status", render: (m) => <StatusBadge label={m.is_active ? "Active" : "Inactive"} tone={m.is_active ? "success" : "neutral"} /> },
          ]}
        />
      )}
    </div>
  );
}
