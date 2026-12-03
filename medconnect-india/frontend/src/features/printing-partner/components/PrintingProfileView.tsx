"use client";

import React, { useState } from "react";
import { useAuth } from "@/lib/auth-context";
import { PrintingModuleHeader } from "./PrintingModuleHeader";
import { StatusBadge, UnavailableBanner } from "@/components/ui";
import { Building2, ShieldAlert } from "lucide-react";

export function PrintingProfileView() {
  const { user } = useAuth();
  const [companyName, setCompanyName] = useState("");
  const [gstin, setGstin] = useState("");
  const [technologies, setTechnologies] = useState("");
  const [paperSizes, setPaperSizes] = useState("A4, A5, Thermal Barcode Labels");
  const [docError, setDocError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  function handleDocCheck(e: React.ChangeEvent<HTMLInputElement>) {
    setDocError(null);
    const file = e.target.files?.[0];
    if (!file) return;
    if (!["application/pdf", "image/png", "image/jpeg"].includes(file.type)) {
      setDocError("Only PDF, PNG, or JPEG business verification documents are allowed.");
      return;
    }
    if (file.size > 5 * 1024 * 1024) {
      setDocError("Document exceeds the 5 MB security limit.");
    }
  }

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    if (gstin && !/^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z]{1}[1-9A-Z]{1}Z[0-9A-Z]{1}$/.test(gstin.trim().toUpperCase())) {
      setNotice("GSTIN format is invalid (expected 15-character Indian GSTIN).");
      return;
    }
    setNotice(
      "Business profile validated locally. Saving and verification require PUT /api/v1/printing-partners/profile."
    );
  }

  return (
    <div className="space-y-6">
      <PrintingModuleHeader
        title="Business Profile Management"
        subtitle="Manage printing facility details, supported technologies, paper sizes, and verification documents."
        currentPage="Business Profile"
        actions={<StatusBadge label="Verification: Pending Backend" tone="warning" />}
      />

      <UnavailableBanner
        title="Printing Partner Profile & Document Upload APIs Pending"
        detail="Printing Partners cannot mark themselves as verified. Profile persistence and business document review require backend endpoints."
        requirement="GET / PUT /api/v1/printing-partners/profile"
      />

      <form onSubmit={handleValidate} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <Building2 className="w-4 h-4 text-[#087E8B]" />
            Facility &amp; Registration Information
          </div>
          <span className="text-xs text-[#647782]">Account: {user?.email}</span>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <input
            type="text"
            required
            value={companyName}
            onChange={(e) => setCompanyName(e.target.value)}
            placeholder="Printing Business Name *"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="text"
            value={gstin}
            onChange={(e) => setGstin(e.target.value)}
            placeholder="GSTIN (Optional)"
            className="px-3 py-2 rounded-xl border border-slate-300 font-mono text-xs uppercase"
          />
          <input
            type="text"
            value={technologies}
            onChange={(e) => setTechnologies(e.target.value)}
            placeholder="Printing Technologies (Laser, Thermal, Offset)"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <input
            type="text"
            value={paperSizes}
            onChange={(e) => setPaperSizes(e.target.value)}
            placeholder="Supported Paper Sizes"
            className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-[#123D50] mb-1">
              Supporting Business Document (PDF/PNG/JPEG, max 5 MB)
            </label>
            <input type="file" accept=".pdf,.png,.jpg,.jpeg" onChange={handleDocCheck} className="text-xs" />
            {docError && (
              <p className="text-xs text-rose-700 mt-1 flex items-center gap-1">
                <ShieldAlert className="w-3.5 h-3.5" /> {docError}
              </p>
            )}
          </div>
        </div>

        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Validate Facility Profile
        </button>
      </form>
    </div>
  );
}
