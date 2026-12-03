import React from "react";
import { PublicFooter } from "@/components/PublicFooter";

export default function FaqPage() {
  const faqs = [
    { q: "How do I get a Permanent Patient Health ID?", a: "Go to Get Started (/register), verify your mobile number via OTP, and your permanent MC-P Health ID and QR card will be issued." },
    { q: "Where is my Security Vault private key stored?", a: "Your X25519 private key is encrypted with your passphrase (PBKDF2-HMAC-SHA256 + AES-256-GCM) and kept only in browser memory while unlocked." },
    { q: "Why does Doctor Portal show Unverified Identity?", a: "Self-entered NMC numbers are never treated as verified identity. External NMC/HPR verification is required before real PHI decryption is permitted." },
    { q: "Can I revoke a doctor's access after approving?", a: "Yes. Open Patient Portal -> Manage Doctor Access -> Revoke Access. Future capsule and report fetches are immediately blocked." },
  ];

  return (
    <div className="bg-[#F3F8FA] text-[#172B36]">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-6">
        <h1 className="text-3xl font-bold text-[#123D50]">Frequently Asked Questions</h1>
        <div className="space-y-4">
          {faqs.map((f) => (
            <div key={f.q} className="bg-white p-6 rounded-xl border border-slate-200 shadow-sm space-y-1.5">
              <h2 className="font-bold text-base text-[#123D50]">{f.q}</h2>
              <p className="text-sm text-[#647782] leading-relaxed">{f.a}</p>
            </div>
          ))}
        </div>
      </div>
      <PublicFooter />
    </div>
  );
}
