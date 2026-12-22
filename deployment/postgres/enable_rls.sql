-- DBA-only AFTER schema migrations. Never run automatically.
-- Grant catalog write separately to deployment identity, runtime read-only where practical.
DO $$
DECLARE t record;
BEGIN
 FOR t IN SELECT DISTINCT c.relname FROM pg_class c JOIN pg_namespace n ON c.relnamespace=n.oid
 JOIN pg_attribute a ON a.attrelid=c.oid WHERE n.nspname=current_schema()
 AND c.relkind='r' AND a.attname='tenant' AND NOT a.attisdropped
 LOOP
  EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', t.relname);
  EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', t.relname);
  EXECUTE format('DROP POLICY IF EXISTS konductor_tenant ON %I', t.relname);
  EXECUTE format('CREATE POLICY konductor_tenant ON %I USING (tenant = current_setting(''konductor.tenant'',true)) WITH CHECK (tenant = current_setting(''konductor.tenant'',true))',t.relname);
 END LOOP;
END $$;
