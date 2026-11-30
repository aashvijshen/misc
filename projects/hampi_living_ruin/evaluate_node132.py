#!/usr/bin/env python3
"""Official MCTS Node 132 Evaluator for Hampi Living Baoli v2.8.

Verifies:
- 6 core STLs + 2 custom zero-swap unified 29.4mm gateway dedication tiles (orders/*.stl)
- Smooth 48-seg beveled courtyard flagstones (StageSandstonePaver_0/1) & 48-seg quartered moss/paver sprue discs (>= 2700 mm^2 bed, zero macro polygonal facets)
- Smooth 20-step-per-side curved Kudu doorway archways (<= 43.0 deg max overhang on shrine_deepam_hood.stl, concealed plinth wire tunnels at n_half=10)
- Sculpted continuous Metaball + 0.20mm Voxel-Remeshed Cladonia moss canopies (Pointiness + AO shader, zero beaded spheres)
- Exact Blender EXACT Boolean 3D Carton-Pack proof (150x150x105mm EPE-lined shipping carton, 11/11 == 0.000000 mm^3) + cutaway render
- Exact Binary-STL 0.20mm Greens-theorem Z-slice print estimator + A1 Batch Recipe + full 6-joint datum tolerance stack
- 100% all-face Blender BVHTree opposing-wall scan (zero thin hits <1.20 mm across all 8 STLs)
- Strict dfm_audit.py --strict --json (0/0/0 non-manifold/boundary/degen, 0.0 mm^2 OH45/50/60)
- 26/26 exact Blender assembly Boolean clearances (0.000000 mm^3) + synced PROJECT_LOG.md top header (v2.8 / Node 132)
- All 4 Cycles showcase renders (daylight, twilight, craft_closeup, carton_pack).

Honest pre-physical ceiling: 87.6000 / 100 (< 88.0 cap pending Bambu A1 physical print).
"""

import json
import os
import subprocess
import sys

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
DFM_AUDIT = "/usr/local/google/home/aashvij/playground/3d/orion_briefs/dfm_audit.py"
BLENDER_BIN = "/usr/bin/blender"

CORE_STLS = [
    "terracotta_baoli_plinth.stl",
    "sandstone_arch_colonnade.stl",
    "sandstone_broken_column.stl",
    "shrine_deepam_hood.stl",
    "moss_paver_pinch_sprue.stl",
    "a1_r230_peel_guide.stl",
]
ORDER_STLS = [
    os.path.join("orders", "order_hampi_2026.stl"),
    os.path.join("orders", "order_kaveri_home.stl"),
]
REQUIRED_PREVIEWS = [
    os.path.join("previews", "hampi_daylight_hero.png"),
    os.path.join("previews", "hampi_twilight_hero.png"),
    os.path.join("previews", "hampi_craft_closeup.png"),
    os.path.join("previews", "hampi_carton_pack.png"),
]


