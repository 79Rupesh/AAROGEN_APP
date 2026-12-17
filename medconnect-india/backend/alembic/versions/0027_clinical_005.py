"""TEST ONLY append-only correction ledger, protected publication and inbox."""
from alembic import op

revision = "0027_clinical_005"
down_revision = "0026_clinical_004"
branch_labels = depends_on = None


def upgrade():
    op.execute("""
    CREATE UNIQUE INDEX c005_version ON diagnostic_reports(tenant_id,order_id,version);
    CREATE UNIQUE INDEX c005_ref ON diagnostic_reports(tenant_id,order_id,id,version);

    CREATE FUNCTION booking_sandbox.correction_role(l uuid,s uuid,o uuid)
    RETURNS text LANGUAGE sql VOLATILE SECURITY INVOKER SET search_path=pg_catalog AS $$
      SELECT CASE WHEN l::text=current_setting('app.current_tenant_id',true)
        AND booking_sandbox.eligible(l,s) THEN
        CASE WHEN branch_sandbox.allowed(s,'SIGN',o) THEN 'REVIEW'
        WHEN branch_sandbox.allowed(s,'WORKLIST',NULL) AND EXISTS(
          SELECT FROM branch_sandbox.branch_work_handoffs h
          JOIN branch_sandbox.branch_record_origins g ON (g.laboratory_id,g.id)=(h.laboratory_id,h.record_origin_id)
          JOIN public.laboratory_memberships m ON (m.laboratory_id,m.user_id)=(l,h.assigned_user_id)
          WHERE h.laboratory_id=l AND h.receiving_branch_id=s AND h.assigned_user_id=booking_sandbox.qc_actor()
          AND m.is_active AND m.role='TECHNICIAN' AND h.status='ACCEPTED' AND h.purpose='PROCESS'
          AND h.expires_at>clock_timestamp() AND g.record_type='ORDER' AND g.record_id=o
          AND g.attribution_state='ASSIGNED') THEN 'AUTHOR' END END
    $$;
    REVOKE ALL ON FUNCTION booking_sandbox.correction_role(uuid,uuid,uuid) FROM PUBLIC;
    GRANT EXECUTE ON FUNCTION booking_sandbox.correction_role(uuid,uuid,uuid) TO medconnect_app_user;

    CREATE TABLE booking_sandbox.correction_log (
      request_id uuid NOT NULL, revision integer NOT NULL CHECK(revision>=1),
      lab uuid NOT NULL, site uuid NOT NULL, family uuid NOT NULL, source uuid NOT NULL,
      source_version integer NOT NULL CHECK(source_version>0), draft uuid NOT NULL,
      category text NOT NULL CHECK(category IN ('ADMINISTRATIVE','CLINICAL','WITHDRAWAL','IDENTITY_INCIDENT')),
      stage text NOT NULL CHECK(stage IN ('REQUESTED','CLARIFY','ACCEPTED','REJECTED','DRAFT','SUBMITTED',
        'APPROVED','PREPARED','RELEASED','WITHDRAWN')),
      author uuid NOT NULL REFERENCES users(id), actor uuid NOT NULL REFERENCES users(id),
      data jsonb NOT NULL CHECK(jsonb_typeof(data)='object'), at timestamptz NOT NULL DEFAULT clock_timestamp(),
      PRIMARY KEY(request_id,revision),
      FOREIGN KEY(lab,site) REFERENCES branch_sandbox.laboratory_branches(laboratory_id,id),
      FOREIGN KEY(lab,family,source,source_version) REFERENCES diagnostic_reports(tenant_id,order_id,id,version)
    );
    CREATE INDEX c005_queue ON booking_sandbox.correction_log(lab,site,family,at DESC);
    CREATE UNIQUE INDEX c005_draft ON booking_sandbox.correction_log(draft) WHERE revision=1;
    CREATE TABLE booking_sandbox.version_notice (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), lab uuid NOT NULL, site uuid NOT NULL,
      family uuid NOT NULL, source uuid NOT NULL, previous_version integer NOT NULL,
      successor uuid, next_version integer GENERATED ALWAYS AS (previous_version+1) STORED,
      kind text NOT NULL CHECK(kind IN ('CORRECTED','WITHDRAWN','ON_HOLD')),
      request_id uuid NOT NULL, revision integer NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(),
      FOREIGN KEY(request_id,revision) REFERENCES booking_sandbox.correction_log(request_id,revision),
      FOREIGN KEY(lab,family,source,previous_version) REFERENCES diagnostic_reports(tenant_id,order_id,id,version),
      FOREIGN KEY(lab,family,successor,next_version) REFERENCES diagnostic_reports(tenant_id,order_id,id,version),
      CHECK((successor IS NOT NULL)=(kind='CORRECTED')), UNIQUE(source,kind), UNIQUE(successor)
    );
    CREATE UNIQUE INDEX c005_terminal ON booking_sandbox.version_notice(source) WHERE kind<>'ON_HOLD';
    CREATE INDEX c005_history ON booking_sandbox.version_notice(lab,family,at DESC);
    CREATE TABLE booking_sandbox.correction_inbox (
      request_id uuid NOT NULL, revision integer NOT NULL, lab uuid NOT NULL, site uuid NOT NULL,
      family uuid NOT NULL, stage text NOT NULL, at timestamptz NOT NULL DEFAULT clock_timestamp(),
      PRIMARY KEY(request_id,revision),
      FOREIGN KEY(request_id,revision) REFERENCES booking_sandbox.correction_log(request_id,revision)
    );
    CREATE FUNCTION booking_sandbox.keep_issued() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      RAISE EXCEPTION 'Issued clinical evidence is append-only' USING ERRCODE='42501';
    END $$;
    CREATE TRIGGER c005_issued BEFORE UPDATE OR DELETE ON diagnostic_reports
      FOR EACH ROW WHEN (OLD.signer_user_id IS NOT NULL AND OLD.status IN ('FINAL','AMENDED'))
      EXECUTE FUNCTION booking_sandbox.keep_issued();
    CREATE TRIGGER c005_capsule BEFORE UPDATE OR DELETE ON report_key_capsules
      FOR EACH ROW WHEN (OLD.recipient_type='PATIENT') EXECUTE FUNCTION booking_sandbox.keep_issued();
    """)
    for table in ("correction_log", "version_notice", "correction_inbox"):
        op.execute(f"""
        ALTER TABLE booking_sandbox.{table} ENABLE ROW LEVEL SECURITY;
        ALTER TABLE booking_sandbox.{table} FORCE ROW LEVEL SECURITY;
        REVOKE ALL ON booking_sandbox.{table} FROM PUBLIC,medconnect_app_user;
        GRANT SELECT,INSERT ON booking_sandbox.{table} TO medconnect_app_user;
        CREATE POLICY migration_guard ON booking_sandbox.{table} FOR SELECT TO CURRENT_USER USING(true);
        CREATE TRIGGER protect BEFORE UPDATE OR DELETE ON booking_sandbox.{table}
          FOR EACH ROW EXECUTE FUNCTION booking_sandbox.keep_issued();
        """)
    op.execute("""
    CREATE POLICY staff_read ON booking_sandbox.correction_log FOR SELECT TO medconnect_app_user
      USING(booking_sandbox.correction_role(lab,site,family) IS NOT NULL);
    CREATE POLICY staff_append ON booking_sandbox.correction_log FOR INSERT TO medconnect_app_user
      WITH CHECK(actor=booking_sandbox.qc_actor() AND
      CASE WHEN stage IN ('REQUESTED','DRAFT','SUBMITTED') THEN
        actor=author AND booking_sandbox.correction_role(lab,site,family)='AUTHOR'
      ELSE actor<>author AND booking_sandbox.correction_role(lab,site,family)='REVIEW' END);
    CREATE POLICY publish ON booking_sandbox.version_notice FOR INSERT TO medconnect_app_user
      WITH CHECK(EXISTS(SELECT FROM booking_sandbox.correction_log c
        WHERE (c.request_id,c.revision,c.lab,c.site,c.family,c.source,c.actor)=
          (version_notice.request_id,version_notice.revision,version_notice.lab,version_notice.site,
           version_notice.family,version_notice.source,booking_sandbox.qc_actor())
        AND ((kind='ON_HOLD' AND c.category='IDENTITY_INCIDENT' AND c.stage='REQUESTED')
        OR (kind='CORRECTED' AND c.stage='RELEASED' AND successor=c.draft)
        OR (kind='WITHDRAWN' AND c.stage='WITHDRAWN'))));
    CREATE POLICY scoped_notice ON booking_sandbox.version_notice FOR SELECT TO medconnect_app_user
      USING(lab::text=current_setting('app.current_tenant_id',true) AND EXISTS(
        SELECT FROM public.diagnostic_reports r WHERE r.tenant_id=lab AND r.id=source AND r.order_id=family));
    CREATE POLICY staff_signal ON booking_sandbox.correction_inbox FOR INSERT TO medconnect_app_user
      WITH CHECK(EXISTS(SELECT FROM booking_sandbox.correction_log c
        WHERE (c.request_id,c.revision,c.lab,c.site,c.family,c.stage,c.actor)=
        (correction_inbox.request_id,correction_inbox.revision,correction_inbox.lab,
         correction_inbox.site,correction_inbox.family,correction_inbox.stage,booking_sandbox.qc_actor())));
    CREATE POLICY operational ON booking_sandbox.correction_inbox FOR SELECT TO medconnect_app_user
      USING(lab::text=current_setting('app.current_tenant_id',true) AND
        (branch_sandbox.allowed(site,'OWNER',NULL) OR branch_sandbox.allowed(site,'VOID',NULL)
          OR (branch_sandbox.allowed(site,'WORKLIST',NULL) AND booking_sandbox.eligible(lab,site)
          AND EXISTS(SELECT FROM branch_sandbox.branch_work_handoffs h
          JOIN branch_sandbox.branch_record_origins g ON (g.laboratory_id,g.id)=(h.laboratory_id,h.record_origin_id)
          JOIN branch_sandbox.pathologist_assignments p ON (p.id,p.laboratory_id,p.branch_id,p.user_id)
           =(h.professional_term_id,h.laboratory_id,h.receiving_branch_id,h.assigned_user_id)
          JOIN public.laboratory_memberships m ON (m.laboratory_id,m.user_id)=(p.laboratory_id,p.user_id)
          WHERE h.laboratory_id=correction_inbox.lab AND h.receiving_branch_id=correction_inbox.site
            AND h.assigned_user_id=booking_sandbox.qc_actor() AND m.is_active AND m.role='PATHOLOGIST'
            AND h.purpose='VERIFY' AND h.status='ACCEPTED' AND h.expires_at>clock_timestamp()
            AND p.revoked_at IS NULL AND p.starts_at<=now() AND (p.ends_at IS NULL OR p.ends_at>now())
            AND p.credential_valid_until>now() AND g.attribution_state='ASSIGNED'
            AND g.record_type='ORDER' AND g.record_id=correction_inbox.family))));
    """)


def downgrade():
    # Never downgrade a populated ledger, even on a synthetic environment.
    op.execute("""
    LOCK TABLE booking_sandbox.correction_log IN ACCESS EXCLUSIVE MODE;
    DO $$ BEGIN IF EXISTS(SELECT FROM booking_sandbox.correction_log)
       OR NOT EXISTS(SELECT FROM pg_class WHERE oid='booking_sandbox.correction_log'::regclass
                     AND relowner=current_user::regrole) THEN
        RAISE EXCEPTION 'Preserve the correction archive';
    END IF; END $$;
    DROP TABLE booking_sandbox.correction_inbox,booking_sandbox.version_notice,booking_sandbox.correction_log;
    DROP TRIGGER c005_capsule ON report_key_capsules;
    DROP TRIGGER c005_issued ON diagnostic_reports;
    DROP FUNCTION booking_sandbox.keep_issued();
    DROP FUNCTION booking_sandbox.correction_role(uuid,uuid,uuid);
    DROP INDEX c005_ref,c005_version;
    """)
