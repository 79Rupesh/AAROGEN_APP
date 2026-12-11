"use client";

import React, { useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { ClinicalHistory } from "@/features/patient/components/ClinicalHistory";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { FileSignature, Plus, Trash2 } from "lucide-react";

interface MedicineItem {
  name: string;
  strength: string;
  dosage: string;
  frequency: string;
  duration: string;
  instructions: string;
}

const EMPTY_MED: MedicineItem = {
  name: "",
  strength: "",
  dosage: "",
  frequency: "",
  duration: "",
  instructions: "",
};

export function DoctorPrescriptionsView() {
  const { patients, overview } = useDoctorPortalData({ patients: true, overview: true });
  const [patientId, setPatientId] = useState("");
  const [medicines, setMedicines] = useState<MedicineItem[]>([{ ...EMPTY_MED }]);
  const [advice, setAdvice] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  function addMedicineRow() {
    setMedicines((prev) => [...prev, { ...EMPTY_MED }]);
  }

  function removeMedicineRow(idx: number) {
    setMedicines((prev) => prev.filter((_, i) => i !== idx));
  }

  function updateMedicine(idx: number, field: keyof MedicineItem, value: string) {
    setMedicines((prev) => prev.map((m, i) => (i === idx ? { ...m, [field]: value } : m)));
  }

  const [saving, setSaving] = useState(false);
  const [revision, setRevision] = useState(0);

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    if (!patientId) {
      setNotice("Please select an authorized patient first.");
      return;
    }
    const invalid = medicines.some((m) => !m.name.trim() || !m.dosage.trim() || !m.frequency.trim() || !m.duration.trim());
    if (invalid) {
      setNotice("Please fill Medicine Name, Dosage, Frequency, and Duration for every row.");
      return;
    }
    setSaving(true);
    setNotice(null);
    try {
      const res = await apiFetch("/doctors/clinical-entries", {
        method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ consent_id: patientId, details: { kind: "Prescription", medicines, advice } }),
      });
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      setNotice("Record saved to the patient’s medical history.");
      setMedicines([{ ...EMPTY_MED }]); setAdvice("");
      setRevision(v => v + 1);
    } catch (err) { setNotice(err instanceof Error ? err.message : "Unable to save clinical record."); }
    finally { setSaving(false); }
  }

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Prescriptions"
        subtitle="Create structured medication prescriptions for authorized patients."
        currentPage="Prescriptions"
      />

      <p className="rounded-xl bg-teal-50 p-3 text-sm text-teal-900">Recording care requires verified doctor registration and active patient permission.</p>

      <form onSubmit={handleSave} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm hover:shadow-md transition-shadow space-y-5">
        <div className="flex items-center justify-between flex-wrap gap-2">
          <div className="flex items-center gap-2.5 text-sm font-bold text-[#123D50]">
            <span className="w-8 h-8 rounded-xl bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center">
              <FileSignature className="w-4 h-4" />
            </span>
            New Prescription Builder
          </div>
          <button
            type="button"
            onClick={addMedicineRow}
            className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg bg-[#F3F8FA] hover:bg-[#E1EEF4] border border-slate-200 text-xs font-semibold text-[#123D50]"
          >
            <Plus className="w-3.5 h-3.5" />
            Add Medicine
          </button>
        </div>

        <div>
          <label className="block text-xs font-semibold text-[#123D50] mb-1">Authorized Patient</label>
          <select
            value={patientId}
            onChange={(e) => setPatientId(e.target.value)}
            className="w-full sm:w-96 px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
          >
            <option value="">Select authorized patient...</option>
            {patients.filter(p => p.clinical_access).map((p) => (
              <option key={p.consent_id} value={p.consent_id}>
                {p.full_name} ({p.permanent_patient_id})
              </option>
            ))}
          </select>
        </div>

        <div className="space-y-3">
          {medicines.map((med, idx) => (
            <div key={idx} className="p-4 rounded-xl bg-[#F3F8FA] border border-slate-200 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-6 gap-3">
              <input
                type="text"
                placeholder="Medicine name *"
                value={med.name}
                onChange={(e) => updateMedicine(idx, "name", e.target.value)}
                className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-xs"
              />
              <input
                type="text"
                placeholder="Strength (e.g. 500mg)"
                value={med.strength}
                onChange={(e) => updateMedicine(idx, "strength", e.target.value)}
                className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-xs"
              />
              <input
                type="text"
                placeholder="Dosage (e.g. 1 tab) *"
                value={med.dosage}
                onChange={(e) => updateMedicine(idx, "dosage", e.target.value)}
                className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-xs"
              />
              <input
                type="text"
                placeholder="Frequency (e.g. BD) *"
                value={med.frequency}
                onChange={(e) => updateMedicine(idx, "frequency", e.target.value)}
                className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-xs"
              />
              <input
                type="text"
                placeholder="Duration (e.g. 5 days) *"
                value={med.duration}
                onChange={(e) => updateMedicine(idx, "duration", e.target.value)}
                className="px-3 py-2 rounded-lg border border-slate-300 bg-white text-xs"
              />
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Instructions"
                  value={med.instructions}
                  onChange={(e) => updateMedicine(idx, "instructions", e.target.value)}
                  className="flex-1 px-3 py-2 rounded-lg border border-slate-300 bg-white text-xs min-w-0"
                />
                {medicines.length > 1 && (
                  <button
                    type="button"
                    aria-label="Remove medicine row"
                    onClick={() => removeMedicineRow(idx)}
                    className="p-2 rounded-lg bg-rose-50 text-rose-700 hover:bg-rose-100"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </button>
                )}
              </div>
            </div>
          ))}
        </div>

        <div>
          <label className="block text-xs font-semibold text-[#123D50] mb-1">Advice &amp; Follow-up</label>
          <textarea
            rows={2}
            value={advice}
            onChange={(e) => setAdvice(e.target.value)}
            placeholder="Dietary, hydration, or follow-up instructions"
            className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
          />
        </div>

        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}

        <button
          type="submit" disabled={saving || !overview?.is_doctor_verified || !patientId}
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Save prescription
        </button>
      </form>

      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <h2 className="text-sm font-bold text-[#123D50]">Prescription History</h2>
        <ClinicalHistory doctor kind="Prescription" revision={revision} />
      </section>
    </div>
  );
}
