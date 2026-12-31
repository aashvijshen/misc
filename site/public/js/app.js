import { initBagDrawer } from "./checkout.js";
import { escapeHtml, fetchBootstrap, hydrateSiteChrome } from "./common.js";

const LEGACY_VIBE_MAP = {
  playful: "misc",
  "desk & scenes": "snapscape",
  "stone & heritage": "vanashila"
};

function renderEmptyCatalog(mount, site) {
  const moq = site?.customOrders?.bulkMinQty || 10;
  mount.innerHTML = `
    <div class="empty-gallery">
      <div>
        <h2>First pieces dropping soon.</h2>
        <p>
          New studio releases will appear here once ready. Reach out for a bespoke commission or a batch of ${moq}+ in the meantime.
        </p>
        <div class="empty-actions">
          <a class="btn btn-primary" href="/custom?mode=custom">Custom Request</a>
          <a class="btn btn-secondary" href="/">Back Home</a>
        </div>
      </div>
    </div>
  `;
}

function renderLinesIndex(mount, lines) {
  const grid = document.createElement("div");
  grid.className = "lines-showcase-list";

  lines.forEach((line, idx) => {
    const imgSrc = line.heroMedia?.image || line.cardImage || "";
    const imgAlt = line.heroMedia?.alt || line.name;
    const card = document.createElement("a");
    card.className = "line-feature-card" + (idx % 2 === 1 ? " is-flipped" : "");
    card.href = `/c/${encodeURIComponent(line.slug)}`;
    card.dataset.line = line.slug;
    card.innerHTML = `
      <div class="line-feature-media">
        ${imgSrc ? `<img src="${escapeHtml(imgSrc)}" alt="${escapeHtml(imgAlt)}" loading="${idx < 2 ? "eager" : "lazy"}">` : ""}
      </div>
      <div class="line-feature-body">
        ${line.tagline ? `<p class="eyebrow">${escapeHtml(line.tagline)}</p>` : ""}
        <h2>${escapeHtml(line.name)}</h2>
        <p class="line-feature-desc">${escapeHtml(line.description || line.shortDesc || "")}</p>
        <span class="text-link">Explore line &rarr;</span>
      </div>
    `;
    grid.appendChild(card);
  });

  mount.innerHTML = "";
  mount.appendChild(grid);
}

async function init() {
  const mount = document.getElementById("catalog-mount");

  try {
    const data = await fetchBootstrap();
    const lines = Array.isArray(data.lines) ? data.lines : [];
    hydrateSiteChrome(data.site, lines);
    initBagDrawer(data);

    // Redirect legacy /collection?series=... or ?vibe=... links to their dedicated /c/<line> page
    const params = new URLSearchParams(window.location.search);
    const seriesParam = (params.get("series") || params.get("line") || "").trim().toLowerCase();
    const vibeParam = (params.get("vibe") || "").trim().toLowerCase();
    const targetSlug = seriesParam || LEGACY_VIBE_MAP[vibeParam] || "";
    if (targetSlug && lines.some((l) => l.slug === targetSlug)) {
      window.location.replace(`/c/${encodeURIComponent(targetSlug)}`);
      return;
    }

    if (lines.length === 0) {
      if (mount) renderEmptyCatalog(mount, data.site);
      return;
    }

    if (mount) renderLinesIndex(mount, lines);
  } catch (err) {
    if (mount) {
      mount.innerHTML = `<div class="notice notice-warn">${escapeHtml(
        err?.message || "Could not load collection."
      )}</div>`;
    }
  }
}

init();
