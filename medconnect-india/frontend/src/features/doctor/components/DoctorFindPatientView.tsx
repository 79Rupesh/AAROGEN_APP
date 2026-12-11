"use client";

import React, { useState } from "react";
import Link from "next/link";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { StatusBadge, UnavailableBanner } from "@/components/ui";
import { Search, ShieldCheck } from "lucide-react";

export function DoctorFindPatientView() {
  const { patients, requests } = useDoctorPortalData({ patients: true, requests: true });
  const [healthId, setHealthId] = useState("");
  const [searchedId, setSearchedId] = useState<string | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);

  function handleSearch(e: React.FormEvent) {
    e.preventDefault();
    setValidationError(null);
    const normalized = healthId.trim().toUpperCase();
    if (!/^[0-9]{14}$/.test(normalized)) {
      setValidationError("Enter the 14-digit Health ID printed on the current card.");
      setSearchedId(null);
      return;
    }
    setSearchedId(normalized);
  }

  const matchedPatient = searchedId
    ? patients.find((p) => p.permanent_patient_id.toUpperCase() === searchedId)
    : null;
  const matchedRequest = searchedId
    ? requests.find((r) => r.permanent_patient_id.toUpperCase() === searchedId)
    : null;

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Find Patient"
        subtitle="Verify an existing patient relationship or initiate a consent-governed Health ID request."
        currentPage="Find Patient"
      />

      <UnavailableBanner
        title="Pre-Consent Patient Directory Lookup Disabled by Privacy Design"
        detail="To prevent unauthorized patient enumeration, AAROGEN does not expose unconsented patient identities via a public search endpoint. Below, you can check your existing authorized/requested relationships or submit a consent request directly."
        requirement="GET /api/v1/doctors/patients/search (optional privacy-filtered lookup)"
      />

      <form onSubmit={handleSearch} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <label className="block text-xs font-bold uppercase tracking-wider text-[#123D50]">
          Permanent Patient Health ID
        </label>
        <div className="flex flex-col sm:flex-row gap-3">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
            <input
              type="text"
              value={healthId}
              onChange={(e) => setHealthId(e.target.value)}
              placeholder="14-digit Health ID"
              className="w-full pl-9 pr-3 py-2.5 rounded-xl border border-slate-300 font-mono text-sm text-[#172B36]"
            />
          </div>
          <button
            type="submit"
            className="px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold"
          >
            Check Relationship
          </button>
        </div>
        {validationError && <p className="text-xs text-rose-700 font-medium">{validationError}</p>}
      </form>

      {searchedId && (
        <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between flex-wrap gap-2">
            <div className="text-sm font-bold text-[#123D50]">
              Lookup Result for <code className="font-mono">{searchedId}</code>
            </div>
            <StatusBadge
              label={matchedPatient ? "Active Consent" : matchedRequest ? matchedRequest.status : "No Active Grant"}
              tone={matchedPatient ? "success" : matchedRequest ? "warning" : "neutral"}
            />
          </div>

          {matchedPatient ? (
            <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-xs space-y-1.5">
              <div className="font-bold text-emerald-950 flex items-center gap-1.5">
                <ShieldCheck className="w-4 h-4 text-emerald-700" />
                Authorized Patient: {matchedPatient.full_name}
              </div>
              <div className="text-emerald-900">
                Lab: {matchedPatient.disclosing_lab_name} &bull; Scope: {matchedPatient.scope}
              </div>
              <Link href="/dashboard/doctor/reports" className="inline-block font-semibold text-[#087E8B] pt-1">
                Open Authorized Reports &rarr;
              </Link>
            </div>
          ) : matchedRequest ? (
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs space-y-1.5">
              <div className="font-bold text-amber-950">Existing Consent Request Found</div>
              <div className="text-amber-900">
                Status: {matchedRequest.status} &bull; Lab: {matchedRequest.disclosing_lab_name}
              </div>
              <Link href="/dashboard/doctor/patient-requests" className="inline-block font-semibold text-[#087E8B] pt-1">
                Manage Request &rarr;
              </Link>
            </div>
          ) : (
            <div className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 text-xs space-y-2">
              <p className="text-[#647782]">
                No existing consent grant found in your roster for this Health ID. Private records remain hidden until the patient approves a consent request.
              </p>
              <Link
                href={`/dashboard/doctor/patient-requests?pid=${encodeURIComponent(searchedId)}`}
                className="inline-flex items-center px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white font-semibold"
              >
                Request Access for {searchedId}
              </Link>
            </div>
          )}
        </section>
      )}
    </div>
  );
}
