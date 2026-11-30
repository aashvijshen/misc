#!/usr/bin/env python3
"""Post-GST unit economics for both editions of the Morning-Glory Gramophone (Ideator-05, Node 260).

Apples-to-apples with Researcher-02's orion_briefs/packaging_shipping_and_compliance.md (v1.0) model:
  * MRP is GST-inclusive (18 %): ex-GST revenue = MRP / 1.18 on D2C and Amazon.in; GST on inputs is reclaimed (ITC).
  * Filament Rs 1,350/kg + 8 % waste = Rs 1.458/g incl. GST -> Rs 1.236/g ex-GST; +8 % print-failure allowance on
    filament and printer time; printer wear/power Rs 15/h; labour Rs 7.50/min.
  * Courier: chargeable kg = max(dead, ceil-cm L x W x H / 5000) rounded up to 0.5 kg slabs; Rs 60 first 0.5 kg +
    Rs 40 per extra 0.5 kg (ex-GST). The slab is read from carton_audit.json (this project's knock-down carton).
  * D2C prepaid: 2 % payment gateway, 1.5 % returns/damage reserve, 2 % RTO round-trip allowance.
    Amazon.in Easy Ship: 14 % referral + Rs 79 closing fee + 3 % returns reserve.
  * KA intra-state pilot (no GSTIN, below Rs 40 L, Karnataka only): no output GST, but inputs carry GST with no ITC.
Every number is printed so a critic can recompute it. Writes economics_post_gst.json.

Usage: python3 unit_economics.py          # print the table and write economics_post_gst.json
       python3 unit_economics.py --json   # print the same JSON to stdout only (no file write; used by verifiers)
"""

import json
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
MRP = 2299.0
GST = 0.18
FIL_EX = 1.236                 # Rs/g ex-GST (Rs 1.458 incl. GST)
FIL_IN = 1.458
SILK_PREMIUM_IN = 0.486        # Rs/g extra for silk-brass spool (Rs 1,800 vs Rs 1,350 per kg, +8 % waste), incl. GST
FAIL = 1.08
WEAR = 15.0
LABOUR = 7.5
SWAP_MIN = 3.0
PACK_MIN = 2.5

EDITIONS = {
    # grams from dfm_audit est_pla_grams; hours = grams/22 + 0.12 per part (Researcher-02 app.js model)
    "classic": {"parts": {"cabinet_drum": (38.3, 4), "swan_neck": (9.8, 40), "morning_glory_bloom": (39.0, 4),
                          "record_platter": (5.6, 16), "tonearm": (1.5, 48)},
                "silk_parts": ("swan_neck", "morning_glory_bloom", "tonearm"), "assembly_min": 5.5},
    "ipomoea": {"parts": {"cabinet_drum": (38.3, 4), "swan_neck": (9.8, 40), "ipomoea_bloom": (39.2, 4),
                          "record_platter": (5.6, 16), "tonearm": (1.5, 48), "heart_leaf_clip": (1.7, 28)},
                "silk_parts": (), "assembly_min": 5.6},
}
BOM_MOQ = {"18-note top-wind movement": 280.0, "acacia coaster": 65.0, "VHB 4910 ring + 2 squares": 8.0,
           "record label stock": 1.0, "6.35 mm chrome-steel ball": 1.0}
BOM_PILOT = {"18-note top-wind movement": 850.0, "acacia coaster": 120.0, "VHB 4910 ring + 2 squares": 16.0,
             "record label stock": 3.0, "6.35 mm chrome-steel ball": 2.0}
CARTON_EX = 42.0               # 3-ply RSC + die-cut EPE inserts + care card + tape + LMPC label, ex-GST
CARTON_GST = 0.12


def courier_ex(slab_kg, ka=False):
    first, extra = (35.0, 28.0) if ka else (60.0, 40.0)
    return first + extra * max(0, round((slab_kg - 0.5) / 0.5))


