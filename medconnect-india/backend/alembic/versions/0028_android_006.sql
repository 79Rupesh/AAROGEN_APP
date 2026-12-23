-- ANDROID-006. Only the isolated booking session enables producers.
CREATE SCHEMA mobile_notice;

REVOKE ALL ON SCHEMA mobile_notice FROM PUBLIC;

GRANT USAGE ON SCHEMA mobile_notice TO medconnect_app_user;

CREATE TABLE mobile_notice.preference (
    owner uuid PRIMARY KEY REFERENCES public.users (id),
    push boolean NOT NULL DEFAULT false,
    sms boolean NOT NULL DEFAULT false,
    email boolean NOT NULL DEFAULT false,
    booking boolean NOT NULL DEFAULT true,
    appointments boolean NOT NULL DEFAULT true,
    operations boolean NOT NULL DEFAULT true,
    reminders boolean NOT NULL DEFAULT true,
    language text NOT NULL DEFAULT 'en' CHECK (language IN ('en', 'hi')),
    updated_at timestamptz NOT NULL DEFAULT now ()
);

CREATE TABLE mobile_notice.device (
    installation uuid PRIMARY KEY,
    owner uuid NOT NULL REFERENCES public.users (id),
    sid uuid NOT NULL REFERENCES public.user_sessions (id) ON DELETE CASCADE,
    digest text UNIQUE NOT NULL,
    sealed jsonb NOT NULL,
    updated_at timestamptz NOT NULL DEFAULT now ()
);

CREATE INDEX mobile_device_active ON mobile_notice.device (owner, sid);

CREATE TABLE mobile_notice.inbox (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid (),
    event_key text NOT NULL,
    owner uuid NOT NULL REFERENCES public.users (id),
    workspace text NOT NULL,
    lab uuid REFERENCES public.laboratories (id),
    site uuid,
    patient uuid REFERENCES public.global_patients (id),
    permission uuid REFERENCES public.consent_grants (id),
    resource uuid NOT NULL,
    kind text NOT NULL,
    category text NOT NULL,
    route text NOT NULL CHECK (
        route IN (
            'bookings',
            'appointments',
            'reports',
            'consents',
            'prescriptions',
            'work'
        )
    ),
    created_at timestamptz NOT NULL DEFAULT clock_timestamp (),
    due timestamptz NOT NULL DEFAULT clock_timestamp (),
    expires timestamptz,
    closed boolean NOT NULL DEFAULT false,
    read_at timestamptz,
    UNIQUE (owner, workspace, event_key),
    FOREIGN KEY (lab, site) REFERENCES branch_sandbox.laboratory_branches (laboratory_id, id)
);

CREATE INDEX inbox_scope ON mobile_notice.inbox (
    owner,
    workspace,
    lab,
    site,
    due DESC,
    id
);

CREATE INDEX inbox_schedule ON mobile_notice.inbox (resource, kind)
WHERE
    NOT closed;

CREATE TABLE mobile_notice.outbox (
    id uuid PRIMARY KEY DEFAULT gen_random_uuid (),
    notice uuid NOT NULL REFERENCES mobile_notice.inbox (id),
    channel text NOT NULL CHECK (
        channel IN ('push', 'sms', 'email')
    ),
    device uuid,
    state text NOT NULL DEFAULT 'QUEUED' CHECK (
        state IN (
            'QUEUED',
            'PROCESSING',
            'PROVIDER_ACCEPTED',
            'DELIVERED',
            'FAILED',
            'EXPIRED',
            'DEAD_LETTER'
        )
    ),
    runs integer NOT NULL DEFAULT 0,
    available timestamptz NOT NULL,
    deadline timestamptz NOT NULL,
    lease uuid,
    provider_id text UNIQUE,
    UNIQUE NULLS NOT DISTINCT (notice, channel, device)
);

CREATE INDEX mobile_due ON mobile_notice.outbox (available, id)
WHERE
    state IN (
        'QUEUED',
        'FAILED',
        'PROCESSING'
    );

CREATE TABLE mobile_notice.attempt (
    job uuid REFERENCES mobile_notice.outbox (id),
    run integer NOT NULL,
    lease uuid UNIQUE NOT NULL,
    began timestamptz NOT NULL DEFAULT clock_timestamp (),
    finished timestamptz,
    outcome text,
    PRIMARY KEY (job, run)
);

