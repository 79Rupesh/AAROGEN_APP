"use client";

import React, { useMemo, useState } from "react";
import Link from "next/link";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";
import { ShieldCheck, Stethoscope } from "lucide-react";

export function PatientDoctorsView() {
  const { consents, isLoading, error, refresh } = usePatientPortalData({ consents: true });
  const [statusFilter, setStatusFilter] = useState("ALL");

  const doctorRelationships = useMemo(() => {
    return consents.filter((c) => c.requesting_doctor_user_id || c.requesting_doctor_name);
  }, [consents]);

  const filtered = useMemo(() => {
    if (statusFilter === "ALL") return doctorRelationships;
    return doctorRelationships.filter((d) => d.status === statusFilter);
  }, [doctorRelationships, statusFilter]);

  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="My Doctors"
        subtitle="Doctors associated with your AAROGEN consent requests and active record authorizations."
        currentPage="My Doctors"
        actions={
          <Link
            href="/patient/consent"
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold"
          >
            Manage Consent
          </Link>
        }
      />

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-wrap items-center justify-between gap-3">
        <div className="text-xs text-[#647782]">
          Listing a doctor here does not grant record access. Access is strictly governed by active consent grants.
        </div>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-1.5 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
        >
          <option value="ALL">All Relationships</option>
          <option value="ACTIVE">Active Access</option>
          <option value="PENDING">Pending Request</option>
          <option value="EXPIRED">Expired</option>
          <option value="REVOKED">Revoked</option>
          <option value="REJECTED">Rejected</option>
        </select>
      </div>

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load associated doctors" message={error} onRetry={refresh} />
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No Associated Doctors Yet"
          description="When verified doctors request access to your diagnostic records or receive consent, their relationship and verification status will appear here."
          action={
            <Link
              href="/patient/share-records"
              className="inline-flex items-center px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold"
            >
              Share Medical Records
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {filtered.map((doc) => (
            <div key={doc.id} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm hover:shadow-md hover:border-[#087E8B]/40 transition-all space-y-3">
              <div className="flex items-start justify-between gap-3">
                <div className="flex items-center gap-3">
                  <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center shrink-0">
                    <Stethoscope className="w-5 h-5" />
                  </div>
                  <div>
                    <div className="text-sm font-bold text-[#123D50]">
                      {doc.requesting_doctor_name || "Verified Clinician"}
                    </div>
                    <div className="text-xs text-[#647782]">
                      {doc.requesting_doctor_clinic || doc.requesting_lab_name || "Independent Clinic"}
                    </div>
                  </div>
                </div>
                <StatusBadge
                  label={doc.status}
                  tone={doc.status === "ACTIVE" ? "success" : doc.status === "PENDING" ? "warning" : "neutral"}
                />
              </div>

              <div className="flex flex-wrap items-center gap-2 text-xs">
                <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full bg-slate-100 text-[#123D50] font-medium">
                  <ShieldCheck className="w-3.5 h-3.5 text-[#087E8B]" />
                  {doc.requesting_doctor_verified ? "Verified Clinician" : "Verification Pending"}
                </span>
                <span className="text-[#647782]">Scope: {doc.scope}</span>
                <span className="text-[#647782]">
                  Expires: {new Date(doc.expires_at).toLocaleDateString("en-IN")}
                </span>
              </div>

              <div className="pt-2 border-t border-slate-100 flex justify-end">
                <Link
                  href="/patient/consent"
                  className="text-xs font-semibold text-[#087E8B] hover:text-[#0B5F70]"
                >
                  Review Access Details &rarr;
                </Link>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
