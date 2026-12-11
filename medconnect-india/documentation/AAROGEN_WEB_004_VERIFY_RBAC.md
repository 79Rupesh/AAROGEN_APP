# AAROGEN — WEB-004-VERIFY RBAC Matrix (`app/api/deps.py`)

| Role | Backend `ROLE_PERMISSIONS` (`app/api/deps.py:43-68`) | Frontend Alignment (`LabPortal.tsx` & `navigation.ts`) |
| --- | --- | --- |
| `LAB_ADMIN` | `VIEW/REGISTER_PATIENT`, `VIEW/CREATE/MANAGE_ORDER`, `COLLECT/RECEIVE/REJECT_SAMPLE`, `MANAGE_INVENTORY/STAFF/EQUIPMENT`, `VIEW/MANAGE_QC` | Allowed on `governance`, `catalog`, `inventory`, `audit`, `intake`, `orders`, `collection`, `worklist`, `qc`, `verification` (result verify/sign still requires backend Pathologist permissions) |
| `BRANCH_ADMIN` | Sandboxed in `branch_sandbox` (`BRANCH-002`); unpaid invoice void via `MANAGE_ORDER` | `BranchAdminDashboardPage` + `BRANCH-002` sandbox boundary notice; blocked from `verification` |
| `RECEPTIONIST` | `VIEW/REGISTER_PATIENT`, `VIEW/CREATE_ORDER`, `COLLECT_SAMPLE` | `ReceptionistDashboardPage`, `intake`, `orders`; blocked from `governance`, `catalog`, `worklist`, `qc`, `verification` |
| `TECHNICIAN` | `VIEW_PATIENT`, `VIEW_ORDER`, `RECEIVE/REJECT_SAMPLE`, `ENTER/REVIEW_RESULT` | `TechnicianDashboardPage`, `collection`, `worklist`, `qc`; report signing disabled |
| `PHLEBOTOMIST` | `COLLECT_SAMPLE`, `VIEW_ORDER` | `TechnicianDashboardPage` collection view; signing disabled |
| `PATHOLOGIST` | `VIEW_PATIENT`, `VIEW_ORDER`, `REVIEW_RESULT`, `VERIFY_RESULTS`, `SIGN_REPORT`, `VIEW_QC` | `PathologistDashboardPage`, `verification`; blocked from `governance`, `catalog`, `orders` |