DO $$ DECLARE t text; BEGIN
 FOREACH t IN ARRAY ARRAY['preference','device','inbox','outbox','attempt'] LOOP
  EXECUTE format('ALTER TABLE mobile_notice.%I ENABLE ROW LEVEL SECURITY',t);
  EXECUTE format('ALTER TABLE mobile_notice.%I FORCE ROW LEVEL SECURITY',t);
  EXECUTE format('REVOKE ALL ON mobile_notice.%I FROM PUBLIC,medconnect_app_user',t);
  EXECUTE format('CREATE POLICY internal ON mobile_notice.%I TO CURRENT_USER USING(true) WITH CHECK(true)',t);
 END LOOP;
END $$;

CREATE FUNCTION mobile_notice.actor() RETURNS uuid LANGUAGE sql STABLE SET search_path=pg_catalog AS $$
 SELECT u.id FROM public.users u JOIN public.user_sessions s ON u.id=s.user_id
 WHERE u.is_active AND NOT s.is_revoked AND s.expires_at>now()
 AND s.id=nullif(current_setting('app.session_id',true),'')::uuid
 AND u.id=nullif(current_setting('app.actor_id',true),'')::uuid
$$;

CREATE POLICY personal ON mobile_notice.preference TO medconnect_app_user USING (
    owner = mobile_notice.actor ()
)
WITH
    CHECK (
        owner = mobile_notice.actor ()
    );

GRANT
SELECT, INSERT,
UPDATE ON mobile_notice.preference TO medconnect_app_user;

CREATE POLICY owned_device ON mobile_notice.device TO medconnect_app_user
 USING(owner=mobile_notice.actor() AND sid=nullif(current_setting('app.session_id',true),'')::uuid)
 WITH CHECK(owner=mobile_notice.actor() AND sid=nullif(current_setting('app.session_id',true),'')::uuid);

GRANT INSERT,
DELETE,
UPDATE,
SELECT ON mobile_notice.device TO medconnect_app_user;

CREATE FUNCTION mobile_notice.logout() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 DELETE FROM mobile_notice.device WHERE sid=NEW.id;
 RETURN NEW;
END $$;

CREATE TRIGGER mobile_logout AFTER UPDATE OF is_revoked ON public.user_sessions
 FOR EACH ROW WHEN (NEW.is_revoked) EXECUTE FUNCTION mobile_notice.logout();

CREATE FUNCTION mobile_notice.staff_check(who uuid, w text,l uuid,b uuid,ref uuid) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 PERFORM set_config('app.current_tenant_id',l::text,true);
 IF NOT EXISTS(SELECT FROM public.laboratory_memberships m JOIN public.laboratories x ON x.id=m.laboratory_id
   WHERE x.id=l AND x.is_active AND m.user_id=who AND m.is_active AND
   m.role::text=CASE WHEN w IN ('OWNER','BRANCH_ADMIN') THEN 'LAB_ADMIN' ELSE w END) THEN RETURN false; END IF;
 IF w='OWNER' THEN
  RETURN EXISTS(SELECT FROM branch_sandbox.owner_tenures o WHERE o.laboratory_id=l AND o.user_id=who
    AND o.is_verified AND o.is_active AND NOT o.disputed AND o.valid_from<=clock_timestamp()
    AND (o.valid_to IS NULL OR o.valid_to>clock_timestamp()));
 END IF;
 IF NOT EXISTS(SELECT FROM branch_sandbox.laboratory_branches s WHERE s.id=b AND s.laboratory_id=l
               AND s.status='ACTIVE' AND s.site_verified) THEN RETURN false; END IF;
 IF w<>'PATHOLOGIST' AND NOT EXISTS(SELECT FROM branch_sandbox.branch_memberships m WHERE m.laboratory_id=l
   AND m.branch_id=b AND m.user_id=who AND m.approved_role=w AND m.status='ACTIVE' AND m.revoked_at IS NULL
   AND m.starts_at<=clock_timestamp() AND (m.ends_at IS NULL OR m.ends_at>clock_timestamp())) THEN RETURN false; END IF;
 IF w='PHLEBOTOMIST' THEN
   RETURN EXISTS(SELECT FROM booking_sandbox.home_visit v WHERE v.lab=l AND v.site=b AND v.worker=who AND v.booking=ref);
 END IF;
 IF w IN ('TECHNICIAN','PATHOLOGIST') THEN
  RETURN EXISTS(SELECT FROM branch_sandbox.branch_work_handoffs h
   JOIN branch_sandbox.branch_record_origins g ON g.laboratory_id=h.laboratory_id AND g.id=h.record_origin_id
   WHERE h.laboratory_id=l AND h.receiving_branch_id=b AND h.assigned_user_id=who
   AND g.record_type='ORDER' AND g.record_id=ref AND g.attribution_state='ASSIGNED'
   AND h.status='ACCEPTED' AND h.expires_at>clock_timestamp()
   AND ((w='TECHNICIAN' AND h.purpose='PROCESS') OR (w='PATHOLOGIST' AND h.purpose='VERIFY'
     AND EXISTS(SELECT FROM branch_sandbox.pathologist_assignments p WHERE p.id=h.professional_term_id
      AND p.branch_id=b AND p.laboratory_id=l AND p.user_id=who AND p.revoked_at IS NULL
      AND p.starts_at<=clock_timestamp() AND (p.ends_at IS NULL OR p.ends_at>clock_timestamp())
      AND p.credential_valid_until>clock_timestamp()))));
 END IF;
 RETURN w IN ('BRANCH_ADMIN','RECEPTIONIST');