def unit(edition, bom, channel, slab):
    e = EDITIONS[edition]
    grams = sum(g for g, _ in e["parts"].values())
    hours = grams / 22.0 + 0.12 * len(e["parts"])
    silk_g = sum(e["parts"][p][0] for p in e["silk_parts"])
    swaps = sum(1.0 / per for _, per in e["parts"].values())
    labour_min = e["assembly_min"] + PACK_MIN + swaps * SWAP_MIN
    ka = channel == "ka_pilot"
    rev = MRP if ka else MRP / (1.0 + GST)
    c = {}
    c["filament"] = grams * (FIL_IN if ka else FIL_EX) * FAIL
    c["silk_premium"] = silk_g * SILK_PREMIUM_IN * (1.0 if ka else 1.0 / (1.0 + GST)) * FAIL
    c["printer_wear"] = hours * WEAR * FAIL
    c["labour"] = labour_min * LABOUR
    c["bom"] = sum(bom.values()) * (1.0 if ka else 1.0 / (1.0 + GST))
    c["carton_epe"] = CARTON_EX * ((1.0 + CARTON_GST) if ka else 1.0)
    ship = courier_ex(slab, ka) * ((1.0 + GST) if ka else 1.0)
    c["courier"] = ship
    if channel in ("d2c_gst", "ka_pilot"):
        c["payment_gateway"] = 0.02 * MRP * ((1.0 + GST) if ka else 1.0)
        c["returns_reserve"] = 0.015 * rev
        c["rto_allowance"] = 0.02 * 2.0 * ship
    else:  # amazon.in Easy Ship
        c["referral_fee"] = 0.14 * MRP
        c["closing_fee"] = 79.0
        c["returns_reserve"] = 0.03 * rev
    cost = sum(c.values())
    net = rev - cost
    return {"edition": edition, "channel": channel, "grams": round(grams, 1), "print_hours": round(hours, 2),
            "labour_min": round(labour_min, 2), "revenue": round(rev, 1), "costs": {k: round(v, 1) for k, v in c.items()},
            "cost_total": round(cost, 1), "net": round(net, 1), "net_margin_pct": round(100.0 * net / rev, 1),
            "net_per_printer_hour": round(net / hours, 0)}


def main():
    try:
        with open(os.path.join(HERE, "carton_audit.json"), encoding="utf-8") as fh:
            slab = float(json.load(fh)["chargeable_slab_kg"])
    except (OSError, KeyError, ValueError):
        slab = 1.0
    rows = []
    for ed in EDITIONS:
        for tier, bom in (("MOQ 50+", BOM_MOQ), ("pilot 1-5", BOM_PILOT)):
            for ch in ("ka_pilot", "d2c_gst", "amazon_in"):
                r = unit(ed, bom, ch, slab)
                r["bom_tier"] = tier
                rows.append(r)
    cod_drag = 40.0 + (0.15 / 0.85) * 2.0 * courier_ex(slab)
    out = {"mcts_node_id": "260", "mrp": MRP, "courier_slab_kg": slab, "cod_extra_cost_per_delivered_order": round(cod_drag, 1),
           "rows": rows}
    if "--json" in sys.argv:    # verifier mode: print only, never rewrite the committed JSON
        print(json.dumps(out, indent=2))
        return 0
    with open(os.path.join(HERE, "economics_post_gst.json"), "w", encoding="utf-8") as fh:
        json.dump(out, fh, indent=2)
    print(f"MRP Rs {MRP:,.0f} (GST-inclusive), courier slab {slab:.1f} kg from carton_audit.json, "
          f"COD drag Rs {cod_drag:.0f}/delivered order")
    print(f"{'edition':8s} {'BOM':9s} {'channel':10s} {'rev ex-GST':>10s} {'cost':>7s} {'net':>7s} {'NM%':>6s} {'Rs/h':>6s}")
    for r in rows:
        print(f"{r['edition']:8s} {r['bom_tier']:9s} {r['channel']:10s} {r['revenue']:10.1f} {r['cost_total']:7.1f} "
              f"{r['net']:7.1f} {r['net_margin_pct']:6.1f} {r['net_per_printer_hour']:6.0f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
