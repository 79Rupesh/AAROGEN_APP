import { Download, FileLock2 } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { StatusBadge } from "@/components/ui/StatusBadge";
import type { PatientReportSummary } from "@/lib/api/types";
import { VerificationStatusBadge } from "./VerificationStatusBadge";

interface LabReportCardProps {
  report: PatientReportSummary;
  onDownload?: (report: PatientReportSummary) => void;
}

export function LabReportCard({ report, onDownload }: LabReportCardProps) {
  const reportId = report.report_id || report.id || "";
  const title =
    report.test_title ||
    report.title ||
    report.test_name ||
    report.report_number ||
    `Diagnostic Report #${reportId.slice(0, 8)}`;
  const displayDate = report.reported_at || report.signed_at || report.created_at;
  const isEncrypted = Boolean(report.has_patient_capsule || report.is_encrypted);

  return (
    <article className="flex flex-wrap items-center justify-between gap-4 rounded-xl border border-aarogen-border bg-white p-4 shadow-sm">
      <div className="space-y-1">
        <div className="flex flex-wrap items-center gap-2">
          <h3 className="text-sm font-semibold text-aarogen-navy">{title}</h3>
          <VerificationStatusBadge status={report.verification_status ?? "VERIFIED"} />
          {isEncrypted && (
            <StatusBadge tone="info">
              <FileLock2 className="h-3 w-3" aria-hidden="true" />
              <span>Encrypted Vault</span>
            </StatusBadge>
          )}
        </div>
        <p className="text-xs text-aarogen-muted">
          {report.laboratory_name ? `${report.laboratory_name} · ` : ""}
          {displayDate ? `Date: ${new Date(displayDate).toLocaleDateString()}` : "Date unavailable"}
          {report.signed_at ? ` · Signed ${new Date(report.signed_at).toLocaleDateString()}` : ""}
        </p>
      </div>

      {onDownload && (
        <Button variant="outline" size="sm" onClick={() => onDownload(report)}>
          <Download className="h-4 w-4" aria-hidden="true" />
          <span>Inspect / Download</span>
        </Button>
      )}
    </article>
  );
}
