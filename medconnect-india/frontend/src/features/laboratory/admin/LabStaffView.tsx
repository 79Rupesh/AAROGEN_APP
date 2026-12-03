"use client";

import React from "react";
import { useLaboratoryData } from "../hooks/useLaboratoryData";
import { LabModuleHeader } from "../shared/LabModuleHeader";
import { DataTable, EmptyState, ErrorState, LoadingSkeleton, StatusBadge } from "@/components/ui";

export function LabStaffView() {
  const { activeLab, members, isLoading, error, refresh } = useLaboratoryData();
  return (
    <div className="space-y-6">
      <LabModuleHeader
        roleTitle="Lab Admin"
        baseHref="/dashboard/lab-admin"
        title="Laboratory Staff Management"
        subtitle="Role assignments and active status for personnel inside your laboratory tenant."
        currentPage="Staff"
        labName={activeLab?.laboratory_name}
      />
      {isLoading ? (
        <LoadingSkeleton rows={4} />
      ) : error ? (
        <ErrorState title="Unable to load laboratory staff" message={error} onRetry={refresh} />
      ) : members.length === 0 ? (
        <EmptyState title="No Staff Members Listed" description="Laboratory memberships for this tenant will appear here." />
      ) : (
        <DataTable
          rows={members}
          rowKey={(m) => m.user_id}
          columns={[
            { key: "name", header: "Name", render: (m) => <span className="font-bold text-[#123D50]">{m.full_name}</span> },
            { key: "email", header: "Email", render: (m) => m.email },
            { key: "role", header: "Role", render: (m) => <StatusBadge label={m.role} tone="info" /> },
            { key: "status", header: "Status", render: (m) => <StatusBadge label={m.is_active ? "Active" : "Inactive"} tone={m.is_active ? "success" : "neutral"} /> },
          ]}
        />
      )}
    </div>
  );
}
