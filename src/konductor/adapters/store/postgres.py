"""Conservative PostgreSQL port. Requires explicit profile and real qualification."""
from contextlib import contextmanager
from importlib.resources import files
from konductor.adapters.store.sqlite import Tx
from konductor.contracts.errors import ErrorCode,KonductorError,require
from konductor.contracts.ids import utc_now
from konductor.contracts.canonical import blob_digest
from konductor.adapters.store.scope import TENANT
import hashlib

class PostgresStore:
    def __init__(self,dsn,*,allow_initialize=False):
        try:
            import psycopg
            from psycopg.rows import dict_row
        except ImportError as e:raise KonductorError(ErrorCode.INVALID_CONTRACT,"install postgres extra") from e
        self.pg=psycopg;self.row_factory=dict_row;self.dsn=dsn
        if allow_initialize:self.initialize()
    def connection(self):return self.pg.connect(self.dsn,row_factory=self.row_factory)
    def initialize(self):
        with self.transaction() as tx:
            for resource in sorted(files("konductor.resources").iterdir(),key=lambda x:x.name):
                if not resource.name.endswith(".sql"):continue
                source=resource.read_bytes();mid=resource.name.split("_")[0]
                tx.execute("CREATE TABLE IF NOT EXISTS schema_versions(migration_id TEXT PRIMARY KEY,applied_at TEXT NOT NULL,digest TEXT NOT NULL)")
                old=tx.one("SELECT digest FROM schema_versions WHERE migration_id=?",(mid,))
                if old:require(old["digest"]==blob_digest(source),ErrorCode.INTEGRITY_VIOLATION,"migration digest mismatch")
                else:
                    for stmt in source.decode().split(";"):
                        if stmt.strip():tx.execute(stmt)
                    tx.execute("INSERT INTO schema_versions VALUES(?,?,?)",(mid,utc_now(),blob_digest(source)))
    @contextmanager
    def transaction(self):
        # Deliberately coarse database-wide writer fencing pending load verification.
        with self.connection() as c:
            with c.transaction():
                tenant=TENANT.get()
                if tenant:
                    c.execute("SELECT set_config('konductor.tenant', %s, true)",(tenant,))
                    key=int.from_bytes(hashlib.sha256(tenant.encode()).digest()[:8],"big",signed=True)
                    c.execute("SELECT pg_advisory_xact_lock(%s)",(key,))
                else:
                    c.execute("SELECT pg_advisory_xact_lock(712094210)")
                yield Tx(c,"%s")
    @contextmanager
    def read(self):
        with self.connection() as c:
            with c.transaction():
                c.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                tenant=TENANT.get()
                if tenant:c.execute("SELECT set_config('konductor.tenant', %s, true)",(tenant,))
                yield Tx(c,"%s")
    def close(self):pass

    def assert_rls(self):
        # Fail closed if the runtime account is owner/superuser/BYPASSRLS or required RLS is missing.
        with self.connection() as c:
            role=c.execute("SELECT rolsuper,rolbypassrls FROM pg_roles WHERE rolname=current_user").fetchone()
            require(role and not role["rolsuper"] and not role["rolbypassrls"],ErrorCode.UNAUTHORIZED,"database runtime role bypasses RLS")
            rows=c.execute("SELECT c.relname,c.relrowsecurity,c.relforcerowsecurity FROM pg_class c JOIN pg_attribute a ON a.attrelid=c.oid JOIN pg_namespace n ON n.oid=c.relnamespace WHERE n.nspname=current_schema() AND c.relkind='r' AND a.attname='tenant' AND NOT a.attisdropped").fetchall()
            require(bool(rows) and all(x["relrowsecurity"] and x["relforcerowsecurity"] for x in rows),ErrorCode.UNAUTHORIZED,"tenant RLS not installed")
