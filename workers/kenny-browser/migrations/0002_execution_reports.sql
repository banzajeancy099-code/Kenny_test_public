-- Durable, metadata-only execution reports relayed from trusted ephemeral runners.
-- Report payloads must not contain credentials, cookies, page contents or downloaded file bodies.
CREATE TABLE IF NOT EXISTS execution_reports (
  report_id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  workflow_name TEXT NOT NULL,
  run_id INTEGER NOT NULL,
  run_attempt INTEGER NOT NULL DEFAULT 1,
  status TEXT NOT NULL CHECK (status IN ('COMPLETED','PARTIAL','FAILED')),
  mega_root TEXT NOT NULL,
  file_count INTEGER NOT NULL CHECK (file_count >= 0),
  report_json TEXT NOT NULL,
  created_at INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE INDEX IF NOT EXISTS idx_execution_reports_owner_created
  ON execution_reports(owner_id, created_at DESC);
