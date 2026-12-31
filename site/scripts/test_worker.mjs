#!/usr/bin/env node
/**
 * Automated verification suite for the storefront Worker:
 *   - Unit tests for server-side catalog pricing (anti-tampering), weekly slot caps,
 *     state restriction toggle, URL/XSS validation, Turnstile fail-closed behavior,
 *     Web Crypto HMAC-SHA256 verification (checkout + webhook), idempotency, and CSP headers.
 *   - Optional live integration check against a running `wrangler dev` server when
 *     LIVE_URL=http://127.0.0.1:8787 is set.
 */

import assert from "node:assert/strict";
import { createWorkerHandler } from "../worker/handler.js";
import { hmacSha256Hex, verifyCheckoutSignature, verifyWebhookSignature } from "../worker/razorpay.js";

// Lightweight in-memory D1 mock implementing the exact prepare/bind/all/first/run/batch contract
class MockD1 {
  constructor() {
    this.orders = new Map();
    this.orderItems = [];
    this.inquiries = [];
  }

  prepare(sql) {
    const db = this;
    return {
      sql,
      params: [],
      bind(...args) {
        this.params = args;
        return this;
      },
      async all() {
        if (sql.includes("FROM order_items oi")) {
          const counts = new Map();
          for (const oi of db.orderItems) {
            const ord = db.orders.get(oi.order_id);
            if (ord && (ord.status === "paid" || ord.status === "fulfilled")) {
              counts.set(oi.slug, (counts.get(oi.slug) || 0) + oi.quantity);
            }
          }
          return {
            results: Array.from(counts.entries()).map(([slug, used]) => ({ slug, used }))
          };
        }
        return { results: [] };
      },
      async first() {
        if (sql.includes("FROM orders WHERE razorpay_order_id = ?")) {
          const [rzpOrderId] = this.params;
          for (const ord of db.orders.values()) {
            if (ord.razorpay_order_id === rzpOrderId) return { ...ord };
          }
          return null;
        }
        return null;
      },
      async run() {
        if (sql.startsWith("INSERT INTO orders")) {
          const [
            id,
            razorpay_order_id,
            status,
            items_json,
            subtotal_paise,
            shipping_paise,
            total_paise,
            customer_name,
            customer_email,
            customer_phone,
            shipping_address_json,
            notes
          ] = this.params;
          db.orders.set(id, {
            id,
            razorpay_order_id,
            razorpay_payment_id: null,
            status,
            items_json,
            subtotal_paise,
            shipping_paise,
            total_paise,
            customer_name,
            customer_email,
            customer_phone,
            shipping_address_json,
            notes
          });
          return { meta: { changes: 1 } };
        }
        if (sql.startsWith("INSERT INTO order_items")) {
          const [order_id, slug, quantity, unit_price_paise, swatch, personalization] = this.params;
          db.orderItems.push({ order_id, slug, quantity, unit_price_paise, swatch, personalization });
          return { meta: { changes: 1 } };
        }
        if (sql.startsWith("UPDATE orders") && sql.includes("SET status = 'paid'")) {
          const [paymentId, rzpOrderId] = this.params;
          for (const ord of db.orders.values()) {
            if (ord.razorpay_order_id === rzpOrderId && ord.status === "created") {
              ord.status = "paid";
              ord.razorpay_payment_id = paymentId;
              return { meta: { changes: 1 } };
            }
          }
          return { meta: { changes: 0 } };
        }
        if (sql.startsWith("UPDATE orders") && sql.includes("SET status = 'failed'")) {
          const [rzpOrderId] = this.params;
          for (const ord of db.orders.values()) {
            if (ord.razorpay_order_id === rzpOrderId && ord.status === "created") {
              ord.status = "failed";
              return { meta: { changes: 1 } };
            }
          }
          return { meta: { changes: 0 } };
        }
        if (sql.startsWith("INSERT INTO inquiries")) {
          db.inquiries.push({ id: this.params[0], type: this.params[1], email: this.params[4] });
          return { meta: { changes: 1 } };
        }
        return { meta: { changes: 0 } };
      }
    };
  }

  async batch(statements) {
    const out = [];
    for (const stmt of statements) {
      out.push(await stmt.run());
    }
    return out;
  }
}

