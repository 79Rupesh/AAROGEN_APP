# ANDROID-006 | Architecture and trust boundaries

This is an isolated extension of the existing FastAPI booking service. No release router, clinical writer, public callback, new datastore or clinical approval was added. Nest remains read-only. No new Flutter dependencies.

1. Backend requests retain the existing bearer, CSRF, current-session, MFA and tenant dependencies. Only the isolated booking factory in `backend/app/booking/app.py` enables producers for its transactions.
2. `backend/alembic/versions/0028_android_006.py` follows `0027_clinical_005` and loads the adjacent SQL. Source triggers write per-recipient event snapshots and optional channel jobs before commit. A rollback removes all three changes. No patient names, contact details, results or PDF links are copied.
3. `mobile_notice.inbox` is both the durable event record for an eligible recipient and the read model. Source action plus kind, workspace and owner are unique. Its opaque ID is independent of the protected object ID. A worker cannot list the inbox or fetch a medical record.
4. `backend/app/booking/mobile.py` serves authorized pages, bulk read state, safe destinations, session-bound registrations, preferences and version policy. `backend/app/services/notifications.py` handles synthetic dispatch. The inbox is usable without a channel provider or OS permission.
5. Flutter `apps/android/lib/features/mobile/` shares one repository, center and preferences/help view. The active Patient, Doctor or selected lab site owns a disposable scope. A badge loads one page of one item. The center loads 25 on demand. Closing or switching invalidates callbacks. No eager load of eight workspaces.
6. `apps/android/lib/app/app_guard.dart` and `android/app/src/main/kotlin/com/aarogen/health/MobileBridge.kt` under the Flutter app coordinate secure storage, Android system prompts, notification channels and a private entry activity. The existing authenticated dashboard and document readers retain authority.

## Version and support

The selected API origin supplies minimum build, latest build and maintenance state. The app compares numeric build codes from Android on startup/resume and shows a blocking screen for returned restrictions. Retry rechecks policy. A failed lookup alone does not imply a mandatory upgrade. The help page shows version, optional updates and local guidance without ticket creation, attachments, external download or fabricated contacts. Signed distribution and [Play In-App Updates](https://developer.android.com/guide/playcore/in-app-updates) require a configured authorized store release. Production enforcement would also require service-side rollout gates. No self-installer.

## UI review

Replaced the Patient bell shortcut with actual server events. Added the Doctor entry outside verification and PDF screens, and a site-scoped entry outside lab forms for Owner, Branch Admin, Receptionist, Technician, Phlebotomist and Pathologist. A task opens a refreshed permitted worklist. No notification performs a clinical action. Lists support scrolling, flexible wrapping, tooltips, empty, denied, offline, loading, previous/next and retry states. Message keys are local English/Hindi. Times use the active locale, device time zone and hour format. Exhaustive TalkBack, keyboard, OEM and physical layout acceptance remains open.
