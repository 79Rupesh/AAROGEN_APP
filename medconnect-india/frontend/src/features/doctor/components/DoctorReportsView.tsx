"use client";
import {checkBundle,reportVersion} from "@/lib/reportVersion";

import React, { useEffect, useMemo, useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { doctorService } from "../services/doctor.service";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { DoctorVaultPanel } from "./DoctorVaultPanel";
import { computeBlobSha256Hex, decryptReportPdf, KeyCapsule, verifyReportSignature } from "@/lib/crypto";
import { getActiveDoctorPrivateKey } from "@/lib/keystore";
import { EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";
import { Download, Eye, FileText, Search, ShieldAlert, ShieldCheck } from "lucide-react";
import type { DoctorVerifiedEnvelope } from "../types/doctor.types";

export function DoctorReportsView() {
  const { overview, reports, isLoading, error, refresh } = useDoctorPortalData({ overview: true, reports: true });
  const [search, setSearch] = useState("");
  const [labFilter, setLabFilter] = useState("ALL");
  const [dateFilter, setDateFilter] = useState("");
  const [inspectingId, setInspectingId] = useState<string | null>(null);
  const [inspected, setInspected] = useState<DoctorVerifiedEnvelope | null>(null);
  const [errMsg, setErrMsg] = useState<string | null>(null);

  useEffect(() => {
    return () => {
      if (inspected?.pdf_blob_url) URL.revokeObjectURL(inspected.pdf_blob_url);
    };
  }, [inspected]);

  const labs = useMemo(() => Array.from(new Set(reports.map((r) => r.laboratory_name))).sort(), [reports]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return reports.filter((r) => {
      const matchQ =
        !q ||
        r.patient_name.toLowerCase().includes(q) ||
        r.report_number.toLowerCase().includes(q) ||
        r.laboratory_name.toLowerCase().includes(q) ||
        (r.permanent_patient_id || "").toLowerCase().includes(q);
      const matchLab = labFilter === "ALL" || r.laboratory_name === labFilter;
      const matchDate = !dateFilter || r.signed_at.slice(0, 10) >= dateFilter;
      return matchQ && matchLab && matchDate;
    });
  }, [reports, search, labFilter, dateFilter]);

  async function handleInspect(reportId: string) {
    setErrMsg(null);
    setInspectingId(reportId);
    try {
      if (inspected?.pdf_blob_url) URL.revokeObjectURL(inspected.pdf_blob_url);
      const data = await doctorService.getEncryptedReport(reportId);
      checkBundle(reportId, data);

      const sigValid =
        data.signature_ed25519 && data.signer_public_key_hex && data.metadata_payload
          ? verifyReportSignature(
              String(data.metadata_payload),
              String(data.signature_ed25519),
              String(data.signer_public_key_hex)
            )
          : false;

      let pdfBlobUrl: string | null = null;
      let hashVerified = false;
      let verifiedSigAndHash = sigValid;
      let blockedReason: string | null = (data.decryption_blocked_reason as string) || null;

      const doctorPriv = getActiveDoctorPrivateKey();
      if (data.decryption_allowed && data.re_encrypted_key_capsule && data.ciphertext && data.nonce) {
        if (!doctorPriv) {
          blockedReason = "Unlock your Doctor X25519 Vault above to decrypt the PDF inside your browser.";
        } else {
          const cap = data.re_encrypted_key_capsule as KeyCapsule;
          const pdfBlob = await decryptReportPdf(
            String(data.ciphertext),
            String(data.nonce),
            cap,
            doctorPriv,
            cap.aad_context
          );
          const computedSha = await computeBlobSha256Hex(pdfBlob);
          hashVerified = computedSha.toLowerCase() === String(data.content_sha256 || "").toLowerCase();
          const pdfBound =
            Boolean(data.metadata_payload) &&
            String(data.metadata_payload).toLowerCase().includes(computedSha.toLowerCase());
          if (!hashVerified || !pdfBound || !sigValid) {
            verifiedSigAndHash = false;
            blockedReason = "Integrity verification failed: SHA-256 or Ed25519 signature mismatch.";
          } else {
            pdfBlobUrl = URL.createObjectURL(pdfBlob);
          }
        }
      }

      setInspected({
        report_number: String(data.report_number || ""),
        test_title: String(data.test_title || ""),
        laboratory_name: String(data.laboratory_name || ""),
        content_sha256: String(data.content_sha256 || ""),
        signature_valid: verifiedSigAndHash,
        hash_verified: hashVerified,
        has_re_encrypted_capsule: Boolean(data.has_re_encrypted_capsule),
        decryption_allowed: Boolean(data.decryption_allowed),
        decryption_blocked_reason: blockedReason,
        pdf_blob_url: pdfBlobUrl,
        reported_at: String(data.reported_at || ""),
      });
    } catch (err: unknown) {
      setErrMsg(err instanceof Error ? err.message : "Failed to inspect authorized report.");
    } finally {
      setInspectingId(null);
    }
  }

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Authorized Medical Reports"
        subtitle="Consent-governed diagnostic reports decrypted strictly in your browser using patient re-wrapped X25519 key capsules."
        currentPage="Medical Reports"
      />

      <DoctorVaultPanel overview={overview} onChanged={refresh} />

      {errMsg && (
        <div role="alert" className="p-4 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-800 flex items-start gap-2">
          <ShieldAlert className="w-4 h-4 shrink-0 mt-0.5" />
          <span>{errMsg}</span>
        </div>
      )}

      <section className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm grid grid-cols-1 sm:grid-cols-3 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-2.5" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search patient, Health ID, or report..."
            className="w-full pl-9 pr-3 py-2 rounded-xl border border-slate-300 text-xs"
          />
        </div>
        <select
          value={labFilter}
          onChange={(e) => setLabFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
        >
          <option value="ALL">All Laboratories</option>
          {labs.map((l) => (
            <option key={l} value={l}>
              {l}
            </option>
          ))}
        </select>
        <input
          type="date"
          value={dateFilter}
          onChange={(e) => setDateFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
        />
      </section>

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load authorized reports" message={error} onRetry={refresh} />
      ) : filtered.length === 0 ? (
        <EmptyState
          title="No Authorized Reports Found"
          description="Only reports covered by active, unexpired patient consent grants are accessible here."
        />
      ) : (
        <div className="space-y-3">
          {filtered.map((rep) => (
            <div
              key={rep.report_id}
              className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col md:flex-row md:items-center justify-between gap-4"
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2 flex-wrap">
                  <FileText className="w-4 h-4 text-[#087E8B]" />
                  <span className="text-sm font-bold text-[#123D50]">{rep.patient_name}</span>
                  <code className="px-2 py-0.5 rounded bg-[#F3F8FA] text-[11px] font-mono border border-slate-200">
                    {rep.report_number} · {reportVersion(rep).text}
                  </code>
                </div>
                <div className="text-xs text-[#647782]">
                  {rep.laboratory_name} &bull; Signed {new Date(rep.signed_at).toLocaleDateString("en-IN")} &bull; Consent expires{" "}
                  {new Date(rep.consent_expires_at).toLocaleDateString("en-IN")}
                </div>
              </div>
              <button
                type="button"
                disabled={reportVersion(rep).blocked || inspectingId === rep.report_id}
                onClick={() => handleInspect(rep.report_id)}
                className="inline-flex items-center gap-1.5 px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
              >
                <Eye className="w-3.5 h-3.5" />
                {inspectingId === rep.report_id ? "Verifying & Decrypting..." : "Verify & Decrypt PDF"}
              </button>
            </div>
          ))}
        </div>
      )}

      {inspected && (
        <section className="bg-white rounded-2xl border border-slate-200 p-5 shadow-md space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-slate-200 pb-3">
            <div>
              <h3 className="text-sm font-bold text-[#123D50]">
                {inspected.test_title} ({inspected.report_number})
              </h3>
              <p className="text-xs text-[#647782]">{inspected.laboratory_name}</p>
            </div>
            <div className="flex flex-wrap items-center gap-2">
              <StatusBadge
                label={inspected.signature_valid ? "Ed25519 + SHA-256 Verified" : "Verification Incomplete"}
                tone={inspected.signature_valid ? "success" : "warning"}
              />
              {inspected.pdf_blob_url && (
                <a
                  href={inspected.pdf_blob_url}
                  download={`${inspected.report_number}.pdf`}
                  className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#087E8B] text-white text-xs font-semibold"
                >
                  <Download className="w-3.5 h-3.5" />
                  Download
                </a>
              )}
              <button
                type="button"
                onClick={() => {
                  if (inspected.pdf_blob_url) URL.revokeObjectURL(inspected.pdf_blob_url);
                  setInspected(null);
                }}
                className="px-3 py-1.5 rounded-lg bg-[#F3F8FA] border border-slate-200 text-xs font-semibold text-[#123D50]"
              >
                Close
              </button>
            </div>
          </div>

          {inspected.decryption_blocked_reason && !inspected.pdf_blob_url && (
            <div className="p-4 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">
              {inspected.decryption_blocked_reason}
            </div>
          )}

          {inspected.pdf_blob_url && (
            <>
              <div className="flex items-center gap-2 text-xs text-[#647782]">
                <ShieldCheck className="w-4 h-4 text-[#087E8B]" />
                <span>Zero-knowledge browser decryption verified against certified SHA-256 &amp; Ed25519 signature.</span>
              </div>
              <iframe
                src={inspected.pdf_blob_url}
                title={`Doctor PDF viewer ${inspected.report_number}`}
                className="w-full h-[540px] rounded-xl border border-slate-200"
              />
            </>
          )}
        </section>
      )}
    </div>
  );
}
