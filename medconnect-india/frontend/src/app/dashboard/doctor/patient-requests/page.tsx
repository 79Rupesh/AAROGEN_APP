import React, { Suspense } from "react";
import { DoctorPatientRequestsView } from "@/features/doctor/components/DoctorPatientRequestsView";
import { LoadingSkeleton } from "@/components/ui";

export default function DoctorPatientRequestsPage() {
  return (
    <Suspense fallback={<LoadingSkeleton rows={4} />}>
      <DoctorPatientRequestsView />
    </Suspense>
  );
}
