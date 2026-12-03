"use client";

import React, { useState } from "react";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";

const CATEGORIES = ["ALL", "REQUESTS", "JOBS", "QC", "DELIVERIES", "PAYMENTS"] as const;

export function PrintingNotificationsView() {
  const [cat, setCat] = useState<(typeof CATEGORIES)[number]>("ALL");

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Printing Partner Notifications"
        subtitle="New print requests, job updates, quality control alerts, and payment updates."
        currentPage="Notifications"
      />

      <UnavailableBanner
        title="Printing Partner Notifications API Pending"
        detail="Notifications await /api/v1/printing-partners/notifications. No synthetic alerts are generated."
        requirement="GET / PATCH /api/v1/printing-partners/notifications"
      />

      <div className="flex flex-wrap gap-2">
        {CATEGORIES.map((c) => (
          <button
            key={c}
            type="button"
            onClick={() => setCat(c)}
            className={`px-3.5 py-1.5 rounded-xl text-xs font-semibold border ${
              cat === c
                ? "bg-[#087E8B] text-white border-[#087E8B]"
                : "bg-white text-[#123D50] border-slate-200 hover:bg-[#F3F8FA]"
            }`}
          >
            {c}
          </button>
        ))}
      </div>

      <EmptyState
        title="No Notifications"
        description={`No ${cat === "ALL" ? "" : cat.toLowerCase() + " "}notifications are available yet.`}
      />
    </div>
  );
}
