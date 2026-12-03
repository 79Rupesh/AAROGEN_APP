# MedConnect India — Master Engineering & Product Development Roadmap

## 1. High-Level Phase Progression & Dependencies

```mermaid
flowchart TD
    Current[Current Verified Baseline: Phase 1 to 4 LIS + Zero-Knowledge Crypto]
    
    subgraph Phase 5: Patient Identity & Recovery
        P5_1[Permanent Health ID Generator MC-P-YYYY-XXXX]
        P5_2[Mobile OTP & Blinded Index Search]
        P5_3[Lost ID Self-Service Recovery Flow]
        P5_4[Digital Health Card with QR]
    end

    subgraph Phase 6: Doctor Portal & Consent Engine
        P6_1[Doctor Registration & NMC Credential Verification]
        P6_2[Dedicated Doctor Desktop Portal /doctor]
        P6_3[Consent Grant Workflow OTP / QR Scan]
        P6_4[Longitudinal History, Delta Check Graphs & Encrypted Viewer]
    end

    subgraph Phase 7: WhatsApp Delivery & Print Network
        P7_1[Meta WhatsApp Business Cloud API & SMS Fallback]
        P7_2[Ephemeral Secure Token Link Dispatch]
        P7_3[Authorized Printing Partner Portal /print-partner]
        P7_4[Time-Limited Single-Use Print Tokens & Watermarking]
    end

    subgraph Phase 8: Inventory Automation & B2B Marketplace
        P8_1[Low-Stock & Near-Expiry Auto Alerts Email/SMS/In-App]
        P8_2[Supplier Onboarding & Product Catalog Engine]
        P8_3[B2B Purchase Order PO & Group-Purchasing Discounts]
        P8_4[Auto-Onboarding Delivered Lots to Lab Inventory]
    end

    subgraph Phase 9: Nationwide Production Deployment
        P9_1[PWA Manifest, Service Workers & Offline Caching]
        P9_2[MinIO / AWS S3 Encrypted Object Storage]
        P9_3[Hardened Docker Compose & Nginx Production Cluster]
        P9_4[NABL / DPDP Act 2023 Compliance Auditing]
    end

    Current --> P5_1
    P5_1 --> P5_2 --> P5_3 --> P5_4
    P5_4 --> P6_1
    P6_1 --> P6_2 --> P6_3 --> P6_4
    P6_4 --> P7_1
    P7_1 --> P7_2 --> P7_3 --> P7_4
    P7_4 --> P8_1
    P8_1 --> P8_2 --> P8_3 --> P8_4
    P8_4 --> P9_1
    P9_1 --> P9_2 --> P9_3 --> P9_4
```

---

## 2. Universal Application Strategy: One Codebase, Role-Based Workspaces
Every phase of MedConnect India directly extends the **ONE UNIVERSAL APPLICATION** (`frontend/`):
- Single responsive layout shell adapting dynamically across **Android, iOS, Tablets, Windows, and macOS**.
- Single login endpoint (`/login`) with dynamic post-login role routing to `/patient`, `/doctor`, `/lab`, `/supplier`, `/print-partner`, or `/platform`.
- Zero persistent caching of decrypted Protected Health Information (PHI) to guarantee security on shared clinic and cyber cafe computers.

---

## 3. Detailed Phase Specifications

