# AAROGEN — PROVIDER-CLOSURE-001 Defect & Blocker Register

| Item | Status | Classification | Detail / Blocker |
|---|---|---|---|
| Live FCM, Twilio, SMTP, S3, KMS, ClamAV, Merchant Payment acceptance | **BLOCKED** | External Dependency | Requires authorized external accounts, commercial/organizational approval, and out-of-band staging/production credentials. |
| Live Redis runtime acceptance (`tests/integration_redis.py`) | **BLOCKED** | Local Environment | No local `redis-server` binary / WSL unavailable on this Windows host. |
| Actual Prometheus / Grafana runtime scraping | **NOT EXECUTED** | Local Environment | Configuration files created under `infrastructure/monitoring/`; monitoring stack not deployed locally. |
| Physical Android device & interactive GUI click-through | **NOT EXECUTED** | Hardware / Acceptance | Covered by unit/widget tests (`85 passed, 2 skipped`) and APK build (`0.10.5+17`); physical device testing pending `NATIVE-ACCEPTANCE-001` closure. |
