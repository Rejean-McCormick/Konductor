CREATE TABLE IF NOT EXISTS runtime_records(
 tenant TEXT NOT NULL, kind TEXT NOT NULL, id TEXT NOT NULL, version TEXT NOT NULL,
 digest TEXT NOT NULL, owner TEXT NOT NULL, run_id TEXT, record TEXT NOT NULL,
 PRIMARY KEY(tenant,kind,id,version)
);
CREATE TABLE IF NOT EXISTS journal_reductions(
 tenant TEXT NOT NULL, run_id TEXT NOT NULL, seq INTEGER NOT NULL,
 reducer_version TEXT NOT NULL, previous_hash TEXT, operations TEXT NOT NULL, result_hash TEXT NOT NULL,
 PRIMARY KEY(tenant,run_id,seq), FOREIGN KEY(tenant,run_id,seq) REFERENCES journal(tenant,run_id,seq)
);
CREATE TABLE IF NOT EXISTS transition_audit(
 tenant TEXT NOT NULL, run_id TEXT NOT NULL, change_id TEXT NOT NULL,
 kind TEXT NOT NULL, resource_id TEXT NOT NULL, previous_status TEXT NOT NULL,target_status TEXT NOT NULL,
 guard TEXT NOT NULL, created_at TEXT NOT NULL, PRIMARY KEY(tenant,change_id)
);
CREATE TABLE IF NOT EXISTS channel_writers(
 tenant TEXT NOT NULL,run_id TEXT NOT NULL,channel TEXT NOT NULL,writer TEXT NOT NULL,
 PRIMARY KEY(tenant,run_id,channel)
);
CREATE TABLE IF NOT EXISTS event_inbox(
 tenant TEXT NOT NULL,consumer TEXT NOT NULL,event_id TEXT NOT NULL,run_id TEXT NOT NULL,seq INTEGER NOT NULL,
 payload_digest TEXT NOT NULL,received_at TEXT NOT NULL,
 PRIMARY KEY(tenant,consumer,event_id)
);
CREATE TABLE IF NOT EXISTS proposal_ledger(
 tenant TEXT NOT NULL,run_id TEXT NOT NULL,proposal_id TEXT NOT NULL,task_id TEXT NOT NULL,
 record TEXT NOT NULL,status TEXT NOT NULL,decision TEXT NOT NULL,
 PRIMARY KEY(tenant,proposal_id)
);
CREATE TABLE IF NOT EXISTS compensation_links(
 tenant TEXT NOT NULL,original_operation TEXT NOT NULL,compensation_run TEXT NOT NULL,
 owner TEXT NOT NULL,created_at TEXT NOT NULL,
 PRIMARY KEY(tenant,original_operation), UNIQUE(tenant,compensation_run)
);
CREATE TABLE IF NOT EXISTS experience_index(
 tenant TEXT NOT NULL,owner TEXT NOT NULL,experience_id TEXT NOT NULL,version TEXT NOT NULL,
 record TEXT NOT NULL,digest TEXT NOT NULL,status TEXT NOT NULL,expires_at TEXT NOT NULL,
 PRIMARY KEY(tenant,experience_id,version)
);
CREATE TABLE IF NOT EXISTS retrieval_terms(
 tenant TEXT NOT NULL,owner TEXT NOT NULL,kind TEXT NOT NULL,item_id TEXT NOT NULL,version TEXT NOT NULL,term TEXT NOT NULL,weight INTEGER NOT NULL,
 PRIMARY KEY(tenant,owner,kind,item_id,version,term)
);
CREATE INDEX IF NOT EXISTS retrieval_lookup ON retrieval_terms(tenant,owner,term);
CREATE TABLE IF NOT EXISTS tenant_limits(
 tenant TEXT PRIMARY KEY,active_runs INTEGER NOT NULL,active_attempts INTEGER NOT NULL,
 max_storage_bytes BIGINT NOT NULL,cell_id TEXT NOT NULL,region TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS deployment_bindings(
 tenant TEXT NOT NULL,run_id TEXT NOT NULL,cell_id TEXT NOT NULL,runtime_version TEXT NOT NULL,config_hash TEXT NOT NULL,
 PRIMARY KEY(tenant,run_id)
);
CREATE TABLE IF NOT EXISTS retention_manifest(
 tenant TEXT NOT NULL, job_id TEXT NOT NULL,record TEXT NOT NULL,digest TEXT NOT NULL,
 PRIMARY KEY(tenant,job_id)
);
CREATE TABLE IF NOT EXISTS repair_links(
 tenant TEXT NOT NULL,source_run TEXT NOT NULL,repair_run TEXT NOT NULL,owner TEXT NOT NULL,
 defect_digest TEXT NOT NULL,record TEXT NOT NULL,PRIMARY KEY(tenant,source_run),UNIQUE(tenant,repair_run)
);