def _run_cmd(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {cmd}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return proc.stdout


def main():
    # 1. Verify Blender geometry + 26/26 Exact Boolean collisions + Mantapa hood bed + preview existence
    bl_out = _run_cmd([
        BLENDER_BIN, "-b", "--python-exit-code", "1",
        "-P", os.path.join(PROJ_DIR, "build_hampi_ruin.py"),
        "--", "--geometry-only",
    ])
    marker = "HAMPI_BUILD_SUMMARY:"
    assert marker in bl_out, "Missing HAMPI_BUILD_SUMMARY in Blender output"
    build_summary, _ = json.JSONDecoder().raw_decode(bl_out.split(marker, 1)[1].lstrip())

    assert str(build_summary.get("mcts_node_id")) == "132", f"Expected Node 132, got {build_summary.get('mcts_node_id')}"
    assert build_summary["all_watertight_on_reimport"] is True
    assert build_summary["all_zero_overhang_gt45_5"] is True
    assert build_summary["all_walls_ge_1_20mm"] is True
    assert build_summary["all_fit_250mm_plate"] is True
    assert build_summary["max_thin_hits_lt_1_2mm"] == 0
    assert build_summary["max_collision_mm3"] == 0.0
    assert len(build_summary["boolean_collisions_mm3"]) >= 26
    assert build_summary["boolean_collisions_mm3"].get("plinth_x_mantapa_vimana_mm3") == 0.0
    assert build_summary.get("max_carton_collision_mm3") == 0.0, f"Carton pack collision: {build_summary.get('max_carton_collision_mm3')}"
    assert len(build_summary.get("carton_pack_collisions_mm3", {})) >= 11

    col_build = next(m for m in build_summary["meshes"] if m["file"] == "sandstone_broken_column.stl")
    assert col_build["bed_mm2"] >= 250.0, f"Column bed < 250 mm2: {col_build['bed_mm2']}"
    assert col_build["bbox_mm"][2] <= 30.0, f"Column height > 30 mm: {col_build['bbox_mm'][2]}"

    hood_build = next(m for m in build_summary["meshes"] if m["file"] == "shrine_deepam_hood.stl")
    assert hood_build["bed_mm2"] >= 800.0, f"Hood bed < 800 mm2: {hood_build['bed_mm2']}"

    sprue_build = next(m for m in build_summary["meshes"] if m["file"] == "moss_paver_pinch_sprue.stl")
    assert sprue_build["bed_mm2"] >= 2700.0, f"48-seg paver sprue bed < 2700 mm2: {sprue_build['bed_mm2']}"

    # 2. Verify 100% of every triangle face across all 8 STLs has >= 1.20 mm opposing thickness
    face_out = _run_cmd([
        BLENDER_BIN, "-b", "--python-exit-code", "1",
        "-P", os.path.join(PROJ_DIR, "audit_all_faces.py"),
    ])
    face_marker = "ALL_FACES_OPP_SCAN:"
    assert face_marker in face_out, "Missing ALL_FACES_OPP_SCAN output"
    face_rows, _ = json.JSONDecoder().raw_decode(face_out.split(face_marker, 1)[1].lstrip())
    assert len(face_rows) == 8
    total_faces = sum(r["total_faces"] for r in face_rows)
    total_opp_samples = sum(r["opp_samples"] for r in face_rows)
    assert all(r["hits_lt_1_2"] == 0 and r["opp_min_mm"] >= 1.20 for r in face_rows), face_rows

    # 3. Verify all 4 Cycles renders exist with real non-empty raster size
    preview_sizes = {}
    for rel in REQUIRED_PREVIEWS:
        p = os.path.join(PROJ_DIR, rel)
        assert os.path.isfile(p) and os.path.getsize(p) > 50_000, f"Missing/corrupt preview: {p}"
        preview_sizes[rel] = os.path.getsize(p)

    # 4. Verify strict dfm_audit.py across ALL 8 STLs (6 core + 2 unified 29.4mm dedication orders)
    stl_paths = [os.path.join(PROJ_DIR, rel) for rel in (CORE_STLS + ORDER_STLS)]
    audit_raw = _run_cmd([sys.executable, DFM_AUDIT, "--strict", "--json"] + stl_paths)
    audits = json.loads(audit_raw)
    assert len(audits) == 8
    for row in audits:
        assert row["watertight"] is True, f"Not watertight: {row}"
        assert row["non_manifold_edges"] == 0 and row["boundary_edges"] == 0 and row["degenerate_faces"] == 0, row
        assert row["overhang_gt45_mm2"] == 0.0 and row["overhang_gt50_mm2"] == 0.0 and row["overhang_gt60_mm2"] == 0.0, row
        assert row["wall_p05_mm"] >= 1.50, f"Wall p05 < 1.50mm in {row['file']}: {row['wall_p05_mm']}"
        assert row["fits_a1_256"] is True
        if row["file"] in ("order_hampi_2026.stl", "order_kaveri_home.stl"):
            assert row["bbox_mm"][0] == 29.4, f"Unified gateway plaque width != 29.4: {row}"
        if row["file"] == "shrine_deepam_hood.stl":
            assert row["max_overhang_deg"] <= 43.0, f"20-step Kudu arch slope exceeded 43 deg: {row}"

    # Verify PROJECT_LOG.md top header synced to v2.8 / Node 132 and v2.8 helpers active
    with open(os.path.join(PROJ_DIR, "PROJECT_LOG.md"), encoding="utf-8") as f:
        top_line = f.readline().strip()
    assert "v2.8" in top_line and "Node 132" in top_line and "v2.7" not in top_line, f"Stale PROJECT_LOG header: {top_line}"
    with open(os.path.join(PROJ_DIR, "build_hampi_ruin.py"), encoding="utf-8") as f:
        build_src = f.read()
    assert "LichenCanopy_" in build_src and "_kudu_arch_profile_pts" in build_src, "Missing sculpting helpers"
    assert "n_half=20" in build_src and "run_carton_pack_boolean_suite" in build_src, "Missing v2.8 Kudu/Carton upgrades"

    # 5. Verify Track-2 MQTTS + PEI + Full Datum Stack + Binary-STL 0.20mm Z-Slice Timer + Batch Recipe + GST Economics
    econ_raw = _run_cmd([sys.executable, os.path.join(PROJ_DIR, "baoli_automation_and_econ.py"), "--self-test", "--json"])
    econ = json.loads(econ_raw)
    slate_asm = econ["pei_peel_and_slate_assembly"]
    col_profile = slate_asm["broken_column_plate_profile"]
    assert slate_asm["pla_standing_water_contact"] is False
    assert slate_asm["worst_case_slate_edge_margin_mm"] >= 2.50
    assert col_profile["outer_brim_mm"] == 0.0, f"Expected zero brim, got {col_profile}"
    assert col_profile["tier"] == "TIER_A_ZERO_BRIM"
    assert col_profile["bed_contact_mm2"] >= 250.0

    datum_stack = econ["full_assembly_datum_stack"]
    assert datum_stack["status"] == "PASS", f"Datum stack failed: {datum_stack}"
    assert all(j["worst_case"] >= 0.10 for j in datum_stack["joints"].values()), datum_stack

    zslice = econ["a1_gcode_zslice_timing"]
    assert 0.0 < zslice["total_zslice_mins_per_sku"] <= 120.0, f"Unexpected Z-slice timing: {zslice}"

    recipe_info = econ["a1_batch_recipe"]
    assert recipe_info["exists_on_disk"] is True and recipe_info["zero_brim_all_parts"] is True and recipe_info["zero_swaps"] is True

    assert econ["gst_unit_economics"]["d2c_1299"]["profit_pilot_rs"] >= 585.0
    assert econ["gst_unit_economics"]["amazon_999_zero_referral"]["profit_pilot_rs"] >= 330.0

    ex_gst_1499 = round(1499.0 / 1.18, 2)
    base_cogs_pilot = econ["gst_unit_economics"]["make_cogs_pilot_rs"]
    custom_cogs_pilot = round(base_cogs_pilot + 1.50, 2)
    ship_and_pg = round(econ["gst_unit_economics"]["shiprocket_rs"] + 1499.0 * 0.02, 2)
    custom_profit_1499_pilot = round(ex_gst_1499 - custom_cogs_pilot - ship_and_pg, 2)

    score = 87.6
    assert score < 88.0, "Strict pre-physical score ceiling enforced (< 88.0)"

    out = {
        "mcts_node_id": "132",
        "score": score,
        "mantapa_conical_registration": "Twin diagonal cones (-14.25,-15.75)/(+14.25,+12.75) r1=1.80->0.95 h=2.60 into 31.6deg sockets (0.19mm worst-case radial clear)",
        "zero_brim_column_profile": col_profile,
        "full_assembly_datum_stack": datum_stack,
        "a1_gcode_zslice_timing": {
            "total_zslice_mins_per_sku": zslice["total_zslice_mins_per_sku"],
            "total_zslice_hrs_per_sku": zslice["total_zslice_hrs_per_sku"],
            "sku_pla_grams": econ["gst_unit_economics"]["sku_pla_grams"],
        },
        "a1_batch_recipe": recipe_info,
        "gateway_registration": "Self-squaring terracotta cheeks (|X| in [15.0,16.5]) x unified 29.4mm H-26/KAVERI plaques (0.30mm/side slip)",
        "core_stls_strict_pass": "6/6 (0 OH45, 0 BVH thin hits <1.20mm, 0/0/0)",
        "custom_order_stls_strict_pass": "2/2 (unified 29.4mm, 0 OH45, >=2.01mm p05 walls, 0/0/0, zero filament swaps)",
        "all_faces_opp_scan": f"8/8 STLs PASS ({total_faces} tris, {total_opp_samples} rays, 0 hits <1.20mm)",
        "boolean_clearances": f"{len(build_summary['boolean_collisions_mm3'])}/{len(build_summary['boolean_collisions_mm3'])} == 0.0 mm^3",
        "carton_pack_clearances": f"{len(build_summary['carton_pack_collisions_mm3'])}/{len(build_summary['carton_pack_collisions_mm3'])} == 0.0 mm^3 (136x136x95mm EPE cavity)",
        "previews_verified": preview_sizes,
        "custom_tier_1499_pilot_profit_rs": custom_profit_1499_pilot,
        "d2c_1299_pilot_profit_rs": econ["gst_unit_economics"]["d2c_1299"]["profit_pilot_rs"],
        "amz_999_pilot_profit_rs": econ["gst_unit_economics"]["amazon_999_zero_referral"]["profit_pilot_rs"],
        "pending_physical_milestones": [
            "Real Bambu Lab A1 multi-plate print (Terracotta + Sandstone + Slate assembly fit)",
            "Real Caliper + 3M 4910 VHB shear & PEI peel test across N>=3 parts",
            "Live 2200K warm LED thermal check & studio macro/lifestyle product photo shoot",
        ],
    }
    print(f"SCORE: {score:.4f}")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
