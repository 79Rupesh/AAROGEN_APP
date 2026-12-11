-- Restricted application-role policies. The archive reader and fixture custodian are separate roles.
CREATE FUNCTION booking_sandbox.qc_actor() RETURNS uuid
LANGUAGE sql STABLE SECURITY INVOKER SET search_path=pg_catalog AS $$
 SELECT s.user_id FROM public.user_sessions s JOIN public.users u ON u.id=s.user_id AND u.is_active
 WHERE s.id=nullif(current_setting('app.session_id',true),'')::uuid
 AND s.user_id=nullif(current_setting('app.actor_id',true),'')::uuid AND s.expires_at>now() AND NOT s.is_revoked
$$;
CREATE POLICY own_grants ON booking_sandbox.quality_authority AS RESTRICTIVE TO medconnect_app_user
 USING(actor=booking_sandbox.qc_actor() AND expires>now());

CREATE FUNCTION booking_sandbox.qc_authorized(l uuid,b uuid,cap text) RETURNS boolean
LANGUAGE sql STABLE SECURITY INVOKER SET search_path=pg_catalog AS $$
 SELECT EXISTS(SELECT FROM booking_sandbox.quality_authority a
 JOIN public.laboratory_memberships m ON (m.laboratory_id,m.user_id)=(a.lab,a.actor) AND m.is_active
 WHERE a.lab=l AND a.actor=booking_sandbox.qc_actor() AND a.expires>now()
 AND (cap IS NULL OR a.capability=cap) AND (a.site IS NULL OR a.site=b OR (b IS NULL AND cap IS NULL)))
$$;
CREATE FUNCTION booking_sandbox.qc_assigned(l uuid,b uuid,res uuid DEFAULT NULL) RETURNS boolean
LANGUAGE sql VOLATILE SECURITY INVOKER SET search_path=pg_catalog AS $$
 SELECT EXISTS(SELECT FROM branch_sandbox.branch_work_handoffs h JOIN branch_sandbox.branch_record_origins g
 ON (g.laboratory_id,g.id)=(h.laboratory_id,h.record_origin_id)
 WHERE h.laboratory_id=l AND h.assigned_user_id=booking_sandbox.qc_actor() AND g.record_type='ORDER'
 AND g.attribution_state='ASSIGNED' AND h.status='ACCEPTED' AND h.expires_at>clock_timestamp()
 AND (res IS NULL OR EXISTS(SELECT FROM public.test_results r WHERE r.tenant_id=l AND r.id=res AND r.order_id=g.record_id))
 AND ((h.purpose='PROCESS' AND (b IS NULL OR b=h.receiving_branch_id)
       AND branch_sandbox.allowed(h.receiving_branch_id,'WORKLIST',NULL))
 OR (h.purpose='VERIFY' AND branch_sandbox.allowed(h.receiving_branch_id,'SIGN',g.record_id)
       AND (b IS NULL OR b=h.receiving_branch_id OR EXISTS(SELECT FROM branch_sandbox.branch_work_handoffs p
         WHERE p.laboratory_id=l AND p.record_origin_id=g.id AND p.purpose='PROCESS' AND p.status='ACCEPTED' AND p.receiving_branch_id=b)))))
$$;
REVOKE ALL ON FUNCTION booking_sandbox.qc_actor(),booking_sandbox.qc_authorized(uuid,uuid,text),
 booking_sandbox.qc_assigned(uuid,uuid,uuid) FROM PUBLIC;
GRANT EXECUTE ON FUNCTION booking_sandbox.qc_actor(),booking_sandbox.qc_authorized(uuid,uuid,text),
 booking_sandbox.qc_assigned(uuid,uuid,uuid) TO medconnect_app_user;
CREATE POLICY scoped_policies ON booking_sandbox.quality_policy AS RESTRICTIVE TO medconnect_app_user
 USING(booking_sandbox.qc_authorized(lab,site,NULL) OR booking_sandbox.qc_assigned(lab,site))
 WITH CHECK(booking_sandbox.qc_authorized(lab,site,'APPROVE') OR booking_sandbox.qc_authorized(lab,site,'DRAFT'));
CREATE POLICY draft_only ON booking_sandbox.quality_policy AS RESTRICTIVE FOR INSERT TO medconnect_app_user
 WITH CHECK(stage='DRAFT' AND author=booking_sandbox.qc_actor() AND approver IS NULL AND activated IS NULL
 AND booking_sandbox.qc_authorized(lab,site,'DRAFT'));
CREATE POLICY binding_access ON booking_sandbox.analyzer_binding AS RESTRICTIVE FOR SELECT TO medconnect_app_user
 USING(booking_sandbox.qc_authorized(lab,site,NULL) OR booking_sandbox.qc_assigned(lab,site));
CREATE POLICY binding_insert ON booking_sandbox.analyzer_binding AS RESTRICTIVE FOR INSERT TO medconnect_app_user
 WITH CHECK(booking_sandbox.qc_authorized(lab,site,'DRAFT') AND booking_sandbox.eligible(lab,site));
GRANT INSERT ON booking_sandbox.analyzer_binding TO medconnect_app_user;
CREATE POLICY run_access ON booking_sandbox.quality_run_source AS RESTRICTIVE TO medconnect_app_user
 USING(booking_sandbox.qc_authorized(lab,site,NULL) OR booking_sandbox.qc_assigned(lab,site))
 WITH CHECK(booking_sandbox.qc_authorized(lab,site,'OPERATE'));
CREATE POLICY result_access ON booking_sandbox.result_source AS RESTRICTIVE TO medconnect_app_user
 USING(booking_sandbox.qc_assigned(lab,site,result))
 WITH CHECK(booking_sandbox.qc_assigned(lab,site,result));
CREATE POLICY decision_access ON booking_sandbox.quality_decision AS RESTRICTIVE TO medconnect_app_user
 USING(booking_sandbox.qc_authorized(lab,site,NULL) OR booking_sandbox.qc_assigned(lab,site,result))
 WITH CHECK(actor=booking_sandbox.qc_actor() AND booking_sandbox.qc_assigned(lab,site,result));

