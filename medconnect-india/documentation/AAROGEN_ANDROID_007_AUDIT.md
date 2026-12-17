# ANDROID-007 | Repository audit

13 December 2026. The checkout already contained 77 modified and 170 untracked entries. Changes were made in place. No applicable AGENTS.md was found in the workspace. The root pytest cache was inaccessible. No history reset, data removal, production operations or portal rewrite.

Read the development checkpoint and the prior ANDROID-005, ANDROID-006, CLINICAL-004/005, SECURITY-001/FIX and notification reports. Compared them with the native source, manifests, Gradle rules, Dart lock, integration and widget tests, FastAPI booking factory, isolated parity driver and the security CI workflow. The initial Android tree included 47 library files, 19 tests, 7 integration files and 28 Android app source files.

## Starting state

* aapt across the 13 existing APKs showed version codes 1 to 9. The latest package was com.aarogen.health 0.8.0+9, 214216197 bytes. SHA-256 B30B2712DE7A9B93C6678B1DE404294D10DB6747C5EF34ABA4B682135492875D matched both the checkpoint and installed package. Build 10 was unused.
* From backend, `python -m alembic heads` reported 0028_android_006. Keep that lineage. No index or migration was justified by the badge optimization.
* No phone was listed by `adb devices -l`. The dedicated API 30 AVD is the selected device. Other user AVDs were left alone.
* The original guard parsed build configuration twice and could revalidate once on foreground and again after unlocking. A full-size logo was decoded even for the toolbar. Dashboard reads were sequential. The doctor directory reloaded notification data not displayed there. An unread badge requested a full page projection and count.
* Native PDF work was already on a background executor. Older devices use an anonymous unlinked file descriptor. The Flutter viewer needed explicit handling for document replacement and pending renders during a protected lifecycle transition.
* Existing Android integrity signals are local observations. They do not authenticate a user. No server-bound Play attestation was present. Existing TLS tests included a hostname case that could terminate at DNS failure. The additional test uses a reachable server with a mismatched IP subject alternative name.
* Authentication, consent, MFA, clinical signing restrictions and RLS must be checked at their original boundaries. The booking service is isolated. This milestone does not enable clinical, payment, external delivery or production operations.
