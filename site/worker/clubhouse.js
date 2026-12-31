import { CLUBHOUSE_HTML, CLUBHOUSE_JS } from "./clubhouse_ui.js";
import { validateOptionalHttpsUrl } from "./validation.js";

const STAGES = new Set(["new", "printing", "finishing", "ready", "shipped", "delivered", "cancelled"]);
const PAYMENT_STATUSES = new Set(["inquiry", "paid", "refunded", "fulfilled"]);
const INQUIRY_STATUSES = new Set(["new", "quoted", "won", "archived"]);
const ORDER_ID_RE = /^[A-Z0-9-]{4,40}$/;
const INQUIRY_ID_RE = /^[A-Z0-9-]{4,40}$/;
const MAX_JSON_BYTES = 16 * 1024;
const JWKS_TTL_MS = 5 * 60 * 1000;

const jwksCache = new Map();

export const CLUBHOUSE_HEADERS = {
  "Content-Security-Policy": [
    "default-src 'self'",
    "script-src 'self'",
    "style-src 'self' 'unsafe-inline'",
    "font-src 'self'",
    "img-src 'self' data:",
    "connect-src 'self'",
    "frame-ancestors 'none'",
    "base-uri 'none'",
    "form-action 'self'",
    "object-src 'none'"
  ].join("; "),
  "X-Frame-Options": "DENY",
  "X-Content-Type-Options": "nosniff",
  "Referrer-Policy": "no-referrer",
  "Permissions-Policy": "camera=(), microphone=(), geolocation=(), interest-cohort=()",
  "Strict-Transport-Security": "max-age=31536000; includeSubDomains",
  "Cache-Control": "no-store",
  "X-Robots-Tag": "noindex, nofollow"
};

function clubhouseJson(data, status = 200) {
  return new Response(JSON.stringify(data), {
    status,
    headers: {
      ...CLUBHOUSE_HEADERS,
      "Content-Type": "application/json; charset=utf-8"
    }
  });
}

function clubhouseForbidden() {
  return new Response("Forbidden", {
    status: 403,
    headers: {
      ...CLUBHOUSE_HEADERS,
      "Content-Type": "text/plain; charset=utf-8"
    }
  });
}

function cleanLine(raw, maxLen) {
  if (typeof raw !== "string") return "";
  return raw.replace(/[\u0000-\u001F\u007F]/g, " ").replace(/\s+/g, " ").trim().slice(0, maxLen);
}

function cleanNotes(raw, maxLen = 2000) {
  if (typeof raw !== "string") return "";
  return raw
    .replace(/\r\n?/g, "\n")
    .replace(/[\u0000-\u0008\u000B\u000C\u000E-\u001F\u007F]/g, "")
    .trim()
    .slice(0, maxLen);
}

function base64UrlToBytes(input) {
  if (typeof input !== "string" || !/^[A-Za-z0-9_-]+$/.test(input)) return null;
  const pad = input.length % 4 === 0 ? "" : "=".repeat(4 - (input.length % 4));
  const b64 = input.replace(/-/g, "+").replace(/_/g, "/") + pad;
  try {
    const bin = atob(b64);
    const out = new Uint8Array(bin.length);
    for (let i = 0; i < bin.length; i++) out[i] = bin.charCodeAt(i);
    return out;
  } catch {
    return null;
  }
}

function readCookie(header, name) {
  if (!header) return "";
  for (const part of header.split(";")) {
    const idx = part.indexOf("=");
    if (idx < 0) continue;
    if (part.slice(0, idx).trim() === name) return part.slice(idx + 1).trim();
  }
  return "";
}

async function fetchAccessKeys(teamDomain, forceRefresh = false) {
  const now = Date.now();
  const cached = jwksCache.get(teamDomain);
  if (!forceRefresh && cached && now - cached.fetchedAtMs < JWKS_TTL_MS) {
    return cached.keys;
  }
  const res = await fetch(`https://${teamDomain}/cdn-cgi/access/certs`, {
    headers: { Accept: "application/json" }
  });
  if (!res.ok) throw new Error(`JWKS fetch failed (${res.status})`);
  const body = await res.json();
  const map = new Map();
  for (const jwk of body?.keys || []) {
    if (jwk?.kty === "RSA" && jwk?.kid) {
      const key = await crypto.subtle.importKey(
        "jwk",
        jwk,
        { name: "RSASSA-PKCS1-v1_5", hash: "SHA-256" },
        false,
        ["verify"]
      );
      map.set(jwk.kid, key);
    }
  }
  jwksCache.set(teamDomain, { fetchedAtMs: now, keys: map });
  return map;
}

