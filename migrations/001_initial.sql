CREATE TABLE IF NOT EXISTS schema_versions (migration_id TEXT PRIMARY KEY, applied_at TEXT NOT NULL, digest TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS runs (
 tenant TEXT NOT NULL, run_id TEXT NOT NULL, owner TEXT NOT NULL, thread_id TEXT NOT NULL, parent_run TEXT,
 status TEXT NOT NULL, sequence INTEGER NOT NULL DEFAULT 0, generation INTEGER NOT NULL DEFAULT 0,
 wave INTEGER NOT NULL DEFAULT 0, manifest TEXT NOT NULL, mandate TEXT NOT NULL, mission TEXT NOT NULL, data TEXT NOT NULL,
 deadline TEXT NOT NULL, created_at TEXT NOT NULL, updated_at TEXT NOT NULL, PRIMARY KEY(tenant,run_id));
CREATE INDEX IF NOT EXISTS run_status_idx ON runs(tenant,status,updated_at);
CREATE TABLE IF NOT EXISTS commands (tenant TEXT NOT NULL, principal TEXT NOT NULL, command_id TEXT NOT NULL,
 digest TEXT NOT NULL, ack TEXT NOT NULL, PRIMARY KEY(tenant,principal,command_id));
CREATE TABLE IF NOT EXISTS journal (tenant TEXT NOT NULL, run_id TEXT NOT NULL, seq INTEGER NOT NULL,
 event_id TEXT NOT NULL UNIQUE, event_type TEXT NOT NULL, ts TEXT NOT NULL, payload TEXT NOT NULL,
 state TEXT NOT NULL, state_hash TEXT NOT NULL, chain_hash TEXT NOT NULL, PRIMARY KEY(tenant,run_id,seq),
 FOREIGN KEY(tenant,run_id) REFERENCES runs(tenant,run_id));
CREATE TABLE IF NOT EXISTS checkpoints(tenant TEXT NOT NULL,run_id TEXT NOT NULL,seq INTEGER NOT NULL,
 checkpoint_id TEXT NOT NULL UNIQUE,state TEXT NOT NULL,state_hash TEXT NOT NULL,
 PRIMARY KEY(tenant,run_id,seq),FOREIGN KEY(tenant,run_id,seq) REFERENCES journal(tenant,run_id,seq));
CREATE TABLE IF NOT EXISTS tasks(tenant TEXT NOT NULL,run_id TEXT NOT NULL,task_id TEXT NOT NULL,node_id TEXT NOT NULL,
 kind TEXT NOT NULL,status TEXT NOT NULL,depends TEXT NOT NULL,config TEXT NOT NULL,required INTEGER NOT NULL,max_attempts INTEGER NOT NULL,
 tries INTEGER NOT NULL DEFAULT 0,fence INTEGER NOT NULL DEFAULT 0,wave INTEGER NOT NULL DEFAULT 0,output TEXT,
 PRIMARY KEY(tenant,run_id,task_id),UNIQUE(tenant,run_id,node_id),FOREIGN KEY(tenant,run_id) REFERENCES runs(tenant,run_id));
CREATE INDEX IF NOT EXISTS tasks_ready ON tasks(tenant,run_id,status,wave);
CREATE TABLE IF NOT EXISTS attempts(tenant TEXT NOT NULL,run_id TEXT NOT NULL,attempt_id TEXT NOT NULL,task_id TEXT NOT NULL,
 fence INTEGER NOT NULL,generation INTEGER NOT NULL,wave INTEGER NOT NULL,input_seq INTEGER NOT NULL,lease_until TEXT NOT NULL,
 worker TEXT NOT NULL,status TEXT NOT NULL,reservation_id TEXT NOT NULL,
 PRIMARY KEY(tenant,attempt_id),FOREIGN KEY(tenant,run_id,task_id) REFERENCES tasks(tenant,run_id,task_id));
CREATE TABLE IF NOT EXISTS pending_writes(tenant TEXT NOT NULL,attempt_id TEXT NOT NULL,run_id TEXT NOT NULL,
 task_id TEXT NOT NULL,result TEXT NOT NULL,digest TEXT NOT NULL,PRIMARY KEY(tenant,attempt_id),
 FOREIGN KEY(tenant,attempt_id) REFERENCES attempts(tenant,attempt_id));
CREATE TABLE IF NOT EXISTS budgets(tenant TEXT NOT NULL,run_id TEXT NOT NULL,unit TEXT NOT NULL,
 limit_value BIGINT NOT NULL CHECK(limit_value>=0), reserved BIGINT NOT NULL DEFAULT 0 CHECK(reserved>=0),
 used BIGINT NOT NULL DEFAULT 0 CHECK(used>=0), uncertain BIGINT NOT NULL DEFAULT 0 CHECK(uncertain>=0),
 PRIMARY KEY(tenant,run_id,unit), FOREIGN KEY(tenant,run_id) REFERENCES runs(tenant,run_id));
CREATE TABLE IF NOT EXISTS reservations(tenant TEXT NOT NULL,reservation_id TEXT NOT NULL,run_id TEXT NOT NULL,
 quantities TEXT NOT NULL,status TEXT NOT NULL,settlement TEXT,PRIMARY KEY(tenant,reservation_id),FOREIGN KEY(tenant,run_id) REFERENCES runs(tenant,run_id));
CREATE TABLE IF NOT EXISTS interrupts(tenant TEXT NOT NULL,run_id TEXT NOT NULL,interrupt_id TEXT NOT NULL,
 kind TEXT NOT NULL,target_id TEXT NOT NULL,expiry TEXT NOT NULL, status TEXT NOT NULL,response TEXT,
 PRIMARY KEY(tenant,interrupt_id),FOREIGN KEY(tenant,run_id) REFERENCES runs(tenant,run_id));
CREATE TABLE IF NOT EXISTS effect_intents(tenant TEXT NOT NULL,run_id TEXT NOT NULL,operation_id TEXT NOT NULL,
 task_id TEXT NOT NULL,status TEXT NOT NULL,binding TEXT NOT NULL,digest TEXT NOT NULL,args TEXT NOT NULL,
 idempotency_key TEXT NOT NULL,approval_id TEXT,dispatch_count INTEGER NOT NULL DEFAULT 0,
 PRIMARY KEY(tenant,operation_id),UNIQUE(tenant,idempotency_key),UNIQUE(tenant,run_id,task_id),FOREIGN KEY(tenant,run_id) REFERENCES runs(tenant,run_id));
CREATE TABLE IF NOT EXISTS effect_dispatches(tenant TEXT NOT NULL,operation_id TEXT NOT NULL,number INTEGER NOT NULL,
 ts TEXT NOT NULL,attempt_id TEXT NOT NULL, PRIMARY KEY(tenant,operation_id,number),FOREIGN KEY(tenant,operation_id) REFERENCES effect_intents(tenant,operation_id));
CREATE TABLE IF NOT EXISTS effect_receipts(tenant TEXT NOT NULL,operation_id TEXT NOT NULL,receipt_id TEXT NOT NULL,
 status TEXT NOT NULL,observation TEXT NOT NULL,ts TEXT NOT NULL,PRIMARY KEY(tenant,receipt_id),
 FOREIGN KEY(tenant,operation_id) REFERENCES effect_intents(tenant,operation_id));
CREATE TABLE IF NOT EXISTS approvals(tenant TEXT NOT NULL,run_id TEXT NOT NULL,approval_id TEXT NOT NULL,
 operation_id TEXT NOT NULL,digest TEXT NOT NULL,status TEXT NOT NULL,expiry TEXT NOT NULL,approver TEXT,decision TEXT,
 consumed_at TEXT, PRIMARY KEY(tenant,approval_id),FOREIGN KEY(tenant,operation_id) REFERENCES effect_intents(tenant,operation_id));
CREATE TABLE IF NOT EXISTS artifact_versions(tenant TEXT NOT NULL,owner TEXT NOT NULL,artifact_id TEXT NOT NULL,version TEXT NOT NULL,
 content_hash TEXT NOT NULL,media_type TEXT NOT NULL,size_bytes BIGINT NOT NULL,lifecycle TEXT NOT NULL,metadata TEXT NOT NULL,
 created_at TEXT NOT NULL, PRIMARY KEY(tenant,artifact_id,version));
CREATE TABLE IF NOT EXISTS evidence(tenant TEXT NOT NULL,evidence_id TEXT NOT NULL,owner TEXT NOT NULL,record TEXT NOT NULL,PRIMARY KEY(tenant,evidence_id));
CREATE TABLE IF NOT EXISTS memory_candidates(tenant TEXT NOT NULL,owner TEXT NOT NULL,candidate_id TEXT NOT NULL,
 status TEXT NOT NULL,expiry TEXT NOT NULL,record TEXT NOT NULL,PRIMARY KEY(tenant,candidate_id));
CREATE TABLE IF NOT EXISTS outbox(tenant TEXT NOT NULL,event_id TEXT NOT NULL,destination TEXT NOT NULL,
 run_id TEXT NOT NULL,seq INTEGER NOT NULL,payload TEXT NOT NULL,status TEXT NOT NULL DEFAULT 'READY', attempts INTEGER NOT NULL DEFAULT 0,
 lease_until TEXT,PRIMARY KEY(tenant,event_id,destination));
CREATE TABLE IF NOT EXISTS projections(tenant TEXT NOT NULL,run_id TEXT NOT NULL,watermark INTEGER NOT NULL,
 state TEXT NOT NULL,updated_at TEXT NOT NULL,PRIMARY KEY(tenant,run_id));
CREATE TABLE IF NOT EXISTS catalog_versions(kind TEXT NOT NULL,id TEXT NOT NULL,version TEXT NOT NULL,
 digest TEXT NOT NULL,record TEXT NOT NULL,enabled INTEGER NOT NULL, PRIMARY KEY(kind,id,version));
CREATE TABLE IF NOT EXISTS model_invocations(tenant TEXT NOT NULL,run_id TEXT NOT NULL,invocation_id TEXT NOT NULL,
 status TEXT NOT NULL,record TEXT NOT NULL, PRIMARY KEY(tenant,invocation_id));
CREATE TABLE IF NOT EXISTS fake_effects(tenant TEXT NOT NULL,idempotency_key TEXT NOT NULL,args_hash TEXT NOT NULL,
 result TEXT NOT NULL,created_at TEXT NOT NULL,PRIMARY KEY(tenant,idempotency_key));
CREATE TABLE IF NOT EXISTS retention_jobs(tenant TEXT NOT NULL,job_id TEXT NOT NULL,target TEXT NOT NULL,status TEXT NOT NULL,record TEXT NOT NULL,PRIMARY KEY(tenant,job_id));
CREATE TABLE IF NOT EXISTS plans(tenant TEXT NOT NULL,run_id TEXT NOT NULL,revision INTEGER NOT NULL,record TEXT NOT NULL,PRIMARY KEY(tenant,run_id,revision));
