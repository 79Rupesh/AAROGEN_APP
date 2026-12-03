"use client";

import React from "react";
import Link from "next/link";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import {
  ActivityTimeline,
  EmptyState,
  ErrorState,
  LoadingSkeleton,
  StatCard,
  StatusBadge,
  UserAvatar,
} from "@/components/ui";
import {
  ArrowRight,
  ChevronRight,
  CreditCard,
  FileSignature,
  FileText,
  IdCard,
  Lock,
  RefreshCw,
  ShieldCheck,
  Sparkles,
  UserCog,
} from "lucide-react";

export function PatientDashboardView() {
  const { user, card, reports, consents, history, isLoading, error, refresh } = usePatientPortalData();

  if (isLoading) {
    return (
      <div className="space-y-6">
        <div className="h-36 rounded-2xl bg-gradient-to-r from-[#123D50] to-[#087E8B] animate-pulse" />
        <LoadingSkeleton rows={5} />
      </div>
    );
  }

  if (error) {
    return <ErrorState title="Patient Dashboard Unavailable" message={error} onRetry={refresh} />;
  }

  const pendingConsents = consents.filter((c) => c.status === "PENDING");
  const activeConsents = consents.filter((c) => c.status === "ACTIVE");
  const verifiedReports = reports.filter((r) => r.status === "SIGNED" || r.status === "PUBLISHED" || r.status === "VERIFIED");

  const quickActions = [
    { label: "View Health ID", desc: "Permanent ID", href: "/patient/health-id", icon: IdCard },
    { label: "View Reports", desc: "Encrypted PDFs", href: "/patient/reports", icon: FileText },
    { label: "Share Records", desc: "Time-bound grant", href: "/patient/share-records", icon: FileSignature },
    { label: "Manage Consent", desc: "Approve or revoke", href: "/patient/consent", icon: ShieldCheck },
    { label: "Update Profile", desc: "Identity settings", href: "/patient/profile", icon: UserCog },
  ];

  const recentActivities = history.slice(0, 5).map((ev) => ({
    id: ev.id,
    title: ev.event_type.replace(/_/g, " "),
    timestamp: new Date(ev.created_at).toLocaleString("en-IN"),
    tone: (ev.event_type.includes("REVOKED") || ev.event_type.includes("REJECTED")
      ? "warning"
      : "success") as "success" | "warning" | "info",
    description: typeof ev.details?.scope === "string" ? `Scope: ${ev.details.scope}` : "Recorded in AAROGEN audit trail",
  }));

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
              <UserAvatar name={user?.full_name || "Patient"} />
            </div>
            <div>
              <div className="flex items-center gap-2.5 flex-wrap">
                <h1 className="text-xl sm:text-2xl font-bold tracking-tight">
                  Welcome back, {user?.full_name || "Patient"}
                </h1>
                <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-white/15 backdrop-blur-sm text-[#DDF4EA] border border-white/25">
                  <ShieldCheck className="w-3.5 h-3.5" />
                  {user?.global_patient_id || card?.permanent_patient_id ? "Verified Patient" : "Verification Pending"}
                </span>
              </div>
              <p className="text-xs sm:text-sm text-sky-100/90 mt-1.5">
                AAROGEN Personal Health Portal &bull; Zero-Knowledge Encrypted Records &amp; Consent Governance
              </p>
            </div>
          </div>

          <div className="flex flex-wrap items-center gap-2.5 self-start md:self-auto">
            <Link
              href="/patient/digital-card"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-white text-[#123D50] hover:bg-[#DDF4EA] text-xs font-bold shadow-sm transition-colors"
            >
              <CreditCard className="w-3.5 h-3.5 text-[#087E8B]" />
              Digital Card
            </Link>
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

      {/* B. Health ID Summary Card */}
      <section className="bg-gradient-to-r from-white via-white to-[#F3F8FA] rounded-2xl border border-slate-200 border-l-4 border-l-[#087E8B] p-5 shadow-sm hover:shadow-md transition-shadow flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div className="space-y-1.5">
          <div className="inline-flex items-center gap-1.5 text-[11px] font-bold uppercase tracking-wider text-[#087E8B]">
            <Sparkles className="w-3.5 h-3.5" />
            Permanent AAROGEN Health ID
          </div>
          <div className="flex items-center gap-3 flex-wrap">
            <code className="px-3.5 py-1.5 rounded-xl bg-[#F3F8FA] border border-slate-200 font-mono text-base font-bold text-[#123D50] shadow-inner">
              {card?.permanent_patient_id || "Unavailable — Complete Verification"}
            </code>
            <StatusBadge
              label={card?.card_status || (card?.permanent_patient_id ? "ACTIVE" : "UNVERIFIED")}
              tone={card?.permanent_patient_id ? "success" : "warning"}
            />
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-2.5">
          <Link
            href="/patient/health-id"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-semibold text-[#123D50] bg-white hover:bg-[#F3F8FA] border border-slate-200 shadow-sm transition-colors"
          >
            <IdCard className="w-4 h-4 text-[#087E8B]" />
            View Health ID
          </Link>
          <Link
            href="/patient/digital-card"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl text-xs font-semibold text-white bg-[#087E8B] hover:bg-[#0B5F70] shadow-sm transition-colors"
          >
            <CreditCard className="w-4 h-4" />
            Digital Health Card
          </Link>
        </div>
      </section>

      {/* C. Medical Overview (strictly real backend counts) */}
      <section className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="transition-transform hover:-translate-y-0.5">
          <StatCard
            label="Available Reports"
            value={reports.length}
            subtext="Published laboratory reports"
            iconName="fileText"
            tone="teal"
          />
        </div>
        <div className="transition-transform hover:-translate-y-0.5">
          <StatCard
            label="Verified / Signed Reports"
            value={verifiedReports.length}
            subtext="Ed25519 signed records"
            iconName="shieldCheck"
            tone="success"
          />
        </div>
        <div className="transition-transform hover:-translate-y-0.5">
          <StatCard
            label="Pending Access Requests"
            value={pendingConsents.length}
            subtext="Awaiting your decision"
            iconName="bell"
            tone="warning"
          />
        </div>
        <div className="transition-transform hover:-translate-y-0.5">
          <StatCard
            label="Active Doctor Consents"
            value={activeConsents.length}
            subtext="Currently authorized grants"
            iconName="fileSignature"
            tone="navy"
          />
        </div>
      </section>

      {/* H. Quick Actions */}
      <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
        <div className="flex items-center justify-between">
          <h2 className="text-sm font-bold text-[#123D50]">Quick Actions</h2>
          <span className="text-[11px] font-medium text-[#647782]">Direct shortcuts to key patient workflows</span>
        </div>
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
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
        {/* D. Recent Medical Reports */}
        <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              <span className="w-7 h-7 rounded-lg bg-[#E1EEF4] text-[#087E8B] flex items-center justify-center">
                <FileText className="w-4 h-4" />
              </span>
              <h2 className="text-sm font-bold text-[#123D50]">Recent Medical Reports</h2>
            </div>
            <Link
              href="/patient/reports"
              className="inline-flex items-center gap-1 text-xs font-semibold text-[#087E8B] hover:text-[#0B5F70]"
            >
              View All <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {reports.length === 0 ? (
            <EmptyState
              title="No Medical Reports Yet"
              description="Diagnostic reports published by AAROGEN-connected laboratories will appear here."
              action={
                <Link
                  href="/patient/reports"
                  className="inline-flex items-center px-4 py-2 rounded-xl text-xs font-semibold text-white bg-[#087E8B] hover:bg-[#0B5F70] shadow-sm"
                >
                  Open Reports Center
                </Link>
              }
            />
          ) : (
            <div className="space-y-2.5">
              {reports.slice(0, 4).map((rep) => (
                <div
                  key={rep.report_id}
                  className="p-3.5 rounded-xl bg-[#F3F8FA] hover:bg-[#E1EEF4]/40 border border-slate-200/80 transition-colors flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                >
                  <div>
                    <div className="text-sm font-bold text-[#123D50]">{rep.test_title}</div>
                    <div className="text-xs text-[#647782]">
                      {rep.laboratory_name} &bull; {new Date(rep.reported_at).toLocaleDateString("en-IN")}
                    </div>
                  </div>
                  <div className="flex items-center gap-2">
                    <StatusBadge label={rep.status} tone="success" />
                    <Link
                      href="/patient/reports"
                      className="px-3 py-1.5 rounded-lg bg-white border border-slate-200 text-xs font-semibold text-[#123D50] hover:border-[#087E8B]/40 hover:text-[#087E8B] shadow-sm transition-colors"
                    >
                      View
                    </Link>
                  </div>
                </div>
              ))}
            </div>
          )}
        </section>

        {/* F. Pending Access Requests */}
        <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <div className="flex items-center gap-2">
              <span className="w-7 h-7 rounded-lg bg-amber-50 text-amber-700 flex items-center justify-center">
                <ShieldCheck className="w-4 h-4" />
              </span>
              <h2 className="text-sm font-bold text-[#123D50]">Pending Access Requests</h2>
            </div>
            <Link
              href="/patient/consent"
              className="inline-flex items-center gap-1 text-xs font-semibold text-[#087E8B] hover:text-[#0B5F70]"
            >
              Manage Consent <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>
          {pendingConsents.length === 0 ? (
            <EmptyState
              title="No Pending Requests"
              description="When a verified doctor or laboratory requests access to your records, it will appear here for approval."
            />
          ) : (
            <div className="space-y-2.5">
              {pendingConsents.slice(0, 4).map((req) => (
                <div
                  key={req.id}
                  className="p-3.5 rounded-xl bg-amber-50/70 border border-amber-200 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
                >
                  <div>
                    <div className="text-sm font-bold text-[#172B36]">
                      {req.requesting_doctor_name || req.requesting_lab_name || "Verified Clinician"}
                    </div>
                    <div className="text-xs text-[#647782]">
                      Scope: {req.scope} &bull; Requested {new Date(req.created_at).toLocaleDateString("en-IN")}
                    </div>
                  </div>
                  <Link
                    href="/patient/consent"
                    className="px-3.5 py-1.5 rounded-lg bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold text-center shadow-sm"
                  >
                    Review Request
                  </Link>
                </div>
              ))}
            </div>
          )}
        </section>
      </div>

      {/* E & G. Recent Activities & Notifications Preview + Security Highlight */}
      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <h2 className="text-sm font-bold text-[#123D50]">Recent Activities</h2>
            <Link href="/patient/notifications" className="text-xs font-semibold text-[#087E8B] hover:text-[#0B5F70]">
              All Activity
            </Link>
          </div>
          {recentActivities.length === 0 ? (
            <EmptyState
              title="No Recent Activities"
              description="Consent grants, approvals, revocations, and report access events will appear here."
            />
          ) : (
            <ActivityTimeline items={recentActivities} />
          )}
        </section>

        <section className="bg-white rounded-2xl border border-slate-200 p-5 sm:p-6 shadow-sm space-y-4">
          <div className="flex items-center justify-between border-b border-slate-100 pb-3">
            <h2 className="text-sm font-bold text-[#123D50]">Notifications Preview</h2>
            <Link href="/patient/notifications" className="text-xs font-semibold text-[#087E8B] hover:text-[#0B5F70]">
              Open Center
            </Link>
          </div>
          {pendingConsents.length === 0 && reports.length === 0 && history.length === 0 ? (
            <EmptyState
              title="All Caught Up"
              description="No unread healthcare alerts or consent notifications at this time."
            />
          ) : (
            <div className="space-y-2.5 text-xs">
              {pendingConsents.length > 0 && (
                <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-amber-900">
                  <strong>{pendingConsents.length}</strong> pending doctor access request(s) awaiting review.
                </div>
              )}
              {reports.slice(0, 2).map((r) => (
                <div key={r.report_id} className="p-3 rounded-xl bg-[#F3F8FA] border border-slate-200 text-[#172B36]">
                  Report <strong>{r.report_number}</strong> ({r.test_title}) from {r.laboratory_name}.
                </div>
              ))}
            </div>
          )}
        </section>

        {/* Zero-Knowledge Security Highlight Card */}
        <section className="rounded-2xl bg-gradient-to-br from-[#123D50] to-[#0B5F70] text-white p-5 sm:p-6 shadow-md flex flex-col justify-between space-y-4">
          <div className="space-y-2">
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-white/15 text-[#DDF4EA] text-[11px] font-semibold">
              <Lock className="w-3.5 h-3.5" />
              Zero-Knowledge Privacy
            </div>
            <h2 className="text-base font-bold">Your Keys, Your Records</h2>
            <p className="text-xs text-sky-100/90 leading-relaxed">
              Every diagnostic PDF is encrypted with AES-256-GCM and unlocked solely inside your browser using your X25519 vault passphrase.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link
              href="/patient/security"
              className="px-3.5 py-2 rounded-xl bg-white text-[#123D50] hover:bg-[#DDF4EA] text-xs font-bold transition-colors"
            >
              Security &amp; Vault
            </Link>
            <Link
              href="/patient/consent"
              className="px-3.5 py-2 rounded-xl bg-white/15 hover:bg-white/25 border border-white/25 text-white text-xs font-semibold transition-colors"
            >
              Consent Center
            </Link>
          </div>
        </section>
      </div>
    </div>
  );
}