END $$;

CREATE FUNCTION mobile_notice.assigned(who uuid,w text,l uuid,b uuid,ref uuid) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE prior text:=current_setting('app.current_tenant_id',true); ok boolean;
BEGIN
 ok:=mobile_notice.staff_check(who,w,l,b,ref);
 PERFORM set_config('app.current_tenant_id',coalesce(prior,''),true);
 RETURN ok;
END $$;

CREATE FUNCTION mobile_notice.check_owner(n mobile_notice.inbox) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 IF n.closed OR n.due>clock_timestamp() OR n.expires<=clock_timestamp() THEN RETURN false; END IF;
 IF NOT EXISTS(SELECT FROM public.users u WHERE u.id=n.owner AND u.is_active) THEN RETURN false; END IF;
 IF n.lab IS NOT NULL THEN
  PERFORM set_config('app.current_tenant_id',n.lab::text,true);
  IF NOT EXISTS(SELECT FROM public.laboratories WHERE id=n.lab AND is_active) THEN RETURN false; END IF;
 END IF;
 IF n.workspace='PATIENT' THEN
  RETURN EXISTS(SELECT FROM public.users u WHERE u.id=n.owner AND u.global_patient_id=n.patient);
 ELSIF n.workspace='DOCTOR' THEN
  IF NOT EXISTS(SELECT FROM public.users u WHERE u.id=n.owner AND u.is_doctor AND u.is_doctor_verified) THEN RETURN false; END IF;
  IF n.route='reports' THEN
   RETURN EXISTS(SELECT FROM public.consent_grants c WHERE c.id=n.permission AND c.status='ACTIVE'
     AND c.disclosing_tenant_id=n.lab AND c.global_patient_id=n.patient AND c.requesting_doctor_user_id=n.owner
     AND c.expires_at>clock_timestamp() AND c.revoked_at IS NULL AND (c.scope='FULL_HISTORY' OR c.order_id=n.resource));
  END IF;
  RETURN true;
 END IF;
 RETURN mobile_notice.assigned(n.owner,n.workspace,n.lab,n.site,n.resource);
END $$;

CREATE FUNCTION mobile_notice.eligible(n mobile_notice.inbox) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE prior text:=current_setting('app.current_tenant_id',true); ok boolean;
BEGIN
 ok:=mobile_notice.check_owner(n);
 PERFORM set_config('app.current_tenant_id',coalesce(prior,''),true);
 RETURN ok;
END $$;

CREATE FUNCTION mobile_notice.can_read(ref uuid) RETURNS boolean
 LANGUAGE sql SECURITY DEFINER SET search_path=pg_catalog AS $$
 SELECT EXISTS(SELECT FROM mobile_notice.inbox n WHERE n.id=ref AND n.owner=mobile_notice.actor()
   AND n.workspace=current_setting('app.mobile_workspace',true)
   AND (n.workspace IN ('PATIENT','DOCTOR') OR (n.lab=nullif(current_setting('app.current_tenant_id',true),'')::uuid
   AND (n.workspace='OWNER' OR n.site=nullif(current_setting('app.mobile_site',true),'')::uuid)))
   AND mobile_notice.eligible(n))
$$;

