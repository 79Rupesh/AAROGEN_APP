# MedConnect India — Cryptographic Limitations & Threat Model Notes

## 1. Browser & JavaScript Memory Hygiene
- **Non-extractable RAM vs. JS TypedArrays:** `@noble/curves` X25519 operations and WebCrypto AES-GCM key imports operate on `Uint8Array` buffers in JavaScript memory.
- While MedConnect India explicitly scrubs transient key arrays using `.fill(0)` in `finally` blocks and on `lockVault()` / `lockDoctorVault()`, **JavaScript cannot guarantee perfect physical RAM erasure** due to V8 JIT optimizations, garbage collector copies, and OS swap/hibernation.

## 2. XSS & Device Compromise
- **Endpoint Compromise:** Zero-knowledge encryption protects data at rest on the server and in transit, but **cannot protect against a compromised client device** (malware, keyloggers, malicious browser extensions) or **Cross-Site Scripting (XSS)** executing in the same origin while a vault is unlocked.
- Mitigations in place: `HttpOnly` auth cookies, double-submit CSRF tokens, `Cache-Control: no-store` on sensitive endpoints, and PBKDF2 (600,000 iterations) vault wrapping.

## 3. External Dependencies Blocking Production Deployment
1. **Live NMC / ABDM HPR Doctor Verification API:**
   - Currently `is_doctor_verified` cannot be obtained from a live national registry. Production deployments must fail closed (`is_doctor_verified = False`) until an official NMC/HPR verification adapter is integrated.
2. **Live SMS OTP Gateway:**
   - Real patient mobile verification requires production SMS provider credentials (currently synthetic/mock in development/testing).
3. **Independent Security Assessment & HSM/KMS:**
   - Automated unit, security, and E2E tests do **not** constitute production readiness; external penetration testing and production secret/KMS hardening are still required.
