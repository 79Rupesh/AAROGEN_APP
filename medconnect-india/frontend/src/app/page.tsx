"use client";

import React, { useState } from "react";
import Link from "next/link";
import { PublicFooter } from "@/components/PublicFooter";
import {
  ShieldCheck,
  CreditCard,
  FileText,
  Stethoscope,
  FlaskConical,
  CheckCircle2,
  UserPlus,
  TestTube,
  Lock,
  ArrowRight,
  ArrowUpRight,
  HeartPulse,
  QrCode,
  KeyRound,
  ClipboardCheck,
  ChevronDown,
  Package,
  Cpu,
} from "lucide-react";

type RoleKey = "PATIENT" | "DOCTOR" | "LAB";

const ROLE_CONTENT: Record<
  RoleKey,
  {
    badge: string;
    title: string;
    summary: string;
    steps: string[];
    primaryCta: { label: string; href: string };
    secondaryCta: { label: string; href: string };
  }
> = {
  PATIENT: {
    badge: "Patient Portal",
    title: "Your Permanent Health ID & Encrypted Report Vault",
    summary:
      "Register once with mobile OTP to get one permanent AAROGEN Health ID. Decrypt diagnostic PDFs in your browser and approve or revoke doctor access anytime.",
    steps: [
      "Receive a permanent MC-P Health ID & printable QR card",
      "Unlock and verify your diagnostic reports locally in your browser",
      "Approve, reject, or revoke doctor access with clear scope and expiry",
    ],
    primaryCta: { label: "Open Patient Portal", href: "/patient" },
    secondaryCta: { label: "Recover Health ID", href: "/patient/recover" },
  },
  DOCTOR: {
    badge: "Doctor Portal",
    title: "Consent-Governed Clinical Review & Signature Verification",
    summary:
      "Enroll your clinical profile and X25519 key vault, request patient-approved report access, and verify pathologist Ed25519 signatures before viewing.",
    steps: [
      "Enroll your X25519 encryption key with Proof-of-Possession",
      "Submit time-bound, scope-limited consent requests by Patient ID",
      "Verify Ed25519 signatures and decrypt authorized PDFs (when verified)",
    ],
    primaryCta: { label: "Open Doctor Portal", href: "/dashboard/doctor" },
    secondaryCta: { label: "Sign In", href: "/login" },
  },
  LAB: {
    badge: "Laboratory Suite",
    title: "Multi-Tenant Laboratory Operations & Clinical Verification",
    summary:
      "Dedicated portals for Lab Owners, Receptionists, Technicians, and Pathologists inside strict PostgreSQL Row-Level Security isolation.",
    steps: [
      "Patient intake, blind-index lookup, test catalog, and order lifecycle",
      "Sample collection, ZPL barcode generation, and Westgard QC",
      "Two-stage clinical review and Ed25519 report signing",
    ],
    primaryCta: { label: "Lab Owner Portal", href: "/dashboard/lab-admin" },
    secondaryCta: { label: "Open Lab Workbench", href: "/lab" },
  },
};

const FAQ_ITEMS = [
  {
    q: "How does AAROGEN protect my diagnostic reports?",
    a: "Reports are encrypted with AES-256-GCM and wrapped for your X25519 public key. Your browser unwraps the report key locally using your vault passphrase—the server never stores your plaintext private key.",
  },
  {
    q: "Can a doctor view my reports without my permission?",
    a: "No. Every doctor access request starts as PENDING and remains blocked until you explicitly approve it and share an encrypted key capsule for that doctor's enrolled public key. You can revoke access anytime.",
  },
  {
    q: "What happens if I lose my Permanent Patient ID?",
    a: "Use the self-service Recover Health ID workflow with mobile OTP verification and demographic confirmation.",
  },
];

