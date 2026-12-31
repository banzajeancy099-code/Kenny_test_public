/**
 * Kenny Browser control-plane API.
 * Dedicated Kenny Browser control plane; no third-party sports proxy dependency.
 *
 * Required Cloudflare binding:
 *   DB: D1 database containing migrations/0001_kenny_browser.sql
 * Optional variable:
 *   ALLOWED_ORIGINS: comma-separated exact HTTPS origins for the Android/Web clients.
 *
 * Device tokens are opaque, short-lived bearer tokens. Store only SHA-256 hashes in D1.
 * MEGA transfers run from the trusted task runner; this Worker stores metadata only.
 */

const JSON_HEADERS = { "content-type": "application/json; charset=utf-8", "cache-control": "no-store" };
const MAX_PAGE_SIZE = 100;

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = request.headers.get("Origin") || "";
    const cors = corsHeaders(origin, env.ALLOWED_ORIGINS || "");

    if (request.method === "OPTIONS") {
      if (!cors["Access-Control-Allow-Origin"]) return new Response(null, { status: 403 });
      return new Response(null, { status: 204, headers: cors });
    }

    try {
      if (url.pathname === "/health" && request.method === "GET") {
        return json({ ok: true, service: env.KENNY_SERVICE_NAME || "kenny-browser-api", version: 1 }, 200, cors);
      }

      if (!url.pathname.startsWith("/v1/")) {
        return json({ ok: false, error: "route_not_found" }, 404, cors);
      }
      if (!env.DB) return json({ ok: false, error: "service_not_configured" }, 503, cors);

      if (url.pathname === "/v1/admin/bootstrap-device" && request.method === "POST") {
        return bootstrapDevice(request, env, cors);
      }
      if (url.pathname === "/v1/admin/reauthorize-device" && request.method === "POST") {
        return reauthorizeDevice(request, env, cors);
      }

      if (url.pathname === "/v1/runner/reports" && request.method === "POST") {
        return ingestRunnerReport(request, env, cors);
      }

      const auth = await authenticate(request, env.DB);
      if (!auth.ok) return json({ ok: false, error: auth.error }, auth.status, cors);

      if (url.pathname === "/v1/mobile/dashboard" && request.method === "GET") {
        requireCapability(auth.device, "dashboard:read");
        const row = await env.DB.prepare(`
          SELECT
            (SELECT COUNT(*) FROM archive_catalogue WHERE owner_id=?) AS archiveCount,
            (SELECT COUNT(*) FROM tasks WHERE owner_id=? AND state IN ('RUNNER_STARTING','RESTORING_PROFILE','RUNNING','WAITING_NETWORK','PAUSED_FOR_CAPTCHA','WAITING_FOR_USER','RESUMING','UPLOADING_TO_MEGA','VERIFYING_MEGA')) AS runningCount,
            (SELECT COUNT(*) FROM tasks WHERE owner_id=? AND state IN ('QUEUED','DISPATCHING','RETRY_WAIT')) AS queuedCount,
            (SELECT COUNT(*) FROM tasks WHERE owner_id=? AND state='FAILED') AS failedCount,
            (SELECT COUNT(*) FROM interventions i JOIN tasks t ON t.id=i.task_id WHERE t.owner_id=? AND i.state='PENDING' AND i.expires_at > unixepoch()) AS pendingCaptchaCount
        `).bind(auth.device.owner_id, auth.device.owner_id, auth.device.owner_id, auth.device.owner_id, auth.device.owner_id).first();

        const data = {
          archiveCount: Number(row?.archiveCount ?? 0),
          runningCount: Number(row?.runningCount ?? 0),
          queuedCount: Number(row?.queuedCount ?? 0),
          failedCount: Number(row?.failedCount ?? 0),
          pendingCaptchaCount: Number(row?.pendingCaptchaCount ?? 0)
        };
        return json({ ok: true, data }, 200, cors);
      }

      if (url.pathname === "/v1/mobile/tasks" && request.method === "GET") {
        requireCapability(auth.device, "tasks:read");
        return listRows(env.DB, `
          SELECT id, state, site_origin, created_at, updated_at, safe_error_code
          FROM tasks WHERE owner_id=? ORDER BY created_at DESC, id DESC LIMIT ?
        `, auth.device.owner_id, url, cors);
      }

      if (url.pathname === "/v1/mobile/interventions" && request.method === "GET") {
        requireCapability(auth.device, "interventions:read");
        return listRows(env.DB, `
          SELECT i.id, i.task_id, i.state, i.created_at, i.expires_at, i.site_origin,
                 i.safe_page_title, i.browser_live
          FROM interventions i JOIN tasks t ON t.id=i.task_id
          WHERE t.owner_id=? ORDER BY i.created_at DESC, i.id DESC LIMIT ?
        `, auth.device.owner_id, url, cors);
      }

      if (url.pathname === "/v1/mobile/archives" && request.method === "GET") {
        requireCapability(auth.device, "archives:read");
        return listRows(env.DB, `
          SELECT archive_id AS id, report_id, league_key, season, category, file_name,
                 mega_object_ref, size_bytes, sha256, verified_at, created_at
          FROM archive_catalogue
          WHERE owner_id=? ORDER BY league_key ASC, season ASC, category ASC, file_name ASC LIMIT ?
        `, auth.device.owner_id, url, cors);
      }

      if (url.pathname === "/v1/mobile/reports" && request.method === "GET") {
        requireCapability(auth.device, "archives:read");
        return listRows(env.DB, `
          SELECT report_id, workflow_name, run_id, run_attempt, status, mega_root,
                 file_count, report_json, created_at
          FROM execution_reports WHERE owner_id=?
          ORDER BY created_at DESC, report_id DESC LIMIT ?
        `, auth.device.owner_id, url, cors);
      }

      return json({ ok: false, error: "route_not_found" }, 404, cors);
    } catch (error) {
      if (error instanceof ApiError) return json({ ok: false, error: error.code }, error.status, cors);
      return json({ ok: false, error: "internal_error" }, 500, cors);
    }
  }
};

