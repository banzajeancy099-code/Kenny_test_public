-- Immutable MEGA file catalogue mirrored into staging D1 for the mobile archive browser.
CREATE TABLE IF NOT EXISTS archive_catalogue (
  archive_id TEXT PRIMARY KEY,
  owner_id TEXT NOT NULL,
  report_id TEXT NOT NULL,
  league_key TEXT NOT NULL,
  season TEXT NOT NULL,
  category TEXT NOT NULL,
  file_name TEXT NOT NULL,
  mega_object_ref TEXT NOT NULL,
  size_bytes INTEGER NOT NULL CHECK (size_bytes >= 0),
  sha256 TEXT NOT NULL,
  verified_at INTEGER NOT NULL,
  created_at INTEGER NOT NULL DEFAULT (unixepoch()),
  UNIQUE(owner_id, mega_object_ref, sha256)
);
CREATE INDEX IF NOT EXISTS idx_archive_catalogue_owner_created
  ON archive_catalogue(owner_id, created_at DESC);
CREATE INDEX IF NOT EXISTS idx_archive_catalogue_owner_league_season
  ON archive_catalogue(owner_id, league_key, season, category);