CREATE POLICY own_notices ON mobile_notice.inbox TO medconnect_app_user USING (
    owner = mobile_notice.actor ()
    AND mobile_notice.can_read (id)
)
WITH
    CHECK (
        owner = mobile_notice.actor ()
    );

GRANT
SELECT (
        id, owner, workspace, site, lab, kind, category, route, created_at, due, read_at, resource
    ),
UPDATE (read_at) ON mobile_notice.inbox TO medconnect_app_user;

CREATE POLICY mobile_visits ON booking_sandbox.home_visit FOR SELECT TO CURRENT_USER
 USING(lab=nullif(current_setting('app.current_tenant_id',true),'')::uuid);

-- Only actual, scoped recipients get an inbox row. Optional channel jobs require prior opt-in.
CREATE FUNCTION mobile_notice.emit(k text, typ text, cat text, dest text, ref uuid, l uuid, b uuid,
 p uuid, w text, target uuid DEFAULT NULL, consent uuid DEFAULT NULL, scheduled timestamptz DEFAULT NULL)
 RETURNS void LANGUAGE plpgsql SET search_path=pg_catalog AS $$
DECLARE u uuid; n mobile_notice.inbox; pref mobile_notice.preference; send_at timestamptz; expiry timestamptz;
BEGIN
 send_at:=clock_timestamp();
 IF scheduled IS NOT NULL THEN
   IF scheduled<=send_at THEN RETURN; END IF;
   send_at:=greatest(send_at,scheduled-make_interval(mins=>current_setting('app.reminder_minutes')::integer));
 END IF;
 expiry:=coalesce(scheduled,send_at+interval '1 day');
 FOR u IN SELECT a.id FROM public.users a WHERE a.is_active AND (
    (w='PATIENT' AND a.global_patient_id=p AND (target IS NULL OR a.id=target)) OR
    (w='DOCTOR' AND a.id=target AND a.is_doctor AND a.is_doctor_verified) OR
    (w NOT IN ('PATIENT','DOCTOR') AND (target IS NULL OR a.id=target) AND
      EXISTS(SELECT FROM public.laboratory_memberships m WHERE m.user_id=a.id AND m.laboratory_id=l AND m.is_active)
      AND mobile_notice.assigned(a.id,w,l,b,ref))) LOOP
    INSERT INTO mobile_notice.inbox(event_key,kind,category,route,resource,lab,site,patient,workspace,owner,permission,due,expires)
    VALUES(k||'/'||typ,typ,cat,dest,ref,l,b,p,w,u,consent,send_at,scheduled)
    ON CONFLICT DO NOTHING RETURNING * INTO n;
    IF n.id IS NULL THEN CONTINUE; END IF;
    SELECT * INTO pref FROM mobile_notice.preference WHERE owner=u;
    IF pref.push THEN
      INSERT INTO mobile_notice.outbox(notice,channel,device,available,deadline)
      SELECT n.id,'push',d.installation,send_at,expiry FROM mobile_notice.device d WHERE d.owner=u;
    END IF;
    IF pref.sms THEN INSERT INTO mobile_notice.outbox(notice,channel,available,deadline) VALUES(n.id,'sms',send_at,expiry); END IF;
    IF pref.email THEN INSERT INTO mobile_notice.outbox(notice,channel,available,deadline) VALUES(n.id,'email',send_at,expiry); END IF;
 END LOOP;
END $$;

CREATE FUNCTION mobile_notice.capture() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
 SET search_path=pg_catalog AS $$
