"use client";

import React, { useEffect, useState, useCallback } from "react";
import Link from "next/link";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { useAuth } from "@/lib/auth-context";
import { apiFetch } from "@/lib/api";
import { AppIcon, AppIconName } from "@/lib/icons";
import {
  PageHeader,
  StatCard,
  DataTable,
  SearchInput,
  FilterBar,
  StatusBadge,
  UnavailableBanner,
  ErrorState,
  LoadingSkeleton,
  ToastAlert,
} from "@/components/ui";

export interface LabTabConfig {
  id: string;
  label: string;
  iconName: AppIconName;
  mode: "OVERVIEW" | "PATIENTS" | "CATALOG" | "REAGENTS" | "RESOURCES" | "QC" | "CREATE_ORDER" | "FIND_PATIENT" | "REGISTER_PATIENT" | "WORKBENCH_REDIRECT" | "ANALYZER_INFO" | "UNAVAILABLE";
  unavailableDetail?: string;
  unavailableReq?: string;
}

interface LabPatientRow {
  id: string;
  lab_mrn: string;
  blood_group?: string | null;
  is_active: boolean;
  created_at: string;
}

interface CatalogRow {
  id: string;
  code: string;
  name: string;
  department: string;
  specimen_type: string;
  price: number;
}

interface ReagentRow {
  id: string;
  name: string;
  lot_number: string;
  quantity_remaining: number;
  unit: string;
}

interface ResourceRow {
  id: string;
  name: string;
  resource_type: string;
  is_active: boolean;
}

interface QcLotRow {
  id: string;
  analyte_code: string;
  lot_number: string;
  mean_value: number;
  sd_value: number;
}