const TEST_CATALOG = [
  {
    slug: "test-lamp",
    name: "Test Architectural Lamp",
    category: "Lighting",
    priceInr: 1500,
    shortLine: "Synthetic unit-test fixture.",
    weeklySlotLimit: 2,
    status: "made_to_order",
    swatches: [
      { name: "Slate", hex: "#3A3F45" },
      { name: "Sand", hex: "#DDD2C0" }
    ],
    personalization: {
      enabled: true,
      label: "Monogram",
      maxLength: 8,
      extraInr: 200
    },
    media: [{ src: "/assets/media/test/main.webp", alt: "Test", role: "primary" }]
  }
];

const TEST_CONFIG = {
  brandName: "Test Studio",
  tagline: "Test tagline",
  domain: "test.example.com",
  currency: "INR",
  currencySymbol: "₹",
  checkoutMode: "razorpay",
  serviceableStates: ["ALL"],
  shipping: { flatRateInr: 99, freeAboveInr: 2000, dispatchSlaDays: "4–6 business days" },
  contact: { email: "owner@example.com", cityState: "Bengaluru, KA" },
  turnstileSiteKey: "site-key"
};

function makeJsonReq(path, body, extraHeaders = {}) {
  return new Request(`https://test.example.com${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...extraHeaders },
    body: typeof body === "string" ? body : JSON.stringify(body)
  });
}

let passed = 0;
async function test(name, fn) {
  await fn();
  passed += 1;
  console.log(`  PASS  ${name}`);
}

console.log("\nRunning Storefront Worker Security & Commerce Tests...\n");

await test("1. Default catalog serves cleanly with 10 planned pieces, vibes, series & strict security headers", async () => {
  const db = new MockD1();
  const worker = createWorkerHandler();
  const res = await worker.fetch(new Request("https://test.example.com/api/catalog"), { DB: db }, {});
  assert.equal(res.status, 200);
  assert.equal(res.headers.get("X-Frame-Options"), "DENY");
  assert.equal(res.headers.get("X-Content-Type-Options"), "nosniff");
  const csp = res.headers.get("Content-Security-Policy") || "";
  assert.ok(csp.includes("default-src 'self'"));
  assert.ok(csp.includes("font-src 'self'"));
  assert.ok(!csp.includes("fonts.googleapis.com"), "CSP must not allow external Google Fonts");
  assert.ok(!csp.includes("fonts.gstatic.com"), "CSP must not allow external gstatic fonts");
  const data = await res.json();
  assert.equal(data.items.length, 10);
  const vibes = new Set(data.items.map((i) => i.vibe));
  assert.deepEqual([...vibes].sort(), ["Desk & Scenes", "Playful", "Stone & Heritage"]);
  const series = new Set(data.items.map((i) => i.series).filter(Boolean));
  assert.deepEqual([...series].sort(), ["Snapscape", "VanaShila", "Venera"]);
  assert.equal(data.site.brandName, "Sparks & Strokes");
  assert.equal(data.site.domain, "sparksnstrokes.com");
  assert.equal(data.site.checkoutMode, "inquiry");
  assert.equal(data.site.contact.phoneDisplay, "");
  assert.equal(data.site.contact.registeredAddress, "");
  assert.equal(data.workshops.length, 7);
  const terrariumWs = data.workshops.find((w) => w.slug === "terrariums");
  assert.equal(terrariumWs?.options?.length, 2);
  assert.deepEqual(data.site.serviceableStates, ["ALL"]);
});

await test("2. Turnstile fails closed in production when secret is missing or token empty", async () => {
  const db = new MockD1();
  const worker = createWorkerHandler({ catalog: TEST_CATALOG, config: TEST_CONFIG });

  const noSecretRes = await worker.fetch(
    makeJsonReq("/api/inquiry", {
      type: "custom",
      name: "Asha",
      email: "asha@example.com",
      brief: "Need a custom desk tray printed in matte slate."
    }),
    { DB: db, ENVIRONMENT: "production" },
    {}
  );
  assert.equal(noSecretRes.status, 503);

  const missingTokenRes = await worker.fetch(
    makeJsonReq("/api/inquiry", {
      type: "custom",
      name: "Asha",
      email: "asha@example.com",
      brief: "Need a custom desk tray printed in matte slate."
    }),
    { DB: db, ENVIRONMENT: "production", TURNSTILE_SECRET_KEY: "real-secret" },
    {}
  );
  assert.equal(missingTokenRes.status, 400);
});

await test("3. Inquiry rejects javascript:, http://, localhost URLs, honeypot fills, and >16KB payloads", async () => {
  const db = new MockD1();
  const mockFetch = async () => new Response(JSON.stringify({ success: true }), { status: 200 });
  const worker = createWorkerHandler({ catalog: TEST_CATALOG, config: TEST_CONFIG, fetchImpl: mockFetch });
  const env = { DB: db, ENVIRONMENT: "production", TURNSTILE_SECRET_KEY: "sec" };

  for (const badUrl of ["javascript:alert(1)", "http://example.com/a", "https://localhost/x", "https://127.0.0.1/a"]) {
    const res = await worker.fetch(
      makeJsonReq("/api/inquiry", {
        type: "custom",
        name: "Asha",
        email: "asha@example.com",
        brief: "Valid custom request description here.",
        referenceUrl: badUrl,
        turnstileToken: "ok-token"
      }),
      env,
      {}
    );
    assert.equal(res.status, 400, `Expected 400 for bad URL: ${badUrl}`);
  }

  // Honeypot filled by bot
  const hpRes = await worker.fetch(
    makeJsonReq("/api/inquiry", {
      type: "custom",
      website: "https://spam.bot",
      name: "Bot",
      email: "bot@example.com",
      brief: "Buy cheap SEO links right now!",
      turnstileToken: "ok-token"
    }),
    env,
    {}
  );
  assert.equal(hpRes.status, 400);

  // Oversized >16 KB payload
  const bigRes = await worker.fetch(
    makeJsonReq("/api/inquiry", {
      type: "custom",
      name: "Asha",
      email: "asha@example.com",
      brief: "x".repeat(20000),
      turnstileToken: "ok-token"
    }),
    env,
    {}
  );
  assert.equal(bigRes.status, 413);

  // Valid HTTPS custom inquiry succeeds
  const okRes = await worker.fetch(
    makeJsonReq("/api/inquiry", {
      type: "bulk",
      name: "Asha Rao",
      email: "asha@example.com",
      phone: "9876543210",
      city: "Bengaluru",
      quantityTier: "25-50",
      brief: "Looking for 30 desk organizers in Charcoal Slate with monogram.",
      referenceUrl: "https://drive.google.com/file/d/example",
      turnstileToken: "ok-token"
    }),
    env,
    {}
  );
  assert.equal(okRes.status, 201);
  const okJson = await okRes.json();
  assert.ok(okJson.inquiryId.startsWith("INQ-"));
  assert.equal(db.inquiries.length, 1);
});

await test("4. Server-side price truth ignores tampered client prices & enforces Razorpay HMAC + webhook idempotency", async () => {
  const db = new MockD1();
  let capturedRazorpayAmount = null;
  let emailCalls = 0;

  const mockFetch = async (url, init) => {
    if (String(url).includes("turnstile")) {
      return new Response(JSON.stringify({ success: true }), { status: 200 });
    }
    if (String(url).includes("api.razorpay.com/v1/orders")) {
      const sent = JSON.parse(init.body);
      capturedRazorpayAmount = sent.amount;
      return new Response(JSON.stringify({ id: "order_rzp_12345", amount: sent.amount }), { status: 200 });
    }
    if (String(url).includes("api.resend.com")) {
      emailCalls += 1;
      return new Response(JSON.stringify({ id: "email_1" }), { status: 200 });
    }
    throw new Error(`Unexpected fetch URL: ${url}`);
  };

  const worker = createWorkerHandler({ catalog: TEST_CATALOG, config: TEST_CONFIG, fetchImpl: mockFetch });
  const env = {
    DB: db,
    ENVIRONMENT: "production",
    TURNSTILE_SECRET_KEY: "ts-secret",
    RAZORPAY_KEY_ID: "rzp_test_key",
    RAZORPAY_KEY_SECRET: "rzp_secret_abc",
    RAZORPAY_WEBHOOK_SECRET: "wh_secret_xyz",
    RESEND_API_KEY: "re_test",
    ALERT_EMAIL_FROM: "orders@test.example.com",
    ALERT_EMAIL_TO: "owner@example.com"
  };

  // Attempt price tampering: client sends unitPriceInr: 1, totalPaise: 100
  const createRes = await worker.fetch(
    makeJsonReq("/api/create-order", {
      turnstileToken: "ok",
      totalPaise: 100,
      customer: { name: "Kiran", email: "kiran@example.com", phone: "9876543210" },
      address: { line1: "12 MG Road", city: "Bengaluru", stateCode: "KA", pincode: "560001" },
      items: [
        {
          slug: "test-lamp",
          quantity: 1,
          swatch: "Slate",
          personalization: "K·R",
          priceInr: 1
        }
      ]
    }),
    env,
    {}
  );
  assert.equal(createRes.status, 201);
  const created = await createRes.json();
  // Authoritative price: 1500 + 200 monogram = 1700 + 99 shipping = 1799 INR = 179900 paise
  assert.equal(created.amountPaise, 179900);
  assert.equal(capturedRazorpayAmount, 179900);

  // Tampered signature must fail with 403
  const badVerify = await worker.fetch(
    makeJsonReq("/api/verify-payment", {
      razorpay_order_id: "order_rzp_12345",
      razorpay_payment_id: "pay_999",
      razorpay_signature: "0".repeat(64)
    }),
    env,
    {}
  );
  assert.equal(badVerify.status, 403);

  // Valid signature marks order paid and sends customer + owner emails (2 calls)
  const validSig = await hmacSha256Hex(env.RAZORPAY_KEY_SECRET, "order_rzp_12345|pay_999");
  const goodVerify = await worker.fetch(
    makeJsonReq("/api/verify-payment", {
      razorpay_order_id: "order_rzp_12345",
      razorpay_payment_id: "pay_999",
      razorpay_signature: validSig
    }),
    env,
    {}
  );
  assert.equal(goodVerify.status, 200);
  assert.equal(emailCalls, 2);

  // Subsequent Razorpay webhook for same captured payment is idempotent (no duplicate emails)
  const whBody = JSON.stringify({
    event: "payment.captured",
    payload: { payment: { entity: { id: "pay_999", order_id: "order_rzp_12345" } } }
  });
  const whSig = await hmacSha256Hex(env.RAZORPAY_WEBHOOK_SECRET, whBody);
  const whRes = await worker.fetch(
    makeJsonReq("/api/razorpay-webhook", whBody, { "X-Razorpay-Signature": whSig }),
    env,
    {}
  );
  assert.equal(whRes.status, 200);
  assert.equal(emailCalls, 2, "Webhook must not double-send emails for already-paid orders");

  // Weekly slot cap: limit is 2, 1 already paid -> requesting 2 more must fail with 409 INSUFFICIENT_SLOTS
  const overCapRes = await worker.fetch(
    makeJsonReq("/api/create-order", {
      turnstileToken: "ok",
      customer: { name: "Neha", email: "neha@example.com", phone: "9876543211" },
      address: { line1: "45 Indiranagar", city: "Bengaluru", stateCode: "KA", pincode: "560038" },
      items: [{ slug: "test-lamp", quantity: 2, swatch: "Sand" }]
    }),
    env,
    {}
  );
  assert.equal(overCapRes.status, 409);
  const overCapJson = await overCapRes.json();
  assert.equal(overCapJson.code, "INSUFFICIENT_SLOTS");
});

await test("5. Serviceable state restriction switch cleanly blocks non-listed states with STATE_UNSERVICEABLE", async () => {
  const db = new MockD1();
  const mockFetch = async () => new Response(JSON.stringify({ success: true }), { status: 200 });
  const kaOnlyConfig = { ...TEST_CONFIG, serviceableStates: ["KA"] };
  const worker = createWorkerHandler({ catalog: TEST_CATALOG, config: kaOnlyConfig, fetchImpl: mockFetch });

  const res = await worker.fetch(
    makeJsonReq("/api/create-order", {
      turnstileToken: "ok",
      customer: { name: "Rohan", email: "rohan@example.com", phone: "9876543210" },
      address: { line1: "99 Bandra West", city: "Mumbai", stateCode: "MH", pincode: "400050" },
      items: [{ slug: "test-lamp", quantity: 1, swatch: "Slate" }]
    }),
    { DB: db, ENVIRONMENT: "production", TURNSTILE_SECRET_KEY: "sec" },
    {}
  );
  assert.equal(res.status, 422);
  const json = await res.json();
  assert.equal(json.code, "STATE_UNSERVICEABLE");
});

await test("6. HMAC signature helpers reject tampered messages and mismatched lengths", async () => {
  const sig = await hmacSha256Hex("my-secret", "ord_1|pay_1");
  assert.equal(
    await verifyCheckoutSignature({ orderId: "ord_1", paymentId: "pay_1", signature: sig, keySecret: "my-secret" }),
    true
  );
  assert.equal(
    await verifyCheckoutSignature({ orderId: "ord_1", paymentId: "pay_2", signature: sig, keySecret: "my-secret" }),
    false
  );
  const wh = await hmacSha256Hex("wh-sec", '{"event":"payment.captured"}');
  assert.equal(
    await verifyWebhookSignature({ rawBody: '{"event":"payment.captured"}', signature: wh, webhookSecret: "wh-sec" }),
    true
  );
  assert.equal(
    await verifyWebhookSignature({ rawBody: '{"event":"payment.captured"}', signature: "short", webhookSecret: "wh-sec" }),
    false
  );
});

await test("7. Workshop inquiry requires workshop selection and succeeds when valid", async () => {
  const db = new MockD1();
  const mockFetch = async () => new Response(JSON.stringify({ success: true }), { status: 200 });
  const worker = createWorkerHandler({ catalog: TEST_CATALOG, config: TEST_CONFIG, fetchImpl: mockFetch });
  const env = { DB: db, ENVIRONMENT: "production", TURNSTILE_SECRET_KEY: "sec" };

  const missingWs = await worker.fetch(
    makeJsonReq("/api/inquiry", {
      type: "workshop",
      name: "Meera",
      email: "meera@example.com",
      brief: "Interested in upcoming weekend session.",
      turnstileToken: "ok-token"
    }),
    env,
    {}
  );
  assert.equal(missingWs.status, 400);

  const validWs = await worker.fetch(
    makeJsonReq("/api/inquiry", {
      type: "workshop",
      itemSlug: "rug-tufting",
      name: "Meera",
      email: "meera@example.com",
      quantityTier: "solo-upcoming",
      brief: "Weekend session preferred.",
      turnstileToken: "ok-token"
    }),
    env,
    {}
  );
  assert.equal(validWs.status, 201);
  assert.equal(db.inquiries.length, 1);
  assert.equal(db.inquiries[0].type, "workshop");
});

// Optional live smoke check when LIVE_URL is provided
const liveUrl = process.env.LIVE_URL;
if (liveUrl) {
  console.log(`\nRunning Live Wrangler Dev Smoke Checks against ${liveUrl}...\n`);

  await test("LIVE-1. Pages, product routes, native animated logo, fonts, favicons & sample WebPs return 200", async () => {
    const paths = [
      "/",
      "/collection",
      "/workshops",
      "/custom",
      "/studio",
      "/policies",
      "/p/frog-mushroom-lamp",
      "/p/vanashila-pushkarini-gate",
      "/p/venera-kyoto-pagoda",
      "/robots.txt",
      "/sitemap.xml",
      "/favicon.svg",
      "/favicon.ico",
      "/apple-touch-icon.png",
      "/css/fonts.css",
      "/css/styles.css",
      "/js/home.js",
      "/fonts/newsreader-400-normal.woff2",
      "/fonts/dm-sans-400-normal.woff2",
      "/fonts/ibm-plex-mono-400-normal.woff2",
      "/assets/maker_logo.svg",
      "/assets/maker_logo_static.svg",
      "/assets/media/hero-headline.webp",
      "/assets/media/hero-brush-bar.webp",
      "/assets/workshops/sneaker-painting.webp",
      "/assets/workshops/bike-painting.webp",
      "/assets/workshops/channapatna-toys.webp",
      "/assets/workshops/candle-pouring.webp",
      "/assets/workshops/terrariums-vanashila.webp",
      "/assets/workshops/rug-tufting.webp",
      "/assets/workshops/heritage-lamp-patina.webp",
      "/assets/media/samples/frog-mushroom.webp",
      "/assets/media/samples/ghost-balloon.webp",
      "/assets/media/samples/rotating-organizer.webp",
      "/assets/media/samples/rotating-organizer-alt.webp",
      "/assets/media/samples/presence-pebbles.webp",
      "/assets/media/samples/snapscape-courtyard.webp",
      "/assets/media/samples/snapscape-izakaya.webp",
      "/assets/media/samples/vanashila-pushkarini.webp",
      "/assets/media/samples/vanashila-pushkarini-alt.webp",
      "/assets/media/samples/vanashila-colosseum.webp",
      "/assets/media/samples/vanashila-colosseum-alt.webp",
      "/assets/media/samples/venera-pagoda.webp",
      "/assets/media/samples/venera-pagoda-alt.webp",
      "/assets/media/samples/venera-ratha.webp",
      "/assets/media/samples/venera-ratha-alt.webp"
    ];
    for (const path of paths) {
      const res = await fetch(`${liveUrl}${path}`, { redirect: "manual" });
      assert.equal(res.status, 200, `Expected direct 200 (no redirect) for ${path}, got ${res.status}`);
    }
    const homeHtml = await (await fetch(`${liveUrl}/`, { redirect: "manual" })).text();
    assert.ok(!homeHtml.includes("fonts.googleapis.com"), "Homepage must not call external Google Fonts");
    assert.ok(homeHtml.includes("<title>Sparks &amp; Strokes</title>"), "Homepage title must be strictly Sparks & Strokes");
    assert.ok(!/bengaluru|bangalore/i.test(homeHtml), "Homepage must not mention Bengaluru");
    assert.ok(!homeHtml.includes("bag-label"), "Bag button must be icon-only without text label");

    const productHtml = await (await fetch(`${liveUrl}/p/vanashila-pushkarini-gate`, { redirect: "manual" })).text();
    assert.ok(
      productHtml.includes("<title>Pushkarini Gate — Sparks &amp; Strokes</title>"),
      "Product page must rewrite <title> directly without redirecting"
    );

    const logoSvg = await (await fetch(`${liveUrl}/assets/maker_logo.svg`)).text();
    assert.ok(logoSvg.includes("<animateTransform"), "maker_logo.svg must contain native SMIL capacitor rotate animation");
    assert.ok(logoSvg.includes("stroke-dashoffset"), "maker_logo.svg must contain expanding arm animation");
  });

  await test("LIVE-2. Unknown product slug returns genuine 404 HTML page with security headers", async () => {
    const res = await fetch(`${liveUrl}/p/nonexistent-object`, { redirect: "manual" });
    assert.equal(res.status, 404);
    assert.equal(res.headers.get("X-Frame-Options"), "DENY");
    const html = await res.text();
    assert.ok(html.includes("Page not found"), "404 response must serve rendered 404 HTML body");
  });

  await test("LIVE-3. /api/catalog returns Sparks & Strokes, sparksnstrokes.com, 10 planned items & 7 workshops", async () => {
    const res = await fetch(`${liveUrl}/api/catalog`);
    assert.equal(res.status, 200);
    const data = await res.json();
    assert.equal(data.site.brandName, "Sparks & Strokes");
    assert.equal(data.site.domain, "sparksnstrokes.com");
    assert.equal(data.items.length, 10);
    assert.equal(data.workshops.length, 7);
    assert.deepEqual(data.site.serviceableStates, ["ALL"]);
    assert.equal(data.states.length, 36);
  });

  await test("LIVE-4. /api/inquiry persists custom & workshop inquiries into local D1 SQLite", async () => {
    const res = await fetch(`${liveUrl}/api/inquiry`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        type: "custom",
        name: "Smoke Test",
        email: "smoke@example.com",
        brief: "Testing end-to-end local D1 persistence from wrangler dev.",
        referenceUrl: "https://example.com/ref",
        turnstileToken: "dev-dummy-token"
      })
    });
    assert.equal(res.status, 201);
    const json = await res.json();
    assert.ok(json.inquiryId.startsWith("INQ-"));

    const wsRes = await fetch(`${liveUrl}/api/inquiry`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        type: "workshop",
        itemSlug: "channapatna-wooden-toy-painting",
        name: "Smoke Test",
        email: "smoke@example.com",
        quantityTier: "solo-upcoming",
        brief: "Workshop smoke test.",
        turnstileToken: "dev-dummy-token"
      })
    });
    assert.equal(wsRes.status, 201);
  });

  await test("LIVE-5. Product line routes rewrite titles, unknown line is 404, hidden pages stay 200 with noindex", async () => {
    const expectedLines = [
      ["venera", "Venera"],
      ["vanashila", "VanaShila"],
      ["snapscape", "Snapscape"],
      ["pebbles", "Pebbles"],
      ["misc", "Misc"]
    ];
    for (const [slug, name] of expectedLines) {
      const res = await fetch(`${liveUrl}/c/${slug}`, { redirect: "manual" });
      assert.equal(res.status, 200, `Expected 200 for /c/${slug}, got ${res.status}`);
      const html = await res.text();
      assert.ok(html.includes(`<title>${name} — Sparks &amp; Strokes</title>`), `Missing title rewrite on /c/${slug}`);
    }
    const badLine = await fetch(`${liveUrl}/c/nonexistent-line`, { redirect: "manual" });
    assert.equal(badLine.status, 404);

    const cat = await (await fetch(`${liveUrl}/api/catalog`)).json();
    assert.equal(cat.lines.length, 5);
    assert.equal(cat.site.features.workshops, false);
    assert.equal(cat.site.features.studio, false);
    assert.ok(cat.items.every((it) => it.line && it.scaleCue && Array.isArray(it.inTheBox) && it.inTheBox.length > 0));
    const snapscapeSlugs = cat.items.filter((it) => it.line === "snapscape").map((it) => it.slug);
    assert.deepEqual(snapscapeSlugs.slice(0, 2), ["snapscape-midnight-izakaya", "snapscape-sunlit-courtyard"]);

    const homeHtml = await (await fetch(`${liveUrl}/`)).text();
    assert.ok(!homeHtml.includes('class="site-nav"'), "Homepage must omit top site-nav for now");
    assert.ok(homeHtml.includes("This world is a tapestry of many colors and patterns."), "Homepage missing accessible headline text");
    assert.ok(!homeHtml.includes('href="/workshops"'), "Homepage must not link to /workshops");
    assert.ok(!homeHtml.includes('href="/studio"'), "Homepage must not link to /studio");
    assert.ok(!homeHtml.includes("clubhouse"), "Homepage must not mention clubhouse");

    const sitemap = await (await fetch(`${liveUrl}/sitemap.xml`)).text();
    assert.ok(!sitemap.includes("/workshops") && !sitemap.includes("/studio"), "Sitemap must omit hidden routes");
    assert.ok(sitemap.includes("/c/venera") && sitemap.includes("/c/misc"), "Sitemap must list product lines");

    for (const hiddenPath of ["/workshops", "/studio"]) {
      const r = await fetch(`${liveUrl}${hiddenPath}`, { redirect: "manual" });
      assert.equal(r.status, 200);
      const body = await r.text();
      assert.ok(body.includes('content="noindex, nofollow"'), `${hiddenPath} must include noindex meta`);
    }

    const adminRes = await fetch(`${liveUrl}/admin`, { redirect: "manual" });
    assert.equal(adminRes.status, 404, "/admin must stay 404");
  });

  await test("LIVE-6. Clubhouse fails closed without auth, enforces CSRF, and updates orders/inquiries with audit log", async () => {
    for (const p of ["/clubhouse", "/clubhouse/app.js", "/api/clubhouse/overview"]) {
      const r = await fetch(`${liveUrl}${p}`, { redirect: "manual" });
      assert.equal(r.status, 403, `Expected 403 unauthenticated on ${p}, got ${r.status}`);
      assert.equal(r.headers.get("X-Robots-Tag"), "noindex, nofollow");
    }

    const devEmail = (process.env.DEV_CLUBHOUSE_EMAIL || "").trim();
    if (!devEmail) return;

    const authHeaders = { "X-Dev-Admin-Email": devEmail };
    const uiRes = await fetch(`${liveUrl}/clubhouse`, { headers: authHeaders });
    assert.equal(uiRes.status, 200);
    assert.ok(uiRes.headers.get("Content-Security-Policy")?.includes("script-src 'self'"));

    const jsRes = await fetch(`${liveUrl}/clubhouse/app.js`, { headers: authHeaders });
    assert.equal(jsRes.status, 200);

    // Create an inquiry-mode order to move across the Kanban board
    const ordRes = await fetch(`${liveUrl}/api/create-order`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({
        items: [{ slug: "venera-kyoto-pagoda", quantity: 1, swatch: "Cedar & Warm Stone" }],
        customer: { name: "Test Buyer", email: "buyer@example.com", phone: "9876543210" },
        address: { line1: "12 MG Road", line2: "", city: "Bengaluru", stateCode: "KA", pincode: "560001" },
        notes: "Gift wrap",
        turnstileToken: "dev-dummy-token"
      })
    });
    assert.equal(ordRes.status, 201);
    const { orderId } = await ordRes.json();

    // Missing Origin must fail CSRF
    const csrfRes = await fetch(`${liveUrl}/api/clubhouse/orders/${orderId}`, {
      method: "PATCH",
      headers: { ...authHeaders, "Content-Type": "application/json" },
      body: JSON.stringify({ fulfillment_stage: "printing" })
    });
    assert.equal(csrfRes.status, 403);

    const mutHeaders = {
      ...authHeaders,
      "Content-Type": "application/json",
      Origin: liveUrl,
      "Sec-Fetch-Site": "same-origin"
    };

    // Unsafe tracking URL rejected
    const badUrlRes = await fetch(`${liveUrl}/api/clubhouse/orders/${orderId}`, {
      method: "PATCH",
      headers: mutHeaders,
      body: JSON.stringify({ tracking_url: "javascript:alert(1)" })
    });
    assert.equal(badUrlRes.status, 400);

    // Valid stage + payment + tracking + notes update
    const patchRes = await fetch(`${liveUrl}/api/clubhouse/orders/${orderId}`, {
      method: "PATCH",
      headers: mutHeaders,
      body: JSON.stringify({
        fulfillment_stage: "shipped",
        status: "paid",
        shipping_carrier: "Delhivery",
        tracking_number: "DLV123456",
        tracking_url: "https://www.delhivery.com/track/package/DLV123456",
        internal_notes: "Printed on spool #4"
      })
    });
    assert.equal(patchRes.status, 200);
    const patched = (await patchRes.json()).order;
    assert.equal(patched.fulfillment_stage, "shipped");
    assert.equal(patched.status, "paid");
    assert.ok(patched.shipped_at && patched.paid_at, "shipped_at and paid_at must auto-populate");
    assert.equal(patched.shipping_carrier, "Delhivery");

    // Fetch overview & update latest inquiry
    const ov = await (await fetch(`${liveUrl}/api/clubhouse/overview`, { headers: authHeaders })).json();
    assert.ok(ov.orders.some((o) => o.id === orderId && o.fulfillment_stage === "shipped"));
    assert.ok(ov.inquiries.length >= 1);
    const inqId = ov.inquiries[0].id;
    const inqPatch = await fetch(`${liveUrl}/api/clubhouse/inquiries/${inqId}`, {
      method: "PATCH",
      headers: mutHeaders,
      body: JSON.stringify({ status: "quoted", quoted_inr: 4500, internal_notes: "Sent quote" })
    });
    assert.equal(inqPatch.status, 200);

    const ov2 = await (await fetch(`${liveUrl}/api/clubhouse/overview`, { headers: authHeaders })).json();
    assert.ok(ov2.audit.some((a) => a.action === "order_updated" && a.target === orderId));
    assert.ok(ov2.audit.some((a) => a.action === "inquiry_updated" && a.target === inqId));
  });
}

console.log(`\nAll ${passed} tests passed.\n`);
