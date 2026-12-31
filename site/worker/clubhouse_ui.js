// Server-rendered owner Kanban console served exclusively under /clubhouse (never in site/public/).
// Strict CSP: zero inline scripts; all logic lives in CLUBHOUSE_JS served from /clubhouse/app.js.

export const CLUBHOUSE_HTML = `<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <meta name="robots" content="noindex, nofollow">
  <title>Clubhouse — Sparks &amp; Strokes</title>
  <link rel="icon" href="/favicon.svg" type="image/svg+xml">
  <link rel="stylesheet" href="/css/fonts.css">
  <style>
    :root {
      --bg: #f8f6f1;
      --bg-elev: #efeae0;
      --surface: #fcfaf6;
      --ink: #181817;
      --ink-sec: #58534a;
      --ink-muted: #847e73;
      --line: #e4ded3;
      --line-strong: #cbc3b5;
      --clay: #c85a32;
      --clay-soft: #f6e7e0;
      --ok: #355846;
      --ok-bg: #e7efe9;
      --warn: #8c4a2f;
      --warn-bg: #f4e8e2;
      --bad: #8a2b2b;
      --bad-bg: #f6e4e4;
      --serif: "Newsreader", Georgia, serif;
      --sans: "DM Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      --mono: "IBM Plex Mono", ui-monospace, SFMono-Regular, Menlo, monospace;
      --radius: 10px;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      font-family: var(--sans);
      font-size: 14px;
      color: var(--ink);
      background: var(--bg);
      line-height: 1.45;
    }
    a { color: var(--clay); text-decoration: none; }
    a:hover { text-decoration: underline; }
    .mono { font-family: var(--mono); }
    .muted { color: var(--ink-muted); }
    header {
      position: sticky;
      top: 0;
      z-index: 20;
      background: rgba(248, 246, 241, 0.94);
      backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--line);
      padding: 0.75rem 1.25rem;
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      justify-content: space-between;
      gap: 0.75rem 1.25rem;
    }
    .brand { display: flex; align-items: baseline; gap: 0.65rem; }
    .brand h1 { font-family: var(--serif); font-weight: 400; font-size: 1.45rem; margin: 0; }
    .brand span { font-family: var(--mono); font-size: 0.72rem; color: var(--ink-muted); text-transform: uppercase; letter-spacing: 0.08em; }
    .tabs { display: flex; gap: 0.35rem; }
    .tab-btn {
      border: 1px solid var(--line-strong);
      background: var(--surface);
      color: var(--ink-sec);
      padding: 0.42rem 0.85rem;
      border-radius: 999px;
      font-size: 0.82rem;
      font-weight: 500;
      cursor: pointer;
    }
    .tab-btn[aria-selected="true"] {
      background: var(--ink);
      color: var(--surface);
      border-color: var(--ink);
    }
    .header-right { display: flex; align-items: center; gap: 0.75rem; font-size: 0.78rem; color: var(--ink-muted); }
    .btn {
      border: 1px solid var(--line-strong);
      background: var(--surface);
      color: var(--ink);
      padding: 0.42rem 0.85rem;
      border-radius: 999px;
      font-size: 0.8rem;
      font-weight: 500;
      cursor: pointer;
    }
    .btn:hover { border-color: var(--ink); }
    .btn-primary { background: var(--ink); color: var(--surface); border-color: var(--ink); }
    .btn-primary:hover { background: #302e2a; }
    .btn-sm { padding: 0.28rem 0.6rem; font-size: 0.74rem; }
    main { padding: 1.1rem 1.25rem 2.5rem; max-width: 1720px; margin: 0 auto; }
    .stats {
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
      gap: 0.75rem;
      margin-bottom: 1rem;
    }
    .stat {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      padding: 0.75rem 0.95rem;
    }
    .stat-label { font-family: var(--mono); font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.07em; color: var(--ink-muted); }
    .stat-val { font-family: var(--serif); font-size: 1.55rem; line-height: 1.15; margin-top: 0.2rem; }
    .toolbar {
      display: flex;
      flex-wrap: wrap;
      align-items: center;
      gap: 0.65rem 1rem;
      margin-bottom: 1rem;
    }
    input[type="search"], input[type="text"], input[type="url"], input[type="number"], select, textarea {
      font-family: inherit;
      font-size: 0.86rem;
      color: var(--ink);
      background: var(--surface);
      border: 1px solid var(--line-strong);
      border-radius: 7px;
      padding: 0.45rem 0.65rem;
    }
    input[type="search"] { min-width: min(300px, 100%); }
    textarea { width: 100%; min-height: 82px; resize: vertical; }
    label.check { display: inline-flex; align-items: center; gap: 0.4rem; font-size: 0.82rem; color: var(--ink-sec); cursor: pointer; }
    .board {
      display: grid;
      grid-auto-flow: column;
      grid-auto-columns: minmax(250px, 1fr);
      gap: 0.85rem;
      overflow-x: auto;
      padding-bottom: 0.75rem;
      align-items: start;
    }
    .col {
      background: var(--bg-elev);
      border: 1px solid var(--line);
      border-radius: var(--radius);
      padding: 0.65rem;
      min-height: 360px;
      display: flex;
      flex-direction: column;
      gap: 0.6rem;
      transition: border-color 0.15s, background-color 0.15s;
    }
    .col.is-over { border-color: var(--clay); background: var(--clay-soft); }
    .col-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 0.15rem 0.25rem 0.35rem;
      border-bottom: 1px solid var(--line-strong);
    }
    .col-title { font-family: var(--mono); font-size: 0.73rem; text-transform: uppercase; letter-spacing: 0.06em; font-weight: 500; }
    .col-count { font-family: var(--mono); font-size: 0.72rem; color: var(--ink-muted); background: var(--surface); border: 1px solid var(--line); border-radius: 999px; padding: 0.05rem 0.45rem; }
    .card {
      background: var(--surface);
      border: 1px solid var(--line);
      border-radius: 8px;
      padding: 0.7rem 0.75rem;
      cursor: grab;
      display: flex;
      flex-direction: column;
      gap: 0.35rem;
      transition: box-shadow 0.15s, border-color 0.15s;
    }
    .card:hover { border-color: var(--line-strong); box-shadow: 0 4px 14px rgba(24,24,23,0.06); }
    .card.is-dragging { opacity: 0.45; }
    .card-top { display: flex; justify-content: space-between; align-items: center; gap: 0.4rem; }
    .card-id { font-family: var(--mono); font-size: 0.72rem; color: var(--ink-sec); }
    .badge {
      display: inline-block;
      font-family: var(--mono);
      font-size: 0.65rem;
      text-transform: uppercase;
      letter-spacing: 0.05em;
      padding: 0.12rem 0.42rem;
      border-radius: 999px;
      background: var(--bg-elev);
      color: var(--ink-sec);
    }
    .badge-paid, .badge-won, .badge-fulfilled { background: var(--ok-bg); color: var(--ok); }
    .badge-inquiry, .badge-new, .badge-quoted { background: var(--warn-bg); color: var(--warn); }
    .badge-refunded, .badge-failed { background: var(--bad-bg); color: var(--bad); }
    .card-name { font-weight: 500; font-size: 0.92rem; }
    .card-items { font-size: 0.8rem; color: var(--ink-sec); }
    .card-foot { display: flex; justify-content: space-between; align-items: center; font-family: var(--mono); font-size: 0.72rem; color: var(--ink-muted); margin-top: 0.15rem; }
    .card-track { font-family: var(--mono); font-size: 0.68rem; color: var(--ok); background: var(--ok-bg); padding: 0.14rem 0.4rem; border-radius: 4px; width: fit-content; max-width: 100%; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .card-move { width: 100%; font-size: 0.74rem; padding: 0.25rem 0.4rem; margin-top: 0.2rem; }
    .panel-list { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: 0.85rem; }
    .inq-card { background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); padding: 0.9rem 1rem; display: flex; flex-direction: column; gap: 0.55rem; }
    .inq-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.5rem; }
    .inq-brief { font-size: 0.86rem; color: var(--ink-sec); white-space: pre-wrap; margin: 0; }
    .inq-meta { font-family: var(--mono); font-size: 0.72rem; color: var(--ink-muted); display: flex; flex-wrap: wrap; gap: 0.35rem 0.85rem; }
    .inq-controls { display: grid; grid-template-columns: 1fr 120px auto; gap: 0.45rem; align-items: center; }
    table { width: 100%; border-collapse: collapse; background: var(--surface); border: 1px solid var(--line); border-radius: var(--radius); overflow: hidden; font-size: 0.82rem; }
    th, td { text-align: left; padding: 0.55rem 0.75rem; border-bottom: 1px solid var(--line); vertical-align: top; }
    th { font-family: var(--mono); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--ink-muted); background: var(--bg-elev); }
    .drawer-backdrop {
      position: fixed;
      inset: 0;
      z-index: 60;
      background: rgba(24, 24, 23, 0.42);
      display: none;
      justify-content: flex-end;
    }
    .drawer-backdrop.is-open { display: flex; }
    .drawer {
      width: min(500px, 100vw);
      height: 100%;
      background: var(--bg);
      border-left: 1px solid var(--line-strong);
      overflow-y: auto;
      padding: 1.25rem;
      display: flex;
      flex-direction: column;
      gap: 1rem;
    }
    .drawer-head { display: flex; justify-content: space-between; align-items: flex-start; gap: 0.75rem; border-bottom: 1px solid var(--line); padding-bottom: 0.75rem; }
    .drawer-head h2 { font-family: var(--serif); font-weight: 400; font-size: 1.45rem; margin: 0; }
    .section-box { background: var(--surface); border: 1px solid var(--line); border-radius: 8px; padding: 0.85rem; display: flex; flex-direction: column; gap: 0.55rem; }
    .section-box h3 { font-family: var(--mono); font-size: 0.7rem; text-transform: uppercase; letter-spacing: 0.07em; color: var(--ink-muted); margin: 0; }
    .field-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 0.6rem; }
    .field { display: flex; flex-direction: column; gap: 0.25rem; }
    .field label { font-family: var(--mono); font-size: 0.68rem; text-transform: uppercase; letter-spacing: 0.06em; color: var(--ink-muted); }
    .field input, .field select { width: 100%; }
    .item-line { display: flex; justify-content: space-between; gap: 0.5rem; font-size: 0.85rem; padding-block: 0.2rem; border-bottom: 1px dashed var(--line); }
    .item-line:last-child { border-bottom: 0; }
    .row-between { display: flex; justify-content: space-between; align-items: center; gap: 0.5rem; flex-wrap: wrap; }
    .toast {
      position: fixed;
      right: 1.25rem;
      bottom: 1.25rem;
      z-index: 90;
      background: var(--ink);
      color: var(--surface);
      padding: 0.6rem 0.95rem;
      border-radius: 8px;
      font-size: 0.82rem;
      display: none;
    }
    .toast.is-err { background: var(--bad); }
    .toast.is-open { display: block; }
    .banner-err { background: var(--bad-bg); color: var(--bad); border: 1px solid #e4bdbd; padding: 0.8rem 1rem; border-radius: 8px; margin-bottom: 1rem; }
    .empty { color: var(--ink-muted); font-size: 0.82rem; text-align: center; padding: 1.25rem 0.5rem; }
    @media (max-width: 600px) {
      .field-grid, .inq-controls { grid-template-columns: 1fr; }
    }
  </style>
</head>
<body>
  <header>
    <div class="brand">
      <h1>Clubhouse</h1>
      <span>Sparks &amp; Strokes</span>
    </div>
    <div class="tabs" role="tablist" aria-label="Workspace views">
      <button type="button" class="tab-btn" data-tab="orders" role="tab" aria-selected="true">Orders</button>
      <button type="button" class="tab-btn" data-tab="inquiries" role="tab" aria-selected="false">Inquiries</button>
      <button type="button" class="tab-btn" data-tab="audit" role="tab" aria-selected="false">Audit Log</button>
    </div>
    <div class="header-right">
      <span id="actor-email" class="mono"></span>
      <button type="button" class="btn btn-sm" id="refresh-btn">Refresh</button>
    </div>
  </header>

  <main>
    <div id="error-banner" class="banner-err" hidden></div>
    <section class="stats" id="stats-bar" aria-label="Summary"></section>

    <section id="tab-orders">
      <div class="toolbar">
        <input type="search" id="order-search" placeholder="Search order ID, name, item, city, or tracking…">
        <label class="check"><input type="checkbox" id="show-cancelled"> Show cancelled</label>
      </div>
      <div class="board" id="kanban-board"></div>
    </section>

    <section id="tab-inquiries" hidden>
      <div class="toolbar">
        <input type="search" id="inq-search" placeholder="Search inquiry ID, name, email, or brief…">
        <select id="inq-filter" aria-label="Filter inquiries by status">
          <option value="open">Open (New &amp; Quoted)</option>
          <option value="all">All</option>
          <option value="new">New</option>
          <option value="quoted">Quoted</option>
          <option value="won">Won</option>
          <option value="archived">Archived</option>
        </select>
      </div>
      <div class="panel-list" id="inquiries-mount"></div>
    </section>

    <section id="tab-audit" hidden>
      <table>
        <thead>
          <tr><th>Time (UTC)</th><th>Actor</th><th>Action</th><th>Target</th><th>Detail</th></tr>
        </thead>
        <tbody id="audit-body"></tbody>
      </table>
    </section>
  </main>

  <div class="drawer-backdrop" id="drawer-backdrop" aria-hidden="true">
    <aside class="drawer" id="order-drawer" role="dialog" aria-modal="true" aria-label="Order details"></aside>
  </div>

  <div class="toast" id="toast" role="status" aria-live="polite"></div>

  <script type="module" src="/clubhouse/app.js"></script>
</body>
</html>
`;

