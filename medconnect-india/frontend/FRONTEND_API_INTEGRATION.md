# Frontend API integration

Set `NEXT_PUBLIC_API_URL` to the backend API prefix. The local default is `http://127.0.0.1:8000/api/v1`. `apiFetch` sends cookies, adds `X-CSRF-Token` on mutations and retries once after a successful refresh. Do not bypass it for authenticated requests.

Implemented contracts include auth/session, laboratory catalog/patients/reagents/resources/QC, patient card/reports/consent, and doctor profile/consent/reports. The canonical path registry is `src/lib/api/endpoints.ts`.

Missing backend capabilities, intentionally surfaced as unavailable: supplier management, printing queue/fulfillment, billing/payments/receipts, appointments, broad lab analytics/settings, platform user/verification/subscription/audit APIs, and an authenticated active-laboratory switching endpoint. These must be implemented server-side before their UI can become operational.
