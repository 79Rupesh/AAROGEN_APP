import React from "react";
import { PublicFooter } from "@/components/PublicFooter";

export default function TermsPage() {
  return (
    <div className="bg-[#F3F8FA] text-[#172B36]">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-6">
        <h1 className="text-3xl font-bold text-[#123D50]">Terms of Service</h1>
        <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 space-y-4 text-sm text-[#647782] leading-relaxed">
          <p><strong className="text-[#172B36]">Authorized Use:</strong> Access to clinical, laboratory, and patient portals is strictly governed by authenticated roles, tenant boundaries, and patient consent grants.</p>
          <p><strong className="text-[#172B36]">Practitioner Verification:</strong> Self-entered medical registration numbers are marked unverified until trusted external NMC/HPR verification succeeds.</p>
          <p><strong className="text-[#172B36]">Audit Logging:</strong> Security-sensitive actions, including consent approvals, revocations, and report accesses, are recorded in tamper-evident audit logs.</p>
        </div>
      </div>
      <PublicFooter />
    </div>
  );
}
