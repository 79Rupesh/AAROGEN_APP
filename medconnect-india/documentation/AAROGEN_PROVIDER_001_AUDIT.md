# AAROGEN PROVIDER-001 AUDIT

Date: 2026-12-15 · Scope: External Provider Adapters, Storage, KMS, Scanning, Callbacks & Monitoring · Production: **BLOCKED**

| Provider / Capability | Source Implementation | Classification | Live Status |
| --- | --- | --- | --- |
| Firebase Cloud Messaging (FCM) | `backend/app/services/provider_readiness.py` (`prepare_notice`, data-only fragment) | **PARTIAL** | **BLOCKED** (no FCM project/service-account credentials) |
| SMS & OTP Delivery | `backend/app/services/otp_service.py` (`MockSMSProvider`, `TwilioSMSProvider`) | **IMPLEMENTED AND VERIFIED** (synthetic) | **BLOCKED** (no live Twilio credentials/DLT sender) |
| SMTP Email | `backend/app/services/reset_mail.py` (`send_reset_code_checked`, header-injection validation) | **IMPLEMENTED AND VERIFIED** (synthetic) | **BLOCKED** (no approved SMTP relay configured) |
| Private Object Storage (S3) | `backend/app/phr/object_store.py` (`PrivateS3Store`, `https_endpoint`) | **IMPLEMENTED AND VERIFIED** (mocked SDK) | **BLOCKED** (no live S3 bucket/IAM workload identity) |
| Managed KMS | `backend/app/phr/kms.py` (`ManagedKMS`, `TenantKeys`) | **IMPLEMENTED AND VERIFIED** (mocked KMS) | **BLOCKED** (no live AWS/Cloud KMS key custody) |
| Malware Scanning | `backend/app/phr/scanning.py` (`ClamAV`, `CloudScanner`, fail-closed `scan()`) | **IMPLEMENTED AND VERIFIED** (synthetic) | **BLOCKED** (no live ClamAV/cloud scanner daemon) |
| Provider Callback Security | `backend/app/services/provider_callbacks.py` (`CallbackReplayGuard`) + `notifications.py` | **IMPLEMENTED AND VERIFIED** (synthetic) | **BLOCKED** (no live vendor webhooks) |
| Provider Monitoring | `backend/app/api/v1/providers.py` (`GET /api/v1/providers/status`) + `provider_registry.py` | **IMPLEMENTED AND VERIFIED** | Active `LAB_ADMIN` gated, zero secrets exposed |
