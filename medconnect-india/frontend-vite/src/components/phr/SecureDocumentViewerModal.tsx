import { useCallback, useEffect, useState } from "react";
import { Download, ShieldAlert, ShieldCheck, X } from "lucide-react";
import { Button } from "@/components/ui/Button";
import { ErrorState, LoadingState } from "@/components/ui/States";
import { ApiError, apiFetch, getCookie } from "@/lib/api/client";
import { endpoints } from "@/lib/api/endpoints";
import type { DownloadGrantResponse } from "@/lib/api/types";

interface SecureDocumentViewerModalProps {
  patientId: string;
  documentId: string;
  title: string;
  onClose: () => void;
}

export function SecureDocumentViewerModal({
  patientId,
  documentId,
  title,
  onClose,
}: SecureDocumentViewerModalProps) {
  const [blobUrl, setBlobUrl] = useState<string | null>(null);
  const [mimeType, setMimeType] = useState<string>("application/pdf");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; status?: number } | null>(null);

  const fetchDocument = useCallback(async () => {
    setLoading(true);
    setError(null);

    try {
      const grant = await apiFetch<DownloadGrantResponse>(
        endpoints.phrSandboxPlanned.downloadGrant(patientId, documentId),
        { method: "POST" }
      );

      if (!grant?.token) {
        throw new Error("Short-lived download grant token was not returned by server.");
      }

      const headers = new Headers();
      headers.set("X-Document-Token", grant.token);
      const csrf = getCookie("csrf_token");
      if (csrf) headers.set("X-CSRF-Token", csrf);

      const res = await fetch(
        `/api/v1${endpoints.phrSandboxPlanned.downloadDocument(patientId, documentId)}`,
        {
          method: "GET",
          headers,
          credentials: "include",
          cache: "no-store",
        }
      );

      if (!res.ok) {
        let detail = `Secure download failed (HTTP ${res.status}).`;
        try {
          const json = (await res.json()) as { detail?: string };
          if (json?.detail) detail = json.detail;
        } catch {
          // ignore non-json error body
        }
        throw new ApiError(detail, res.status);
      }

      const contentType = res.headers.get("content-type") || "application/pdf";
      const blob = await res.blob();
      const objectUrl = URL.createObjectURL(blob);
      setMimeType(contentType);
      setBlobUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return objectUrl;
      });
    } catch (err) {
      const status = err instanceof ApiError ? err.status : undefined;
      let message = err instanceof Error ? err.message : "Unable to open secure document.";
      if (status === 401) {
        message = "Your session or short-lived document grant expired. Please retry or sign in again.";
      } else if (status === 403) {
        message = "Access denied: missing authorization or revoked consent.";
      } else if (status === 404) {
        message = "Document or VAULT-002 route not found on the server.";
      } else if (status === 422 || status === 409) {
        message = `Document integrity or verification check failed: ${message}`;
      }
      setError({ message, status });
    } finally {
      setLoading(false);
    }
  }, [patientId, documentId]);

  useEffect(() => {
    void fetchDocument();
    return () => {
      setBlobUrl((prev) => {
        if (prev) URL.revokeObjectURL(prev);
        return null;
      });
    };
  }, [fetchDocument]);

  return (
    <div
      role="dialog"
      aria-modal="true"
      aria-label={`Secure Document Viewer: ${title}`}
      className="fixed inset-0 z-50 flex items-center justify-center bg-aarogen-deep-navy/60 p-4"
    >
      <div className="flex max-h-[90vh] w-full max-w-4xl flex-col overflow-hidden rounded-2xl border border-aarogen-border bg-white shadow-xl">
        <header className="flex items-center justify-between gap-3 border-b border-aarogen-border px-5 py-4">
          <div className="flex items-center gap-2">
            <ShieldCheck className="h-5 w-5 text-aarogen-green" aria-hidden="true" />
            <div>
              <h2 className="text-sm font-bold text-aarogen-navy">{title}</h2>
              <p className="text-[11px] text-aarogen-muted">
                VAULT-002 Short-Lived Grant · No-Store Memory Preview
              </p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            {blobUrl && (
              <a
                href={blobUrl}
                download={`${title.replace(/[^a-z0-9-_]+/gi, "_")}.pdf`}
                className="inline-flex items-center gap-1.5 rounded-lg bg-aarogen-blue px-3 py-1.5 text-xs font-medium text-white hover:bg-aarogen-blue-hover"
              >
                <Download className="h-3.5 w-3.5" aria-hidden="true" />
                <span>Download</span>
              </a>
            )}
            <Button variant="ghost" size="sm" onClick={onClose} aria-label="Close document viewer">
              <X className="h-4 w-4" />
            </Button>
          </div>
        </header>

        <div className="flex-1 overflow-auto p-5">
          {loading && <LoadingState message="Requesting short-lived document grant and verifying integrity..." />}
          {error && (
            <div className="space-y-3">
              <ErrorState
                title="Secure Document Access Blocked"
                message={error.message}
                statusCode={error.status}
                onRetry={fetchDocument}
              />
              <p className="flex items-center gap-1.5 text-xs text-aarogen-muted">
                <ShieldAlert className="h-4 w-4" aria-hidden="true" />
                Decrypted documents are never cached in browser localStorage or IndexedDB.
              </p>
            </div>
          )}
          {!loading && !error && blobUrl && (
            mimeType.startsWith("image/") ? (
              <img src={blobUrl} alt={title} className="mx-auto max-h-[70vh] rounded-lg object-contain" />
            ) : (
              <iframe
                src={blobUrl}
                title={title}
                className="h-[68vh] w-full rounded-lg border border-aarogen-border"
              />
            )
          )}
        </div>
      </div>
    </div>
  );
}
