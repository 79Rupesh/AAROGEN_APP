import { recalled } from "@/lib/reportLifecycle";
import { VersionNotice } from "@/components/VersionNotice";
import { useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { LabReportCard } from "@/components/phr/LabReportCard";
import { SecureDocumentViewerModal } from "@/components/phr/SecureDocumentViewerModal";
import { EncryptedReportViewerModal } from "@/components/phr/EncryptedReportViewerModal";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { PatientReportSummary } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";

export function PatientLabReportsPage() {
  const { user } = useAuth();
  const [reports, setReports] = useState<PatientReportSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeVaultDoc, setActiveVaultDoc] = useState<PatientReportSummary | null>(null);
  const [activeEncryptedReport, setActiveEncryptedReport] = useState<PatientReportSummary | null>(null);

  useEffect(() => {
    apiFetch<PatientReportSummary[]>(endpoints.patients.reports)
      .then((res) => setReports(res ?? []))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load lab reports."))
      .finally(() => setLoading(false));
  }, []);

  const handleInspect = (report: PatientReportSummary) => {
    if (report.has_patient_capsule || report.is_encrypted) {
      setActiveEncryptedReport(report);
      return;
    }
    setActiveVaultDoc(report);
  };

  if (loading) return <LoadingState message="Loading diagnostic lab reports..." />;
  if (error) return <ErrorState message={error} />;

  return (
    <div className="space-y-6">
      <Card
        title="Diagnostic Lab Reports"
        subtitle="Final, amended, and historical laboratory reports linked to your Health ID"
      >
        {reports.length === 0 ? (
          <EmptyState
            title="No lab reports found"
            description="Released diagnostic reports from accredited laboratories will appear here."
          />
        ) : (
          <div className="space-y-4">
            {reports.map((report) => {
              const key = report.report_id || report.id || "";
              const statusUpper = (report.status || "").toUpperCase();
              const isPreliminary =
                statusUpper === "PRELIMINARY" || statusUpper === "UNRELEASED" || statusUpper === "DRAFT";
              const isRejected = statusUpper === "REJECTED";
              const isAmended = Boolean(statusUpper === "AMENDED" || report.is_amended || report.verification_status === "AMENDED");

              return (
                <div key={key} className="space-y-2 rounded-xl border border-aarogen-border p-4">
                  <div className="flex flex-wrap items-center gap-2 text-xs">
                    {isPreliminary && (
                      <StatusBadge tone="warning">Preliminary / Unreleased — Not Final</StatusBadge>
                    )}
                    {isRejected && <StatusBadge tone="danger">Rejected Report</StatusBadge>}
                    {isAmended && <StatusBadge tone="warning">Amended (Original Preserved)</StatusBadge>}
                    {report.branch_name && (
                      <span className="text-aarogen-muted">Branch: {report.branch_name}</span>
                    )}
                    {report.pathologist_name && (
                      <span className="text-aarogen-muted">
                        Pathologist: {report.pathologist_name}
                      </span>
                    )}
                  </div>
                  <VersionNotice item={report}/>
                  <LabReportCard
                    report={report}
                    onDownload={!isPreliminary && !isRejected && !recalled(report) ? handleInspect : undefined}
                  />
                </div>
              );
            })}
          </div>
        )}
      </Card>

      {activeVaultDoc && user?.global_patient_id && (
        <SecureDocumentViewerModal
          patientId={user.global_patient_id}
          documentId={activeVaultDoc.report_id || activeVaultDoc.id || ""}
          title={
            activeVaultDoc.test_title ||
            activeVaultDoc.title ||
            activeVaultDoc.test_name ||
            "Lab Report"
          }
          onClose={() => setActiveVaultDoc(null)}
        />
      )}

      {activeEncryptedReport && (
        <EncryptedReportViewerModal
          reportId={activeEncryptedReport.report_id || activeEncryptedReport.id || ""}
          title={
            activeEncryptedReport.test_title ||
            activeEncryptedReport.title ||
            activeEncryptedReport.test_name ||
            "Encrypted Lab Report"
          }
          onClose={() => setActiveEncryptedReport(null)}
        />
      )}
    </div>
  );
}
