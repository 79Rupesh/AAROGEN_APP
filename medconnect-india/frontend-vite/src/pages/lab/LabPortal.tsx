import React from "react";
import { Navigate, Route, Routes } from "react-router-dom";
import { PortalShell } from "@/components/layout/PortalShell";
import { Card } from "@/components/ui/Card";
import { ErrorState } from "@/components/ui/States";
import { getLabNavGroups } from "@/lib/auth/navigation";
import { BranchAdminDashboardPage } from "./BranchAdminDashboardPage";
import { LabGovernancePage } from "./LabGovernancePage";
import { LabOwnerDashboardPage } from "./LabOwnerDashboardPage";
import { PathologistDashboardPage } from "./PathologistDashboardPage";
import { ReceptionistDashboardPage } from "./ReceptionistDashboardPage";
import { TechnicianDashboardPage } from "./TechnicianDashboardPage";
import { useActiveLab } from "./labUtils";
import { bookingSandbox } from "@/lib/api/appointments";
import { AppointmentDesk } from "./AppointmentDesk";
import { QualityPolicies } from "./QualityPolicies";
import { AssignedClinicalWork } from "./AssignedClinicalWork";
import { ClinicalAdministration } from "./ClinicalAdministration";
import { LabFinancePage } from "./LabFinancePage";

function LabRoleGuard({
  allowed,
  children,
}: {
  allowed: string[];
  children: React.ReactNode;
}) {
  const { role } = useActiveLab();
  if (!role || !allowed.includes(role)) {
    return (
      <Card title="Insufficient Laboratory Role">
        <ErrorState
          statusCode={403}
          message={`Your laboratory role (${role || "UNASSIGNED"}) is not authorized for this module.`}
        />
      </Card>
    );
  }
  return <>{children}</>;
}

function LabRoleHome() {
  const { role, membership } = useActiveLab();
  if (!membership) {
    return (
      <Card title="No Active Laboratory Membership">
        <ErrorState
          statusCode={403}
          message="An active laboratory membership is required to access the Laboratory Portal."
        />
      </Card>
    );
  }

  switch (role) {
    case "LAB_ADMIN":
      return <LabOwnerDashboardPage />;
    case "BRANCH_ADMIN":
      return <BranchAdminDashboardPage />;
    case "RECEPTIONIST":
      return <ReceptionistDashboardPage section="desk" />;
    case "TECHNICIAN":
    case "PHLEBOTOMIST":
      return <TechnicianDashboardPage section="workbench" />;
    case "PATHOLOGIST":
      return <PathologistDashboardPage />;
    default:
      return (
        <Card title="Unknown Laboratory Role">
          <ErrorState statusCode={403} message={`Unsupported role: ${role}`} />
        </Card>
      );
  }
}

import { DoctorVerification } from "../doctor/DoctorVerification";

export function LabPortal() {
  const { role, labId } = useActiveLab();
  if (bookingSandbox && ["LAB_ADMIN","BRANCH_ADMIN","RECEPTIONIST","PATHOLOGIST","TECHNICIAN","PHLEBOTOMIST"].includes(role)) {
    const clinical=["PATHOLOGIST","TECHNICIAN","PHLEBOTOMIST"].includes(role);
    return <PortalShell portalTitle="Laboratory Portal" navGroups={[{title:"Laboratory",items:[{label:clinical?"Assigned work":"Branch appointments",href:"/lab/intake"},
      {label:"Quality policies",href:"/lab/quality-policies"},
      ...(!clinical ? [{label:"Finance", href:"/lab/finance"}] : []),
      ...(["LAB_ADMIN","BRANCH_ADMIN"].includes(role)?[{label:"Clinical administration",href:"/lab/clinical-administration"}]:[])]}]}>
      <DoctorVerification laboratory><Routes><Route path="quality-policies" element={<QualityPolicies lab={labId} />} />
        <Route path="clinical-administration" element={<LabRoleGuard allowed={["LAB_ADMIN","BRANCH_ADMIN"]}><ClinicalAdministration lab={labId}/></LabRoleGuard>} />
        <Route path="finance" element={<LabRoleGuard allowed={["LAB_ADMIN","BRANCH_ADMIN","RECEPTIONIST"]}>
          <LabFinancePage key={labId}/>
        </LabRoleGuard>} />
        <Route path="*" element={clinical ? <AssignedClinicalWork/> : <AppointmentDesk />} /></Routes></DoctorVerification>
    </PortalShell>;
  }

  return (
    <PortalShell portalTitle="Laboratory Portal" navGroups={getLabNavGroups(role)}>
      <Routes>
        <Route index element={<LabRoleHome />} />
        <Route
          path="governance"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "BRANCH_ADMIN"]}>
              <LabGovernancePage key="governance" section="governance" />
            </LabRoleGuard>
          }
        />
        <Route
          path="catalog"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "BRANCH_ADMIN"]}>
              <LabGovernancePage key="catalog" section="catalog" />
            </LabRoleGuard>
          }
        />
        <Route
          path="inventory"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "BRANCH_ADMIN"]}>
              <LabGovernancePage key="inventory" section="inventory" />
            </LabRoleGuard>
          }
        />
        <Route
          path="audit"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "BRANCH_ADMIN"]}>
              <LabGovernancePage key="audit" section="audit" />
            </LabRoleGuard>
          }
        />
        <Route
          path="intake"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "BRANCH_ADMIN", "RECEPTIONIST"]}>
              <ReceptionistDashboardPage key="intake" section="intake" />
            </LabRoleGuard>
          }
        />
        <Route
          path="orders"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "BRANCH_ADMIN", "RECEPTIONIST"]}>
              {role === "BRANCH_ADMIN" ? (
                <BranchAdminDashboardPage />
              ) : (
                <ReceptionistDashboardPage key="orders" section="orders" />
              )}
            </LabRoleGuard>
          }
        />
        <Route
          path="collection"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "BRANCH_ADMIN", "TECHNICIAN", "PHLEBOTOMIST"]}>
              <TechnicianDashboardPage key="collection" section="collection" />
            </LabRoleGuard>
          }
        />
        <Route
          path="worklist"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "BRANCH_ADMIN", "TECHNICIAN", "PHLEBOTOMIST"]}>
              <TechnicianDashboardPage key="worklist" section="worklist" />
            </LabRoleGuard>
          }
        />
        <Route
          path="qc"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "BRANCH_ADMIN", "TECHNICIAN", "PHLEBOTOMIST"]}>
              <TechnicianDashboardPage key="qc" section="qc" />
            </LabRoleGuard>
          }
        />
        <Route
          path="verification"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "PATHOLOGIST"]}>
              <PathologistDashboardPage />
            </LabRoleGuard>
          }
        />
        <Route
          path="finance"
          element={
            <LabRoleGuard allowed={["LAB_ADMIN", "BRANCH_ADMIN", "RECEPTIONIST"]}>
              <LabFinancePage key={labId}/>
            </LabRoleGuard>
          }
        />
        <Route path="*" element={<Navigate to="/lab" replace />} />
      </Routes>
    </PortalShell>
  );
}
