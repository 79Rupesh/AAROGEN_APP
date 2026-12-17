# AAROGEN BACKEND BACKGROUND JOBS & WORKERS

## 1. Existing Isolated Background Workers

- **Notification Worker (`backend/app/services/notifications.py`):** Uses PostgreSQL leased queue functions `mobile_notice.take()`, `mobile_notice.finish(...)`, and `mobile_notice.confirm_receipt(...)`. Refuses execution unless `ENVIRONMENT=testing` and an explicit transport is injected.
- **Laboratory Gateway Sync (`lab-gateway/sync/sync_agent.py`):** Flushes encrypted SQLite buffer (`buffer/sqlite_buffer.py`) via signed HTTP delivery to `/lab-booking`.
- **Booking Publication (`booking_sandbox.publish_booking_counts`):** Custodian-published branch booking counts.

## 2. Production Status

- External SMS, email, push, and physical analyzer transports remain **BLOCKED** pending `PROVIDER-001` and hardware acceptance.
