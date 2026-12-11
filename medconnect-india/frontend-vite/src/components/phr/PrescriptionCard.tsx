import { EmptyState } from "@/components/ui/States";
import type { PrescriptionSummary } from "@/lib/api/types";
import { VerificationStatusBadge } from "./VerificationStatusBadge";

export function PrescriptionCard({ items }: { items: PrescriptionSummary[] }) {
  if (items.length === 0) {
    return (
      <EmptyState
        title="No prescriptions available"
        description="Doctor-issued prescriptions linked to your Health ID will appear here once recorded."
      />
    );
  }

  return (
    <div className="space-y-3">
      {items.map((rx) => (
        <article
          key={rx.id}
          className="rounded-xl border border-aarogen-border bg-white p-4 shadow-sm"
        >
          <div className="flex flex-wrap items-center justify-between gap-2">
            <div>
              <h3 className="text-sm font-semibold text-aarogen-navy">{rx.doctor_name}</h3>
              <p className="text-xs text-aarogen-muted">
                Issued {new Date(rx.issued_at).toLocaleDateString()}
                {rx.diagnosis ? ` · Diagnosis: ${rx.diagnosis}` : ""}
              </p>
            </div>
            <VerificationStatusBadge status={rx.verification_status} />
          </div>
          <ul className="mt-3 divide-y divide-aarogen-border text-xs">
            {rx.medications.map((med, idx) => (
              <li key={`${rx.id}-${idx}`} className="flex flex-wrap justify-between gap-2 py-2">
                <span className="font-medium text-aarogen-ink">{med.name}</span>
                <span className="text-aarogen-muted">
                  {med.dosage} · {med.frequency}
                  {med.duration ? ` (${med.duration})` : ""}
                </span>
              </li>
            ))}
          </ul>
        </article>
      ))}
    </div>
  );
}
