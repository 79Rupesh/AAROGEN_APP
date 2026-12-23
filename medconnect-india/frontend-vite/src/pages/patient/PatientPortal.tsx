import { Navigate, Route, Routes } from "react-router-dom";
import { PortalShell } from "@/components/layout/PortalShell";
import { PATIENT_NAV_GROUPS } from "@/lib/auth/navigation";
import { PatientDashboardPage } from "./PatientDashboardPage";
import { PatientHealthCardPage } from "./PatientHealthCardPage";
import { PatientProfilePage } from "./PatientProfilePage";
import { PatientTimelinePage } from "./PatientTimelinePage";
import { PatientLabReportsPage } from "./PatientLabReportsPage";
import { PatientDocumentsPage } from "./PatientDocumentsPage";
import { PatientPrescriptionsPage } from "./PatientPrescriptionsPage";
import { PatientAccessHistoryPage, PatientConsentPage } from "./PatientConsentPage";
import { PatientBookingPage } from "./PatientBookingPage";
import { PatientBillingPage } from "./PatientBillingPage";
import { bookingSandbox } from "@/lib/api/appointments";
import { PatientAppointments } from "./PatientAppointments";

export function PatientPortal() {
  return (
    <PortalShell portalTitle="Patient Portal" navGroups={PATIENT_NAV_GROUPS}>
      <Routes>
        <Route index element={<PatientDashboardPage />} />
        <Route path="health-id" element={<PatientHealthCardPage />} />
        <Route path="profile" element={<PatientProfilePage />} />
        <Route path="timeline" element={<PatientTimelinePage />} />
        <Route path="reports" element={<PatientLabReportsPage />} />
        <Route path="prescriptions" element={<PatientPrescriptionsPage />} />
        <Route path="documents" element={<PatientDocumentsPage />} />
        <Route path="booking" element={bookingSandbox ? <PatientAppointments /> : <PatientBookingPage />} />
        <Route path="billing" element={<PatientBillingPage />} />
        <Route path="consent" element={<PatientConsentPage />} />
        <Route path="access-history" element={<PatientAccessHistoryPage />} />
        <Route path="*" element={<Navigate to="/patient" replace />} />
      </Routes>
    </PortalShell>
  );
}
