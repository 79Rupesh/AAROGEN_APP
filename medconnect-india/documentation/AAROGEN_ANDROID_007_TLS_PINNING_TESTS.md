# ANDROID-007 | TLS and SPKI

Run from apps/android with Flutter and the locked Dart dependencies, OpenSSL, Python and cryptography.

```
flutter test --no-pub --reporter expanded test/android007_tls_test.dart
flutter test --no-pub --concurrency=1 --reporter expanded
```

The first command passed 1 test and the full suite passed 77 with 2 unrelated live-contract skips. The original security_001_fix_pinning_test.dart supplies primary, backup, mismatch and untrusted-chain coverage. The additional test creates a temporary TEST ONLY issuer, separate current and replacement keys, an expired certificate and a certificate for a different IP. Both valid sockets reached the server. Wrong pins, expired leaf even with matching pin, and wrong IP even with matching pin did not reach the HTTP handler. The fixture also interrupts a local connection, rejects HTTP in the pinned client and rejects a production cleartext origin. Temporary keys are removed on test teardown.

The [Dart connection factory](https://api.dart.dev/dart-io/HttpClient/connectionFactory.html) in lib/app/pinned_http_client.dart checks the actual socket before HTTP traffic. Chain and hostname checks are preserved. An explicit test trust root lives only in the fixture context. No trust-all callback or HTTP fallback. The debug manifest permits loopback development addresses only. Production enrollment, remote certificates, proxy and real network transitions, native system trust interoperability, approved pins with rotation drills and a configured staging release remain **BLOCKED**.
