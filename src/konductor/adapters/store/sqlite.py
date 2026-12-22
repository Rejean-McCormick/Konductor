from __future__ import annotations
from contextlib import contextmanager
from importlib.resources import files
from pathlib import Path
import sqlite3
from konductor.contracts.canonical import blob_digest
from konductor.contracts.ids import utc_now
from konductor.contracts.errors import require,ErrorCode

class Tx:
    def __init__(self,conn,placeholder="?"): self.conn=conn;self.placeholder=placeholder
    def execute(self,sql,args=()):
        if self.placeholder!="?":sql=sql.replace("?",self.placeholder)
        return self.conn.execute(sql,tuple(args))
    def one(self,sql,args=()):
        row=self.execute(sql,args).fetchone()
        return dict(row) if row is not None else None
    def all(self,sql,args=()):return [dict(x) for x in self.execute(sql,args).fetchall()]
    def must(self,sql,args=()):
        row=self.one(sql,args);require(row is not None,ErrorCode.NOT_FOUND,"resource unavailable");return row

class SQLiteStore:
    def __init__(self,path):
        self.path=Path(path).resolve();self.path.parent.mkdir(parents=True,exist_ok=True)
        self.initialize()
    def _connect(self):
        c=sqlite3.connect(self.path,timeout=15,isolation_level=None)
        c.row_factory=sqlite3.Row;c.execute("PRAGMA foreign_keys=ON");c.execute("PRAGMA busy_timeout=15000");c.execute("PRAGMA synchronous=FULL")
        return c
    def initialize(self):
        c=self._connect()
        try:
            c.execute("PRAGMA journal_mode=WAL")
            for resource in sorted(files("konductor.resources").iterdir(),key=lambda x:x.name):
                if not resource.name.endswith(".sql"):continue
                source=resource.read_bytes();mid=resource.name.split("_")[0]
                c.execute("BEGIN IMMEDIATE")
                try:
                    c.execute("CREATE TABLE IF NOT EXISTS schema_versions(migration_id TEXT PRIMARY KEY,applied_at TEXT NOT NULL,digest TEXT NOT NULL)")
                    old=c.execute("SELECT digest FROM schema_versions WHERE migration_id=?",(mid,)).fetchone()
                    if old:
                        require(old[0]==blob_digest(source),ErrorCode.INTEGRITY_VIOLATION,"migration digest differs")
                    else:
                        # Keep all DDL and its version marker in one transaction.
                        pending=""
                        for char in source.decode():
                            pending+=char
                            if char==";" and sqlite3.complete_statement(pending):
                                c.execute(pending);pending=""
                        require(not pending.strip(),ErrorCode.INVALID_CONTRACT,"incomplete migration")
                        c.execute("INSERT INTO schema_versions VALUES(?,?,?)",(mid,utc_now(),blob_digest(source)))
                    c.commit()
                except BaseException:c.rollback();raise
        finally:c.close()
    @contextmanager
    def transaction(self):
        c=self._connect()
        try:
            c.execute("BEGIN IMMEDIATE");yield Tx(c);c.commit()
        except BaseException:c.rollback();raise
        finally:c.close()
    @contextmanager
    def read(self):
        c=self._connect()
        try:
            c.execute("BEGIN");yield Tx(c);c.rollback()
        finally:c.close()
    def close(self):pass
    def backup(self,destination):
        d=Path(destination);require(not d.exists(),ErrorCode.CONFLICT,"backup exists")
        d.parent.mkdir(parents=True,exist_ok=True)
        source=self._connect();target=sqlite3.connect(d)
        try:source.backup(target)
        finally:source.close();target.close()
