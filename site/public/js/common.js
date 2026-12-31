let bootstrapPromise = null;
let cachedLines = null;
let turnstileScriptPromise = null;
let razorpayScriptPromise = null;
let staticLogoPathsPromise = null;
let headerLogoMounted = false;
let dropdownBound = false;

export const DEFAULT_LINES = [
  { slug: "venera", name: "Venera", tagline: "Architectural lanterns" },
  { slug: "vanashila", name: "VanaShila", tagline: "Living ruins & moss basins" },
  { slug: "snapscape", name: "Snapscape", tagline: "Modular magnetic desk sets" },
  { slug: "pebbles", name: "Pebbles", tagline: "Connected presence stones" },
  { slug: "misc", name: "Misc", tagline: "Standalone lamps & desk pieces" }
];

const SVG_NS = "http://www.w3.org/2000/svg";
const LEFT_ARM_D = "M 478.8,209.9 L 388.4,76.9 L 258.8,224.5 L 120.3,224.5";
const RIGHT_ARM_D =
  "M 515.1,260.3 L 597.2,366.7 L 621.5,376.1 L 632.2,377.7 L 643.0,377.7 L 653.5,375.8 L 663.0,371.5 L 669.7,364.5 L 673.4,356.3 L 674.9,347.6 L 674.8,338.3 L 673.2,328.6 L 670.6,318.6 L 667.2,308.4 L 663.3,298.4 L 659.4,288.4 L 656.2,278.5 L 654.2,268.7 L 653.9,259.2 L 655.4,250.3 L 658.7,242.0 L 665.3,234.9 L 675.1,230.6 L 685.5,228.0 L 696.2,226.4 L 706.9,225.3 L 717.7,224.8 L 728.5,224.5 L 739.3,224.5 L 750.1,224.5 L 760.9,224.5 L 771.7,224.5 L 782.5,224.5 L 793.3,224.5 L 804.1,224.5 L 814.9,224.5 L 825.7,224.5 L 836.5,224.5 L 847.3,224.5 L 858.1,224.5 L 868.9,224.5 L 879.7,224.5";

function svgEl(tag, attrs = {}) {
  const el = document.createElementNS(SVG_NS, tag);
  for (const [k, v] of Object.entries(attrs)) {
    el.setAttribute(k, String(v));
  }
  return el;
}

function easeInOutCubic(t) {
  const x = Math.max(0, Math.min(1, t));
  return x < 0.5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2;
}

function easeOutBack(t, s = 1.35) {
  const x = Math.max(0, Math.min(1, t));
  const u = x - 1;
  return 1 + (s + 1) * u * u * u + s * u * u;
}

function lerp(a, b, t) {
  return a + (b - a) * t;
}

function mixInkClay(t) {
  const k = Math.max(0, Math.min(1, t));
  const r = Math.round(lerp(24, 200, k));
  const g = Math.round(lerp(24, 90, k));
  const b = Math.round(lerp(23, 50, k));
  return `rgb(${r},${g},${b})`;
}

function loadStaticLogoPaths() {
  if (!staticLogoPathsPromise) {
    staticLogoPathsPromise = fetch("/assets/maker_logo_static.svg")
      .then((res) => (res.ok ? res.text() : ""))
      .then((text) => {
        if (!text) return [];
        const doc = new DOMParser().parseFromString(text, "image/svg+xml");
        return Array.from(doc.querySelectorAll("path")).map((p) => p.getAttribute("d") || "").filter(Boolean);
      })
      .catch(() => []);
  }
  return staticLogoPathsPromise;
}

