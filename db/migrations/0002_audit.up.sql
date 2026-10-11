-- 0002 audit: append-only event log. Only mda_audit can INSERT (through SECURITY DEFINER functions); nobody can UPDATE, DELETE or TRUNCATE.
-- Row triggers record WHICH columns changed, never their values, so client data does not get copied into the log.
CREATE TABLE mda.audit_events (
  id          bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  occurred_at timestamptz NOT NULL DEFAULT now(),
  tenant_id   uuid REFERENCES mda.tenants(id),
  actor_id    uuid NOT NULL REFERENCES mda.users(id),
  action      text NOT NULL CHECK (action ~ '^[a-z_]+\.[a-z_]+$'),
  entity_type text NOT NULL CHECK (entity_type ~ '^[a-z_]+$'),
  entity_id   uuid,
  detail      jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX audit_events_tenant_time_idx ON mda.audit_events (tenant_id, occurred_at);
CREATE TRIGGER audit_events_append_only BEFORE UPDATE OR DELETE OR TRUNCATE ON mda.audit_events FOR EACH STATEMENT EXECUTE FUNCTION mda.forbid_change();
ALTER TABLE mda.audit_events ENABLE ROW LEVEL SECURITY; ALTER TABLE mda.audit_events FORCE ROW LEVEL SECURITY;

GRANT SELECT, INSERT ON mda.audit_events TO mda_audit;
GRANT USAGE ON SEQUENCE mda.audit_events_id_seq TO mda_audit;
CREATE POLICY audit_writer_insert ON mda.audit_events FOR INSERT TO mda_audit WITH CHECK (true);
CREATE POLICY audit_writer_read   ON mda.audit_events FOR SELECT TO mda_audit USING (true);     -- INSERT ... RETURNING needs it
CREATE POLICY audit_staff_read ON mda.audit_events FOR SELECT TO mda_authenticated
  USING (tenant_id = mda.current_tenant_id() AND mda.actor_role(tenant_id) = 'admin');
CREATE POLICY audit_service_read ON mda.audit_events FOR SELECT TO mda_service
  USING (tenant_id = mda.current_tenant_id() AND mda.actor_is_service());
GRANT SELECT ON mda.audit_events TO mda_authenticated, mda_service;

-- Row trigger: AFTER INSERT/UPDATE on audited tables.
CREATE FUNCTION mda.audit_row() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, mda AS $$
DECLARE n jsonb := to_jsonb(NEW); o jsonb; changed text[]; k text; tid uuid;
BEGIN
  tid := CASE WHEN TG_TABLE_NAME = 'tenants' THEN (n ->> 'id')::uuid ELSE (n ->> 'tenant_id')::uuid END;
  IF TG_OP = 'UPDATE' THEN
    o := to_jsonb(OLD); changed := ARRAY[]::text[];
    FOR k IN SELECT jsonb_object_keys(n) LOOP
      IF k NOT IN ('updated_at','updated_by') AND n -> k IS DISTINCT FROM o -> k THEN changed := changed || k; END IF;
    END LOOP;
  END IF;
  INSERT INTO mda.audit_events (tenant_id, actor_id, action, entity_type, entity_id, detail)
  VALUES (tid, mda.current_actor_id(), TG_TABLE_NAME || '.' || lower(TG_OP), TG_TABLE_NAME, (n ->> 'id')::uuid,
          CASE WHEN TG_OP = 'UPDATE' THEN jsonb_build_object('changed_columns', to_jsonb(changed)) ELSE '{}'::jsonb END);
  RETURN NULL;
END $$;

-- Application-level events (download, export, ...). The caller must be an enabled service user, or staff with a role in the current tenant.
CREATE FUNCTION mda.record_event(p_action text, p_entity_type text, p_entity_id uuid, p_detail jsonb DEFAULT '{}'::jsonb) RETURNS bigint
LANGUAGE plpgsql SECURITY DEFINER SET search_path = pg_catalog, mda AS $$
DECLARE tid uuid := mda.current_tenant_id(); id bigint;
BEGIN
  IF mda.current_actor_id() IS NULL THEN RAISE EXCEPTION 'audit event rejected: no actor' USING ERRCODE = '42501'; END IF;
  IF NOT (mda.actor_is_service() OR (tid IS NOT NULL AND mda.actor_role(tid) IS NOT NULL)) THEN
    RAISE EXCEPTION 'audit event rejected: actor has no standing in this tenant' USING ERRCODE = '42501';
  END IF;
  IF jsonb_typeof(p_detail) <> 'object' OR length(p_detail::text) > 4000 THEN RAISE EXCEPTION 'audit detail must be a small JSON object' USING ERRCODE = '22023'; END IF;
  INSERT INTO mda.audit_events (tenant_id, actor_id, action, entity_type, entity_id, detail)
  VALUES (tid, mda.current_actor_id(), p_action, p_entity_type, p_entity_id, p_detail) RETURNING audit_events.id INTO id;
  RETURN id;
END $$;

GRANT EXECUTE ON FUNCTION mda.record_event(text, text, uuid, jsonb) TO mda_authenticated, mda_service;
GRANT EXECUTE ON FUNCTION mda.audit_row() TO mda_authenticated, mda_service;     -- trigger functions are checked at CREATE TRIGGER time only; granted so firing never depends on that detail

CREATE TRIGGER tenants_audit     AFTER INSERT OR UPDATE ON mda.tenants     FOR EACH ROW EXECUTE FUNCTION mda.audit_row();
CREATE TRIGGER memberships_audit AFTER INSERT OR UPDATE ON mda.memberships FOR EACH ROW EXECUTE FUNCTION mda.audit_row();
CREATE TRIGGER users_audit       AFTER INSERT OR UPDATE ON mda.users       FOR EACH ROW EXECUTE FUNCTION mda.audit_row();

-- Hand the definer functions to mda_audit last. Ownership transfer drops the old owner's own EXECUTE, so the new owner re-grants it: later migrations
-- must be able to CREATE TRIGGER ... EXECUTE FUNCTION mda.audit_row().
GRANT CREATE ON SCHEMA mda TO mda_audit;
ALTER FUNCTION mda.audit_row() OWNER TO mda_audit;
ALTER FUNCTION mda.record_event(text, text, uuid, jsonb) OWNER TO mda_audit;
REVOKE CREATE ON SCHEMA mda FROM mda_audit;
SET LOCAL ROLE mda_audit;
GRANT EXECUTE ON FUNCTION mda.audit_row() TO mda_owner;
SET LOCAL ROLE mda_owner;
