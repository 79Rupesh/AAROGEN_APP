import { PatientPortalHeader } from "./PatientPortalHeader";
import { ClinicalHistory } from "./ClinicalHistory";

export function PatientMedicalHistoryView() {
  return <div className="space-y-6">
    <PatientPortalHeader title="Medical History" subtitle="Consultations, diagnoses, clinical notes and prescriptions recorded by your doctors." currentPage="Medical History" />
    <ClinicalHistory />
  </div>;
}
