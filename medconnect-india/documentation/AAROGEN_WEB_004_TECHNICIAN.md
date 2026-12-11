# AAROGEN — WEB-004 Technician Guide

- **Component:** `frontend-vite/src/pages/lab/TechnicianDashboardPage.tsx`.
- **Capabilities:** Displays Pending, Received, Rejected, and Awaiting Pathologist counts; barcode/order search; Collect (`POST /samples/{barcode}/collect`), Receive (`/receive`), and Reject (`/reject`) actions; Bench Result Review (`POST /results/review`); and Westgard QC Run entry (`POST /qc/runs`).
- **Separation of Duties:** Digital signing and final report release are disabled for technicians.
