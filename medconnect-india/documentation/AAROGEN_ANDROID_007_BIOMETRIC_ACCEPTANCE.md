# ANDROID-007 | Device lock

MobileBridge.kt exposes device credential availability separately from strong biometric availability. On API 30+ a previously confirmed credential establishes an Android Keystore enrollment marker. Missing or invalidated enrollment requires credential confirmation. The older path uses the system credential activity. Cancellation and Android errors cannot confirm an unlock. Raw biometric data never enters Dart.

The guard reads its policy from secure storage. It locks on inactivity or protected background transitions. A successful local prompt must be followed by server session revalidation. A revoked account cannot be restored by a local result. Reset uses sign-out. Local unlock cannot satisfy the server TOTP or workstation step-up.

See TEST_REPORT for automated policy checks and the emulator capability query. A method-channel response demonstrating availability is insufficient evidence of hardware success. Successful physical biometric authentication, credential fallback on each OS, repeated failures and lockout, enrollment changes, hardware-backed key loss and recovery are **NOT EXECUTED**. Repeat these with an authorized secured phone and test identity using PHYSICAL_DEVICE_TEST_PLAN.
