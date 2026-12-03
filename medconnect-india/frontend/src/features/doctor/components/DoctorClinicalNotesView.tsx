"use client";

import React, { useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";
import { ClipboardList } from "lucide-react";

export function DoctorClinicalNotesView() {
  const { patients } = useDoctorPortalData();
  const [patientId, setPatientId] = useState("");
  const [assessment, setAssessment] = useState("");
  const [advice, setAdvice] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  function handleValidate(e: React.FormEvent) {
    e.preventDefault();
    setNotice(
      "Clinical note validated locally. Saving requires the backend clinical-notes endpoint (POST /api/v1/doctors/clinical-notes)."
    );
  }

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Clinical Notes"
        subtitle="Record structured clinical observations, assessment, and patient advice."
        currentPage="Clinical Notes"
      />

      <UnavailableBanner
        title="Clinical Notes API Not Yet Connected"
        detail="Lab values are never automatically converted into clinical notes or diagnoses. Authoritative note persistence awaits backend clinical-notes endpoints."
        requirement="GET /api/v1/doctors/clinical-notes & POST /api/v1/doctors/clinical-notes"
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleValidate} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-[#123D50] font-bold text-sm">
            <ClipboardList className="w-4 h-4 text-[#087E8B]" />
            Create Clinical Note
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Authorized Patient</label>
            <select
              value={patientId}
              onChange={(e) => setPatientId(e.target.value)}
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
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Clinical Assessment</label>
            <textarea
              rows={3}
              required
              value={assessment}
              onChange={(e) => setAssessment(e.target.value)}
              placeholder="Doctor's clinical assessment"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Advice &amp; Follow-up</label>
            <textarea
              rows={2}
              value={advice}
              onChange={(e) => setAdvice(e.target.value)}
              placeholder="Follow-up instructions"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
            />
          </div>
          {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
          >
            Validate Clinical Note
          </button>
        </form>

        <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-[#123D50]">Note History</h2>
          <EmptyState
            title="No Recorded Clinical Notes"
            description="Persisted clinical notes authored by you will appear here with timestamps."
          />
        </section>
      </div>
    </div>
  );
}
