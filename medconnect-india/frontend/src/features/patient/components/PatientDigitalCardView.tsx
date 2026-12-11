"use client";

import React from "react";
import Link from "next/link";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { DigitalPatientCard } from "@/components/DigitalPatientCard";
import { EmptyState, ErrorState, LoadingSkeleton } from "@/components/ui";
import { ShieldCheck } from "lucide-react";

export function PatientDigitalCardView() {
  const { user, card, isLoading, error, refresh } = usePatientPortalData({ card: true });

  if (isLoading) return <LoadingSkeleton rows={5} />;
  if (error) return <ErrorState title="Unable to load Digital Health Card" message={error} onRetry={refresh} />;

  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="Digital Health Card"
        subtitle="Your portable AAROGEN Digital Health Card with non-sensitive QR verification."
        currentPage="Digital Health Card"
      />

      {!card?.permanent_patient_id ? (
        <EmptyState
          title="Digital Health Card Unavailable"
          description="A verified permanent AAROGEN Health ID is required before your Digital Health Card can be displayed."
          action={
            <Link
              href="/patient/recover"
              className="inline-flex items-center px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold"
            >
              Recover Health ID
            </Link>
          }
        />
      ) : (
        <div className="space-y-6">
          <DigitalPatientCard
            permanentPatientId={card.permanent_patient_id}
            fullName={card.full_name || user?.full_name || "Verified Patient"}
            cardStatus={card.card_status}
            cardIssuedAt={card.card_issued_at || undefined}
            qrPayload={card.qr_payload}
          />

          <div className="max-w-xl mx-auto bg-white rounded-2xl border border-slate-200 p-4 flex items-start gap-3 text-xs text-[#647782]">
            <ShieldCheck className="w-4 h-4 text-[#087E8B] shrink-0 mt-0.5" />
            <p>
              <strong>QR Privacy Guarantee:</strong> This QR code contains only your non-sensitive AAROGEN Patient ID reference.
              It contains zero medical reports, diagnoses, tokens, or passwords, and scanning it does not grant access to private records without your consent.
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
