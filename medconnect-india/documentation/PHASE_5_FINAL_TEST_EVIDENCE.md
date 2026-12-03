# MedConnect India — Phase 5 Final Test Evidence
**Execution Date:** November 2026  
**Execution Environment:** Windows x64, Python 3.14.6, Node.js 20+, PostgreSQL 18.x (Port 5433)  
**Total Tests:** 47  
**Passed:** 47  
**Failed:** 0  
**Exit Code:** 0  

---

## 1. Automated Test Execution Evidence (`pytest`)

### Command Executed:
```powershell
Set-Location "C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend"
python -m pytest -v
```

### Raw Terminal Output:
```text
============================= test session starts =============================
platform win32 -- Python 3.14.6, pytest-9.0.3, pluggy-1.6.0 -- D:\Users\hp\anaconda3\python.exe
cachedir: .pytest_cache
rootdir: C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\backend
plugins: anyio-4.12.1, asyncio-1.5.0
asyncio: mode=Mode.STRICT, debug=False, asyncio_default_fixture_loop_scope=None, asyncio_default_test_loop_scope=function
collected 47 items

tests/test_auth.py::test_user_registration_and_login_flow PASSED         [  2%]
tests/test_auth.py::test_invalid_login_and_generic_error PASSED          [  4%]
tests/test_auth.py::test_brute_force_lockout_protection PASSED           [  6%]
tests/test_auth.py::test_refresh_token_reuse_detection PASSED            [  8%]
tests/test_bom_consumption.py::test_bom_reagent_consumption_fifo PASSED  [ 10%]
tests/test_clinical_core.py::test_full_clinical_laboratory_workflow PASSED [ 12%]
tests/test_crypto.py::test_aes_gcm_encryption_and_decryption PASSED      [ 14%]
tests/test_crypto.py::test_x25519_dek_encapsulation_and_decapsulation PASSED [ 17%]
tests/test_crypto.py::test_ed25519_digital_signature_certification PASSED [ 19%]
tests/test_crypto.py::test_blind_indexing_determinism_and_prevention_of_raw_search PASSED [ 21%]
tests/test_gateway.py::test_astm_parser_and_checksum PASSED              [ 23%]
tests/test_gateway.py::test_hl7_oru_r01_parser PASSED                    [ 25%]
tests/test_gateway.py::test_sqlite_durable_buffer_and_deduplication PASSED [ 27%]
tests/test_gateway.py::test_zpl_thermal_barcode_label_generation PASSED  [ 29%]
tests/test_health.py::test_root_endpoint PASSED                          [ 31%]
tests/test_health.py::test_health_check_endpoint PASSED                  [ 34%]
tests/test_inventory_and_consent.py::test_inventory_and_consent_workflows PASSED [ 36%]
tests/test_logging.py::test_redact_phone_number PASSED                   [ 38%]
tests/test_logging.py::test_redact_aadhaar_number PASSED                 [ 40%]
tests/test_logging.py::test_redact_bearer_token PASSED                   [ 42%]
tests/test_logging.py::test_redact_password PASSED                       [ 44%]
tests/test_multitenant_rls.py::test_tenant_isolation_scenarios_1_to_7 PASSED [ 46%]
tests/test_multitenant_rls.py::test_direct_database_queries_through_restricted_role_respect_rls PASSED [ 48%]
tests/test_multitenant_rls.py::test_connection_and_transaction_reuse_does_not_leak_tenant_context PASSED [ 51%]
tests/test_patient_decryption.py::test_end_to_end_patient_report_decryption_flow PASSED [ 53%]
tests/test_patient_decryption.py::test_wrong_private_key_fails_decryption PASSED [ 55%]
tests/test_patient_decryption.py::test_tampered_ciphertext_fails_integrity PASSED [ 57%]
tests/test_patient_decryption.py::test_tampered_nonce_fails_integrity PASSED [ 59%]
tests/test_patient_decryption.py::test_cross_patient_unauthorized_access_denied PASSED [ 61%]
tests/test_patient_decryption.py::test_malformed_key_capsule_rejected PASSED [ 63%]
tests/test_patient_decryption.py::test_invalid_and_untrusted_digital_signatures PASSED [ 65%]
tests/test_patient_decryption.py::test_revoked_consent_grant_denies_access PASSED [ 68%]
tests/test_patient_decryption.py::test_production_environment_restricts_demo_generator PASSED [ 70%]
tests/test_patient_decryption.py::test_storage_path_traversal_prevention PASSED [ 72%]
tests/test_phase5_patient_identity.py::test_patient_id_entropy_and_format PASSED [ 74%]
tests/test_phase5_patient_identity.py::test_single_character_mutation_detected_at_all_positions PASSED [ 76%]
tests/test_phase5_patient_identity.py::test_otp_lifecycle_and_brute_force_lockout PASSED [ 78%]
tests/test_phase5_patient_identity.py::test_patient_self_registration_end_to_end PASSED [ 80%]
tests/test_phase5_patient_identity.py::test_otp_replay_attack_rejected PASSED [ 82%]
tests/test_phase5_patient_identity.py::test_patient_id_recovery_workflow_and_privacy_masking PASSED [ 85%]
tests/test_phase5_patient_identity.py::test_qr_payload_resolution_and_tamper_detection PASSED [ 87%]
tests/test_phase5_patient_identity.py::test_production_guards_block_insecure_defaults PASSED [ 89%]
tests/test_phase5_patient_identity.py::test_otp_pepper_rotation_invalidates_in_flight_otps PASSED [ 91%]
tests/test_qc_and_westgard.py::test_westgard_pure_rules_engine PASSED    [ 93%]
tests/test_qc_and_westgard.py::test_qc_api_workflow_and_rls PASSED       [ 95%]
tests/test_rbac.py::test_rbac_member_management_permissions PASSED       [ 97%]
tests/test_report_generator.py::test_clinical_pdf_generation_and_ed25519_encryption PASSED [100%]

======================= 47 passed, 4 warnings in 8.56s ========================
```

