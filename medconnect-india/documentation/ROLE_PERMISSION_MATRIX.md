# MedConnect India — Role & Permission Matrix (RBAC & Multi-Tenant Enforcement)

## 1. Principles of Least Privilege & Zero-Knowledge Enforcement
In MedConnect India, authorization is enforced across two complementary layers:
1. **Application-Layer RBAC:** Fine-grained API endpoint permissions enforced via FastAPI dependencies.
2. **PostgreSQL Database-Layer Row-Level Security (RLS):** Physical database policies filtering rows by `laboratory_id = current_setting('app.current_tenant_id')::uuid`.
3. **Cryptographic Zero-Knowledge Boundary:** Even if an administrative role possesses full database or application access, medical report plaintext is encrypted client-side using patient public keys. Administrative roles cannot view decrypted diagnostic clinical data without patient consent keys.

---

## 2. Complete 10-Role Permission Matrix

| Permission / Action | Platform Super Admin | Laboratory Owner | Lab Admin | Pathologist | Lab Tech | Receptionist / Phleb | Doctor (Clinician) | Patient | Supplier (Vendor) | Printing Partner |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **System Configuration & Billing** | ✅ Full | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Tenant Onboarding & Compliance** | ✅ Full | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Laboratory Profile & Staff RBAC** | ❌ Read Only | ✅ Full | ✅ Full | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Manage Test Catalog & Reference Ranges** | ❌ | ✅ Full | ✅ Full | ✅ Edit Ranges | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Patient Registration (Demographics/Mobile)**| ❌ | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Order Test & Barcode Generation** | ❌ | ✅ | ✅ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| **Accessioning & Worklist Review** | ❌ | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Raw Analyzer Result Entry & Edit**| ❌ | ❌ | ❌ | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Pathologist Clinical Verification & Sign**| ❌ | ❌ | ❌ | ✅ (Ed25519) | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **QC Westgard Rule Analysis & Setup**| ❌ | ✅ | ✅ | ✅ | ✅ View/Run | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Inventory Reagent Stock & Thresholds**| ❌ | ✅ Full | ✅ Full | ❌ | ✅ Consume | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Procure Reagents/Supplies (B2B)** | ❌ | ✅ Full | ✅ Full | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Supplier Product Listing & Orders**| ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ Full | ❌ |
| **View Patient Test History & Trends**| ❌ No PHI | ❌ (Only Own Lab)| ❌ (Only Own Lab)| ❌ (Only Own Lab)| ❌ (Only Own Lab)| ❌ | ✅ (With Consent)| ✅ (Own Records)| ❌ | ❌ |
| **Decrypt Clinical Diagnostic PDF** | ❌ (Ciphertext Only)| ❌ (Ciphertext Only)| ❌ (Ciphertext Only)| ✅ (Pre-Sign Draft)| ❌ (Pre-Sign Draft)| ❌ | ✅ (With Consent Key)| ✅ (Client Web Crypto)| ❌ | ❌ (Ephemeral Watermark)|
| **Grant / Revoke Doctor Access** | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ Full Control | ❌ | ❌ |
| **Generate One-Time Print Token** | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ (Own Report)| ❌ | ❌ |
| **Redeem Print Token (Watermarked)** | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ✅ (Single-Use Token)|
| **Access Platform-Wide Audit Logs** | ✅ System Audit| ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |
| **Access Laboratory Audit Logs** | ❌ | ✅ Lab Audit | ✅ Lab Audit | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ | ❌ |

---

## 3. Strict Boundary Rules

1. **Platform Super Admin Zero-Knowledge Isolation:**
   - Platform Administrators possess `is_platform_admin = true`.
   - They manage global laboratory status, billing accounts, and system-level security events.
   - They **CANNOT** query patient diagnostic results or decrypt stored patient reports. RLS policies block cross-tenant queries unless explicit platform-level metrics (aggregated counts, non-PHI metadata) are accessed.

2. **Tenant-to-Tenant Strict Isolation:**
   - A Laboratory Administrator or Pathologist from **Lab A** attempting to query `SELECT * FROM test_orders WHERE laboratory_id = '<Lab B ID>'` is blocked at the PostgreSQL engine level with zero rows returned, even under direct SQL injection attempts.

3. **Treating Doctor Authorization:**
   - Doctors are independent clinicians who hold professional licenses verified against the National Medical Commission (NMC).
   - A doctor cannot browse global patient records.
   - Doctor access requires:
     1. Providing the patient's verified Permanent Health ID (`MC-P-XXXXX`).
     2. An active Consent Grant record in `consent_grants` table approved via patient OTP or direct patient portal approval.
     3. An active validity window (e.g. 4 to 72 hours).

4. **Printing Partner Ephemeral Authorization:**
   - Printing partners log into a restricted partner portal.
   - They have **NO search capability**. They cannot search by patient name, phone number, or date.
   - They can only submit an active 6-digit one-time token provided by the patient.
   - Upon submission, the document is streamed directly to a restricted browser print dialog with an indelible verification watermark ("PRINTED AT: [PARTNER NAME] ON [TIMESTAMP]").
   - The token expires immediately upon completion.
