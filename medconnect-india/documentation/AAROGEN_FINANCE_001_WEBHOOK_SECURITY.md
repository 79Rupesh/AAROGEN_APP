# AAROGEN FINANCE-001 WEBHOOK SECURITY

- `POST /api/v1/finance/webhooks/synthetic` enforces:
  1. `16384`-byte payload limit (`413` on oversize).
  2. `120s` timestamp freshness via `X-Webhook-Timestamp`.
  3. HMAC-SHA256 verification over `f"{ts}." + raw_body` (`401` on mismatch).
  4. Durable replay protection via `UNIQUE(provider, provider_event_id)` in `finance_payment_events` (survives process restart and multi-worker concurrency).
  5. Amount/currency match verification against `finance_payment_orders` (`409` on mismatch).
