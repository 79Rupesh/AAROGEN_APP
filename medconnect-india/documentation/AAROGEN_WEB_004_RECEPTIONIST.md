# AAROGEN — WEB-004 Receptionist Guide

- **Component:** `frontend-vite/src/pages/lab/ReceptionistDashboardPage.tsx`.
- **Capabilities:** Phone blind-index lookup (`POST /patients/lookup`), Health ID / QR resolution (`POST /patients/qr/resolve`), new lab patient registration (`POST /patients/{labId}/patients`), backend-priced test selection (`GET /catalog`), order creation (`POST /orders`), invoice payment recording (`POST /billing/invoices/{id}/payments`), barcode preview, and receipt printing (`window.print()`).
- **Security:** Uses only lab-staff-authorized intake endpoints; never fabricates Health IDs or payment confirmations.
