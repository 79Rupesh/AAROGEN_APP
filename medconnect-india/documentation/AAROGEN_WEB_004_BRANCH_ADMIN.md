# AAROGEN — WEB-004 Branch Admin Guide

- **Component:** `frontend-vite/src/pages/lab/BranchAdminDashboardPage.tsx`.
- **Capabilities:** Displays explicitly assigned branch metadata, sample queue, billing overview, and unpaid-only invoice void (`POST /laboratories/{id}/billing/invoices/{invoice_id}/cancel`).
- **Invoice Void Controls:** Void button is enabled only when `status === "UNPAID"` and `paid_amount === 0`, requires confirmation + mandatory reason (`>= 3` chars), and logs permanent audit. Paid/partially paid invoices (`409`), refunds, and settlements are blocked.
- **Sandbox Boundary:** Branch-level RLS & `BRANCH_ADMIN` routing in `branch_sandbox` remain unmounted in production `router.py`.
