// Kept in sync with backend/app/api/deps.py by the cross-service parity suite.
const roles = {
  LAB_ADMIN: [
    "VIEW_PATIENT", "REGISTER_PATIENT", "VIEW_ORDER", "CREATE_ORDER", "MANAGE_ORDER",
    "COLLECT_SAMPLE", "RECEIVE_SAMPLE", "REJECT_SAMPLE", "MANAGE_INVENTORY",
    "MANAGE_STAFF", "MANAGE_EQUIPMENT", "VIEW_QC", "MANAGE_QC",
  ],
  PATHOLOGIST: ["VIEW_PATIENT", "VIEW_ORDER", "REVIEW_RESULT", "VERIFY_RESULTS", "SIGN_REPORT", "VIEW_QC"],
  TECHNICIAN: ["VIEW_PATIENT", "VIEW_ORDER", "RECEIVE_SAMPLE", "REJECT_SAMPLE", "ENTER_RESULT", "REVIEW_RESULT"],
  PHLEBOTOMIST: ["COLLECT_SAMPLE", "VIEW_ORDER"],
  RECEPTIONIST: ["VIEW_PATIENT", "REGISTER_PATIENT", "VIEW_ORDER", "CREATE_ORDER", "COLLECT_SAMPLE"],
} as const;

export type Permission = (typeof roles)[keyof typeof roles][number];

export function hasPermission(role: string, permission: Permission): boolean {
  if (!Object.hasOwn(roles, role)) return false;
  const granted: readonly string[] = roles[role as keyof typeof roles];
  return granted.includes(permission);
}