DECLARE k text; typ text; p uuid; l uuid; b uuid; o uuid; r record; start_at timestamptz; w text;
BEGIN
 IF current_setting('app.android006',true) IS DISTINCT FROM 'on' THEN RETURN NEW; END IF;
 IF TG_TABLE_NAME='events' THEN
   k:=NEW.id::text;
   SELECT * INTO STRICT r FROM booking_sandbox.bookings WHERE id=NEW.booking;
   l:=r.lab; b:=r.site; p:=r.patient; o:=r.id; typ:=NEW.kind;
   IF typ IN ('BOOKING_RESCHEDULED','BOOKING_CANCELLED','BOOKING_CHECKED_IN','BOOKING_NO_SHOW') THEN
     UPDATE mobile_notice.inbox SET closed=true WHERE resource=o AND kind IN ('BOOKING_REMINDER','CHECK_IN_PENDING');
   END IF;
   IF typ IN ('BOOKING_CONFIRMED','BOOKING_RESCHEDULED','BOOKING_CANCELLED','SAMPLE_COLLECTED','BOOKING_CHECKED_IN','HOME_COLLECTION_FAILED') THEN
     PERFORM mobile_notice.emit(k,typ,'booking','bookings',o,l,b,p,'PATIENT');
   END IF;
   IF typ IN ('BOOKING_CONFIRMED','BOOKING_RESCHEDULED') THEN
     PERFORM mobile_notice.emit(k,'BOOKING_REMINDER','reminders','bookings',o,l,b,p,'PATIENT',scheduled=>r.starts);
     IF r.method='HOME' THEN
       PERFORM mobile_notice.emit(k,'HOME_SCHEDULED','booking','bookings',o,l,b,p,'PATIENT');
       PERFORM mobile_notice.emit(k,'VISIT_SCHEDULE','operations','work',o,l,b,NULL,'PHLEBOTOMIST');
     ELSE
       PERFORM mobile_notice.emit(k,'CHECK_IN_PENDING','operations','work',o,l,b,NULL,'RECEPTIONIST');
     END IF;
   END IF;
   IF typ IN ('BOOKING_CONFIRMED','BOOKING_RESCHEDULED','BOOKING_CANCELLED','BOOKING_NO_SHOW','HOME_COLLECTION_FAILED','BOOKING_CHECKED_IN') THEN
     PERFORM mobile_notice.emit(k,typ,'operations','work',o,l,b,NULL,'BRANCH_ADMIN');
     PERFORM mobile_notice.emit(k,CASE WHEN typ='BOOKING_CHECKED_IN' THEN 'BILLING_TASK' ELSE typ END,'operations','work',o,l,b,NULL,'RECEPTIONIST');
   END IF;
   IF typ IN ('HOME_COLLECTION_FAILED','BOOKING_NO_SHOW') THEN
     PERFORM mobile_notice.emit(k,'BRANCH_EXCEPTION','operations','work',o,l,b,NULL,'OWNER');
   END IF;
 ELSIF TG_TABLE_NAME='home_visit' THEN
   IF TG_OP='INSERT' OR (NEW.phase,NEW.worker) IS DISTINCT FROM (OLD.phase,OLD.worker) THEN
     PERFORM mobile_notice.emit(NEW.booking::text||NEW.worker::text||txid_current(),'VISIT_'||NEW.phase,'operations','work',
       NEW.booking,NEW.lab,NEW.site,NULL,'PHLEBOTOMIST',NEW.worker);
   END IF;
 ELSIF TG_TABLE_NAME='doctor_appointments' THEN
   IF TG_OP='UPDATE' AND NEW.status=OLD.status THEN RETURN NEW; END IF;
   IF NEW.status<>'CONFIRMED' THEN
     UPDATE mobile_notice.inbox SET closed=true WHERE resource=NEW.id AND kind='APPOINTMENT_REMINDER';
   END IF;
   IF NEW.status NOT IN ('CONFIRMED','CANCELLED','RESCHEDULED') THEN RETURN NEW; END IF;
   typ:='APPOINTMENT_'||NEW.status; k:=NEW.id::text;
   PERFORM mobile_notice.emit(k,typ,'appointments','appointments',NEW.id,NULL,NULL,NEW.global_patient_id,'PATIENT',NEW.patient_user_id);
   PERFORM mobile_notice.emit(k,typ,'appointments','appointments',NEW.id,NULL,NULL,NULL,'DOCTOR',NEW.doctor_user_id);
   IF NEW.status='CONFIRMED' THEN
     SELECT slot_start INTO STRICT start_at FROM public.doctor_availability_slots WHERE id=NEW.slot_id;
     PERFORM mobile_notice.emit(k,'APPOINTMENT_REMINDER','reminders','appointments',NEW.id,NULL,NULL,
        NEW.global_patient_id,'PATIENT',NEW.patient_user_id,scheduled=>start_at);
   END IF;
 ELSIF TG_TABLE_NAME='clinical_prescriptions' THEN
   IF NEW.status IN ('SIGNED','UNSIGNED_ISSUED') AND (TG_OP='INSERT' OR OLD.status<>NEW.status) THEN
     PERFORM mobile_notice.emit(NEW.id::text,CASE WHEN NEW.parent_prescription_id IS NULL THEN 'PRESCRIPTION_ISSUED'
       ELSE 'PRESCRIPTION_AMENDED' END,'documents','prescriptions',NEW.id,NULL,NULL,NEW.global_patient_id,'PATIENT');
   END IF;
 ELSIF TG_TABLE_NAME='consent_grants' THEN
   IF NEW.requesting_doctor_user_id IS NULL OR (TG_OP='UPDATE' AND OLD.status=NEW.status) THEN RETURN NEW; END IF;
   typ:='CONSENT_'||NEW.status::text; k:=NEW.id::text;
   PERFORM mobile_notice.emit(k,typ,'consent','consents',NEW.id,NEW.disclosing_tenant_id,NULL,NEW.global_patient_id,'PATIENT');
   IF NEW.status::text IN ('ACTIVE','REJECTED','REVOKED') THEN
     PERFORM mobile_notice.emit(k,typ,'consent','consents',NEW.id,NEW.disclosing_tenant_id,NULL,NULL,'DOCTOR',NEW.requesting_doctor_user_id);
   END IF;
 ELSIF TG_TABLE_NAME IN ('diagnostic_reports','version_notice') THEN
   IF TG_TABLE_NAME='diagnostic_reports' THEN
     IF NEW.signer_user_id IS NULL OR NEW.status<>'FINAL' OR NEW.version<>1 THEN RETURN NEW; END IF;
     typ:='REPORT_RELEASED'; l:=NEW.tenant_id; o:=NEW.order_id;
   ELSE
     typ:='REPORT_'||NEW.kind; l:=NEW.lab; o:=NEW.family;
   END IF;
   k:=NEW.id::text;
   SELECT patient.global_patient_id INTO STRICT p FROM public.test_orders t
    JOIN public.lab_patient_records patient ON (patient.id,patient.tenant_id)=(t.lab_patient_record_id,t.tenant_id)
    WHERE t.tenant_id=l AND t.id=o;
   IF typ<>'REPORT_RELEASED' THEN
     UPDATE mobile_notice.outbox d SET state='EXPIRED' FROM mobile_notice.inbox i WHERE i.id=d.notice
       AND i.lab=l AND i.resource=o AND i.kind IN ('REPORT_RELEASED','REPORT_CORRECTED') AND d.state IN ('QUEUED','FAILED');
   END IF;
   PERFORM mobile_notice.emit(k,typ,'documents','reports',o,l,NULL,p,'PATIENT');
   FOR r IN SELECT * FROM public.consent_grants c WHERE c.disclosing_tenant_id=l AND c.global_patient_id=p
     AND c.status='ACTIVE' AND c.expires_at>clock_timestamp() AND c.revoked_at IS NULL
     AND c.requesting_doctor_user_id IS NOT NULL AND (c.scope='FULL_HISTORY' OR c.order_id=o)
     ORDER BY c.expires_at DESC LOOP
     PERFORM mobile_notice.emit(k,typ,'documents','reports',o,l,NULL,p,'DOCTOR',r.requesting_doctor_user_id,r.id);
   END LOOP;
 ELSIF TG_TABLE_NAME IN ('branch_work_handoffs','samples','test_results','correction_inbox') THEN
   IF TG_TABLE_NAME='branch_work_handoffs' THEN
     IF NEW.status<>'ACCEPTED' OR (TG_OP='UPDATE' AND OLD.status=NEW.status) THEN RETURN NEW; END IF;
     l:=NEW.laboratory_id; b:=NEW.receiving_branch_id; k:=NEW.id::text;
     SELECT record_id INTO o FROM branch_sandbox.branch_record_origins WHERE id=NEW.record_origin_id AND laboratory_id=l AND record_type='ORDER';
     IF o IS NULL THEN RETURN NEW; END IF;
     w:=CASE WHEN NEW.purpose='PROCESS' THEN 'TECHNICIAN' ELSE 'PATHOLOGIST' END;
     PERFORM mobile_notice.emit(k,CASE WHEN w='TECHNICIAN' THEN 'SAMPLE_ASSIGNED' ELSE 'REVIEW_ASSIGNED' END,
       'operations','work',o,l,b,NULL,w,NEW.assigned_user_id);
   ELSIF TG_TABLE_NAME='correction_inbox' THEN
     FOREACH w IN ARRAY ARRAY['TECHNICIAN','PATHOLOGIST'] LOOP
       PERFORM mobile_notice.emit(NEW.request_id::text||'/'||NEW.revision,'CORRECTION_'||NEW.stage,'operations','work',
          NEW.family,NEW.lab,NEW.site,NULL,w);
     END LOOP;
   ELSE
     IF TG_OP='UPDATE' AND NEW.status=OLD.status THEN RETURN NEW; END IF;
     l:=NEW.tenant_id; o:=NEW.order_id; k:=NEW.id::text||'/'||txid_current();
     IF TG_TABLE_NAME='samples' AND NEW.status::text='RECEIVED_LAB' THEN typ:='SAMPLE_RECEIVED';
     ELSIF TG_TABLE_NAME='test_results' AND NEW.status::text='RAW_MACHINE_UNVERIFIED' THEN typ:='TECHNICAL_REVIEW';
     ELSIF TG_TABLE_NAME='test_results' AND NEW.status::text='TECH_REVIEWED' THEN typ:='VERIFY_REQUIRED';
     ELSE RETURN NEW; END IF;
     w:=CASE WHEN typ='VERIFY_REQUIRED' THEN 'PATHOLOGIST' ELSE 'TECHNICIAN' END;
     FOR b IN SELECT DISTINCT h.receiving_branch_id FROM branch_sandbox.branch_work_handoffs h
       JOIN branch_sandbox.branch_record_origins g ON g.id=h.record_origin_id AND g.laboratory_id=l
       WHERE h.laboratory_id=l AND g.record_id=o AND g.record_type='ORDER' LOOP
       PERFORM mobile_notice.emit(k,typ,'operations','work',o,l,b,NULL,w);
       IF typ='SAMPLE_RECEIVED' THEN PERFORM mobile_notice.emit(k,'QC_TASK','operations','work',o,l,b,NULL,w); END IF;
     END LOOP;
   END IF;
 ELSIF TG_TABLE_NAME='laboratory_branches' THEN
   IF TG_OP='INSERT' OR OLD.status<>NEW.status THEN
     PERFORM mobile_notice.emit(NEW.id::text||txid_current(),'BRANCH_STATUS','operations','work',NEW.id,NEW.laboratory_id,NEW.id,NULL,'OWNER');
   END IF;
 ELSIF TG_TABLE_NAME='branch_memberships' THEN
   IF TG_OP='INSERT' OR (NEW.status,NEW.revoked_at,NEW.approved_role) IS DISTINCT FROM (OLD.status,OLD.revoked_at,OLD.approved_role) THEN
    FOREACH w IN ARRAY ARRAY['OWNER','BRANCH_ADMIN'] LOOP
      PERFORM mobile_notice.emit(NEW.id::text||txid_current(),'STAFF_CHANGED','operations','work',NEW.id,NEW.laboratory_id,NEW.branch_id,NULL,w);
    END LOOP;
   END IF;
 ELSIF TG_TABLE_NAME='reagent_items' THEN
   IF NEW.current_stock<=NEW.minimum_threshold AND (TG_OP='INSERT' OR OLD.current_stock>OLD.minimum_threshold) THEN
     PERFORM mobile_notice.emit(NEW.id::text||txid_current(),'STOCK_ALERT','operations','work',NEW.id,NEW.tenant_id,NULL,NULL,'OWNER');
   END IF;
 END IF;
 RETURN NEW;