### Phase 5: Permanent Patient Health ID & ID Recovery [COMPLETED & VERIFIED]
- **Status:** **COMPLETED & AUDITED** (November 2026)
- **Objectives:** Implement a lifetime unique health identifier (`MC-P-XXXXX-XXXXX-XXXXX-XXXXX-XXXXXX-C`, 130-bit entropy Crockford Base32 with Mod-32 checksum) that works across all participating laboratories without requiring Aadhaar, paired with zero-plaintext HMAC-SHA256 mobile OTP identity recovery and responsive digital patient card with vector QR code.
- **Implemented Modules & Artifacts:**
  - `backend/app/services/patient_id_service.py` (Crockford Base32 generator, Mod-32 checksum, QR payload)
  - `backend/app/services/otp_service.py` (HMAC-SHA256 verifier, rate limiting, cooldown, brute-force lockout)
  - `backend/alembic/versions/0005_phase5_patient_identity.py` (Schema migration applied to DB)
  - `frontend/src/components/DigitalPatientCard.tsx` (Responsive SVG QR card with print/copy support)
  - `frontend/src/components/PatientIdRecoveryModal.tsx` & `frontend/src/app/patient/recover/page.tsx` (Self-service recovery)
  - `frontend/src/app/(auth)/register/page.tsx` (Patient OTP self-registration)
  - Documentation: `PATIENT_IDENTITY_IMPLEMENTATION.md`, `OTP_SECURITY.md`, `PATIENT_ID_RECOVERY.md`, `DIGITAL_PATIENT_CARD_QR.md`, `PHASE_5_SECURITY_REVIEW.md`, `PHASE_5_TEST_REPORT.md`
  - Automated Tests: 44/44 tests passed (100% pass rate).

---

### Phase 6: Doctor Portal & Consent Engine
- **Objectives:** Build a dedicated, secure clinical workstation portal for verified doctors to look up patient history, review delta trends, and access encrypted PDF reports upon valid patient consent.
- **What Already Exists:**
  - `consent_grants` table and basic consent checking in backend.
  - Argon2id authentication and user sessions.
- **What Needs Modification:**
  - Extend PostgreSQL `user_role` enum with `DOCTOR`.
  - Update JWT token payload to support doctor role credentials.
- **What Must Be Newly Developed:**
  - Doctor registration and NMC license number capture.
  - Doctor Clinical Dashboard: `frontend/src/app/doctor/page.tsx`.
  - Patient Consent Request modal (OTP or in-portal approval).
  - Trend graph component for longitudinal parameter tracking (e.g. HbA1c over time).
- **Estimated Complexity:** High (5–6 days).
- **External Dependencies:** Charting library (Recharts or Chart.js) for clinical trendlines.

---

### Phase 7: WhatsApp / SMS Notification & Printing Partner Network
- **Objectives:** Automatically dispatch authenticated report access links to patient mobile devices upon pathologist verification, and enable verified cyber cafes/print shops to print reports on-demand using single-use tokens.
- **What Already Exists:**
  - Pathologist report verification endpoint (`POST /diagnostics/reports/{id}/verify`).
- **What Needs Modification:**
  - Hook report signing event to trigger background notification dispatcher.
- **What Must Be Newly Developed:**
  - `NotificationService` supporting WhatsApp Business Cloud API & SMS fallback.
  - Ephemeral token model: `print_authorization_tokens`.
  - Printing Partner Dashboard: `frontend/src/app/print-partner/page.tsx`.
  - Watermarked secure printing renderer with automatic post-print token invalidation.
- **Estimated Complexity:** High (5–6 days).
- **External Dependencies:** Meta WhatsApp Business API account / Twilio credentials.

---

### Phase 8: Lab Inventory Auto-Alerts & B2B Equipment Marketplace
- **Objectives:** Proactively alert laboratory administrators when reagents or consumables hit minimum thresholds or approach expiry dates, and provide a direct wholesale B2B marketplace to order supplies at group-discounted prices.
- **What Already Exists:**
  - `reagent_items`, `reagent_lots`, `minimum_threshold`, and `is_low_stock` in backend.
  - Automated BOM consumption upon test order accessioning.
- **What Needs Modification:**
  - Add scheduled background task / webhook to scan inventory levels and emit alerts.
- **What Must Be Newly Developed:**
  - B2B Supplier tables: `suppliers`, `supplier_products`, `purchase_orders`, `purchase_order_items`.
  - Supplier Portal: `frontend/src/app/supplier/page.tsx`.
  - Lab Procurement Catalog UI inside Lab Dashboard: `/lab?tab=procure`.
  - Automated lot onboarding: when a PO is marked delivered, new reagent lots are seeded automatically.
- **Estimated Complexity:** High (6–7 days).
- **External Dependencies:** Razorpay / Cashfree B2B payment gateway integration (optional initial wire transfer/credit terms).

