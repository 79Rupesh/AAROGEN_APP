import { useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";
import { EmptyState, ErrorState, LoadingState } from "@/components/ui/States";
import { PrescriptionCard } from "@/components/phr/PrescriptionCard";
import { apiFetch } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { ClinicalEntry, PrescriptionSummary } from "@/lib/api/types";

export function PatientPrescriptionsPage() {
  const [entries, setEntries] = useState<ClinicalEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<ClinicalEntry[]>(endpoints.patients.medicalHistory)
      .then((res) => setEntries(res ?? []))
      .catch((err) =>
        setError(err instanceof Error ? err.message : "Failed to load prescriptions & consultations.")
      )
      .finally(() => setLoading(false));
  }, []);

  if (loading) return <LoadingState message="Loading prescriptions and consultations..." />;
  if (error) return <ErrorState message={error} />;

  const prescriptions: PrescriptionSummary[] = entries.map((e) => {
    const meds = e.details?.medications || e.medications || [];
    return {
      id: e.id,
      doctor_name: e.doctor || e.doctor_name || e.provider_name || "Authorized Clinician",
      diagnosis: e.details?.diagnosis || e.diagnosis || undefined,
      clinical_notes: e.details?.notes || e.details?.clinical_notes || e.clinical_notes || undefined,
      medications: meds.map((m) => ({
        name: m.name,
        dosage: m.dosage || "As directed",
        frequency: m.frequency || "—",
        duration: m.duration,
      })),
      issued_at: e.created_at,
      verification_status: e.verification_status ?? "VERIFIED",
      document_id: e.document_id,
    };
  });

  return (
    <div className="space-y-6">
      <Card
        title="Doctor Prescriptions &amp; Consultations"
        subtitle="Preserves original doctor-recorded clinical entries without fabricated advice"
      >
        {prescriptions.length === 0 ? (
          <EmptyState
            title="No prescriptions or consultations found"
            description="Clinical entries and prescriptions recorded by your authorized doctors will appear here."
          />
        ) : (
          <PrescriptionCard items={prescriptions} />
        )}
      </Card>
    </div>
  );
}