function isLocalDevBypass(request, env) {
  if (env?.ENVIRONMENT !== "development") return false;
  if (request.headers.get("CF-Ray")) return false;
  const expected = String(env.DEV_CLUBHOUSE_BYPASS_EMAIL || "").trim().toLowerCase();
  if (!expected) return false;
  const ip = request.headers.get("CF-Connecting-IP");
  if (ip && ip !== "127.0.0.1" && ip !== "::1") return false;
  const provided = String(request.headers.get("X-Dev-Admin-Email") || "").trim().toLowerCase();
  return Boolean(provided && provided === expected);
}

export async function verifyClubhouseRequest(request, env) {
  if (isLocalDevBypass(request, env)) {
    return { ok: true, email: env.DEV_CLUBHOUSE_BYPASS_EMAIL.trim().toLowerCase(), isDevBypass: true };
  }

  const teamDomain = String(env?.CF_ACCESS_TEAM_DOMAIN || "")
    .trim()
    .replace(/^https?:\/\//i, "")
    .replace(/\/+$/, "");
  const expectedAud = String(env?.CF_ACCESS_AUD || "").trim();
  const ownerEmail = String(env?.OWNER_EMAIL || "").trim().toLowerCase();
  if (!teamDomain || !expectedAud || !ownerEmail) return { ok: false };

  const token =
    String(request.headers.get("Cf-Access-Jwt-Assertion") || "").trim() ||
    readCookie(request.headers.get("Cookie"), "CF_Authorization");
  if (!token) return { ok: false };

  const parts = token.split(".");
  if (parts.length !== 3) return { ok: false };
  const [hdrB64, payB64, sigB64] = parts;
  const hdrBytes = base64UrlToBytes(hdrB64);
  const payBytes = base64UrlToBytes(payB64);
  const sigBytes = base64UrlToBytes(sigB64);
  if (!hdrBytes || !payBytes || !sigBytes) return { ok: false };

  let header;
  let payload;
  try {
    header = JSON.parse(new TextDecoder().decode(hdrBytes));
    payload = JSON.parse(new TextDecoder().decode(payBytes));
  } catch {
    return { ok: false };
  }

  if (header?.alg !== "RS256" || !header?.kid) return { ok: false };
  const nowSec = Math.floor(Date.now() / 1000);
  if (typeof payload?.exp !== "number" || payload.exp <= nowSec - 30) return { ok: false };
  if (typeof payload?.nbf === "number" && payload.nbf > nowSec + 30) return { ok: false };
  if (payload?.iss !== `https://${teamDomain}`) return { ok: false };

  const audOk = Array.isArray(payload.aud)
    ? payload.aud.includes(expectedAud)
    : payload.aud === expectedAud;
  if (!audOk) return { ok: false };

  const email = typeof payload.email === "string" ? payload.email.trim().toLowerCase() : "";
  if (!email || email !== ownerEmail) return { ok: false };

  try {
    let keys = await fetchAccessKeys(teamDomain, false);
    let key = keys.get(header.kid);
    if (!key) {
      keys = await fetchAccessKeys(teamDomain, true);
      key = keys.get(header.kid);
    }
    if (!key) return { ok: false };
    const valid = await crypto.subtle.verify(
      "RSASSA-PKCS1-v1_5",
      key,
      sigBytes,
      new TextEncoder().encode(`${hdrB64}.${payB64}`)
    );
    return valid ? { ok: true, email, isDevBypass: false } : { ok: false };
  } catch {
    return { ok: false };
  }
}

function verifyCsrf(request, isDevBypass) {
  const url = new URL(request.url);
  const origin = request.headers.get("Origin");
  const secFetchSite = request.headers.get("Sec-Fetch-Site");

  let originOk = origin === url.origin;
  if (!originOk && isDevBypass && origin) {
    try {
      const o = new URL(origin);
      originOk = o.hostname === "127.0.0.1" || o.hostname === "localhost";
    } catch {
      originOk = false;
    }
  }
  if (!originOk) return false;
  if (isDevBypass && !secFetchSite) return true;
  return secFetchSite === "same-origin";
}

async function readJson(request) {
  const ct = (request.headers.get("Content-Type") || "").toLowerCase();
  if (!ct.includes("application/json")) return null;
  const cl = Number(request.headers.get("Content-Length") || "0");
  if (Number.isFinite(cl) && cl > MAX_JSON_BYTES) return null;
  try {
    const text = await request.text();
    if (text.length > MAX_JSON_BYTES) return null;
    const parsed = JSON.parse(text);
    return parsed && typeof parsed === "object" && !Array.isArray(parsed) ? parsed : null;
  } catch {
    return null;
  }
}

function safeJsonParse(raw, fallback) {
  try {
    return JSON.parse(raw || "");
  } catch {
    return fallback;
  }
}

function formatOrderRow(row) {
  return {
    id: row.id,
    status: row.status,
    fulfillment_stage: row.fulfillment_stage || "new",
    items: safeJsonParse(row.items_json, []),
    subtotal_paise: Number(row.subtotal_paise) || 0,
    shipping_paise: Number(row.shipping_paise) || 0,
    total_paise: Number(row.total_paise) || 0,
    customer_name: row.customer_name || "",
    customer_email: row.customer_email || "",
    customer_phone: row.customer_phone || "",
    address: safeJsonParse(row.shipping_address_json, {}),
    notes: row.notes || "",
    shipping_carrier: row.shipping_carrier || "",
    tracking_number: row.tracking_number || "",
    tracking_url: row.tracking_url || "",
    internal_notes: row.internal_notes || "",
    razorpay_order_id: row.razorpay_order_id || "",
    razorpay_payment_id: row.razorpay_payment_id || "",
    created_at: row.created_at || "",
    paid_at: row.paid_at || "",
    shipped_at: row.shipped_at || "",
    delivered_at: row.delivered_at || "",
    updated_at: row.updated_at || ""
  };
}

function formatInquiryRow(row) {
  return {
    id: row.id,
    type: row.type || "custom",
    status: row.status || "new",
    item_slug: row.item_slug || "",
    name: row.name || "",
    email: row.email || "",
    phone: row.phone || "",
    city: row.city || "",
    state: row.state || "",
    quantity_tier: row.quantity_tier || "",
    budget_range: row.budget_range || "",
    target_date: row.target_date || "",
    brief: row.brief || "",
    reference_url: row.reference_url || "",
    quoted_inr: row.quoted_inr === null || row.quoted_inr === undefined ? null : Number(row.quoted_inr),
    internal_notes: row.internal_notes || "",
    created_at: row.created_at || "",
    updated_at: row.updated_at || ""
  };
}

async function recordAudit(db, actorEmail, action, target, detail) {
  try {
    await db
      .prepare(
        `INSERT INTO clubhouse_audit_log (actor_email, action, target, detail)
         VALUES (?, ?, ?, ?)`
      )
      .bind(actorEmail, action, String(target || "").slice(0, 80), String(detail || "").slice(0, 300))
      .run();
  } catch (err) {
    console.error("[clubhouse] audit insert failed:", err?.message || err);
  }
}

export async function handleClubhouse(request, env, url) {
  const auth = await verifyClubhouseRequest(request, env);
  if (!auth.ok) return clubhouseForbidden();

  const method = request.method.toUpperCase();
  const path = url.pathname.replace(/\/+$/, "") || "/";

  if (method === "GET" && path === "/clubhouse") {
    return new Response(CLUBHOUSE_HTML, {
      status: 200,
      headers: { ...CLUBHOUSE_HEADERS, "Content-Type": "text/html; charset=utf-8" }
    });
  }

  if (method === "GET" && path === "/clubhouse/app.js") {
    return new Response(CLUBHOUSE_JS, {
      status: 200,
      headers: { ...CLUBHOUSE_HEADERS, "Content-Type": "text/javascript; charset=utf-8" }
    });
  }

  if (!path.startsWith("/api/clubhouse/")) {
    return new Response("Not Found", { status: 404, headers: CLUBHOUSE_HEADERS });
  }

  if (!env?.DB) {
    return clubhouseJson({ error: "Database binding unavailable." }, 500);
  }

  if (method === "POST" || method === "PUT" || method === "PATCH" || method === "DELETE") {
    if (!verifyCsrf(request, auth.isDevBypass)) {
      return clubhouseJson({ error: "CSRF check failed." }, 403);
    }
  }

  if (method === "GET" && path === "/api/clubhouse/overview") {
    try {
      const [ordersRes, inquiriesRes, auditRes] = await Promise.all([
        env.DB.prepare("SELECT * FROM orders ORDER BY created_at DESC LIMIT 300").all(),
        env.DB.prepare("SELECT * FROM inquiries ORDER BY created_at DESC LIMIT 200").all(),
        env.DB.prepare("SELECT * FROM clubhouse_audit_log ORDER BY id DESC LIMIT 150").all()
      ]);

      const orders = (ordersRes.results || []).map(formatOrderRow);
      const inquiries = (inquiriesRes.results || []).map(formatInquiryRow);
      const audit = auditRes.results || [];

      const sevenDaysAgo = Date.now() - 7 * 24 * 3600 * 1000;
      const openStages = new Set(["new", "printing", "finishing", "ready"]);
      let openOrders = 0;
      let printingOrders = 0;
      let shipped7d = 0;
      let openValuePaise = 0;
      for (const o of orders) {
        if (openStages.has(o.fulfillment_stage)) {
          openOrders++;
          openValuePaise += o.total_paise;
        }
        if (o.fulfillment_stage === "printing") printingOrders++;
        if (o.shipped_at && Date.parse(o.shipped_at) >= sevenDaysAgo) shipped7d++;
      }
      const openInquiries = inquiries.filter((q) => q.status === "new" || q.status === "quoted").length;

      return clubhouseJson({
        actor: auth.email,
        stats: { openOrders, printingOrders, shipped7d, openValuePaise, openInquiries },
        orders,
        inquiries,
        audit
      });
    } catch (err) {
      const msg = String(err?.message || err);
      if (/no such (column|table)/i.test(msg)) {
        return clubhouseJson(
          { error: "Database schema missing Clubhouse migration (run npm run db:migrate:remote)." },
          503
        );
      }
      console.error("[clubhouse] overview query failed:", msg);
      return clubhouseJson({ error: "Failed to load overview." }, 500);
    }
  }

  const orderMatch = /^\/api\/clubhouse\/orders\/([^/]+)$/.exec(path);
  if (orderMatch && method === "PATCH") {
    const orderId = decodeURIComponent(orderMatch[1]).toUpperCase();
    if (!ORDER_ID_RE.test(orderId)) return clubhouseJson({ error: "Invalid order ID." }, 400);

    const body = await readJson(request);
    if (!body) return clubhouseJson({ error: "Invalid JSON body." }, 400);

    const existing = await env.DB.prepare("SELECT * FROM orders WHERE id = ?").bind(orderId).first();
    if (!existing) return clubhouseJson({ error: "Order not found." }, 404);

    const sets = [];
    const binds = [];
    const changes = [];
    const nowIso = new Date().toISOString();

    if (body.fulfillment_stage !== undefined) {
      const stage = String(body.fulfillment_stage || "").trim().toLowerCase();
      if (!STAGES.has(stage)) return clubhouseJson({ error: "Invalid fulfillment stage." }, 400);
      if (stage !== existing.fulfillment_stage) {
        sets.push("fulfillment_stage = ?");
        binds.push(stage);
        changes.push(`stage: ${existing.fulfillment_stage || "new"} -> ${stage}`);
      }
      if (stage === "shipped" && !existing.shipped_at) {
        sets.push("shipped_at = ?");
        binds.push(nowIso);
      }
      if (stage === "delivered") {
        if (!existing.shipped_at) {
          sets.push("shipped_at = ?");
          binds.push(nowIso);
        }
        if (!existing.delivered_at) {
          sets.push("delivered_at = ?");
          binds.push(nowIso);
        }
      }
    }

    if (body.status !== undefined) {
      const status = String(body.status || "").trim().toLowerCase();
      if (!PAYMENT_STATUSES.has(status)) return clubhouseJson({ error: "Invalid payment status." }, 400);
      if (status !== existing.status) {
        sets.push("status = ?");
        binds.push(status);
        changes.push(`payment: ${existing.status} -> ${status}`);
        if (status === "paid" && !existing.paid_at) {
          sets.push("paid_at = ?");
          binds.push(nowIso);
        }
      }
    }

    if (body.shipping_carrier !== undefined) {
      const carrier = cleanLine(body.shipping_carrier, 60);
      if (carrier !== (existing.shipping_carrier || "")) {
        sets.push("shipping_carrier = ?");
        binds.push(carrier);
        changes.push(`carrier: ${carrier || "(cleared)"}`);
      }
    }

    if (body.tracking_number !== undefined) {
      const tracking = cleanLine(body.tracking_number, 80);
      if (tracking !== (existing.tracking_number || "")) {
        sets.push("tracking_number = ?");
        binds.push(tracking);
        changes.push(`tracking: ${tracking || "(cleared)"}`);
      }
    }

    if (body.tracking_url !== undefined) {
      const rawUrl = String(body.tracking_url || "").trim();
      const check = validateOptionalHttpsUrl(rawUrl);
      if (!check.ok) return clubhouseJson({ error: `Tracking URL: ${check.error}` }, 400);
      if (check.value !== (existing.tracking_url || "")) {
        sets.push("tracking_url = ?");
        binds.push(check.value);
        changes.push(check.value ? "tracking_url updated" : "tracking_url cleared");
      }
    }

    if (body.internal_notes !== undefined) {
      const notes = cleanNotes(body.internal_notes, 2000);
      if (notes !== (existing.internal_notes || "")) {
        sets.push("internal_notes = ?");
        binds.push(notes);
        changes.push("notes updated");
      }
    }

    if (sets.length > 0) {
      sets.push("updated_at = ?");
      binds.push(nowIso, orderId);
      await env.DB.prepare(`UPDATE orders SET ${sets.join(", ")} WHERE id = ?`).bind(...binds).run();
      await recordAudit(env.DB, auth.email, "order_updated", orderId, changes.join("; "));
    }

    const updated = await env.DB.prepare("SELECT * FROM orders WHERE id = ?").bind(orderId).first();
    return clubhouseJson({ ok: true, order: formatOrderRow(updated) });
  }

  const inqMatch = /^\/api\/clubhouse\/inquiries\/([^/]+)$/.exec(path);
  if (inqMatch && method === "PATCH") {
    const inqId = decodeURIComponent(inqMatch[1]).toUpperCase();
    if (!INQUIRY_ID_RE.test(inqId)) return clubhouseJson({ error: "Invalid inquiry ID." }, 400);

    const body = await readJson(request);
    if (!body) return clubhouseJson({ error: "Invalid JSON body." }, 400);

    const existing = await env.DB.prepare("SELECT * FROM inquiries WHERE id = ?").bind(inqId).first();
    if (!existing) return clubhouseJson({ error: "Inquiry not found." }, 404);

    const sets = [];
    const binds = [];
    const changes = [];
    const nowIso = new Date().toISOString();

    if (body.status !== undefined) {
      const st = String(body.status || "").trim().toLowerCase();
      if (!INQUIRY_STATUSES.has(st)) return clubhouseJson({ error: "Invalid inquiry status." }, 400);
      if (st !== (existing.status || "new")) {
        sets.push("status = ?");
        binds.push(st);
        changes.push(`status: ${existing.status || "new"} -> ${st}`);
      }
    }

    if (body.quoted_inr !== undefined) {
      let quoted = null;
      if (body.quoted_inr !== null && body.quoted_inr !== "") {
        const n = Number(body.quoted_inr);
        if (!Number.isFinite(n) || n < 0 || n > 10_000_000) {
          return clubhouseJson({ error: "Invalid quoted_inr amount." }, 400);
        }
        quoted = Math.round(n);
      }
      if (quoted !== (existing.quoted_inr ?? null)) {
        sets.push("quoted_inr = ?");
        binds.push(quoted);
        changes.push(`quote: ${quoted === null ? "(cleared)" : `INR ${quoted}`}`);
      }
    }

    if (body.internal_notes !== undefined) {
      const notes = cleanNotes(body.internal_notes, 2000);
      if (notes !== (existing.internal_notes || "")) {
        sets.push("internal_notes = ?");
        binds.push(notes);
        changes.push("notes updated");
      }
    }

    if (sets.length > 0) {
      sets.push("updated_at = ?");
      binds.push(nowIso, inqId);
      await env.DB.prepare(`UPDATE inquiries SET ${sets.join(", ")} WHERE id = ?`).bind(...binds).run();
      await recordAudit(env.DB, auth.email, "inquiry_updated", inqId, changes.join("; "));
    }

    const updated = await env.DB.prepare("SELECT * FROM inquiries WHERE id = ?").bind(inqId).first();
    return clubhouseJson({ ok: true, inquiry: formatInquiryRow(updated) });
  }

  return clubhouseJson({ error: "Not found." }, 404);
}
