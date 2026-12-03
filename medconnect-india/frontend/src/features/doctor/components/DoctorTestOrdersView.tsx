"use client";

import React, { useEffect, useState } from "react";
import { useDoctorPortalData } from "../hooks/useDoctorPortalData";
import { doctorService } from "../services/doctor.service";
import { DoctorPortalHeader } from "./DoctorPortalHeader";
import { EmptyState, LoadingSkeleton, UnavailableBanner } from "@/components/ui";
import { TestTube } from "lucide-react";
import type { LabCatalogTestItem } from "../types/doctor.types";

export function DoctorTestOrdersView() {
  const { patients, labs, isLoading } = useDoctorPortalData();
  const [selectedPatient, setSelectedPatient] = useState("");
  const [selectedLabId, setSelectedLabId] = useState("");
  const [catalog, setCatalog] = useState<LabCatalogTestItem[]>([]);
  const [catalogLoading, setCatalogLoading] = useState(false);
  const [selectedTestIds, setSelectedTestIds] = useState<string[]>([]);
  const [indication, setIndication] = useState("");
  const [notice, setNotice] = useState<string | null>(null);

  useEffect(() => {
    if (labs.length > 0 && !selectedLabId) {
      setSelectedLabId(labs[0].id);
    }
  }, [labs, selectedLabId]);

  useEffect(() => {
    if (!selectedLabId) return;
    setCatalogLoading(true);
    doctorService
      .getLabCatalog(selectedLabId)
      .then((items) => setCatalog(items))
      .catch(() => setCatalog([]))
      .finally(() => setCatalogLoading(false));
  }, [selectedLabId]);

  function toggleTest(id: string) {
    setSelectedTestIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  }

  function handleValidateOrder(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedPatient || !selectedLabId || selectedTestIds.length === 0 || !indication.trim()) {
      setNotice("Please select a patient, laboratory, at least one catalog test, and clinical indication.");
      return;
    }
    setNotice(
      "Test order validated against live laboratory catalog, but submission requires the backend doctor order endpoint (POST /api/v1/doctors/test-orders)."
    );
  }

  if (isLoading) return <LoadingSkeleton rows={5} />;

  return (
    <div className="space-y-6">
      <DoctorPortalHeader
        title="Laboratory Test Orders"
        subtitle="Browse verified AAROGEN laboratory test catalogs and prepare diagnostic test orders."
        currentPage="Test Orders"
      />

      <UnavailableBanner
        title="Doctor Test Order Submission Endpoint Pending Backend API"
        detail="Active laboratories (GET /doctors/laboratories) and live test catalogs (GET /laboratories/{id}/catalog) are connected below. Submitting and tracking doctor-initiated orders awaits POST /api/v1/doctors/test-orders."
        requirement="POST /api/v1/doctors/test-orders & GET /api/v1/doctors/test-orders"
      />

      <form onSubmit={handleValidateOrder} className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm space-y-5">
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
              {patients.map((p) => (
                <option key={p.consent_id} value={p.global_patient_id}>
                  {p.full_name} ({p.permanent_patient_id})
                </option>
              ))}
            </select>
          </div>
          <div>
            <label className="block text-xs font-semibold text-[#123D50] mb-1">Verified Laboratory</label>
            <select
              value={selectedLabId}
              onChange={(e) => {
                setSelectedLabId(e.target.value);
                setSelectedTestIds([]);
              }}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36] bg-white"
            >
              {labs.map((l) => (
                <option key={l.id} value={l.id}>
                  {l.name} ({l.code})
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
                const checked = selectedTestIds.includes(t.id);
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
                      onChange={() => toggleTest(t.id)}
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
            value={indication}
            onChange={(e) => setIndication(e.target.value)}
            placeholder="Reason for diagnostic testing"
            className="w-full px-3 py-2 rounded-xl border border-slate-300 text-xs text-[#172B36]"
          />
        </div>

        {notice && <div className="p-3 rounded-xl bg-amber-50 border border-amber-200 text-xs text-amber-900">{notice}</div>}

        <button
          type="submit"
          className="px-4 py-2 rounded-xl bg-slate-200 hover:bg-slate-300 text-[#123D50] text-xs font-semibold"
        >
          Validate Test Order
        </button>
      </form>
    </div>
  );
}
