import { initBagDrawer } from "./checkout.js";
import { escapeHtml, fetchBootstrap, hydrateSiteChrome, renderProductCard } from "./common.js";

const PRICE_RANGES = [
  { id: "all", label: "Any price", match: () => true },
  { id: "under-1000", label: "Under ₹1,000", match: (p) => p < 1000 },
  { id: "1000-2500", label: "₹1,000 – ₹2,500", match: (p) => p >= 1000 && p <= 2500 },
  { id: "2500-plus", label: "₹2,500+", match: (p) => p > 2500 }
];

function extractLineSlug() {
  const path = window.location.pathname;
  if (path.startsWith("/c/")) {
    return decodeURIComponent(path.slice(3).replace(/\/+$/, "")).toLowerCase();
  }
  const params = new URLSearchParams(window.location.search);
  return (params.get("line") || "").trim().toLowerCase();
}

function renderHeroMedia(line) {
  const hm = line.heroMedia || {};
  const video = hm.video;
  if (video && (video.webm || video.mp4)) {
    const poster = video.poster || hm.image || "";
    return `
      <video autoplay muted loop playsinline${poster ? ` poster="${escapeHtml(poster)}"` : ""}>
        ${video.webm ? `<source src="${escapeHtml(video.webm)}" type="video/webm">` : ""}
        ${video.mp4 ? `<source src="${escapeHtml(video.mp4)}" type="video/mp4">` : ""}
      </video>
    `;
  }
  const src = hm.image || line.cardImage || "";
  if (!src) return "";
  return `<img src="${escapeHtml(src)}" alt="${escapeHtml(hm.alt || line.name)}" loading="eager">`;
}

async function init() {
  const heroMount = document.getElementById("line-hero-mount");
  const piecesMount = document.getElementById("line-pieces-mount");
  const piecesHeading = document.getElementById("line-pieces-heading");
  const priceTabsEl = document.getElementById("line-price-tabs");
  const otherBand = document.getElementById("other-lines-band");
  const otherMount = document.getElementById("other-lines-mount");
  const crumb = document.getElementById("line-crumb");

  try {
    const data = await fetchBootstrap();
    const lines = Array.isArray(data.lines) ? data.lines : [];
    hydrateSiteChrome(data.site, lines);
    initBagDrawer(data);

    const slug = extractLineSlug();
    const line = lines.find((l) => l.slug === slug);
    const allItems = Array.isArray(data.items) ? data.items : [];
    const sym = data.site?.currencySymbol || "₹";

    if (!line) {
      if (heroMount) {
        heroMount.innerHTML = `
          <div class="container">
            <div class="empty-gallery">
              <div>
                <p class="eyebrow">Not Found</p>
                <h1>Line not found.</h1>
                <p>This product line isn't listed yet.</p>
                <div class="empty-actions">
                  <a class="btn btn-primary" href="/collection">Browse all lines</a>
                  <a class="btn btn-secondary" href="/">Home</a>
                </div>
              </div>
            </div>
          </div>
        `;
      }
      if (piecesMount) piecesMount.innerHTML = "";
      return;
    }

    document.body.dataset.line = line.slug;
    document.title = `${line.name} — ${data.site.brandName}`;
    if (crumb) crumb.textContent = line.name;
    if (piecesHeading) piecesHeading.textContent = line.name === "Misc" ? "Standalone pieces" : `In ${line.name}`;

    const highlights = Array.isArray(line.highlights) ? line.highlights : [];
    if (heroMount) {
      heroMount.dataset.line = line.slug;
      heroMount.innerHTML = `
        <div class="container line-showcase-grid">
          <div class="line-showcase-copy">
            ${line.tagline ? `<p class="eyebrow">${escapeHtml(line.tagline)}</p>` : ""}
            <h1>${escapeHtml(line.name)}</h1>
            <p class="line-showcase-desc">${escapeHtml(line.description || line.shortDesc || "")}</p>
            ${
              highlights.length > 0
                ? `<ul class="line-highlights">
                    ${highlights.map((h) => `<li>${escapeHtml(h)}</li>`).join("")}
                  </ul>`
                : ""
            }
          </div>
          <div class="line-showcase-media">
            ${renderHeroMedia(line)}
          </div>
        </div>
      `;
    }

    const lineItems = allItems.filter((item) => (item.line || "misc") === line.slug);
    let activePrice = "all";

    function renderPieces() {
      if (!piecesMount) return;
      const range = PRICE_RANGES.find((r) => r.id === activePrice) || PRICE_RANGES[0];
      const filtered = lineItems.filter((item) => range.match(item.priceInr));
      if (filtered.length === 0) {
        piecesMount.innerHTML = `
          <div class="empty-gallery">
            <div>
              <h2>${lineItems.length === 0 ? "New pieces coming soon." : "No pieces match this price range."}</h2>
              <p>${
                lineItems.length === 0
                  ? `Pieces for ${escapeHtml(line.name)} will appear here once ready.`
                  : "Try switching back to any price."
              }</p>
              <div class="empty-actions">
                ${
                  lineItems.length === 0
                    ? `<a class="btn btn-primary" href="/custom">Custom Request</a>`
                    : `<button type="button" class="btn btn-secondary" id="reset-line-price">Show all</button>`
                }
              </div>
            </div>
          </div>
        `;
        document.getElementById("reset-line-price")?.addEventListener("click", () => {
          activePrice = "all";
          renderPriceTabs();
          renderPieces();
        });
        return;
      }

      const grid = document.createElement("div");
      grid.className = "catalog-grid";
      if (filtered.length === 1) grid.classList.add("is-single");
      if (filtered.length === 2) grid.classList.add("is-pair");
      if (filtered.length === 3) grid.classList.add("is-trio");
      for (const item of filtered) {
        grid.appendChild(renderProductCard(item, sym, { hideSeries: true }));
      }
      piecesMount.innerHTML = "";
      piecesMount.appendChild(grid);
    }

    function renderPriceTabs() {
      if (!priceTabsEl) return;
      if (lineItems.length < 6) {
        priceTabsEl.hidden = true;
        return;
      }
      priceTabsEl.hidden = false;
      priceTabsEl.innerHTML = "";
      for (const r of PRICE_RANGES) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "filter-tab";
        btn.textContent = r.label;
        btn.setAttribute("aria-pressed", String(activePrice === r.id));
        btn.addEventListener("click", () => {
          activePrice = r.id;
          renderPriceTabs();
          renderPieces();
        });
        priceTabsEl.appendChild(btn);
      }
    }

    renderPriceTabs();
    renderPieces();

    const others = lines.filter((l) => l.slug !== line.slug);
    if (otherBand && otherMount && others.length > 0) {
      otherBand.hidden = false;
      otherMount.innerHTML = others
        .map(
          (l) => `
          <a class="other-line-tile" data-line="${escapeHtml(l.slug)}" href="/c/${encodeURIComponent(l.slug)}">
            <div class="other-line-thumb">
              <img src="${escapeHtml(l.cardImage || l.heroMedia?.image || "")}" alt="${escapeHtml(
                l.cardAlt || l.name
              )}" loading="lazy">
            </div>
            <div>
              <h3>${escapeHtml(l.name)}</h3>
              <p>${escapeHtml(l.tagline || "")}</p>
            </div>
          </a>`
        )
        .join("");
    }
  } catch (err) {
    if (piecesMount) {
      piecesMount.innerHTML = `<div class="notice notice-warn">${escapeHtml(
        err?.message || "Could not load product line."
      )}</div>`;
    }
  }
}

init();
