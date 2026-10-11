DROP TRIGGER tenants_audit ON mda.tenants;
DROP TRIGGER memberships_audit ON mda.memberships;
DROP TRIGGER users_audit ON mda.users;
DROP FUNCTION mda.record_event(text, text, uuid, jsonb);
DROP FUNCTION mda.audit_row();
DROP TABLE mda.audit_events;
