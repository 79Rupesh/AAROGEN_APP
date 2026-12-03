"use client";

import React, { useState } from "react";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";
import { ShieldCheck } from "lucide-react";

const QC_ITEMS = [
  "Paper Quality",
  "Print Clarity",
  "Color Quality",
  "Page Alignment",
  "Page Completeness",
  "Barcode Readability",
];

export function PrintingQualityControlView() {
  const [jobId, setJobId] = useState("");
  const [checked, setChecked] = useState<string[]>([]);
  const [notice, setNotice] = useState<string | null>(null);

  function toggleItem(item: string) {
    setChecked((prev) => (prev.includes(item) ? prev.filter((i) => i !== item) : [...prev, item]));
  }

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    if (!jobId.trim() || checked.length < QC_ITEMS.length) {
      setNotice("Enter a Print Job ID and verify every quality checklist item before recording QC.");
      return;
    }
    setNotice(
      "Print quality checklist validated locally. Immutable QC recording requires POST /api/v1/printing-partners/quality-control."
    );
  }

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Print Quality Control"
        subtitle="Verify print clarity, alignment, page completeness, and barcode readability before dispatch."
        currentPage="Quality Control"
      />

      <UnavailableBanner
        title="Print Quality Control API Pending"
        detail="AAROGEN never marks a print job as Passed QC without an authoritative backend record and timestamp."
        requirement="GET / POST /api/v1/printing-partners/quality-control"
      />

      <form onSubmit={handleValidate} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
          <ShieldCheck className="w-4 h-4 text-[#087E8B]" />
          Quality Inspection Checklist
        </div>
        <input
          type="text"
          required
          value={jobId}
          onChange={(e) => setJobId(e.target.value)}
          placeholder="Print Job ID *"
          className="w-full sm:w-80 px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs"
        />
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5">
          {QC_ITEMS.map((item) => (
            <label key={item} className="p-3 rounded-xl bg-[#F3F8FA] border border-slate-200 flex items-center gap-2 text-xs cursor-pointer">
              <input type="checkbox" checked={checked.includes(item)} onChange={() => toggleItem(item)} />
              <span className="font-semibold text-[#123D50]">{item}</span>
            </label>
          ))}
        </div>
        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Validate QC Checklist
        </button>
      </form>

      <EmptyState
        title="No QC Records Found"
        description="Completed print quality checks and reprint requests will appear here."
      />
    </div>
  );
}