export default function HomePage() {
  const [selectedRole, setSelectedRole] = useState<RoleKey>("PATIENT");
  const [openFaq, setOpenFaq] = useState<number | null>(0);
  const activeRole = ROLE_CONTENT[selectedRole];

  return (
    <div id="top" className="bg-[#F8FCFD] text-[#26343D]">
      {/* 1. HERO SECTION */}
      <section className="relative overflow-hidden bg-[#F8FCFD] pt-8 sm:pt-12 lg:pt-16 pb-10 lg:pb-14">
        {/* Subtle ambient cyan aura behind hero visual */}
        <div
          aria-hidden="true"
          className="pointer-events-none absolute -top-12 right-0 w-[520px] h-[520px] rounded-full bg-[#DDFBFA]/75 blur-3xl opacity-80"
        />

        <div className="relative max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="grid lg:grid-cols-12 gap-10 lg:gap-12 items-center">
            {/* Left Column */}
            <div className="lg:col-span-6 space-y-6">
              <h1 className="text-[2.6rem] sm:text-5xl lg:text-[3.6rem] font-semibold leading-[1.05] tracking-[-0.045em]">
                <span className="block text-[#26343D]">Your diagnostic care,</span>
                <span className="block text-[#087E8B]">in one place.</span>
              </h1>

              <p className="border-l-[3px] border-[#00AEB8] pl-4 text-base sm:text-[17px] text-[#52626D] leading-relaxed max-w-xl">
                Find your test reports, choose who can see them and stay connected with your doctor and laboratory.
              </p>

              <div className="flex flex-wrap items-center gap-3.5 pt-1">
                <Link
                  href="/register"
                  className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-[#087E8B] hover:bg-[#086672] text-white text-sm font-semibold shadow-sm transition-colors motion-reduce:transition-none min-h-[46px]"
                >
                  <span>Create an account</span>
                  <ArrowRight className="w-4 h-4" />
                </Link>
                <Link
                  href="/login"
                  className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-white hover:bg-[#DDFBFA]/45 text-[#26343D] border border-slate-300 hover:border-[#00AEB8] text-sm font-semibold transition-colors motion-reduce:transition-none min-h-[46px]"
                >
                  <span>Sign in</span>
                  <ArrowUpRight className="w-4 h-4 text-[#00AEB8]" />
                </Link>
              </div>
            </div>

            {/* Right Column: Existing Hero Image */}
            <div className="lg:col-span-6">
              <div className="relative rounded-[20px] p-2.5 bg-white border border-slate-200/80 shadow-[0_14px_34px_rgba(38,52,61,0.08)]">
                <div className="relative rounded-[14px] overflow-hidden aspect-video bg-[#123D50]">
                  {/* eslint-disable-next-line @next/next/no-img-element */}
                  <img
                    src="/assets/hero-healthcare-team.webp"
                    alt="Doctor explaining a digital diagnostic report to a patient using a tablet in a modern clinic"
                    width={1280}
                    height={720}
                    className="w-full h-full object-cover object-center"
                  />
                  {/* Floating Security Badge (Top-Right) */}
                  <div className="hidden sm:inline-flex items-center gap-1.5 absolute top-3 right-3 bg-[#26343D]/95 text-white px-3.5 py-1.5 rounded-full text-[11px] font-semibold shadow-md">
                    <ShieldCheck className="w-3.5 h-3.5 text-[#DDFBFA]" />
                    <span>Ed25519 Signed &amp; Encrypted</span>
                  </div>
                  {/* Floating Health ID Badge (Bottom-Left) */}
                  <div className="hidden sm:flex items-center gap-3 absolute bottom-3 left-3 bg-white/95 backdrop-blur-sm px-3.5 py-2.5 rounded-2xl border border-slate-200/90 shadow-md">
                    <div className="w-9 h-9 rounded-xl bg-[#DDFBFA] text-[#00AEB8] flex items-center justify-center shrink-0">
                      <QrCode className="w-5 h-5" />
                    </div>
                    <div className="text-xs leading-tight">
                      <div className="font-bold text-[#26343D]">Permanent Health ID</div>
                      <div className="text-[11px] text-[#52626D]">Patient-Approved Sharing</div>
                    </div>
                  </div>
                </div>
              </div>

              {/* Compact Badges for Small Mobile Viewports */}
              <div className="sm:hidden mt-3 flex flex-wrap items-center gap-2">
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-[#26343D] text-white text-[11px] font-semibold">
                  <ShieldCheck className="w-3.5 h-3.5 text-[#DDFBFA]" />
                  <span>Ed25519 Signed &amp; Encrypted</span>
                </span>
                <span className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full bg-white border border-slate-200 text-[#26343D] text-[11px] font-semibold">
                  <QrCode className="w-3.5 h-3.5 text-[#00AEB8]" />
                  <span>Permanent Health ID &bull; Patient-Approved Sharing</span>
                </span>
              </div>
            </div>
          </div>

          {/* 2. FEATURE HIGHLIGHT BAR (4 Horizontally Aligned Cards) */}
          <div className="mt-10 lg:mt-14 rounded-[20px] bg-white border border-slate-200/80 shadow-[0_8px_24px_rgba(38,52,61,0.05)] overflow-hidden">
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 divide-y sm:divide-y-0 lg:divide-x divide-slate-200/70">
              {[
                {
                  title: "Permanent Health ID",
                  detail: "Unique patient identity and QR card.",
                  icon: <CreditCard className="w-5 h-5 text-[#00AEB8]" />,
                },
                {
                  title: "Multi-Lab Data Isolation",
                  detail: "Secure, lab-specific data separation.",
                  icon: <FlaskConical className="w-5 h-5 text-[#00AEB8]" />,
                },
                {
                  title: "Verified Report Integrity",
                  detail: "Digitally signed diagnostic reports.",
                  icon: <ShieldCheck className="w-5 h-5 text-[#00AEB8]" />,
                },
                {
                  title: "Patient Consent Control",
                  detail: "Time-bound and revocable access.",
                  icon: <Lock className="w-5 h-5 text-[#00AEB8]" />,
                },
              ].map((item) => (
                <div
                  key={item.title}
                  className="p-5 sm:p-6 flex items-start gap-3.5 hover:bg-[#F8FCFD] transition-colors motion-reduce:transition-none"
                >
                  <div className="w-10 h-10 rounded-xl bg-[#DDFBFA] flex items-center justify-center shrink-0">
                    {item.icon}
                  </div>
                  <div className="space-y-1">
                    <h2 className="text-sm font-bold text-[#26343D] leading-snug">{item.title}</h2>
                    <p className="text-xs text-[#52626D] leading-relaxed">{item.detail}</p>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      {/* 4. SERVICES OVERVIEW */}
      <section id="services" className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="flex flex-col sm:flex-row sm:items-end justify-between gap-3 mb-8">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-[11px] font-semibold bg-[#DDFBFA] text-[#26343D] border border-[#00AEB8]/25 mb-2">
              Services Overview
            </div>
            <h2 className="text-2xl sm:text-3xl font-bold text-[#26343D] tracking-tight">Core platform workflows</h2>
          </div>
          <Link href="/services" className="text-xs font-semibold text-[#00AEB8] hover:text-[#00959E] inline-flex items-center gap-1.5">
            <span>View all services</span>
            <ArrowRight className="w-3.5 h-3.5" />
          </Link>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {[
            { title: "Digital Health Card & ID", desc: "OTP-verified patient registration issuing a permanent Health ID and downloadable QR card.", icon: <CreditCard className="w-5 h-5" /> },
            { title: "Encrypted Report Vault", desc: "AES-256-GCM encrypted diagnostic PDFs decrypted locally in the patient's browser.", icon: <FileText className="w-5 h-5" /> },
            { title: "Doctor Consent & Key Sharing", desc: "Zero-knowledge X25519 key re-wrapping so authorized doctors verify and review shared reports.", icon: <Stethoscope className="w-5 h-5" /> },
            { title: "Laboratory Management", desc: "Catalog, orders, sample collection, ZPL barcodes, and staff permissions per lab tenant.", icon: <FlaskConical className="w-5 h-5" /> },
            { title: "Reagent Inventory & QC", desc: "FIFO reagent lot tracking and Westgard quality control monitoring.", icon: <Package className="w-5 h-5" /> },
            { title: "Analyzer Ingestion APIs", desc: "Structured ASTM/HL7 result ingestion and lab-gateway integration (setup varies by lab).", icon: <Cpu className="w-5 h-5" /> },
          ].map((svc) => (
            <div key={svc.title} className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-[0_4px_16px_rgba(38,52,61,0.04)] hover:border-[#00AEB8]/40 transition-colors motion-reduce:transition-none space-y-3">
              <div className="w-10 h-10 rounded-xl bg-[#DDFBFA] text-[#00AEB8] flex items-center justify-center">
                {svc.icon}
              </div>
              <h3 className="font-bold text-base text-[#26343D]">{svc.title}</h3>
              <p className="text-xs sm:text-sm text-[#52626D] leading-relaxed">{svc.desc}</p>
            </div>
          ))}
        </div>
      </section>

      {/* 5. HOW AAROGEN WORKS */}
      <section className="bg-white border-y border-slate-200/80 py-14">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="text-center max-w-2xl mx-auto mb-10">
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-[11px] font-semibold bg-[#DDFBFA] text-[#26343D] border border-[#00AEB8]/25 mb-2">
              How AAROGEN Works
            </div>
            <h2 className="text-2xl sm:text-3xl font-bold text-[#26343D] tracking-tight">Four clear steps from registration to verified access</h2>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-5">
            {[
              { step: "01", title: "Register & Verify", desc: "Patients verify mobile with OTP and receive a permanent AAROGEN Health ID.", icon: <UserPlus className="w-5 h-5 text-[#00AEB8]" /> },
              { step: "02", title: "Sample & Lab Test", desc: "Partner labs collect barcoded specimens, process tests, and check Westgard QC.", icon: <TestTube className="w-5 h-5 text-[#00AEB8]" /> },
              { step: "03", title: "Pathologist Sign-Off", desc: "Pathologists review abnormal flags and sign the final PDF with Ed25519.", icon: <CheckCircle2 className="w-5 h-5 text-[#00AEB8]" /> },
              { step: "04", title: "Consent-Based Access", desc: "Patients decrypt reports in-browser and grant time-bound access to doctors.", icon: <Lock className="w-5 h-5 text-[#00AEB8]" /> },
            ].map((item) => (
              <div key={item.step} className="p-6 rounded-2xl bg-[#F8FCFD] border border-slate-200/80 space-y-3 hover:border-[#00AEB8]/40 transition-colors motion-reduce:transition-none">
                <div className="flex items-center justify-between">
                  <div className="w-10 h-10 rounded-xl bg-[#DDFBFA] flex items-center justify-center">
                    {item.icon}
                  </div>
                  <span className="text-xs font-mono font-bold text-[#00AEB8]">STEP {item.step}</span>
                </div>
                <h3 className="font-bold text-sm text-[#26343D]">{item.title}</h3>
                <p className="text-xs text-[#52626D] leading-relaxed">{item.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 6. PATIENT, DOCTOR, AND LABORATORY SECTIONS */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-14">
        <div className="flex flex-col md:flex-row md:items-end justify-between gap-4 mb-6">
          <div>
            <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full text-[11px] font-semibold bg-[#DDFBFA] text-[#26343D] border border-[#00AEB8]/25 mb-2">
              Role Workspaces
            </div>
            <h2 className="text-2xl sm:text-3xl font-bold text-[#26343D] tracking-tight">Built for Patients, Doctors &amp; Laboratories</h2>
          </div>
          <div className="inline-flex bg-white p-1 rounded-xl border border-slate-200 shadow-sm gap-1">
            {(
              [
                { id: "PATIENT", label: "Patients" },
                { id: "DOCTOR", label: "Doctors" },
                { id: "LAB", label: "Laboratories" },
              ] as { id: RoleKey; label: string }[]
            ).map((t) => (
              <button
                key={t.id}
                type="button"
                onClick={() => setSelectedRole(t.id)}
                className={`px-4 py-2 rounded-lg text-xs font-semibold transition-colors motion-reduce:transition-none ${
                  selectedRole === t.id ? "bg-[#00AEB8] text-white shadow-sm" : "text-[#52626D] hover:text-[#26343D]"
                }`}
              >
                {t.label}
              </button>
            ))}
          </div>
        </div>

        <div className="bg-white rounded-[20px] border border-slate-200/80 shadow-[0_8px_24px_rgba(38,52,61,0.05)] overflow-hidden grid lg:grid-cols-12">
          <div className="lg:col-span-7 p-6 sm:p-8 space-y-4">
            <span className="inline-flex px-3 py-1 rounded-full text-xs font-semibold bg-[#DDFBFA] text-[#26343D] border border-[#00AEB8]/25">
              {activeRole.badge}
            </span>
            <h3 className="text-xl sm:text-2xl font-bold text-[#26343D]">{activeRole.title}</h3>
            <p className="text-sm text-[#52626D] leading-relaxed">{activeRole.summary}</p>
            <ul className="space-y-2.5 text-sm text-[#26343D]">
              {activeRole.steps.map((s) => (
                <li key={s} className="flex items-start gap-2.5">
                  <CheckCircle2 className="w-4 h-4 text-[#00AEB8] shrink-0 mt-0.5" />
                  <span>{s}</span>
                </li>
              ))}
            </ul>
            <div className="pt-2 flex flex-wrap gap-3">
              <Link href={activeRole.primaryCta.href} className="px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#086672] text-white text-xs font-semibold shadow-sm transition-colors">
                {activeRole.primaryCta.label}
              </Link>
              <Link href={activeRole.secondaryCta.href} className="px-5 py-2.5 rounded-xl border border-slate-300 text-[#26343D] hover:border-[#00AEB8] hover:bg-[#F8FCFD] text-xs font-semibold transition-colors">
                {activeRole.secondaryCta.label}
              </Link>
            </div>
          </div>
          <div className="lg:col-span-5 bg-[#26343D] p-6 sm:p-8 text-white flex flex-col justify-between gap-4">
            <div className="space-y-1.5">
              <div className="text-xs font-semibold uppercase tracking-wider text-[#DDFBFA]">Security Guarantees</div>
              <div className="text-lg font-bold">Unified Across Mobile, Tablet &amp; Desktop</div>
            </div>
            <div className="space-y-2.5 text-xs">
              <div className="p-3 rounded-xl bg-white/10 border border-white/15 flex items-center justify-between">
                <span className="flex items-center gap-2"><KeyRound className="w-4 h-4 text-[#DDFBFA]" /> Browser Key Vault</span>
                <span className="px-2 py-0.5 rounded bg-[#DDFBFA] text-[#26343D] font-semibold text-[10px]">X25519</span>
              </div>
              <div className="p-3 rounded-xl bg-white/10 border border-white/15 flex items-center justify-between">
                <span className="flex items-center gap-2"><ClipboardCheck className="w-4 h-4 text-[#DDFBFA]" /> Consent Enforcement</span>
                <span className="px-2 py-0.5 rounded bg-white/20 text-white font-semibold text-[10px]">Revocable</span>
              </div>
              <div className="p-3 rounded-xl bg-white/10 border border-white/15 flex items-center justify-between">
                <span className="flex items-center gap-2"><ShieldCheck className="w-4 h-4 text-[#DDFBFA]" /> Pathologist Signatures</span>
                <span className="px-2 py-0.5 rounded bg-white/20 text-white font-semibold text-[10px]">Ed25519</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 7. SECURITY AND PRIVACY EXPLANATION */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-14">
        <div className="bg-[#26343D] text-white rounded-[20px] p-6 sm:p-8 shadow-sm space-y-5">
          <div className="max-w-2xl space-y-1.5">
            <div className="text-xs font-bold uppercase tracking-wider text-[#DDFBFA]">Security &amp; Privacy</div>
            <h2 className="text-2xl font-bold">Defense-in-depth for sensitive health information</h2>
            <p className="text-xs sm:text-sm text-slate-200">
              While no online system can claim 100% immunity from all threats, AAROGEN enforces strict session, database, cryptographic, and audit controls.
            </p>
          </div>
          <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-4 text-xs">
            {[
              { title: "HttpOnly Sessions & CSRF", desc: "No authentication JWTs are stored in localStorage." },
              { title: "Client-Side Decryption", desc: "Private keys stay in your browser vault; PDFs are never cached offline." },
              { title: "PostgreSQL RLS", desc: "Laboratory records are isolated at the database kernel level." },
              { title: "Audit Trail", desc: "Consent grants, revocations, and doctor accesses are logged." },
            ].map((s) => (
              <div key={s.title} className="p-4 rounded-xl bg-white/10 border border-white/15 space-y-1">
                <div className="font-bold text-[#DDFBFA]">{s.title}</div>
                <p className="text-slate-200 leading-relaxed">{s.desc}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 8. FREQUENTLY ASKED QUESTIONS */}
      <section className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 pb-14">
        <div className="flex items-center justify-between mb-5">
          <h2 className="text-2xl font-bold text-[#26343D]">Frequently Asked Questions</h2>
          <Link href="/faq" className="text-xs font-semibold text-[#00AEB8] hover:underline">
            All FAQs
          </Link>
        </div>
        <div className="space-y-3">
          {FAQ_ITEMS.map((item, idx) => (
            <div key={item.q} className="bg-white rounded-2xl border border-slate-200/80 overflow-hidden shadow-[0_2px_10px_rgba(38,52,61,0.03)]">
              <button
                type="button"
                onClick={() => setOpenFaq(openFaq === idx ? null : idx)}
                className="w-full px-5 py-4 text-left flex items-center justify-between gap-3 font-semibold text-sm text-[#26343D]"
              >
                <span>{item.q}</span>
                <ChevronDown className={`w-4 h-4 text-[#00AEB8] transition-transform motion-reduce:transition-none ${openFaq === idx ? "rotate-180" : ""}`} />
              </button>
              {openFaq === idx && (
                <div className="px-5 pb-4 text-xs sm:text-sm text-[#52626D] leading-relaxed border-t border-slate-100 pt-3">
                  {item.a}
                </div>
              )}
            </div>
          ))}
        </div>
      </section>

      {/* 9. CALL-TO-ACTION SECTION */}
      <section className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 pb-16">
        <div className="bg-white rounded-[20px] border border-slate-200/80 p-8 flex flex-col md:flex-row md:items-center justify-between gap-6 shadow-[0_8px_24px_rgba(38,52,61,0.05)]">
          <div className="space-y-1.5">
            <h2 className="text-xl sm:text-2xl font-bold text-[#26343D]">Ready to connect your healthcare workflow?</h2>
            <p className="text-sm text-[#52626D]">Register as a patient, sign in as a doctor, or open your laboratory portal.</p>
          </div>
          <div className="flex flex-wrap gap-3 shrink-0">
            <Link href="/register" className="px-6 py-3 rounded-xl bg-[#087E8B] hover:bg-[#086672] text-white text-sm font-semibold shadow-sm transition-colors">
              Get Started
            </Link>
            <Link href="/login" className="px-6 py-3 rounded-xl border border-slate-300 text-[#26343D] hover:border-[#00AEB8] hover:bg-[#F8FCFD] text-sm font-semibold transition-colors">
              Login
            </Link>
          </div>
        </div>
      </section>

      {/* 10. FOOTER */}
      <PublicFooter />
    </div>
  );
}