END $$;

CREATE FUNCTION mobile_notice.take() RETURNS jsonb LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE j mobile_notice.outbox; n mobile_notice.inbox; pref mobile_notice.preference; d mobile_notice.device; valid boolean;
BEGIN
 FOR j IN SELECT * FROM mobile_notice.outbox WHERE state IN ('QUEUED','FAILED','PROCESSING') AND available<=clock_timestamp()
   ORDER BY available,id LIMIT 32 FOR UPDATE SKIP LOCKED LOOP
   IF j.state='PROCESSING' THEN
     UPDATE mobile_notice.attempt SET finished=clock_timestamp(),outcome='LEASE_EXPIRED' WHERE lease=j.lease;
   END IF;
   SELECT * INTO STRICT n FROM mobile_notice.inbox WHERE id=j.notice;
   SELECT * INTO pref FROM mobile_notice.preference WHERE owner=n.owner;
   valid:=mobile_notice.eligible(n) AND j.deadline>clock_timestamp()
     AND CASE j.channel WHEN 'push' THEN pref.push WHEN 'sms' THEN pref.sms ELSE pref.email END
     AND CASE n.category WHEN 'booking' THEN pref.booking WHEN 'appointments' THEN pref.appointments
       WHEN 'reminders' THEN pref.reminders WHEN 'operations' THEN pref.operations ELSE true END;
   IF j.channel='push' THEN
     SELECT x.* INTO d FROM mobile_notice.device x JOIN public.user_sessions s ON s.id=x.sid AND s.user_id=x.owner
       WHERE x.installation=j.device AND x.owner=n.owner AND NOT s.is_revoked AND s.expires_at>clock_timestamp();
     valid:=valid AND d.installation IS NOT NULL;
   END IF;
   IF valid IS NOT TRUE OR j.runs>=5 THEN
     UPDATE mobile_notice.outbox SET state=CASE WHEN j.runs>=5 THEN 'DEAD_LETTER' ELSE 'EXPIRED' END,lease=NULL WHERE id=j.id;
     CONTINUE;
   END IF;
   -- Bounded per-owner fanout across workers. One short transaction per claim.
   IF NOT pg_try_advisory_xact_lock(hashtextextended('mobile/'||n.owner,0)) THEN CONTINUE; END IF;
   IF (SELECT count(*) FROM mobile_notice.attempt a JOIN mobile_notice.outbox o ON o.id=a.job
     JOIN mobile_notice.inbox i ON i.id=o.notice WHERE i.owner=n.owner AND a.began>now()-interval '1 minute')>=20 THEN
     UPDATE mobile_notice.outbox SET available=clock_timestamp()+interval '1 minute' WHERE id=j.id;
     CONTINUE;
   END IF;
   UPDATE mobile_notice.outbox SET state='PROCESSING',runs=runs+1,lease=gen_random_uuid(),available=clock_timestamp()+interval '60 seconds'
    WHERE id=j.id RETURNING * INTO j;
   INSERT INTO mobile_notice.attempt(job,run,lease) VALUES(j.id,j.runs,j.lease);
   RETURN jsonb_build_object('lease',j.lease,'job',j.id,'channel',j.channel,'ref',n.id,'language',pref.language,
    'target',CASE WHEN j.channel='push' THEN j.device ELSE n.owner END);
 END LOOP;
 RETURN NULL;
