# AAROGEN PROVIDER-001 CALLBACK SECURITY

- **Implementation:** `backend/app/services/provider_callbacks.py` (`CallbackReplayGuard`, `ProviderCallbackPayload`) and `backend/app/services/notifications.py` (`confirm_test_receipt`).
- **Verification:** Enforces strict regex validation on `provider_id`, 64-hex HMAC-SHA256 signature via `hmac.compare_digest`, timestamp freshness (`<= 120s`), and bounded nonce replay rejection (`REPLAY_DETECTED`) before any DB state transition.
