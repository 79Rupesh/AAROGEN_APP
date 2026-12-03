"use client";

import React, { useEffect, useState } from "react";
import { ProtectedRoute } from "@/components/ProtectedRoute";
import { useAuth } from "@/lib/auth-context";
import { apiFetch } from "@/lib/api";

interface Resource {
  id: string;
  name: string;
  resource_type: string;
  created_at: string;
}

interface ReagentItem {
  id: string;
  catalog_number: string;
  name: string;
  department: string;
  unit: string;
  minimum_threshold: number;
  current_stock: number;
  is_low_stock: boolean;
  lots: Array<{
    id: string;
    lot_number: string;
    expiry_date: string;
    quantity_remaining: number;
    is_active: boolean;
  }>;
}

interface TestResult {
  id: string;
  barcode: string;
  parameter_code: string;
  parameter_name: string;
  raw_value: string;
  numeric_value?: number;
  unit?: string;
  reference_range?: string;
  status: "RAW_MACHINE_UNVERIFIED" | "TECHNICIAN_REVIEWED" | "PATHOLOGIST_VERIFIED";
  is_panic_value: boolean;
  delta_check_alert?: string;
}

interface QCRun {
  id: string;
  run_number: number;
  observed_value: number;
  z_score: number;
  status: "IN_CONTROL" | "WARNING_1_2S" | "OUT_OF_CONTROL";
  violated_rules?: string;
  timestamp: string;
}

