CREATE TABLE IF NOT EXISTS subruns (
 tenant TEXT NOT NULL, parent_run_id TEXT NOT NULL, parent_task_id TEXT NOT NULL,
 child_run_id TEXT NOT NULL, workflow_digest TEXT NOT NULL, budget TEXT NOT NULL,
 PRIMARY KEY(tenant,parent_run_id,parent_task_id),
 UNIQUE(tenant,child_run_id),
 FOREIGN KEY(tenant,parent_run_id,parent_task_id) REFERENCES tasks(tenant,run_id,task_id),
 FOREIGN KEY(tenant,child_run_id) REFERENCES runs(tenant,run_id)
);
CREATE TABLE IF NOT EXISTS retry_queue (
 tenant TEXT NOT NULL, run_id TEXT NOT NULL, task_id TEXT NOT NULL, due TEXT NOT NULL, reason TEXT NOT NULL,
 PRIMARY KEY(tenant,run_id,task_id),
 FOREIGN KEY(tenant,run_id,task_id) REFERENCES tasks(tenant,run_id,task_id)
);
CREATE TABLE IF NOT EXISTS artifact_reviews (
 tenant TEXT NOT NULL, artifact_id TEXT NOT NULL, version TEXT NOT NULL, review_id TEXT NOT NULL,
 principal TEXT NOT NULL, previous_state TEXT NOT NULL, target_state TEXT NOT NULL, evidence TEXT NOT NULL, ts TEXT NOT NULL,
 PRIMARY KEY(tenant,review_id),
 FOREIGN KEY(tenant,artifact_id,version) REFERENCES artifact_versions(tenant,artifact_id,version)
);
CREATE TABLE IF NOT EXISTS registry_promotions (
 kind TEXT NOT NULL, id TEXT NOT NULL, channel TEXT NOT NULL, version TEXT NOT NULL, digest TEXT NOT NULL,
 previous_version TEXT, revision INTEGER NOT NULL, review_ref TEXT NOT NULL,
 PRIMARY KEY(kind,id,channel)
);
