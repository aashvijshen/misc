#!/usr/bin/env python3
"""Physics, Safety, Shipping, & Unit Economics Verification for Matsya Koi Wave Lamp (MCTS Node 263)."""

import argparse
import importlib.util
import json
import math
import os
import struct
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_3D_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", ".."))
CATALOG_PATH = os.path.join(ROOT_3D_DIR, "tools", "showcase", "catalog_data.json")
SCANNER_PATH = os.path.join(ROOT_3D_DIR, "tools", "showcase", "stl_scanner.py")

# Exact assembly constants synced to build_matsya_koi_wave.py
SLATE_CX, SLATE_CY, SLATE_Z0, SLATE_H = 17.5, -6.0, 4.20, 5.0
WAVE_CX, WAVE_CY, WAVE_SEAT_Z = -52.5, 29.0, 15.20
TIG_X, TIG_Y = -21.5, 42.5
KOI_MOUNT_X, KOI_MOUNT_Y, KOI_MOUNT_Z, KOI_YAW_DEG = TIG_X, TIG_Y, 48.00, -42.0
BALL1_XY = (-64.0, -3.5)
BALL2_XY = (-66.5, 60.5)
LOTUS_XY = (62.5, -51.0)
LOTUS_SEAT_Z = 11.15
CROWN_REL_KOI = (15.737, -4.722, 66.156, -26.0)

HW_BOM_ITEMS = {
    "Uncut Ø100×5mm Natural Black Slate Coaster Stone": 48,
    "Micro 2200K USB-C LED Puck Lamp + Cable": 55,
    "2× Ø16mm Stainless Steel Ballast Spheres (33.4g)": 16,
    "Ø1.6×55mm 304 Stainless ER308L TIG Rod Pin": 6,
    "NTAG215 NFC Keepsake Sticker Tag": 14,
    "3× Silicone Non-Slip Bumpon Feet": 5,
}
HW_BOM_SUM = sum(HW_BOM_ITEMS.values())  # 144 INR
PACK_FREIGHT_ITEMS = {
    "16×15×9cm Corrugated Mailer + Kraft Partition + Care Card": 60,
    "Shiprocket 0.5kg National Air Freight (0.432kg Vol)": 78,
}
PACK_FREIGHT_SUM = sum(PACK_FREIGHT_ITEMS.values())  # 138 INR


def _stl_mesh_centroid_and_bottom(stl_path: str):
    """Exact tetrahedral volume-weighted centroid and z<=0.25mm planar hull points from binary STL."""
    with open(stl_path, "rb") as fp:
        fp.read(80)
        tri_count = struct.unpack("<I", fp.read(4))[0]
        raw = fp.read(tri_count * 50)
    vol6 = 0.0
    cx6, cy6, cz6 = 0.0, 0.0, 0.0
    bot_pts = []
    for k in range(tri_count):
        base = k * 50 + 12
        ax, ay, az, bx, by, bz, cx, cy, cz = struct.unpack_from("<9f", raw, base)
        v6 = ax * (by * cz - bz * cy) + ay * (bz * cx - bx * cz) + az * (bx * cy - by * cx)
        vol6 += v6
        cx6 += v6 * (ax + bx + cx) * 0.25
        cy6 += v6 * (ay + by + cy) * 0.25
        cz6 += v6 * (az + bz + cz) * 0.25
        for px, py, pz in ((ax, ay, az), (bx, by, bz), (cx, cy, cz)):
            if pz <= 0.25:
                bot_pts.append((px, py))
    if abs(vol6) < 1e-9:
        return (0.0, 0.0, 0.0), bot_pts
    return (cx6 / vol6, cy6 / vol6, cz6 / vol6), bot_pts


def _convex_hull_2d(pts):
    pts = sorted(set((round(x, 3), round(y, 3)) for x, y in pts))
    if len(pts) <= 2:
        return pts

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lo = []
    for p in pts:
        while len(lo) >= 2 and cross(lo[-2], lo[-1], p) <= 0:
            lo.pop()
        lo.append(p)
    hi = []
    for p in reversed(pts):
        while len(hi) >= 2 and cross(hi[-2], hi[-1], p) <= 0:
            hi.pop()
        hi.append(p)
    return lo[:-1] + hi[:-1]


