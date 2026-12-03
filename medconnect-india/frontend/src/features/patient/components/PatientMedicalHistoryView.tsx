"use client";

import React from "react";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { EmptyState, UnavailableBanner } from "@/components/ui";
import { ClipboardList, HeartPulse, Pill, ShieldAlert, Stethoscope } from "lucide-react";

const SECTIONS = [
  {
    key: "diagnoses",
    title: "Previous Diagnoses",
    icon: ClipboardList,
    emptyTitle: "No Recorded Diagnoses",
    emptyDescription: "Clinician-recorded diagnoses will appear here once clinical EMR records are connected. Lab results are never auto-interpreted as diagnoses.",
  },
  {
    key: "allergies",
    title: "Allergies",
    icon: ShieldAlert,
    emptyTitle: "No Recorded Allergies",
    emptyDescription: "Verified allergy records and severity details from your treating physicians will be shown here.",
  },
  {
    key: "conditions",
    title: "Medical Conditions",
    icon: HeartPulse,
    emptyTitle: "No Recorded Medical Conditions",
    emptyDescription: "Active and historical clinical conditions documented by authorized doctors will appear here.",
  },
  {
    key: "prescriptions",
    title: "Prescriptions",
    icon: Pill,
    emptyTitle: "No Recorded Prescriptions",
    emptyDescription: "Digital prescriptions issued by verified doctors will appear here with medication details.",
  },
  {
    key: "consultations",
    title: "Previous Consultations",
    icon: Stethoscope,
    emptyTitle: "No Recorded Consultations",
    emptyDescription: "Consultation summaries and patient-accessible clinician notes will appear here.",
  },
];

export function PatientMedicalHistoryView() {
  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="Medical History"
        subtitle="Organized clinical history including diagnoses, allergies, conditions, prescriptions, and consultations."
        currentPage="Medical History"
      />

      <UnavailableBanner
        title="Clinical Medical History Endpoint Not Yet Connected"
        detail="AAROGEN never fabricates diagnoses, allergies, prescriptions, or medical advice. Your laboratory test history is separate under Test History, while clinical EMR sections await backend integration."
        requirement="GET /api/v1/patients/me/medical-history"
      />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {SECTIONS.map((sec) => {
          const Icon = sec.icon;
          return (
            <section key={sec.key} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm hover:shadow-md transition-shadow space-y-4">
              <div className="flex items-center gap-2.5 text-[#123D50]">
                <span className="w-8 h-8 rounded-xl bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center">
                  <Icon className="w-4 h-4" />
                </span>
                <h2 className="text-sm font-bold">{sec.title}</h2>
              </div>
              <EmptyState title={sec.emptyTitle} description={sec.emptyDescription} />
            </section>
          );
        })}
      </div>
    </div>
  );
}
