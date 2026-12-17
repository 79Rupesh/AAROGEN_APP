# ANDROID-007 | Device integrity

MainActivity.kt exposes package certificate digest, debuggability, test keys and selected local root indicators through aarogen/integrity. The release gate in lib/main.dart now checks the 64-hex AAROGEN_SIGNING_CERT_SHA256 against the native result and requires a non-debuggable app. Channel failure or missing configuration leaves the user on a configuration error. With Play signing the installed app signer must be approved separately from any upload key.

android007_test.dart exercises absent, malformed, changed and debug signals as policy inputs. The debug AVD is permitted only in development. A local indicator can be forged. No clinical access depends only on these signals. No new automatic trust or denial decision based solely on root heuristics. Backend identity, MFA, role, branch, consent, RLS, report signature and workstation restrictions continue to apply.

**BLOCKED** for live Play Integrity. There is no verified server token exchange, request binding, freshness or replay enforcement for Play attestation. Provision an approved app, project, signer rotation and risk policy, then independently exercise server verification, replay rejection, stale and unavailable attestation. No fake Play verdicts were generated. A real configured non-debug signer has not been accepted end-to-end.