function mountAnimatedHeaderLogo() {
  if (headerLogoMounted) return;
  const headerImg = document.querySelector(".site-header img.brand-mark");
  const brandLink = headerImg?.closest(".brand-link");
  if (!headerImg || !brandLink) return;
  if (
    typeof requestAnimationFrame !== "function" ||
    typeof document.createElementNS !== "function" ||
    (typeof window.matchMedia === "function" &&
      window.matchMedia("(prefers-reduced-motion: reduce)").matches)
  ) {
    return;
  }

  headerLogoMounted = true;
  let svg = null;
  try {
  svg = svgEl("svg", {
    class: "brand-mark",
    viewBox: "0 0 1000 440",
    "aria-hidden": "true"
  });

  const animGroup = svgEl("g");
  const finalGroup = svgEl("g", { opacity: "0" });

  // Rotating capacitor stubs (visible during Beat 1 & 2 before lines expand)
  const stubL = svgEl("line", { stroke: "#181817", "stroke-width": "26.1", "stroke-linecap": "round" });
  const stubR = svgEl("line", { stroke: "#181817", "stroke-width": "26.1", "stroke-linecap": "round" });

  // Expanding Spark & Stroke traces (exact centerlines)
  const armL = svgEl("path", {
    d: LEFT_ARM_D,
    fill: "none",
    stroke: "#181817",
    "stroke-width": "26.1",
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    opacity: "0"
  });
  const armR = svgEl("path", {
    d: RIGHT_ARM_D,
    fill: "none",
    stroke: "#181817",
    "stroke-width": "26.1",
    "stroke-linecap": "round",
    "stroke-linejoin": "round",
    opacity: "0"
  });

  // Two parallel capacitor plates
  const plate1 = svgEl("line", { stroke: "#181817", "stroke-width": "26.1", "stroke-linecap": "round" });
  const plate2 = svgEl("line", { stroke: "#181817", "stroke-width": "26.1", "stroke-linecap": "round" });

  // Peak & valley solid nodes + left & right open terminal rings
  const peakDot = svgEl("circle", { cx: "388.4", cy: "76.9", r: "0", fill: "#181817" });
  const valleyDot = svgEl("circle", { cx: "597.2", cy: "366.7", r: "0", fill: "#181817" });
  const ringL = svgEl("circle", {
    cx: "84.65",
    cy: "224.5",
    r: "0",
    fill: "none",
    stroke: "#181817",
    "stroke-width": "24",
    opacity: "0"
  });
  const ringR = svgEl("circle", {
    cx: "915.35",
    cy: "224.5",
    r: "0",
    fill: "none",
    stroke: "#181817",
    "stroke-width": "24",
    opacity: "0"
  });

  animGroup.append(stubL, stubR, armL, armR, plate1, plate2, peakDot, valleyDot, ringL, ringR);
  svg.append(animGroup, finalGroup);

  let hasFinalPaths = false;
  loadStaticLogoPaths().then((paths) => {
    if (!paths.length) return;
    for (const d of paths) {
      finalGroup.appendChild(svgEl("path", { d, fill: "#181817", "fill-rule": "evenodd" }));
    }
    hasFinalPaths = true;
    if (!isPlaying && lastT >= 1.75) {
      animGroup.setAttribute("opacity", "0");
      finalGroup.setAttribute("opacity", "1");
    }
  });

  const leftLen = (typeof armL.getTotalLength === "function" && armL.getTotalLength()) || 495.7;
  const rightLen = (typeof armR.getTotalLength === "function" && armR.getTotalLength()) || 565.7;
  armL.setAttribute("stroke-dasharray", leftLen.toFixed(1));
  armR.setAttribute("stroke-dasharray", rightLen.toFixed(1));

  const CX = 496.925;
  const CY = 235.125;
  const HALF_GAP = 30.67;
  const HALF_LEN = 51.75;
  const INIT_STUB = 108.0;
  const SEG1_L = 160.8;
  const SEG1_R = 134.4;

  let rafId = null;
  let isPlaying = false;
  let lastT = 0;

  function renderAt(tSec) {
    lastT = tSec;

    if (tSec >= 1.75 && hasFinalPaths) {
      animGroup.setAttribute("opacity", "0");
      finalGroup.setAttribute("opacity", "1");
      return;
    }

    animGroup.setAttribute("opacity", "1");
    finalGroup.setAttribute("opacity", "0");

    // Beat 1 (0.00 - 0.35s): Horizontal capacitor (--||--)
    // Beat 2 (0.35 - 0.95s): Smooth +45 deg clockwise reorientation
    const pRot = easeInOutCubic((tSec - 0.35) / 0.60);
    const rad = (lerp(0, 45, pRot) * Math.PI) / 180;
    const cos = Math.cos(rad);
    const sin = Math.sin(rad);
    const cyCurr = lerp(224.5, CY, pRot);
    const slip = lerp(0, 4.985, pRot);

    const xf = (lx, ly) => [CX + lx * cos - ly * sin, cyCurr + lx * sin + ly * cos];

    const [p1ax, p1ay] = xf(-HALF_GAP, HALF_LEN - slip);
    const [p1bx, p1by] = xf(-HALF_GAP, -HALF_LEN - slip);
    const [p2ax, p2ay] = xf(HALF_GAP, HALF_LEN + slip);
    const [p2bx, p2by] = xf(HALF_GAP, -HALF_LEN + slip);

    plate1.setAttribute("x1", p1ax.toFixed(1));
    plate1.setAttribute("y1", p1ay.toFixed(1));
    plate1.setAttribute("x2", p1bx.toFixed(1));
    plate1.setAttribute("y2", p1by.toFixed(1));

    plate2.setAttribute("x1", p2ax.toFixed(1));
    plate2.setAttribute("y1", p2ay.toFixed(1));
    plate2.setAttribute("x2", p2bx.toFixed(1));
    plate2.setAttribute("y2", p2by.toFixed(1));

    // Warm terracotta tint on capacitor plates during rotation/launch
    const tint = tSec >= 0.35 && tSec <= 1.38 ? Math.pow(Math.sin(((tSec - 0.35) / 1.03) * Math.PI), 1.05) * 0.9 : 0;
    const plateCol = mixInkClay(tint);
    plate1.setAttribute("stroke", plateCol);
    plate2.setAttribute("stroke", plateCol);

    if (tSec < 0.95) {
      const [p1mx, p1my] = xf(-HALF_GAP, -slip);
      const [p2mx, p2my] = xf(HALF_GAP, slip);
      const angL = (lerp(-180, -124.19, pRot) * Math.PI) / 180;
      const angR = (lerp(0, 52.33, pRot) * Math.PI) / 180;

      stubL.setAttribute("opacity", "1");
      stubR.setAttribute("opacity", "1");
      stubL.setAttribute("x1", p1mx.toFixed(1));
      stubL.setAttribute("y1", p1my.toFixed(1));
      stubL.setAttribute("x2", (p1mx + INIT_STUB * Math.cos(angL)).toFixed(1));
      stubL.setAttribute("y2", (p1my + INIT_STUB * Math.sin(angL)).toFixed(1));

      stubR.setAttribute("x1", p2mx.toFixed(1));
      stubR.setAttribute("y1", p2my.toFixed(1));
      stubR.setAttribute("x2", (p2mx + INIT_STUB * Math.cos(angR)).toFixed(1));
      stubR.setAttribute("y2", (p2my + INIT_STUB * Math.sin(angR)).toFixed(1));

      armL.setAttribute("opacity", "0");
      armR.setAttribute("opacity", "0");
      peakDot.setAttribute("r", "0");
      valleyDot.setAttribute("r", "0");
      ringL.setAttribute("opacity", "0");
      ringR.setAttribute("opacity", "0");
    } else {
      // Beat 3 (0.95 - 1.75s): Unbroken outward expansion along exact Spark & Stroke paths
      stubL.setAttribute("opacity", "0");
      stubR.setAttribute("opacity", "0");
      armL.setAttribute("opacity", "1");
      armR.setAttribute("opacity", "1");

      const pExp = easeInOutCubic((tSec - 0.95) / 0.78);
      const currL = lerp(INIT_STUB, leftLen, pExp);
      const currR = lerp(INIT_STUB, rightLen, pExp);

      armL.setAttribute("stroke-dashoffset", Math.max(0, leftLen - currL).toFixed(1));
      armR.setAttribute("stroke-dashoffset", Math.max(0, rightLen - currR).toFixed(1));

      const peakT = (currL - (SEG1_L - 22)) / 65;
      const valleyT = (currR - (SEG1_R - 22)) / 65;
      peakDot.setAttribute("r", peakT > 0 ? (34.2 * easeOutBack(peakT)).toFixed(1) : "0");
      valleyDot.setAttribute("r", valleyT > 0 ? (29.25 * easeOutBack(valleyT)).toFixed(1) : "0");

      const ringLT = (currL - (leftLen - 22)) / 24;
      const ringRT = (currR - (rightLen - 22)) / 24;
      if (ringLT > 0) {
        ringL.setAttribute("opacity", "1");
        ringL.setAttribute("r", (25.95 * easeOutBack(ringLT)).toFixed(1));
      } else {
        ringL.setAttribute("opacity", "0");
      }
      if (ringRT > 0) {
        ringR.setAttribute("opacity", "1");
        ringR.setAttribute("r", (25.95 * easeOutBack(ringRT)).toFixed(1));
      } else {
        ringR.setAttribute("opacity", "0");
      }
    }
  }

  function play() {
    if (isPlaying) return;
    isPlaying = true;
    if (rafId) cancelAnimationFrame(rafId);

    const start = performance.now();
    renderAt(0);

    function step(now) {
      try {
        const elapsedSec = (now - start) / 1000;
        renderAt(elapsedSec);
        if (elapsedSec < 1.8) {
          rafId = requestAnimationFrame(step);
        } else {
          rafId = null;
          isPlaying = false;
          renderAt(1.8);
        }
      } catch {
        rafId = null;
        isPlaying = false;
        if (svg && svg.isConnected) svg.replaceWith(headerImg);
      }
    }

    rafId = requestAnimationFrame(step);
  }

  // Render initial frame before swapping out the static <img> so it can never blank out
  renderAt(0);
  headerImg.replaceWith(svg);

  // Play smoothly once right after paint, settle as crisp static logo, replay on hover
  requestAnimationFrame(() => play());
  brandLink.addEventListener("mouseenter", () => play());
  } catch {
    headerLogoMounted = false;
    if (svg && svg.isConnected) svg.replaceWith(headerImg);
  }
}

