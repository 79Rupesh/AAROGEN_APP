"use client";

import React from "react";
import Link from "next/link";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import {
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  StatCard,
  StatusBadge,
  UserAvatar,
} from "@/components/ui";
import {
  ArrowRight,
  BadgeCheck,
  ChevronRight,
  ClipboardCheck,
  FileSignature,
  FileText,
  Lock,
  RefreshCw,
  Search,
  ShieldAlert,
  Sparkles,
  Stethoscope,
  TestTube,
  Users,
} from "lucide-react";

export function DoctorDashboardView() {
  const { overview, patients, reports, requests, notifications, isLoading, error, refresh } =
    useDoctorPortalData({ overview: true, patients: true, reports: true, requests: true, notifications: true });

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="h-36 rounded-2xl bg-gradient-to-r from-[#123D50] to-[#087E8B] animate-pulse" />
        <LoadingSkeleton rows={5} />
      </div>
    );
  }

  if (error) {
    return <ErrorState title="Doctor Dashboard Unavailable" message={error} onRetry={refresh} />;
  }

  const quickActions = [
    { label: "Find Patient", desc: "Search by Health ID", href: "/dashboard/doctor/find-patient", icon: Search },
    { label: "My Patients", desc: "Authorized roster", href: "/dashboard/doctor/patients", icon: Users },
    { label: "Access Requests", desc: "Request & track", href: "/dashboard/doctor/patient-requests", icon: ClipboardCheck },
    { label: "Create Consultation", desc: "Clinical session", href: "/dashboard/doctor/consultations", icon: Stethoscope },
    { label: "Create Prescription", desc: "Medication orders", href: "/dashboard/doctor/prescriptions", icon: FileSignature },
    { label: "Lab Test Order", desc: "Order diagnostics", href: "/dashboard/doctor/test-orders", icon: TestTube },
  ];

  const pendingRequests = requests.filter((r) => r.status === "PENDING");

  return (
    <div className="space-y-6">
      {/* A. Welcome Banner */}
      <section className="relative overflow-hidden rounded-2xl bg-gradient-to-br from-[#0D2F3F] via-[#123D50] to-[#087E8B] text-white p-6 sm:p-7 shadow-lg">
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -right-10 -top-12 w-56 h-56 rounded-full bg-white/10 blur-2xl"
        />
        <div
          aria-hidden="true"
          className="pointer-events-none absolute right-24 -bottom-16 w-44 h-44 rounded-full bg-[#DDF4EA]/15 blur-2xl"
        />
        <div className="relative flex flex-col md:flex-row md:items-center justify-between gap-5">
          <div className="flex items-center gap-4">
            <div className="ring-4 ring-white/20 rounded-full shadow-md">
              <UserAvatar name={overview?.full_name || "Doctor"} />
            </div>
            <div>
              <div className="flex items-center gap-2.5 flex-wrap">
                <h1 className="text-xl sm:text-2xl font-bold tracking-tight">
                  Welcome, {overview?.full_name || "Doctor"}
                </h1>
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 backdrop-blur-sm text-[#DDF4EA] border border-white/25">
                  {overview?.is_doctor_verified ? (
                    <>
                      <BadgeCheck className="w-3.5 h-3.5" />
                      NMC / HPR Verified
                    </>
                  ) : (
                    <>
                      <ShieldAlert className="w-3.5 h-3.5 text-amber-300" />
                      {overview?.is_doctor ? "Verification Pending" : "Doctor Enrollment Required"}
                    </>
                  )}
                </span>
              </div>
              <p className="text-xs sm:text-sm text-sky-100/90 mt-1.5">
                {overview?.specialization || "Clinician"} &bull; {overview?.clinic_name || "AAROGEN Connected Practice"}
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 self-start md:self-auto">
            {!overview?.is_doctor ? (
              <Link
                href="/dashboard/doctor/profile"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-white text-[#123D50] hover:bg-[#DDF4EA] text-xs font-bold shadow-sm transition-colors"
              >
                Enroll Doctor Profile
              </Link>
            ) : (
              <Link
                href="/dashboard/doctor/reports"
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-white text-[#123D50] hover:bg-[#DDF4EA] text-xs font-bold shadow-sm transition-colors"
              >
                <FileText className="w-3.5 h-3.5 text-[#087E8B]" />
                Authorized Reports
              </Link>
            )}
            <button
              type="button"
              onClick={() => refresh()}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white/15 hover:bg-white/25 border border-white/25 text-xs font-semibold text-white transition-colors"
            >
              <RefreshCw className="w-3.5 h-3.5" />
              Refresh
            </button>
          </div>
        </div>
      </section>

      {/* B. Professional Overview */}
      <section className="bg-gradient-to-r from-white via-white to-[#F3F8FA] rounded-2xl border border-slate-200 border-l-4 border-l-[#087E8B] p-5 shadow-sm hover:shadow-md transition-shadow grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
        <div>
          <div className="inline-flex items-center gap-1 text-[#087E8B] font-bold uppercase tracking-wider">
            <Sparkles className="w-3.5 h-3.5" />
            Specialization
          </div>
          <div className="text-sm font-bold text-[#123D50] mt-1">{overview?.specialization || "Not enrolled"}</div>
        </div>
        <div>
          <div className="text-[#647782] font-semibold uppercase tracking-wider">NMC Registration</div>
          <div className="text-sm font-mono font-bold text-[#123D50] mt-1">{overview?.nmc_number || "Not submitted"}</div>
        </div>
        <div>
          <div className="text-[#647782] font-semibold uppercase tracking-wider">Verification Status</div>
          <div className="mt-1">
            <StatusBadge
              label={overview?.is_doctor_verified ? "Verified Clinician" : overview?.is_doctor ? "Pending Verification" : "Not Enrolled"}
              tone={overview?.is_doctor_verified ? "success" : "warning"}
            />
          </div>
        </div>
      </section>

      {/* C. Patient & Report Overview (strictly real backend counts) */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="transition-transform hover:-translate-y-0.5">
          <StatCard
            label="Associated Patients"
            value={overview?.counts.authorized_patients ?? 0}
            subtext="Active patient grants"
            iconName="users"
            tone="teal"
          />
        </div>
        <div className="transition-transform hover:-translate-y-0.5">
          <StatCard
            label="Active Access Grants"
            value={overview?.counts.active_consents ?? 0}
            subtext="Non-expired consents"
            iconName="shieldCheck"
            tone="success"
          />
        </div>
        <div className="transition-transform hover:-translate-y-0.5">
          <StatCard
            label="Pending Access Requests"
            value={overview?.counts.pending_requests ?? 0}
            subtext="Awaiting patient approval"
            iconName="clipboardCheck"
            tone="warning"
          />
        </div>
        <div className="transition-transform hover:-translate-y-0.5">
          <StatCard
            label="Authorized Reports"
            value={overview?.counts.shared_reports ?? 0}
            subtext="Consent-covered PDFs"
            iconName="fileText"
            tone="navy"
          />
        </div>
      </section>

      {/* I. Quick Actions */}
      <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-[#123D50]">Quick Actions</h2>
          <span className="text-[11px] font-medium text-[#647782]">Clinical &amp; consent workflows</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
          {quickActions.map((act) => {
            const Icon = act.icon;
            return (
              <Link
                key={act.href}
                href={act.href}
                className="group flex items-center justify-between gap-2.5 p-3.5 rounded-xl bg-[#F3F8FA] hover:bg-white border border-slate-200 hover:border-[#087E8B]/40 hover:shadow-md transition-all"
              >
                <div className="flex items-center gap-3 min-w-0">
                  <span className="w-9 h-9 rounded-xl bg-gradient-to-br from-[#E1EEF4] to-[#DDF4EA] text-[#087E8B] flex items-center justify-center shrink-0">
                    <Icon className="w-4 h-4" />
                  </span>
                  <div className="min-w-0">
                    <div className="text-xs font-bold text-[#123D50] truncate">{act.label}</div>
                    <div className="text-[11px] text-[#647782] truncate">{act.desc}</div>
                  </div>
                </div>
                <ChevronRight className="w-4 h-4 text-slate-400 group-hover:text-[#087E8B] group-hover:translate-x-0.5 transition-all shrink-0" />
              </Link>
            );
          })}
        </div>
      </section>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* G. Recent Authorized Medical Reports */}
        <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              <span className="w-7 h-7 rounded-lg bg-[#E1EEF4] text-[#087E8B] flex items-center justify-center">
                <FileText className="w-4 h-4" />
              </span>
              <h2 className="text-sm font-bold text-[#123D50]">Recent Authorized Reports</h2>
            </div>
            <Link href="/dashboard/doctor/reports" className="inline-flex items-center gap-1 text-xs font-semibold text-[#087E8B] hover:text-[#0B5F70]">
              View All <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {reports.length === 0 ? (
            <EmptyState
              title="No Authorized Reports Yet"
              description="Once a patient approves your consent request and shares their key capsule, authorized reports appear here."
            />
          ) : (
            <div className="space-y-2.5">
              {reports.slice(0, 4).map((rep) => (
                <div key={rep.report_id} className="p-3.5 rounded-xl bg-[#F3F8FA] hover:bg-[#E1EEF4]/40 border border-slate-200/80 transition-colors flex items-center justify-between gap-3">
                  <div>
                    <div className="text-sm font-bold text-[#123D50]">{rep.patient_name}</div>
                    <div className="text-xs text-[#647782]">
                      {rep.report_number} &bull; {rep.laboratory_name} &bull; {new Date(rep.signed_at).toLocaleDateString("en-IN")}
                    </div>
                  </div>
                  <Link
                    href="/dashboard/doctor/reports"
                    className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-[#123D50] hover:border-[#087E8B]/40 hover:text-[#087E8B] shadow-sm transition-colors"
                  >
                    Inspect
                  </Link>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* D, E, F & H. Patients, Requests & Notifications Preview */}
        <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              <span className="w-7 h-7 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center">
                <ClipboardCheck className="w-4 h-4" />
              </span>
              <h2 className="text-sm font-bold text-[#123D50]">Patients, Requests &amp; Alerts</h2>
            </div>
            <Link href="/dashboard/doctor/notifications" className="text-xs font-semibold text-[#087E8B] hover:text-[#0B5F70]">
              Notifications
            </Link>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
            <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
              <div className="font-bold text-[#123D50]">Authorized Patients</div>
              <div className="text-xl font-bold text-[#087E8B] mt-0.5">{patients.length}</div>
              <Link href="/dashboard/doctor/patients" className="text-[11px] font-semibold text-[#087E8B] hover:underline">
                Open Roster &rarr;
              </Link>
            </div>
            <div className="p-3.5 rounded-xl bg-[#F3F8FA] border border-slate-200">
              <div className="font-bold text-[#123D50]">Pending Requests</div>
              <div className="text-xl font-bold text-amber-700 mt-0.5">{pendingRequests.length}</div>
              <Link href="/dashboard/doctor/patient-requests" className="text-[11px] font-semibold text-[#087E8B] hover:underline">
                View Requests &rarr;
              </Link>
            </div>
          </div>
          {notifications.length === 0 ? (
            <EmptyState
              title="No Recent Consent Notifications"
              description="Patient approvals, rejections, and revocations will appear here."
            />
          ) : (
            <div className="space-y-2 text-xs">
              {notifications.slice(0, 3).map((n) => (
                <div key={n.id} className="p-3 rounded-xl bg-[#F3F8FA] border border-slate-200 flex items-center justify-between gap-2">
                  <span className="font-semibold text-[#123D50]">{n.event_type.replace(/_/g, " ")}</span>
                  <span className="text-[#647782]">{new Date(n.created_at).toLocaleDateString("en-IN")}</span>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* Clinical Modules & Zero-Knowledge Security Highlight */}
      <section className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm hover:shadow-md transition-shadow space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-[#123D50]">Consultations</span>
            <StatusBadge label="Backend Pending" tone="warning" />
          </div>
          <p className="text-[11px] text-[#647782]">Consultation records await backend clinical APIs.</p>
          <Link href="/dashboard/doctor/consultations" className="inline-block text-xs font-semibold text-[#087E8B]">
            Open Module &rarr;
          </Link>
        </div>
        <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm hover:shadow-md transition-shadow space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-[#123D50]">Prescriptions</span>
            <StatusBadge label="Backend Pending" tone="warning" />
          </div>
          <p className="text-[11px] text-[#647782]">Digital prescription submission awaits backend APIs.</p>
          <Link href="/dashboard/doctor/prescriptions" className="inline-block text-xs font-semibold text-[#087E8B]">
            Open Module &rarr;
          </Link>
        </div>
        <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm hover:shadow-md transition-shadow space-y-2">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold text-[#123D50]">Lab Test Orders</span>
            <StatusBadge label="Catalog Connected" tone="info" />
          </div>
          <p className="text-[11px] text-[#647782]">Browse live lab catalogs; order submission awaits backend API.</p>
          <Link href="/dashboard/doctor/test-orders" className="inline-block text-xs font-semibold text-[#087E8B]">
            Open Module &rarr;
          </Link>
        </div>
        <div className="rounded-2xl bg-gradient-to-br from-[#123D50] to-[#0B5F70] text-white p-4 shadow-md flex flex-col justify-between space-y-2">
          <div>
            <div className="inline-flex items-center gap-1 text-[11px] font-semibold text-[#DDF4EA]">
              <Lock className="w-3.5 h-3.5" />
              Zero-Knowledge Vault
            </div>
            <p className="text-[11px] text-sky-100/90 mt-1">
              Manage your X25519 Proof-of-Possession key for patient-shared PDF decryption.
            </p>
          </div>
          <Link href="/dashboard/doctor/settings" className="inline-block text-xs font-bold text-[#DDF4EA] hover:underline">
            Manage Key &amp; Settings &rarr;
          </Link>
        </div>
      </section>
    </div>
  );
}
