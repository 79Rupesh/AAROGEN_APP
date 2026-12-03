import React from "react";
import Link from "next/link";
import { Mail, Phone, HeartHandshake } from "lucide-react";

export function PublicFooter() {
  return (
    <footer className="bg-white border-t border-slate-200 text-xs text-[#647782]">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-12">
        <div className="grid sm:grid-cols-2 lg:grid-cols-4 gap-8">
          <div className="space-y-2.5">
            <div className="font-bold text-base text-[#123D50]">
              AARO<span className="text-[#087E8B]">GEN</span>
            </div>
            <p className="leading-relaxed">
              Your Healthcare, Connected. Unified diagnostic, patient identity, and consent-governed medical sharing platform.
            </p>
          </div>
          <div className="space-y-2">
            <div className="font-bold text-[#172B36] uppercase tracking-wider">Platform</div>
            <ul className="space-y-1.5">
              <li><Link href="/about" className="hover:text-[#087E8B]">About</Link></li>
              <li><Link href="/services" className="hover:text-[#087E8B]">Services</Link></li>
              <li><Link href="/faq" className="hover:text-[#087E8B]">FAQ &amp; Help Center</Link></li>
              <li><Link href="/contact" className="hover:text-[#087E8B]">Contact</Link></li>
            </ul>
          </div>
          <div className="space-y-2">
            <div className="font-bold text-[#172B36] uppercase tracking-wider">Legal &amp; Portals</div>
            <ul className="space-y-1.5">
              <li><Link href="/privacy" className="hover:text-[#087E8B]">Privacy Policy</Link></li>
              <li><Link href="/terms" className="hover:text-[#087E8B]">Terms of Service</Link></li>
              <li><Link href="/login" className="hover:text-[#087E8B]">Login</Link></li>
              <li><Link href="/register" className="hover:text-[#087E8B]">Get Started</Link></li>
            </ul>
          </div>
          <div className="space-y-2">
            <div className="font-bold text-[#172B36] uppercase tracking-wider">Contact</div>
            <div className="flex items-center gap-1.5"><Mail className="w-3.5 h-3.5 text-[#087E8B]" /> support@medconnect.in</div>
            <div className="flex items-center gap-1.5"><Phone className="w-3.5 h-3.5 text-[#087E8B]" /> +91-80-4000-0100</div>
            <div className="flex items-center gap-1.5"><HeartHandshake className="w-3.5 h-3.5 text-[#087E8B]" /> India Healthcare Network</div>
          </div>
        </div>
        <div className="mt-10 pt-6 border-t border-slate-100 flex flex-col sm:flex-row justify-between items-center gap-2">
          <span>&copy; {new Date().getFullYear()} AAROGEN. All rights reserved.</span>
          <span>Zero-PHI Offline Caching &bull; Consent-Governed Access</span>
        </div>
      </div>
    </footer>
  );
}
