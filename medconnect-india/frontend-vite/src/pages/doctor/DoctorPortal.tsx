import { Navigate, Route, Routes } from "react-router-dom";
import { PortalShell } from "@/components/layout/PortalShell";
import { DOCTOR_NAV_GROUPS } from "@/lib/auth/navigation";
import { DoctorDashboardPage } from "./DoctorDashboardPage";
import { DoctorPatientsPage } from "./DoctorPatientsPage";
import { DoctorConsentPage } from "./DoctorConsentPage";
import { DoctorRecordsPage } from "./DoctorRecordsPage";
import { DoctorClinicalEntryPage } from "./DoctorClinicalEntryPage";
import { DoctorOrdersPage } from "./DoctorOrdersPage";
import { DoctorReportsPage } from "./DoctorReportsPage";
import { DoctorSettingsPage } from "./DoctorSettingsPage";
import { DoctorAppointmentsPage } from "./DoctorAppointmentsPage";

import { DoctorVerification } from "./DoctorVerification";

export function DoctorPortal() {
  return (
    <PortalShell portalTitle="Doctor Portal" navGroups={DOCTOR_NAV_GROUPS}>
      <DoctorVerification><Routes>
        <Route index element={<DoctorDashboardPage />} />
        <Route path="patients" element={<DoctorPatientsPage />} />
        <Route path="consent" element={<DoctorConsentPage />} />
        <Route path="records" element={<DoctorRecordsPage />} />
        <Route
          path="consultations"
          element={<DoctorClinicalEntryPage key="consultations" mode="consultations" />}
        />
        <Route
          path="notes"
          element={<DoctorClinicalEntryPage key="notes" mode="notes" />}
        />
        <Route
          path="prescriptions"
          element={<DoctorClinicalEntryPage key="prescriptions" mode="prescriptions" />}
        />
        <Route path="orders" element={<DoctorOrdersPage />} />
        <Route path="appointments" element={<DoctorAppointmentsPage />} />
        <Route path="reports" element={<DoctorReportsPage />} />
        <Route path="settings" element={<DoctorSettingsPage />} />
        <Route path="*" element={<Navigate to="/doctor" replace />} />
      </Routes></DoctorVerification>
    </PortalShell>
  );
}
