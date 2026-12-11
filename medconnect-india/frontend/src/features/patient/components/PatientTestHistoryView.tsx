"use client";

import React, { useCallback, useEffect, useMemo, useState } from "react";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import Link from "next/link";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";
import { Search } from "lucide-react";

interface TrackedSample {
  id: string;
  order_number: string;
  specimen_type: string;
  order_status: string;
  sample_status: string;
  laboratory_name: string;
}

export function PatientTestHistoryView() {
  const { reports, isLoading, error, refresh } = usePatientPortalData({ reports: true });
  const [search, setSearch] = useState("");
  const [labFilter, setLabFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [dateFilter, setDateFilter] = useState("");

  const [samples, setSamples] = useState<TrackedSample[]>([]);
  const [sampleError, setSampleError] = useState("");
  const [trackingBusy, setTrackingBusy] = useState(true);

  const loadSamples = useCallback(async () => {
    setSampleError("");
    setTrackingBusy(true);
    try {
      const response = await apiFetch("/patients/me/test-orders");
      if (!response.ok) throw new Error(await getApiErrorMessage(response));
      setSamples(await response.json());
    } catch (cause) {
      setSampleError(cause instanceof Error ? cause.message : "Unable to load sample tracking.");
    } finally {
      setTrackingBusy(false);
    }
  }, []);

  useEffect(() => { void loadSamples(); }, [loadSamples]);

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

      <section className="rounded-2xl border bg-white p-5 text-sm">
        <div className="flex items-center justify-between"><h2 className="font-bold">Sample tracking</h2>
          <button type="button" className="text-[#087E8B] underline" disabled={trackingBusy} onClick={loadSamples}>Refresh</button></div>
        {sampleError ? <p role="alert" className="mt-3 text-rose-700">{sampleError}</p> : trackingBusy ? <p role="status">Loading samples…</p> :
          samples.length === 0 ? <p className="mt-3 text-slate-600">Your lab samples will appear here after an order is placed.</p> :
          <ul className="divide-y">{samples.map(sample => <li key={sample.id} className="py-3 flex flex-wrap justify-between gap-2">
            <div><strong>{sample.specimen_type}</strong><p className="text-xs text-slate-600">{sample.laboratory_name} · {sample.order_number}</p></div>
            <div className="text-xs">Sample {sample.sample_status.toLowerCase().replaceAll("_", " ")}<br />Order {sample.order_status.toLowerCase()}</div>
          </li>)}</ul>}
      </section>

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
