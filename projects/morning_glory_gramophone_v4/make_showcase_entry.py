#!/usr/bin/env python3
"""Regenerate showcase_catalog_entry.json for the Morning-Glory Gramophone from live project files (Ideator-05).

Reads the dfm_audit grams/time model used everywhere in PROJECT_LOG.md, carton_audit.json, economics_post_gst.json
and morning_glory_3mf_verification_report.json, lists every preview render, and stamps generatedAt + the newest
source mtime so a reviewer can see the entry is not stale. It also stamps newestStlMtime / oldestPreviewMtime and
previewsNewerThanStls, so a reviewer can confirm every render postdates the geometry it shows (Critic-02 v4.3 nit).
Schema follows tools/showcase/catalog_data.json items.

Usage: python3 make_showcase_entry.py
"""

import datetime
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
SLUG = "morning_glory_gramophone_v4"
PARTS = {"cabinet_drum.stl": 38.3, "swan_neck.stl": 9.8, "morning_glory_bloom.stl": 39.0, "record_platter.stl": 5.6,
         "tonearm.stl": 1.5, "ipomoea_bloom.stl": 39.2, "heart_leaf_clip.stl": 1.7}
CLASSIC = ["cabinet_drum.stl", "swan_neck.stl", "morning_glory_bloom.stl", "record_platter.stl", "tonearm.stl"]
IPOMOEA = ["cabinet_drum.stl", "swan_neck.stl", "ipomoea_bloom.stl", "record_platter.stl", "tonearm.stl",
           "heart_leaf_clip.stl"]
LABELS = {"studio_render.png": "Classic Studio Render", "studio_profile.png": "Classic Profile",
          "studio_closeup_tonearm.png": "Tonearm + Chrome Counterweight", "studio_closeup_joint.png": "Neck-to-Horn Joint",
          "studio_closeup_label.png": "Personalised Record Label", "edition_duo.png": "Classic + Ipomoea Editions",
          "ipomoea_hero.png": "Ipomoea Edition Hero", "ipomoea_profile.png": "Ipomoea Profile",
          "ipomoea_closeup_leaf.png": "Heart-Leaf Clip", "ipomoea_closeup_tonearm.png": "Ipomoea Tonearm",
          "label_samples.png": "Label Samples (English + Devanagari)", "carton_pack.png": "Knock-Down Carton Cutaway",
          "carton_plan_tier1.png": "Tier-1 Pack Plan (parts seated in EPE pockets)",
          "epe_dielines_preview.png": "EPE Die-Line Sheets (SVG/DXF preview)",
          "a1_3mf_plates_sheet.png": "A1 3MF Plates Sheet", "diagnostic_views.png": "Diagnostic Views",
          "label_sheet_A4_preview.png": "A4 Label Sheet Proof"}
DIAGNOSTIC = {"carton_pack.png", "carton_plan_tier1.png", "epe_dielines_preview.png", "a1_3mf_plates_sheet.png",
              "diagnostic_views.png", "label_sheet_A4_preview.png"}


def hours(files):
    return round(sum(PARTS[f] for f in files) / 22.0 + 0.12 * len(files), 2)


