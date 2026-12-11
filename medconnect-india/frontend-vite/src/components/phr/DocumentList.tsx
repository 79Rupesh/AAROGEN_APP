import { FileText } from "lucide-react";
import { DataTable, type Column } from "@/components/ui/DataTable";
import type { MedicalDocumentSummary } from "@/lib/api/types";
import { VerificationStatusBadge } from "./VerificationStatusBadge";

export function DocumentList({ documents }: { documents: MedicalDocumentSummary[] }) {
  const columns: Column<MedicalDocumentSummary>[] = [
    {
      key: "file_name",
      header: "Document",
      render: (doc) => (
        <div className="flex items-center gap-2">
          <FileText className="h-4 w-4 text-aarogen-blue" aria-hidden="true" />
          <span className="font-medium text-aarogen-navy">{doc.file_name}</span>
        </div>
      ),
    },
    {
      key: "source",
      header: "Origin",
      render: (doc) => <span className="text-xs text-aarogen-muted">{doc.source_type}</span>,
    },
    {
      key: "verification",
      header: "Verification",
      render: (doc) => <VerificationStatusBadge status={doc.verification_status} />,
    },
    {
      key: "uploaded",
      header: "Uploaded",
      render: (doc) => (
        <span className="text-xs text-aarogen-muted">
          {new Date(doc.uploaded_at).toLocaleDateString()}
        </span>
      ),
    },
  ];

  return (
    <DataTable
      columns={columns}
      rows={documents}
      rowKey={(d) => d.id}
      emptyTitle="No medical documents uploaded"
      emptyDescription="Patient-uploaded historical records and verified clinical PDFs will appear here."
    />
  );
}
