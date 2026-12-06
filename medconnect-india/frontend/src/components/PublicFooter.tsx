import React from "react";
import Link from "next/link";
import { ShieldCheck, KeyRound, HeartHandshake } from "lucide-react";
import { BrandLogo } from "@/components/BrandLogo";

export function PublicFooter() {
  return (
    <footer className="bg-white border-t border-slate-200/80 text-xs text-[#52626D]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-8">
          <div className="space-y-2.5">
            <div className="flex items-center gap-2 font-bold text-base text-[#26343D]">
              <BrandLogo size={32} />
              <span>
                AARO<span className="text-[#00AEB8]">GEN</span>
              </span>
            </div>
            <p className="leading-relaxed">
              Your Healthcare, Connected. Unified diagnostic, patient identity, and consent-governed medical sharing platform.
            </p>
          </div>
          <div className="space-y-2">
            <div className="font-bold text-[#26343D] uppercase tracking-wider">Platform</div>
            <ul className="space-y-1.5">
              <li><Link href="/about" className="hover:text-[#00AEB8] transition-colors">About</Link></li>
              <li><Link href="/services" className="hover:text-[#00AEB8] transition-colors">Services</Link></li>
              <li><Link href="/faq" className="hover:text-[#00AEB8] transition-colors">FAQ &amp; Help Center</Link></li>
              <li><Link href="/contact" className="hover:text-[#00AEB8] transition-colors">Contact</Link></li>
            </ul>
          </div>
          <div className="space-y-2">
            <div className="font-bold text-[#26343D] uppercase tracking-wider">Legal &amp; Portals</div>
            <ul className="space-y-1.5">
              <li><Link href="/privacy" className="hover:text-[#00AEB8] transition-colors">Privacy Policy</Link></li>
              <li><Link href="/terms" className="hover:text-[#00AEB8] transition-colors">Terms of Service</Link></li>
              <li><Link href="/login" className="hover:text-[#00AEB8] transition-colors">Login</Link></li>
              <li><Link href="/register" className="hover:text-[#00AEB8] transition-colors">Get Started</Link></li>
            </ul>
          </div>
          <div className="space-y-2">
            <div className="font-bold text-[#26343D] uppercase tracking-wider">Trust &amp; Recovery</div>
            <div className="flex items-center gap-1.5">
              <ShieldCheck className="w-3.5 h-3.5 text-[#00AEB8]" />
              <span>Ed25519 &amp; X25519 Verified</span>
            </div>
            <div className="flex items-center gap-1.5">
              <KeyRound className="w-3.5 h-3.5 text-[#00AEB8]" />
              <Link href="/patient/recover" className="hover:text-[#00AEB8] transition-colors">
                Recover Health ID
              </Link>
            </div>
            <div className="flex items-center gap-1.5">
              <HeartHandshake className="w-3.5 h-3.5 text-[#00AEB8]" />
              <span>AAROGEN Healthcare Network</span>
            </div>
          </div>
        </div>
        <div className="mt-10 pt-6 border-t border-slate-100 flex flex-col sm:flex-row justify-between items-center gap-2">
          <span>&copy; 2026 AAROGEN. All rights reserved.</span>
          <span>Zero-PHI Offline Caching &bull; Consent-Governed Access</span>
        </div>
      </div>
    </footer>
  );
}
