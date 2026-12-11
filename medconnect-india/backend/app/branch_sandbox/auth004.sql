-- Invoker rights throughout. This file is loaded only by the disposable sandbox initializer.
CREATE OR REPLACE FUNCTION branch_sandbox.allowed(site uuid, op text, resource uuid DEFAULT NULL)
RETURNS boolean LANGUAGE sql VOLATILE SET search_path=pg_catalog, branch_sandbox AS $$
WITH ctx AS (
    SELECT nullif(current_setting('app.current_tenant_id',true),'')::uuid AS lab,
           nullif(current_setting('app.actor_id',true),'')::uuid AS actor,
           nullif(current_setting('app.session_id',true),'')::uuid AS sid
), identity AS (
    SELECT c.* FROM ctx c JOIN public.users u ON u.id=c.actor AND u.is_active
    JOIN public.user_sessions s ON s.id=c.sid AND s.user_id=c.actor AND NOT s.is_revoked AND s.expires_at>clock_timestamp()
    JOIN public.laboratories l ON l.id=c.lab AND l.is_active
), member AS (
    SELECT i.*,m.role FROM identity i JOIN public.laboratory_memberships m
    ON m.laboratory_id=i.lab AND m.user_id=i.actor AND m.is_active
), branch_staff AS (
    SELECT b.id,b.approved_role FROM member m JOIN laboratory_branches s ON s.laboratory_id=m.lab
    AND s.id=site AND s.status='ACTIVE' JOIN branch_memberships b ON (b.branch_id,b.laboratory_id,b.user_id)=(site,m.lab,m.actor)
    WHERE b.approved_role=CASE WHEN m.role='LAB_ADMIN' THEN 'BRANCH_ADMIN' ELSE m.role END
        AND b.status='ACTIVE' AND b.revoked_at IS NULL AND b.starts_at<=clock_timestamp()
        AND (b.ends_at IS NULL OR b.ends_at>clock_timestamp())
), professional AS (
    SELECT p.id,p.user_id FROM member m JOIN laboratory_branches s ON s.laboratory_id=m.lab AND s.id=site AND s.status='ACTIVE'
    JOIN pathologist_assignments p ON (p.laboratory_id,p.branch_id,p.user_id)=(m.lab,site,m.actor)
    WHERE m.role='PATHOLOGIST' AND p.revoked_at IS NULL AND p.starts_at<=clock_timestamp()
      AND (p.ends_at IS NULL OR p.ends_at>clock_timestamp()) AND p.credential_valid_until>clock_timestamp()
)
SELECT CASE
 WHEN site IS NOT NULL AND NOT EXISTS(SELECT FROM laboratory_branches b JOIN identity i ON b.laboratory_id=i.lab
     WHERE b.id=site) THEN false
 WHEN op='OWNER' THEN EXISTS(SELECT FROM owner_tenures t JOIN identity i ON (t.laboratory_id,t.user_id)=(i.lab,i.actor)
     WHERE t.is_verified AND t.is_active AND NOT t.disputed AND t.valid_from<=clock_timestamp()
     AND (t.valid_to IS NULL OR t.valid_to>clock_timestamp()))
 WHEN op='WORKLIST' THEN EXISTS(SELECT FROM branch_staff) OR EXISTS(SELECT FROM professional)
 WHEN op='VOID' THEN EXISTS(SELECT FROM branch_staff WHERE approved_role='BRANCH_ADMIN')
 WHEN op='PAY' THEN EXISTS(SELECT FROM branch_staff WHERE approved_role='RECEPTIONIST')
 WHEN op IN ('WORK_DISPATCH','ROSTER_ROUTINE','BRANCH_PROFILE') THEN EXISTS(SELECT FROM branch_staff b JOIN branch_admin_mandates m
     ON m.branch_membership_id=b.id JOIN owner_tenures t ON (t.laboratory_id,t.id)=(m.laboratory_id,m.owner_tenure_id)
     WHERE b.approved_role='BRANCH_ADMIN' AND m.capability=op AND m.revoked_at IS NULL
       AND m.starts_at<=clock_timestamp() AND (m.ends_at IS NULL OR m.ends_at>clock_timestamp())
       AND t.is_active AND t.is_verified AND NOT t.disputed AND t.valid_from<=clock_timestamp()
       AND (t.valid_to IS NULL OR t.valid_to>clock_timestamp()))
 WHEN op='SIGN' THEN EXISTS(SELECT FROM professional p JOIN identity i ON i.actor=p.user_id
     JOIN authorization_evidence e ON (e.laboratory_id,e.user_id,e.reference_id,e.session_id)=(i.lab,i.actor,site,i.sid)
       AND e.kind='WORKSTATION' AND e.expires_at>clock_timestamp()
     JOIN pathologist_signing_keys k ON (k.laboratory_id,k.user_id)=(i.lab,i.actor) AND k.is_active AND k.revoked_at IS NULL
     JOIN public.pathologist_signing_keys enrolled ON (enrolled.laboratory_id,enrolled.user_id,enrolled.public_key_hex)=(i.lab,i.actor,k.public_key_hex)
       AND enrolled.status='ACTIVE' AND enrolled.revoked_at IS NULL
     JOIN branch_work_handoffs h ON (h.laboratory_id,h.receiving_branch_id,h.assigned_user_id)=(i.lab,site,i.actor)
       AND h.status='ACCEPTED' AND h.purpose='VERIFY' AND h.professional_term_id=p.id AND h.expires_at>clock_timestamp()
     JOIN branch_record_origins o ON (o.laboratory_id,o.id)=(i.lab,h.record_origin_id)
       AND o.record_id=resource AND o.record_type='ORDER' AND o.attribution_state='ASSIGNED')
 ELSE false END