async function ingestRunnerReport(request, env, cors) {
  if (!env.KENNY_RUNNER_REPORT_SECRET || !env.KENNY_OWNER_ID) {
    return json({ ok: false, error: "runner_report_not_configured" }, 503, cors);
  }
  const header = request.headers.get("Authorization") || "";
  const match = /^Bearer ([A-Za-z0-9._~-]{32,512})$/.exec(header);
  if (!match || !constantTimeEqual(
    await sha256Hex(match[1]),
    await sha256Hex(env.KENNY_RUNNER_REPORT_SECRET)
  )) {
    return json({ ok: false, error: "runner_report_unauthorized" }, 401, cors);
  }

  const declaredLength = Number(request.headers.get("Content-Length") || 0);
  if (declaredLength > 65536) return json({ ok: false, error: "report_too_large" }, 413, cors);

  let body;
  try { body = await request.json(); } catch {
    return json({ ok: false, error: "invalid_json" }, 400, cors);
  }
  const reportId = typeof body?.reportId === "string" ? body.reportId.trim().slice(0, 128) : "";
  const workflowName = typeof body?.workflowName === "string" ? body.workflowName.trim().slice(0, 128) : "";
  const runId = Number(body?.runId);
  const runAttempt = Number(body?.runAttempt || 1);
  const status = body?.status;
  const megaRoot = typeof body?.megaRoot === "string" ? body.megaRoot.slice(0, 512) : "";
  const fileCount = Number(body?.fileCount);
  if (!reportId || !workflowName || !Number.isSafeInteger(runId) || runId <= 0 ||
      !Number.isSafeInteger(runAttempt) || runAttempt <= 0 ||
      !["COMPLETED", "PARTIAL", "FAILED"].includes(status) ||
      !Number.isSafeInteger(fileCount) || fileCount < 0 || !megaRoot.startsWith("/Kenny-Archives")) {
    return json({ ok: false, error: "invalid_report_fields" }, 400, cors);
  }

  const archiveFiles = Array.isArray(body?.archiveFiles) ? body.archiveFiles : [];
  if (archiveFiles.length > 90) return json({ ok: false, error: "too_many_archive_files" }, 413, cors);
  const seenArchiveKeys = new Set();
  for (const item of archiveFiles) {
    const leagueKey = typeof item?.leagueKey === "string" ? item.leagueKey : "";
    const season = typeof item?.season === "string" ? item.season : "";
    const category = typeof item?.category === "string" ? item.category : "";
    const fileName = typeof item?.fileName === "string" ? item.fileName : "";
    const objectRef = typeof item?.megaObjectRef === "string" ? item.megaObjectRef : "";
    const sizeBytes = Number(item?.sizeBytes);
    const sha256 = typeof item?.sha256 === "string" ? item.sha256 : "";
    if (!leagueKey || !season || !category || !fileName ||
        !objectRef.startsWith("/Kenny-Archives/") || objectRef.includes("..") ||
        !Number.isSafeInteger(sizeBytes) || sizeBytes < 0 || !/^[a-f0-9]{64}$/i.test(sha256)) {
      return json({ ok: false, error: "invalid_archive_catalogue_entry" }, 400, cors);
    }
    const key = objectRef + "|" + sha256.toLowerCase();
    if (seenArchiveKeys.has(key)) return json({ ok: false, error: "duplicate_archive_catalogue_entry" }, 400, cors);
    seenArchiveKeys.add(key);
  }

  const reportJson = JSON.stringify(body);
  if (new TextEncoder().encode(reportJson).length > 65536) {
    return json({ ok: false, error: "report_too_large" }, 413, cors);
  }
  const statements = [env.DB.prepare(`
    INSERT INTO execution_reports
      (report_id, owner_id, workflow_name, run_id, run_attempt, status, mega_root, file_count, report_json)
    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    ON CONFLICT(report_id) DO UPDATE SET
      workflow_name=excluded.workflow_name, run_id=excluded.run_id,
      run_attempt=excluded.run_attempt, status=excluded.status,
      mega_root=excluded.mega_root, file_count=excluded.file_count,
      report_json=excluded.report_json, created_at=unixepoch()
    WHERE execution_reports.owner_id=excluded.owner_id
  `).bind(reportId, env.KENNY_OWNER_ID, workflowName, runId, runAttempt, status, megaRoot, fileCount, reportJson)];
  for (let index = 0; index < archiveFiles.length; index++) {
    const item = archiveFiles[index];
    const archiveId = `${reportId}-${index + 1}`;
    statements.push(env.DB.prepare(`
      INSERT INTO archive_catalogue
        (archive_id, owner_id, report_id, league_key, season, category, file_name,
         mega_object_ref, size_bytes, sha256, verified_at)
      VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, unixepoch())
      ON CONFLICT(owner_id, mega_object_ref, sha256) DO UPDATE SET
        report_id=excluded.report_id, league_key=excluded.league_key, season=excluded.season,
        category=excluded.category, file_name=excluded.file_name, size_bytes=excluded.size_bytes,
        verified_at=unixepoch()
    `).bind(archiveId, env.KENNY_OWNER_ID, reportId, item.leagueKey, item.season,
      item.category, item.fileName, item.megaObjectRef, Number(item.sizeBytes), item.sha256.toLowerCase()));
  }
  await env.DB.batch(statements);

  return json({ ok: true, reportId, stored: true, archiveFilesStored: archiveFiles.length }, 201, cors);
}

