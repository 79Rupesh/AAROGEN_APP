"use client";

import React, { useEffect, useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { apiFetch, getApiErrorMessage } from "@/lib/api";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { EmptyState, LoadingSkeleton } from "@/components/ui";
import { TestTube } from "lucide-react";
import type { LabCatalogTestItem } from "../types/doctor.types";

export function DoctorTestOrdersView() {
  const { patients, overview, isLoading } = useDoctorPortalData({ patients: true, overview: true });
  const [selectedPatient, setSelectedPatient] = useState("");
  const [saving, setSaving] = useState(false);
  const [catalog, setCatalog] = useState<LabCatalogTestItem[]>([]);
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [selectedTestIds, setSelectedTestIds] = useState<string[]>([]);
  const [indication, setIndication] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    let current = true;
    setCatalog([]); setSelectedTestIds([]); setNotice(null);
    if (!selectedPatient) { setCatalogLoading(false); return; }
    setCatalogLoading(true);
    (async () => {
      const res = await apiFetch(`/doctors/consents/${selectedPatient}/catalog`);
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      const data = await res.json();
      if (current) setCatalog(data);
    })().catch((err: Error) => { if (current) setNotice(err.message); })
      .finally(() => { if (current) setCatalogLoading(false); });
    return () => { current = false; };
  }, [selectedPatient]);

  function toggleTest(id: string) {
    setSelectedTestIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  }

  async function handleOrder(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedPatient || selectedTestIds.length === 0 || !indication.trim()) {
      setNotice("Please select a patient, laboratory, at least one catalog test, and clinical indication.");
      return;
    }
    setSaving(true);
    try {
      const res = await apiFetch("/doctors/test-orders", { method: "POST", headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ consent_id: selectedPatient, test_codes: selectedTestIds, indication: indication.trim() }) });
      if (!res.ok) throw new Error(await getApiErrorMessage(res));
      setNotice(`Order ${(await res.json()).order_number} sent to the laboratory.`);
      setSelectedTestIds([]); setIndication("");
    } catch (err) { setNotice(err instanceof Error ? err.message : "Order failed."); }
    finally { setSaving(false); }
  }

  if (isLoading) return <LoadingSkeleton rows={5} />;

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Laboratory Test Orders"
        subtitle="Browse verified AAROGEN laboratory test catalogs and prepare diagnostic test orders."
        currentPage="Test Orders"
      />

      <p className="rounded-xl bg-teal-50 p-3 text-sm">Choose a patient who has authorized care at a laboratory. Its active test catalog will appear below.</p>

      <form onSubmit={handleOrder} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
        <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
          <TestTube className="w-4 h-4 text-[#087E8B]" />
          Create Diagnostic Test Order
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Authorized Patient</label>
            <select
              value={selectedPatient}
              onChange={(e) => setSelectedPatient(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
            >
              <option value="">Select authorized patient...</option>
              {patients.filter(p => p.clinical_access).map((p) => (
                <option key={p.consent_id} value={p.consent_id}>
                  {p.full_name} · {p.disclosing_lab_name}
                </option>
              ))}
            </select>
          </div>

        </div>

        <div className="space-y-2">
          <div className="text-xs font-semibold text-[#123D50]">Available Laboratory Test Catalog</div>
          {catalogLoading ? (
            <LoadingSkeleton rows={3} />
          ) : catalog.length === 0 ? (
            <EmptyState
              title="No Catalog Tests Returned"
              description="This laboratory currently has no published catalog tests or catalog access requires tenant authorization."
            />
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-2.5 max-h-60 overflow-y-auto p-1">
              {catalog.map((t) => {
                const label = t.test_name || t.name || t.test_code || t.id;
                const checked = selectedTestIds.includes(t.test_code || "");
                return (
                  <label
                    key={t.id}
                    className={`p-3 rounded-xl border text-xs flex items-start gap-2 cursor-pointer ${
                      checked ? "bg-[#E1EEF4] border-[#087E8B]" : "bg-[#F3F8FA] border-slate-200"
                    }`}
                  >
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleTest(t.test_code || "")}
                      className="mt-0.5"
                    />
                    <div>
                      <div className="font-bold text-[#123D50]">{label}</div>
                      {t.test_code && <div className="font-mono text-[11px] text-[#647782]">{t.test_code}</div>}
                    </div>
                  </label>
                );
              })}
            </div>
          )}
        </div>

        <div>
          <label className="block text-xs font-semibold text-[#123D50] mb-1">Clinical Indication</label>
          <input
            type="text"
            maxLength={128} value={indication}
            onChange={(e) => setIndication(e.target.value)}
            placeholder="Reason for diagnostic testing"
            className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
          />
        </div>

        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}

        <button
          type="submit" disabled={saving || !overview?.is_doctor_verified}
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Place test order
        </button>
      </form>
    </div>
  );
}