END $$;

CREATE FUNCTION mobile_notice.finish(ticket uuid,result text,provider text) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
DECLARE j mobile_notice.outbox;
BEGIN
 SELECT * INTO j FROM mobile_notice.outbox WHERE lease=ticket AND state='PROCESSING' AND available>clock_timestamp() FOR UPDATE;
 IF NOT FOUND OR result NOT IN ('PROVIDER_ACCEPTED','FAILED','INVALID_DEVICE','PERMANENT_FAILURE') THEN RETURN false; END IF;
 IF result='PROVIDER_ACCEPTED' AND (provider IS NULL OR provider !~ '^[A-Za-z0-9._/-]{1,160}$') THEN RETURN false; END IF;
 IF result='INVALID_DEVICE' AND j.channel='push' THEN
   DELETE FROM mobile_notice.device d USING mobile_notice.inbox i,mobile_notice.attempt a
    WHERE d.installation=j.device AND d.owner=i.owner AND i.id=j.notice AND a.lease=ticket AND d.updated_at<=a.began;
 END IF;
 UPDATE mobile_notice.outbox SET state=CASE WHEN result='PROVIDER_ACCEPTED' THEN result
   WHEN result='FAILED' AND j.runs<5 THEN 'FAILED' ELSE 'DEAD_LETTER' END,
   provider_id=CASE WHEN result='PROVIDER_ACCEPTED' THEN provider END,lease=NULL,
   available=clock_timestamp()+make_interval(secs=>least(900,15*(2^(j.runs-1))::int)) WHERE id=j.id;
 UPDATE mobile_notice.attempt SET finished=clock_timestamp(),outcome=result WHERE lease=ticket;
 RETURN true;
END $$;

CREATE FUNCTION mobile_notice.confirm_receipt(provider text) RETURNS boolean
 LANGUAGE plpgsql SECURITY DEFINER SET search_path=pg_catalog AS $$
BEGIN
 UPDATE mobile_notice.outbox SET state='DELIVERED' WHERE provider_id=provider AND state='PROVIDER_ACCEPTED';
 RETURN FOUND;
END $$;

REVOKE ALL ON ALL FUNCTIONS IN SCHEMA mobile_notice
FROM PUBLIC, medconnect_app_user;

GRANT EXECUTE ON FUNCTION mobile_notice.actor (),
mobile_notice.can_read (uuid) TO medconnect_app_user;