# AAROGEN PROVIDER-001 FCM

- **Implementation:** `backend/app/services/provider_readiness.py` (`prepare_notice`) enforces data-only FCM HTTP v1 fragments (`{"message": {"data": {"ref": str(ref)}}}`) with no registration token, diagnosis, or Health ID in external payloads.
- **Mobile Integration:** `apps/android/lib/features/mobile/` (`notice_center.dart`, `mobile_repository.dart`, `mobile_settings.dart`) handles authenticated inbox polling and logout/account-switch cleanup.
- **Live Status:** **BLOCKED** (no Firebase project or service-account credentials configured).
