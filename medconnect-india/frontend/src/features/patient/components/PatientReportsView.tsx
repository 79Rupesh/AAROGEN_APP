"use client";
import {checkBundle,reportVersion} from "@/lib/reportVersion";

import React, { useEffect, useMemo, useState } from "react";
import { usePatientPortalData } from "../hooks/usePatientPortalData";
import { patientService } from "../services/patient.service";
import { PatientPortalHeader } from "./PatientPortalHeader";
import { PatientVaultPanel } from "./PatientVaultPanel";
import {
  computeBlobSha256Hex,
  decryptReportPdf,
  KeyCapsule,
  uint8ArrayToBase64,
  verifyReportSignature,
} from "@/lib/crypto";
import { getActivePrivateKey, getActivePublicKey, loadVaultFromStorage } from "@/lib/keystore";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";
import { Download, Eye, FileText, FlaskConical, Search, ShieldAlert, ShieldCheck, X } from "lucide-react";
import type { DecryptedViewerState, PatientReportItem } from "../types/patient.types";

export function PatientReportsView() {
  const { user, reports, isLoading, error, refresh } = usePatientPortalData({ reports: true });
  const [search, setSearch] = useState("");
  const [labFilter, setLabFilter] = useState("ALL");
  const [statusFilter, setStatusFilter] = useState("ALL");
  const [dateFilter, setDateFilter] = useState("");
  const [selectedReport, setSelectedReport] = useState<PatientReportItem | null>(null);
  const [viewer, setViewer] = useState<DecryptedViewerState | null>(null);
  const [decryptingId, setDecryptingId] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  const [actionMessage, setActionMessage] = useState<string | null>(null);
  const [isGeneratingDemo, setIsGeneratingDemo] = useState(false);

  useEffect(() => {
    return () => {
      if (viewer?.blobUrl) {
        URL.revokeObjectURL(viewer.blobUrl);
      }
    };
  }, [viewer]);

  const laboratories = useMemo(
    () => Array.from(new Set(reports.map((r) => r.laboratory_name))).sort(),
    [reports]
  );

  const statuses = useMemo(
    () => Array.from(new Set(reports.map((r) => r.status))).sort(),
    [reports]
  );

  const filteredReports = useMemo(() => {
    return reports.filter((r) => {
      const q = search.trim().toLowerCase();
      const matchesSearch =
        !q ||
        r.test_title.toLowerCase().includes(q) ||
        r.report_number.toLowerCase().includes(q) ||
        r.laboratory_name.toLowerCase().includes(q);
      const matchesLab = labFilter === "ALL" || r.laboratory_name === labFilter;
      const matchesStatus = statusFilter === "ALL" || r.status === statusFilter;
      const matchesDate = !dateFilter || r.reported_at.slice(0, 10) >= dateFilter;
      return matchesSearch && matchesLab && matchesStatus && matchesDate;
    });
  }, [reports, search, labFilter, statusFilter, dateFilter]);

  async function handleDecrypt(report: PatientReportItem) {
    setActionError(null);
    setActionMessage(null);
    const privKey = getActivePrivateKey();
    if (!privKey) {
      setActionError("Please create or unlock your X25519 Decryption Vault above before viewing encrypted PDFs.");
      return;
    }

    setDecryptingId(report.report_id);
    try {
      const bundle = await patientService.getEncryptedReport(report.report_id);
      checkBundle(report.report_id, bundle);
      const pdfBlob = await decryptReportPdf(
        bundle.ciphertext,
        bundle.nonce,
        bundle.key_capsule as KeyCapsule,
        privKey
      );

      let computedSha = "";
      if (bundle.content_sha256) {
        computedSha = await computeBlobSha256Hex(pdfBlob);
        if (computedSha.toLowerCase() !== bundle.content_sha256.toLowerCase()) {
          throw new Error("Integrity check failed: decrypted PDF SHA-256 does not match certified hash.");
        }
      }

      let isSigValid = false;
      if (bundle.signature_ed25519 && bundle.signer_public_key_hex && bundle.metadata_payload) {
        const pdfBound = !computedSha || bundle.metadata_payload.toLowerCase().includes(computedSha.toLowerCase());
        if (pdfBound) {
          isSigValid = verifyReportSignature(
            bundle.metadata_payload,
            bundle.signature_ed25519,
            bundle.signer_public_key_hex
          );
        }
      }

      if (viewer?.blobUrl) {
        URL.revokeObjectURL(viewer.blobUrl);
      }

      if (!isSigValid || !computedSha) throw new Error("Report signature could not be verified.");
      setViewer({
        reportId: report.report_id,
        reportNumber: bundle.report_number,
        testTitle: bundle.test_title,
        labName: bundle.laboratory_name,
        blobUrl: URL.createObjectURL(pdfBlob),
        signatureVerified: isSigValid,
        sha256Hash: bundle.content_sha256 || computedSha,
      });
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : "Failed to decrypt report.");
    } finally {
      setDecryptingId(null);
    }
  }

  async function handleGenerateDemo() {
    setIsGeneratingDemo(true);
    setActionError(null);
    setActionMessage(null);
    try {
      const activePub = getActivePublicKey();
      const savedEnv = loadVaultFromStorage();
      const pubB64 = activePub ? uint8ArrayToBase64(activePub) : savedEnv?.publicKey;
      await patientService.generateDemoReport(pubB64);
      setActionMessage("Demo encrypted report generated and signed by backend test utility.");
      await refresh();
    } catch (err: unknown) {
      setActionError(err instanceof Error ? err.message : "Failed to generate demo report.");
    } finally {
      setIsGeneratingDemo(false);
    }
  }

  return (
    <div className="space-y-6">
      <PatientPortalHeader
        title="Medical Reports"
        subtitle="Zero-knowledge encrypted laboratory reports decrypted and verified inside your browser."
        currentPage="Medical Reports"
        actions={user?.demo_reports_enabled &&
          <button
            type="button"
            onClick={handleGenerateDemo}
            disabled={isGeneratingDemo}
            className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-white border border-slate-200 hover:bg-[#F3F8FA] text-xs font-semibold text-[#123D50] disabled:opacity-50"
          >
            <FlaskConical className="w-4 h-4 text-[#087E8B]" />
            {isGeneratingDemo ? "Generating..." : "Generate Demo Report"}
          </button>
        }
      />

      <PatientVaultPanel />

      {actionError && (
        <div role="alert" className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800 flex items-start gap-2">
          <ShieldAlert className="w-4 h-4 text-rose-700 shrink-0 mt-0.5" />
          <span>{actionError}</span>
        </div>
      )}
      {actionMessage && (
        <div className="p-4 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800">
          {actionMessage}
        </div>
      )}

      {/* Search & Filters */}
      <section className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search report, test, or lab..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] focus:outline-none focus:ring-2 focus:ring-[#087E8B]"
          />
        </div>
        <select
          value={labFilter}
          onChange={(e) => setLabFilter(e.target.value)}
          aria-label="Filter by laboratory"
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
        >
          <option value="ALL">All Laboratories</option>
          {laboratories.map((lab) => (
            <option key={lab} value={lab}>
              {lab}
            </option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          aria-label="Filter by status"
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
        >
          <option value="ALL">All Statuses</option>
          {statuses.map((st) => (
            <option key={st} value={st}>
              {st}
            </option>
          ))}
        </select>
        <input
          type="date"
          value={dateFilter}
          onChange={(e) => setDateFilter(e.target.value)}
          aria-label="Filter reports from date"
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
        />
      </section>

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Failed to load reports" message={error} onRetry={refresh} />
      ) : filteredReports.length === 0 ? (
        <EmptyState
          title="No Matching Reports Found"
          description={
            reports.length === 0
              ? "No encrypted laboratory reports have been published to your account yet."
              : "Adjust your search or date/laboratory filters to view available reports."
          }
        />
      ) : (
        <div className="space-y-3">
          {filteredReports.map((rep) => (
            <div
              key={rep.report_id}
              className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <FileText className="w-4 h-4 text-[#087E8B]" />
                  <span className="text-sm font-bold text-[#123D50]">{rep.test_title}</span>
                  <code className="px-2 py-0.5 rounded bg-[#F3F8FA] text-[11px] font-mono text-[#172B36] border border-slate-200">
                    {rep.report_number} · {reportVersion(rep).text}
                  </code>
                </div>
                <div className="text-xs text-[#647782]">
                  {rep.laboratory_name} &bull; Published {new Date(rep.reported_at).toLocaleString("en-IN")}
                </div>
              </div>

              <div className="flex flex-wrap items-center gap-2">
                <StatusBadge label={rep.status} tone="success" />
                <StatusBadge
                  label={rep.has_patient_capsule ? "Key Capsule Ready" : "No Key Capsule"}
                  tone={rep.has_patient_capsule ? "info" : "warning"}
                />
                <button
                  type="button"
                  onClick={() => setSelectedReport(rep)}
                  className="px-3 py-1.5 rounded-lg bg-[#F3F8FA] hover:bg-slate-200/70 border border-slate-200 text-xs font-semibold text-[#123D50]"
                >
                  Details
                </button>
                <button
                  type="button"
                  disabled={reportVersion(rep).blocked || !rep.has_patient_capsule || decryptingId === rep.report_id}
                  onClick={() => handleDecrypt(rep)}
                  className="inline-flex items-center gap-1.5 px-3.5 py-1.5 rounded-lg bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
                >
                  <Eye className="w-3.5 h-3.5" />
                  {decryptingId === rep.report_id ? "Decrypting..." : "Decrypt & View PDF"}
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Report Metadata Modal */}
      {selectedReport && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="bg-white rounded-2xl border border-slate-200 shadow-xl max-w-lg w-full p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-base font-bold text-[#123D50]">Report Details</h3>
              <button type="button" onClick={() => setSelectedReport(null)} className="p-1 text-slate-500 hover:text-slate-800">
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-3 text-xs">
              <div>
                <div className="text-[#647782]">Report Number</div>
                <div className="font-mono font-bold text-[#123D50]">{selectedReport.report_number}</div>
              </div>
              <div>
                <div className="text-[#647782]">Status</div>
                <div className="font-semibold text-[#172B36]">{selectedReport.status}</div>
              </div>
              <div className="col-span-2">
                <div className="text-[#647782]">Test / Order Reference</div>
                <div className="font-semibold text-[#172B36]">{selectedReport.test_title}</div>
              </div>
              <div className="col-span-2">
                <div className="text-[#647782]">Issuing Laboratory</div>
                <div className="font-semibold text-[#172B36]">{selectedReport.laboratory_name}</div>
              </div>
              <div className="col-span-2">
                <div className="text-[#647782]">Published Timestamp</div>
                <div className="font-semibold text-[#172B36]">
                  {new Date(selectedReport.reported_at).toLocaleString("en-IN")}
                </div>
              </div>
            </div>
          </div>
        </div>
      )}

      {/* Decrypted PDF Viewer */}
      {viewer && (
        <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-md space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200 pb-3">
            <div>
              <h3 className="text-sm font-bold text-[#123D50]">
                {viewer.testTitle} ({viewer.reportNumber})
              </h3>
              <p className="text-xs text-[#647782]">
                {viewer.labName} &bull; SHA-256: <code className="font-mono">{viewer.sha256Hash.slice(0, 16)}...</code>
              </p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge
                label={viewer.signatureVerified ? "Ed25519 Signature Verified" : "Signature Unverified"}
                tone={viewer.signatureVerified ? "success" : "warning"}
              />
              <a
                href={viewer.blobUrl}
                download={`${viewer.reportNumber}.pdf`}
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold"
              >
                <Download className="w-3.5 h-3.5" />
                Download PDF
              </a>
              <button
                type="button"
                onClick={() => {
                  URL.revokeObjectURL(viewer.blobUrl);
                  setViewer(null);
                }}
                className="px-3 py-1.5 rounded-lg bg-[#F3F8FA] border border-slate-200 text-xs font-semibold text-[#123D50]"
              >
                Close
              </button>
            </div>
          </div>
          <div className="flex items-center gap-2 text-xs text-[#647782]">
            <ShieldCheck className="w-4 h-4 text-[#087E8B]" />
            <span>Decrypted strictly inside browser memory using AES-256-GCM + X25519.</span>
          </div>
          <iframe
            src={viewer.blobUrl}
            title={`Decrypted report ${viewer.reportNumber}`}
            className="w-full h-[540px] rounded-xl border border-slate-200"
          />
        </section>
      )}
    </div>
  );
}