def main():
    carton = json.load(open(os.path.join(HERE, "carton_audit.json"), encoding="utf-8"))
    econ = json.load(open(os.path.join(HERE, "economics_post_gst.json"), encoding="utf-8"))
    tmf = json.load(open(os.path.join(HERE, "morning_glory_3mf_verification_report.json"), encoding="utf-8"))
    d2c = {r["edition"]: r for r in econ["rows"] if r["bom_tier"] == "MOQ 50+" and r["channel"] == "d2c_gst"}
    ob = carton["outer_box_mm"]
    media = []
    for f in sorted(os.listdir(os.path.join(HERE, "previews"))):
        if f in LABELS:
            media.append({"url": f"/media/{SLUG}/previews/{f}", "label": LABELS[f], "kind": "render",
                          "isDiagnostic": f in DIAGNOSTIC})
    sources = [os.path.join(HERE, f) for f in list(PARTS) + ["carton_audit.json", "economics_post_gst.json",
                                                             "morning_glory_3mf_verification_report.json",
                                                             "epe_dielines.svg", "epe_dielines.dxf"]]
    newest = max(os.path.getmtime(p) for p in sources)
    newest_stl = max(os.path.getmtime(os.path.join(HERE, f)) for f in PARTS)
    preview_paths = [os.path.join(HERE, "previews", m["url"].rsplit("/", 1)[-1]) for m in media]
    oldest_preview = min(os.path.getmtime(p) for p in preview_paths)
    iso = lambda t: datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    g_classic = round(sum(PARTS[f] for f in CLASSIC), 1)
    g_ipo = round(sum(PARTS[f] for f in IPOMOEA), 1)
    entry = {
        "id": SLUG, "slug": SLUG, "mctsNodeId": "266", "mctsLineage": ["102", "260", "266"],
        "name": "Music-box gramophone on an acacia base (Classic and flower editions)",  # plain name (aashvij 20a9f4c1)
        "summary": ("Wind-up 18-note music-box gramophone on an exposed uncut acacia plinth; personalised Devanagari/English "
                    "record label; real chrome-steel counterweight. Classic: silk-brass 8-pleat horn. Ipomoea: sakura-pink "
                    "5-star corolla, sage vine neck and snap-on heart leaf, stocked spools only."),
        "category": "Music Boxes & Keepsakes", "inDeck": True,
        "dimensions": "12.4 x 15.2 x 21.0 cm assembled (Ipomoea 12.6 wide; ships knock-down in 13.1 x 13.1 x 24.2 cm)",
        "filamentGrams": g_classic, "filamentRatePerKg": 1350, "printHours": hours(CLASSIC),
        "plateSwaps": 0.61, "assemblyMins": 5.5, "paintingMins": 0, "batchSize": 16,
        "bom": [{"name": "18-note top-wind rotating-shaft movement (MOQ 50+)", "cost": 280},
                {"name": "Uncut acacia coaster plinth (100 x 10 mm)", "cost": 65},
                {"name": "3M VHB 4910 die-cut ring + 2 squares", "cost": 8},
                {"name": "Personalised 21 mm record label (make_labels.py)", "cost": 1},
                {"name": "6.35 mm chrome-steel bearing ball counterweight", "cost": 1},
                {"name": f"3-ply RSC {ob[0]:.0f} x {ob[1]:.0f} x {ob[2]:.0f} mm + {carton['dielines']['sheets']}-sheet "
                         f"die-cut EPE set (>= {carton['min_foam_web_mm']:.2f} mm webs) + care card "
                         f"({carton['ceil_cm_volumetric_kg']:.2f} kg ceil-cm, {carton['chargeable_slab_kg']:.1f} kg slab)",
                 "cost": 47}],
        "price": 2299,
        "swatches": ["silk-antique-brass", "matte-cream", "matte-black"],
        "variants": [
            {"id": "classic", "name": "Classic (silk-brass horn; needs non-stocked silk brass + black spools)",
             "filamentGrams": g_classic, "printHours": hours(CLASSIC), "price": 2299, "deltaPrice": 0,
             "postGstD2cNetMarginPct": d2c["classic"]["net_margin_pct"],
             "postGstD2cNetPerPrinterHour": d2c["classic"]["net_per_printer_hour"]},
            {"id": "ipomoea", "name": "Flower edition (stocked spools: sakura-pink, botanical-sage, matte-cream, "
                                      "charcoal-slate, hemp-rope)",
             "filamentGrams": g_ipo, "printHours": hours(IPOMOEA), "price": 2299, "deltaPrice": 0,
             "swatches": ["sakura-pink", "botanical-sage", "matte-cream", "charcoal-slate", "hemp-rope"],
             "postGstD2cNetMarginPct": d2c["ipomoea"]["net_margin_pct"],
             "postGstD2cNetPerPrinterHour": d2c["ipomoea"]["net_per_printer_hour"]}],
        "scannedParts": [{"file": f, "estGrams": g} for f, g in PARTS.items()],
        "scannedGrams": g_classic, "scannedPrintHours": hours(CLASSIC),
        "media": media,
        "artifacts": {"cartonAudit": "carton_audit.json", "economics": "economics_post_gst.json",
                      "epeDielines": ["epe_dielines.svg", "epe_dielines.dxf"],
                      "cartonMinFoamWebMm": carton["min_foam_web_mm"], "cartonFoamOk": carton["foam_ok"],
                      "threeMfProduction": "morning_glory_a1_production_plates.3mf",
                      "threeMfExpress": "morning_glory_a1_express_byobject.3mf",
                      "threeMfReport": "morning_glory_3mf_verification_report.json",
                      "threeMfVerified": tmf["verified"], "labels": "make_labels.py"},
        "generatedAt": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "newestSourceMtime": iso(newest),
        "newestStlMtime": iso(newest_stl),
        "oldestPreviewMtime": iso(oldest_preview),
        "previewsNewerThanStls": oldest_preview >= newest_stl,
    }
    with open(os.path.join(HERE, "showcase_catalog_entry.json"), "w", encoding="utf-8") as fh:
        json.dump(entry, fh, indent=2, ensure_ascii=False)
    print(f"WROTE showcase_catalog_entry.json ({len(media)} media, classic {g_classic} g / {hours(CLASSIC)} h, "
          f"ipomoea {g_ipo} g / {hours(IPOMOEA)} h, generatedAt {entry['generatedAt']}, "
          f"previewsNewerThanStls {entry['previewsNewerThanStls']})")


if __name__ == "__main__":
    main()
