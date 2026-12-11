# AAROGEN — WEB-004 Role & Permission Matrix

| Role | Default `/lab` View | Allowed Lab Routes | Backend Permissions (`app/api/deps.py`) | Restricted / Blocked |
| --- | --- | --- | --- | --- |
| `LAB_ADMIN` | `LabOwnerDashboardPage` | `governance`, `catalog`, `inventory`, `audit`, `intake`, `orders`, `collection`, `worklist`, `qc`, `verification` | `VIEW/REGISTER_PATIENT`, `VIEW/CREATE/MANAGE_ORDER`, `COLLECT/RECEIVE/REJECT_SAMPLE`, `MANAGE_INVENTORY/STAFF/EQUIPMENT`, `VIEW/MANAGE_QC` | Cannot enter/verify results or sign reports without Pathologist role; branch/ownership ops sandboxed (`BRANCH-002`) |
| `BRANCH_ADMIN` | `BranchAdminDashboardPage` | `governance`, `catalog`, `inventory`, `audit`, `intake`, `orders`, `collection`, `worklist`, `qc` | Branch-scoped (`BRANCH-002` sandbox); lab-level unpaid invoice void (`MANAGE_ORDER`) | Paid/partially paid invoice void (`409`), refunds/settlements, `verification` (signing) |
| `RECEPTIONIST` | `ReceptionistDashboardPage` | `intake`, `orders` | `VIEW/REGISTER_PATIENT`, `VIEW/CREATE_ORDER`, `COLLECT_SAMPLE` | `governance`, `catalog`, `inventory`, `audit`, `worklist`, `qc`, `verification` |
| `TECHNICIAN` / `PHLEBOTOMIST` | `TechnicianDashboardPage` | `collection`, `worklist`, `qc` | `TECHNICIAN`: `RECEIVE/REJECT_SAMPLE`, `ENTER/REVIEW_RESULT`; `PHLEBOTOMIST`: `COLLECT_SAMPLE`, `VIEW_ORDER` | `governance`, `catalog`, `orders`, `verification` (cannot sign/release reports) |
| `PATHOLOGIST` | `PathologistDashboardPage` | `verification` | `VIEW_PATIENT/ORDER`, `REVIEW_RESULT`, `VERIFY_RESULTS`, `SIGN_REPORT`, `VIEW_QC` | `governance`, `catalog`, `inventory`, `orders` |
