import {
  buildPublicCatalog,
  buildRemainingSlotsMap,
  getCatalogArray,
  getCatalogMap,
  getConfig,
  getLinesArray,
  getLinesMap,
  getPublicConfig,
  getWeeklyUsedSlots,
  getWorkshopsArray
} from "./catalog.js";
import { handleClubhouse } from "./clubhouse.js";
import { sendInquiryAlert, sendOrderEmails } from "./email.js";
import { createRazorpayOrder, verifyCheckoutSignature, verifyWebhookSignature } from "./razorpay.js";
import { verifyTurnstile } from "./turnstile.js";
import {
  INDIAN_STATES,
  parseJsonBody,
  sanitizeText,
  validateInquiryPayload,
  validateOrderPayload
} from "./validation.js";

export const CSP_POLICY = [
  "default-src 'self'",
  "script-src 'self' https://checkout.razorpay.com https://challenges.cloudflare.com",
  "style-src 'self' 'unsafe-inline'",
  "font-src 'self'",
  "img-src 'self' data: https://*.razorpay.com",
  "frame-src https://api.razorpay.com https://checkout.razorpay.com https://challenges.cloudflare.com",
  "connect-src 'self' https://lumberjack.razorpay.com https://api.razorpay.com https://challenges.cloudflare.com",
  "base-uri 'self'",
  "form-action 'self'",
  "frame-ancestors 'none'",
  "object-src 'none'"
].join("; ");

export function applySecurityHeaders(response, { noStore = false } = {}) {
  const headers = new Headers(response.headers);
  headers.set("X-Frame-Options", "DENY");
  headers.set("X-Content-Type-Options", "nosniff");
  headers.set("Referrer-Policy", "strict-origin-when-cross-origin");
  headers.set("Permissions-Policy", "camera=(), microphone=(), geolocation=(), interest-cohort=()");
  headers.set("Strict-Transport-Security", "max-age=31536000; includeSubDomains");
  headers.set("Content-Security-Policy", CSP_POLICY);
  if (noStore) {
    headers.set("Cache-Control", "no-store");
  }
  return new Response(response.body, {
    status: response.status,
    statusText: response.statusText,
    headers
  });
}

function jsonResponse(data, status = 200) {
  return applySecurityHeaders(
    new Response(JSON.stringify(data), {
      status,
      headers: { "Content-Type": "application/json; charset=utf-8" }
    }),
    { noStore: true }
  );
}

function generateRef(prefix) {
  const bytes = new Uint8Array(4);
  crypto.getRandomValues(bytes);
  const hex = Array.from(bytes, (b) => b.toString(16).padStart(2, "0"))
    .join("")
    .toUpperCase();
  const ymd = new Date().toISOString().slice(2, 10).replace(/-/g, "");
  return `${prefix}-${ymd}-${hex}`;
}

async function handleGetCatalog(env, overrides = {}) {
  const config = getConfig(overrides.config);
  const catalog = getCatalogArray(overrides.catalog);
  const lines = getLinesArray(overrides.lines);
  const workshops = getWorkshopsArray(overrides.workshops);
  const usedSlots = await getWeeklyUsedSlots(env.DB);
  const items = buildPublicCatalog(catalog, usedSlots);

  return jsonResponse({
    site: getPublicConfig(config),
    states: INDIAN_STATES,
    lines,
    items,
    workshops
  });
}

