import { recalled } from "@/lib/reportLifecycle";
import { VersionNotice } from "@/components/VersionNotice";
import { useCallback, useEffect, useState } from "react";
import { Lock } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { DoctorReportSummary } from "@/lib/api/types";
import { DoctorEncryptedReportModal } from "./DoctorEncryptedReportModal";

export function DoctorReportsPage() {
  const [reports, setReports] = useState<DoctorReportSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [activeReport, setActiveReport] = useState<DoctorReportSummary | null>(null);

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const list = await apiFetch<DoctorReportSummary[]>(endpoints.doctors.reports);
      setReports(list ?? []);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load authorized reports.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    void loadReports();
  }, [loadReports]);

  if (loading) return <LoadingState message="Loading authorized diagnostic reports..." />;
  if (error) return <ErrorState message={error} onRetry={loadReports} />;

  return (
    <div className="space-y-6">
      <Card
        title="Authorized Diagnostic Lab Reports"
        subtitle="Signed reports within active patient consent scope; unreleased drafts are excluded"
      >
        {reports.length === 0 ? (
          <EmptyState
            title="No authorized reports available"
            description="Final signed reports from consenting patients will appear here."
          />
        ) : (
          <ul className="divide-y divide-aarogen-border text-xs">
            {reports.map((rep) => (
              <li key={rep.report_id} className="flex flex-wrap items-center justify-between gap-3 py-3">
                <div className="space-y-0.5">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-aarogen-navy">
                      {rep.report_number} · {rep.patient_name}
                    </span>
                    <StatusBadge tone="success">Signed</StatusBadge>
                    <VersionNotice item={rep}/>
                  </div>
                  <p className="text-aarogen-muted">
                    {rep.laboratory_name} · Order #{rep.order_number || rep.order_id.slice(0, 8)} ·
                    Signed {new Date(rep.signed_at).toLocaleString()}
                  </p>
                  <p className="font-mono text-[11px] text-aarogen-muted">
                    SHA-256: {rep.content_sha256.slice(0, 16)}… · Consent expires{" "}
                    {new Date(rep.consent_expires_at).toLocaleDateString()}
                  </p>
                </div>

                <Button disabled={recalled(rep)} size="sm" variant="outline" onClick={() => setActiveReport(rep)}>
                  <Lock className="h-3.5 w-3.5" aria-hidden="true" />
                  <span>Decrypt &amp; View</span>
                </Button>
              </li>
            ))}
          </ul>
        )}
      </Card>

      {activeReport && (
        <DoctorEncryptedReportModal report={activeReport} onClose={() => setActiveReport(null)} />
      )}
    </div>
  );
}
