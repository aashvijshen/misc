import { addToBag } from "./cart.js";
import { initBagDrawer } from "./checkout.js";
import {
  escapeHtml,
  fetchBootstrap,
  formatInr,
  hydrateSiteChrome,
  mountTurnstile,
  renderProductCard
} from "./common.js";

function extractSlug() {
  const path = window.location.pathname;
  if (path.startsWith("/p/")) {
    return decodeURIComponent(path.slice(3).replace(/\/+$/, "")).toLowerCase();
  }
  const params = new URLSearchParams(window.location.search);
  return (params.get("slug") || "").trim().toLowerCase();
}

async function init() {
  const mount = document.getElementById("product-mount");
  const relatedMount = document.getElementById("related-mount");
  const crumbTitle = document.getElementById("crumb-title");

  try {
    const data = await fetchBootstrap();
    hydrateSiteChrome(data.site);
    const drawer = initBagDrawer(data);

    const slug = extractSlug();
    const allItems = Array.isArray(data.items) ? data.items : [];
    const item = allItems.find((i) => i.slug === slug);

    if (!item) {
      mount.innerHTML = `
        <div class="empty-gallery" style="grid-column:1/-1;">
          <div>
            <p class="eyebrow">Not Found</p>
            <h1>Piece not found.</h1>
            <p>This piece is not currently listed in the active collection.</p>
            <div class="empty-actions">
              <a class="btn btn-primary" href="/collection">Browse Collection</a>
              <a class="btn btn-secondary" href="/custom">Custom &amp; Bulk</a>
            </div>
          </div>
        </div>
      `;
      return;
    }

    if (crumbTitle) crumbTitle.textContent = item.name;
    document.title = `${item.name} — ${data.site.brandName}`;

    const sym = data.site.currencySymbol || "₹";
    const media = Array.isArray(item.media) ? item.media : [];
    const swatches = Array.isArray(item.swatches) ? item.swatches : [];
    let selectedSwatch = swatches[0]?.name || "";
    let personalizationValue = "";

    const computeDisplayPrice = () => {
      const extra =
        item.personalization?.enabled && personalizationValue.trim()
          ? Number(item.personalization.extraInr) || 0
          : 0;
      return formatInr(item.priceInr + extra, sym);
    };

    const metaLinks = [];
    if (item.series) {
      metaLinks.push(
        `<a href="/collection?series=${encodeURIComponent(item.series)}">${escapeHtml(item.series)} Series</a>`
      );
    }
    if (item.vibe) {
      metaLinks.push(
        `<a href="/collection?vibe=${encodeURIComponent(item.vibe)}">${escapeHtml(item.vibe)}</a>`
      );
    }

    mount.innerHTML = `
      <div>
        <div class="gallery-main">
          ${
            media[0]
              ? `<img id="main-product-img" src="${escapeHtml(media[0].src)}" alt="${escapeHtml(
                  media[0].alt || item.name
                )}">`
              : ""
          }
        </div>
        ${
          media.length > 1
            ? `<div class="gallery-thumbs" id="gallery-thumbs">
                ${media
                  .map(
                    (m, idx) => `
                  <button type="button" class="thumb-btn" data-thumb-idx="${idx}" aria-current="${
                      idx === 0 ? "true" : "false"
                    }" aria-label="View photo ${idx + 1}">
                    <img src="${escapeHtml(m.src)}" alt="">
                  </button>`
                  )
                  .join("")}
              </div>`
            : ""
        }
      </div>

      <div class="detail-panel">
        <div class="detail-series-link">
          <span>${metaLinks.join(" &middot; ") || escapeHtml(item.category || "Collection")}</span>
        </div>
        <h1>${escapeHtml(item.name)}</h1>
        <p class="detail-price" id="detail-price">${escapeHtml(computeDisplayPrice())}</p>
        <p class="detail-desc">${escapeHtml(item.description || item.shortLine || "")}</p>

        ${
          swatches.length > 0
            ? `<div class="option-group">
                <div class="option-label">
                  <span>Colorway</span>
                  <span id="selected-swatch-label">${escapeHtml(selectedSwatch)}</span>
                </div>
                <div class="swatch-list" id="swatch-list">
                  ${swatches
                    .map(
                      (s, idx) => `
                    <button type="button" class="swatch-btn" data-swatch="${escapeHtml(
                      s.name
                    )}" aria-pressed="${idx === 0 ? "true" : "false"}">
                      <span class="swatch-dot" style="background:${escapeHtml(s.hex || "#333")};"></span>
                      <span>${escapeHtml(s.name)}</span>
                    </button>`
                    )
                    .join("")}
                </div>
              </div>`
            : ""
        }

        ${
          item.personalization?.enabled
            ? `<div class="option-group field">
                <label for="personalization-input">
                  ${escapeHtml(item.personalization.label || "Optional Personalization")}
                  ${
                    item.personalization.extraInr > 0
                      ? `(+${escapeHtml(formatInr(item.personalization.extraInr, sym))})`
                      : ""
                  }
                </label>
                <input id="personalization-input" type="text" maxlength="${
                  Number(item.personalization.maxLength) || 20
                }" placeholder="Leave blank for standard edition">
              </div>`
            : ""
        }

        ${
          item.status === "sold_out"
            ? `<div class="notice notice-warn" style="margin-bottom:1rem;">
                 This week's print queue is full for ${escapeHtml(item.name)}. Leave your email below for the next batch.
               </div>
               <form id="waitlist-form" class="form-card" style="padding:1.25rem;">
                 <input type="text" name="website" class="hp-field" tabindex="-1" autocomplete="off" aria-hidden="true">
                 <div class="field"><label for="wl-name">Name *</label><input id="wl-name" name="name" required></div>
                 <div class="field"><label for="wl-email">Email *</label><input id="wl-email" name="email" type="email" required></div>
                 <div id="waitlist-turnstile" class="turnstile-slot"></div>
                 <button type="submit" class="btn btn-primary btn-full" id="wl-submit-btn">Join Next Batch Waitlist</button>
                 <div id="wl-feedback"></div>
               </form>`
            : `<button type="button" class="btn btn-primary btn-full" id="add-to-bag-btn">Add to Bag</button>
               ${
                 item.remainingSlots !== null
                   ? `<p class="field-hint mono" style="margin-top:0.65rem;">${item.remainingSlots} slot${
                       item.remainingSlots === 1 ? "" : "s"
                     } available this week</p>`
                   : ""
               }`
        }

        <a class="btn btn-secondary btn-full" style="margin-top:0.75rem;" href="/custom?mode=bulk&item=${encodeURIComponent(
          item.slug
        )}">
          Request Custom Edition or Bulk (10+)
        </a>

        <dl class="spec-list">
          ${
            item.dimensionsMm
              ? `<div class="spec-row"><dt>Dimensions</dt><dd class="mono">${escapeHtml(item.dimensionsMm)}</dd></div>`
              : ""
          }
          <div class="spec-row"><dt>Material</dt><dd>${escapeHtml(item.material || "Matte PLA")}</dd></div>
          <div class="spec-row"><dt>Origin</dt><dd>Made in India</dd></div>
          <div class="spec-row"><dt>Dispatch</dt><dd>${escapeHtml(
            item.leadTimeDays || data.site.shipping?.dispatchSlaDays || "4–7 business days"
          )}</dd></div>
          <div class="spec-row"><dt>Care</dt><dd>${escapeHtml(
            item.careNotes || "Indoor use only (<50 °C). Wipe with dry microfiber cloth."
          )}</dd></div>
        </dl>
      </div>
    `;

    const mainImg = document.getElementById("main-product-img");
    document.querySelectorAll("[data-thumb-idx]").forEach((btn) => {
      btn.addEventListener("click", () => {
        const idx = Number(btn.dataset.thumbIdx);
        if (mainImg && media[idx]) {
          mainImg.src = media[idx].src;
          mainImg.alt = media[idx].alt || item.name;
        }
        document.querySelectorAll("[data-thumb-idx]").forEach((b) =>
          b.setAttribute("aria-current", String(b === btn))
        );
      });
    });

    const swatchLabel = document.getElementById("selected-swatch-label");
    document.querySelectorAll("[data-swatch]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedSwatch = btn.dataset.swatch || "";
        if (swatchLabel) swatchLabel.textContent = selectedSwatch;
        document.querySelectorAll("[data-swatch]").forEach((b) =>
          b.setAttribute("aria-pressed", String(b === btn))
        );
      });
    });

    const persInput = document.getElementById("personalization-input");
    const priceEl = document.getElementById("detail-price");
    persInput?.addEventListener("input", () => {
      personalizationValue = persInput.value;
      if (priceEl) priceEl.textContent = computeDisplayPrice();
    });

    document.getElementById("add-to-bag-btn")?.addEventListener("click", () => {
      addToBag({
        slug: item.slug,
        swatch: selectedSwatch,
        personalization: personalizationValue.trim(),
        quantity: 1
      });
      drawer.open();
    });

    if (relatedMount) {
      const seriesSiblings = item.series
        ? allItems.filter((i) => i.slug !== item.slug && i.series === item.series)
        : [];
      const vibeSiblings = allItems
        .filter((i) => i.slug !== item.slug && i.vibe === item.vibe && (!item.series || i.series !== item.series))
        .slice(0, Math.max(0, 3 - seriesSiblings.length));

      const related = seriesSiblings.length > 0 ? [...seriesSiblings, ...vibeSiblings] : vibeSiblings;
      if (related.length > 0) {
        const headingText =
          seriesSiblings.length > 0 ? `More in ${item.series}` : `More in ${item.vibe || "Collection"}`;
        const moreHref =
          seriesSiblings.length > 0
            ? `/collection?series=${encodeURIComponent(item.series)}`
            : `/collection?vibe=${encodeURIComponent(item.vibe || "")}`;

        relatedMount.hidden = false;
        relatedMount.innerHTML = `
          <div class="editorial-head">
            <h2>${escapeHtml(headingText)}</h2>
            <a class="text-link" href="${moreHref}">See all &rarr;</a>
          </div>
          <div class="shelf-track" id="related-track"></div>
        `;
        const track = document.getElementById("related-track");
        for (const rel of related.slice(0, 3)) {
          track.appendChild(renderProductCard(rel, sym));
        }
      }
    }

    const wlForm = document.getElementById("waitlist-form");
    if (wlForm) {
      let tsHandle = null;
      mountTurnstile(document.getElementById("waitlist-turnstile"), data.site.turnstileSiteKey).then(
        (h) => (tsHandle = h)
      );
      wlForm.addEventListener("submit", async (e) => {
        e.preventDefault();
        const fb = document.getElementById("wl-feedback");
        const btn = document.getElementById("wl-submit-btn");
        btn.disabled = true;
        const fd = new FormData(wlForm);
        try {
          const res = await fetch("/api/inquiry", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              type: "waitlist",
              itemSlug: item.slug,
              website: String(fd.get("website") || ""),
              name: String(fd.get("name") || ""),
              email: String(fd.get("email") || ""),
              brief: `Next-batch waitlist request for ${item.name}`,
              turnstileToken: tsHandle?.getToken() || ""
            })
          });
          const resp = await res.json();
          if (!res.ok) {
            tsHandle?.reset();
            fb.innerHTML = `<div class="notice notice-warn">${escapeHtml(resp.error || "Could not submit.")}</div>`;
            btn.disabled = false;
            return;
          }
          fb.innerHTML = `<div class="notice notice-ok">Added to next-batch list (Ref: ${escapeHtml(
            resp.inquiryId
          )}).</div>`;
          wlForm.reset();
        } catch {
          fb.innerHTML = `<div class="notice notice-warn">Network error. Please retry.</div>`;
          btn.disabled = false;
        }
      });
    }
  } catch (err) {
    mount.innerHTML = `<div class="notice notice-warn">${escapeHtml(
      err?.message || "Could not load piece details."
    )}</div>`;
  }
}

init();