async function handleCreateOrder(request, env, ctx, overrides = {}) {
  const parsed = await parseJsonBody(request);
  if (!parsed.ok) return jsonResponse({ error: parsed.error }, parsed.status);

  const config = getConfig(overrides.config);
  const catalog = getCatalogArray(overrides.catalog);
  const catalogMap = getCatalogMap(catalog);
  const fetchImpl = overrides.fetchImpl || fetch;

  const turnstile = await verifyTurnstile(
    {
      token: parsed.data.turnstileToken,
      secretKey: env.TURNSTILE_SECRET_KEY,
      remoteIp: request.headers.get("CF-Connecting-IP") || "",
      env
    },
    fetchImpl
  );
  if (!turnstile.ok) {
    return jsonResponse({ error: turnstile.error }, turnstile.status || 403);
  }

  const usedSlots = await getWeeklyUsedSlots(env.DB);
  const remainingSlots = buildRemainingSlotsMap(catalog, usedSlots);
  const validated = validateOrderPayload(parsed.data, catalogMap, config, remainingSlots);
  if (!validated.ok) {
    return jsonResponse(
      {
        error: validated.error,
        code: validated.code || "VALIDATION_ERROR",
        stateCode: validated.stateCode || undefined
      },
      validated.status
    );
  }

  const orderData = validated.value;
  const orderId = generateRef("ORD");
  const mode = config.checkoutMode === "inquiry" ? "inquiry" : "razorpay";

  if (mode === "inquiry") {
    await persistOrderToD1(env.DB, {
      id: orderId,
      razorpayOrderId: null,
      status: "inquiry",
      orderData
    });

    const emailTask = sendOrderEmails(
      env,
      config,
      {
        id: orderId,
        status: "inquiry",
        ...orderData
      },
      fetchImpl
    );
    ctx?.waitUntil ? ctx.waitUntil(emailTask) : await emailTask;

    return jsonResponse(
      {
        ok: true,
        mode: "inquiry",
        orderId,
        subtotalPaise: orderData.subtotalPaise,
        shippingPaise: orderData.shippingPaise,
        totalPaise: orderData.totalPaise
      },
      201
    );
  }

  if (!env.RAZORPAY_KEY_ID || !env.RAZORPAY_KEY_SECRET) {
    return jsonResponse(
      {
        error: "Online payment gateway is not yet activated. Please use the Custom / Inquiry page.",
        code: "PG_NOT_CONFIGURED"
      },
      503
    );
  }

  let rzpOrder;
  try {
    rzpOrder = await createRazorpayOrder(
      {
        keyId: env.RAZORPAY_KEY_ID,
        keySecret: env.RAZORPAY_KEY_SECRET,
        amountPaise: orderData.totalPaise,
        currency: config.currency || "INR",
        receipt: orderId,
        notes: {
          order_ref: orderId,
          customer_email: orderData.customer.email,
          city: orderData.address.city,
          state: orderData.address.stateCode
        }
      },
      fetchImpl
    );
  } catch (err) {
    return jsonResponse({ error: err.message || "Could not create payment order." }, 502);
  }

  await persistOrderToD1(env.DB, {
    id: orderId,
    razorpayOrderId: rzpOrder.id,
    status: "created",
    orderData
  });

  return jsonResponse(
    {
      ok: true,
      mode: "razorpay",
      orderId,
      razorpayOrderId: rzpOrder.id,
      keyId: env.RAZORPAY_KEY_ID,
      amountPaise: orderData.totalPaise,
      subtotalPaise: orderData.subtotalPaise,
      shippingPaise: orderData.shippingPaise,
      currency: config.currency || "INR"
    },
    201
  );
}

