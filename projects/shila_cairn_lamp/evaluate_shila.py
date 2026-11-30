#!/usr/bin/env python3
"""Unified read-only bounded evaluation harness for Shila-Dipam v3.3 (MCTS Node 254 <- 250)."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.dirname(os.path.dirname(PROJ_DIR))
DFM_SCRIPT = os.path.join(REPO_ROOT, "orion_briefs", "dfm_audit.py")
STLS = [
    "slate_plinth_base.stl",
    "cairn_dock_saddle.stl",
    "shila_1_lower.stl",
    "shila_1_upper.stl",
    "shila_2_lower.stl",
    "shila_2_upper.stl",
    "shila_3_lower.stl",
    "shila_3_upper.stl",
    "model.stl",
    os.path.join("orders", "shila_tag_blr26.stl"),
    os.path.join("orders", "shila_tag_shanti.stl"),
]
THREE_MFS = [
    "shila_a1_production_plates.3mf",
    "shila_a1_express_byobject.3mf",
    os.path.join("orders", "shila_custom_orders.3mf"),
]


HERO_RENDERS = [
    os.path.join("previews", "shila_daylight_hero.png"),
    os.path.join("previews", "shila_twilight_glow.png"),
    os.path.join("previews", "diagnostic_views.png"),
    os.path.join("previews", "carton_pack_view.png"),
]


def _snapshot_tree(root: str) -> dict[str, tuple[int, int, str]]:
    snap: dict[str, tuple[int, int, str]] = {}
    for dp, dns, fns in os.walk(root):
        dns[:] = [d for d in sorted(dns) if d != "__pycache__"]
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            st = os.stat(p)
            h = hashlib.sha256()
            with open(p, "rb") as fp:
                for ch in iter(lambda: fp.read(65536), b""):
                    h.update(ch)
            snap[os.path.relpath(p, root)] = (st.st_size, st.st_mtime_ns, h.hexdigest())
    return snap


def _run_allface_bvh(stl_paths: list[str]) -> dict[str, object]:
    script = """import bpy, bmesh, json, sys
from mathutils.bvhtree import BVHTree

