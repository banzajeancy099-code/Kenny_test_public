-- Kenny Browser control-plane schema (D1 / SQLite)
-- Apply with: wrangler d1 migrations apply <DATABASE_NAME>
-- No Bzzoiro tables, routes, or credentials are used.

CREATE TABLE IF NOT EXISTS device_tokens (
  device_id TEXT NOT NULL,
  owner_id TEXT NOT NULL,
  token_hash TEXT NOT NULL UNIQUE,
  expires_at INTEGER NOT NULL,
  revoked_at INTEGER,
  capabilities_json TEXT NOT NULL DEFAULT '[]',
  created_at INTEGER NOT NULL DEFAULT (unixepoch()),
  PRIMARY KEY (device_id, token_hash)
);
CREATE INDEX IF NOT EXISTS idx_device_tokens_owner ON device_tokens(owner_id);

CREATE TABLE IF NOT EXISTS tasks (
  id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  state TEXT NOT NULL CHECK (state IN (
    'QUEUED','DISPATCHING','RUNNER_STARTING','RESTORING_PROFILE','RUNNING',
    'WAITING_NETWORK','PAUSED_FOR_CAPTCHA','WAITING_FOR_USER','RESUMING',
    'UPLOADING_TO_MEGA','VERIFYING_MEGA','COMPLETED','RETRY_WAIT',
    'INTERRUPTED','EXPIRED','CANCELLED','FAILED'
  )),
  site_origin TEXT,
  safe_error_code TEXT,
  created_at INTEGER NOT NULL DEFAULT (unixepoch()),
  updated_at INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE INDEX IF NOT EXISTS idx_tasks_owner_state ON tasks(owner_id, state);
CREATE INDEX IF NOT EXISTS idx_tasks_owner_created ON tasks(owner_id, created_at DESC);

CREATE TABLE IF NOT EXISTS interventions (
  id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  state TEXT NOT NULL CHECK (state IN ('PENDING','ACTIVE','CLEARED','CANCELLED','EXPIRED')),
  site_origin TEXT,
  safe_page_title TEXT,
  browser_live INTEGER NOT NULL DEFAULT 0 CHECK (browser_live IN (0,1)),
  created_at INTEGER NOT NULL DEFAULT (unixepoch()),
  expires_at INTEGER NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_interventions_task_state ON interventions(task_id, state);

CREATE TABLE IF NOT EXISTS archives (
  id TEXT PRIMARY KEY,
  task_id TEXT NOT NULL REFERENCES tasks(id) ON DELETE CASCADE,
  file_name TEXT NOT NULL,
  mega_object_ref TEXT NOT NULL,
  size_bytes INTEGER NOT NULL CHECK (size_bytes >= 0),
  sha256 TEXT,
  verified_at INTEGER,
  created_at INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE INDEX IF NOT EXISTS idx_archives_task_verified ON archives(task_id, verified_at);

-- One-time device enrollment gate. The raw bootstrap secret lives only as a Worker secret.
CREATE TABLE IF NOT EXISTS bootstrap_state (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  used_at INTEGER
);
INSERT OR IGNORE INTO bootstrap_state (id, used_at) VALUES (1, NULL);