function renderDropdownMenu(menu, lines) {
  const path = typeof window !== "undefined" ? window.location.pathname.replace(/\/+$/, "") : "";
  menu.innerHTML =
    lines
      .map((line) => {
        const href = `/c/${encodeURIComponent(line.slug)}`;
        const active = path === href;
        return `
          <a class="nav-drop-item" href="${href}" role="menuitem"${active ? ' aria-current="page"' : ""}>
            <span class="nav-drop-name">${escapeHtml(line.name)}</span>
            ${line.tagline ? `<span class="nav-drop-tag">${escapeHtml(line.tagline)}</span>` : ""}
          </a>`;
      })
      .join("") +
    `<a class="nav-drop-all" href="/collection" role="menuitem">View all lines &rarr;</a>`;
}

function mountCollectionDropdown(lines = DEFAULT_LINES) {
  if (typeof document === "undefined") return;
  const list = Array.isArray(lines) && lines.length > 0 ? lines : DEFAULT_LINES;
  const nav = document.querySelector(".site-nav");
  if (!nav) return;

  let wrap = nav.querySelector(".nav-dropdown");
  if (!wrap) {
    const link = nav.querySelector('a.nav-link[href="/collection"]');
    if (!link) return;
    wrap = document.createElement("div");
    wrap.className = "nav-dropdown";

    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "nav-drop-btn";
    btn.setAttribute("aria-label", "Show product lines");
    btn.setAttribute("aria-haspopup", "true");
    btn.setAttribute("aria-expanded", "false");
    btn.innerHTML =
      '<svg width="12" height="12" viewBox="0 0 12 12" fill="none" aria-hidden="true"><path d="M2.5 4.5L6 8L9.5 4.5" stroke="currentColor" stroke-width="1.5" stroke-linecap="round" stroke-linejoin="round"/></svg>';

    const menu = document.createElement("div");
    menu.className = "nav-drop-menu";
    menu.setAttribute("role", "menu");
    menu.setAttribute("aria-label", "Product lines");

    link.parentNode.insertBefore(wrap, link);
    wrap.append(link, btn, menu);

    const setOpen = (open) => {
      wrap.classList.toggle("is-open", open);
      btn.setAttribute("aria-expanded", String(open));
    };

    btn.addEventListener("click", (ev) => {
      ev.preventDefault();
      ev.stopPropagation();
      setOpen(!wrap.classList.contains("is-open"));
    });

    wrap.addEventListener("keydown", (ev) => {
      if (ev.key === "Escape") {
        setOpen(false);
        btn.focus();
      }
    });

    if (!dropdownBound) {
      dropdownBound = true;
      document.addEventListener("click", (ev) => {
        if (!wrap.contains(ev.target)) setOpen(false);
      });
    }
  }

  const path = typeof window !== "undefined" ? window.location.pathname : "";
  const link = wrap.querySelector('a.nav-link[href="/collection"]');
  if (link && (path.startsWith("/c/") || path.startsWith("/p/"))) {
    link.setAttribute("aria-current", "page");
  }

  const menu = wrap.querySelector(".nav-drop-menu");
  if (menu) renderDropdownMenu(menu, list);
}

