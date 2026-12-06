import React from "react";
import Link from "next/link";
import { PublicFooter } from "@/components/PublicFooter";
import { CreditCard, Stethoscope, FlaskConical, ShieldCheck, Package, Cpu, ArrowRight } from "lucide-react";

export default function ServicesPage() {
  const services = [
    {
      title: "Permanent Patient Health ID & QR Card",
      desc: "OTP-verified registration, checksum-validated MC-P ID, printable digital card, and self-service recovery.",
      status: "Live",
      icon: <CreditCard className="w-5 h-5 text-[#00AEB8]" />,
    },
    {
      title: "Zero-Knowledge Encrypted Diagnostic Reports",
      desc: "AES-256-GCM PDF encryption with X25519 key capsules and Ed25519 pathologist signature verification.",
      status: "Live",
      icon: <ShieldCheck className="w-5 h-5 text-[#00AEB8]" />,
    },
    {
      title: "Doctor Portal & Consent Sharing",
      desc: "Doctor X25519 Proof-of-Possession key enrollment, scoped consent requests, and browser-side report verification.",
      status: "Live",
      icon: <Stethoscope className="w-5 h-5 text-[#00AEB8]" />,
    },
    {
      title: "Laboratory Clinical Operations",
      desc: "Patient intake, test catalog, orders, sample collection, ZPL barcodes, and Westgard QC.",
      status: "Live",
      icon: <FlaskConical className="w-5 h-5 text-[#00AEB8]" />,
    },
    {
      title: "Reagent Inventory & Resources",
      desc: "FIFO reagent lot tracking and laboratory equipment registry.",
      status: "Live",
      icon: <Package className="w-5 h-5 text-[#00AEB8]" />,
    },
    {
      title: "Analyzer & Partner Portals",
      desc: "ASTM/HL7 ingestion APIs, Supplier Portal, Printing Partner Portal, and Platform Admin governance.",
      status: "Live",
      icon: <Cpu className="w-5 h-5 text-[#00AEB8]" />,
    },
  ];

  return (
    <div className="bg-[#F8FCFD] text-[#26343D]">
      <div className="max-w-6xl mx-auto px-4 sm:px-6 lg:px-8 py-12 sm:py-16 space-y-10">
        <div className="space-y-4 max-w-3xl">
          <div className="inline-flex items-center gap-2 px-3.5 py-1.5 rounded-full text-xs font-semibold bg-[#DDFBFA] text-[#26343D] border border-[#00AEB8]/25">
            <span>Services</span>
          </div>
          <h1 className="text-3xl sm:text-4xl font-bold tracking-tight">
            <span className="text-[#26343D]">AAROGEN Platform </span>
            <span className="text-[#00AEB8]">Services</span>
          </h1>
          <p className="border-l-[3px] border-[#00AEB8] pl-4 text-base text-[#52626D] leading-relaxed">
            Unified clinical, diagnostic, and consent-governed workflows across patients, doctors, laboratories, and partners.
          </p>
        </div>

        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-5">
          {services.map((s) => (
            <div
              key={s.title}
              className="bg-white p-6 rounded-2xl border border-slate-200/80 shadow-[0_4px_16px_rgba(38,52,61,0.04)] hover:border-[#00AEB8]/40 transition-colors motion-reduce:transition-none space-y-3"
            >
              <div className="flex items-center justify-between">
                <div className="w-10 h-10 rounded-xl bg-[#DDFBFA] flex items-center justify-center">
                  {s.icon}
                </div>
                <span className="px-2.5 py-0.5 rounded-full text-[11px] font-semibold bg-[#DDFBFA] text-[#26343D] border border-[#00AEB8]/25">
                  {s.status}
                </span>
              </div>
              <h2 className="font-bold text-base text-[#26343D]">{s.title}</h2>
              <p className="text-xs sm:text-sm text-[#52626D] leading-relaxed">{s.desc}</p>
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
            href="/contact"
            className="inline-flex items-center px-6 py-3 rounded-xl bg-white border border-slate-300 hover:border-[#00AEB8] text-[#26343D] text-sm font-semibold transition-colors"
          >
            Contact &amp; Support
          </Link>
        </div>
      </div>
      <PublicFooter />
    </div>
  );
}