async function authenticate(request, db) {
  const header = request.headers.get("Authorization") || "";
  const match = /^Bearer ([A-Za-z0-9._~-]{24,512})$/.exec(header);
  if (!match) return { ok: false, status: 401, error: "device_authorization_required" };

  const tokenHash = await sha256Hex(match[1]);
  const device = await db.prepare(`
    SELECT device_id, owner_id, expires_at, revoked_at, capabilities_json
    FROM device_tokens WHERE token_hash=?
  `).bind(tokenHash).first();

  if (!device || device.revoked_at || Number(device.expires_at) <= Math.floor(Date.now() / 1000)) {
    return { ok: false, status: 401, error: "device_token_invalid_or_expired" };
  }
  return { ok: true, device };
}

function requireCapability(device, capability) {
  let capabilities = [];
  try { capabilities = JSON.parse(device.capabilities_json || "[]"); } catch {}
  if (!Array.isArray(capabilities) || !capabilities.includes(capability)) {
    throw new ApiError(403, "device_capability_required");
  }
}

async function listRows(db, sql, ownerId, url, cors) {
  const rawLimit = Number(url.searchParams.get("limit") || 50);
  const rawOffset = Number(url.searchParams.get("offset") || 0);
  const limit = Number.isInteger(rawLimit) ? Math.max(1, Math.min(MAX_PAGE_SIZE, rawLimit)) : 50;
  const offset = Number.isInteger(rawOffset) ? Math.max(0, Math.min(1_000_000, rawOffset)) : 0;
  const result = await db.prepare(sql + " OFFSET ?").bind(ownerId, limit, offset).all();
  return json({ ok: true, data: result.results || [] }, 200, cors);
}

function corsHeaders(origin, configured) {
  const allowed = configured.split(",").map(v => v.trim()).filter(Boolean);
  const headers = { "Vary": "Origin", "Access-Control-Allow-Methods": "GET, POST, OPTIONS", "Access-Control-Allow-Headers": "Authorization, Content-Type, X-Kenny-Bootstrap, X-Kenny-Reauthorization", "Access-Control-Max-Age": "600" };
  if (origin && allowed.includes(origin)) headers["Access-Control-Allow-Origin"] = origin;
  return headers;
}

function json(body, status = 200, extraHeaders = {}) {
  return new Response(JSON.stringify(body), { status, headers: { ...JSON_HEADERS, ...extraHeaders } });
}

async function sha256Hex(value) {
  const digest = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(value));
  return [...new Uint8Array(digest)].map(b => b.toString(16).padStart(2, "0")).join("");
}


