import React, { useEffect, useRef, useState } from "react";
import { AlertTriangle, UploadCloud } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import { DocumentList } from "@/components/phr/DocumentList";
import { SecureDocumentViewerModal } from "@/components/phr/SecureDocumentViewerModal";
import { ApiError, apiFetch, phrSandboxEnabled } from "@/lib/api/client";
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

function encodeFile(file: File): Promise<string> {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    const fail = () => reject(new Error("Could not read the selected file."));
    reader.onerror = reader.onabort = fail;
    reader.onload = () => {
      const data = String(reader.result).split(",")[1];
      if (!data) return fail();
      resolve(data);
    };
    reader.readAsDataURL(file);
  });
}

interface VaultRow {
  document_id: string;
  title: string;
  provenance: string;
  content_type: string;
  record_date?: string;
  verification_status?: MedicalDocumentSummary["verification_status"];
}

function mapDocument(row: VaultRow): MedicalDocumentSummary {
  if (typeof row?.document_id !== "string" || !row.document_id ||
      typeof row.title !== "string" || typeof row.content_type !== "string") {
    throw new Error("Invalid document listing");
  }
  return {
    id: row.document_id, file_name: row.title, mime_type: row.content_type,
    uploaded_at: row.record_date ?? "",
    source_type: row.provenance === "PATIENT_UPLOADED" ? "PATIENT_UPLOAD" :
      row.provenance === "LAB_SIGNED" ? "LAB" : row.provenance === "DOCTOR_AUTHORED" ? "DOCTOR" : "PHR",
    verification_status: row.verification_status ?? "PENDING",
  };
}

export function PatientDocumentsPage() {
  const { user } = useAuth();
  const subject = user?.global_patient_id;
  return <PatientDocuments key={subject} subject={subject}/>;
}

function PatientDocuments({subject}: {subject?: string | null}) {
  const retryKey = useRef<string | null>(null);
  const pending = useRef(false);
  const [documents, setDocuments] = useState<MedicalDocumentSummary[] | null>(null);
  const [listError, setListError] = useState(false);
  const [listing, setListing] = useState({offset:0});
  const loadPage = (offset:number) => {
    setDocuments(null);
    setListError(false);
    setListing({offset});
  };
  useEffect(() => {
    if (!subject || !phrSandboxEnabled) return;
    const controller = new AbortController();
    const path = endpoints.phrSandboxPlanned.documents(encodeURIComponent(subject));
    const query = listing.offset ? `?offset=${listing.offset}` : "";
    void apiFetch<VaultRow[]>(path + query, {
      signal:controller.signal, cache:"no-store", redirect:"error",
    }).then(rows => {
      if (!controller.signal.aborted) setDocuments(rows.map(mapDocument));
    }).catch(() => {
      if (!controller.signal.aborted) setListError(true);
    });
    return () => controller.abort();
  }, [subject, listing]);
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
    retryKey.current = null;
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
    if (!selectedFile || !subject || !phrSandboxEnabled || pending.current) return;
    pending.current = true;
    const form = e.currentTarget;

    setUploading(true);
    setProgress(25);
    setUploadError(null);
    setUploadSuccess(null);

    try {
      retryKey.current ??= crypto.randomUUID();
      const content = await encodeFile(selectedFile);
      setProgress(60);
      const uploaded = await apiFetch<Partial<MedicalDocumentSummary> & {document_id?:string}>(
        endpoints.phrSandboxPlanned.uploadDocument(encodeURIComponent(subject)),
        {
          method: "POST",
          headers: {"Idempotency-Key":retryKey.current},
          body: JSON.stringify({title:docType, category:"PATIENT_UPLOAD", content_type:selectedFile.type,
            filename:selectedFile.name, file_base64:content}),
          cache:"no-store",
          redirect:"error",
        }
      );
      const id = uploaded.document_id || uploaded.id;
      if (!id) throw new Error("The server did not confirm document storage.");
      retryKey.current = null;
      form.querySelector<HTMLInputElement>("#doc-file")!.value = "";
      setProgress(100);
      loadPage(0);
      setSelectedFile(null);
      // The server stores the selected category as the title, not the local filename.
      setUploadSuccess(selectedFile.name);
    } catch (err) {
      const status = err instanceof ApiError ? err.status : undefined;
      if (status === 503) {
        setUploadError("Document storage is unavailable. Retry when service is restored.");
      } else if (status === 404 || status === 501) {
        setUploadError(
          "VAULT-002 upload route (/phr/patients/{id}/documents/upload) is implemented in sandbox and awaiting production router activation."
        );
      } else {
        setUploadError(err instanceof Error ? err.message : "Document upload failed.");
      }
    } finally {
      pending.current = false;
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

        {!phrSandboxEnabled || !subject ? (
          <p role="status">Secure upload is unavailable for this account or environment.</p>
        ) : <form onSubmit={handleUpload} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2">
            <div>
              <label htmlFor="doc-category" className="block text-xs font-semibold text-aarogen-navy">
                Document Category
              </label>
              <select
                id="doc-category"
                value={docType}
                disabled={uploading}
                onChange={(e) => { retryKey.current = null; setDocType(e.target.value); }}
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
                disabled={uploading}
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
              <span className="break-all">{uploadSuccess}</span>
              <p>Document uploaded to VAULT-002 and marked UNVERIFIED pending clinical verification.</p>
            </div>
          )}

          <Button type="submit" disabled={!selectedFile} isLoading={uploading}>
            <UploadCloud className="h-4 w-4" aria-hidden="true" />
            <span>Upload Document</span>
          </Button>
        </form>}
      </Card>

      <Card title="My Medical Documents" subtitle="Clinical files and patient uploads">
        {!phrSandboxEnabled || !subject ? <p>Document history unavailable.</p> :
          listError ? <div role="alert">Could not load documents. <button type="button"
            onClick={() => loadPage(listing.offset)}>Retry</button></div> :
          documents === null ? <p role="status">Loading documents…</p> :
          <>
            <DocumentList documents={documents} onView={setViewerDoc} />
            {listing.offset > 0 && <Button type="button"
              onClick={() => loadPage(listing.offset - 25)}>Previous documents</Button>}
            {documents.length === 25 && <Button type="button"
              onClick={() => loadPage(listing.offset + 25)}>Next documents</Button>}
          </>}
      </Card>

      {viewerDoc && subject && (
        <SecureDocumentViewerModal
          patientId={subject}
          documentId={viewerDoc.id}
          title={viewerDoc.file_name}
          onClose={() => setViewerDoc(null)}
        />
      )}
    </div>
  );
}
