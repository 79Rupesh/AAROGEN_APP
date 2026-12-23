import { EmptyState } from "@/components/ui/States";
import { StatusBadge } from "@/components/ui/StatusBadge";
import type { MedicalTimelineItem } from "@/lib/api/types";
import { VerificationStatusBadge } from "./VerificationStatusBadge";

const SOURCE_LABELS: Record<MedicalTimelineItem["source_type"], string> = {
  PHR: "Personal health record",
  LAB: "Diagnostic Lab",
  DOCTOR: "Doctor",
  HOSPITAL: "Hospital",
  IMAGING: "Imaging Centre",
  PATIENT_UPLOAD: "Patient Upload",
};

export function MedicalTimeline({ items }: { items: MedicalTimelineItem[] }) {
  if (items.length === 0) {
    return (
      <EmptyState
        title="No longitudinal records yet"
        description="Verified diagnostic reports, clinical consultations, and uploaded documents linked to your Health ID will appear here."
      />
    );
  }

  return (
    <ol className="relative space-y-4 border-l-2 border-aarogen-border pl-6">
      {items.map((item) => (
        <li key={item.id} className="relative rounded-xl border border-aarogen-border bg-white p-4 shadow-sm">
          <span
            aria-hidden="true"
            className="absolute -left-[31px] top-5 h-3 w-3 rounded-full border-2 border-white bg-aarogen-blue"
          />
          <div className="flex flex-wrap items-start justify-between gap-2">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge tone="neutral">{SOURCE_LABELS[item.source_type]}</StatusBadge>
                <VerificationStatusBadge status={item.verification_status} />
              </div>
              <h3 className="mt-2 text-sm font-semibold text-aarogen-navy">{item.title}</h3>
              <p className="text-xs text-aarogen-muted">
                Source: {item.source_name} · {Number.isFinite(Date.parse(item.recorded_at)) ? new Date(item.recorded_at).toLocaleString() : "Date unavailable"}
              </p>
            </div>
            {typeof item.document_count === "number" && (
              <span className="text-xs font-medium text-aarogen-muted">
                {item.document_count} document(s)
              </span>
            )}
          </div>
          {item.summary && (
            <p className="mt-2 text-xs leading-relaxed text-aarogen-ink">{item.summary}</p>
          )}
        </li>
      ))}
    </ol>
  );
}
