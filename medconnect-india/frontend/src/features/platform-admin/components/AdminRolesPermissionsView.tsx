"use client";

import React from "react";
import { ADMIN_ROLES_MATRIX } from "../types/platformAdmin.types";
import { AdminModuleHeader } from "./AdminModuleHeader";
import { StatusBadge, UnavailableBanner } from "@/components/ui";
import { UserCog } from "lucide-react";

export function AdminRolesPermissionsView() {
  return (
    <div className="space-y-6">
      <AdminModuleHeader
        title="Role & Permission Management"
        subtitle="Least-privilege administrative RBAC definitions and permission boundaries."
        currentPage="Roles & Permissions"
      />

      <UnavailableBanner
        title="Dynamic Role Assignment Endpoint Pending"
        detail="Role assignments and privilege escalation controls must be enforced authoritatively by the backend. Below is the configured AAROGEN administrative RBAC matrix."
        requirement="GET / POST / PATCH /api/v1/admin/roles-permissions"
      />

      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        {ADMIN_ROLES_MATRIX.map((item) => (
          <div key={item.role} className="bg-white rounded-2xl border border-slate-200 p-5 shadow-sm space-y-3">
            <div className="flex items-center justify-between gap-2">
              <div className="flex items-center gap-2.5">
                <span className="w-9 h-9 rounded-xl bg-[#E1EEF4] text-[#087E8B] flex items-center justify-center">
                  <UserCog className="w-4 h-4" />
                </span>
                <div>
                  <div className="text-sm font-bold text-[#123D50]">{item.role}</div>
                  <div className="text-xs text-[#647782]">{item.scope}</div>
                </div>
              </div>
              <StatusBadge label="Least Privilege" tone="info" />
            </div>
            <div className="flex flex-wrap gap-1.5">
              {item.permissions.map((perm) => (
                <span key={perm} className="px-2.5 py-0.5 rounded-full bg-[#F3F8FA] border border-slate-200 text-[11px] font-medium text-[#123D50]">
                  {perm}
                </span>
              ))}
            </div>
          </div>
        ))}
      </div>
    </div>
  );
}
