"use client";

import React from "react";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { LabModuleHeader } from "./LabModuleHeader";
import { DataTable, EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";

export function LabInventoryView({ roleTitle, baseHref }: { roleTitle: string; baseHref: string }) {
  const { activeLab, reagents, isLoading, error, refresh } = useLaboratoryData();
  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle={roleTitle}
        baseHref={baseHref}
        title="Reagent & Consumable Inventory"
        subtitle="Tenant-isolated reagent stock quantities, lot numbers, and low-stock visibility."
        currentPage="Inventory"
        labName={activeLab?.laboratory_name}
      />
      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load reagents" message={error} onRetry={refresh} />
      ) : reagents.length === 0 ? (
        <EmptyState title="No Reagents Recorded" description="Reagents and stock lots added for this laboratory will appear here." />
      ) : (
        <DataTable
          rows={reagents}
          rowKey={(r) => r.id}
          columns={[
            { key: "name", header: "Reagent", render: (r) => <span className="font-bold text-[#123D50]">{r.name}</span> },
            { key: "lot", header: "Lot Number", render: (r) => <code className="font-mono text-xs">{r.lot_number}</code> },
            { key: "qty", header: "Remaining", render: (r) => r.quantity_remaining },
            { key: "unit", header: "Unit", render: (r) => r.unit },
          ]}
        />
      )}
    </div>
  );
}

export function LabResourcesView({ roleTitle, baseHref }: { roleTitle: string; baseHref: string }) {
  const { activeLab, resources, isLoading, error, refresh } = useLaboratoryData();
  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle={roleTitle}
        baseHref={baseHref}
        title="Equipment & Analyzers"
        subtitle="Laboratory analyzers, instruments, and operational availability."
        currentPage="Equipment"
        labName={activeLab?.laboratory_name}
      />
      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load equipment" message={error} onRetry={refresh} />
      ) : resources.length === 0 ? (
        <EmptyState title="No Equipment Registered" description="Laboratory analyzers and instruments configured for this tenant will appear here." />
      ) : (
        <DataTable
          rows={resources}
          rowKey={(res) => res.id}
          columns={[
            { key: "name", header: "Equipment Name", render: (res) => <span className="font-bold text-[#123D50]">{res.name}</span> },
            { key: "type", header: "Type", render: (res) => res.resource_type },
            { key: "status", header: "Status", render: (res) => <StatusBadge label={res.is_active ? "Operational" : "Offline"} tone={res.is_active ? "success" : "warning"} /> },
          ]}
        />
      )}
    </div>
  );
}

export function LabQcView({ roleTitle, baseHref }: { roleTitle: string; baseHref: string }) {
  const { activeLab, qcLots, isLoading, error, refresh } = useLaboratoryData();
  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle={roleTitle}
        baseHref={baseHref}
        title="Quality Control (Westgard QC)"
        subtitle="Configured QC lots, target means, and standard deviation thresholds."
        currentPage="Quality Control"
        labName={activeLab?.laboratory_name}
      />
      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load QC lots" message={error} onRetry={refresh} />
      ) : qcLots.length === 0 ? (
        <EmptyState title="No QC Lots Configured" description="Configure Westgard QC lots in the backend/workbench to track analytical runs." />
      ) : (
        <DataTable
          rows={qcLots}
          rowKey={(q) => q.id}
          columns={[
            { key: "analyte", header: "Analyte Code", render: (q) => <code className="font-mono font-bold text-[#123D50]">{q.analyte_code}</code> },
            { key: "lot", header: "Lot Number", render: (q) => <code className="font-mono text-xs">{q.lot_number}</code> },
            { key: "mean", header: "Target Mean", render: (q) => q.mean_value },
            { key: "sd", header: "SD", render: (q) => q.sd_value },
          ]}
        />
      )}
    </div>
  );
}
