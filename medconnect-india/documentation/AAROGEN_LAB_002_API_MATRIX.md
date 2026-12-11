# LAB-002 · api matrix

The standalone OpenAPI export enumerates request models, query parameters and authentication dependencies. All routes below are relative to /api/v1/lab-booking. B means /labs/{lab}/branches/{site}. A means B/bookings/{booking}.

| Method and resource | Caller and result | Audit or test evidence |
|---|---|---|
| GET /directory, GET B/catalog, POST B/availability | Public eligible branch data, dated offers and quote with slots | Publication, closure, capacity and price tests |
| GET /labs/{lab}/staff-sites | Live membership and branch permissions, scoped list | Chromium desk |
| POST /labs/{lab_id}/session/confirm | Authenticated actor and current password, five-minute assurance | SESSION_CONFIRMED |
| GET or PUT B/schedule, PUT B/offers | Verified owner, step-up for mutation | BOOKING_SCHEDULE_UPDATED, BOOKING_OFFER_UPDATED |
| POST B/bookings, GET /me | Linked patient, confirmed booking or own paginated history | BOOKING_CONFIRMED, concurrent and duplicate requests |
| GET B/queue | Assigned reception, date, status, reference and Health ID filters | BOOKING_QUEUE_VIEWED |
| POST A/cancel, POST A/reschedule | Patient or authorized desk, reason required | BOOKING_CANCELLED, BOOKING_RESCHEDULED |
| POST A/check-in | Assigned reception and matching card, associated order | BOOKING_CHECKED_IN |
| PUT A/collector/{worker}, GET A/collection-address | Assigned reception for dispatch, current qualified collector for address | COLLECTOR_ASSIGNED, COLLECTION_ADDRESS_VIEWED |
| GET A/workflow | Booking scope, financial/sample/released-report details | Chromium desk |
| POST A/invoice, POST A/payment, POST A/collect/{barcode} | Assigned reception and scoped order | Invoice, payment and sample events. Chromium real requests |
| GET /me/notifications | Patient-owned event references | In-app event feed |
| POST B/doctor-orders, GET B/doctor-orders/{consent_id} | Verified doctor and current clinical consent for that lab | DOCTOR_ORDER_CREATED. Dedicated doctor acceptance pending |

Authentication failures use 401, authority failures 403, inaccessible resources 404, conflicts 409, malformed inputs 422 and throttling 429. Browser cookie mutations require X-CSRF-Token. Some response types in generated OpenAPI remain generic. See [sandbox OpenAPI](AAROGEN_LAB_002_OPENAPI.json).
