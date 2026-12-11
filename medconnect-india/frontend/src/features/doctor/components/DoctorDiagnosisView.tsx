"use client";

import React, { useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { ClinicalHistory } from "@/features/patient/components/ClinicalHistory";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { FileCheck } from "lucide-react";

export function DoctorDiagnosisView() {
  const { overview, patients } = useDoctorPortalData({ overview: true, patients: true });
  const [patientId, setPatientId] = useState("");
  const [diagnosisName, setDiagnosisName] = useState("");
  const [diagnosisCode, setDiagnosisCode] = useState("");
  const [notes, setNotes] = useState("");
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
        body: JSON.stringify({ consent_id: patientId, details: { kind: "Diagnosis", diagnosis: diagnosisName, code: diagnosisCode, notes } }),
      });
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      setNotice("Record saved to the patient’s medical history.");
      setDiagnosisName(""); setDiagnosisCode(""); setNotes("");
      setRevision(v => v + 1);
    } catch (err) { setNotice(err instanceof Error ? err.message : "Unable to save clinical record."); }
    finally { setSaving(false); }
  }

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Diagnosis"
        subtitle="Explicitly record clinician-authored diagnoses linked to authorized patients."
        currentPage="Diagnosis"
      />

      <p className="rounded-xl bg-teal-50 p-3 text-sm text-teal-900">Recording care requires verified doctor registration and active patient permission.</p>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <form onSubmit={handleSave} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-[#123D50] font-bold text-sm">
            <FileCheck className="w-4 h-4 text-[#087E8B]" />
            Record Diagnosis (Author: {overview?.full_name || "Doctor"})
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Authorized Patient</label>
            <select
              value={patientId}
              onChange={(e) => setPatientId(e.target.value)}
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
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-semibold text-[#123D50] mb-1">Diagnosis Name</label>
              <input
                type="text"
                required
                value={diagnosisName}
                onChange={(e) => setDiagnosisName(e.target.value)}
                placeholder="Explicit clinical diagnosis"
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
              />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#123D50] mb-1">ICD / Code (Optional)</label>
              <input
                type="text"
                value={diagnosisCode}
                onChange={(e) => setDiagnosisCode(e.target.value)}
                placeholder="e.g. E11.9"
                className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Clinical Notes</label>
            <textarea
              rows={2}
              value={notes}
              onChange={(e) => setNotes(e.target.value)}
              placeholder="Supporting clinical context"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
            />
          </div>
          {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}
          <button
            type="submit" disabled={saving || !overview?.is_doctor_verified || !patientId}
            className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
          >
            Save diagnosis
          </button>
        </form>

        <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-[#123D50]">Diagnosis History</h2>
          <ClinicalHistory doctor kind="Diagnosis" revision={revision} />
        </section>
      </div>
    </div>
  );
}