async function persistOrderToD1(db, { id, razorpayOrderId, status, orderData }) {
  if (!db) return;
  const statements = [
    db
      .prepare(
        `INSERT INTO orders (
           id, razorpay_order_id, status, items_json,
           subtotal_paise, shipping_paise, total_paise,
           customer_name, customer_email, customer_phone,
           shipping_address_json, notes
         ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
      )
      .bind(
        id,
        razorpayOrderId,
        status,
        JSON.stringify(orderData.items),
        orderData.subtotalPaise,
        orderData.shippingPaise,
        orderData.totalPaise,
        orderData.customer.name,
        orderData.customer.email,
        orderData.customer.phone,
        JSON.stringify(orderData.address),
        orderData.notes || ""
      )
  ];

  for (const item of orderData.items) {
    statements.push(
      db
        .prepare(
          `INSERT INTO order_items (order_id, slug, quantity, unit_price_paise, swatch, personalization)
           VALUES (?, ?, ?, ?, ?, ?)`
        )
        .bind(id, item.slug, item.quantity, item.unitPricePaise, item.swatch || "", item.personalization || "")
    );
  }

  await db.batch(statements);
}

async function markOrderPaidAndNotify({ db, env, config, ctx, razorpayOrderId, razorpayPaymentId, fetchImpl }) {
  if (!db) return { found: false };

  const existing = await db
    .prepare(
      `SELECT id, status, items_json, subtotal_paise, shipping_paise, total_paise,
              customer_name, customer_email, customer_phone, shipping_address_json, notes
       FROM orders WHERE razorpay_order_id = ?`
    )
    .bind(razorpayOrderId)
    .first();

  if (!existing) return { found: false };

  // Idempotent: if already paid/fulfilled, do not resend emails or double-process.
  if (existing.status === "paid" || existing.status === "fulfilled") {
    return { found: true, alreadyPaid: true, orderId: existing.id };
  }

  const updateRes = await db
    .prepare(
      `UPDATE orders
       SET status = 'paid',
           razorpay_payment_id = ?,
           paid_at = strftime('%Y-%m-%dT%H:%M:%fZ', 'now')
       WHERE razorpay_order_id = ? AND status = 'created'`
    )
    .bind(razorpayPaymentId, razorpayOrderId)
    .run();

  if ((updateRes.meta?.changes || 0) > 0) {
    const emailTask = sendOrderEmails(
      env,
      config,
      {
        id: existing.id,
        status: "paid",
        razorpayPaymentId,
        items: JSON.parse(existing.items_json || "[]"),
        subtotalPaise: existing.subtotal_paise,
        shippingPaise: existing.shipping_paise,
        totalPaise: existing.total_paise,
        customer: {
          name: existing.customer_name,
          email: existing.customer_email,
          phone: existing.customer_phone
        },
        address: JSON.parse(existing.shipping_address_json || "{}"),
        notes: existing.notes || ""
      },
      fetchImpl
    );
    ctx?.waitUntil ? ctx.waitUntil(emailTask) : await emailTask;
  }

  return { found: true, alreadyPaid: false, orderId: existing.id };
}

async function handleVerifyPayment(request, env, ctx, overrides = {}) {
  const parsed = await parseJsonBody(request);
  if (!parsed.ok) return jsonResponse({ error: parsed.error }, parsed.status);

  const razorpayOrderId = sanitizeText(parsed.data.razorpay_order_id, 100);
  const razorpayPaymentId = sanitizeText(parsed.data.razorpay_payment_id, 100);
  const razorpaySignature = sanitizeText(parsed.data.razorpay_signature, 200);

  if (!razorpayOrderId || !razorpayPaymentId || !razorpaySignature) {
    return jsonResponse({ error: "Missing payment verification fields." }, 400);
  }

  const valid = await verifyCheckoutSignature({
    orderId: razorpayOrderId,
    paymentId: razorpayPaymentId,
    signature: razorpaySignature,
    keySecret: env.RAZORPAY_KEY_SECRET
  });

  if (!valid) {
    return jsonResponse({ error: "Payment signature verification failed." }, 403);
  }

  const config = getConfig(overrides.config);
  const fetchImpl = overrides.fetchImpl || fetch;
  const result = await markOrderPaidAndNotify({
    db: env.DB,
    env,
    config,
    ctx,
    razorpayOrderId,
    razorpayPaymentId,
    fetchImpl
  });

  if (!result.found) {
    return jsonResponse({ error: "Order record not found." }, 404);
  }

  return jsonResponse({
    ok: true,
    orderId: result.orderId,
    paymentId: razorpayPaymentId
  });
}

async function handleRazorpayWebhook(request, env, ctx, overrides = {}) {
  if (!env.RAZORPAY_WEBHOOK_SECRET) {
    return jsonResponse({ error: "Webhook secret not configured." }, 503);
  }

  const signature = request.headers.get("X-Razorpay-Signature") || "";
  const rawBody = await request.text();
  if (rawBody.length > 128 * 1024) {
    return jsonResponse({ error: "Webhook payload too large." }, 413);
  }

  const valid = await verifyWebhookSignature({
    rawBody,
    signature,
    webhookSecret: env.RAZORPAY_WEBHOOK_SECRET
  });
  if (!valid) {
    return jsonResponse({ error: "Invalid webhook signature." }, 403);
  }

  let event;
  try {
    event = JSON.parse(rawBody);
  } catch {
    return jsonResponse({ error: "Malformed webhook JSON." }, 400);
  }

  const eventName = event?.event || "";
  const paymentEntity = event?.payload?.payment?.entity;
  const rzpOrderId = sanitizeText(paymentEntity?.order_id, 100);
  const rzpPaymentId = sanitizeText(paymentEntity?.id, 100);

  if (eventName === "payment.captured" && rzpOrderId && rzpPaymentId) {
    const config = getConfig(overrides.config);
    await markOrderPaidAndNotify({
      db: env.DB,
      env,
      config,
      ctx,
      razorpayOrderId: rzpOrderId,
      razorpayPaymentId: rzpPaymentId,
      fetchImpl: overrides.fetchImpl || fetch
    });
  } else if (eventName === "payment.failed" && rzpOrderId && env.DB) {
    await env.DB.prepare(
      `UPDATE orders SET status = 'failed' WHERE razorpay_order_id = ? AND status = 'created'`
    )
      .bind(rzpOrderId)
      .run();
  }

  return jsonResponse({ ok: true });
}

async function handleInquiry(request, env, ctx, overrides = {}) {
  const parsed = await parseJsonBody(request);
  if (!parsed.ok) return jsonResponse({ error: parsed.error }, parsed.status);

  const fetchImpl = overrides.fetchImpl || fetch;
  const turnstile = await verifyTurnstile(
    {
      token: parsed.data.turnstileToken,
      secretKey: env.TURNSTILE_SECRET_KEY,
      remoteIp: request.headers.get("CF-Connecting-IP") || "",
      env
    },
    fetchImpl
  );
  if (!turnstile.ok) {
    return jsonResponse({ error: turnstile.error }, turnstile.status || 403);
  }

  const validated = validateInquiryPayload(parsed.data);
  if (!validated.ok) {
    return jsonResponse({ error: validated.error }, validated.status);
  }

  const inquiry = {
    id: generateRef("INQ"),
    ...validated.value
  };

  if (env.DB) {
    await env.DB.prepare(
      `INSERT INTO inquiries (
         id, type, item_slug, name, email, phone, city, state,
         quantity_tier, budget_range, target_date, brief, reference_url
       ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)`
    )
      .bind(
        inquiry.id,
        inquiry.type,
        inquiry.itemSlug,
        inquiry.name,
        inquiry.email,
        inquiry.phone,
        inquiry.city,
        inquiry.state,
        inquiry.quantityTier,
        inquiry.budgetRange,
        inquiry.targetDate,
        inquiry.brief,
        inquiry.referenceUrl
      )
      .run();
  }

  const config = getConfig(overrides.config);
  const emailTask = sendInquiryAlert(env, config, inquiry, fetchImpl);
  ctx?.waitUntil ? ctx.waitUntil(emailTask) : await emailTask;

  return jsonResponse({ ok: true, inquiryId: inquiry.id }, 201);
}

async function handleLinePage(request, env, slug, overrides = {}) {
  const config = getConfig(overrides.config);
  const linesMap = getLinesMap(overrides.lines);
  const line = linesMap.get(slug.toLowerCase());

  if (!env.ASSETS) {
    return jsonResponse({ error: "Assets binding unavailable." }, 500);
  }

  const url = new URL(request.url);
  if (!line) {
    const notFoundAsset = await env.ASSETS.fetch(new Request(new URL("/404", url), request));
    return applySecurityHeaders(
      new Response(notFoundAsset.body, {
        status: 404,
        headers: notFoundAsset.headers
      })
    );
  }

  const lineAsset = await env.ASSETS.fetch(new Request(new URL("/line", url), request));
  const titleText = `${line.name} — ${config.brandName}`;
  const descText = line.shortDesc || line.tagline || config.tagline;

  let response = lineAsset;
  if (typeof HTMLRewriter !== "undefined") {
    response = new HTMLRewriter()
      .on("title", {
        element(el) {
          el.setInnerContent(titleText);
        }
      })
      .on('meta[name="description"]', {
        element(el) {
          el.setAttribute("content", descText);
        }
      })
      .transform(lineAsset);
  }

  return applySecurityHeaders(response);
}

async function handleProductPage(request, env, slug, overrides = {}) {
  const config = getConfig(overrides.config);
  const catalogMap = getCatalogMap(overrides.catalog);
  const item = catalogMap.get(slug.toLowerCase());

  if (!env.ASSETS) {
    return jsonResponse({ error: "Assets binding unavailable." }, 500);
  }

  const url = new URL(request.url);
  if (!item) {
    const notFoundAsset = await env.ASSETS.fetch(new Request(new URL("/404", url), request));
    return applySecurityHeaders(
      new Response(notFoundAsset.body, {
        status: 404,
        headers: notFoundAsset.headers
      })
    );
  }

  const productAsset = await env.ASSETS.fetch(new Request(new URL("/product", url), request));
  const titleText = `${item.name} — ${config.brandName}`;
  const descText = item.shortLine || config.tagline;

  let response = productAsset;
  if (typeof HTMLRewriter !== "undefined") {
    response = new HTMLRewriter()
      .on("title", {
        element(el) {
          el.setInnerContent(titleText);
        }
      })
      .on('meta[name="description"]', {
        element(el) {
          el.setAttribute("content", descText);
        }
      })
      .transform(productAsset);
  }

  return applySecurityHeaders(response);
}

export function createWorkerHandler(overrides = {}) {
  return {
    async fetch(request, env, ctx) {
      const url = new URL(request.url);
      const path = url.pathname;
      const method = request.method.toUpperCase();

      try {
        if (
          path === "/clubhouse" ||
          path.startsWith("/clubhouse/") ||
          path === "/api/clubhouse" ||
          path.startsWith("/api/clubhouse/")
        ) {
          return await handleClubhouse(request, env, url);
        }

        if (path === "/api/catalog") {
          if (method !== "GET") return jsonResponse({ error: "Method not allowed." }, 405);
          return await handleGetCatalog(env, overrides);
        }

        if (path === "/api/create-order") {
          if (method !== "POST") return jsonResponse({ error: "Method not allowed." }, 405);
          return await handleCreateOrder(request, env, ctx, overrides);
        }

        if (path === "/api/verify-payment") {
          if (method !== "POST") return jsonResponse({ error: "Method not allowed." }, 405);
          return await handleVerifyPayment(request, env, ctx, overrides);
        }

        if (path === "/api/razorpay-webhook") {
          if (method !== "POST") return jsonResponse({ error: "Method not allowed." }, 405);
          return await handleRazorpayWebhook(request, env, ctx, overrides);
        }

        if (path === "/api/inquiry") {
          if (method !== "POST") return jsonResponse({ error: "Method not allowed." }, 405);
          return await handleInquiry(request, env, ctx, overrides);
        }

        if (path.startsWith("/c/")) {
          if (method !== "GET" && method !== "HEAD") {
            return jsonResponse({ error: "Method not allowed." }, 405);
          }
          const slug = decodeURIComponent(path.slice(3).replace(/\/+$/, ""));
          if (!slug || slug.includes("/")) {
            return applySecurityHeaders(new Response("Not Found", { status: 404 }));
          }
          return await handleLinePage(request, env, slug, overrides);
        }

        if (path.startsWith("/p/")) {
          if (method !== "GET" && method !== "HEAD") {
            return jsonResponse({ error: "Method not allowed." }, 405);
          }
          const slug = decodeURIComponent(path.slice(3).replace(/\/+$/, ""));
          if (!slug || slug.includes("/")) {
            return applySecurityHeaders(new Response("Not Found", { status: 404 }));
          }
          return await handleProductPage(request, env, slug, overrides);
        }

        if (path.startsWith("/api/")) {
          return jsonResponse({ error: "API route not found." }, 404);
        }

        if (env.ASSETS) {
          const assetRes = await env.ASSETS.fetch(request);
          return applySecurityHeaders(assetRes);
        }

        return applySecurityHeaders(new Response("Not Found", { status: 404 }));
      } catch (err) {
        console.error("Unhandled worker error:", err?.stack || err);
        return jsonResponse({ error: "Internal server error." }, 500);
      }
    }
  };
}
