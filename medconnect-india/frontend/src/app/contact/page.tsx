import React from "react";
import Link from "next/link";
import { PublicFooter } from "@/components/PublicFooter";
import { KeyRound, ShieldCheck } from "lucide-react";

export default function ContactPage() {
  return (
    <div className="bg-[#F8FCFD] text-[#26343D]">
      <div className="max-w-5xl mx-auto px-4 sm:px-6 lg:px-8 py-12 sm:py-16 space-y-10">
        <div className="space-y-4 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-semibold bg-[#DDFBFA] text-[#26343D] border border-[#00AEB8]/25">
            <span>Contact &amp; Support</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight">
            <span className="text-[#26343D]">Get in </span>
            <span className="text-[#00AEB8]">Touch</span>
          </h1>
          <p className="border-l-[3px] border-[#00AEB8] pl-4 text-base text-[#52626D] leading-relaxed">
            Self-service account recovery for patients. Official support contact details will appear here once they are configured by AAROGEN.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 gap-5">
          <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-[0_4px_16px_rgba(38,52,61,0.04)] space-y-3 text-sm">
            <div className="w-10 h-10 rounded-xl bg-[#DDFBFA] flex items-center justify-center">
              <ShieldCheck className="w-5 h-5 text-[#00AEB8]" />
            </div>
            <h2 className="font-bold text-base text-[#26343D]">Support details</h2>
            <p className="text-xs sm:text-sm text-[#52626D] leading-relaxed">
              No official email address, telephone number, or office location has been configured yet for this environment.
            </p>
          </div>
          <div className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-[0_4px_16px_rgba(38,52,61,0.04)] space-y-3">
            <div className="w-10 h-10 rounded-xl bg-[#DDFBFA] flex items-center justify-center">
              <KeyRound className="w-5 h-5 text-[#00AEB8]" />
            </div>
            <h2 className="font-bold text-base text-[#26343D]">Patient Account &amp; ID Recovery</h2>
            <p className="text-xs sm:text-sm text-[#52626D] leading-relaxed">
              Need to retrieve your Permanent Patient ID or verify your mobile number? Use our self-service recovery portal.
            </p>
            <Link
              href="/patient/recover"
              className="inline-flex items-center gap-1.5 px-5 py-2.5 rounded-xl bg-[#00AEB8] hover:bg-[#00959E] text-white text-xs font-semibold shadow-sm transition-colors"
            >
              <KeyRound className="w-4 h-4" />
              <span>Recover Health ID</span>
            </Link>
          </div>
        </div>
      </div>
      <PublicFooter />
    </div>
  );
}
