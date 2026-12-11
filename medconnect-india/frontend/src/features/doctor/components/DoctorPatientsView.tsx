"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";
import { Search, Users } from "lucide-react";

export function DoctorPatientsView() {
  const { patients, isLoading, error, refresh } = useDoctorPortalData({ patients: true });
  const [search, setSearch] = useState("");
  const [scopeFilter, setScopeFilter] = useState("ALL");

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return patients.filter((p) => {
      const matchQ =
        !q ||
        p.full_name.toLowerCase().includes(q) ||
        p.permanent_patient_id.toLowerCase().includes(q) ||
        p.disclosing_lab_name.toLowerCase().includes(q);
      const matchScope = scopeFilter === "ALL" || p.scope === scopeFilter;
      return matchQ && matchScope;
    });
  }, [patients, search, scopeFilter]);

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="My Patients"
        subtitle="Patients who have granted active, non-expired consent for their diagnostic records."
        currentPage="My Patients"
        actions={
          <Link
            href="/dashboard/doctor/patient-requests"
            className="px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold"
          >
            Request Patient Access
          </Link>
        }
      />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by patient name, Health ID, or lab..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
          />
        </div>
        <select
          value={scopeFilter}
          onChange={(e) => setScopeFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
        >
          <option value="ALL">All Scopes</option>
          <option value="FULL_HISTORY">FULL_HISTORY</option>
          <option value="SINGLE_ORDER">SINGLE_ORDER</option>
        </select>
      </div>

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load authorized patients" message={error} onRetry={refresh} />
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No Authorized Patients"
          description="Only patients with an active, unexpired consent grant appear here. Request access via Find Patient or Patient Access Requests."
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map((pat) => (
            <div
              key={pat.consent_id}
              className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm hover:shadow-md hover:border-[#087E8B]/40 transition-all space-y-3"
            >
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <span className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center">
                    <Users className="w-5 h-5" />
                  </span>
                  <div>
                    <div className="text-sm font-bold text-[#123D50]">{pat.full_name}</div>
                    <code className="text-[11px] font-mono text-[#647782]">{pat.permanent_patient_id}</code>
                  </div>
                </div>
                <StatusBadge label="ACTIVE" tone="success" />
              </div>

              <div className="text-xs text-[#647782] space-y-1">
                <div>Lab: <strong className="text-[#172B36]">{pat.disclosing_lab_name}</strong></div>
                <div>Scope: <StatusBadge label={pat.scope} tone="info" /></div>
                <div>Expires: {new Date(pat.expires_at).toLocaleString("en-IN")}</div>
              </div>

              <div className="pt-2 border-t border-slate-100 flex justify-between items-center text-xs">
                <Link href="/dashboard/doctor/consultations" className="text-[#647782] hover:text-[#123D50] font-medium">
                  Consultations
                </Link>
                <Link href="/dashboard/doctor/reports" className="text-[#087E8B] hover:text-[#0B5F70] font-semibold">
                  Open Authorized Reports &rarr;
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
