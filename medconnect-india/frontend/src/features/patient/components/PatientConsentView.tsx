"use client";

import React from "react";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { ManageDoctorAccess } from "@/components/ManageDoctorAccess";

export function PatientConsentView() {
  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="Consent Management"
        subtitle="Approve, reject, or revoke doctor and laboratory access grants with zero-knowledge X25519 key re-wrapping."
        currentPage="Consent Management"
      />
      <ManageDoctorAccess />
    </div>
  );
}
