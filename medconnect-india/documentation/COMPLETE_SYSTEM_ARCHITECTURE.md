# MedConnect India — Complete System Architecture Specification

## 1. High-Level Modular Monolith Architecture
MedConnect India follows a high-performance, asynchronous Modular Monolith pattern, powered by **ONE UNIVERSAL APPLICATION** on the frontend (Next.js 15 PWA) and a robust asynchronous FastAPI backend:

```mermaid
graph TB
    subgraph ONE Universal MedConnect India Application
        UniversalPWA[Universal Next.js 15 PWA Shell - Single Codebase]
        MobileView[Mobile Smartphone View - Touch / Bottom Bar]
        TabletView[Tablet View - Split-Pane Clinical Charting]
        DesktopView[Desktop / Laptop View - High-Density LIS Workbenches]
        SharedPCView[Shared Computer / Cyber Cafe Mode - Zero-Persistence In-Memory]
        
        UniversalPWA --> MobileView
        UniversalPWA --> TabletView
        UniversalPWA --> DesktopView
        UniversalPWA --> SharedPCView
    end

    subgraph Edge & Ingress Layer
        NginxProxy[Nginx Reverse Proxy & SSL Termination - Ports 80/443]
        RateLimiter[IP & Tenant Token Bucket Rate Limiter]
    end

    subgraph MedConnect Core Backend FastAPI 0.115+
        AuthSvc[Auth & RBAC Service Argon2id / JWT]
        TenantMgr[Tenant Security Context Dependency]
        PatientSvc[Patient Identity & Consent Engine]
        ClinicalLIS[LIS Diagnostic Workflow Engine]
        InventorySvc[BOM & Reagent Consumption Service]
        QCEngine[Westgard & Levey-Jennings Engine]
        MarketplaceSvc[B2B GPO Marketplace Engine]
        NotificationSvc[WhatsApp & SMS Dispatch Service]
        CryptoSvc[Key Envelope & Capsule Manager]
    end

    subgraph Data & Storage Layer
        Postgres[(PostgreSQL 16/18 with Row-Level Security)]
        RedisCache[(Redis Session & Rate Limit Store)]
        EncryptedStore[(Encrypted PDF Object / Disk Store)]
    end

    subgraph Physical Lab Edge Gateway
        LabGateway[Python Lab Gateway Daemon]
        AnalyzerSerial[ASTM E1381/E1394 Serial / TCP]
        AnalyzerHL7[HL7 v2.x MLLP Socket]
        LocalBuffer[(Local SQLite Offline Buffer)]
    end

    UniversalPWA --> NginxProxy
    NginxProxy --> RateLimiter
    RateLimiter --> AuthSvc
    RateLimiter --> TenantMgr

    TenantMgr --> ClinicalLIS
    TenantMgr --> InventorySvc
    TenantMgr --> QCEngine
    TenantMgr --> PatientSvc
    TenantMgr --> MarketplaceSvc

    ClinicalLIS --> Postgres
    InventorySvc --> Postgres
    QCEngine --> Postgres
    PatientSvc --> Postgres
    AuthSvc --> RedisCache

    ClinicalLIS --> NotificationSvc
    NotificationSvc -.-> WhatsAppClient

    ClinicalLIS --> CryptoSvc
    CryptoSvc --> EncryptedStore

    AnalyzerSerial --> LabGateway
    AnalyzerHL7 --> LabGateway
    LabGateway <--> LocalBuffer
    LabGateway -->|HTTPS mTLS / API Key| ClinicalLIS
```

---

## 2. End-to-End Stakeholder Workflows

### A. Patient Lifetime Registration & Report Access Workflow
```mermaid
sequenceDiagram
    autonumber
    actor Patient
    actor LabStaff as Lab Receptionist
    participant API as MedConnect API
    participant DB as PostgreSQL
    participant WhatsApp as WhatsApp / SMS Gateway
    participant Browser as Patient Browser Crypto Vault

    Patient->>LabStaff: Visits lab, provides Mobile No. & Demographic details (No mandatory Aadhaar)
    LabStaff->>API: Lookup Patient by Mobile Blinded Hash
    alt Patient Exists
        API-->>LabStaff: Return existing Permanent Health ID (e.g. MC-P-2026-10492)
    else New Patient
        API->>DB: Create Global Patient Record & Permanent Health ID
        API-->>LabStaff: Generated Permanent Health ID & QR
    end
    LabStaff->>API: Book Test Order (e.g. Lipid Profile, CBC)
    Note over LabStaff,API: Sample collected, barcode labeled, routed to analyzer
    Note over API: Pathologist reviews results and digitally signs report
    API->>WhatsApp: Send Notification with Secure Link (https://medconnect.in/r/enc-token)
    WhatsApp-->>Patient: Delivers WhatsApp Message with 1-Click Link
    Patient->>Browser: Clicks link on Mobile / Desktop
    Browser->>API: Authenticate & Fetch Encrypted Key Capsule + Ciphertext
    Browser->>Browser: Web Crypto API (X25519 + AES-256-GCM) Decrypts PDF in memory
    Browser-->>Patient: Displays Verified Diagnostic PDF report with QR verification code
```

---

