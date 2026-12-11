import React, { useState } from "react";
import { AlertTriangle, UploadCloud } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { DocumentList } from "@/components/phr/DocumentList";
import { SecureDocumentViewerModal } from "@/components/phr/SecureDocumentViewerModal";
import { ApiError, getCookie } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { MedicalDocumentSummary } from "@/lib/api/types";
import { useAuth } from "@/lib/auth/AuthContext";

const MAX_FILE_BYTES = 10 * 1024 * 1024;
const ALLOWED_MIME_TYPES = new Set([
  "application/pdf",
  "image/png",
  "image/jpeg",
]);

const DOC_CATEGORIES = [
  "Previous Lab Report",
  "Prescription",
  "Discharge Summary",
  "Imaging Report",
  "Vaccination Document",
  "Medical Certificate",
  "Other Medical PDF",
];

export function PatientDocumentsPage() {
  const { user } = useAuth();
  const [documents, setDocuments] = useState<MedicalDocumentSummary[]>([]);
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [docType, setDocType] = useState(DOC_CATEGORIES[0]);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState<number>(0);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const [uploadSuccess, setUploadSuccess] = useState<string | null>(null);
  const [viewerDoc, setViewerDoc] = useState<MedicalDocumentSummary | null>(null);

  const validateFile = (file: File): string | null => {
    if (!ALLOWED_MIME_TYPES.has(file.type)) {
      return "Only PDF, PNG, and JPEG medical documents are supported.";
    }
    if (file.size > MAX_FILE_BYTES) {
      return "File size exceeds the 10 MB upload limit.";
    }
    return null;
  };

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    setUploadError(null);
    setUploadSuccess(null);
    const file = e.target.files?.[0] ?? null;
    if (!file) {
      setSelectedFile(null);
      return;
    }
    const validationError = validateFile(file);
    if (validationError) {
      setUploadError(validationError);
      setSelectedFile(null);
      return;
    }
    setSelectedFile(file);
  };

  const handleUpload = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile || !user?.id) return;

    setUploading(true);
    setProgress(25);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      formData.append("document_type", docType);

      const headers = new Headers();
      const csrf = getCookie("csrf_token");
      if (csrf) headers.set("X-CSRF-Token", csrf);

      setProgress(60);
      const res = await fetch(
        `/api/v1${endpoints.phrSandboxPlanned.uploadDocument(user.id)}`,
        {
          method: "POST",
          headers,
          body: formData,
          credentials: "include",
        }
      );

      if (!res.ok) {
        let msg = `Upload failed (HTTP ${res.status}).`;
        try {
          const data = (await res.json()) as { detail?: string };
          if (data?.detail) msg = data.detail;
        } catch {
          // ignore
        }
        throw new ApiError(msg, res.status);
      }

      const uploaded = (await res.json()) as MedicalDocumentSummary;
      setProgress(100);
      setDocuments((prev) => [
        {
          ...uploaded,
          file_name: uploaded.file_name || selectedFile.name,
          mime_type: uploaded.mime_type || selectedFile.type,
          source_type: "PATIENT_UPLOAD",
          verification_status: "UNVERIFIED",
          uploaded_at: uploaded.uploaded_at || new Date().toISOString(),
        },
        ...prev,
      ]);
      setSelectedFile(null);
      setUploadSuccess("Document uploaded to VAULT-002 and marked UNVERIFIED pending clinical verification.");
    } catch (err) {
      const status = err instanceof ApiError ? err.status : undefined;
      if (status === 404 || status === 501) {
        setUploadError(
          "VAULT-002 upload route (/phr/patients/{id}/documents/upload) is implemented in sandbox and awaiting production router activation."
        );
      } else {
        setUploadError(err instanceof Error ? err.message : "Document upload failed.");
      }
    } finally {
      setUploading(false);
    }
  };

  return (
    <div className="space-y-6">
      <Card
        title="Upload Historical Medical Document"
        subtitle="Patient-uploaded documents are stored encrypted and marked UNVERIFIED until verified"
      >
        <div className="mb-4 flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
          <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0" aria-hidden="true" />
          <span>
            Patient uploads are clearly marked <StatusBadge tone="warning">UNVERIFIED</StatusBadge>{" "}
            and are never represented as authenticated laboratory or doctor records.
          </span>
        </div>

        <form onSubmit={handleUpload} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="doc-category" className="block text-xs font-semibold text-aarogen-navy">
                Document Category
              </label>
              <select
                id="doc-category"
                value={docType}
                onChange={(e) => setDocType(e.target.value)}
                className="mt-1 w-full rounded-lg border border-aarogen-border bg-white px-3 py-2 text-sm"
              >
                {DOC_CATEGORIES.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </div>

            <div>
              <label htmlFor="doc-file" className="block text-xs font-semibold text-aarogen-navy">
                Select File (PDF, PNG, JPEG · max 10 MB)
              </label>
              <input
                id="doc-file"
                type="file"
                accept=".pdf,image/png,image/jpeg"
                onChange={handleFileChange}
                className="mt-1 block w-full text-xs text-aarogen-ink file:mr-3 file:rounded-lg file:border-0 file:bg-aarogen-surface-muted file:px-3 file:py-2 file:text-xs file:font-semibold file:text-aarogen-navy"
              />
            </div>
          </div>

          {uploading && (
            <div className="space-y-1">
              <div className="h-2 w-full overflow-hidden rounded-full bg-aarogen-surface-muted">
                <div
                  className="h-full bg-aarogen-blue transition-all"
                  style={{ width: `${progress}%` }}
                />
              </div>
              <p className="text-[11px] text-aarogen-muted">Uploading encrypted payload ({progress}%)...</p>
            </div>
          )}

          {uploadError && (
            <div role="alert" className="rounded-lg border border-red-200 bg-red-50 p-3 text-xs text-red-800">
              {uploadError}
            </div>
          )}

          {uploadSuccess && (
            <div role="status" className="rounded-lg border border-emerald-200 bg-emerald-50 p-3 text-xs text-emerald-900">
              {uploadSuccess}
            </div>
          )}

          <Button type="submit" disabled={!selectedFile} isLoading={uploading}>
            <UploadCloud className="h-4 w-4" aria-hidden="true" />
            <span>Upload Document</span>
          </Button>
        </form>
      </Card>

      <Card title="My Medical Documents" subtitle="Verified clinical files and patient uploads">
        <DocumentList documents={documents} />
      </Card>

      {viewerDoc && user?.id && (
        <SecureDocumentViewerModal
          patientId={user.id}
          documentId={viewerDoc.id}
          title={viewerDoc.file_name}
          onClose={() => setViewerDoc(null)}
        />
      )}
    </div>
  );
}
