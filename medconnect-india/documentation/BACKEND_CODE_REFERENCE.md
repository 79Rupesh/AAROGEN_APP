# MedConnect India — Backend Source Code Reference

## Technology Stack & Architecture

- **Framework**: FastAPI (Asynchronous Python 3.14+)
- **Database ORM**: SQLAlchemy 2.0 Async (`async_sessionmaker`, `greenlet`)
- **Database Driver**: `psycopg` (version 3, binary async driver)
- **Database Engine**: PostgreSQL 18 with Row-Level Security (RLS)
- **Cryptography**: `cryptography` (X25519, Ed25519, AES-256-GCM, HMAC-SHA256)
- **Task Scheduling & Event Handling**: Native Python AsyncIO

---

## Core Services

### 1. `app.services.patient_id_service.PatientIDService`
Implements the generation and validation of permanent MedConnect Patient Health IDs.
- **Prefix**: `MC-P-`
- **Entropy Source**: `secrets.token_bytes(17)` (136 raw pseudo-random bits, providing >130 bits of cryptographic entropy).
- **Encoding**: Crockford Base32 alphabet (`0123456789ABCDEFGHJKMNPQRSTVWXYZ`, excluding `I`, `L`, `O`, `U` to eliminate human transcription errors).
- **Check Character**: Modulo-37 hybrid checksum.
- **Mathematical Guarantees**:
  - $100\%$ detection of single-character transcription substitutions.
  - Provable upper bound on adjacent character transposition errors.
- **Format**: `MC-P-XXXXX-XXXXX-XXXXX-XXXXX-XXXXX-C` (total 35 characters).

### 2. `app.services.otp_service.OTPService`
Provides provider-independent mobile phone verification with defense against brute-force attacks, toll fraud, and recycled SIMs.
- **HMAC Verification**: Hashes OTP codes using server-side pepper (`OTP_PEPPER`) via HMAC-SHA256 (`phone:otp:purpose`). Plaintext OTPs are NEVER persisted to the database.
- **Single-Use Enforcement**: Verified codes are immediately marked `is_verified=True` and expired.
- **Distributed Rate Limiting**: Backed by PostgreSQL table `ip_rate_limits`. Tracks sliding windows per client IP across all API workers.
- **Delivery Verification**: Dispatches SMS via configured provider (`MockSMSProvider` or `TwilioSMSProvider`) and verifies delivery confirmation before reporting success.

### 3. `app.core.crypto`
Core cryptographic engine supporting Zero-Knowledge medical record transmission.
- `encrypt_aes_gcm(plaintext, key)`: AES-256-GCM authenticated encryption.
- `decrypt_aes_gcm(ciphertext, key)`: AES-256-GCM verification and decryption.
- `encapsulate_key_x25519(recipient_public_key)`: Generates ephemeral keypair, performs Diffie-Hellman exchange, and derives symmetric Data Encryption Key (DEK).
- `decapsulate_key_x25519(ephemeral_public_key, recipient_private_key)`: Patient-side DEK derivation.
- `compute_blind_index(raw_identifier)`: Deterministic HMAC-SHA256 with pepper, preventing plain text search while allowing exact-match lookups.

---

## API Routers (`app.api.v1`)

| Router | File | Key Endpoints | Responsibilities |
| :--- | :--- | :--- | :--- |
| `patients` | `patients.py` | `/register`, `/recover`, `/otp/request`, `/qr/resolve`, `/me/reports` | Self-service registration, SIM challenge recovery, QR verification. |
| `auth` | `auth.py` | `/register`, `/login`, `/refresh`, `/logout` | Staff authentication, JWT issuance, token rotation, lockout. |
| `clinical` | `clinical.py` | `/orders`, `/orders/{id}/results`, `/reports/generate` | Clinical orders, LIS workflow, encrypted PDF generation. |
| `gateway` | `gateway.py` | `/ingest/astm`, `/ingest/hl7`, `/labels/zpl` | Medical analyzer interface, ASTM 1381/1394, HL7 v2.5 ORU^R01. |
| `inventory` | `inventory.py` | `/reagents`, `/reagents/consume`, `/alerts` | Automated Bill of Materials (BOM) FIFO reagent depletion. |
| `qc` | `qc.py` | `/runs`, `/rules/evaluate` | Westgard multi-rule statistical quality control ($1_{3s}, 2_{2s}, R_{4s}, 4_{1s}, 10_x$). |
| `rbac` | `rbac.py` | `/tenants/{id}/users`, `/roles` | Multi-tenant laboratory role-based access control. |
| `health` | `health.py` | `/`, `/health` | Kubernetes readiness, liveness, and DB connectivity probes. |

---

## Database Models (`app.models`)

- `GlobalPatient`: Central identity registry (`permanent_patient_id`, `blind_index_phone`, `birth_year`, `patient_public_key`, `card_status`).
- `OTPVerification`: Ephemeral OTP hashes (`phone_blind_index`, `otp_verifier_hash`, `purpose`, `attempts`, `expires_at`).
- `IPRateLimit`: Cross-worker distributed rate limiting (`ip_address`, `request_count`, `window_start`, `updated_at`).
- `PatientRecoveryEvent`: Audit trail of recovery and QR scan attempts.
- `LabPatientRecord`: Tenant-scoped patient demographic records protected by RLS.
- `DiagnosticOrder`, `OrderTestResult`: Tenant-scoped laboratory orders and validated test results.
