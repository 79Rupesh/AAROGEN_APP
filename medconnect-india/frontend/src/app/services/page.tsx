import React from "react";
import Link from "next/link";
import { PublicFooter } from "@/components/PublicFooter";
import { CreditCard, Stethoscope, FlaskConical, ShieldCheck, Package, Cpu } from "lucide-react";

export default function ServicesPage() {
  const services = [
    { title: "Permanent Patient Health ID & QR Card", desc: "OTP-verified registration, checksum-validated MC-P ID, printable digital card, and self-service recovery.", status: "Live", icon: <CreditCard className="w-5 h-5 text-[#087E8B]" /> },
    { title: "Zero-Knowledge Encrypted Diagnostic Reports", desc: "AES-256-GCM PDF encryption with X25519 key capsules and Ed25519 pathologist signature verification.", status: "Live", icon: <ShieldCheck className="w-5 h-5 text-[#087E8B]" /> },
    { title: "Doctor Portal & Consent Sharing", desc: "Doctor X25519 Proof-of-Possession key enrollment, scoped consent requests, and browser-side report verification.", status: "Live", icon: <Stethoscope className="w-5 h-5 text-[#087E8B]" /> },
    { title: "Laboratory Clinical Operations", desc: "Patient intake, test catalog, orders, sample collection, ZPL barcodes, and Westgard QC.", status: "Live", icon: <FlaskConical className="w-5 h-5 text-[#087E8B]" /> },
    { title: "Reagent Inventory & Resources", desc: "FIFO reagent lot tracking and laboratory equipment registry.", status: "Live", icon: <Package className="w-5 h-5 text-[#087E8B]" /> },
    { title: "Analyzer & Partner Integrations", desc: "ASTM/HL7 ingestion APIs live; B2B supplier, printing partner, and NMC/HPR external adapters pending.", status: "Partial / Phase 6", icon: <Cpu className="w-5 h-5 text-[#087E8B]" /> },
  ];

  return (
    <div className="bg-[#F3F8FA] text-[#172B36]">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-8">
        <div className="space-y-2">
          <div className="text-xs font-bold uppercase tracking-wider text-[#087E8B]">Services</div>
          <h1 className="text-3xl font-bold text-[#123D50]">AAROGEN Platform Services</h1>
          <p className="text-sm text-[#647782]">Accurate overview of live capabilities and upcoming Phase 6 modules.</p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {services.map((s) => (
            <div key={s.title} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-3">
              <div className="flex items-center justify-between">
                {s.icon}
                <span className={`px-2 py-0.5 rounded-full text-[10px] font-semibold border ${s.status === "Live" ? "bg-emerald-50 text-emerald-800 border-emerald-200" : "bg-amber-50 text-amber-800 border-amber-200"}`}>
                  {s.status}
                </span>
              </div>
              <h2 className="font-bold text-base text-[#123D50]">{s.title}</h2>
              <p className="text-xs text-[#647782] leading-relaxed">{s.desc}</p>
            </div>
          ))}
        </div>

        <Link href="/register" className="inline-flex px-5 py-2.5 rounded-xl bg-[#087E8B] text-white text-sm font-semibold">
          Create Account
        </Link>
      </div>
      <PublicFooter />
    </div>
  );
}