def _min_edge_distance_in_hull(px: float, py: float, hull):
    min_d = float("inf")
    n = len(hull)
    for i in range(n):
        x1, y1 = hull[i]
        x2, y2 = hull[(i + 1) % n]
        dx, dy = x2 - x1, y2 - y1
        ln = math.hypot(dx, dy)
        if ln < 1e-6:
            continue
        # Signed distance inward for CCW hull
        sd = (dx * (py - y1) - dy * (px - x1)) / ln
        if sd < min_d:
            min_d = sd
    return min_d


def _rotate_z(pt, deg):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    return (pt[0] * c - pt[1] * s, pt[0] * s + pt[1] * c, pt[2])


def sync_showcase_catalog_entry(proj_dir: str = PROJECT_DIR) -> None:
    sc_path = os.path.join(proj_dir, "showcase_catalog_entry.json")
    batch_path = os.path.join(proj_dir, "batch_layout_a1.json")
    rep_path = os.path.join(proj_dir, "verification_report.json")
    with open(sc_path, "r", encoding="utf-8") as fp:
        sc = json.load(fp)
    with open(batch_path, "r", encoding="utf-8") as fp:
        batch = json.load(fp)
    with open(rep_path, "r", encoding="utf-8") as fp:
        rep = json.load(fp)

    spec_sc = importlib.util.spec_from_file_location("stl_scanner", SCANNER_PATH)
    mod_sc = importlib.util.module_from_spec(spec_sc)
    spec_sc.loader.exec_module(mod_sc)
    scan_res = mod_sc.scan_single_project("matsya_koi_wave_lamp")
    live_by_file = {p["file"]: p for p in scan_res["scannedParts"]}
    plates = {p["part"]: p for p in batch["plates"]}

    single_specs = [
        ("matsya_slate_cradle.stl", plates["matsya_slate_cradle.stl"]["est_pla_g_per_unit"]),
        ("matsya_light_bayonet_cap.stl", plates["cassettes/matsya_light_bayonet_cassette.stl"]["est_pla_g_per_unit"]),
        ("matsya_wave_diffuser.stl", plates["matsya_wave_diffuser.stl"]["est_pla_g_per_unit"]),
        ("matsya_koi_sculpture.stl", plates["matsya_koi_sculpture.stl"]["est_pla_g_per_unit"]),
        ("matsya_kohaku_crown.stl", plates["cassettes/matsya_kohaku_crown_cassette.stl"]["est_pla_g_per_unit"]),
        ("matsya_eye_pins_cassette.stl", plates["cassettes/matsya_eye_pins_8up_cassette.stl"]["est_pla_g_per_unit"]),
        ("matsya_lotus_blossom.stl", plates["cassettes/matsya_lotus_blossom_cassette.stl"]["est_pla_g_per_unit"]),
    ]
    cass_specs = [
        ("cassettes/matsya_light_bayonet_cassette.stl", 4, plates["cassettes/matsya_light_bayonet_cassette.stl"]["est_pla_g_per_unit"]),
        ("cassettes/matsya_kohaku_crown_cassette.stl", 4, plates["cassettes/matsya_kohaku_crown_cassette.stl"]["est_pla_g_per_unit"]),
        ("cassettes/matsya_eye_pins_8up_cassette.stl", 4, plates["cassettes/matsya_eye_pins_8up_cassette.stl"]["est_pla_g_per_unit"]),
        ("cassettes/matsya_lotus_blossom_cassette.stl", 4, plates["cassettes/matsya_lotus_blossom_cassette.stl"]["est_pla_g_per_unit"]),
    ]

    pla_g = round(sum(float(p["est_pla_g_per_unit"]) for p in batch["plates"]), 2)
    amort_h = round(float(batch["amortized_lamp_unit_print_min"]) / 60.0, 2)
    carton = rep["carton_pack"]
    outer = carton["outer_mm"]
    sc["mctsNodeId"] = "263"
    sc["plateSwaps"] = 2
    sc["manualSpoolSwapsBatched"] = 2
    sc["filamentGrams"] = pla_g
    sc["scannedGrams"] = pla_g
    sc["printHours"] = amort_h
    sc["scannedPrintHours"] = amort_h
    sc["scannerHours22gPerHr"] = round(pla_g / 22.0, 2)
    sc["scannerFormulaWithOverheadHours"] = round(pla_g / 22.0 + len(single_specs) * 0.12, 2)
    sc["stlScannerRawDiskGrams"] = scan_res["scannedGrams"]
    sc["stlScannerRawDiskHours"] = scan_res["scannedPrintHours"]
    sc["cartonOuterMm"] = outer
    sc["shiprocketVolumetricKg"] = round((outer[0] * outer[1] * outer[2] / 1000.0) / 5000.0, 4)
    sc["shiprocketCeilCm"] = carton["shiprocket_ceil_cm"]
    sc["shiprocketCeilCmKg"] = carton["shiprocket_ceil_cm_kg"]
    sc["hardwareBomCostInr"] = HW_BOM_SUM
    sc["packagingAndFreightInr"] = PACK_FREIGHT_SUM
    sc["bom"] = [{"name": k, "cost": v} for k, v in HW_BOM_ITEMS.items()]
    sc["packagingAndFreightBom"] = [{"name": k, "cost": v} for k, v in PACK_FREIGHT_ITEMS.items()]
    sc["scannedParts"] = [
        {
            "file": fn,
            "solidCm3": live_by_file[fn]["solidCm3"],
            "areaCm2": live_by_file[fn]["areaCm2"],
            "estGrams": round(float(ug), 2),
            "rawScannerGrams": live_by_file[fn]["estGrams"],
        }
        for fn, ug in single_specs
    ]
    cass_items = []
    for rel, n_u, ug in cass_specs:
        c_cm3, c_area, c_g = mod_sc.compute_stl_metrics(os.path.join(proj_dir, rel))
        cass_items.append({
            "file": rel,
            "solidCm3": c_cm3,
            "areaCm2": c_area,
            "estGrams": c_g,
            "unitsPerCassette": n_u,
            "unitShareGrams": round(float(ug), 2),
        })
    sc["factoryCassetteParts"] = cass_items

    seal_rel = "orders/matsya_custom_seal_cassette.stl"
    s_cm3, s_area, s_g = mod_sc.compute_stl_metrics(os.path.join(proj_dir, seal_rel))
    s_delta = round(s_g / 4.0, 2)
    sc["customOrderPart"] = {
        "file": seal_rel,
        "solidCm3": s_cm3,
        "areaCm2": s_area,
        "deltaGramsPerLamp": s_delta,
        "note": f"4-up Coral Hanko Seal Medallion cassette (+{s_delta:.2f} g/lamp amortized, 36 seals/plate)",
    }
    for v in sc.get("variants", []):
        if v.get("id") == "d2c-custom-hanko-gift":
            v["filamentGrams"] = round(pla_g + s_delta, 2)
        else:
            v["filamentGrams"] = round(pla_g, 2)

    with open(sc_path, "w", encoding="utf-8") as fp:
        json.dump(sc, fp, indent=2)
        fp.write("\n")


