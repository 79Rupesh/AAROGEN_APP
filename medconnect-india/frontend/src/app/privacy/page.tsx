import React from "react";
import { PublicFooter } from "@/components/PublicFooter";

export default function PrivacyPage() {
  return (
    <div className="bg-[#F3F8FA] text-[#172B36]">
      <div className="max-w-4xl mx-auto px-4 sm:px-6 lg:px-8 py-14 space-y-6">
        <h1 className="text-3xl font-bold text-[#123D50]">Privacy Policy</h1>
        <div className="bg-white p-6 sm:p-8 rounded-2xl border border-slate-200 space-y-4 text-sm text-[#647782] leading-relaxed">
          <p><strong className="text-[#172B36]">Zero-Knowledge Report Protection:</strong> Diagnostic PDFs are encrypted with AES-256-GCM and wrapped for authorized X25519 keys. Decryption occurs in the authorized user&apos;s browser.</p>
          <p><strong className="text-[#172B36]">Consent &amp; Revocation:</strong> Sharing diagnostic records with a doctor requires explicit patient approval. Revoking consent immediately blocks future server capsule and report retrieval, though already downloaded local copies cannot be remotely recalled.</p>
          <p><strong className="text-[#172B36]">No Offline PHI Caching:</strong> The PWA service worker caches static shell assets only and never caches API responses, diagnostic reports, or decrypted PDFs.</p>
        </div>
      </div>
      <PublicFooter />
    </div>
  );
}