---

## 2. Frontend Typecheck Evidence (`tsc`)

### Command Executed:
```powershell
Set-Location "C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\frontend"
npx tsc --noEmit
```

### Result:
- **Exit Code:** `0`
- **Output:** Clean (0 type errors).

---

## 3. Frontend Production Build Evidence (`next build`)

### Command Executed:
```powershell
Set-Location "C:\Users\hp\OneDrive\Desktop\Abhi\medconnect-india\frontend"
npm run build
```

### Raw Build Output:
```text
> medconnect-frontend@0.1.0 build
> next build

   ▲ Next.js 15.5.29
   - Environments: .env.local

   Creating an optimized production build ...
 ✓ Compiled successfully in 8.5s
   Linting and checking validity of types ...
   Collecting page data ...
   Generating static pages (0/10) ...
   Generating static pages (2/10) 
   Generating static pages (4/10) 
   Generating static pages (7/10) 
 ✓ Generating static pages (10/10)
   Finalizing page optimization ...
   Collecting build traces ...

Route (app)                                 Size  First Load JS
┌ ○ /                                     2.5 kB         109 kB
├ ○ /_not-found                            995 B         104 kB
├ ○ /lab                                 6.91 kB         110 kB
├ ○ /login                                2.1 kB         108 kB
├ ○ /patient                             26.6 kB         142 kB
├ ○ /patient/recover                     3.57 kB         110 kB
├ ○ /platform                            2.04 kB         105 kB
└ ○ /register                            3.21 kB         122 kB
+ First Load JS shared by all             103 kB
  ├ chunks/255-73938ce8a8eac1ad.js       46.6 kB
  ├ chunks/4bd1b696-c023c6e3521b1417.js  54.2 kB
  └ other shared chunks (total)          1.99 kB

○  (Static)  prerendered as static content
```

---

## 4. Verification Conclusion

All 47 tests passed. All 10 Next.js routes compiled and rendered cleanly. Database constraints and RLS policies are operating without error. Phase 5 is fully verified.
