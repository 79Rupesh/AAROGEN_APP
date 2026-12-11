"use client";

import React, { useMemo, useState } from "react";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { laboratoryService } from "../services/laboratory.service";
import { LabModuleHeader } from "./LabModuleHeader";
import { DataTable, EmptyState, ErrorState, LoadingSkeleton, SearchInput, StatusBadge } from "@/components/ui";
import { Search, UserPlus } from "lucide-react";

export function LabPatientsView({
  roleTitle,
  baseHref,
  showRegistration = false,
  showLookup = true,
}: {
  roleTitle: string;
  baseHref: string;
  showRegistration?: boolean;
  showLookup?: boolean;
}) {
  const { activeLab, labId, patients, isLoading, error, refresh } = useLaboratoryData({ patients: true });
  const [search, setSearch] = useState("");
  const [lookupPhone, setLookupPhone] = useState("");
  const [lookupResult, setLookupResult] = useState<string | null>(null);
  const [regName, setRegName] = useState("");
  const [healthId, setHealthId] = useState("");
  const [regPhone, setRegPhone] = useState("");
  const [regBlood, setRegBlood] = useState("");
  const [dob,setDob] = useState("");
  const [regGender, setRegGender] = useState("FEMALE");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return patients.filter((p) => !q || p.lab_mrn.toLowerCase().includes(q) || (p.blood_group || "").toLowerCase().includes(q));
  }, [patients, search]);

  async function handleLookup(e: React.FormEvent) {
    e.preventDefault();
    setLookupResult(null);
    setBusy(true);
    try {
      const res = await laboratoryService.lookupPatient(lookupPhone.trim());
      setLookupResult(res.ambiguous ? "Multiple records share this number. Ask for the patient’s Health ID." : res.found ? "A patient record matches this number." : "No matching patient record.");
    } catch (err: unknown) {
      setLookupResult(err instanceof Error ? err.message : "Lookup failed.");
    } finally {
      setBusy(false);
    }
  }

  async function handleRegister(e: React.FormEvent) {
    e.preventDefault();
    if (!labId) return;
    setMsg(null);
    setBusy(true);
    try {
      const res = await laboratoryService.registerPatient(labId, {
        full_name: regName.trim(),
        phone_number: regPhone.trim(),
        dob: dob || undefined,
        birth_year: dob ? Number(dob.slice(0,4)) : undefined,
        permanent_patient_id: healthId.trim() || undefined,
        blood_group: regBlood.trim() || undefined,
        gender: regGender,
      });
      setMsg({
        type: "success",
        text: `Patient registered with MRN ${res.lab_mrn || "assigned"} (linked to permanent Health ID if verified).`,
      });
      setHealthId("");
      setRegName("");
      setRegPhone("");
      setRegBlood("");
      await refresh();
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Registration failed." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle={roleTitle}
        baseHref={baseHref}
        title="Laboratory Patients"
        subtitle="Tenant-isolated patient records, blind-index lookup, and duplicate-safe registration."
        currentPage="Patients"
        labName={activeLab?.laboratory_name}
      />

      {showLookup && (
        <form onSubmit={handleLookup} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <Search className="w-4 h-4 text-[#087E8B]" />
            Blind-Index Patient Lookup (Before Registration)
          </div>
          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="tel"
              required
              value={lookupPhone}
              onChange={(e) => setLookupPhone(e.target.value)}
              placeholder="Enter 10-digit mobile number"
              className="flex-1 px-3 py-2 rounded-xl border border-slate-300 text-xs font-mono"
            />
            <button
              type="submit"
              disabled={busy}
              className="px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
            >
              Search Identity
            </button>
          </div>
          {lookupResult && (
            <div className="p-3 rounded-xl bg-[#F3F8FA] border border-slate-200 text-xs font-mono text-[#123D50] break-all">
              {lookupResult}
            </div>
          )}
        </form>
      )}

      {showRegistration && (
        <form onSubmit={handleRegister} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <UserPlus className="w-4 h-4 text-[#087E8B]" />
            Register Patient in Laboratory
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <label>Date of birth<input className="block rounded border p-2" type="date" value={dob} onChange={e=>setDob(e.target.value)}/></label>
            <input aria-label="Permanent Health ID" value={healthId} onChange={e => setHealthId(e.target.value)} placeholder="Permanent Health ID (if available)" className="rounded-xl border px-3 py-2 text-sm" />
            <input
              type="text"
              required
              value={regName}
              onChange={(e) => setRegName(e.target.value)}
              placeholder="Full Name *"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
            <input
              type="tel"
              required
              value={regPhone}
              onChange={(e) => setRegPhone(e.target.value)}
              placeholder="Mobile Number *"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs font-mono"
            />
            <select
              value={regGender}
              onChange={(e) => setRegGender(e.target.value)}
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
            >
              <option value="FEMALE">Female</option>
              <option value="MALE">Male</option>
              <option value="OTHER">Other</option>
            </select>
            <input
              type="text"
              value={regBlood}
              onChange={(e) => setRegBlood(e.target.value)}
              placeholder="Blood Group (optional)"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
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
            {busy ? "Registering..." : "Register Patient"}
          </button>
        </form>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm">
        <SearchInput value={search} onChange={setSearch} placeholder="Search by Lab MRN or blood group..." />
      </div>

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load lab patients" message={error} onRetry={refresh} />
      ) : filtered.length === 0 ? (
        <EmptyState title="No Laboratory Patients Found" description="Patients registered at this laboratory will appear here." />
      ) : (
        <DataTable
          rows={filtered}
          rowKey={(p) => p.id}
          columns={[
            { key: "mrn", header: "Lab MRN", render: (p) => <code className="font-mono font-bold text-[#123D50]">{p.lab_mrn}</code> },
            { key: "blood", header: "Blood Group", render: (p) => p.blood_group || "—" },
            { key: "status", header: "Status", render: (p) => <StatusBadge label={p.is_active ? "Active" : "Inactive"} tone={p.is_active ? "success" : "neutral"} /> },
            { key: "date", header: "Registered", render: (p) => new Date(p.created_at).toLocaleDateString("en-IN") },
          ]}
        />
      )}
    </div>
  );
}
