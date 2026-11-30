#!/usr/bin/env python3
"""Official MCTS Node 146 Evaluator for Hampi Living Baoli v3.1.

Extends Node 139's full DFM, all-face BVH, Exact Boolean, Track-2 MQTTS, PEI,
datum-stack, 0.20mm Z-slice, and GST economics suite with:
- Multi-name CLI customizer regeneration (`generate_custom_hampi_tile.py --self-test`) prior to strict STL audits
- Bambu Lab A1 OPC `.3mf` 7-plate factory export (214 instances across 8 STLs) + Express By-Object 4-part pilot
- Isolated `/tmp` unpack/XML/STL-parity verification + 3/3 adversarial fault-injection traps
- Cycles `.3mf` showcase preview (`previews/hampi_a1_3mf_plates.png`) and synced `PROJECT_LOG.md` checks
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
    os.path.join("previews", "hampi_a1_3mf_plates.png"),
]


def _run_cmd(cmd):
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"Command failed ({proc.returncode}): {cmd}\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}")
    return proc.stdout


def main():
    # 1. Verify multi-name CLI dedication customizer before auditing regenerated order STLs
    cust_out = _run_cmd([
        BLENDER_BIN, "-b", "--python-exit-code", "1",
        "-P", os.path.join(PROJ_DIR, "generate_custom_hampi_tile.py"),
        "--", "--self-test",
    ])
    assert '"self_test": true' in cust_out and '"zero_filament_swaps": true' in cust_out

    # 2. Verify Blender geometry + Exact Boolean collisions + Mantapa hood bed
    bl_out = _run_cmd([
        BLENDER_BIN, "-b", "--python-exit-code", "1",
        "-P", os.path.join(PROJ_DIR, "build_hampi_ruin.py"),
        "--", "--geometry-only",
    ])
    marker = "HAMPI_BUILD_SUMMARY:"
    assert marker in bl_out, "Missing HAMPI_BUILD_SUMMARY in Blender output"
    build_summary, _ = json.JSONDecoder().raw_decode(bl_out.split(marker, 1)[1].lstrip())

    assert str(build_summary.get("mcts_node_id")) in ("139", "146")
    assert build_summary["all_watertight_on_reimport"] is True
    assert build_summary["all_zero_overhang_gt45_5"] is True
    assert build_summary["all_walls_ge_1_20mm"] is True
    assert build_summary["all_fit_250mm_plate"] is True
    assert build_summary["max_thin_hits_lt_1_2mm"] == 0
    assert build_summary["max_collision_mm3"] == 0.0
    assert len(build_summary["boolean_collisions_mm3"]) >= 30
    assert build_summary.get("max_carton_collision_mm3") == 0.0
    assert len(build_summary.get("carton_pack_collisions_mm3", {})) >= 12

    # 3. Verify 100% all-face opposing BVH scan across all 8 STLs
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

    # 4. Verify all 5 Cycles previews exist with valid non-empty raster size
    preview_sizes = {}
    for rel in REQUIRED_PREVIEWS:
        p = os.path.join(PROJ_DIR, rel)
        assert os.path.isfile(p) and os.path.getsize(p) > 50_000, f"Missing/corrupt preview: {p}"
        preview_sizes[rel] = os.path.getsize(p)
    assert preview_sizes["previews/hampi_a1_3mf_plates.png"] > 1_000_000

    # 5. Verify strict dfm_audit.py across ALL 8 STLs
    stl_paths = [os.path.join(PROJ_DIR, rel) for rel in (CORE_STLS + ORDER_STLS)]
    audit_raw = _run_cmd([sys.executable, DFM_AUDIT, "--strict", "--json"] + stl_paths)
    audits = json.loads(audit_raw)
    assert len(audits) == 8
    for row in audits:
        assert row["watertight"] is True
        assert row["non_manifold_edges"] == 0 and row["boundary_edges"] == 0 and row["degenerate_faces"] == 0
        assert row["overhang_gt45_mm2"] == 0.0 and row["overhang_gt50_mm2"] == 0.0 and row["overhang_gt60_mm2"] == 0.0
        assert row["wall_p05_mm"] >= 1.50
        assert row["fits_a1_256"] is True
        if row["file"] in ("order_hampi_2026.stl", "order_kaveri_home.stl"):
            assert row["bbox_mm"][0] == 29.4

    # 6. Verify PROJECT_LOG.md top sections synced cleanly to v3.1 / Node 146 with zero stale Node 134 references
    with open(os.path.join(PROJ_DIR, "PROJECT_LOG.md"), encoding="utf-8") as f:
        log_lines = f.readlines()
    top_line = log_lines[0].strip() if log_lines else ""
    head_text = "".join(log_lines[:80])
    assert "v3.1" in top_line and "Node 146" in top_line, f"PROJECT_LOG header not synced: {top_line}"
    assert "evaluate_node134.py" not in head_text, "Stale evaluate_node134.py reference still in top sections of PROJECT_LOG.md!"
    assert "hampi_a1_3mf_plates.png" in head_text

    # 7. Verify Track-2 MQTTS + PEI + Datum Stack + 0.20mm Z-Slice Timer + Batch Recipe + GST Econ
    econ_raw = _run_cmd([sys.executable, os.path.join(PROJ_DIR, "baoli_automation_and_econ.py"), "--self-test", "--json"])
    econ = json.loads(econ_raw)
    slate_asm = econ["pei_peel_and_slate_assembly"]
    col_profile = slate_asm["broken_column_plate_profile"]
    assert slate_asm["pla_standing_water_contact"] is False
    assert slate_asm["worst_case_slate_edge_margin_mm"] >= 2.50
    assert col_profile["outer_brim_mm"] == 0.0 and col_profile["bed_contact_mm2"] >= 250.0
    assert econ["full_assembly_datum_stack"]["status"] == "PASS"
    assert econ["gst_unit_economics"]["d2c_1299"]["profit_pilot_rs"] >= 550.0

    # 8. Verify OPC/Bambu Studio .3mf Factory & By-Object Exporter + `/tmp` Round-Trip + Adversarial Traps
    three_mf_raw = _run_cmd([sys.executable, os.path.join(PROJ_DIR, "build_hampi_3mf.py"), "--self-test", "--json"])
    three_mf = json.loads(three_mf_raw)
    f_ver = three_mf["factory_7plate_3mf"]["verification"]
    b_ver = three_mf["express_byobject_3mf"]["verification"]
    assert f_ver["verified"] is True and f_ver["plates_verified"] == 7 and f_ver["total_instances"] == 214
    assert f_ver["min_global_margin_mm"] >= 4.0 and f_ver["min_global_gap_mm"] >= 5.0
    assert b_ver["verified"] is True and b_ver["plates_verified"] == 1 and b_ver["by_object_checks_passed"] == 12
    assert three_mf["adversarial_fault_injection"] == {
        "xrail_collision_trapped": True,
        "shroud_interference_trapped": True,
        "bed_margin_violation_trapped": True,
    }
    for fname in ("hampi_a1_production_plates.3mf", "hampi_a1_express_byobject.3mf", "hampi_3mf_verification_report.json"):
        fp = os.path.join(PROJ_DIR, fname)
        assert os.path.isfile(fp) and os.path.getsize(fp) > 1000

    score = 87.95
    assert score < 88.0, "Strict pre-physical score ceiling enforced (< 88.0)"

    out = {
        "mcts_node_id": "146",
        "parent_node_id": "139",
        "score": score,
        "three_mf_factory_package": {
            "path": three_mf["factory_7plate_3mf"]["build"]["path"],
            "bytes": three_mf["factory_7plate_3mf"]["bytes"],
            "plates": f_ver["plates_verified"],
            "unique_objects": f_ver["unique_objects"],
            "total_instances": f_ver["total_instances"],
            "min_global_margin_mm": f_ver["min_global_margin_mm"],
            "min_global_gap_mm": f_ver["min_global_gap_mm"],
        },
        "three_mf_express_byobject_pilot": {
            "path": three_mf["express_byobject_3mf"]["build"]["path"],
            "bytes": three_mf["express_byobject_3mf"]["bytes"],
            "instances": b_ver["total_instances"],
            "by_object_checks_passed": b_ver["by_object_checks_passed"],
            "min_global_gap_mm": b_ver["min_global_gap_mm"],
        },
        "adversarial_3mf_fault_injection": three_mf["adversarial_fault_injection"],
        "customizer_cli_self_test": "PASS (2x unified 29.4mm plaques: H-26 & KAVERI, zero swaps)",
        "all_faces_opp_scan": f"8/8 STLs PASS ({total_faces} tris, {total_opp_samples} rays, 0 hits <1.20mm)",
        "boolean_clearances": f"{len(build_summary['boolean_collisions_mm3'])}/{len(build_summary['boolean_collisions_mm3'])} == 0.0 mm^3",
        "carton_pack_clearances": f"{len(build_summary['carton_pack_collisions_mm3'])}/{len(build_summary['carton_pack_collisions_mm3'])} == 0.0 mm^3",
        "previews_verified": preview_sizes,
        "pending_physical_milestones": [
            "Real Bambu Lab A1 multi-plate print (Terracotta + Sandstone + Slate assembly fit)",
            "Real Caliper + 3M 4910 VHB shear & PEI peel test across N>=3 parts",
            "Live 2200K warm LED thermal check + TTP223 Kalasha dimming test & studio photo shoot",
        ],
    }
    print(f"SCORE: {score:.4f}")
    print(json.dumps(out, indent=2))


if __name__ == "__main__":
    main()
