# AAROGEN — WEB-004 Laboratory API Matrix

| Method | Exact URL | Source Backend | Consumed By |
| --- | --- | --- | --- |
| `GET` | `/api/v1/laboratories/{id}/dashboard-summary` | `laboratories.py:35` | `LabOwnerDashboardPage` |
| `GET`/`POST`/`PATCH` | `/api/v1/laboratories/{id}/members` | `laboratories.py:127,159,232` | `LabGovernancePage` |
| `GET`/`POST`/`PATCH` | `/api/v1/laboratories/{id}/catalog` | `diagnostics.py:54,81,130` | `LabGovernancePage`, `ReceptionistDashboardPage` |
| `POST` | `/api/v1/laboratories/{id}/orders` | `diagnostics.py:146` | `ReceptionistDashboardPage` |
| `GET` | `/api/v1/laboratories/{id}/samples` | `diagnostics.py:338` | `BranchAdminDashboardPage`, `ReceptionistDashboardPage`, `TechnicianDashboardPage` |
| `POST` | `/api/v1/laboratories/{id}/samples/{barcode}/collect\|receive\|reject` | `diagnostics.py:257,291,311` | `TechnicianDashboardPage` |
| `GET` | `/api/v1/laboratories/{id}/worklist` | `diagnostics.py:349` | `TechnicianDashboardPage`, `PathologistDashboardPage` |
| `POST` | `/api/v1/laboratories/{id}/results/review\|verify` | `diagnostics.py:473,500` | `TechnicianDashboardPage`, `PathologistDashboardPage` |
| `GET` | `/api/v1/laboratories/{id}/orders/{orderId}/recipient\|verified-pdf` | `diagnostics.py:567,633` | `PathologistDashboardPage` |
| `POST` | `/api/v1/laboratories/{id}/reports/sign` | `diagnostics.py:676` | `PathologistDashboardPage` |
| `POST` | `/api/v1/laboratories/{id}/signing-keys/enroll` | `diagnostics.py:760` | `PathologistDashboardPage` |
| `GET` | `/api/v1/laboratories/{id}/billing` | `billing.py:55` | `BranchAdminDashboardPage`, `ReceptionistDashboardPage` |
| `POST` | `/api/v1/laboratories/{id}/billing/invoices/{id}/payments` | `billing.py:143` | `ReceptionistDashboardPage` |
| `POST` | `/api/v1/laboratories/{id}/billing/invoices/{id}/cancel` | `billing.py:610` | `BranchAdminDashboardPage` (unpaid only) |
| `GET` | `/api/v1/laboratories/{id}/released-reports` | `billing.py:361` | `LabOwnerDashboardPage` |
| `GET` | `/api/v1/laboratories/{id}/critical-alerts` + `/acknowledge` | `billing.py:485,507` | `PathologistDashboardPage` |
| `GET` | `/api/v1/laboratories/{id}/operations?day=...` | `billing.py:545` | `LabOwnerDashboardPage`, `LabGovernancePage` |
| `GET` | `/api/v1/laboratories/{id}/reagents` & `/resources` | `inventory.py:59`, `resources.py:15` | `LabGovernancePage` |
| `GET`/`POST` | `/api/v1/laboratories/{id}/qc/lots` & `/qc/runs` | `qc.py:56,75` | `TechnicianDashboardPage` |
| `POST` | `/api/v1/patients/lookup`, `/patients/qr/resolve`, `/patients/{labId}/patients` | `patients.py:219,1172,122` | `ReceptionistDashboardPage` |
