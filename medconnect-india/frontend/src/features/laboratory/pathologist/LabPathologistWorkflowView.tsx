"use client";

import React, { useEffect, useState } from "react";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { laboratoryService } from "../services/laboratory.service";
import { LabModuleHeader } from "../shared/LabModuleHeader";
import { ed25519 } from "@noble/curves/ed25519.js";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { base64ToUint8Array, computeBlobSha256Hex, encryptAesGcm, hexToUint8Array, uint8ArrayToHex, uint8ArrayToBase64, wrapDekForRecipient } from "@/lib/crypto";
import { FileCheck, FileSignature } from "lucide-react";

export function LabPathologistWorkflowView({
  mode,
}: {
  mode: "RESULT_REVIEW" | "DIGITAL_SIGNATURE";
}) {
  const { user, activeLab, labId } = useLaboratoryData({});
  const [resultId, setResultId] = useState("");
  const [supersedes,setSupersedes] = useState("");
  const [reason,setReason] = useState("");
  const [pdf, setPdf] = useState<File | null>(null);
  const [keyFile, setKeyFile] = useState<File | null>(null);
  const [orderId, setOrderId] = useState("");
  useEffect(() => {
    const query = new URLSearchParams(window.location.search);
    setOrderId(query.get("order") || ""); setSupersedes(query.get("report") || ""); setResultId(query.get("result") || "");
  }, []);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  function download(name: string, content: string) {
    const href = URL.createObjectURL(new Blob([content], { type: "application/octet-stream" }));
    const a = document.createElement("a"); a.href = href; a.download = name; a.click();
    setTimeout(() => URL.revokeObjectURL(href), 1000);
  }

  async function exportEnrollment() {
    try {
      if (!keyFile || keyFile.size > 128 || !user || !labId) throw new Error("Select your signing key file first.");
      const raw = (await keyFile.text()).trim();
      if (!/^[a-f0-9]{64}$/i.test(raw)) throw new Error("Invalid signing key file.");
      const seed = hexToUint8Array(raw);
      try {
        const pub = uint8ArrayToHex(ed25519.getPublicKey(seed));
        const challenge = new TextEncoder().encode(`enroll:${user.id}:${labId}:${pub}`);
        download("aarogen-public-enrollment.json", JSON.stringify({ pathologist_user_id: user.id, public_key_hex: pub,
          proof_of_possession_b64: uint8ArrayToBase64(ed25519.sign(challenge, seed)) }));
      } finally { seed.fill(0); }
    } catch (err) { setMsg({ type: "error", text: err instanceof Error ? err.message : "Enrollment failed." }); }
  }

  async function handleVerify(e: React.FormEvent) {
    e.preventDefault();
    if (!labId || !resultId.trim()) return;
    setBusy(true);
    setMsg(null);
    try {
      await laboratoryService.verifyResult(labId, resultId.trim());
      setMsg({ type: "success", text: "Result verified by Pathologist via backend authorization." });
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Verification failed." });
    } finally {
      setBusy(false);
    }
  }

  async function handleSign(e: React.FormEvent) {
    e.preventDefault();
    if (!labId || !orderId.trim()) return;
    setBusy(true);
    setMsg(null);
    try {
      const order = orderId.trim().toLowerCase();
      let report: Blob | null = pdf;
      if (!report) {
        const rendered = await apiFetch("/laboratories/"+labId+"/orders/"+encodeURIComponent(order)+"/verified-pdf");
        if (!rendered.ok) throw Error(await getApiErrorMessage(rendered));
        report = await rendered.blob();
      }
      if (report.size > 5_000_000 || !keyFile || keyFile.size > 128) throw new Error("Choose your signing key file. The PDF limit is 5 MB.");
      if (!(await report.slice(0,5).text()).startsWith("%PDF-")) throw new Error("Invalid report PDF.");
      const recipientRes = await apiFetch(`/laboratories/${labId}/orders/${encodeURIComponent(order)}/recipient`);
      if (!recipientRes.ok) throw new Error(await getApiErrorMessage(recipientRes));
      const { public_key: recipient } = await recipientRes.json();
      const secret = (await keyFile.text()).trim();
      if (!/^[a-f0-9]{64}$/i.test(secret)) throw new Error("Choose a hex-encoded Ed25519 signing seed.");
      const signingKey = hexToUint8Array(secret);
      const dek = crypto.getRandomValues(new Uint8Array(32));
      try {
        const hash = await computeBlobSha256Hex(report);
        const reasonHash = supersedes ? await computeBlobSha256Hex(new Blob([reason.trim()])) : "";
        const suffix = supersedes ? ":amends:"+supersedes.trim().toLowerCase()+":"+reasonHash : "";
        const signed = new TextEncoder().encode(`aarogen-report:v1:${labId}:${order}:${recipient}:${hash}` + suffix);
        const encrypted = await encryptAesGcm(new Uint8Array(await report.arrayBuffer()), dek);
        const capsule = await wrapDekForRecipient(dek, base64ToUint8Array(recipient), "");
        const res = await apiFetch(`/laboratories/${labId}/reports/sign`, {
          method: "POST", headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ supersedes: supersedes.trim() || undefined, amendment_reason: reason.trim() || undefined, order_id: order, report_pdf_hash: hash, signature_ed25519: uint8ArrayToBase64(ed25519.sign(signed, signingKey)),
            recipient_public_key: recipient, ciphertext: uint8ArrayToBase64(encrypted.ciphertext), nonce: uint8ArrayToBase64(encrypted.nonce), key_capsule: capsule }),
        });
        if (!res.ok) throw new Error(await getApiErrorMessage(res));
      } finally {
        signingKey.fill(0);
        dek.fill(0);
      }
      setMsg({ type: "success", text: "Report digitally signed with Pathologist Ed25519 key and encrypted." });
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Digital signing failed." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle="Pathologist"
        baseHref="/dashboard/pathologist"
        title={mode === "RESULT_REVIEW" ? "Clinical Result Review & Verification" : "Ed25519 Digital Report Signing"}
        subtitle={
          mode === "RESULT_REVIEW"
            ? "Verify technician-entered analytical results and record clinical review notes."
            : "Sign verified diagnostic reports using your authoritative Ed25519 Pathologist key."
        }
        currentPage={mode === "RESULT_REVIEW" ? "Result Review" : "Digital Signature"}
        labName={activeLab?.laboratory_name}
      />

      {msg && (
        <div
          className={`p-4 rounded-xl text-xs border ${
            msg.type === "success"
              ? "bg-emerald-50 border-emerald-200 text-emerald-900"
              : "bg-rose-50 border-rose-200 text-rose-900"
          }`}
        >
          {msg.text}
        </div>
      )}

      {mode === "RESULT_REVIEW" ? (
        <form onSubmit={handleVerify} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4 max-w-xl">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <FileCheck className="w-4 h-4 text-[#087E8B]" />
            Verify Result by Result ID
          </div>
          <input
            type="text"
            required
            value={resultId}
            onChange={(e) => setResultId(e.target.value)}
            placeholder="Result UUID"
            className="w-full px-3 py-2.5 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <button
            type="submit"
            disabled={busy}
            className="px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
          >
            {busy ? "Verifying..." : "Verify Clinical Result"}
          </button>
        </form>
      ) : (
        <form onSubmit={handleSign} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-4 max-w-xl">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <FileSignature className="w-4 h-4 text-[#087E8B]" />
            Sign &amp; Release Encrypted Report
          </div>
          <input
            type="text"
            required
            value={orderId}
            onChange={(e) => setOrderId(e.target.value)}
            placeholder="Diagnostic Order UUID"
            className="w-full px-3 py-2.5 rounded-xl border border-slate-300 font-mono text-xs"
          />
          <details className="rounded-lg border p-3 text-sm">
            <summary className="cursor-pointer font-medium">Set up a signing key</summary>
            <p className="my-2">Keep your private key file in secure storage. Select it below, then send the public enrollment request to your lab administrator.</p>
            <button type="button" className="mr-4 underline" onClick={() => {
              const seed = crypto.getRandomValues(new Uint8Array(32));
              download("aarogen-private-signing.key", uint8ArrayToHex(seed)); seed.fill(0);
            }}>Create private key file</button>
            <button type="button" className="underline" onClick={exportEnrollment}>Download public enrollment request</button>
          </details>
          <details className="space-y-2"><summary>Amend a previously released report</summary>
            <label className="block">Latest report ID<input className="block w-full rounded border p-2" value={supersedes} onChange={e=>setSupersedes(e.target.value)}/></label>
            <label className="block">Reason for correction<input className="block w-full rounded border p-2" maxLength={480} required={Boolean(supersedes)} value={reason} onChange={e=>setReason(e.target.value)}/></label></details>
          <label className="block text-sm font-medium">Optional signed-off PDF · leave blank to generate from verified results
            <input type="file" accept="application/pdf" onChange={e => setPdf(e.target.files?.[0] ?? null)} className="mt-1 block" />
          </label>
          <label className="block text-sm font-medium">Enrolled Ed25519 signing key file
            <input type="file" required onChange={e => setKeyFile(e.target.files?.[0] ?? null)} className="mt-1 block" />
          </label>
          <button
            type="submit"
            disabled={busy}
            className="px-5 py-2.5 rounded-xl bg-[#123D50] hover:bg-[#0D2F3F] disabled:opacity-50 text-white text-xs font-semibold"
          >
            {busy ? "Signing..." : "Digitally Sign Report (Ed25519)"}
          </button>
        </form>
      )}
    </div>
  );
}