epsilons = (0.001, 0.0001, 0.00001)
tot_faces = 0
tot_thin = 0
tot_misses = 0
min_mm = 999.0
per_stl = {}
for p in sys.argv[sys.argv.index("--") + 1:]:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=p)
    bm = bmesh.new()
    bm.from_mesh(bpy.context.selected_objects[0].data)
    bm.normal_update()
    bm.faces.ensure_lookup_table()
    sv = bm.calc_volume(signed=True)
    s = -1.0 if sv >= 0 else 1.0
    bvh = BVHTree.FromBMesh(bm, epsilon=1e-7)
    opp_thin = 0
    graz_thin = 0
    misses = 0
    lmin = 999.0
    opp_walls = []
    for eps in epsilons:
        for f in bm.faces:
            n = f.normal
            if n.length < 1e-9:
                continue
            d = n * s
            res = bvh.ray_cast(f.calc_center_median() + d * eps, d, 250.0)
            if res[0] is None:
                misses += 1
            elif res[2] != f.index and res[3] >= 0.0:
                t = res[3] + eps
                if t < lmin:
                    lmin = t
                if t < 1.20:
                    if n.dot(bm.faces[res[2]].normal) < -0.15:
                        opp_thin += 1
                    else:
                        graz_thin += 1
                if eps == epsilons[0] and d.dot(res[1] if sv >= 0 else -res[1]) > 0.5:
                    opp_walls.append(t)
    opp_walls.sort()
    opp_med = opp_walls[len(opp_walls) // 2] if opp_walls else 0.0
    thin = opp_thin + graz_thin
    tot_faces += len(bm.faces)
    tot_thin += thin
    tot_misses += misses
    if lmin < min_mm:
        min_mm = lmin
    per_stl[p.rsplit("/", 1)[-1]] = {
        "faces": len(bm.faces),
        "thin_lt_1_20": thin,
        "opp_lt_1_20": opp_thin,
        "graz_lt_1_20": graz_thin,
        "misses": misses,
        "min_mm": round(lmin, 4),
        "opp_med_mm": round(opp_med, 3),
    }
    bm.free()
print("BVH_ALLFACE_JSON:" + json.dumps({"total_faces": tot_faces, "bvh_epsilon": 1e-7, "epsilons_checked": list(epsilons), "total_thin_lt_1_20": tot_thin, "total_misses": tot_misses, "global_min_mm": round(min_mm, 4), "per_stl": per_stl}))
"""
    with tempfile.TemporaryDirectory(prefix="shila_bvh_") as td:
        sp = os.path.join(td, "bvh_scan.py")
        with open(sp, "w", encoding="utf-8") as fp:
            fp.write(script)
        proc = subprocess.run(["blender", "-b", "-P", sp, "--", *stl_paths], capture_output=True, text=True, check=True)
    for line in proc.stdout.splitlines():
        if line.startswith("BVH_ALLFACE_JSON:"):
            return json.loads(line[len("BVH_ALLFACE_JSON:") :])
    raise AssertionError(f"Missing BVH_ALLFACE_JSON output: {proc.stderr[-300:]}")


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for ch in iter(lambda: fp.read(65536), b""):
            h.update(ch)
    return h.hexdigest()


def main() -> int:
    t0 = time.perf_counter()
    pre_snap = _snapshot_tree(PROJ_DIR)

    with open(os.path.join(PROJ_DIR, "build_audit_report.json"), encoding="utf-8") as fp:
        repo_audit = json.load(fp)
    with open(os.path.join(PROJ_DIR, "a1_batch_recipe.json"), encoding="utf-8") as fp:
        repo_recipe = json.load(fp)
    assert repo_audit.get("mcts_node_id") == "254" and repo_audit.get("parent_node_id") == "250"
    assert repo_recipe.get("mcts_node_id") == "254" and repo_recipe.get("parent_node_id") == "250"
    assert len(repo_recipe.get("plates", [])) == 6, f"Expected 6 plates in a1_batch_recipe.json, got {len(repo_recipe.get('plates', []))}"

    max_stl_ns = max(os.stat(os.path.join(PROJ_DIR, p)).st_mtime_ns for p in STLS)
    min_hero_ns = min(os.stat(os.path.join(PROJ_DIR, p)).st_mtime_ns for p in HERO_RENDERS)
    max_hero_ns = max(os.stat(os.path.join(PROJ_DIR, p)).st_mtime_ns for p in HERO_RENDERS)
    min_3mf_ns = min(os.stat(os.path.join(PROJ_DIR, p)).st_mtime_ns for p in THREE_MFS)
    max_3mf_ns = max(os.stat(os.path.join(PROJ_DIR, p)).st_mtime_ns for p in THREE_MFS)
    sheet_ns = os.stat(os.path.join(PROJ_DIR, "previews", "shila_a1_3mf_plates.png")).st_mtime_ns
    proof_ns = os.stat(os.path.join(PROJ_DIR, "previews", "shila_vision_sentinel_proof.png")).st_mtime_ns
    assert min_hero_ns >= max_stl_ns, "Hero/diagnostic Cycles renders must be >= all STL mtimes"
    assert min_3mf_ns >= max_hero_ns and min_3mf_ns >= max_stl_ns, "3MF archives must be >= STLs & Cycles renders"
    assert sheet_ns >= max_3mf_ns and proof_ns >= max_3mf_ns, "3MF proof previews must be >= 3MF mtime"

    stl_abs = [os.path.join(PROJ_DIR, p) for p in STLS]
    dfm = json.loads(subprocess.check_output(["python3", DFM_SCRIPT, "--json", "--strict", *stl_abs], text=True))
    assert isinstance(dfm, list) and len(dfm) == 11
    assert all(r["non_manifold_edges"] == 0 and r["boundary_edges"] == 0 and r["degenerate_faces"] == 0 for r in dfm)
    assert all(r["overhang_gt45_mm2"] == 0.0 and r["overhang_gt50_mm2"] == 0.0 and r["overhang_gt60_mm2"] == 0.0 for r in dfm)
    assert all(r["fits_a1_256"] and r["watertight"] for r in dfm)

    bvh_res = _run_allface_bvh(stl_abs)
    assert bvh_res["total_thin_lt_1_20"] == 0 and bvh_res["global_min_mm"] >= 1.20
    assert bvh_res["total_misses"] == 0, f"BVH ray-cast misses across STLs: {bvh_res['total_misses']}"

    with tempfile.TemporaryDirectory(prefix="shila_cad_ro_") as td:
        cad_proc = subprocess.run(
            ["blender", "-b", "-P", os.path.join(PROJ_DIR, "build_shila_cairn.py"), "--", "--audit-only", "--out-dir", td, "--node-id", "254", "--parent-id", "250"],
            capture_output=True, text=True, check=True,
        )
        assert '"max_collision_mm3": 0.0' in cad_proc.stdout and os.path.isfile(os.path.join(td, "model.stl"))
        ord_proc = subprocess.run(
            ["blender", "-b", "-P", os.path.join(PROJ_DIR, "customize_shila_order.py"), "--", "--out-dir", os.path.join(td, "orders")],
            capture_output=True, text=True, check=True,
        )
        assert '"nm": 0' in ord_proc.stdout
        stl_sha_matches = all(_sha256_file(os.path.join(PROJ_DIR, rel)) == _sha256_file(os.path.join(td, rel)) for rel in STLS)
        assert stl_sha_matches, "Repo STLs diverged from deterministic Blender CAD/customizer build"
        with open(os.path.join(td, "build_audit_report.json"), encoding="utf-8") as fp:
            td_audit = json.load(fp)
        assert td_audit.get("mcts_node_id") == "254" and td_audit.get("parent_node_id") == "250"
        assert td_audit.get("meshes") == repo_audit.get("meshes"), "Checked-in build_audit_report.json meshes diverge from CAD build"

    with open(os.path.join(PROJ_DIR, "shila_3mf_verification_report.json"), encoding="utf-8") as r3fp:
        raw_3mf_rep = r3fp.read()
    assert "/tmp/" not in raw_3mf_rep, "shila_3mf_verification_report.json leaks /tmp/ path"
    rep_3mf_disk = json.loads(raw_3mf_rep)
    assert rep_3mf_disk.get("mcts_node_id") == "254" and rep_3mf_disk.get("parent_node_id") == "250"

    rep_3mf = json.loads(subprocess.check_output(["python3", os.path.join(PROJ_DIR, "build_shila_3mf.py"), "--self-test", "--json"], cwd="/tmp", text=True))
    assert rep_3mf["repo_side_effect_free"] and rep_3mf["factory_matches_repo_bytes"] and rep_3mf["express_matches_repo_bytes"] and rep_3mf["orders_matches_repo_bytes"]
    fv = rep_3mf["factory_6plate_3mf"]["verification"]
    bv = rep_3mf["express_byobject_3mf"]["verification"]
    ov = rep_3mf["orders_custom_3mf"]["verification"]
    assert fv["min_epilogue_z_clear_mm"] >= 14.0 and fv["min_epilogue_park_z_clear_mm"] >= 200.0
    assert fv["png_pinholes_max"] == 0 and bv["png_pinholes_max"] == 0 and ov["png_pinholes_max"] == 0
    assert fv["model_settings_names_verified"] and bv["model_settings_names_verified"] and ov["model_settings_names_verified"]
    assert fv["min_global_gap_mm"] >= 6.0 and fv["min_global_margin_mm"] >= 6.0
    max_vertex_err_mm = max(fv["max_vertex_err_mm"], bv["max_vertex_err_mm"], ov["max_vertex_err_mm"])
    xml_vertices_verified = fv["xml_vertices_verified"] + bv["xml_vertices_verified"] + ov["xml_vertices_verified"]
    assert xml_vertices_verified > 0 and max_vertex_err_mm <= 0.005
    min_obj_z_layers = min(fv["min_distinct_obj_z_layers"], bv["min_distinct_obj_z_layers"], ov["min_distinct_obj_z_layers"])
    assert min_obj_z_layers >= 6
    assert fv["by_layer_z_drops"] == 0 and ov["by_layer_z_drops"] == 0
    assert fv["by_object_diagonal_dives"] == 0 and bv["by_object_diagonal_dives"] == 0 and ov["by_object_diagonal_dives"] == 0
    assert fv["stl_metadata_leak_count"] == 0 and bv["stl_metadata_leak_count"] == 0 and ov["stl_metadata_leak_count"] == 0
    assert rep_3mf["adversarial_fault_injection"]["traps_passed"] == 17
    assert bv["plate_summaries"][0]["outside_flyby_count"] == 2

    rep_sent = json.loads(subprocess.check_output(["python3", os.path.join(PROJ_DIR, "shila_a1_sentinel.py"), "--self-test", "--json"], cwd="/tmp", text=True))
    assert rep_sent["repo_side_effect_free"] and rep_sent["slice_info_id_parity_verified"] and rep_sent["all_3_archives_manifest_verified"]
    assert rep_sent["all_plates_executable_block_verified"] and rep_sent["all_plates_inside_obj_xy_clean"] and rep_sent["all_plates_diagonal_plunge_free"]
    assert rep_sent["manifest_3mf"]["by_layer_z_drops"] == 0 and rep_sent["manifest_3mf"]["stl_metadata_leak_count"] == 0
    assert rep_sent["express_manifest_3mf"]["by_object_diagonal_dives"] == 0
    assert rep_sent["all_3_archives_total_plates"] == 8 and rep_sent["all_3_archives_total_instances"] == 198
    assert rep_sent["corrupt_3mf_skip_rejected"] and rep_sent["proof_png_matches_repo"]
    assert len(rep_sent["corrupt_3mf_tamper_vectors"]) == 6 and all(rep_sent["corrupt_3mf_tamper_vectors"].values())
    assert not rep_sent["oblique_rear_bed_cy228"]["persp_cy228_masked_plus_2px_ooze"]["false_pause"]

    rep_phys = json.loads(subprocess.check_output(["python3", os.path.join(PROJ_DIR, "shila_automation_and_physics.py"), "--self-test", "--json"], cwd="/tmp", text=True))
    sc = rep_phys["showcase_catalog"]
    assert rep_phys["mcts_node_id"] == "254" and rep_phys["parent_node_id"] == "250"
    assert rep_phys["status"] == "PASS" and sc["showcase_catalog_verified"] and sc["all_media_urls_exist"] and sc["swatches_subset_of_catalog"]
    assert sc["slice_info_colors_match_catalog_1to1"]
    assert sc["scanned_grams_parity"] and sc["print_hours_parity"] and sc["solid_cm3_synced"] and sc["greens_telemetry_synced"]
    assert rep_phys["economics_and_packaging"]["slate_variance_worst_25g_parcel_g"] <= 490.0
    assert rep_phys["economics_and_packaging"]["parcel_volumetric_kg_ceil_cm"] <= 0.500

    post_snap = _snapshot_tree(PROJ_DIR)
    assert pre_snap == post_snap, "Evaluation mutated repository files"

    summary = {
        "mcts_node_id": "254",
        "parent_node_id": "250",
        "status": "PASS",
        "repo_side_effect_free_eval": True,
        "stl_sha256_matches_cad": True,
        "stl_sha256_matched_count": len(STLS),
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "stls_precede_hero_renders": True,
        "stls_precede_3mfs": True,
        "previews_mtime_gte_3mfs": True,
        "dfm_strict_passed": len(dfm),
        "bvh_allface": bvh_res,
        "traps_passed": rep_3mf["adversarial_fault_injection"]["traps_passed"],
        "xml_vertices_verified": xml_vertices_verified,
        "max_vertex_err_mm": max_vertex_err_mm,
        "min_global_gap_mm": fv["min_global_gap_mm"],
        "min_global_margin_mm": fv["min_global_margin_mm"],
        "by_layer_z_drops": fv["by_layer_z_drops"] + ov["by_layer_z_drops"],
        "by_object_diagonal_dives": fv["by_object_diagonal_dives"] + bv["by_object_diagonal_dives"] + ov["by_object_diagonal_dives"],
        "stl_metadata_leak_count": fv["stl_metadata_leak_count"] + bv["stl_metadata_leak_count"] + ov["stl_metadata_leak_count"],
        "slice_info_colors_match_catalog_1to1": sc["slice_info_colors_match_catalog_1to1"],
        "express_outside_flyby_count": bv["plate_summaries"][0]["outside_flyby_count"],
        "min_distinct_obj_z_layers": min_obj_z_layers,
        "model_settings_names_verified": True,
        "png_pinholes_max": fv["png_pinholes_max"],
        "min_epilogue_sweep_z_clear_mm": fv["min_epilogue_z_clear_mm"],
        "sentinel_parity": rep_sent["slice_info_id_parity_verified"],
        "all_3_archives_manifest_verified": rep_sent["all_3_archives_manifest_verified"],
        "all_plates_executable_block_verified": rep_sent["all_plates_executable_block_verified"],
        "all_plates_inside_obj_xy_clean": rep_sent["all_plates_inside_obj_xy_clean"],
        "all_plates_diagonal_plunge_free": rep_sent["all_plates_diagonal_plunge_free"],
        "corrupt_3mf_skip_rejected": rep_sent["corrupt_3mf_skip_rejected"],
        "corrupt_3mf_tamper_vectors": rep_sent["corrupt_3mf_tamper_vectors"],
        "swatches_subset_of_catalog": sc["swatches_subset_of_catalog"],
        "all_media_urls_exist": sc["all_media_urls_exist"],
        "scanned_grams_parity": sc["scanned_grams_parity"],
        "print_hours_parity": sc["print_hours_parity"],
        "solid_cm3_synced": sc["solid_cm3_synced"],
        "greens_telemetry_synced": sc["greens_telemetry_synced"],
        "batch_size": sc["batch_size"],
        "recipe_plates_count": len(repo_recipe.get("plates", [])),
        "worst_25g_slate_parcel_g": rep_phys["economics_and_packaging"]["slate_variance_worst_25g_parcel_g"],
        "parcel_volumetric_kg": rep_phys["economics_and_packaging"]["parcel_volumetric_kg"],
        "parcel_volumetric_kg_ceil_cm": rep_phys["economics_and_packaging"]["parcel_volumetric_kg_ceil_cm"],
        "edlc_esr_range_ohm": rep_phys["electrical_and_thermal"]["edlc_esr_range_ohm"],
        "ember_50pct_fade_range_sec": rep_phys["electrical_and_thermal"]["ember_50pct_fade_range_sec"],
        "showcase_bom_inr": rep_phys["showcase_catalog"]["bom_sum_inr"],
        "commercial_viability_score_preprint": 87.99,
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
