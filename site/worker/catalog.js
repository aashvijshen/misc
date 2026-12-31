import siteConfig from "../config.json" with { type: "json" };
import rawCatalog from "../data/catalog.json" with { type: "json" };
import rawLines from "../data/lines.json" with { type: "json" };
import rawWorkshops from "../data/workshops.json" with { type: "json" };

export function getConfig(overrideConfig) {
  return overrideConfig || siteConfig;
}

export function getCatalogArray(overrideCatalog) {
  const source = overrideCatalog || rawCatalog;
  return Array.isArray(source) ? source : [];
}

export function getLinesArray(overrideLines) {
  const source = overrideLines || rawLines;
  if (!Array.isArray(source)) return [];
  return [...source].sort((a, b) => (Number(a.order) || 99) - (Number(b.order) || 99));
}

export function getLinesMap(overrideLines) {
  const map = new Map();
  for (const line of getLinesArray(overrideLines)) {
    if (line && typeof line.slug === "string" && line.slug.trim()) {
      map.set(line.slug.trim().toLowerCase(), line);
    }
  }
  return map;
}

export function getWorkshopsArray(overrideWorkshops) {
  const source = overrideWorkshops || rawWorkshops;
  return Array.isArray(source) ? source : [];
}

export function getCatalogMap(overrideCatalog) {
  const map = new Map();
  for (const item of getCatalogArray(overrideCatalog)) {
    if (item && typeof item.slug === "string" && item.slug.trim()) {
      map.set(item.slug.trim().toLowerCase(), item);
    }
  }
  return map;
}

export function getPublicConfig(config = siteConfig) {
  return {
    brandName: config.brandName,
    tagline: config.tagline,
    domain: config.domain,
    currency: config.currency || "INR",
    currencySymbol: config.currencySymbol || "₹",
    checkoutMode: config.checkoutMode === "inquiry" ? "inquiry" : "razorpay",
    serviceableStates: Array.isArray(config.serviceableStates) ? config.serviceableStates : ["ALL"],
    shipping: {
      flatRateInr: Number(config.shipping?.flatRateInr) || 0,
      freeAboveInr: Number(config.shipping?.freeAboveInr) || 0,
      dispatchSlaDays: config.shipping?.dispatchSlaDays || "4–7 business days",
      deliveryWindowDays: config.shipping?.deliveryWindowDays || "3–7 business days"
    },
    contact: {
      email: config.contact?.email || "",
      phoneDisplay: config.contact?.phoneDisplay || "",
      whatsappNumber: config.contact?.whatsappNumber || "",
      cityState: config.contact?.cityState || "",
      legalEntity: config.contact?.legalEntity || config.brandName,
      registeredAddress: config.contact?.registeredAddress || "",
      gstin: config.contact?.gstin || ""
    },
    customOrders: {
      bulkMinQty: Number(config.customOrders?.bulkMinQty) || 10,
      bulkLeadTime: config.customOrders?.bulkLeadTime || "1–3 weeks",
      acceptingCustom: config.customOrders?.acceptingCustom !== false
    },
    features: {
      workshops: Boolean(config.features?.workshops),
      studio: Boolean(config.features?.studio)
    },
    turnstileSiteKey: config.turnstileSiteKey || ""
  };
}

export async function getWeeklyUsedSlots(db) {
  const usedMap = new Map();
  if (!db) return usedMap;
  try {
    const res = await db
      .prepare(
        `SELECT oi.slug AS slug, COALESCE(SUM(oi.quantity), 0) AS used
         FROM order_items oi
         JOIN orders o ON o.id = oi.order_id
         WHERE o.status IN ('paid', 'fulfilled')
           AND o.created_at >= strftime('%Y-%m-%dT%H:%M:%fZ', 'now', '-7 days')
         GROUP BY oi.slug`
      )
      .all();

    for (const row of res.results || []) {
      usedMap.set(String(row.slug).toLowerCase(), Number(row.used) || 0);
    }
  } catch (err) {
    console.error("Failed to query weekly slot usage:", err?.message || err);
  }
  return usedMap;
}

export function buildRemainingSlotsMap(catalog, usedSlotsMap) {
  const remainingMap = new Map();
  for (const item of catalog) {
    const slug = String(item.slug || "").toLowerCase();
    const limit = Number(item.weeklySlotLimit) || 0;
    if (limit > 0) {
      const used = usedSlotsMap.get(slug) || 0;
      remainingMap.set(slug, Math.max(0, limit - used));
    } else {
      remainingMap.set(slug, null);
    }
  }
  return remainingMap;
}

export function buildPublicCatalog(catalog, usedSlotsMap) {
  const remainingMap = buildRemainingSlotsMap(catalog, usedSlotsMap);
  return catalog.map((item) => {
    const slug = String(item.slug || "").toLowerCase();
    const remainingSlots = remainingMap.get(slug);
    const soldOut = item.status === "sold_out" || (remainingSlots !== null && remainingSlots <= 0);
    return {
      slug,
      name: item.name,
      line: String(item.line || "misc").trim().toLowerCase(),
      vibe: item.vibe || "Desk & Scenes",
      series: item.series || "",
      category: item.category || "Collection",
      sample: Boolean(item.sample),
      priceInr: Math.round(Number(item.priceInr) || 0),
      shortLine: item.shortLine || "",
      description: item.description || "",
      dimensionsMm: item.dimensionsMm || "",
      scaleCue: item.scaleCue || "",
      inTheBox: Array.isArray(item.inTheBox) ? item.inTheBox.map((s) => String(s)) : [],
      material: item.material || "Matte PLA",
      leadTimeDays: item.leadTimeDays || "",
      status: soldOut ? "sold_out" : item.status || "made_to_order",
      remainingSlots,
      swatches: Array.isArray(item.swatches) ? item.swatches : [],
      personalization: item.personalization?.enabled
        ? {
            enabled: true,
            label: item.personalization.label || "Personalization",
            maxLength: Number(item.personalization.maxLength) || 20,
            extraInr: Math.max(0, Math.round(Number(item.personalization.extraInr) || 0))
          }
        : { enabled: false },
      careNotes: item.careNotes || "",
      media: Array.isArray(item.media) ? item.media : []
    };
  });
}
