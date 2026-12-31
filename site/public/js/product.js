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
    const allLines = Array.isArray(data.lines) ? data.lines : [];
    hydrateSiteChrome(data.site, allLines);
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

    const itemLineSlug = item.line || "misc";
    const lineObj = allLines.find((l) => l.slug === itemLineSlug);
    const lineName = lineObj?.name || item.series || "Misc";
    const lineHref = `/c/${encodeURIComponent(itemLineSlug)}`;

    const crumbEl = document.querySelector(".breadcrumb");
    if (crumbEl) {
      crumbEl.innerHTML = `<a href="/collection">Collection</a> / <a href="${lineHref}">${escapeHtml(
        lineName
      )}</a> / <span id="crumb-title">${escapeHtml(item.name)}</span>`;
    } else if (crumbTitle) {
      crumbTitle.textContent = item.name;
    }
    document.title = `${item.name} — ${data.site.brandName}`;

    const sym = data.site.currencySymbol || "₹";
    const media = Array.isArray(item.media) ? item.media : [];
    const swatches = Array.isArray(item.swatches) ? item.swatches : [];
    const inTheBox = Array.isArray(item.inTheBox) ? item.inTheBox : [];
    let activeMediaIdx = 0;
    let selectedSwatch = swatches[0]?.name || "";
    let personalizationValue = "";

    const computeDisplayPrice = () => {
      const extra =
        item.personalization?.enabled && personalizationValue.trim()
          ? Number(item.personalization.extraInr) || 0
          : 0;
      return formatInr(item.priceInr + extra, sym);
    };

    const metaLinks = [`<a href="${lineHref}">${escapeHtml(lineName)}</a>`];
    if (item.category) {
      metaLinks.push(`<span>${escapeHtml(item.category)}</span>`);
    }

    mount.innerHTML = `
      <div>
        <div class="gallery-main${media.length > 0 ? " is-zoomable" : ""}" id="gallery-main">
          ${
            media[0]
              ? `<button type="button" class="gallery-zoom-btn" id="gallery-zoom-btn" aria-label="Zoom image">
                   <img id="main-product-img" src="${escapeHtml(media[0].src)}" alt="${escapeHtml(
                     media[0].alt || item.name
                   )}">
                   <span class="gallery-zoom-hint mono" aria-hidden="true">Zoom</span>
                 </button>`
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
                <p class="swatch-note" id="swatch-note">Pictured finish may differ; made to order in <strong>${escapeHtml(
                  selectedSwatch
                )}</strong>.</p>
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
                 data.site.checkoutMode === "inquiry"
                   ? `<p class="checkout-mode-note">No upfront payment — submit your bag and we&rsquo;ll confirm availability and share a payment link.</p>`
                   : ""
               }
               ${
                 item.remainingSlots !== null
                   ? `<p class="field-hint mono" style="margin-top:0.55rem;">${item.remainingSlots} slot${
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

        ${
          inTheBox.length > 0
            ? `<div class="in-the-box">
                 <h2 class="in-the-box-title mono">What&rsquo;s in the box</h2>
                 <ul>
                   ${inTheBox.map((entry) => `<li>${escapeHtml(entry)}</li>`).join("")}
                 </ul>
               </div>`
            : ""
        }

        <dl class="spec-list">
          ${
            item.dimensionsMm
              ? `<div class="spec-row"><dt>Dimensions</dt><dd><span class="mono">${escapeHtml(
                  item.dimensionsMm
                )}</span>${
                  item.scaleCue ? `<span class="scale-cue">${escapeHtml(item.scaleCue)}</span>` : ""
                }</dd></div>`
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
    function setActiveMedia(idx) {
      if (!media.length) return;
      activeMediaIdx = ((idx % media.length) + media.length) % media.length;
      if (mainImg && media[activeMediaIdx]) {
        mainImg.src = media[activeMediaIdx].src;
        mainImg.alt = media[activeMediaIdx].alt || item.name;
      }
      document.querySelectorAll("[data-thumb-idx]").forEach((b) =>
        b.setAttribute("aria-current", String(Number(b.dataset.thumbIdx) === activeMediaIdx))
      );
    }

    document.querySelectorAll("[data-thumb-idx]").forEach((btn) => {
      btn.addEventListener("click", () => setActiveMedia(Number(btn.dataset.thumbIdx)));
    });

    // Click-to-zoom lightbox
    function openLightbox() {
      if (!media.length) return;
      document.getElementById("product-lightbox")?.remove();
      const lb = document.createElement("div");
      lb.id = "product-lightbox";
      lb.className = "lightbox";
      lb.setAttribute("role", "dialog");
      lb.setAttribute("aria-modal", "true");
      lb.setAttribute("aria-label", `${item.name} image viewer`);
      const showNav = media.length > 1;
      lb.innerHTML = `
        <button type="button" class="lightbox-close" aria-label="Close zoom">&times;</button>
        ${showNav ? '<button type="button" class="lightbox-nav is-prev" aria-label="Previous photo">&lsaquo;</button>' : ""}
        <figure class="lightbox-figure">
          <img id="lightbox-img" src="" alt="">
          <figcaption id="lightbox-cap" class="mono"></figcaption>
        </figure>
        ${showNav ? '<button type="button" class="lightbox-nav is-next" aria-label="Next photo">&rsaquo;</button>' : ""}
      `;
      document.body.append(lb);
      const lbImg = lb.querySelector("#lightbox-img");
      const lbCap = lb.querySelector("#lightbox-cap");
      const syncLb = () => {
        const m = media[activeMediaIdx];
        if (!m) return;
        lbImg.src = m.src;
        lbImg.alt = m.alt || item.name;
        lbCap.textContent = showNav ? `${activeMediaIdx + 1} / ${media.length}` : item.name;
      };
      const close = () => {
        document.removeEventListener("keydown", onKey);
        lb.remove();
      };
      const onKey = (ev) => {
        if (ev.key === "Escape") close();
        if (showNav && ev.key === "ArrowLeft") {
          setActiveMedia(activeMediaIdx - 1);
          syncLb();
        }
        if (showNav && ev.key === "ArrowRight") {
          setActiveMedia(activeMediaIdx + 1);
          syncLb();
        }
      };
      lb.querySelector(".lightbox-close")?.addEventListener("click", close);
      lb.querySelector(".is-prev")?.addEventListener("click", () => {
        setActiveMedia(activeMediaIdx - 1);
        syncLb();
      });
      lb.querySelector(".is-next")?.addEventListener("click", () => {
        setActiveMedia(activeMediaIdx + 1);
        syncLb();
      });
      lb.addEventListener("click", (ev) => {
        if (ev.target === lb) close();
      });
      document.addEventListener("keydown", onKey);
      syncLb();
      lb.querySelector(".lightbox-close")?.focus();
    }
    document.getElementById("gallery-zoom-btn")?.addEventListener("click", openLightbox);

    const swatchLabel = document.getElementById("selected-swatch-label");
    const swatchNote = document.getElementById("swatch-note");
    document.querySelectorAll("[data-swatch]").forEach((btn) => {
      btn.addEventListener("click", () => {
        selectedSwatch = btn.dataset.swatch || "";
        if (swatchLabel) swatchLabel.textContent = selectedSwatch;
        if (swatchNote) {
          swatchNote.innerHTML = `Pictured finish may differ; made to order in <strong>${escapeHtml(
            selectedSwatch
          )}</strong>.`;
        }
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
      // Strictly keep related items inside the same product line (never mix unrelated worlds)
      const sameLine = allItems.filter((i) => i.slug !== item.slug && (i.line || "misc") === itemLineSlug);
      relatedMount.hidden = false;
      if (sameLine.length > 0) {
        relatedMount.innerHTML = `
          <div class="editorial-head">
            <h2>More in ${escapeHtml(lineName)}</h2>
            <a class="text-link" href="${lineHref}">See line &rarr;</a>
          </div>
          <div class="shelf-track" id="related-track"></div>
        `;
        const track = document.getElementById("related-track");
        for (const rel of sameLine.slice(0, 3)) {
          track.appendChild(renderProductCard(rel, sym, { hideSeries: true }));
        }
      } else {
        relatedMount.innerHTML = `
          <div class="line-return-bar">
            <a class="text-link" href="${lineHref}">&larr; Back to ${escapeHtml(lineName)}</a>
            <a class="text-link" href="/collection">Explore other lines &rarr;</a>
          </div>
        `;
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