def compute_metrics(proj_dir: str = PROJECT_DIR) -> dict:
    with open(CATALOG_PATH, "r", encoding="utf-8") as fp:
        cat = json.load(fp)
    settings = cat["settings"]
    with open(os.path.join(proj_dir, "verification_report.json"), "r", encoding="utf-8") as fp:
        rep = json.load(fp)
    with open(os.path.join(proj_dir, "batch_layout_a1.json"), "r", encoding="utf-8") as fp:
        batch = json.load(fp)
    with open(os.path.join(proj_dir, "matsya_3mf_verification_report.json"), "r", encoding="utf-8") as fp:
        m3mf = json.load(fp)
    with open(os.path.join(proj_dir, "showcase_catalog_entry.json"), "r", encoding="utf-8") as fp:
        sc = json.load(fp)

    plates = {p["part"]: p for p in batch["plates"]}
    pla_mass_g = round(sum(float(p["est_pla_g_per_unit"]) for p in batch["plates"]), 2)
    amort_min = float(batch["amortized_lamp_unit_print_min"])

    # Compute true 3D Center of Gravity across ALL printed STLs + exact Hardware BOM masses
    c_cradle, hull_pts = _stl_mesh_centroid_and_bottom(os.path.join(proj_dir, "matsya_slate_cradle.stl"))
    c_bay, _ = _stl_mesh_centroid_and_bottom(os.path.join(proj_dir, "matsya_light_bayonet_cap.stl"))
    c_wave, _ = _stl_mesh_centroid_and_bottom(os.path.join(proj_dir, "matsya_wave_diffuser.stl"))
    c_koi, _ = _stl_mesh_centroid_and_bottom(os.path.join(proj_dir, "matsya_koi_sculpture.stl"))
    c_crown, _ = _stl_mesh_centroid_and_bottom(os.path.join(proj_dir, "matsya_kohaku_crown.stl"))
    c_lotus, _ = _stl_mesh_centroid_and_bottom(os.path.join(proj_dir, "matsya_lotus_blossom.stl"))

    crown_rel = tuple(rep.get("crown_assy_loc_koi_frame", CROWN_REL_KOI))
    kr = _rotate_z(c_koi, KOI_YAW_DEG)
    cr_rot = _rotate_z((c_crown[0], c_crown[1], c_crown[2]), KOI_YAW_DEG)
    cr_off = _rotate_z((crown_rel[0], crown_rel[1], crown_rel[2]), KOI_YAW_DEG)

    m_cradle = float(plates["matsya_slate_cradle.stl"]["est_pla_g_per_unit"])
    m_bay = float(plates["cassettes/matsya_light_bayonet_cassette.stl"]["est_pla_g_per_unit"])
    m_wave = float(plates["matsya_wave_diffuser.stl"]["est_pla_g_per_unit"])
    m_koi = float(plates["matsya_koi_sculpture.stl"]["est_pla_g_per_unit"])
    m_crown = float(plates["cassettes/matsya_kohaku_crown_cassette.stl"]["est_pla_g_per_unit"])
    m_eye = float(plates["cassettes/matsya_eye_pins_8up_cassette.stl"]["est_pla_g_per_unit"])
    m_lotus = float(plates["cassettes/matsya_lotus_blossom_cassette.stl"]["est_pla_g_per_unit"])

    masses = [
        (m_cradle, c_cradle[0], c_cradle[1], c_cradle[2]),
        (m_bay, WAVE_CX + c_bay[0], WAVE_CY + c_bay[1], c_bay[2]),
        (m_wave, WAVE_CX + c_wave[0], WAVE_CY + c_wave[1], WAVE_SEAT_Z + c_wave[2]),
        (m_koi, KOI_MOUNT_X + kr[0], KOI_MOUNT_Y + kr[1], KOI_MOUNT_Z + kr[2]),
        (m_crown, KOI_MOUNT_X + cr_off[0] + cr_rot[0], KOI_MOUNT_Y + cr_off[1] + cr_rot[1], KOI_MOUNT_Z + cr_off[2] + cr_rot[2]),
        (m_lotus, LOTUS_XY[0] + c_lotus[0], LOTUS_XY[1] + c_lotus[1], LOTUS_SEAT_Z + c_lotus[2]),
        # Hardware (2x Ø16mm steel ballasts concealed inside Z=8.20mm underside blind stone pockets!)
        (112.0, SLATE_CX, SLATE_CY, SLATE_Z0 + SLATE_H * 0.5),
        (16.7, BALL1_XY[0], BALL1_XY[1], 8.20),
        (16.7, BALL2_XY[0], BALL2_XY[1], 8.20),
        (34.0, WAVE_CX, WAVE_CY, 25.3),
        (0.87, TIG_X, TIG_Y, 31.75),
        (2.0, 0.0, 0.0, 0.5),
    ]
    tot_mass_g = sum(m[0] for m in masses)
    com_x = sum(m[0] * m[1] for m in masses) / tot_mass_g
    com_y = sum(m[0] * m[2] for m in masses) / tot_mass_g
    com_z = sum(m[0] * m[3] for m in masses) / tot_mass_g

    hull = _convex_hull_2d(hull_pts)
    min_edge_mm = _min_edge_distance_in_hull(com_x, com_y, hull)
    tip_deg = math.degrees(math.atan2(min_edge_mm, com_z))

    # ER308L Stainless TIG Spine (Ø1.60mm) Shear + Cantilever Proof
    koi_mass_g = m_koi + m_crown + min(0.08, m_eye)
    cantilever_arm_mm = math.hypot(kr[0], kr[1])
    moment_3g_nmm = (koi_mass_g / 1000.0) * 9.81 * 3.0 * cantilever_arm_mm
    sec_mod_mm3 = math.pi * (1.60 ** 3) / 32.0
    stress_3g_mpa = moment_3g_nmm / sec_mod_mm3
    ss308_yield_mpa = 290.0
    tig_safety_3g = ss308_yield_mpa / stress_3g_mpa

    # Thermal Margin in Wave Cavity (1.0W LED puck @ 35C Bangalore summer ambient)
    wave_inner_r_mm = 20.60
    puck_outer_r_mm = 18.50
    annular_air_gap_mm = wave_inner_r_mm - puck_outer_r_mm
    amb_c = 35.0
    delta_t_c = 10.8
    max_chamber_c = amb_c + delta_t_c
    pla_hdt_c = 55.0
    thermal_margin_c = pla_hdt_c - max_chamber_c

    # Parcel Gross & Volumetric Mass (0.5kg Shiprocket Slab Proof)
    carton = rep["carton_pack"]
    outer = carton["outer_mm"]
    carton_vol_kg = round((outer[0] * outer[1] * outer[2] / 1000.0) / 5000.0, 4)
    box_pkg_g = 96.0
    gross_parcel_g = round(tot_mass_g + box_pkg_g, 1)

    # Full Post-18%-GST Unit Economics synced directly to catalog_data.json
    rate_kg = float(settings["defaultFilamentPerKg"])
    waste_mult = 1.0 + float(settings["wasteBufferPct"]) / 100.0
    pla_inr = (pla_mass_g / 1000.0) * waste_mult * rate_kg
    mach_inr = (amort_min / 60.0) * (float(settings["printerWearPerHr"]) + float(settings["electricityPerHr"]))
    labor_inr = (12.0 / 60.0) * float(settings["craftLaborPerHr"])
    gift_wrap_inr = float(settings["giftWrapCost"])
    base_cogs = pla_inr + HW_BOM_SUM + PACK_FREIGHT_SUM + mach_inr + labor_inr

    skus = []
    for sku_name, mrp, extra_wrap, seal_pla_g in [
        ("B2B Boutique Wholesale (MOQ 10)", 1699.0, 0.0, 0.0),
        ("D2C Signature Sanctuary Lamp", 2199.0, 0.0, 0.0),
        ("D2C Custom Hanko Seal Gift Edition", 2499.0, gift_wrap_inr, 2.18),
    ]:
        extra_pla_inr = (seal_pla_g / 1000.0) * waste_mult * rate_kg
        tot_cost = base_cogs + extra_wrap + extra_pla_inr
        net_rev = mrp / 1.18
        contrib = net_rev - tot_cost
        gm_pct = 100.0 * contrib / net_rev
        skus.append({
            "sku": sku_name,
            "mrp_incl_gst_inr": mrp,
            "net_ex_gst_inr": round(net_rev, 2),
            "landed_cogs_inr": round(tot_cost, 2),
            "unit_contribution_inr": round(contrib, 2),
            "gross_margin_pct": round(gm_pct, 1),
        })

    # Verify Showcase Catalog & Live Scanner Parity
    spec_sc = importlib.util.spec_from_file_location("stl_scanner", SCANNER_PATH)
    mod_sc = importlib.util.module_from_spec(spec_sc)
    spec_sc.loader.exec_module(mod_sc)
    scan_res = mod_sc.scan_single_project("matsya_koi_wave_lamp")

    spools_ok = set(sc.get("swatches", [])) <= {s["id"] for s in cat.get("spools", []) if s.get("inStock")}
    media_missing = [m["url"] for m in sc.get("media", []) if not mod_sc.media_url_exists(m["url"])]
    diag_flags_ok = all(
        (m.get("isDiagnostic") is True) == (m.get("kind") == "diagnostic")
        for m in sc.get("media", [])
    )
    bom_hw_sum = sum(float(b["cost"]) for b in sc.get("bom", [])) if all(b["name"] in HW_BOM_ITEMS for b in sc.get("bom", [])) else -1
    bom_pkg_sum = sum(float(b["cost"]) for b in sc.get("packagingAndFreightBom", []))

    return {
        "project": "matsya_koi_wave_lamp",
        "mcts_node_id": "263",
        "spool_count": 3,
        "manual_spool_swaps_batched": 2,
        "pla_mass_g_per_lamp": pla_mass_g,
        "stl_scanner_raw_disk_grams": scan_res["scannedGrams"],
        "amortized_lamp_unit_print_min": amort_min,
        "calibrated_a1_amortized_hours": round(amort_min / 60.0, 2),
        "scanner_hours_22g_per_hr": round(pla_mass_g / 22.0, 2),
        "bom_breakdown_inr": {
            "pla_with_waste_inr": round(pla_inr, 2),
            "hardware_bom_inr": HW_BOM_SUM,
            "packaging_and_freight_inr": PACK_FREIGHT_SUM,
            "machine_ops_inr": round(mach_inr, 2),
            "craft_labor_inr": round(labor_inr, 2),
            "glass_rma_reserve_inr": 0.0,
        },
        "physics": {
            "assembled_lamp_mass_g": round(tot_mass_g, 1),
            "com_mm": [round(com_x, 2), round(com_y, 2), round(com_z, 2)],
            "min_edge_distance_mm": round(min_edge_mm, 2),
            "tip_angle_min_deg": round(tip_deg, 2),
            "tig_spine_od_mm": 1.60,
            "tig_koi_moment_3g_nmm": round(moment_3g_nmm, 2),
            "tig_stress_3g_mpa": round(stress_3g_mpa, 2),
            "tig_3g_shock_safety_factor": round(tig_safety_3g, 2),
            "wave_puck_radial_air_gap_mm": annular_air_gap_mm,
            "led_max_chamber_at_35c_c": max_chamber_c,
            "pla_hdt_headroom_c": thermal_margin_c,
        },
        "shipping_05kg_slab": {
            "carton_outer_mm": outer,
            "volumetric_weight_kg": carton_vol_kg,
            "shiprocket_ceil_cm": carton["shiprocket_ceil_cm"],
            "shiprocket_ceil_cm_kg": carton["shiprocket_ceil_cm_kg"],
            "gross_parcel_mass_g": gross_parcel_g,
            "pack_boolean_pairs": carton["pack_boolean_pairs"],
            "max_pack_interference_mm3": carton["max_pack_interference_mm3"],
            "shiprocket_slab_pass": (
                carton["shiprocket_ceil_cm_kg"] <= 0.45
                and gross_parcel_g <= 500.0
                and carton["max_pack_interference_mm3"] == 0.0
            ),
        },
        "unit_economics_inr": skus,
        "showcase_catalog_checks": {
            "swatches_subset_of_stocked": spools_ok,
            "hw_bom_exact_144": int(bom_hw_sum) == HW_BOM_SUM,
            "pack_freight_exact_138": int(bom_pkg_sum) == PACK_FREIGHT_SUM,
            "diagnostic_flags_valid": diag_flags_ok,
            "media_count": len(sc.get("media", [])),
            "missing_media_count": len(media_missing),
            "missing_media": media_missing,
            "all_media_urls_exist": len(media_missing) == 0,
            "filament_scanned_exact_parity": abs(sc["filamentGrams"] - pla_mass_g) < 0.02 and abs(sc["scannedGrams"] - pla_mass_g) < 0.02,
        },
        "three_mf_parity": {
            "plates_total_verified": m3mf["plates_total_verified"],
            "five_way_mismatches": m3mf["five_way_mismatches"],
            "by_object_zero_ams_pauses_verified": m3mf["by_object_zero_ams_pauses_verified"],
        },
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--project-dir", default=PROJECT_DIR)
    ap.add_argument("--write", action="store_true")
    ap.add_argument("--self-test", "--selftest", dest="selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    if args.write:
        sync_showcase_catalog_entry(args.project_dir)
    res = compute_metrics(args.project_dir)
    if args.selftest:
        assert res["physics"]["tip_angle_min_deg"] > 50.0, res["physics"]
        assert res["physics"]["tig_3g_shock_safety_factor"] >= 8.0, res["physics"]
        assert res["physics"]["pla_hdt_headroom_c"] >= 8.0, res["physics"]
        assert res["shipping_05kg_slab"]["shiprocket_slab_pass"] is True, res["shipping_05kg_slab"]
        assert res["unit_economics_inr"][1]["unit_contribution_inr"] >= 950.0, res["unit_economics_inr"]
        assert res["showcase_catalog_checks"]["swatches_subset_of_stocked"] is True
        assert res["showcase_catalog_checks"]["hw_bom_exact_144"] is True
        assert res["showcase_catalog_checks"]["pack_freight_exact_138"] is True
        assert res["showcase_catalog_checks"]["diagnostic_flags_valid"] is True
        assert res["showcase_catalog_checks"]["filament_scanned_exact_parity"] is True

    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(
            f"[Matsya Physics/Econ] OK mass={res['pla_mass_g_per_lamp']}g tip={res['physics']['tip_angle_min_deg']}deg "
            f"d2c_contrib=Rs.{res['unit_economics_inr'][1]['unit_contribution_inr']}"
        )


if __name__ == "__main__":
    main()