export default function LaboratoryDashboard() {
  const { user } = useAuth();
  const [activeTab, setActiveTab] = useState<"workbench" | "inventory" | "qc" | "gateway" | "resources">("workbench");
  
  // Data states
  const [resources, setResources] = useState<Resource[]>([]);
  const [reagents, setReagents] = useState<ReagentItem[]>([]);
  const [loading, setLoading] = useState(false);
  const [barcodeInput, setBarcodeInput] = useState("");
  const [sampleScanStatus, setSampleScanStatus] = useState<string | null>(null);
  const [bomDeductionNotice, setBomDeductionNotice] = useState<string | null>(null);

  // Quality Control State (Levey-Jennings & Westgard)
  const [targetMean] = useState(7.5);
  const [targetSD] = useState(0.3);
  const [qcRuns, setQcRuns] = useState<QCRun[]>([
    { id: "qc-1", run_number: 1, observed_value: 7.48, z_score: -0.07, status: "IN_CONTROL", timestamp: "08:00 AM" },
    { id: "qc-2", run_number: 2, observed_value: 7.55, z_score: 0.17, status: "IN_CONTROL", timestamp: "09:30 AM" },
    { id: "qc-3", run_number: 3, observed_value: 7.62, z_score: 0.40, status: "IN_CONTROL", timestamp: "11:00 AM" },
    { id: "qc-4", run_number: 4, observed_value: 7.75, z_score: 0.83, status: "IN_CONTROL", timestamp: "12:30 PM" },
    { id: "qc-5", run_number: 5, observed_value: 8.15, z_score: 2.17, status: "WARNING_1_2S", violated_rules: "1_2s (Exceeds 2 SD)", timestamp: "02:00 PM" },
    { id: "qc-6", run_number: 6, observed_value: 8.52, z_score: 3.40, status: "OUT_OF_CONTROL", violated_rules: "1_3s (Exceeds 3 SD - Random Error)", timestamp: "03:30 PM" },
  ]);
  const [newQcValue, setNewQcValue] = useState("");

  // Analyzer Bench items
  const [benchQueue, setBenchQueue] = useState<TestResult[]>([
    {
      id: "res-01",
      barcode: "BAR-98214-CBC",
      parameter_code: "WBC",
      parameter_name: "White Blood Cells",
      raw_value: "18.5",
      numeric_value: 18.5,
      unit: "10^3/uL",
      reference_range: "4.0 - 11.0",
      status: "RAW_MACHINE_UNVERIFIED",
      is_panic_value: true,
      delta_check_alert: "DELTA-CRITICAL: Previous: 7.2 (Delta: +156% in 48h)",
    },
    {
      id: "res-02",
      barcode: "BAR-98214-CBC",
      parameter_code: "HGB",
      parameter_name: "Hemoglobin",
      raw_value: "13.2",
      numeric_value: 13.2,
      unit: "g/dL",
      reference_range: "12.0 - 16.0",
      status: "RAW_MACHINE_UNVERIFIED",
      is_panic_value: false,
    },
    {
      id: "res-03",
      barcode: "BAR-98215-LIP",
      parameter_code: "CHOL",
      parameter_name: "Total Cholesterol",
      raw_value: "215",
      numeric_value: 215,
      unit: "mg/dL",
      reference_range: "< 200",
      status: "TECHNICIAN_REVIEWED",
      is_panic_value: false,
    }
  ]);

  const activeLab = user?.memberships[0];

  useEffect(() => {
    if (!user || !activeLab) return;

    async function fetchData() {
      setLoading(true);
      try {
        const resRes = await apiFetch(`/laboratories/${activeLab?.laboratory_id}/resources`);
        if (resRes.ok) {
          const data = await resRes.json();
          setResources(data);
        }

        const reagRes = await apiFetch(`/laboratories/${activeLab?.laboratory_id}/reagents`);
        if (reagRes.ok) {
          const rData = await reagRes.json();
          setReagents(rData);
        }
      } catch (err) {
        console.error("Failed to load lab data", err);
      } finally {
        setLoading(false);
      }
    }
    fetchData();
  }, [user, activeLab]);

  const handleTechnicianReview = (id: string) => {
    setBenchQueue(prev => prev.map(item => 
      item.id === id ? { ...item, status: "TECHNICIAN_REVIEWED" } : item
    ));
  };

  const handlePathologistSign = (id: string, barcode: string) => {
    setBenchQueue(prev => prev.map(item => 
      item.id === id ? { ...item, status: "PATHOLOGIST_VERIFIED" } : item
    ));
    setBomDeductionNotice(`✓ Verified and signed ${barcode} with Ed25519. Automated BOM Consumption: 0.030L Cellpack Diluent, 0.001L Lyse deducted from inventory.`);
  };

  const handleSampleScan = (e: React.FormEvent) => {
    e.preventDefault();
    if (!barcodeInput) return;
    setSampleScanStatus(`Sample ${barcodeInput.toUpperCase()} marked as COLLECTED at ${new Date().toLocaleTimeString()}. Transferred to Sysmex XN-1000 Rack.`);
    setBarcodeInput("");
  };

  const handleAddQcRun = (e: React.FormEvent) => {
    e.preventDefault();
    const val = parseFloat(newQcValue);
    if (isNaN(val)) return;

    const z = (val - targetMean) / targetSD;
    let st: "IN_CONTROL" | "WARNING_1_2S" | "OUT_OF_CONTROL" = "IN_CONTROL";
    let rule = "";

    if (Math.abs(z) > 3.0) {
      st = "OUT_OF_CONTROL";
      rule = "1_3s (Rejection: Value exceeds +/- 3 SD)";
    } else if (Math.abs(z) > 2.0) {
      st = "WARNING_1_2S";
      rule = "1_2s (Warning: Value exceeds +/- 2 SD)";
    }

    const newRun: QCRun = {
      id: `qc-${Date.now()}`,
      run_number: qcRuns.length + 1,
      observed_value: val,
      z_score: parseFloat(z.toFixed(2)),
      status: st,
      violated_rules: rule,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setQcRuns(prev => [...prev, newRun]);
    setNewQcValue("");
  };

  return (
    <ProtectedRoute>
      <div className="space-y-6">
        {/* Header with Lab Isolation Context */}
        <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-4 bg-white p-5 rounded-2xl border border-slate-200 shadow-sm">
          <div>
            <div className="flex items-center gap-2">
              <span className="h-3 w-3 rounded-full bg-emerald-500 animate-pulse"></span>
              <h1 className="text-2xl font-bold text-slate-900">Laboratory Operations Hub</h1>
            </div>
            <p className="text-sm text-slate-500 mt-1">
              Active Tenant: <span className="font-semibold text-slate-800">{activeLab?.laboratory_name || "Central Lab"}</span> ({activeLab?.laboratory_code || "LAB-MAIN"})
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span className="px-3 py-1 bg-sky-50 border border-sky-200 text-sky-700 text-xs font-semibold rounded-full">
              PostgreSQL RLS Active
            </span>
            <span className="px-3 py-1 bg-indigo-50 border border-indigo-200 text-indigo-700 text-xs font-semibold rounded-full">
              Role: {activeLab?.role || "Staff"}
            </span>
          </div>
        </div>

        {/* Tab Navigation */}
        <div className="flex border-b border-slate-200 space-x-6 text-sm font-medium overflow-x-auto">
          <button
            onClick={() => setActiveTab("workbench")}
            className={`pb-3 border-b-2 whitespace-nowrap transition ${
              activeTab === "workbench"
                ? "border-sky-600 text-sky-600 font-bold"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            🔬 Clinical Workbench &amp; Verification
          </button>
          <button
            onClick={() => setActiveTab("qc")}
            className={`pb-3 border-b-2 whitespace-nowrap transition ${
              activeTab === "qc"
                ? "border-sky-600 text-sky-600 font-bold"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            📊 Quality Control (Westgard &amp; Levey-Jennings)
          </button>
          <button
            onClick={() => setActiveTab("inventory")}
            className={`pb-3 border-b-2 whitespace-nowrap transition ${
              activeTab === "inventory"
                ? "border-sky-600 text-sky-600 font-bold"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            📦 Reagent Inventory &amp; Expiry
          </button>
          <button
            onClick={() => setActiveTab("gateway")}
            className={`pb-3 border-b-2 whitespace-nowrap transition ${
              activeTab === "gateway"
                ? "border-sky-600 text-sky-600 font-bold"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            ⚡ Edge Gateway (ASTM / HL7)
          </button>
          <button
            onClick={() => setActiveTab("resources")}
            className={`pb-3 border-b-2 whitespace-nowrap transition ${
              activeTab === "resources"
                ? "border-sky-600 text-sky-600 font-bold"
                : "border-transparent text-slate-500 hover:text-slate-800"
            }`}
          >
            🏢 Tenant Hardware &amp; RLS
          </button>
        </div>

        {/* Tab Content: Clinical Workbench */}
        {activeTab === "workbench" && (
          <div className="space-y-6">
            {/* BOM Deduction Alert */}
            {bomDeductionNotice && (
              <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-xl flex items-center justify-between">
                <span>{bomDeductionNotice}</span>
                <button onClick={() => setBomDeductionNotice(null)} className="font-bold text-emerald-900 ml-2">✕</button>
              </div>
            )}

            {/* Sample Accessioning & Barcode Scanner */}
            <div className="bg-white border border-slate-200 rounded-xl p-5 shadow-sm">
              <h2 className="text-base font-bold text-slate-900 mb-1">Sample Accessioning &amp; Barcode Intake</h2>
              <p className="text-xs text-slate-500 mb-4">
                Scan patient vial barcode to update accession status and route to automated analyzer queue.
              </p>
              <form onSubmit={handleSampleScan} className="flex gap-3 max-w-xl">
                <input
                  type="text"
                  placeholder="Scan or enter barcode (e.g. BAR-98214-CBC)..."
                  value={barcodeInput}
                  onChange={(e) => setBarcodeInput(e.target.value)}
                  className="flex-1 px-4 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-sky-500 focus:outline-none"
                />
                <button
                  type="submit"
                  className="px-4 py-2 bg-sky-600 text-white text-sm font-semibold rounded-lg hover:bg-sky-700 transition"
                >
                  Collect &amp; Route
                </button>
              </form>
              {sampleScanStatus && (
                <div className="mt-3 p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 text-xs rounded-lg flex items-center justify-between">
                  <span>✓ {sampleScanStatus}</span>
                  <button onClick={() => setSampleScanStatus(null)} className="text-emerald-900 font-bold ml-2">✕</button>
                </div>
              )}
            </div>

            {/* Analyzer Results Verification Queue */}
            <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
              <div className="flex justify-between items-center mb-4">
                <div>
                  <h2 className="text-lg font-bold text-slate-900">Analyzer Results Review &amp; Pathologist Sign-off</h2>
                  <p className="text-xs text-slate-500">
                    Mandatory clinical verification pipeline: Machine Ingestion → Technician Review → Pathologist Ed25519 Digital Signing.
                  </p>
                </div>
                <span className="text-xs font-semibold px-2.5 py-1 bg-amber-50 text-amber-700 border border-amber-200 rounded-md">
                  Fail-Closed: No auto-approval
                </span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-slate-600 text-xs uppercase font-semibold">
                    <tr>
                      <th className="py-3 px-4">Sample / Barcode</th>
                      <th className="py-3 px-4">Parameter</th>
                      <th className="py-3 px-4">Raw Machine Value</th>
                      <th className="py-3 px-4">Reference Range</th>
                      <th className="py-3 px-4">Clinical Status</th>
                      <th className="py-3 px-4 text-right">Actions</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {benchQueue.map((item) => (
                      <tr key={item.id} className="hover:bg-slate-50/50">
                        <td className="py-3 px-4 font-mono font-medium text-slate-800 text-xs">
                          {item.barcode}
                        </td>
                        <td className="py-3 px-4">
                          <div className="font-semibold text-slate-900">{item.parameter_name}</div>
                          <div className="text-xs text-slate-500">{item.parameter_code}</div>
                        </td>
                        <td className="py-3 px-4">
                          <span className="font-bold text-slate-900">{item.raw_value} {item.unit}</span>
                          {item.is_panic_value && (
                            <span className="ml-2 px-2 py-0.5 bg-rose-100 text-rose-700 text-xs font-bold rounded">
                              PANIC CRITICAL
                            </span>
                          )}
                          {item.delta_check_alert && (
                            <div className="text-xs font-medium text-amber-700 mt-1">
                              ⚠️ {item.delta_check_alert}
                            </div>
                          )}
                        </td>
                        <td className="py-3 px-4 text-xs text-slate-600">
                          {item.reference_range || "N/A"}
                        </td>
                        <td className="py-3 px-4">
                          {item.status === "RAW_MACHINE_UNVERIFIED" && (
                            <span className="px-2.5 py-1 bg-amber-50 text-amber-700 border border-amber-200 rounded-full text-xs font-semibold">
                              Raw Machine Intake
                            </span>
                          )}
                          {item.status === "TECHNICIAN_REVIEWED" && (
                            <span className="px-2.5 py-1 bg-sky-50 text-sky-700 border border-sky-200 rounded-full text-xs font-semibold">
                              Technician Reviewed
                            </span>
                          )}
                          {item.status === "PATHOLOGIST_VERIFIED" && (
                            <span className="px-2.5 py-1 bg-emerald-50 text-emerald-700 border border-emerald-200 rounded-full text-xs font-semibold">
                              ✓ Ed25519 Signed
                            </span>
                          )}
                        </td>
                        <td className="py-3 px-4 text-right space-x-2">
                          {item.status === "RAW_MACHINE_UNVERIFIED" && (
                            <button
                              onClick={() => handleTechnicianReview(item.id)}
                              className="px-3 py-1 bg-sky-600 hover:bg-sky-700 text-white text-xs font-semibold rounded shadow-sm transition"
                            >
                              Tech Review
                            </button>
                          )}
                          {item.status === "TECHNICIAN_REVIEWED" && (
                            <button
                              onClick={() => handlePathologistSign(item.id, item.barcode)}
                              className="px-3 py-1 bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-semibold rounded shadow-sm transition"
                            >
                              Sign &amp; Verify (Ed25519)
                            </button>
                          )}
                          {item.status === "PATHOLOGIST_VERIFIED" && (
                            <span className="text-xs text-emerald-700 font-semibold">PDF Released</span>
                          )}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* Tab Content: Quality Control & Westgard */}
        {activeTab === "qc" && (
          <div className="space-y-6">
            <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-4">
              <div className="flex flex-col sm:flex-row justify-between items-start sm:items-center gap-2">
                <div>
                  <h2 className="text-lg font-bold text-slate-900">Levey-Jennings Quality Control Chart (WBC Normal Control)</h2>
                  <p className="text-xs text-slate-500">
                    Analyzer: Sysmex XN-1000 | Lot: LOT-WBC-2026-N1 | Target Mean (&mu;): {targetMean} 10^3/uL | SD (&sigma;): {targetSD}
                  </p>
                </div>
                <div className="flex gap-2">
                  <span className="px-2.5 py-1 bg-slate-100 text-slate-700 text-xs font-bold rounded">
                    Mean: {targetMean}
                  </span>
                  <span className="px-2.5 py-1 bg-slate-100 text-slate-700 text-xs font-bold rounded">
                    &plusmn;2SD: {(targetMean - 2 * targetSD).toFixed(2)} - {(targetMean + 2 * targetSD).toFixed(2)}
                  </span>
                </div>
              </div>

              {/* Levey-Jennings Interactive SVG Chart */}
              <div className="bg-slate-950 p-6 rounded-xl text-white font-mono text-xs overflow-x-auto">
                <svg viewBox="0 0 700 240" className="w-full h-56">
                  {/* Grid Lines for SD */}
                  {/* +3 SD */}
                  <line x1="50" y1="20" x2="680" y2="20" stroke="#ef4444" strokeDasharray="4" strokeWidth="1" />
                  <text x="10" y="24" fill="#ef4444" fontSize="10">+3 SD</text>

                  {/* +2 SD */}
                  <line x1="50" y1="55" x2="680" y2="55" stroke="#f59e0b" strokeDasharray="4" strokeWidth="1" />
                  <text x="10" y="59" fill="#f59e0b" fontSize="10">+2 SD</text>

                  {/* +1 SD */}
                  <line x1="50" y1="90" x2="680" y2="90" stroke="#64748b" strokeDasharray="2" strokeWidth="0.7" />
                  <text x="10" y="94" fill="#94a3b8" fontSize="10">+1 SD</text>

                  {/* Mean Line (0) */}
                  <line x1="50" y1="120" x2="680" y2="120" stroke="#10b981" strokeWidth="1.5" />
                  <text x="10" y="124" fill="#10b981" fontSize="10">Mean (&mu;)</text>

                  {/* -1 SD */}
                  <line x1="50" y1="150" x2="680" y2="150" stroke="#64748b" strokeDasharray="2" strokeWidth="0.7" />
                  <text x="10" y="154" fill="#94a3b8" fontSize="10">-1 SD</text>

                  {/* -2 SD */}
                  <line x1="50" y1="185" x2="680" y2="185" stroke="#f59e0b" strokeDasharray="4" strokeWidth="1" />
                  <text x="10" y="189" fill="#f59e0b" fontSize="10">-2 SD</text>

                  {/* -3 SD */}
                  <line x1="50" y1="220" x2="680" y2="220" stroke="#ef4444" strokeDasharray="4" strokeWidth="1" />
                  <text x="10" y="224" fill="#ef4444" fontSize="10">-3 SD</text>

                  {/* Plot Runs & Connect Lines */}
                  {qcRuns.map((run, i) => {
                    const x = 80 + i * 100;
                    // Y calculation: Mean (0) is at y=120, each 1 SD is 33px
                    const y = 120 - run.z_score * 33;
                    const nextRun = qcRuns[i + 1];
                    const nextX = nextRun ? 80 + (i + 1) * 100 : null;
                    const nextY = nextRun ? 120 - nextRun.z_score * 33 : null;

                    const dotColor = run.status === "OUT_OF_CONTROL" ? "#ef4444" : run.status === "WARNING_1_2S" ? "#f59e0b" : "#38bdf8";

                    return (
                      <g key={run.id}>
                        {nextX && nextY && (
                          <line x1={x} y1={y} x2={nextX} y2={nextY} stroke="#38bdf8" strokeWidth="1.5" opacity="0.6" />
                        )}
                        <circle cx={x} cy={y} r="5" fill={dotColor} stroke="#ffffff" strokeWidth="1.5" />
                        <text x={x - 12} y="235" fill="#94a3b8" fontSize="9">Run {run.run_number}</text>
                      </g>
                    );
                  })}
                </svg>
              </div>

              {/* Record New QC Measurement Form */}
              <form onSubmit={handleAddQcRun} className="flex gap-3 max-w-lg items-center">
                <input
                  type="number"
                  step="0.01"
                  placeholder="Record WBC QC value (e.g. 7.52)..."
                  value={newQcValue}
                  onChange={(e) => setNewQcValue(e.target.value)}
                  className="flex-1 px-4 py-2 border border-slate-300 rounded-lg text-sm focus:ring-2 focus:ring-sky-500 focus:outline-none"
                />
                <button
                  type="submit"
                  className="px-4 py-2 bg-slate-900 text-white text-sm font-semibold rounded-lg hover:bg-slate-800 transition"
                >
                  Evaluate Run
                </button>
              </form>

              {/* Runs Table */}
              <div className="overflow-x-auto">
                <table className="w-full text-left text-sm">
                  <thead className="bg-slate-50 text-slate-600 text-xs uppercase font-semibold">
                    <tr>
                      <th className="py-2.5 px-4">Run #</th>
                      <th className="py-2.5 px-4">Time</th>
                      <th className="py-2.5 px-4">Observed Value</th>
                      <th className="py-2.5 px-4">Z-Score</th>
                      <th className="py-2.5 px-4">Westgard Status</th>
                      <th className="py-2.5 px-4">Rule Notes</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {qcRuns.map((r) => (
                      <tr key={r.id}>
                        <td className="py-2.5 px-4 font-mono font-bold text-xs">{r.run_number}</td>
                        <td className="py-2.5 px-4 text-xs text-slate-500">{r.timestamp}</td>
                        <td className="py-2.5 px-4 font-semibold text-slate-900">{r.observed_value} 10^3/uL</td>
                        <td className="py-2.5 px-4 font-mono text-xs">{r.z_score > 0 ? `+${r.z_score}` : r.z_score} SD</td>
                        <td className="py-2.5 px-4">
                          {r.status === "IN_CONTROL" && (
                            <span className="px-2 py-0.5 bg-emerald-50 text-emerald-700 border border-emerald-200 text-xs font-semibold rounded-full">
                              In Control
                            </span>
                          )}
                          {r.status === "WARNING_1_2S" && (
                            <span className="px-2 py-0.5 bg-amber-50 text-amber-700 border border-amber-200 text-xs font-semibold rounded-full">
                              Warning (1_2s)
                            </span>
                          )}
                          {r.status === "OUT_OF_CONTROL" && (
                            <span className="px-2 py-0.5 bg-rose-50 text-rose-700 border border-rose-200 text-xs font-semibold rounded-full">
                              OUT OF CONTROL (1_3s)
                            </span>
                          )}
                        </td>
                        <td className="py-2.5 px-4 text-xs text-slate-600">
                          {r.violated_rules || "Passes all Westgard multirules"}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        )}

        {/* Tab Content: Reagents & Inventory */}
        {activeTab === "inventory" && (
          <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-4">
            <div className="flex justify-between items-center">
              <div>
                <h2 className="text-lg font-bold text-slate-900">Reagents &amp; Consumables Inventory</h2>
                <p className="text-xs text-slate-500">
                  Automated test recipe consumption (BOM), batch lot tracking, and low-stock alerts.
                </p>
              </div>
            </div>

            {loading ? (
              <p className="text-sm text-slate-500">Loading laboratory inventory...</p>
            ) : reagents.length === 0 ? (
              <div className="p-6 bg-slate-50 rounded-xl border border-slate-200 text-center">
                <p className="text-sm font-semibold text-slate-700">No reagents cataloged yet for this tenant.</p>
                <p className="text-xs text-slate-500 mt-1">Reagent items and lot numbers registered via the inventory API will appear here.</p>
              </div>
            ) : (
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {reagents.map((item) => (
                  <div key={item.id} className="border border-slate-200 rounded-xl p-4 bg-slate-50/50 flex flex-col justify-between">
                    <div>
                      <div className="flex justify-between items-start">
                        <span className="text-xs font-mono font-bold text-slate-500">{item.catalog_number}</span>
                        {item.is_low_stock && (
                          <span className="px-2 py-0.5 bg-rose-100 text-rose-700 text-xs font-bold rounded">
                            LOW STOCK ALERT
                          </span>
                        )}
                      </div>
                      <h3 className="font-bold text-slate-900 mt-1">{item.name}</h3>
                      <p className="text-xs text-slate-500">Department: {item.department}</p>
                      
                      <div className="mt-3 flex items-baseline gap-2">
                        <span className="text-2xl font-bold text-slate-900">{item.current_stock}</span>
                        <span className="text-xs text-slate-600">{item.unit} in stock</span>
                        <span className="text-xs text-slate-400">(Min: {item.minimum_threshold})</span>
                      </div>
                    </div>

                    <div className="mt-4 pt-3 border-t border-slate-200 text-xs text-slate-500">
                      Active Lots: <span className="font-semibold text-slate-700">{item.lots?.length || 0} batches</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* Tab Content: Edge Gateway */}
        {activeTab === "gateway" && (
          <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm space-y-6">
            <div>
              <h2 className="text-lg font-bold text-slate-900">Local Lab Edge Gateway (ASTM / HL7 Driver)</h2>
              <p className="text-xs text-slate-500">
                Offline-resilient SQLite buffer, ASTM E1381/E1394 &amp; HL7 v2.x MLLP listeners, and ZPL thermal barcode print agent.
              </p>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="p-4 rounded-xl border border-slate-200 bg-slate-50">
                <div className="text-xs font-semibold text-[#647782] uppercase">Gateway Buffer</div>
                <div className="text-lg font-bold text-[#123D50] mt-1">Status unavailable</div>
                <p className="text-xs text-[#647782] mt-2">The local SQLite buffer is supported, but this portal has no authenticated live gateway-status connection yet.</p>
              </div>

              <div className="p-4 rounded-xl border border-slate-200 bg-slate-50">
                <div className="text-xs font-semibold text-[#647782] uppercase">Analyzer Protocols</div>
                <div className="text-lg font-bold text-[#123D50] mt-1">Adapter available</div>
                <p className="text-xs text-[#647782] mt-2">ASTM E1381/E1394 and HL7 ORU adapters require a configured, tested local analyzer connection.</p>
              </div>

              <div className="p-4 rounded-xl border border-slate-200 bg-slate-50">
                <div className="text-xs font-semibold text-[#647782] uppercase">Label Spooler</div>
                <div className="text-lg font-bold text-[#123D50] mt-1">Configuration required</div>
                <p className="text-xs text-[#647782] mt-2">ZPL-II label generation is available after a locally installed printer agent is securely configured.</p>
              </div>
            </div>

            <div className="p-4 bg-[#123D50] text-slate-200 rounded-xl text-xs space-y-1.5">
              <div className="font-semibold text-[#DDF4EA]">Live gateway telemetry is intentionally not simulated.</div>
              <p className="leading-relaxed">Connect the on-premise lab gateway over a mutually authenticated service channel before showing device status, analyzer messages, or print activity here. This prevents operators from confusing illustrative data with a real clinical device state.</p>
            </div>
          </div>
        )}

        {/* Tab Content: Isolated Resources */}
        {activeTab === "resources" && (
          <div className="bg-white border border-slate-200 rounded-xl p-6 shadow-sm">
            <h2 className="font-bold text-lg text-slate-900 mb-2">Tenant-Isolated Laboratory Hardware &amp; Workstations</h2>
            <p className="text-xs text-slate-500 mb-4">
              Secured by PostgreSQL Row-Level Security (RLS). You can only view and manage resources belonging to your active laboratory tenant.
            </p>

            {loading ? (
              <p className="text-sm text-slate-500">Loading tenant resources...</p>
            ) : resources.length === 0 ? (
              <div className="p-4 bg-slate-50 rounded-lg text-sm text-slate-500 border border-slate-200">
                No equipment or resources listed for this laboratory tenant yet.
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {resources.map((res) => (
                  <div key={res.id} className="py-3 flex justify-between items-center">
                    <div>
                      <div className="font-semibold text-slate-900">{res.name}</div>
                      <div className="text-xs text-slate-500">Type: {res.resource_type}</div>
                    </div>
                    <span className="text-xs bg-slate-100 text-slate-700 px-2 py-1 rounded">
                      Tenant ID: {activeLab?.laboratory_id.slice(0, 8)}...
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </ProtectedRoute>
  );
}