$$;

REVOKE ALL ON FUNCTION branch_sandbox.allowed (uuid, text, uuid)
FROM PUBLIC;

GRANT EXECUTE ON FUNCTION branch_sandbox.allowed (uuid, text, uuid) TO medconnect_app_user,
aarogen_auth_reader;

GRANT
SELECT (
        laboratory_id, user_id, public_key_hex, status, revoked_at
    ) ON public.pathologist_signing_keys TO aarogen_auth_reader;

GRANT
SELECT
    ON branch_sandbox.laboratory_branches,
    branch_sandbox.branch_memberships,
    branch_sandbox.owner_tenures,
    branch_sandbox.branch_admin_mandates,
    branch_sandbox.pathologist_assignments,
    branch_sandbox.authorization_evidence,
    branch_sandbox.branch_work_handoffs,
    branch_sandbox.branch_record_origins,
    branch_sandbox.pathologist_signing_keys TO aarogen_auth_reader;

-- Publish once per laboratory. Only the separate fixture custodian can release a snapshot.
-- Unknown patient identities prevent exact disclosure, even for a branch with many invoices.
CREATE OR REPLACE PROCEDURE branch_sandbox.publish_counts(lab uuid)
LANGUAGE sql SET search_path=pg_catalog,branch_sandbox AS $$
 INSERT INTO published_summaries(laboratory_id,counts)
 SELECT lab,coalesce(jsonb_object_agg(id::text,published),'{}'::jsonb) FROM (
    SELECT b.id,CASE WHEN count(DISTINCT i.patient_ref)>=5 AND count(i.id)=count(i.patient_ref)
      THEN to_jsonb(count(i.id)) ELSE to_jsonb('<5 (suppressed)'::text) END AS published
    FROM laboratory_branches b LEFT JOIN branch_invoices i ON (b.laboratory_id,b.id)=(i.laboratory_id,i.branch_id)
    WHERE b.laboratory_id=lab GROUP BY b.id) published_cells
$$;

REVOKE ALL ON PROCEDURE branch_sandbox.publish_counts (uuid)
FROM PUBLIC;