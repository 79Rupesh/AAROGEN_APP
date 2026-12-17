# AAROGEN CLINICAL-004 — Doctor Availability & Appointments

- **Timezone-Aware Slots:** Validated via Python `zoneinfo.ZoneInfo`; `CHECK (slot_end > slot_start)` and overlap detection (`409 Conflict`).
- **Double-Booking Prevention:** Atomic `SELECT ... FOR UPDATE` on `doctor_availability_slots` combined with PostgreSQL partial unique index `uq_active_slot_booking ON doctor_appointments (slot_id) WHERE status = 'CONFIRMED'`.
- **Idempotency & Lifecycle:** Supports `idempotency_key`, authorized `cancel` (with mandatory reason, freeing future slots), and atomic `reschedule` (`RESCHEDULED` -> new `CONFIRMED` linked via `rescheduled_from_id`).
