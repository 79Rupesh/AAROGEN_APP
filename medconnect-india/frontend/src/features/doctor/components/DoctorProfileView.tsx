"use client";

import React, { useEffect, useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { doctorService } from "../services/doctor.service";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { DoctorVaultPanel } from "./DoctorVaultPanel";
import { ErrorState, LoadingSkeleton, StatusBadge, UnavailableBanner, UserAvatar } from "@/components/ui";
import { BadgeCheck, ShieldAlert } from "lucide-react";
import { useAuth } from "@/lib/auth-context";

export function DoctorProfileView() {
  const { user, overview, isLoading, error, refresh } = useDoctorPortalData({ overview: true });
  const { retrySession } = useAuth();
  const [nmc, setNmc] = useState("");
  const [specialization, setSpecialization] = useState("");
  const [clinicName, setClinicName] = useState("");
  const [saving, setSaving] = useState(false);
  const [feedback, setFeedback] = useState<{ type: "success" | "error"; text: string } | null>(null);

  useEffect(() => {
    if (overview) {
      setNmc(overview.nmc_number || "");
      setSpecialization(overview.specialization || "");
      setClinicName(overview.clinic_name || "");
    }
  }, [overview]);

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState title="Unable to load Doctor Profile" message={error} onRetry={refresh} />;

  async function handleSave(e: React.FormEvent) {
    e.preventDefault();
    setFeedback(null);
    if (nmc.trim().length < 4 || specialization.trim().length < 2 || clinicName.trim().length < 2) {
      setFeedback({ type: "error", text: "Please provide valid NMC Registration Number, Specialization, and Clinic Name." });
      return;
    }
    setSaving(true);
    try {
      const res = await doctorService.enrollProfile({
        nmc_number: nmc.trim(),
        specialization: specialization.trim(),
        clinic_name: clinicName.trim(),
      });
      setFeedback({ type: "success", text: res.verification_notice });
      await Promise.all([refresh(), retrySession()]);
    } catch (err: unknown) {
      setFeedback({ type: "error", text: err instanceof Error ? err.message : "Failed to save profile." });
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Doctor Profile"
        subtitle="Manage your professional medical credentials, clinic details, and X25519 encryption key."
        currentPage="My Profile"
      />

      <section className="bg-gradient-to-r from-[#123D50] to-[#087E8B] text-white rounded-2xl p-6 shadow-md flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="ring-4 ring-white/20 rounded-full">
            <UserAvatar name={overview?.full_name || user?.full_name || "Doctor"} />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-lg font-bold">{overview?.full_name || user?.full_name}</h2>
              <StatusBadge
                label={overview?.is_doctor_verified ? "Verified Clinician" : "Unverified"}
                tone={overview?.is_doctor_verified ? "success" : "warning"}
              />
            </div>
            <p className="text-xs text-sky-100 mt-0.5">{overview?.email || user?.email}</p>
          </div>
        </div>
        <div className="text-xs bg-white/10 backdrop-blur-sm px-4 py-2.5 rounded-xl border border-white/20">
          {overview?.is_doctor_verified ? (
            <span className="inline-flex items-center gap-1.5 text-[#DDF4EA] font-semibold">
              <BadgeCheck className="w-4 h-4" /> External NMC/HPR Verified
            </span>
          ) : (
            <span className="inline-flex items-center gap-1.5 text-amber-200 font-semibold">
              <ShieldAlert className="w-4 h-4" /> Editing credentials resets verification status
            </span>
          )}
        </div>
      </section>

      <form onSubmit={handleSave} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <h3 className="text-sm font-bold text-[#123D50]">Professional Credentials</h3>
        <div className="grid grid-cols-1 sm:grid-cols-3 gap-4">
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">NMC / State Council Registration No.</label>
            <input
              type="text"
              required
              minLength={4}
              value={nmc}
              onChange={(e) => setNmc(e.target.value)}
              placeholder="e.g. NMC-MH-2021-4821"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm text-[#172B36]"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Specialization</label>
            <input
              type="text"
              required
              minLength={2}
              value={specialization}
              onChange={(e) => setSpecialization(e.target.value)}
              placeholder="e.g. Internal Medicine"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm text-[#172B36]"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Clinic / Practice Name</label>
            <input
              type="text"
              required
              minLength={2}
              value={clinicName}
              onChange={(e) => setClinicName(e.target.value)}
              placeholder="e.g. AAROGEN Care Clinic"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm text-[#172B36]"
            />
          </div>
        </div>

        {feedback && (
          <div
            className={`p-3.5 rounded-xl text-xs border ${
              feedback.type === "success"
                ? "bg-emerald-50 border-emerald-200 text-emerald-900"
                : "bg-rose-50 border-rose-200 text-rose-900"
            }`}
          >
            {feedback.text}
          </div>
        )}

        <div className="flex justify-end">
          <button
            type="submit"
            disabled={saving}
            className="px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
          >
            {saving ? "Saving..." : "Save & Enroll Credentials"}
          </button>
        </div>
      </form>

      <DoctorVaultPanel overview={overview} onChanged={refresh} />

      <UnavailableBanner
        title="Extended Profile Fields & Photo Upload Pending Backend API"
        detail="Profile photo upload, Qualification, Medical Council, Experience years, and Professional Address fields await dedicated backend profile endpoints."
        requirement="PUT /api/v1/doctors/profile/details & POST /api/v1/doctors/profile/photo"
      />
    </div>
  );
}
