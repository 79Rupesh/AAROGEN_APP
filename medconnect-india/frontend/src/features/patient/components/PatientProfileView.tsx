"use client";

import React, { useEffect, useState } from "react";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { LoadingSkeleton, StatusBadge, UserAvatar } from "@/components/ui";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { ShieldCheck } from "lucide-react";

export function PatientProfileView() {
  const { user, card, isLoading } = usePatientPortalData({ card: true });
  const [formState, setFormState] = useState({
    dob: "",
    gender: "",
    address: "",
    emergencyContact: "",
  });
  const [validationError, setValidationError] = useState<string | null>(null);

  const [ready, setReady] = useState(false);
  const [saving, setSaving] = useState(false);
  const [saved, setSaved] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let current = true;
    setReady(false);
    setSaved(false);
    setValidationError(null);
    if (!user) return;
    (async () => {
      const res = await apiFetch("/patients/me/profile");
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      const data = await res.json();
      if (current) {
        setFormState({ dob: data.dob ?? "", gender: data.gender ?? "", address: data.address, emergencyContact: data.emergency_contact });
        setReady(true);
      }
    })().catch((err: Error) => { if (current) setValidationError(err.message); });
    return () => { current = false; };
  }, [user, attempt]);

  if (isLoading) {
    return <LoadingSkeleton rows={5} />;
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setSaving(true);
    setSaved(false);
    setValidationError(null);
    try {
      const res = await apiFetch("/patients/me/profile", {
        method: "PUT", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ dob: formState.dob || null, gender: formState.gender || null,
          address: formState.address.trim(), emergency_contact: formState.emergencyContact.trim() }),
      });
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      setSaved(true);
    } catch (err) {
      setValidationError(err instanceof Error ? err.message : "Unable to save profile.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="My Profile"
        subtitle="View your verified AAROGEN identity details and personal profile settings."
        currentPage="My Profile"
      />

      {/* Identity Overview */}
      <section className="bg-gradient-to-r from-[#123D50] to-[#087E8B] text-white rounded-2xl p-6 shadow-md flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-4">
          <div className="ring-4 ring-white/20 rounded-full">
            <UserAvatar name={user?.full_name || "Patient"} />
          </div>
          <div>
            <div className="flex items-center gap-2 flex-wrap">
              <h2 className="text-lg font-bold">{user?.full_name || "Authenticated Patient"}</h2>
              <StatusBadge
                label={card?.permanent_patient_id ? "Health ID active" : "Health ID pending"}
                tone={card?.permanent_patient_id ? "success" : "warning"}
              />
            </div>
            <p className="text-xs text-sky-100 mt-0.5">{user?.email}</p>
          </div>
        </div>
        <div className="text-xs text-sky-100 space-y-1 bg-white/10 backdrop-blur-sm px-4 py-3 rounded-xl border border-white/20">
          <div>
            <span className="font-semibold text-white">Permanent Health ID:</span>{" "}
            <code className="font-mono font-bold text-[#DDF4EA]">{card?.permanent_patient_id || "Unavailable"}</code>
          </div>
          <div>
            <span className="font-semibold text-white">Account Created / Card Issued:</span>{" "}
            {card?.card_issued_at ? new Date(card.card_issued_at).toLocaleDateString("en-IN") : "Not available"}
          </div>
        </div>
      </section>

      {/* Read-only Verified Identity Fields */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4">
        <div className="flex items-center gap-2">
          <ShieldCheck className="w-4 h-4 text-[#087E8B]" />
          <h3 className="text-sm font-bold text-[#123D50]">Verified Account Identifiers (Read-Only)</h3>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4 text-sm">
          <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#647782]">Full Name</div>
            <div className="font-semibold text-[#172B36] mt-1">{user?.full_name || "—"}</div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#647782]">Email Address</div>
            <div className="font-semibold text-[#172B36] mt-1">{user?.email || "—"}</div>
          </div>
          <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-[#647782]">Mobile Number</div>
            <div className="font-semibold text-[#172B36] mt-1">{user?.phone_number || "Not linked"}</div>
          </div>
        </div>
      </section>

      {/* Personal Demographics & Photo Upload (Honest Backend Dependency Notice) */}
      <section className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
        <h3 className="font-semibold text-[#123D50]">Personal details</h3>
        <form onSubmit={save} onChange={() => setSaved(false)} className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Date of Birth</label>
            <input
              type="date"
              value={formState.dob}
              onChange={(e) => setFormState((s) => ({ ...s, dob: e.target.value }))}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm text-[#172B36]"
            />
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Gender</label>
            <select
              value={formState.gender}
              onChange={(e) => setFormState((s) => ({ ...s, gender: e.target.value }))}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm text-[#172B36] bg-white"
            >
              <option value="">Not specified</option>
              <option value="FEMALE">Female</option>
              <option value="MALE">Male</option>
              <option value="OTHER">Other</option>
            </select>
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Residential Address</label>
            <input
              type="text"
              value={formState.address}
              onChange={(e) => setFormState((s) => ({ ...s, address: e.target.value }))}
              placeholder="Your residential address"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm text-[#172B36]"
            />
          </div>
          <div className="sm:col-span-2">
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Emergency Contact Phone</label>
            <input
              type="tel"
              pattern="[+]?[0-9]{10,15}"
              value={formState.emergencyContact}
              onChange={(e) => setFormState((s) => ({ ...s, emergencyContact: e.target.value }))}
              placeholder="10-digit emergency contact number"
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-sm text-[#172B36]"
            />
          </div>
          {validationError && (
            <div className="sm:col-span-2 p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
              {validationError}
            </div>
          )}
          {saved && <p role="status" className="text-sm text-teal-800">Profile saved.</p>}
          {!ready && validationError && <button type="button" onClick={() => setAttempt(attempt + 1)}>Retry loading profile</button>}
          <div className="sm:col-span-2 flex justify-end">
            <button
              type="submit"
              disabled={!ready || saving} className="px-4 py-2 rounded-xl bg-teal-700 text-white text-sm font-semibold disabled:opacity-50"
            >
              {saving ? "Saving…" : "Save profile"}
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
