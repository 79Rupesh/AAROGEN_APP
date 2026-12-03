"use client";

import React, { useState } from "react";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";

export function PrintingQueueView() {
  const [queueFilter, setQueueFilter] = useState("ALL");

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Print Queue Management"
        subtitle="Track queued and active print jobs without fabricating hardware or printer telemetry."
        currentPage="Print Queue"
      />

      <UnavailableBanner
        title="Print Queue Endpoint Pending"
        detail="Queue position, priority, and operator assignment require /api/v1/printing-partners/queue. No simulated printer hardware telemetry is shown."
        requirement="GET / PATCH /api/v1/printing-partners/queue"
      />

      <div className="flex flex-wrap gap-2">
        {["ALL", "QUEUED", "IN_PROGRESS", "PAUSED"].map((st) => (
          <button
            key={st}
            type="button"
            onClick={() => setQueueFilter(st)}
            className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border ${
              queueFilter === st
                ? "bg-[#087E8B] text-white border-[#087E8B]"
                : "bg-white text-[#123D50] border-slate-200 hover:bg-[#F3F8FA]"
            }`}
          >
            {st}
          </button>
        ))}
      </div>

      <EmptyState
        title="Print Queue Empty"
        description={`No ${queueFilter === "ALL" ? "" : queueFilter.toLowerCase() + " "}print jobs are currently queued.`}
      />
    </div>
  );
}
