"use client";

import React from "react";
import Link from "next/link";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { ErrorState, LoadingSkeleton, StatusBadge, UnavailableBanner } from "@/components/ui";
import { BadgeCheck, ShieldAlert } from "lucide-react";

export function DoctorVerificationView() {
  const { overview, isLoading, error, refresh } = useDoctorPortalData({ overview: true });

  if (isLoading) return <LoadingSkeleton rows={4} />;
  if (error) return <ErrorState title="Unable to load verification status" message={error} onRetry={refresh} />;

  const statusLabel = overview?.is_doctor_verified
    ? "Verified"
    : overview?.nmc_number
    ? "Pending External Verification"
    : "Not Submitted";

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Doctor Verification"
        subtitle="Authoritative medical registration verification status from the AAROGEN backend."
        currentPage="Verification"
        actions={
          <Link
            href="/dashboard/doctor/profile"
            className="px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold"
          >
            Update NMC Credentials
          </Link>
        }
      />

      <section className="bg-gradient-to-br from-white to-[#F3F8FA] rounded-2xl border border-slate-200 border-t-4 border-t-[#087E8B] p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between flex-wrap gap-3">
          <div className="flex items-center gap-3">
            <span className="w-11 h-11 rounded-2xl bg-gradient-to-br from-[#123D50] to-[#087E8B] text-white flex items-center justify-center shadow-sm">
              {overview?.is_doctor_verified ? <BadgeCheck className="w-5 h-5" /> : <ShieldAlert className="w-5 h-5 text-amber-200" />}
            </span>
            <div>
              <h2 className="text-sm font-bold text-[#123D50]">Current Verification State</h2>
              <p className="text-xs text-[#647782]">
                Doctors cannot self-verify. An independent administrator reviews your registration against NMC or HPR records.
              </p>
            </div>
          </div>
          <StatusBadge label={statusLabel} tone={overview?.is_doctor_verified ? "success" : "warning"} />
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-3 border-t border-slate-100 text-xs">
          <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
            <div className="text-[#647782]">Medical Registration No.</div>
            <div className="font-mono font-bold text-[#123D50] mt-1">{overview?.nmc_number || "Not submitted"}</div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
            <div className="text-[#647782]">Specialization</div>
            <div className="font-bold text-[#123D50] mt-1">{overview?.specialization || "Not submitted"}</div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
            <div className="text-[#647782]">Clinic / Practice</div>
            <div className="font-bold text-[#123D50] mt-1">{overview?.clinic_name || "Not submitted"}</div>
          </div>
        </div>
      </section>

      <UnavailableBanner
        title="Document Upload & Verification History Pending Backend API"
        detail="Uploading medical registration certificates, previewing submitted files, viewing rejection reasons, and resubmission workflows require dedicated backend verification-document endpoints."
        requirement="POST /api/v1/doctors/verification/documents & GET /api/v1/doctors/verification/status"
      />
    </div>
  );
}