---

### Phase 9: PWA Enablement & Multi-Node Cloud Deployment
- **Objectives:** Convert responsive frontend into an installable PWA with service workers, integrate S3-compatible cloud object storage for encrypted reports, and harden multi-container Docker deployment.
- **What Already Exists:**
  - Docker Compose configurations for local dev.
- **What Needs Modification:**
  - Move from local filesystem PDF storage (`backend/data/`) to MinIO / AWS S3 client.
  - Configure `next.config.js` and `manifest.json` for PWA offline capabilities.
- **What Must Be Newly Developed:**
  - Production Nginx configuration with valid Let's Encrypt TLS certificates.
  - Automated database backup and disaster recovery cron jobs.
- **Estimated Complexity:** Medium (4–5 days).
- **External Dependencies:** AWS S3 / Cloudflare R2 bucket credentials, Domain DNS.

---

## 3. Database Changes Required Across Roadmap

```sql
-- 1. Extend User Roles
ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'DOCTOR';
ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'SUPPLIER';
ALTER TYPE user_role ADD VALUE IF NOT EXISTS 'PRINT_PARTNER';

-- 2. Enhance Global Patient Identity
ALTER TABLE global_patients 
ADD COLUMN IF NOT EXISTS permanent_health_id VARCHAR(32) UNIQUE,
ADD COLUMN IF NOT EXISTS recovery_mobile_hash VARCHAR(64),
ADD COLUMN IF NOT EXISTS health_card_qr_payload TEXT;

-- 3. Doctor Verification & Credentials
CREATE TABLE IF NOT EXISTS doctor_profiles (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    nmc_registration_number VARCHAR(64) NOT NULL UNIQUE,
    state_medical_council VARCHAR(128) NOT NULL,
    specialization VARCHAR(128),
    clinic_address TEXT,
    is_verified BOOLEAN NOT NULL DEFAULT false,
    verified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 4. Printing Partner Ephemeral Tokens
CREATE TABLE IF NOT EXISTS print_authorization_tokens (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    report_id UUID NOT NULL REFERENCES diagnostic_reports(id) ON DELETE CASCADE,
    patient_id UUID NOT NULL REFERENCES global_patients(id) ON DELETE CASCADE,
    partner_id UUID REFERENCES users(id),
    token_hash VARCHAR(64) NOT NULL UNIQUE,
    expires_at TIMESTAMPTZ NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'ACTIVE', -- ACTIVE, REDEEMED, EXPIRED
    redeemed_at TIMESTAMPTZ,
    redeemed_ip VARCHAR(64),
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- 5. B2B Marketplace Tables
CREATE TABLE IF NOT EXISTS suppliers (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    company_name VARCHAR(255) NOT NULL,
    gstin VARCHAR(32) NOT NULL UNIQUE,
    drug_license_number VARCHAR(128),
    is_verified BOOLEAN NOT NULL DEFAULT false,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS supplier_products (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    supplier_id UUID NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    category VARCHAR(64) NOT NULL, -- REAGENT, ANALYZER, CONSUMABLE
    name VARCHAR(255) NOT NULL,
    catalog_number VARCHAR(128),
    unit_of_measure VARCHAR(32) NOT NULL,
    mrp NUMERIC(12, 2) NOT NULL,
    discounted_price NUMERIC(12, 2) NOT NULL,
    minimum_order_qty INTEGER NOT NULL DEFAULT 1,
    in_stock BOOLEAN NOT NULL DEFAULT true,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS purchase_orders (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    laboratory_id UUID NOT NULL REFERENCES laboratories(id) ON DELETE CASCADE,
    supplier_id UUID NOT NULL REFERENCES suppliers(id) ON DELETE CASCADE,
    po_number VARCHAR(64) NOT NULL UNIQUE,
    total_amount NUMERIC(12, 2) NOT NULL,
    status VARCHAR(32) NOT NULL DEFAULT 'SUBMITTED', -- SUBMITTED, CONFIRMED, DISPATCHED, DELIVERED, CANCELLED
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
```
