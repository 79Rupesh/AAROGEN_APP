"use client";

import React, { useState } from "react";
import { PRINT_JOB_LIFECYCLE } from "../types/printing-partner.types";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, SearchInput, UnavailableBanner } from "@/components/ui";

export function PrintingJobsView() {
  const [search, setSearch] = useState("");
  const [statusFilter, setStatusFilter] = useState("ALL");

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Job Management"
        subtitle="Manage accepted printing jobs through quality control, dispatch, and delivery."
        currentPage="Job Management"
      />

      <UnavailableBanner
        title="Print Job Management APIs Pending"
        detail="Jobs are never marked completed without authoritative backend confirmation. Lifecycle updates require /api/v1/printing-partners/jobs."
        requirement="GET / PATCH /api/v1/printing-partners/jobs"
      />

      <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
        <div className="text-xs font-bold uppercase tracking-wider text-[#123D50]">Print Job Lifecycle</div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          {PRINT_JOB_LIFECYCLE.map((stage, i) => (
            <React.Fragment key={stage}>
              <span className="px-3 py-1.5 rounded-xl bg-[#F3F8FA] border border-slate-200 font-semibold text-[#123D50]">
                {stage}
              </span>
              {i < PRINT_JOB_LIFECYCLE.length - 1 && <span className="text-slate-400">&rarr;</span>}
            </React.Fragment>
          ))}
        </div>
      </section>

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <SearchInput value={search} onChange={setSearch} placeholder="Search job ID or organization..." />
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
        >
          <option value="ALL">All Job Statuses</option>
          {PRINT_JOB_LIFECYCLE.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      <EmptyState
        title="No Printing Jobs Found"
        description="Accepted printing jobs will appear here once backend job endpoints are connected."
      />
    </div>
  );
}