### B. Doctor Consultation & Patient Record Access Workflow
```mermaid
sequenceDiagram
    autonumber
    actor Doctor
    actor Patient
    participant DocPortal as Doctor Dashboard (/doctor)
    participant API as MedConnect API
    participant DB as PostgreSQL

    Patient->>Doctor: Enters clinic for medical consultation
    Doctor->>DocPortal: Enters Doctor User ID & Password
    DocPortal->>API: Authenticate Doctor (Role: DOCTOR)
    Doctor->>DocPortal: Inputs Patient Permanent Health ID or Scans Health Card QR
    DocPortal->>API: Request Patient Diagnostic History (Patient ID: MC-P-2026-10492)
    API->>DB: Check Consent Grants Table
    alt Active Consent Exists
        API-->>DocPortal: Return Historical Test Results, Delta Trends & Encrypted PDF Capsule
    else No Consent
        API->>Patient: Send Consent Request Prompt (SMS / WhatsApp OTP: 4-digit code)
        Patient-->>Doctor: Verbally shares 4-digit Consent OTP
        Doctor->>DocPortal: Submits Consent OTP
        DocPortal->>API: Verify OTP & Create Temporary Consent Grant (Valid for 4 hours)
        API-->>DocPortal: Return Historical Test Results, Delta Trends & Encrypted PDF Capsule
    end
    DocPortal-->>Doctor: Displays Complete Test History, Panic Alerts & Diagnostic Graphs
    Note over API,DB: Log immutable audit event (AuditID, DoctorID, PatientID, Timestamp, Purpose)
```

---

### C. Laboratory Workflow (Accessioning to Inventory Consumption)
```mermaid
sequenceDiagram
    autonumber
    actor Tech as Lab Technician
    actor Path as Pathologist
    participant Gateway as Analyzer Gateway
    participant API as MedConnect API
    participant BOM as BOM / Inventory Service
    participant DB as PostgreSQL

    Tech->>API: Scan Sample Barcode (Accessioning)
    Gateway->>API: Ingest Raw Analyzer Results (ASTM / HL7)
    API->>API: Validate against Test Catalog Reference Ranges & Delta Checks
    alt Panic Value Detected
        API-->>Tech: Display High-Priority Critical Value Visual Alert
    end
    Tech->>API: Submit Technician Review
    Path->>API: Review Clinical Findings & Approves Results
    Path->>API: Digitally Sign Report with Ed25519 Key
    API->>BOM: Trigger Automated Reagent Consumption (BOM)
    BOM->>DB: Deduct Reagent Milliliters / Tests from Active Reagent Lot
    alt Reagent Stock Drops Below Minimum Threshold
        BOM->>API: Emit Low-Stock Event
        API-->>Tech: Display Dashboard Low-Stock Warning & Send Email/SMS to Lab Admin
    end
    API->>DB: Persist Diagnostic Report & Encrypted Storage File
```

---

### D. Authorized Printing Partner Workflow (Cyber Cafe / Document Shop)
```mermaid
sequenceDiagram
    autonumber
    actor Patient
    actor Shopkeeper as Printing Partner
    participant ShopPortal as Partner Print Portal (/print-partner)
    participant API as MedConnect API
    participant DB as PostgreSQL

    Patient->>Patient: Opens MedConnect Patient Portal, clicks "Print at Local Center"
    Patient->>API: Selects authorized nearby Print Shop & generates 6-digit Print Token
    API-->>Patient: 6-digit Print Token & One-Time QR (Expires in 15 minutes)
    Patient->>Shopkeeper: Shows Print Token / QR code at counter
    Shopkeeper->>ShopPortal: Logs in with Partner Credentials and enters Print Token
    ShopPortal->>API: Validate Print Token & Partner IP / Hardware Binding
    API->>DB: Verify token validity, not expired, single-use
    API-->>ShopPortal: Stream Printable Single-Session Watermarked PDF
    ShopPortal->>Shopkeeper: Auto-triggers Direct Browser Print Dialog
    Note over ShopPortal: PDF cannot be downloaded or saved permanently; canvas/blob revoked
    API->>DB: Invalidate Print Token immediately (Status: PRINTED)
    API->>DB: Write Audit Log (PartnerID, PatientID, ReportID, Timestamp, IP)
```

---

### E. B2B Reagent & Equipment Procurement Workflow
```mermaid
sequenceDiagram
    autonumber
    actor LabAdmin as Laboratory Admin
    actor Supplier as Equipment / Reagent Vendor
    participant Portal as MedConnect Procurement Marketplace
    participant API as MedConnect API
    participant DB as PostgreSQL

    LabAdmin->>Portal: Navigates to B2B Procurement tab
    Portal->>API: Fetch Group-Purchasing Catalog with Tiered Wholesale Discounts
    API-->>Portal: List Reagents, Hematology Packs, Tubes, Analyzers with MedConnect Pricing
    LabAdmin->>Portal: Adds 10x CBC Reagent Lot Packs + 500 Vacutainers to Cart
    LabAdmin->>Portal: Submits Purchase Order (PO)
    API->>DB: Create Purchase Order (Status: PO_SUBMITTED)
    API->>Supplier: Send PO Notification to Verified Supplier Dashboard
    Supplier->>Portal: Accepts PO, inputs Batch/Lot Numbers & Dispatch Tracking
    Supplier->>LabAdmin: Ships Goods directly to Lab Premises
    LabAdmin->>Portal: Confirms Delivery & Accepts Lot Inspection
    API->>DB: Automatically Onboard new Reagent Lots into Lab's Inventory Active Lots
    Note over API,DB: Commission & Settlement processed according to B2B Agreement
```
