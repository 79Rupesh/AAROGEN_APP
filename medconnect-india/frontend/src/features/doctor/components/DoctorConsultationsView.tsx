"use client";

import React, { useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";
import { Stethoscope } from "lucide-react";

export function DoctorConsultationsView() {
  const { patients } = useDoctorPortalData();
  const [selectedPatient, setSelectedPatient] = useState("");
  const [complaint, setComplaint] = useState("");
  const [findings, setFindings] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    setNotice(
      "Consultation form validated locally, but cannot be persisted because the backend consultation API (POST /api/v1/doctors/consultations) is not yet implemented."
    );
  }

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Consultations"
        subtitle="Manage patient consultations, clinical findings, and follow-up records."
        currentPage="Consultations"
      />

      <UnavailableBanner
        title="Consultations Backend API Not Yet Connected"
        detail="AAROGEN does not fabricate consultations or fake saves. Below is the structured consultation workflow ready for backend clinical endpoint integration."
        requirement="GET /api/v1/doctors/consultations & POST /api/v1/doctors/consultations"
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleValidate} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:shadow-md transition-shadow space-y-4">
          <div className="flex items-center gap-2.5 text-[#123D50] font-bold text-sm">
            <span className="w-8 h-8 rounded-xl bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center">
              <Stethoscope className="w-4 h-4" />
            </span>
            New Consultation Entry
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Authorized Patient</label>
            <select
              value={selectedPatient}
              onChange={(e) => setSelectedPatient(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
            >
              <option value="">Select authorized patient...</option>
              {patients.map((p) => (
                <option key={p.consent_id} value={p.global_patient_id}>
                  {p.full_name} ({p.permanent_patient_id})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Chief Complaint</label>
            <input
              type="text"
              required
              value={complaint}
              onChange={(e) => setComplaint(e.target.value)}
              placeholder="Primary reason for consultation"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Examination Findings</label>
            <textarea
              rows={3}
              required
              value={findings}
              onChange={(e) => setFindings(e.target.value)}
              placeholder="Clinical observations and examination summary"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
            />
          </div>
          {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
          >
            Validate Consultation Form
          </button>
        </form>

        <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-[#123D50]">Consultation History</h2>
          <EmptyState
            title="No Recorded Consultations"
            description="Persisted patient consultations will appear here once the clinical consultation endpoint is available."
          />
        </section>
      </div>
    </div>
  );
}