function initImmediateChrome() {
  mountAnimatedHeaderLogo();
  mountCollectionDropdown(cachedLines || DEFAULT_LINES);
}

if (document.readyState === "loading") {
  document.addEventListener("DOMContentLoaded", initImmediateChrome, { once: true });
} else {
  initImmediateChrome();
}

export function escapeHtml(value) {
  return String(value ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

export function formatInr(rupees, symbol = "₹") {
  const n = Math.round(Number(rupees) || 0);
  return `${symbol}${n.toLocaleString("en-IN")}`;
}

export function renderProductCard(item, sym = "₹", options = {}) {
  const primary = item.media?.find((m) => m.role === "primary") || item.media?.[0];
  const hover = item.media?.find((m) => m.role === "hover") || item.media?.[1];

  const statusBadge =
    item.status === "sold_out"
      ? `<span class="card-status">Next Batch Soon</span>`
      : item.remainingSlots !== null && item.remainingSlots <= 3
        ? `<span class="card-status">${item.remainingSlots} slot${item.remainingSlots === 1 ? "" : "s"} left</span>`
        : "";

  const lineSlug = item.line || (item.series ? String(item.series).toLowerCase() : "");
  const seriesHtml =
    !options.hideSeries && item.series
      ? `<span class="card-series"><a href="/c/${encodeURIComponent(lineSlug)}">${escapeHtml(
          item.series
        )}</a></span>`
      : "";

  const card = document.createElement("article");
  card.className = "product-card";
  if (item.vibe) card.dataset.vibe = item.vibe;

  card.innerHTML = `
    <a href="/p/${encodeURIComponent(item.slug)}" class="card-media-wrap">
      ${
        primary
          ? `<img class="card-media card-media-primary" src="${escapeHtml(primary.src)}" alt="${escapeHtml(
              primary.alt || item.name
            )}" loading="lazy">`
          : ""
      }
      ${
        hover
          ? `<img class="card-media card-media-hover" src="${escapeHtml(hover.src)}" alt="" aria-hidden="true" loading="lazy">`
          : ""
      }
      ${statusBadge}
    </a>
    <div class="card-body">
      ${seriesHtml}
      <div class="card-meta">
        <h3 class="card-title"><a href="/p/${encodeURIComponent(item.slug)}">${escapeHtml(item.name)}</a></h3>
        <span class="card-price">${escapeHtml(formatInr(item.priceInr, sym))}</span>
      </div>
      <p class="card-sub">${escapeHtml(item.shortLine || item.material || "")}</p>
    </div>
  `;
  return card;
}

export async function fetchBootstrap() {
  if (!bootstrapPromise) {
    bootstrapPromise = fetch("/api/catalog", {
      headers: { Accept: "application/json" }
    })
      .then((res) => {
        if (!res.ok) throw new Error(`Catalog load failed (${res.status})`);
        return res.json();
      })
      .then((data) => {
        if (Array.isArray(data?.lines) && data.lines.length > 0) {
          cachedLines = data.lines;
        }
        return data;
      })
      .catch((err) => {
        bootstrapPromise = null;
        throw err;
      });
  }
  return bootstrapPromise;
}

export function hydrateSiteChrome(site, lines) {
  mountAnimatedHeaderLogo();
  if (Array.isArray(lines) && lines.length > 0) {
    cachedLines = lines;
  }
  mountCollectionDropdown(cachedLines || DEFAULT_LINES);
  if (!site) return;

  document.querySelectorAll("[data-brand-name]").forEach((el) => {
    el.textContent = site.brandName;
  });
  document.querySelectorAll("[data-dispatch-sla]").forEach((el) => {
    el.textContent = site.shipping?.dispatchSlaDays || "4–7 business days";
  });
  document.querySelectorAll("[data-delivery-window]").forEach((el) => {
    el.textContent = site.shipping?.deliveryWindowDays || "3–7 business days after dispatch";
  });
  document.querySelectorAll("[data-shipping-detail]").forEach((el) => {
    const flat = site.shipping?.flatRateInr || 0;
    const freeAbove = site.shipping?.freeAboveInr || 0;
    if (flat === 0) {
      el.textContent = "Complimentary tracked shipping on all orders.";
    } else if (freeAbove > 0) {
      el.textContent = `Flat ${formatInr(flat, site.currencySymbol)} shipping; free on orders of ${formatInr(
        freeAbove,
        site.currencySymbol
      )} and above.`;
    } else {
      el.textContent = `Flat ${formatInr(flat, site.currencySymbol)} shipping per order.`;
    }
  });
  document.querySelectorAll("[data-city-state]").forEach((el) => {
    if (site.contact?.cityState) el.textContent = site.contact.cityState;
  });
  document.querySelectorAll("[data-domain]").forEach((el) => {
    if (site.domain) el.textContent = site.domain;
  });
  document.querySelectorAll("[data-legal-entity]").forEach((el) => {
    el.textContent = site.contact?.legalEntity || site.brandName;
  });
  document.querySelectorAll("[data-registered-address]").forEach((el) => {
    if (site.contact?.registeredAddress) el.textContent = site.contact.registeredAddress;
  });
  document.querySelectorAll("[data-contact-email]").forEach((el) => {
    if (site.contact?.email) {
      el.textContent = site.contact.email;
      if (el.tagName === "A") el.setAttribute("href", `mailto:${site.contact.email}`);
    }
  });
  document.querySelectorAll("[data-contact-phone]").forEach((el) => {
    if (site.contact?.phoneDisplay) el.textContent = site.contact.phoneDisplay;
  });

  const phoneRow = document.getElementById("phone-row");
  if (phoneRow && site.contact?.phoneDisplay) {
    phoneRow.hidden = false;
  }

  const addressRow = document.getElementById("address-row");
  if (addressRow && site.contact?.registeredAddress) {
    addressRow.hidden = false;
  }

  const gstinRow = document.getElementById("gstin-row");
  const gstinEl = document.querySelector("[data-gstin]");
  if (gstinRow && gstinEl && site.contact?.gstin) {
    gstinEl.textContent = site.contact.gstin;
    gstinRow.hidden = false;
  }

  if (document.title.includes("Sparks & Strokes") && site.brandName !== "Sparks & Strokes") {
    document.title = document.title.replace("Sparks & Strokes", site.brandName);
  }

  const footer = document.getElementById("site-footer");
  if (footer) {
    const year = new Date().getFullYear();
    footer.innerHTML = `
      <div class="container">
        <div class="footer-grid">
          <a class="brand-link" href="/">
            <img class="brand-mark" src="/assets/maker_logo_static.svg" alt="" width="64" height="28">
            <span class="brand-name">${escapeHtml(site.brandName)}</span>
          </a>
          <div class="footer-links">
            <a href="/collection">Collection</a>
            <a href="/custom">Custom</a>
            <a href="/policies">Policies</a>
            <a href="/policies#privacy">Privacy</a>
            <a href="/policies#contact">Contact</a>
          </div>
        </div>
        <div class="footer-bottom">
          <span>&copy; ${year} ${escapeHtml(site.contact?.legalEntity || site.brandName)}</span>
          <span>Made in India</span>
        </div>
      </div>
    `;
    scheduleGujaji(footer);
  }
}

function scheduleGujaji(footer) {
  try {
    if (!footer || (footer.dataset.gujajiScheduled === "1" && footer.querySelector(".gujaji-lane"))) {
      return;
    }
    delete footer.dataset.gujajiMounted;
    footer.dataset.gujajiScheduled = "1";
    const load = (forceStatic = false) => {
      import("/gujaji/gujaji.js")
        .then((mod) => mod?.mountGujaji?.(footer, { forceStatic }))
        .catch(() => {});
    };
    if (typeof IntersectionObserver !== "function") {
      load(true);
      return;
    }
    const io = new IntersectionObserver(
      (entries) => {
        if (!entries.some((e) => e.isIntersecting)) return;
        io.disconnect();
        load(false);
      },
      { rootMargin: "200px 0px" }
    );
    io.observe(footer);
  } catch {
    // Keep footer untouched if mascot loading fails
  }
}

export function loadTurnstileScript() {
  if (window.turnstile) return Promise.resolve(window.turnstile);
  if (!turnstileScriptPromise) {
    turnstileScriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit";
      script.async = true;
      script.defer = true;
      script.onload = () => resolve(window.turnstile);
      script.onerror = () => {
        turnstileScriptPromise = null;
        reject(new Error("Could not load Cloudflare Turnstile."));
      };
      document.head.appendChild(script);
    });
  }
  return turnstileScriptPromise;
}

export async function mountTurnstile(container, siteKey, onToken) {
  if (!container || !siteKey) {
    return {
      getToken: () => "",
      reset: () => {}
    };
  }

  let currentToken = "";
  let widgetId = null;

  try {
    const ts = await loadTurnstileScript();
    container.innerHTML = "";
    widgetId = ts.render(container, {
      sitekey: siteKey,
      theme: "light",
      callback: (token) => {
        currentToken = token;
        onToken?.(token);
      },
      "expired-callback": () => {
        currentToken = "";
        onToken?.("");
      },
      "error-callback": () => {
        currentToken = "";
        onToken?.("");
      }
    });
  } catch {
    container.innerHTML = `<p class="field-hint">Verification widget could not load. Please disable strict script blockers and reload.</p>`;
  }

  return {
    getToken: () => currentToken,
    reset: () => {
      currentToken = "";
      if (widgetId !== null && window.turnstile) {
        window.turnstile.reset(widgetId);
      }
    }
  };
}

export function loadRazorpayScript() {
  if (window.Razorpay) return Promise.resolve(window.Razorpay);
  if (!razorpayScriptPromise) {
    razorpayScriptPromise = new Promise((resolve, reject) => {
      const script = document.createElement("script");
      script.src = "https://checkout.razorpay.com/v1/checkout.js";
      script.async = true;
      script.onload = () => resolve(window.Razorpay);
      script.onerror = () => {
        razorpayScriptPromise = null;
        reject(new Error("Could not load Razorpay Checkout."));
      };
      document.head.appendChild(script);
    });
  }
  return razorpayScriptPromise;
}
