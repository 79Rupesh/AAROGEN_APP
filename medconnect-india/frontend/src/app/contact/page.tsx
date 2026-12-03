import React from "react";
import Link from "next/link";
import { PublicFooter } from "@/components/PublicFooter";
import { KeyRound, ShieldCheck } from "lucide-react";

export default function ContactPage() {
  return (
    <div className="bg-[#F3F8FA] text-[#172B36]">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-8">
        <div className="space-y-2">
          <div className="text-xs font-bold uppercase tracking-wider text-[#087E8B]">Contact &amp; Support</div>
          <h1 className="text-3xl font-bold text-[#123D50]">Get in Touch</h1>
          <p className="text-sm text-[#647782]">Self-service account recovery for patients. Official support contact details will appear here once they are configured by AAROGEN.</p>
        </div>

        <div className="grid sm:grid-cols-2 gap-5">
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-3 text-sm">
            <h2 className="font-bold text-[#123D50]">Support details</h2>
            <div className="flex items-start gap-2 text-[#647782] leading-relaxed"><ShieldCheck className="w-4 h-4 text-[#0756B8] shrink-0 mt-0.5" /> No official email address, telephone number, or office location has been configured.</div>
          </div>
          <div className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-3">
            <h2 className="font-bold text-[#123D50]">Patient Account &amp; ID Recovery</h2>
            <p className="text-xs text-[#647782] leading-relaxed">
              Need to retrieve your Permanent Patient ID or verify your mobile number? Use our self-service recovery portal.
            </p>
            <Link href="/patient/recover" className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#087E8B] text-white text-xs font-semibold">
              <KeyRound className="w-4 h-4" /> Recover Health ID
            </Link>
          </div>
        </div>
      </div>
      <PublicFooter />
    </div>
  );
}
