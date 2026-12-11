"use client";

import React, { useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { ClinicalHistory } from "@/features/patient/components/ClinicalHistory";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { Stethoscope } from "lucide-react";

export function DoctorConsultationsView() {
  const { patients, overview } = useDoctorPortalData({ patients: true, overview: true });
  const [selectedPatient, setSelectedPatient] = useState("");
  const [complaint, setComplaint] = useState("");
  const [findings, setFindings] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  const [saving, setSaving] = useState(false);
  const [revision, setRevision] = useState(0);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setNotice(null);
    try {
      const res = await apiFetch("/doctors/clinical-entries", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ consent_id: selectedPatient, details: { kind: "Consultation", complaint, findings } }),
      });
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      setNotice("Record saved to the patient’s medical history.");
      setComplaint(""); setFindings("");
      setRevision(v => v + 1);
    } catch (err) { setNotice(err instanceof Error ? err.message : "Unable to save clinical record."); }
    finally { setSaving(false); }
  }

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Consultations"
        subtitle="Manage patient consultations, clinical findings, and follow-up records."
        currentPage="Consultations"
      />

      <p className="rounded-xl bg-teal-50 p-3 text-sm text-teal-900">Recording care requires verified doctor registration and active patient permission.</p>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleSave} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:shadow-md transition-shadow space-y-4">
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
              {patients.filter(p => p.clinical_access).map((p) => (
                <option key={p.consent_id} value={p.consent_id}>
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
            type="submit" disabled={saving || !overview?.is_doctor_verified || !selectedPatient}
            className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
          >
            Save consultation
          </button>
        </form>

        <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-[#123D50]">Consultation History</h2>
          <ClinicalHistory doctor kind="Consultation" revision={revision} />
        </section>
      </div>
    </div>
  );
}
