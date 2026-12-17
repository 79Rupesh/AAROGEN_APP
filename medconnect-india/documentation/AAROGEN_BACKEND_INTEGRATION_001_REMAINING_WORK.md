# AAROGEN BACKEND-INTEGRATION-001 REMAINING WORK

## 1. Production Release Blockers (Status: **BLOCKED**)

1. **External Providers (`PROVIDER-001`):** Production SMS (Twilio/Gupshup), SMTP, push notifications (FCM), production KMS custody, S3 IAM prefix isolation, and live antivirus scanner.
2. **Hardware Acceptance:** Physical analyzer integration, physical barcode scanner, physical printer spooling, and physical Android device testing.
3. **Containerized Staging Execution:** Run `docker compose -f infrastructure/docker/docker-compose.staging.yml up --build` in a Docker/Linux staging host with real TLS certificates and live Redis.
4. **Clinical SOP & Governance Sign-Off:** Laboratory-approved QC SOP thresholds, NMC/HPR practitioner verification API, and explicit production release approval.
5. **Code Signing:** Production-signed Android release APK/AAB and Windows Authenticode signing for Desktop EXE/installer.
