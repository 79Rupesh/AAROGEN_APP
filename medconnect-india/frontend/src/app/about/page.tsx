import React from "react";
import Link from "next/link";
import { PublicFooter } from "@/components/PublicFooter";
import { ShieldCheck, Stethoscope, FlaskConical, CreditCard } from "lucide-react";

export default function AboutPage() {
  return (
    <div className="bg-[#F3F8FA] text-[#172B36]">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-10">
        <div className="space-y-3">
          <div className="text-xs font-bold uppercase tracking-wider text-[#087E8B]">About AAROGEN</div>
          <h1 className="text-3xl sm:text-4xl font-bold text-[#123D50]">Your Healthcare, Connected.</h1>
          <p className="text-base text-[#647782] leading-relaxed max-w-3xl">
            AAROGEN is a multi-tenant diagnostic healthcare platform designed to connect patients, doctors, and independent pathology laboratories while keeping patients in control of their health records.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 gap-5">
          {[
            { title: "Patient-Owned Identity", desc: "One permanent Health ID and QR card across participating laboratories, paired with browser-based report decryption.", icon: <CreditCard className="w-5 h-5 text-[#087E8B]" /> },
            { title: "Consent-Gated Doctor Access", desc: "Doctors request time-bound, scoped access; patients approve or revoke sharing and generate recipient-specific encrypted capsules.", icon: <Stethoscope className="w-5 h-5 text-[#087E8B]" /> },
            { title: "Tenant-Isolated Laboratories", desc: "Each laboratory operates inside PostgreSQL Row-Level Security boundaries with role-based staff workflows.", icon: <FlaskConical className="w-5 h-5 text-[#087E8B]" /> },
            { title: "Honest Security Posture", desc: "External NMC/HPR verification and live SMS gateways remain explicitly gated until production credentials are configured.", icon: <ShieldCheck className="w-5 h-5 text-[#087E8B]" /> },
          ].map((c) => (
            <div key={c.title} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-2">
              {c.icon}
              <h2 className="font-bold text-base text-[#123D50]">{c.title}</h2>
              <p className="text-xs text-[#647782] leading-relaxed">{c.desc}</p>
            </div>
          ))}
        </div>

        <div>
          <Link href="/register" className="inline-flex px-5 py-2.5 rounded-xl bg-[#087E8B] text-white text-sm font-semibold">
            Get Started
          </Link>
        </div>
      </div>
      <PublicFooter />
    </div>
  );
}
