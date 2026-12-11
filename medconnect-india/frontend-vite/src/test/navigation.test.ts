import { describe, it, expect } from "vitest";
import { getDefaultRouteForUser, getLabNavGroups } from "@/lib/auth/navigation";
import type { User } from "@/lib/api/types";

const baseUser: User = {
  id: "u1",
  email: "user@aarogen.test",
  full_name: "Test User",
  is_active: true,
  is_platform_admin: false,
  memberships: [],
};

describe("role-based routing and lab navigation", () => {
  it("routes Patient, Doctor, and Lab Staff to their respective portals", () => {
    expect(getDefaultRouteForUser({ ...baseUser, account_type: "PATIENT" })).toBe("/patient");
    expect(getDefaultRouteForUser({ ...baseUser, is_doctor: true, account_type: "DOCTOR" })).toBe(
      "/doctor"
    );
    expect(
      getDefaultRouteForUser({
        ...baseUser,
        account_type: "STAFF",
        memberships: [
          {
            laboratory_id: "lab-1",
            laboratory_name: "AAROGEN Central",
            laboratory_code: "AC01",
            role: "TECHNICIAN",
            is_active: true,
          },
        ],
      })
    ).toBe("/lab");
  });

  it("filters Lab navigation strictly by role", () => {
    const receptionistTitles = getLabNavGroups("RECEPTIONIST").map((g) => g.title);
    expect(receptionistTitles).toContain("Front Desk & Billing");
    expect(receptionistTitles).not.toContain("Governance & Branches");
    expect(receptionistTitles).not.toContain("Pathologist Sign-Off");

    const pathologistTitles = getLabNavGroups("PATHOLOGIST").map((g) => g.title);
    expect(pathologistTitles).toContain("Pathologist Sign-Off");
    expect(pathologistTitles).not.toContain("Front Desk & Billing");

    const branchAdminTitles = getLabNavGroups("BRANCH_ADMIN").map((g) => g.title);
    expect(branchAdminTitles).toContain("Governance & Branches");
    expect(branchAdminTitles).toContain("Front Desk & Billing");
  });
});
