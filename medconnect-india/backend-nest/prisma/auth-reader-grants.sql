-- Apply as schema owner to a dedicated, existing NOSUPERUSER NOBYPASSRLS login.
GRANT USAGE ON SCHEMA public TO aarogen_auth_reader;
GRANT SELECT (id, email, full_name, phone_number, account_type, is_active, is_platform_admin,
              is_doctor, is_doctor_verified, is_phone_verified, global_patient_id, created_at)
    ON public.users TO aarogen_auth_reader;
GRANT SELECT (id, user_id, expires_at, is_revoked) ON public.user_sessions TO aarogen_auth_reader;
GRANT SELECT (id, user_id, laboratory_id, role, is_active) ON public.laboratory_memberships TO aarogen_auth_reader;
GRANT SELECT (id, name, code, is_active) ON public.laboratories TO aarogen_auth_reader;
GRANT SELECT (id, patient_public_key) ON public.global_patients TO aarogen_auth_reader;
GRANT SELECT (user_id, status, revoked_at, key_version, public_key_b64)
    ON public.doctor_encryption_keys TO aarogen_auth_reader;
