import { initBagDrawer } from "./checkout.js";
import { escapeHtml, fetchBootstrap, hydrateSiteChrome, renderProductCard } from "./common.js";

const VIBE_ORDER = ["Playful", "Desk & Scenes", "Stone & Heritage"];

const PRICE_RANGES = [
  { id: "all", label: "Any price", match: () => true },
  { id: "under-1000", label: "Under ₹1,000", match: (p) => p < 1000 },
  { id: "1000-2500", label: "₹1,000 – ₹2,500", match: (p) => p >= 1000 && p <= 2500 },
  { id: "2500-plus", label: "₹2,500+", match: (p) => p > 2500 }
];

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

function sortVibes(vibes) {
  return [...vibes].sort((a, b) => {
    const ia = VIBE_ORDER.indexOf(a);
    const ib = VIBE_ORDER.indexOf(b);
    if (ia === -1 && ib === -1) return a.localeCompare(b);
    if (ia === -1) return 1;
    if (ib === -1) return -1;
    return ia - ib;
  });
}

function renderGrid(mount, items, sym) {
  const grid = document.createElement("div");
  grid.className = "catalog-grid";
  for (const item of items) {
    grid.appendChild(renderProductCard(item, sym));
  }
  mount.innerHTML = "";
  mount.appendChild(grid);
}

function renderShelves(mount, items, sym, onPickVibe) {
  const groups = new Map();
  for (const item of items) {
    const vibe = item.vibe || "Studio";
    if (!groups.has(vibe)) groups.set(vibe, []);
    groups.get(vibe).push(item);
  }

  const wrapper = document.createElement("div");
  wrapper.className = "vibe-shelves";

  for (const vibe of sortVibes(groups.keys())) {
    const groupItems = groups.get(vibe);
    const section = document.createElement("section");
    section.className = "vibe-shelf";
    section.setAttribute("aria-label", vibe);

    const head = document.createElement("div");
    head.className = "vibe-shelf-head";
    head.innerHTML = `
      <h2 class="vibe-shelf-title">${escapeHtml(vibe)}</h2>
      <button type="button" class="text-link" style="background:none;border-top:0;border-left:0;border-right:0;cursor:pointer;" data-open-vibe="${escapeHtml(
        vibe
      )}">
        View all &rarr;
      </button>
    `;
    head.querySelector("[data-open-vibe]")?.addEventListener("click", () => onPickVibe(vibe));

    const track = document.createElement("div");
    track.className = "shelf-track";
    for (const item of groupItems) {
      track.appendChild(renderProductCard(item, sym));
    }

    section.appendChild(head);
    section.appendChild(track);
    wrapper.appendChild(section);
  }

  mount.innerHTML = "";
  mount.appendChild(wrapper);
}

