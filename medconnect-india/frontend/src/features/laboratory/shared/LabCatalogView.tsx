"use client";

import React, { useMemo, useState } from "react";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { laboratoryService } from "../services/laboratory.service";
import { LabModuleHeader } from "./LabModuleHeader";
import { DataTable, EmptyState, ErrorState, LoadingSkeleton, SearchInput, StatusBadge } from "@/components/ui";
import { Plus } from "lucide-react";

export function LabCatalogView({
  roleTitle,
  baseHref,
  canEdit = false,
}: {
  roleTitle: string;
  baseHref: string;
  canEdit?: boolean;
}) {
  const { activeLab, labId, catalog, isLoading, error, refresh } = useLaboratoryData();
  const [search, setSearch] = useState("");
  const [deptFilter, setDeptFilter] = useState("ALL");
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const [department, setDepartment] = useState("Hematology");
  const [specimenType, setSpecimenType] = useState("EDTA Whole Blood");
  const [price, setPrice] = useState("450");
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);

  const departments = useMemo(() => Array.from(new Set(catalog.map((c) => c.department))).sort(), [catalog]);

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    return catalog.filter((c) => {
      const matchQ = !q || c.name.toLowerCase().includes(q) || c.code.toLowerCase().includes(q);
      const matchD = deptFilter === "ALL" || c.department === deptFilter;
      return matchQ && matchD;
    });
  }, [catalog, search, deptFilter]);

  async function handleAddTest(e: React.FormEvent) {
    e.preventDefault();
    if (!labId) return;
    setBusy(true);
    setMsg(null);
    try {
      await laboratoryService.addCatalogTest(labId, {
        code: code.trim().toUpperCase(),
        name: name.trim(),
        department: department.trim(),
        specimen_type: specimenType.trim(),
        price: Number(price),
      });
      setCode("");
      setName("");
      setMsg({ type: "success", text: "Test added to laboratory catalog." });
      await refresh();
    } catch (err: unknown) {
      setMsg({ type: "error", text: err instanceof Error ? err.message : "Failed to add test." });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle={roleTitle}
        baseHref={baseHref}
        title="Laboratory Test Catalog"
        subtitle="Live diagnostic test catalog with department, specimen requirements, and pricing."
        currentPage="Test Catalog"
        labName={activeLab?.laboratory_name}
      />

      {canEdit && (
        <form onSubmit={handleAddTest} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-4">
          <div className="flex items-center gap-2 text-sm font-bold text-[#123D50]">
            <Plus className="w-4 h-4 text-[#087E8B]" />
            Add Test to Catalog
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-3">
            <input
              type="text"
              required
              value={code}
              onChange={(e) => setCode(e.target.value)}
              placeholder="Code (e.g. CBC)"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs font-mono"
            />
            <input
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="Test Name"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
            <input
              type="text"
              required
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              placeholder="Department"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
            <input
              type="text"
              required
              value={specimenType}
              onChange={(e) => setSpecimenType(e.target.value)}
              placeholder="Specimen Type"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
            <input
              type="number"
              required
              min={0}
              value={price}
              onChange={(e) => setPrice(e.target.value)}
              placeholder="Price (INR)"
              className="px-3 py-2 rounded-xl border border-slate-300 text-xs"
            />
          </div>
          {msg && (
            <div className={`p-3 rounded-xl text-xs border ${msg.type === "success" ? "bg-emerald-50 border-emerald-200 text-emerald-900" : "bg-rose-50 border-rose-200 text-rose-900"}`}>
              {msg.text}
            </div>
          )}
          <button
            type="submit"
            disabled={busy}
            className="px-4 py-2 rounded-xl bg-[#087E8B] hover:bg-[#0B5F70] disabled:opacity-50 text-white text-xs font-semibold"
          >
            {busy ? "Adding..." : "Add Catalog Test"}
          </button>
        </form>
      )}

      <div className="bg-white rounded-2xl border border-slate-200 p-4 shadow-sm flex flex-col sm:flex-row gap-3">
        <SearchInput value={search} onChange={setSearch} placeholder="Search test code or name..." />
        <select
          value={deptFilter}
          onChange={(e) => setDeptFilter(e.target.value)}
          className="px-3 py-2 rounded-xl border border-slate-300 text-xs bg-white"
        >
          <option value="ALL">All Departments</option>
          {departments.map((d) => (
            <option key={d} value={d}>
              {d}
            </option>
          ))}
        </select>
      </div>

      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load test catalog" message={error} onRetry={refresh} />
      ) : filtered.length === 0 ? (
        <EmptyState title="No Catalog Tests Found" description="No configured tests match your current search or department filter." />
      ) : (
        <DataTable
          rows={filtered}
          rowKey={(t) => t.id}
          columns={[
            { key: "code", header: "Code", render: (t) => <code className="font-mono font-bold text-[#123D50]">{t.code}</code> },
            { key: "name", header: "Test Name", render: (t) => <span className="font-semibold text-[#172B36]">{t.name}</span> },
            { key: "dept", header: "Department", render: (t) => <StatusBadge label={t.department} tone="info" /> },
            { key: "specimen", header: "Specimen", render: (t) => t.specimen_type },
            { key: "price", header: "Price", render: (t) => `₹${t.price}` },
          ]}
        />
      )}
    </div>
  );
}
