# MedConnect India — Frontend Source Code Reference

## Technology Stack & Architecture

- **Framework**: Next.js 15.5+ App Router
- **UI Library**: React 19, TypeScript (Strict Mode)
- **Styling**: Tailwind CSS, Lucide React Icons
- **Target Platforms**: Universal Responsive Application (Mobile Smartphones, Tablets, Desktop Workstations)
- **State Management**: React Hooks (`useState`, `useEffect`, `useCallback`)
- **PWA Capabilities**: Installable web manifest, viewport optimization, responsive touch targets

---

## Key Pages & Routes (`src/app`)

### 1. Patient Portal (`/patient`)
- **Path**: `src/app/patient/page.tsx`
- **Features**:
  - Displays authenticated or registered patient's active Digital Health Card.
  - Decrypts and renders diagnostic test reports client-side using Web Cryptography API.
  - Surfaces quick action for offline QR code display and sharing.
  - Zero-Knowledge assurance: displays diagnostic reports only after local client key unlocking.

### 2. Patient Registration (`/register`)
- **Path**: `src/app/register/page.tsx`
- **Features**:
  - Step 1: Mobile number entry with automatic E.164 normalization.
  - Step 2: 6-digit OTP verification with 60-second resend cooldown timer.
  - Step 3: Optional demographic entry (Full Name, Birth Year).
  - Step 4: Instant issuance and display of permanent MedConnect Health ID (`MC-P-...`).

### 3. Patient ID Recovery (`/patient/recover`)
- **Path**: `src/app/patient/recover/page.tsx`
- **Features**:
  - Step 1: Mobile number entry and OTP dispatch.
  - Step 2: OTP verification.
  - Step 3: Recycled SIM Demographic Challenge (requests registered legal name or birth year).
  - Step 4: Displays masked confirmation and resolved permanent Health ID.

### 4. Laboratory Operations (`/lab`)
- **Path**: `src/app/lab/page.tsx`
- **Features**:
  - Laboratory technician and pathologist dashboard.
  - Clinical order intake, ASTM/HL7 analyzer ingest status, and reagent inventory levels.
  - Integrated QR scanner for verifying incoming patient Health IDs.

---

## Core UI Components (`src/components`)

### 1. `DigitalPatientCard.tsx`
- Renders the official MedConnect India Digital Health Card.
- Displays:
  - Patient Full Name (or privacy masked string).
  - Permanent Health ID formatted with hyphenated groups (`MC-P-XXXXX-XXXXX-XXXXX-XXXXX-XXXXX-C`).
  - Active status badge (ACTIVE / SUSPENDED).
  - High-density offline QR code.
- **Privacy Enforcement**: Offline QR payload contains solely `v` (version) and `pid` (Patient ID). Zero patient names, phone numbers, or diagnostic records are embedded.

### 2. `PatientIdRecoveryModal.tsx`
- Reusable modal dialog for self-service ID recovery from any dashboard.
- Features multi-step state machine:
  1. `REQUEST_OTP`
  2. `VERIFY_OTP`
  3. `CHALLENGE` (Recycled SIM demographic verification)
  4. `SUCCESS` (Displays resolved permanent Health ID)
  5. `ERROR` (Lockout and diagnostic center assistance advice)

---

## Client-Side Cryptography (`src/lib/crypto.ts`)

- Implements Web Cryptography API primitives:
  - X25519 ECDH key generation.
  - Key encapsulation / decapsulation.
  - AES-GCM decryption of clinical diagnostic report payloads.
- Guarantees private keys never leave the patient's local browser storage.
