"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge, UnavailableBanner } from "@/components/ui";
import { Search } from "lucide-react";

export function PatientTestHistoryView() {
  const { reports, isLoading, error, refresh } = usePatientPortalData();
  const [search, setSearch] = useState("");
  const [labFilter, setLabFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [dateFilter, setDateFilter] = useState("");

  const laboratories = useMemo(
    () => Array.from(new Set(reports.map((r) => r.laboratory_name))).sort(),
    [reports]
  );

  const statuses = useMemo(
    () => Array.from(new Set(reports.map((r) => r.status))).sort(),
    [reports]
  );

  const filtered = useMemo(() => {
    return reports.filter((item) => {
      const q = search.trim().toLowerCase();
      const matchSearch =
        !q ||
        item.test_title.toLowerCase().includes(q) ||
        item.report_number.toLowerCase().includes(q) ||
        item.laboratory_name.toLowerCase().includes(q);
      const matchLab = labFilter === "ALL" || item.laboratory_name === labFilter;
      const matchStatus = statusFilter === "ALL" || item.status === statusFilter;
      const matchDate = !dateFilter || item.reported_at.slice(0, 10) >= dateFilter;
      return matchSearch && matchLab && matchStatus && matchDate;
    });
  }, [reports, search, labFilter, statusFilter, dateFilter]);

  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="Test History"
        subtitle="Chronological laboratory test order and report availability records (separate from clinical diagnoses)."
        currentPage="Test History"
      />

      <UnavailableBanner
        title="Live In-Progress Sample Tracking Pending Backend API"
        detail="Completed and published diagnostic test orders are shown below from your verified reports feed. Live pre-publication sample collection/processing stages require an additional patient orders endpoint."
        requirement="GET /api/v1/patients/me/test-orders"
      />

      <section className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search test or order ref..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
          />
        </div>
        <select
          value={labFilter}
          onChange={(e) => setLabFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
        >
          <option value="ALL">All Laboratories</option>
          {laboratories.map((lab) => (
            <option key={lab} value={lab}>
              {lab}
            </option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
        >
          <option value="ALL">All Test Statuses</option>
          {statuses.map((st) => (
            <option key={st} value={st}>
              {st}
            </option>
          ))}
        </select>
        <input
          type="date"
          value={dateFilter}
          onChange={(e) => setDateFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
        />
      </section>

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load test history" message={error} onRetry={refresh} />
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No Test History Found"
          description="No published diagnostic test orders match your current filters."
        />
      ) : (
        <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#F3F8FA] text-[#647782] uppercase tracking-wider border-b border-slate-200">
              <tr>
                <th className="px-4 py-3 font-semibold">Test / Order</th>
                <th className="px-4 py-3 font-semibold">Laboratory</th>
                <th className="px-4 py-3 font-semibold">Date</th>
                <th className="px-4 py-3 font-semibold">Status</th>
                <th className="px-4 py-3 font-semibold">Report</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {filtered.map((item) => (
                <tr key={item.report_id} className="hover:bg-[#F3F8FA]/60">
                  <td className="px-4 py-3">
                    <div className="font-bold text-[#123D50]">{item.test_title}</div>
                    <div className="font-mono text-[11px] text-[#647782]">{item.report_number}</div>
                  </td>
                  <td className="px-4 py-3 text-[#172B36]">{item.laboratory_name}</td>
                  <td className="px-4 py-3 text-[#647782]">
                    {new Date(item.reported_at).toLocaleDateString("en-IN")}
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge label={item.status} tone="success" />
                  </td>
                  <td className="px-4 py-3">
                    <Link
                      href="/patient/reports"
                      className="inline-flex items-center px-3 py-1.5 rounded-lg bg-[#087E8B] hover:bg-[#0B5F70] text-white font-semibold"
                    >
                      Open Report
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}