export const CLUBHOUSE_JS = `const STAGES = [
  { id: "new", label: "New" },
  { id: "printing", label: "Printing" },
  { id: "finishing", label: "Finishing / QC" },
  { id: "ready", label: "Ready to Pack" },
  { id: "shipped", label: "Shipped" },
  { id: "delivered", label: "Delivered" },
  { id: "cancelled", label: "Cancelled" }
];

const PAYMENT_OPTIONS = ["inquiry", "paid", "fulfilled", "refunded"];
const INQUIRY_OPTIONS = ["new", "quoted", "won", "archived"];

const state = {
  actor: "",
  stats: {},
  orders: [],
  inquiries: [],
  audit: [],
  activeTab: "orders",
  openOrderId: null,
  dragOrderId: null
};

let toastTimer = null;

function esc(v) {
  return String(v ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function safeHref(url) {
  const s = String(url || "").trim();
  return /^https:\\/\\//i.test(s) ? s : "";
}

function inr(paise) {
  const rupees = Math.round((Number(paise) || 0) / 100);
  return "₹" + rupees.toLocaleString("en-IN");
}

function relTime(iso) {
  if (!iso) return "—";
  const ms = Date.parse(iso);
  if (!Number.isFinite(ms)) return iso;
  const diff = Math.max(0, Math.floor((Date.now() - ms) / 1000));
  if (diff < 60) return diff + "s ago";
  if (diff < 3600) return Math.floor(diff / 60) + "m ago";
  if (diff < 86400) return Math.floor(diff / 3600) + "h ago";
  return Math.floor(diff / 86400) + "d ago";
}

function toast(msg, isErr = false) {
  const el = document.getElementById("toast");
  if (!el) return;
  el.textContent = msg;
  el.className = "toast is-open" + (isErr ? " is-err" : "");
  clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.className = "toast"; }, 3000);
}

async function api(path, opts = {}) {
  const res = await fetch(path, opts);
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new Error(data.error || "Request failed (" + res.status + ")");
  return data;
}

function formatAddressText(o) {
  const a = o.address || {};
  return [
    o.customer_name,
    a.line1,
    a.line2,
    [a.city, a.stateCode, a.pincode].filter(Boolean).join(", "),
    o.customer_phone ? "Phone: " + o.customer_phone : ""
  ].filter(Boolean).join("\\n");
}

function renderStats() {
  const s = state.stats || {};
  document.getElementById("stats-bar").innerHTML = [
    ["Open Orders", String(s.openOrders || 0)],
    ["In Printing", String(s.printingOrders || 0)],
    ["Shipped (7d)", String(s.shipped7d || 0)],
    ["Open Value", inr(s.openValuePaise || 0)],
    ["Open Inquiries", String(s.openInquiries || 0)]
  ].map(([label, val]) =>
    '<div class="stat"><div class="stat-label">' + esc(label) + '</div><div class="stat-val">' + esc(val) + "</div></div>"
  ).join("");
}

function summarizeItems(items) {
  if (!Array.isArray(items) || items.length === 0) return "No items";
  return items.map((it) => {
    const qty = Number(it.quantity) || 1;
    const sw = it.swatch ? " (" + it.swatch + ")" : "";
    return (it.name || it.slug || "Item") + " ×" + qty + sw;
  }).join(", ");
}

function renderBoard() {
  const q = (document.getElementById("order-search")?.value || "").trim().toLowerCase();
  const showCancelled = Boolean(document.getElementById("show-cancelled")?.checked);
  const visibleStages = STAGES.filter((s) => showCancelled || s.id !== "cancelled");

  const filtered = state.orders.filter((o) => {
    if (!q) return true;
    const a = o.address || {};
    const hay = [
      o.id, o.customer_name, o.customer_email, o.customer_phone,
      a.city, a.stateCode, o.tracking_number, o.shipping_carrier,
      summarizeItems(o.items)
    ].join(" ").toLowerCase();
    return hay.includes(q);
  });

  const byStage = new Map(visibleStages.map((s) => [s.id, []]));
  for (const o of filtered) {
    const key = byStage.has(o.fulfillment_stage) ? o.fulfillment_stage : "new";
    if (byStage.has(key)) byStage.get(key).push(o);
  }

  const board = document.getElementById("kanban-board");
  board.innerHTML = visibleStages.map((stage) => {
    const cards = byStage.get(stage.id) || [];
    const cardsHtml = cards.length === 0
      ? '<div class="empty">Empty</div>'
      : cards.map((o) => {
          const a = o.address || {};
          const loc = [a.city, a.stateCode].filter(Boolean).join(", ");
          const track = o.tracking_number
            ? '<div class="card-track">' + esc((o.shipping_carrier ? o.shipping_carrier + ": " : "") + o.tracking_number) + "</div>"
            : "";
          const opts = STAGES.map((st) =>
            '<option value="' + esc(st.id) + '"' + (st.id === o.fulfillment_stage ? " selected" : "") + ">" + esc(st.label) + "</option>"
          ).join("");
          return (
            '<article class="card" draggable="true" data-order-id="' + esc(o.id) + '">' +
              '<div class="card-top">' +
                '<span class="card-id">' + esc(o.id) + "</span>" +
                '<span class="badge badge-' + esc(o.status) + '">' + esc(o.status) + "</span>" +
              "</div>" +
              '<div class="card-name">' + esc(o.customer_name) + (loc ? ' <span class="muted">· ' + esc(loc) + "</span>" : "") + "</div>" +
              '<div class="card-items">' + esc(summarizeItems(o.items)) + "</div>" +
              track +
              '<div class="card-foot"><span>' + esc(inr(o.total_paise)) + "</span><span>" + esc(relTime(o.created_at)) + "</span></div>" +
              '<select class="card-move" data-move-id="' + esc(o.id) + '" aria-label="Move stage">' + opts + "</select>" +
            "</article>"
          );
        }).join("");

    return (
      '<div class="col" data-stage="' + esc(stage.id) + '">' +
        '<div class="col-head"><span class="col-title">' + esc(stage.label) + '</span><span class="col-count">' + cards.length + "</span></div>" +
        cardsHtml +
      "</div>"
    );
  }).join("");

  board.querySelectorAll(".card").forEach((card) => {
    const id = card.dataset.orderId;
    card.addEventListener("click", (ev) => {
      if (ev.target.closest("select")) return;
      openDrawer(id);
    });
    card.addEventListener("dragstart", (ev) => {
      state.dragOrderId = id;
      card.classList.add("is-dragging");
      ev.dataTransfer?.setData("text/plain", id);
    });
    card.addEventListener("dragend", () => {
      state.dragOrderId = null;
      card.classList.remove("is-dragging");
      board.querySelectorAll(".col.is-over").forEach((c) => c.classList.remove("is-over"));
    });
  });

  board.querySelectorAll(".card-move").forEach((sel) => {
    sel.addEventListener("change", () => moveOrderStage(sel.dataset.moveId, sel.value));
  });

  board.querySelectorAll(".col").forEach((col) => {
    col.addEventListener("dragover", (ev) => {
      ev.preventDefault();
      col.classList.add("is-over");
    });
    col.addEventListener("dragleave", () => col.classList.remove("is-over"));
    col.addEventListener("drop", (ev) => {
      ev.preventDefault();
      col.classList.remove("is-over");
      const id = state.dragOrderId || ev.dataTransfer?.getData("text/plain");
      if (id) moveOrderStage(id, col.dataset.stage);
    });
  });
}

async function moveOrderStage(orderId, stage) {
  const existing = state.orders.find((o) => o.id === orderId);
  if (!existing || existing.fulfillment_stage === stage) return;
  try {
    await api("/api/clubhouse/orders/" + encodeURIComponent(orderId), {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ fulfillment_stage: stage })
    });
    toast(orderId + " → " + stage);
    await loadOverview();
  } catch (err) {
    toast(err.message, true);
    renderBoard();
  }
}

function openDrawer(orderId) {
  const o = state.orders.find((x) => x.id === orderId);
  if (!o) return;
  state.openOrderId = orderId;
  const backdrop = document.getElementById("drawer-backdrop");
  const drawer = document.getElementById("order-drawer");

  const stageOpts = STAGES.map((s) =>
    '<option value="' + esc(s.id) + '"' + (s.id === o.fulfillment_stage ? " selected" : "") + ">" + esc(s.label) + "</option>"
  ).join("");
  const payOpts = (PAYMENT_OPTIONS.includes(o.status) ? PAYMENT_OPTIONS : [o.status, ...PAYMENT_OPTIONS]).map((p) =>
    '<option value="' + esc(p) + '"' + (p === o.status ? " selected" : "") + ">" + esc(p) + "</option>"
  ).join("");

  const itemsHtml = (o.items || []).map((it) => {
    const qty = Number(it.quantity) || 1;
    const lineTotal = (Number(it.unitPricePaise) || 0) * qty;
    const meta = [it.swatch, it.personalization ? 'Note: "' + it.personalization + '"' : ""].filter(Boolean).join(" · ");
    return (
      '<div class="item-line">' +
        "<div><strong>" + esc(it.name || it.slug) + "</strong> ×" + qty + (meta ? '<div class="muted">' + esc(meta) + "</div>" : "") + "</div>" +
        '<div class="mono">' + esc(inr(lineTotal)) + "</div>" +
      "</div>"
    );
  }).join("");

  const trackHref = safeHref(o.tracking_url);

  drawer.innerHTML =
    '<div class="drawer-head">' +
      "<div>" +
        "<h2>" + esc(o.id) + "</h2>" +
        '<div class="mono muted" style="font-size:0.72rem;">Created ' + esc(o.created_at) + " (" + esc(relTime(o.created_at)) + ")</div>" +
      "</div>" +
      '<button type="button" class="btn btn-sm" id="close-drawer">Close</button>' +
    "</div>" +

    '<div class="section-box">' +
      "<h3>Items</h3>" +
      itemsHtml +
      '<div class="row-between mono" style="font-size:0.8rem;padding-top:0.35rem;border-top:1px solid var(--line);">' +
        "<span>Subtotal " + esc(inr(o.subtotal_paise)) + " · Ship " + esc(inr(o.shipping_paise)) + "</span>" +
        "<strong>Total " + esc(inr(o.total_paise)) + "</strong>" +
      "</div>" +
      (o.notes ? '<div style="font-size:0.82rem;color:var(--ink-sec);"><strong>Customer note:</strong> ' + esc(o.notes) + "</div>" : "") +
    "</div>" +

    '<div class="section-box">' +
      '<div class="row-between"><h3>Customer &amp; Shipping Address</h3><button type="button" class="btn btn-sm" id="copy-addr-btn">Copy Address</button></div>' +
      '<div style="white-space:pre-line;font-size:0.86rem;">' + esc(formatAddressText(o)) + "</div>" +
      '<div class="mono" style="font-size:0.76rem;display:flex;flex-wrap:wrap;gap:0.75rem;">' +
        (o.customer_email ? '<a href="mailto:' + esc(o.customer_email) + '">' + esc(o.customer_email) + "</a>" : "") +
        (o.customer_phone ? '<a href="tel:' + esc(o.customer_phone) + '">' + esc(o.customer_phone) + "</a>" : "") +
      "</div>" +
    "</div>" +

    '<form class="section-box" id="order-edit-form">' +
      "<h3>Fulfillment &amp; Tracking (Internal Only)</h3>" +
      '<div class="field-grid">' +
        '<div class="field"><label for="ed-stage">Stage</label><select id="ed-stage">' + stageOpts + "</select></div>" +
        '<div class="field"><label for="ed-pay">Payment</label><select id="ed-pay">' + payOpts + "</select></div>" +
        '<div class="field"><label for="ed-carrier">Carrier</label><input id="ed-carrier" type="text" maxlength="60" placeholder="Delhivery, BlueDart…" value="' + esc(o.shipping_carrier) + '"></div>' +
        '<div class="field"><label for="ed-track">Tracking #</label><input id="ed-track" type="text" maxlength="80" value="' + esc(o.tracking_number) + '"></div>' +
      "</div>" +
      '<div class="field"><label for="ed-turl">Tracking URL (https://)' + (trackHref ? ' · <a href="' + esc(trackHref) + '" target="_blank" rel="noopener noreferrer">Open</a>' : "") + '</label><input id="ed-turl" type="url" placeholder="https://..." value="' + esc(o.tracking_url) + '"></div>' +
      '<div class="field"><label for="ed-notes">Internal Studio Notes</label><textarea id="ed-notes" maxlength="2000" placeholder="Filament spool, print batch, QC notes…">' + esc(o.internal_notes) + "</textarea></div>" +
      '<div class="mono muted" style="font-size:0.7rem;">' +
        (o.paid_at ? "Paid: " + esc(o.paid_at) + " · " : "") +
        (o.shipped_at ? "Shipped: " + esc(o.shipped_at) + " · " : "") +
        (o.delivered_at ? "Delivered: " + esc(o.delivered_at) : "") +
      "</div>" +
      '<div class="row-between"><span class="muted" style="font-size:0.74rem;">No emails are sent automatically.</span><button type="submit" class="btn btn-primary" id="save-order-btn">Save Changes</button></div>' +
    "</form>";

  backdrop.classList.add("is-open");
  backdrop.setAttribute("aria-hidden", "false");

  drawer.querySelector("#close-drawer").addEventListener("click", closeDrawer);
  drawer.querySelector("#copy-addr-btn").addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(formatAddressText(o));
      toast("Address copied.");
    } catch {
      toast("Could not copy automatically.", true);
    }
  });
  drawer.querySelector("#order-edit-form").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const btn = drawer.querySelector("#save-order-btn");
    btn.disabled = true;
    const payload = {
      fulfillment_stage: drawer.querySelector("#ed-stage").value,
      shipping_carrier: drawer.querySelector("#ed-carrier").value,
      tracking_number: drawer.querySelector("#ed-track").value,
      tracking_url: drawer.querySelector("#ed-turl").value,
      internal_notes: drawer.querySelector("#ed-notes").value
    };
    const nextPay = drawer.querySelector("#ed-pay").value;
    if (PAYMENT_OPTIONS.includes(nextPay)) payload.status = nextPay;
    try {
      await api("/api/clubhouse/orders/" + encodeURIComponent(o.id), {
        method: "PATCH",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(payload)
      });
      toast("Order saved.");
      await loadOverview();
      openDrawer(o.id);
    } catch (err) {
      toast(err.message, true);
      btn.disabled = false;
    }
  });
}

function closeDrawer() {
  state.openOrderId = null;
  const backdrop = document.getElementById("drawer-backdrop");
  backdrop.classList.remove("is-open");
  backdrop.setAttribute("aria-hidden", "true");
}

function renderInquiries() {
  const q = (document.getElementById("inq-search")?.value || "").trim().toLowerCase();
  const mode = document.getElementById("inq-filter")?.value || "open";
  const rows = state.inquiries.filter((it) => {
    if (mode === "open" && it.status !== "new" && it.status !== "quoted") return false;
    if (mode !== "open" && mode !== "all" && it.status !== mode) return false;
    if (!q) return true;
    return [it.id, it.name, it.email, it.type, it.item_slug, it.brief, it.city, it.state].join(" ").toLowerCase().includes(q);
  });

  const mount = document.getElementById("inquiries-mount");
  if (rows.length === 0) {
    mount.innerHTML = '<div class="empty">No matching inquiries.</div>';
    return;
  }

  mount.innerHTML = rows.map((it) => {
    const refHref = safeHref(it.reference_url);
    const opts = INQUIRY_OPTIONS.map((s) =>
      '<option value="' + esc(s) + '"' + (s === it.status ? " selected" : "") + ">" + esc(s) + "</option>"
    ).join("");
    return (
      '<article class="inq-card" data-inq-id="' + esc(it.id) + '">' +
        '<div class="inq-head">' +
          "<div><strong>" + esc(it.name) + '</strong> <span class="mono muted" style="font-size:0.72rem;">' + esc(it.id) + "</span></div>" +
          '<div><span class="badge">' + esc(it.type) + '</span> <span class="badge badge-' + esc(it.status) + '">' + esc(it.status) + "</span></div>" +
        "</div>" +
        '<div class="inq-meta">' +
          '<span>' + esc(relTime(it.created_at)) + "</span>" +
          (it.email ? '<a href="mailto:' + esc(it.email) + '">' + esc(it.email) + "</a>" : "") +
          (it.phone ? '<a href="tel:' + esc(it.phone) + '">' + esc(it.phone) + "</a>" : "") +
          (it.item_slug ? "<span>item: " + esc(it.item_slug) + "</span>" : "") +
          (it.quantity_tier ? "<span>qty: " + esc(it.quantity_tier) + "</span>" : "") +
          (it.budget_range ? "<span>budget: " + esc(it.budget_range) + "</span>" : "") +
          (refHref ? '<a href="' + esc(refHref) + '" target="_blank" rel="noopener noreferrer">reference ↗</a>' : "") +
        "</div>" +
        '<p class="inq-brief">' + esc(it.brief) + "</p>" +
        '<textarea class="inq-notes" rows="2" placeholder="Internal notes…">' + esc(it.internal_notes) + "</textarea>" +
        '<div class="inq-controls">' +
          '<select class="inq-status">' + opts + "</select>" +
          '<input class="inq-quote" type="number" min="0" step="1" placeholder="Quote ₹" value="' + (it.quoted_inr === null ? "" : esc(it.quoted_inr)) + '">' +
          '<button type="button" class="btn btn-sm btn-primary inq-save">Save</button>' +
        "</div>" +
      "</article>"
    );
  }).join("");

  mount.querySelectorAll(".inq-card").forEach((card) => {
    const id = card.dataset.inqId;
    card.querySelector(".inq-save").addEventListener("click", async (ev) => {
      const btn = ev.currentTarget;
      btn.disabled = true;
      try {
        await api("/api/clubhouse/inquiries/" + encodeURIComponent(id), {
          method: "PATCH",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            status: card.querySelector(".inq-status").value,
            quoted_inr: card.querySelector(".inq-quote").value,
            internal_notes: card.querySelector(".inq-notes").value
          })
        });
        toast("Inquiry saved.");
        await loadOverview();
      } catch (err) {
        toast(err.message, true);
        btn.disabled = false;
      }
    });
  });
}

function renderAudit() {
  const body = document.getElementById("audit-body");
  if (!state.audit.length) {
    body.innerHTML = '<tr><td colspan="5" class="empty">No edits recorded yet.</td></tr>';
    return;
  }
  body.innerHTML = state.audit.map((a) =>
    "<tr>" +
      '<td class="mono muted">' + esc(a.timestamp_utc) + "</td>" +
      '<td class="mono">' + esc(a.actor_email) + "</td>" +
      '<td class="mono">' + esc(a.action) + "</td>" +
      '<td class="mono">' + esc(a.target) + "</td>" +
      "<td>" + esc(a.detail) + "</td>" +
    "</tr>"
  ).join("");
}

function renderAll() {
  document.getElementById("actor-email").textContent = state.actor;
  renderStats();
  renderBoard();
  renderInquiries();
  renderAudit();
}

async function loadOverview() {
  const banner = document.getElementById("error-banner");
  try {
    const data = await api("/api/clubhouse/overview");
    banner.hidden = true;
    state.actor = data.actor || "";
    state.stats = data.stats || {};
    state.orders = data.orders || [];
    state.inquiries = data.inquiries || [];
    state.audit = data.audit || [];
    renderAll();
  } catch (err) {
    banner.textContent = err.message || "Failed to load Clubhouse.";
    banner.hidden = false;
  }
}

document.querySelectorAll("[data-tab]").forEach((btn) => {
  btn.addEventListener("click", () => {
    const tab = btn.dataset.tab;
    state.activeTab = tab;
    document.querySelectorAll("[data-tab]").forEach((b) => b.setAttribute("aria-selected", String(b === btn)));
    document.getElementById("tab-orders").hidden = tab !== "orders";
    document.getElementById("tab-inquiries").hidden = tab !== "inquiries";
    document.getElementById("tab-audit").hidden = tab !== "audit";
  });
});

document.getElementById("refresh-btn").addEventListener("click", loadOverview);
document.getElementById("order-search").addEventListener("input", renderBoard);
document.getElementById("show-cancelled").addEventListener("change", renderBoard);
document.getElementById("inq-search").addEventListener("input", renderInquiries);
document.getElementById("inq-filter").addEventListener("change", renderInquiries);
document.getElementById("drawer-backdrop").addEventListener("click", (ev) => {
  if (ev.target === ev.currentTarget) closeDrawer();
});
document.addEventListener("keydown", (ev) => {
  if (ev.key === "Escape" && state.openOrderId) closeDrawer();
});

loadOverview();
`;