async function bootstrapDevice(request, env, cors) {
  if (!env.DEVICE_BOOTSTRAP_SECRET || !env.KENNY_OWNER_ID) {
    return json({ ok: false, error: "bootstrap_not_configured" }, 503, cors);
  }
  const supplied = request.headers.get("X-Kenny-Bootstrap") || "";
  if (!constantTimeEqual(await sha256Hex(supplied), await sha256Hex(env.DEVICE_BOOTSTRAP_SECRET))) {
    return json({ ok: false, error: "bootstrap_authorization_failed" }, 401, cors);
  }

  let body;
  try { body = await request.json(); } catch {
    return json({ ok: false, error: "invalid_json" }, 400, cors);
  }
  const deviceName = typeof body?.deviceName === "string" ? body.deviceName.trim().slice(0, 64) : "";
  const deviceId = crypto.randomUUID();
  const raw = new Uint8Array(32);
  crypto.getRandomValues(raw);
  const token = base64Url(raw);
  const tokenHash = await sha256Hex(token);
  const expiresAt = Math.floor(Date.now() / 1000) + 30 * 24 * 60 * 60;
  const capabilities = ["dashboard:read", "tasks:read", "interventions:read", "archives:read", "reports:read"];

  // D1 batch is transactional: only one request can claim the one-time slot and insert a token.
  const results = await env.DB.batch([
    env.DB.prepare(`
      INSERT INTO device_tokens (device_id, owner_id, token_hash, expires_at, capabilities_json)
      SELECT ?, ?, ?, ?, ?
      WHERE EXISTS (SELECT 1 FROM bootstrap_state WHERE id=1 AND used_at IS NULL)
    `).bind(deviceId, env.KENNY_OWNER_ID, tokenHash, expiresAt, JSON.stringify(capabilities)),
    env.DB.prepare(
      "UPDATE bootstrap_state SET used_at=unixepoch() WHERE id=1 AND used_at IS NULL"
    )
  ]);
  if (Number(results?.[0]?.meta?.changes || 0) !== 1 || Number(results?.[1]?.meta?.changes || 0) !== 1) {
    return json({ ok: false, error: "bootstrap_already_used" }, 409, cors);
  }

  // The raw token is returned once and is never written to storage or logs.
  return json({
    ok: true,
    device: { id: deviceId, name: deviceName || "Kenny Android", expiresAt },
    token,
    tokenType: "Bearer",
    capabilities
  }, 201, cors);
}

async function reauthorizeDevice(request, env, cors) {
  if (!env.DEVICE_REAUTHORIZATION_SECRET || !env.KENNY_OWNER_ID) {
    return json({ ok: false, error: "reauthorization_not_configured" }, 503, cors);
  }
  const supplied = request.headers.get("X-Kenny-Reauthorization") || "";
  if (!constantTimeEqual(await sha256Hex(supplied), await sha256Hex(env.DEVICE_REAUTHORIZATION_SECRET))) {
    return json({ ok: false, error: "reauthorization_failed" }, 401, cors);
  }
  let body;
  try { body = await request.json(); } catch {
    return json({ ok: false, error: "invalid_json" }, 400, cors);
  }
  const deviceName = typeof body?.deviceName === "string" ? body.deviceName.trim().slice(0, 64) : "";
  if (!deviceName) return json({ ok: false, error: "device_name_required" }, 400, cors);
  const deviceId = crypto.randomUUID();
  const raw = new Uint8Array(32);
  crypto.getRandomValues(raw);
  const token = base64Url(raw);
  const tokenHash = await sha256Hex(token);
  const expiresAt = Math.floor(Date.now() / 1000) + 30 * 24 * 60 * 60;
  const capabilities = ["dashboard:read", "tasks:read", "interventions:read", "archives:read", "reports:read"];
  await env.DB.prepare("INSERT INTO device_tokens (device_id, owner_id, token_hash, expires_at, capabilities_json) VALUES (?, ?, ?, ?, ?)")
    .bind(deviceId, env.KENNY_OWNER_ID, tokenHash, expiresAt, JSON.stringify(capabilities)).run();
  return json({ ok: true, device: { id: deviceId, name: deviceName, expiresAt }, token, tokenType: "Bearer", capabilities }, 201, cors);
}

function constantTimeEqual(a, b) {
  if (a.length !== b.length) return false;
  let diff = 0;
  for (let i = 0; i < a.length; i++) diff |= a.charCodeAt(i) ^ b.charCodeAt(i);
  return diff === 0;
}

function base64Url(bytes) {
  let binary = "";
  for (const byte of bytes) binary += String.fromCharCode(byte);
  return btoa(binary).replace(/\+/g, "-").replace(/\//g, "_").replace(/=+$/g, "");
}

class ApiError extends Error {
  constructor(status, code) { super(code); this.status = status; this.code = code; }
}
