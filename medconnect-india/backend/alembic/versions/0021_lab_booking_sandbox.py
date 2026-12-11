"""Isolated appointment directory, capacity, reservations and event delivery."""

from alembic import op

revision = "0021_lab_booking_sandbox"
down_revision = "0020_branch_sandbox_schema"
branch_labels = depends_on = None


def upgrade():
    # No grants on the independent verification register to any portal writer.
    op.execute("""
    CREATE SCHEMA booking_sandbox;
    REVOKE ALL ON SCHEMA booking_sandbox FROM PUBLIC;
    GRANT USAGE ON SCHEMA booking_sandbox TO medconnect_app_user;
    CREATE TABLE booking_sandbox.verified_labs (
        laboratory_id uuid PRIMARY KEY REFERENCES public.laboratories(id),
        valid_until timestamptz NOT NULL
    );
    GRANT SELECT ON booking_sandbox.verified_labs TO medconnect_app_user;
    CREATE FUNCTION booking_sandbox.eligible(lab uuid, site uuid) RETURNS boolean
    LANGUAGE plpgsql VOLATILE SET search_path=pg_catalog AS $$
    DECLARE prior text := current_setting('app.current_tenant_id',true); ok boolean;
    BEGIN
      PERFORM set_config('app.current_tenant_id', lab::text, true);
      SELECT EXISTS (SELECT FROM booking_sandbox.verified_labs v
        JOIN public.laboratories l ON l.id=v.laboratory_id AND l.is_active
        JOIN branch_sandbox.laboratory_branches b ON b.laboratory_id=l.id
        WHERE l.id=lab AND v.valid_until>clock_timestamp() AND b.id=site
        AND b.status='ACTIVE' AND b.site_verified) INTO ok;
      PERFORM set_config('app.current_tenant_id',coalesce(prior,''),true);
      RETURN ok;
    END $$;
    CREATE FUNCTION booking_sandbox.patient() RETURNS uuid LANGUAGE sql STABLE AS $$
      SELECT u.global_patient_id FROM public.users u JOIN public.user_sessions s ON s.user_id=u.id
      WHERE u.id=nullif(current_setting('app.actor_id',true),'')::uuid AND u.is_active
        AND s.id=nullif(current_setting('app.session_id',true),'')::uuid
        AND NOT s.is_revoked AND s.expires_at>statement_timestamp()
    $$;
    CREATE TABLE booking_sandbox.sites (
      lab uuid NOT NULL, site uuid NOT NULL, profile jsonb NOT NULL,
      PRIMARY KEY(lab,site), FOREIGN KEY(lab,site) REFERENCES branch_sandbox.laboratory_branches(laboratory_id,id)
    );
    CREATE TABLE booking_sandbox.offers (
      lab uuid NOT NULL, site uuid NOT NULL, code varchar(32) NOT NULL,
      effective date NOT NULL, price numeric(10,2) NOT NULL CHECK(price>=0),
      active boolean NOT NULL, home boolean NOT NULL, turnaround_hours int CHECK(turnaround_hours>0),
      per_slot int CHECK(per_slot>0), PRIMARY KEY(lab,site,code,effective),
      FOREIGN KEY(lab,site) REFERENCES booking_sandbox.sites,
      FOREIGN KEY(lab,code) REFERENCES public.test_catalog(tenant_id,code)
    );
    CREATE TABLE booking_sandbox.slot_load (
      lab uuid NOT NULL, site uuid NOT NULL, starts timestamptz NOT NULL, resource text NOT NULL,
      used int NOT NULL CHECK(used>=0), PRIMARY KEY(lab,site,starts,resource),
      FOREIGN KEY(lab,site) REFERENCES booking_sandbox.sites
    );
    CREATE TABLE booking_sandbox.bookings (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), reference text UNIQUE NOT NULL,
      lab uuid NOT NULL, site uuid NOT NULL, patient uuid NOT NULL REFERENCES public.global_patients(id),
      request_id uuid NOT NULL, fingerprint text NOT NULL, items jsonb NOT NULL,
      starts timestamptz NOT NULL, ends timestamptz NOT NULL CHECK(ends>starts), timezone text NOT NULL,
      method text NOT NULL CHECK(method IN ('BRANCH','HOME')), fee numeric(10,2) NOT NULL CHECK(fee>=0),
      total numeric(12,2) NOT NULL CHECK(total>=0), status text NOT NULL
        CHECK(status IN ('CONFIRMED','CHECKED_IN','CANCELLED','NO_SHOW')),
      order_id uuid UNIQUE REFERENCES public.test_orders(id), reason text,
      created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
      UNIQUE(patient,request_id), UNIQUE(lab,site,id), FOREIGN KEY(lab,site) REFERENCES booking_sandbox.sites
    );
    CREATE INDEX booking_queue ON booking_sandbox.bookings (lab,site,starts,id);
    CREATE FUNCTION booking_sandbox.check_order_link() RETURNS trigger LANGUAGE plpgsql AS $$
    BEGIN
      IF NEW.order_id IS NOT NULL AND NOT EXISTS (
          SELECT FROM public.test_orders o JOIN public.lab_patient_records p
            ON (p.tenant_id,p.id)=(o.tenant_id,o.lab_patient_record_id)
          WHERE o.id=NEW.order_id AND o.tenant_id=NEW.lab AND p.global_patient_id=NEW.patient) THEN
        RAISE EXCEPTION 'Order attribution mismatch' USING ERRCODE='23503';
      END IF;
      IF TG_OP='UPDATE' AND (OLD.patient,OLD.lab,OLD.site,OLD.items,OLD.fee,OLD.total,OLD.reference,
          OLD.id,OLD.request_id,OLD.method) IS DISTINCT FROM (NEW.patient,NEW.lab,NEW.site,NEW.items,NEW.fee,
          NEW.total,NEW.reference,NEW.id,NEW.request_id,NEW.method) THEN
        RAISE EXCEPTION 'Confirmed booking details are immutable';
      END IF;
      RETURN NEW;
    END $$;
    CREATE TRIGGER check_order BEFORE INSERT OR UPDATE ON booking_sandbox.bookings
      FOR EACH ROW EXECUTE FUNCTION booking_sandbox.check_order_link();
    CREATE INDEX patient_bookings ON booking_sandbox.bookings (patient,starts,id);
    CREATE TABLE booking_sandbox.collections (
      lab uuid NOT NULL,site uuid NOT NULL,booking uuid PRIMARY KEY, address_cipher jsonb NOT NULL,
      collector uuid REFERENCES public.users(id), state text NOT NULL DEFAULT 'SCHEDULED'
        CHECK(state IN ('SCHEDULED','ASSIGNED','COLLECTED','CANCELLED')),
      FOREIGN KEY(lab,site,booking) REFERENCES booking_sandbox.bookings(lab,site,id)
    );
    CREATE TABLE booking_sandbox.events (
      id uuid PRIMARY KEY DEFAULT gen_random_uuid(), lab uuid NOT NULL, site uuid NOT NULL,
      booking uuid NOT NULL, actor uuid NOT NULL REFERENCES public.users(id), kind text NOT NULL,
      reason text, created_at timestamptz NOT NULL DEFAULT clock_timestamp(),
      FOREIGN KEY(lab,site,booking) REFERENCES booking_sandbox.bookings(lab,site,id)
    );
    CREATE INDEX booking_event_history ON booking_sandbox.events(booking,created_at);
    CREATE FUNCTION booking_sandbox.collector_ok(lab uuid,site uuid,worker uuid) RETURNS boolean
    LANGUAGE sql VOLATILE AS $$
      SELECT EXISTS(SELECT FROM branch_sandbox.branch_memberships b
        JOIN public.laboratory_memberships m ON (m.laboratory_id,m.user_id)=(b.laboratory_id,b.user_id)
        JOIN public.users u ON u.id=m.user_id AND u.is_active
        JOIN branch_sandbox.authorization_evidence e ON (e.laboratory_id,e.user_id,e.reference_id)
            =(b.laboratory_id,b.user_id,b.branch_id)
        WHERE b.laboratory_id=lab AND b.branch_id=site AND b.user_id=worker
          AND m.is_active AND m.role='PHLEBOTOMIST' AND b.approved_role=m.role
          AND b.status='ACTIVE' AND b.revoked_at IS NULL AND b.starts_at<=clock_timestamp()
          AND (b.ends_at IS NULL OR b.ends_at>clock_timestamp()) AND e.kind='HOME_COLLECTION'
          AND e.expires_at>clock_timestamp() AND booking_sandbox.eligible(lab,site))
    $$;
    """)
    tenant = "lab=nullif(current_setting('app.current_tenant_id',true),'')::uuid"
    reception = f"({tenant} AND branch_sandbox.allowed(site,'PAY',NULL))"
    owner = f"({tenant} AND branch_sandbox.allowed(site,'OWNER',NULL))"
    visible = f"(patient=booking_sandbox.patient() OR {reception})"
    linked = "EXISTS(SELECT FROM booking_sandbox.bookings b WHERE b.id=booking)"
    assigned = f"""({tenant} AND collector=nullif(current_setting('app.actor_id',true),'')::uuid
        AND state='ASSIGNED' AND branch_sandbox.allowed(site,'WORKLIST',NULL)
        AND booking_sandbox.collector_ok(lab,site,collector))"""
    for table, read, write in (
        ("sites", f"booking_sandbox.eligible(lab,site) OR {owner}", owner),
        (
            "offers",
            f"({tenant} AND booking_sandbox.eligible(lab,site)) OR {owner}",
            owner,
        ),
        ("slot_load", tenant, tenant),
        ("bookings", visible, f"{tenant} AND {visible}"),
        ("collections", f"{linked} OR {assigned}", f"{tenant} AND {linked}"),
        (
            "events",
            linked,
            f"{tenant} AND {linked} AND actor=nullif(current_setting('app.actor_id',true),'')::uuid",
        ),
    ):
        rel = "booking_sandbox." + table
        op.execute(f"ALTER TABLE {rel} ENABLE ROW LEVEL SECURITY")
        op.execute(f"ALTER TABLE {rel} FORCE ROW LEVEL SECURITY")
        op.execute(f"CREATE POLICY read ON {rel} FOR SELECT USING ({read})")
        op.execute(f"CREATE POLICY add ON {rel} FOR INSERT WITH CHECK ({write})")
        op.execute(f"GRANT SELECT, INSERT ON {rel} TO medconnect_app_user")
        if table != "events":
            op.execute(
                f"CREATE POLICY change ON {rel} FOR UPDATE USING ({write}) WITH CHECK ({write})"
            )
            op.execute(f"GRANT UPDATE ON {rel} TO medconnect_app_user")
    # The service reads encrypted addresses only through a scoped collection route.
    op.execute("REVOKE ALL ON ALL FUNCTIONS IN SCHEMA booking_sandbox FROM PUBLIC")
    op.execute(
        "GRANT EXECUTE ON ALL FUNCTIONS IN SCHEMA booking_sandbox TO medconnect_app_user"
    )
    op.execute(
        "CREATE POLICY archive_review ON booking_sandbox.bookings FOR SELECT TO medconnect_migrator USING(true)"
    )


def downgrade():
    # Prevent accidental loss of actual appointments. Disposable empty rehearsal is supported.
    op.execute("""DO $$ BEGIN
        IF EXISTS (SELECT FROM booking_sandbox.bookings) THEN
          RAISE EXCEPTION 'Archive appointments before a reviewed downgrade';
        END IF;
    END $$""")
    op.execute("DROP SCHEMA booking_sandbox CASCADE")