async function init() {
  const mount = document.getElementById("catalog-mount");
  const toolbar = document.getElementById("collection-toolbar");
  const vibeTabsEl = document.getElementById("vibe-tabs");
  const priceTabsEl = document.getElementById("price-tabs");
  const viewToggleEl = document.getElementById("view-toggle");
  const seriesSlotEl = document.getElementById("active-series-slot");

  try {
    const data = await fetchBootstrap();
    hydrateSiteChrome(data.site);
    initBagDrawer(data);

    const allItems = Array.isArray(data.items) ? data.items : [];
    const sym = data.site?.currencySymbol || "₹";

    if (allItems.length === 0) {
      if (toolbar) toolbar.hidden = true;
      renderEmptyCatalog(mount, data.site);
      return;
    }

    const vibes = ["All", ...sortVibes(new Set(allItems.map((i) => i.vibe || "Studio")))];
    const params = new URLSearchParams(window.location.search);
    const paramVibe = params.get("vibe") || "";
    const paramSeries = params.get("series") || "";

    let activeVibe = vibes.find((v) => v.toLowerCase() === paramVibe.toLowerCase()) || "All";
    let activeSeries =
      allItems.find((i) => i.series && i.series.toLowerCase() === paramSeries.toLowerCase())?.series || "";
    let activePrice = "all";
    let viewMode = "vibe"; // "vibe" | "grid"

    function syncUrl() {
      const next = new URLSearchParams();
      if (activeVibe !== "All") next.set("vibe", activeVibe);
      if (activeSeries) next.set("series", activeSeries);
      const qs = next.toString();
      const target = qs ? `${window.location.pathname}?${qs}` : window.location.pathname;
      window.history.replaceState(null, "", target);
    }

    function renderAll() {
      const priceMatcher = PRICE_RANGES.find((r) => r.id === activePrice)?.match || (() => true);
      const visible = allItems.filter((item) => {
        if (activeVibe !== "All" && (item.vibe || "Studio") !== activeVibe) return false;
        if (activeSeries && item.series !== activeSeries) return false;
        if (!priceMatcher(Number(item.priceInr) || 0)) return false;
        return true;
      });

      vibeTabsEl?.querySelectorAll(".filter-tab").forEach((btn) => {
        btn.setAttribute("aria-pressed", String(btn.dataset.vibe === activeVibe));
      });

      priceTabsEl?.querySelectorAll(".filter-tab").forEach((btn) => {
        btn.setAttribute("aria-pressed", String(btn.dataset.price === activePrice));
      });

      const canShowShelves = activeVibe === "All" && !activeSeries;
      if (viewToggleEl) {
        viewToggleEl.hidden = !canShowShelves;
        viewToggleEl.querySelectorAll(".view-toggle-btn").forEach((btn) => {
          btn.setAttribute("aria-pressed", String(btn.dataset.view === viewMode));
        });
      }

      if (seriesSlotEl) {
        if (activeSeries) {
          seriesSlotEl.hidden = false;
          seriesSlotEl.innerHTML = `
            <span class="active-series-pill">
              Series: ${escapeHtml(activeSeries)}
              <button type="button" id="clear-series-btn" aria-label="Clear series filter">&times;</button>
            </span>
          `;
          document.getElementById("clear-series-btn")?.addEventListener("click", () => {
            activeSeries = "";
            syncUrl();
            renderAll();
          });
        } else {
          seriesSlotEl.hidden = true;
          seriesSlotEl.innerHTML = "";
        }
      }

      if (visible.length === 0) {
        mount.innerHTML = `
          <div class="filter-empty">
            <p>No pieces match that combination yet.</p>
            <button type="button" class="btn btn-secondary" id="reset-filters-btn">Show all pieces</button>
          </div>
        `;
        document.getElementById("reset-filters-btn")?.addEventListener("click", () => {
          activeVibe = "All";
          activeSeries = "";
          activePrice = "all";
          syncUrl();
          renderAll();
        });
        return;
      }

      if (canShowShelves && viewMode === "vibe") {
        renderShelves(mount, visible, sym, (pickedVibe) => {
          activeVibe = pickedVibe;
          syncUrl();
          renderAll();
          window.scrollTo({ top: 0, behavior: "smooth" });
        });
      } else {
        renderGrid(mount, visible, sym);
      }
    }

    if (vibeTabsEl) {
      vibeTabsEl.innerHTML = "";
      for (const vibe of vibes) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "filter-tab";
        btn.dataset.vibe = vibe;
        btn.textContent = vibe;
        btn.addEventListener("click", () => {
          activeVibe = vibe;
          activeSeries = "";
          syncUrl();
          renderAll();
        });
        vibeTabsEl.appendChild(btn);
      }
    }

    if (priceTabsEl) {
      priceTabsEl.innerHTML = "";
      for (const range of PRICE_RANGES) {
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "filter-tab filter-tab-sm";
        btn.dataset.price = range.id;
        btn.textContent = range.label;
        btn.addEventListener("click", () => {
          activePrice = range.id;
          renderAll();
        });
        priceTabsEl.appendChild(btn);
      }
    }

    viewToggleEl?.querySelectorAll(".view-toggle-btn").forEach((btn) => {
      btn.addEventListener("click", () => {
        viewMode = btn.dataset.view === "grid" ? "grid" : "vibe";
        renderAll();
      });
    });

    if (toolbar) toolbar.hidden = false;
    renderAll();
  } catch (err) {
    mount.innerHTML = `<div class="notice notice-warn">${escapeHtml(
      err?.message || "Unable to load collection right now. Please refresh."
    )}</div>`;
  }
}

init();
