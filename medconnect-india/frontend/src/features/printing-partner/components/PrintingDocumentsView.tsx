"use client";

import React from "react";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";
import { Lock, ShieldCheck } from "lucide-react";

export function PrintingDocumentsView() {
  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Secure Document Management"
        subtitle="Job-scoped, time-bound, audit-logged document access (zero public URLs or unrestricted search)."
        currentPage="Documents"
      />

      <section className="bg-white rounded-2xl border border-slate-200 border-l-4 border-l-[#087E8B] p-5 shadow-sm space-y-2.5">
        <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
          <Lock className="w-4 h-4 text-[#087E8B]" />
          Strict Healthcare Document Security Controls
        </div>
        <ul className="text-xs text-[#647782] grid grid-cols-1 sm:grid-cols-2 gap-2">
          <li className="flex items-center gap-1.5"><ShieldCheck className="w-3.5 h-3.5 text-[#087E8B] shrink-0" /> Access restricted strictly to active, assigned print jobs</li>
          <li className="flex items-center gap-1.5"><ShieldCheck className="w-3.5 h-3.5 text-[#087E8B] shrink-0" /> Zero public URLs or unencrypted public storage</li>
          <li className="flex items-center gap-1.5"><ShieldCheck className="w-3.5 h-3.5 text-[#087E8B] shrink-0" /> Every preview and download is audit-logged server-side</li>
          <li className="flex items-center gap-1.5"><ShieldCheck className="w-3.5 h-3.5 text-[#087E8B] shrink-0" /> Access automatically revoked upon job completion/expiry</li>
        </ul>
      </section>

      <UnavailableBanner
        title="Scoped Job-Document Transfer API Pending"
        detail="AAROGEN never weakens report encryption or exposes patient clinical history. Secure time-bound document retrieval awaits /api/v1/printing-partners/job-documents."
        requirement="GET /api/v1/printing-partners/job-documents"
      />

      <EmptyState
        title="No Authorized Print Documents"
        description="Documents explicitly assigned to active print jobs will appear here with retention and expiry status."
      />
    </div>
  );
}
