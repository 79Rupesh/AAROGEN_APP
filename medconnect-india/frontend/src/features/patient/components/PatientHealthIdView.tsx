"use client";

import React, { useState } from "react";
import Link from "next/link";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";
import { Check, Copy, CreditCard, IdCard, KeyRound, ShieldCheck } from "lucide-react";

export function PatientHealthIdView() {
  const { user, card, isLoading, error, refresh } = usePatientPortalData({ card: true });
  const [copied, setCopied] = useState(false);

  if (isLoading) return <LoadingSkeleton rows={4} />;
  if (error) return <ErrorState title="Unable to load Health ID" message={error} onRetry={refresh} />;

  async function handleCopy() {
    if (!card?.permanent_patient_id) return;
    await navigator.clipboard.writeText(card.permanent_patient_id);
    setCopied(true);
    setTimeout(() => setCopied(false), 2000);
  }

  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="Permanent Patient Health ID"
        subtitle="Your unique, permanent AAROGEN Health ID used across verified laboratories and doctors."
        currentPage="Health ID"
        actions={
          <Link
            href="/patient/digital-card"
            className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold shadow-sm transition-colors"
          >
            <CreditCard className="w-4 h-4" />
            Open Digital Health Card
          </Link>
        }
      />

      {!card?.permanent_patient_id ? (
        <EmptyState
          title="Health ID Not Yet Provisioned"
          description="Your account does not currently have a verified permanent AAROGEN Health ID. If you already registered at a laboratory, use Health ID Recovery."
          action={
            <Link
              href="/patient/recover"
              className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold shadow-sm"
            >
              <KeyRound className="w-4 h-4" />
              Recover Existing Health ID
            </Link>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
          <div className="lg:col-span-2 bg-gradient-to-br from-white to-[#F3F8FA] rounded-2xl border border-slate-200 border-t-4 border-t-[#087E8B] p-6 shadow-sm space-y-5">
            <div className="flex items-start justify-between gap-4 flex-wrap">
              <div className="flex items-center gap-3.5">
                <div className="w-12 h-12 rounded-2xl bg-gradient-to-br from-[#123D50] to-[#087E8B] text-white flex items-center justify-center shadow-sm">
                  <IdCard className="w-6 h-6" />
                </div>
                <div>
                  <div className="text-xs font-bold uppercase tracking-wider text-[#087E8B]">
                    Permanent AAROGEN Health ID
                  </div>
                  <div className="flex items-center gap-2.5 mt-1 flex-wrap">
                    <code className="px-3.5 py-1.5 rounded-xl bg-white border border-slate-200 text-xl sm:text-2xl font-mono font-bold text-[#123D50] tracking-wide select-all shadow-inner">
                      {card.permanent_patient_id}
                    </code>
                    <button
                      type="button"
                      onClick={handleCopy}
                      className="inline-flex items-center gap-1.5 px-3 py-2 rounded-xl bg-white hover:bg-[#E1EEF4] border border-slate-200 text-xs font-semibold text-[#123D50] shadow-sm transition-colors"
                    >
                      {copied ? <Check className="w-3.5 h-3.5 text-emerald-600" /> : <Copy className="w-3.5 h-3.5 text-[#087E8B]" />}
                      {copied ? "Copied" : "Copy ID"}
                    </button>
                  </div>
                </div>
              </div>
              <StatusBadge label={card.card_status || "ACTIVE"} tone="success" />
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 pt-4 border-t border-slate-200/80 text-sm">
              <div className="p-3 rounded-xl bg-white border border-slate-200/70">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#647782]">Account Holder</div>
                <div className="font-bold text-[#123D50] mt-0.5">{card.full_name || user?.full_name}</div>
              </div>
              <div className="p-3 rounded-xl bg-white border border-slate-200/70">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#647782]">Issued Date</div>
                <div className="font-bold text-[#123D50] mt-0.5">
                  {card.card_issued_at ? new Date(card.card_issued_at).toLocaleDateString("en-IN") : "Verified"}
                </div>
              </div>
              <div className="p-3 rounded-xl bg-white border border-slate-200/70">
                <div className="text-[11px] font-semibold uppercase tracking-wider text-[#647782]">Editable</div>
                <div className="font-bold text-[#123D50] mt-0.5">Permanent (Read-Only)</div>
              </div>
            </div>
          </div>

          <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-3.5">
            <div className="flex items-center gap-2 text-[#123D50] font-bold text-sm">
              <span className="w-8 h-8 rounded-xl bg-[#DDF4EA] text-[#087E8B] flex items-center justify-center">
                <ShieldCheck className="w-4 h-4" />
              </span>
              Why Your Health ID Matters
            </div>
            <ul className="text-xs text-[#647782] space-y-2.5 leading-relaxed">
              <li className="p-2.5 rounded-xl bg-[#F3F8FA] border border-slate-100">
                Links all diagnostic reports across AAROGEN-connected laboratories under one verified identity.
              </li>
              <li className="p-2.5 rounded-xl bg-[#F3F8FA] border border-slate-100">
                Cannot be edited or duplicated, preventing identity confusion across shared mobile numbers.
              </li>
              <li className="p-2.5 rounded-xl bg-[#F3F8FA] border border-slate-100">
                Sharing your Health ID never grants automatic access to your reports — explicit consent is always required.
              </li>
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
