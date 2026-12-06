import React from "react";
import Link from "next/link";
import { PublicFooter } from "@/components/PublicFooter";
import { ShieldCheck, Stethoscope, FlaskConical, CreditCard, HeartPulse, ArrowRight } from "lucide-react";

export default function AboutPage() {
  return (
    <div className="bg-[#F8FCFD] text-[#26343D]">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-12 sm:py-16 space-y-10">
        <div className="space-y-4 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-semibold bg-[#DDFBFA] text-[#26343D] border border-[#00AEB8]/25">
            <HeartPulse className="w-4 h-4 text-[#00AEB8]" />
            <span>About AAROGEN</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight leading-tight">
            <span className="text-[#26343D]">Your Healthcare, </span>
            <span className="text-[#00AEB8]">Connected.</span>
          </h1>
          <p className="border-l-[3px] border-[#00AEB8] pl-4 text-base text-[#52626D] leading-relaxed">
            AAROGEN is a multi-tenant diagnostic healthcare platform designed to connect patients, doctors, and independent pathology laboratories while keeping patients in control of their health records.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 gap-5">
          {[
            {
              title: "Patient-Owned Identity",
              desc: "One permanent Health ID and QR card across participating laboratories, paired with browser-based report decryption.",
              icon: <CreditCard className="w-5 h-5 text-[#00AEB8]" />,
            },
            {
              title: "Consent-Gated Doctor Access",
              desc: "Doctors request time-bound, scoped access; patients approve or revoke sharing and generate recipient-specific encrypted capsules.",
              icon: <Stethoscope className="w-5 h-5 text-[#00AEB8]" />,
            },
            {
              title: "Tenant-Isolated Laboratories",
              desc: "Each laboratory operates inside PostgreSQL Row-Level Security boundaries with role-based staff workflows.",
              icon: <FlaskConical className="w-5 h-5 text-[#00AEB8]" />,
            },
            {
              title: "Honest Security Posture",
              desc: "External NMC/HPR verification and live SMS gateways remain explicitly gated until production credentials are configured.",
              icon: <ShieldCheck className="w-5 h-5 text-[#00AEB8]" />,
            },
          ].map((c) => (
            <div
              key={c.title}
              className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-[0_4px_16px_rgba(38,52,61,0.04)] hover:border-[#00AEB8]/40 transition-colors motion-reduce:transition-none space-y-3"
            >
              <div className="w-10 h-10 rounded-xl bg-[#DDFBFA] flex items-center justify-center">
                {c.icon}
              </div>
              <h2 className="font-bold text-base text-[#26343D]">{c.title}</h2>
              <p className="text-xs sm:text-sm text-[#52626D] leading-relaxed">{c.desc}</p>
            </div>
          ))}
        </div>

        <div className="flex flex-wrap gap-3">
          <Link
            href="/register"
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-[#00AEB8] hover:bg-[#00959E] text-white text-sm font-semibold shadow-sm transition-colors"
          >
            <span>Get Started</span>
            <ArrowRight className="w-4 h-4" />
          </Link>
          <Link
            href="/services"
            className="inline-flex items-center px-6 py-3 rounded-xl bg-white border border-slate-300 hover:border-[#00AEB8] text-[#26343D] text-sm font-semibold transition-colors"
          >
            Explore Services
          </Link>
        </div>
      </div>
      <PublicFooter />
    </div>
  );
}