export function LabPortalShell({
  title,
  subtitle,
  requiredRole,
  tabs,
}: {
  title: string;
  subtitle: string;
  requiredRole: string;
  tabs: LabTabConfig[];
}) {
  const { user } = useAuth();
  const activeLab = user?.memberships?.find((m) => m.is_active);
  const labId = activeLab?.laboratory_id;

  const [activeTabId, setActiveTabId] = useState<string>(tabs[0]?.id || "OVERVIEW");
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [toast, setToast] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const [patients, setPatients] = useState<LabPatientRow[]>([]);
  const [catalog, setCatalog] = useState<CatalogRow[]>([]);
  const [reagents, setReagents] = useState<ReagentRow[]>([]);
  const [resources, setResources] = useState<ResourceRow[]>([]);
  const [qcLots, setQcLots] = useState<QcLotRow[]>([]);

  // Interactive Receptionist / Order forms
  const [regName, setRegName] = useState("");
  const [regPhone, setRegPhone] = useState("");
  const [regBlood, setRegBlood] = useState("");
  const [lookupPhone, setLookupPhone] = useState("");
  const [lookupResult, setLookupResult] = useState<string | null>(null);
  const [orderPatientId, setOrderPatientId] = useState("");
  const [orderTestCode, setOrderTestCode] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const loadLabData = useCallback(async () => {
    if (!labId) return;
    setLoading(true);
    setError(null);
    try {
      const [pRes, cRes, rRes, resRes, qRes] = await Promise.all([
        apiFetch(`/patients/${labId}/patients`),
        apiFetch(`/laboratories/${labId}/catalog`),
        apiFetch(`/laboratories/${labId}/reagents`),
        apiFetch(`/laboratories/${labId}/resources`),
        apiFetch(`/laboratories/${labId}/qc/lots`),
      ]);
      if (pRes.ok) {
        const pData = await pRes.json();
        setPatients(pData);
        if (pData.length > 0 && !orderPatientId) setOrderPatientId(pData[0].id);
      }
      if (cRes.ok) {
        const cData = await cRes.json();
        setCatalog(cData);
        if (cData.length > 0 && !orderTestCode) setOrderTestCode(cData[0].code);
      }
      if (rRes.ok) setReagents(await rRes.json());
      if (resRes.ok) setResources(await resRes.json());
      if (qRes.ok) setQcLots(await qRes.json());
    } catch {
      setError("Failed to load live laboratory records from backend.");
    } finally {
      setLoading(false);
    }
  }, [labId, orderPatientId, orderTestCode]);

  useEffect(() => {
    loadLabData();
  }, [loadLabData]);

  async function handleRegisterPatient(e: React.FormEvent) {
    e.preventDefault();
    if (!labId) return;
    setSubmitting(true);
    setToast(null);
    try {
      const res = await apiFetch(`/patients/${labId}/patients`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          full_name: regName.trim(),
          phone_number: regPhone.trim() || undefined,
          blood_group: regBlood.trim() || undefined,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Patient registration failed.");
      setToast({ type: "success", text: `Patient registered with MRN ${data.lab_mrn}.` });
      setRegName("");
      setRegPhone("");
      setRegBlood("");
      await loadLabData();
    } catch (err: unknown) {
      setToast({ type: "error", text: err instanceof Error ? err.message : "Failed to register patient." });
    } finally {
      setSubmitting(false);
    }
  }

  async function handleLookupPatient(e: React.FormEvent) {
    e.preventDefault();
    setLookupResult(null);
    try {
      const res = await apiFetch("/patients/lookup", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ phone_number: lookupPhone.trim() }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Lookup failed.");
      if (!data.found) setLookupResult("No global patient found for this phone number.");
      else if (data.ambiguous) setLookupResult(`Ambiguous match (${data.match_count} patients share this number). Scan QR or use Permanent Patient ID.`);
      else setLookupResult(`Verified match: Global Patient ID ${data.global_patient_id}`);
    } catch (err: unknown) {
      setLookupResult(err instanceof Error ? err.message : "Lookup error.");
    }
  }

  async function handleCreateOrder(e: React.FormEvent) {
    e.preventDefault();
    if (!labId) return;
    setSubmitting(true);
    setToast(null);
    try {
      const res = await apiFetch(`/laboratories/${labId}/orders`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          lab_patient_record_id: orderPatientId,
          test_codes: [orderTestCode],
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Failed to create diagnostic order.");
      setToast({ type: "success", text: `Order ${data.order_number} created with sample barcodes.` });
    } catch (err: unknown) {
      setToast({ type: "error", text: err instanceof Error ? err.message : "Order creation failed." });
    } finally {
      setSubmitting(false);
    }
  }

  const currentTab = tabs.find((t) => t.id === activeTabId) || tabs[0];
  const q = search.trim().toLowerCase();

  return (
    <ProtectedRoute requiredRole={requiredRole}>
      <div className="space-y-6">
        <PageHeader
          title={title}
          subtitle={subtitle}
          breadcrumbs={[{ label: "Home", href: "/" }, { label: title }]}
          actions={
            <div className="flex items-center gap-2">
              {activeLab && (
                <StatusBadge label={`${activeLab.laboratory_name} (${activeLab.role})`} tone="info" />
              )}
              <Link
                href="/lab"
                className="px-3.5 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold"
              >
                Open Full Lab Workbench
              </Link>
            </div>
          }
        />

        {error && <ErrorState message={error} onRetry={loadLabData} />}
        {toast && <ToastAlert type={toast.type} text={toast.text} onDismiss={() => setToast(null)} />}

        {/* Tab Bar */}
        <div className="flex flex-wrap gap-1 bg-white p-1.5 rounded-xl border border-slate-200 shadow-sm">
          {tabs.map((tab) => (
            <button
              key={tab.id}
              type="button"
              onClick={() => setActiveTabId(tab.id)}
              className={`inline-flex items-center gap-1.5 px-3 py-2 rounded-lg text-xs font-semibold transition-colors ${
                activeTabId === tab.id
                  ? "bg-[#123D50] text-white"
                  : "text-[#647782] hover:text-[#123D50] hover:bg-[#F3F8FA]"
              }`}
            >
              <AppIcon name={tab.iconName} size="button" />
              <span>{tab.label}</span>
            </button>
          ))}
        </div>

        {loading && currentTab.mode === "OVERVIEW" && <LoadingSkeleton rows={3} />}

        {/* OVERVIEW */}
        {currentTab.mode === "OVERVIEW" && (
          <div className="space-y-6">
            <div className="grid grid-cols-2 lg:grid-cols-5 gap-4">
              <StatCard label="Total Patients" value={patients.length} subtext="RLS Tenant Records" iconName="users" tone="navy" loading={loading} />
              <StatCard label="Test Catalog" value={catalog.length} subtext="Configured Panels" iconName="testTube" tone="teal" loading={loading} />
              <StatCard label="Reagent Lots" value={reagents.length} subtext="FIFO Inventory" iconName="package" tone="success" loading={loading} />
              <StatCard label="Equipment" value={resources.length} subtext="Analyzers & Assets" iconName="microscope" tone="navy" loading={loading} />
              <StatCard label="QC Lots" value={qcLots.length} subtext="Westgard Controls" iconName="shieldCheck" tone="warning" loading={loading} />
            </div>

            {/* Real-Data LIMS Visual Analytics (Zero Fake Data) */}
            {(() => {
              const items = [
                { label: "Patients", count: patients.length, color: "#123D50" },
                { label: "Catalog Tests", count: catalog.length, color: "#087E8B" },
                { label: "Reagent Lots", count: reagents.length, color: "#10b981" },
                { label: "Equipment", count: resources.length, color: "#0284c7" },
                { label: "QC Lots", count: qcLots.length, color: "#f59e0b" },
              ];
              const total = items.reduce((acc, i) => acc + i.count, 0) || 1;
              const maxVal = Math.max(...items.map((i) => i.count), 1);
              let offset = 0;
              const radius = 38;
              const circumference = 2 * Math.PI * radius;

              return (
                <div className="grid lg:grid-cols-12 gap-6">
                  <div className="lg:col-span-5 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm flex flex-col sm:flex-row items-center gap-6">
                    <svg viewBox="0 0 100 100" className="w-32 h-32 shrink-0 -rotate-90" aria-label="Laboratory resource distribution">
                      <circle cx="50" cy="50" r={radius} fill="none" stroke="#F3F8FA" strokeWidth="14" />
                      {items.map((it) => {
                        const seg = (it.count / total) * circumference;
                        const dashOffset = -offset;
                        offset += seg;
                        return (
                          <circle
                            key={it.label}
                            cx="50"
                            cy="50"
                            r={radius}
                            fill="none"
                            stroke={it.color}
                            strokeWidth="14"
                            strokeDasharray={`${seg} ${circumference - seg}`}
                            strokeDashoffset={dashOffset}
                          />
                        );
                      })}
                    </svg>
                    <div className="space-y-2 flex-1 w-full">
                      <h3 className="font-bold text-sm text-[#123D50]">Tenant Resource Mix</h3>
                      <div className="space-y-1.5 text-xs">
                        {items.map((it) => (
                          <div key={it.label} className="flex items-center justify-between">
                            <span className="flex items-center gap-2 text-[#647782]">
                              <span className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: it.color }} />
                              {it.label}
                            </span>
                            <span className="font-bold text-[#172B36]">{it.count}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  </div>

                  <div className="lg:col-span-7 bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-3.5">
                    <div className="flex items-center justify-between">
                      <h3 className="font-bold text-sm text-[#123D50]">Live Tenant Capacity Overview</h3>
                      <span className="text-[11px] font-semibold text-[#087E8B]">Live PostgreSQL RLS Counts</span>
                    </div>
                    <div className="space-y-2.5">
                      {items.map((it) => (
                        <div key={it.label} className="space-y-1 text-xs">
                          <div className="flex justify-between">
                            <span className="font-medium text-[#172B36]">{it.label}</span>
                            <span className="font-mono font-semibold text-[#647782]">{it.count}</span>
                          </div>
                          <div className="h-2 rounded-full bg-[#F3F8FA] overflow-hidden">
                            <div
                              className="h-full rounded-full transition-all"
                              style={{ width: `${Math.max(4, Math.round((it.count / maxVal) * 100))}%`, backgroundColor: it.color }}
                            />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                </div>
              );
            })()}

            <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm flex flex-col sm:flex-row sm:items-center justify-between gap-4">
              <div>
                <h2 className="text-base font-bold text-[#123D50]">Clinical Sample, Result &amp; Signing Operations</h2>
                <p className="text-xs text-[#647782] mt-0.5">
                  Use the interactive tabs above or launch the full Lab Workbench for sample collection, bench entry, and Ed25519 report signing.
                </p>
              </div>
              <Link href="/lab" className="px-4 py-2.5 rounded-xl bg-[#123D50] text-white text-xs font-semibold shrink-0">
                Launch Lab Workbench
              </Link>
            </div>
          </div>
        )}

        {/* PATIENTS TABLE */}
        {currentTab.mode === "PATIENTS" && (
          <div className="space-y-4">
            <FilterBar>
              <SearchInput value={search} onChange={setSearch} placeholder="Search MRN or blood group..." />
              <button
                type="button"
                onClick={loadLabData}
                className="px-3.5 py-2 rounded-xl border border-slate-200 text-xs font-semibold text-[#123D50] hover:bg-[#F3F8FA]"
              >
                Refresh
              </button>
            </FilterBar>
            <DataTable
              rows={patients.filter((p) => !q || p.lab_mrn.toLowerCase().includes(q) || (p.blood_group || "").toLowerCase().includes(q))}
              rowKey={(r) => r.id}
              columns={[
                { key: "mrn", header: "Lab MRN", sortable: true, sortValue: (r) => r.lab_mrn, render: (r) => <span className="font-mono font-bold">{r.lab_mrn}</span> },
                { key: "bg", header: "Blood Group", render: (r) => r.blood_group || "—" },
                { key: "status", header: "Status", render: (r) => <StatusBadge label={r.is_active ? "Active" : "Inactive"} tone={r.is_active ? "success" : "neutral"} /> },
                { key: "created", header: "Registered", sortable: true, sortValue: (r) => r.created_at, render: (r) => new Date(r.created_at).toLocaleDateString() },
              ]}
              emptyMessage="No patients registered in this laboratory tenant yet."
            />
          </div>
        )}

        {/* CATALOG TABLE */}
        {currentTab.mode === "CATALOG" && (
          <div className="space-y-4">
            <FilterBar>
              <SearchInput value={search} onChange={setSearch} placeholder="Search test code or name..." />
            </FilterBar>
            <DataTable
              rows={catalog.filter((c) => !q || c.code.toLowerCase().includes(q) || c.name.toLowerCase().includes(q))}
              rowKey={(r) => r.id}
              columns={[
                { key: "code", header: "Code", sortable: true, sortValue: (r) => r.code, render: (r) => <span className="font-mono font-bold">{r.code}</span> },
                { key: "name", header: "Test Name", sortable: true, sortValue: (r) => r.name, render: (r) => r.name },
                { key: "dept", header: "Department", render: (r) => r.department },
                { key: "spec", header: "Specimen", render: (r) => r.specimen_type },
              ]}
            />
          </div>
        )}

        {/* REAGENTS */}
        {currentTab.mode === "REAGENTS" && (
          <DataTable
            rows={reagents}
            rowKey={(r) => r.id}
            columns={[
              { key: "name", header: "Reagent", render: (r) => <span className="font-semibold">{r.name}</span> },
              { key: "lot", header: "Lot #", render: (r) => <span className="font-mono">{r.lot_number}</span> },
              { key: "qty", header: "Remaining", render: (r) => `${r.quantity_remaining} ${r.unit}` },
            ]}
          />
        )}

        {/* RESOURCES / EQUIPMENT */}
        {currentTab.mode === "RESOURCES" && (
          <DataTable
            rows={resources}
            rowKey={(r) => r.id}
            columns={[
              { key: "name", header: "Equipment / Resource", render: (r) => <span className="font-semibold">{r.name}</span> },
              { key: "type", header: "Type", render: (r) => r.resource_type },
              { key: "status", header: "Status", render: (r) => <StatusBadge label={r.is_active ? "Operational" : "Inactive"} tone={r.is_active ? "success" : "neutral"} /> },
            ]}
          />
        )}

        {/* QC LOTS */}
        {currentTab.mode === "QC" && (
          <DataTable
            rows={qcLots}
            rowKey={(r) => r.id}
            columns={[
              { key: "analyte", header: "Analyte", render: (r) => <span className="font-mono font-bold">{r.analyte_code}</span> },
              { key: "lot", header: "QC Lot", render: (r) => r.lot_number },
              { key: "mean", header: "Target Mean", render: (r) => r.mean_value },
              { key: "sd", header: "SD", render: (r) => r.sd_value },
            ]}
          />
        )}

        {/* REGISTER PATIENT */}
        {currentTab.mode === "REGISTER_PATIENT" && (
          <form onSubmit={handleRegisterPatient} className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm max-w-lg space-y-4">
            <h2 className="text-base font-bold text-[#123D50]">Register New Lab Patient</h2>
            <div>
              <label className="block text-xs font-semibold text-[#172B36] mb-1">Full Name *</label>
              <input type="text" required value={regName} onChange={(e) => setRegName(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm" placeholder="Patient full name" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B36] mb-1">Mobile Number (for Global ID link)</label>
              <input type="tel" value={regPhone} onChange={(e) => setRegPhone(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm" placeholder="9876543210" />
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B36] mb-1">Blood Group</label>
              <input type="text" value={regBlood} onChange={(e) => setRegBlood(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm" placeholder="e.g. O+" />
            </div>
            <button type="submit" disabled={submitting} className="px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold">
              {submitting ? "Registering..." : "Register Patient"}
            </button>
          </form>
        )}

        {/* FIND PATIENT */}
        {currentTab.mode === "FIND_PATIENT" && (
          <form onSubmit={handleLookupPatient} className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm max-w-lg space-y-4">
            <h2 className="text-base font-bold text-[#123D50]">Blind-Index Patient Lookup</h2>
            <p className="text-xs text-[#647782]">Searches GlobalPatient blind index without exposing raw phone numbers.</p>
            <div className="flex gap-2">
              <input type="tel" required value={lookupPhone} onChange={(e) => setLookupPhone(e.target.value)} className="flex-1 px-3 py-2 border border-slate-300 rounded-xl text-sm" placeholder="Enter 10-digit mobile number" />
              <button type="submit" className="px-4 py-2 rounded-xl bg-[#123D50] text-white text-xs font-semibold">Search</button>
            </div>
            {lookupResult && <div className="p-3 rounded-xl bg-[#F3F8FA] border border-slate-200 text-xs text-[#172B36]">{lookupResult}</div>}
          </form>
        )}

        {/* CREATE ORDER */}
        {currentTab.mode === "CREATE_ORDER" && (
          <form onSubmit={handleCreateOrder} className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm max-w-lg space-y-4">
            <h2 className="text-base font-bold text-[#123D50]">Create Diagnostic Test Order</h2>
            <div>
              <label className="block text-xs font-semibold text-[#172B36] mb-1">Select Patient (MRN)</label>
              <select value={orderPatientId} onChange={(e) => setOrderPatientId(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm">
                {patients.map((p) => <option key={p.id} value={p.id}>{p.lab_mrn}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-[#172B36] mb-1">Select Test Panel</label>
              <select value={orderTestCode} onChange={(e) => setOrderTestCode(e.target.value)} className="w-full px-3 py-2 border border-slate-300 rounded-xl text-sm">
                {catalog.map((c) => <option key={c.id} value={c.code}>{c.code} — {c.name}</option>)}
              </select>
            </div>
            <button type="submit" disabled={submitting || !orderPatientId || !orderTestCode} className="px-5 py-2.5 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] text-white text-xs font-semibold">
              {submitting ? "Creating..." : "Create Order & Barcode"}
            </button>
          </form>
        )}

        {/* ANALYZER HARDWARE STATUS */}
        {currentTab.mode === "ANALYZER_INFO" && (
          <UnavailableBanner
            title="Hardware Analyzer Status: Not Connected (Lab Gateway Required)"
            detail="MedConnect India supports ASTM E1381/E1394 and HL7 ORU^R01 ingestion via the local lab-gateway agent. No live physical analyzer serial/TCP connection is active in this browser session."
            requirement="Local medconnect-india/lab-gateway service + POST /laboratories/{id}/results/ingest"
          />
        )}

        {/* WORKBENCH REDIRECT */}
        {currentTab.mode === "WORKBENCH_REDIRECT" && (
          <div className="bg-white p-6 rounded-2xl border border-slate-200 shadow-sm space-y-3">
            <h2 className="text-base font-bold text-[#123D50]">{currentTab.label}</h2>
            <p className="text-xs text-[#647782]">
              This clinical workflow is available in the full Laboratory Workbench (`/lab`) with sample barcode collection, two-stage review, and Ed25519 digital report signing.
            </p>
            <Link href="/lab" className="inline-flex px-4 py-2 rounded-xl bg-[#087E8B] text-white text-xs font-semibold">
              Open {currentTab.label} in Lab Workbench
            </Link>
          </div>
        )}

        {/* HONEST UNAVAILABLE STATE */}
        {currentTab.mode === "UNAVAILABLE" && (
          <UnavailableBanner
            title={`${currentTab.label} — Not available yet`}
            detail={currentTab.unavailableDetail || "This module is planned for a future phase and has no backend endpoints yet."}
            requirement={currentTab.unavailableReq}
          />
        )}
      </div>
    </ProtectedRoute>
  );
}
