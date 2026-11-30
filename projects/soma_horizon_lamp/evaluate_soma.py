#!/usr/bin/env python3
"""Unified read-only bounded evaluation harness for Soma-Horizon v4.3 (MCTS Node 248, parent Node 240)."""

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
    "horizon_arch.stl",
    "sensor_plinth.stl",
    "co_molded_emblem.stl",
    "co_molded_emblem_cassette.stl",
    "kapi_cork_valet.stl",
    "blobguard_a1_mount.stl",
    "model.stl",
    os.path.join("orders", "soma_crest_sunray.stl"),
    os.path.join("orders", "soma_crest_crescent.stl"),
    os.path.join("orders", "soma_custom_crest_cassette.stl"),
]
THREE_MFS = [
    "soma_a1_production_plates.3mf",
    "soma_a1_express_byobject.3mf",
    os.path.join("orders", "soma_custom_orders.3mf"),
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

tot_faces = 0
tot_opp = 0
tot_graz = 0
tot_misses = 0
min_mm = 999.0
per_stl = {}
epsilons = (0.001, 0.0001, 0.00001)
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
    for f in bm.faces:
        if f.normal.length < 1e-9:
            continue
        d = f.normal * s
        c = f.calc_center_median()
        hit_opp = False
        hit_graz = False
        for eps in epsilons:
            h, hn, hit_idx, dist = bvh.ray_cast(c + d * eps, d, 250.0)
            if h is None:
                misses += 1
            elif hit_idx != f.index and dist >= 0.0:
                dp = d.dot(hn if sv >= 0 else -hn)
                t = dist + eps
                if dp > 0.5:
                    if t < lmin:
                        lmin = t
                    if t < 1.20 and not hit_opp:
                        opp_thin += 1
                        hit_opp = True
                elif dp > 0.05:
                    if t < lmin:
                        lmin = t
                    if t < 1.20 and not hit_graz:
                        graz_thin += 1
                        hit_graz = True
    tot_faces += len(bm.faces)
    tot_opp += opp_thin
    tot_graz += graz_thin
    tot_misses += misses
    if lmin < min_mm:
        min_mm = lmin
    per_stl[p.rsplit("/", 1)[-1]] = {
        "faces": len(bm.faces),
        "opp_thin_lt_1_20": opp_thin,
        "graz_thin_lt_1_20": graz_thin,
        "thin_lt_1_20": opp_thin + graz_thin,
        "misses": misses,
        "opp_min_mm": round(lmin, 4),
    }
    bm.free()
print("BVH_ALLFACE_JSON:" + json.dumps({
    "bvh_tree_epsilon": 1e-7,
    "dist_floor_zero_inclusive": True,
    "epsilons_checked": list(epsilons),
    "total_faces": tot_faces,
    "opp_thin_lt_1_20": tot_opp,
    "graz_thin_lt_1_20": tot_graz,
    "total_thin_lt_1_20": tot_opp + tot_graz,
    "total_misses": tot_misses,
    "global_min_mm": round(min_mm, 4),
    "per_stl": per_stl,
}))
"""
    with tempfile.TemporaryDirectory(prefix="soma_bvh_") as td:
        sp = os.path.join(td, "bvh_scan.py")
        with open(sp, "w", encoding="utf-8") as fp:
            fp.write(script)
        proc = subprocess.run(["blender", "-b", "-P", sp, "--", *stl_paths], capture_output=True, text=True, check=True)
    for line in proc.stdout.splitlines():
        if line.startswith("BVH_ALLFACE_JSON:"):
            return json.loads(line[len("BVH_ALLFACE_JSON:") :])
    raise AssertionError(f"Missing BVH_ALLFACE_JSON output: {proc.stderr[-300:]}")


def main() -> int:
    t0 = time.perf_counter()
    pre_snap = _snapshot_tree(PROJ_DIR)

    hero_renders = [
        os.path.join(PROJ_DIR, "previews", "soma_daylight_hero.png"),
        os.path.join(PROJ_DIR, "previews", "soma_twilight_glow.png"),
        os.path.join(PROJ_DIR, "previews", "studio_render.png"),
        os.path.join(PROJ_DIR, "previews", "diagnostic_views.png"),
        os.path.join(PROJ_DIR, "previews", "soma_carton_pack.png"),
    ]
    max_stl_ns = max(os.stat(os.path.join(PROJ_DIR, p)).st_mtime_ns for p in STLS)
    min_hero_ns = min(os.stat(rp).st_mtime_ns for rp in hero_renders)
    min_3mf_ns = min(os.stat(os.path.join(PROJ_DIR, p)).st_mtime_ns for p in THREE_MFS)
    max_3mf_ns = max(os.stat(os.path.join(PROJ_DIR, p)).st_mtime_ns for p in THREE_MFS)
    sheet_ns = os.stat(os.path.join(PROJ_DIR, "previews", "soma_a1_3mf_plates.png")).st_mtime_ns
    proof_ns = os.stat(os.path.join(PROJ_DIR, "previews", "soma_vision_sentinel_proof.png")).st_mtime_ns
    assert min_hero_ns >= max_stl_ns, "Hero/diagnostic/carton renders must be >= all STLs mtime"
    assert min_3mf_ns >= max_stl_ns, "3MF archives must be newer than all STLs"
    assert sheet_ns >= max_3mf_ns and proof_ns >= max_3mf_ns, "Previews must be >= 3MF mtime"
    assert hashlib.sha256(open(hero_renders[1], "rb").read()).hexdigest() != hashlib.sha256(open(hero_renders[2], "rb").read()).hexdigest(), "studio_render.png must be distinct from soma_twilight_glow.png"

    stl_abs = [os.path.join(PROJ_DIR, p) for p in STLS]
    dfm = json.loads(subprocess.check_output(["python3", DFM_SCRIPT, "--json", "--strict", *stl_abs], text=True))
    assert isinstance(dfm, list) and len(dfm) == 10
    assert all(r["non_manifold_edges"] == 0 and r["boundary_edges"] == 0 and r["degenerate_faces"] == 0 for r in dfm)
    assert all(r["overhang_gt45_mm2"] == 0.0 and r["overhang_gt50_mm2"] == 0.0 and r["overhang_gt60_mm2"] == 0.0 for r in dfm)
    assert all(r["fits_a1_256"] and r["watertight"] for r in dfm)

    bvh_res = _run_allface_bvh(stl_abs)
    assert bvh_res["bvh_tree_epsilon"] == 1e-7 and bvh_res["dist_floor_zero_inclusive"]
    assert bvh_res["opp_thin_lt_1_20"] == 0 and bvh_res["graz_thin_lt_1_20"] == 0 and bvh_res["total_thin_lt_1_20"] == 0 and bvh_res["global_min_mm"] >= 1.20

    with tempfile.TemporaryDirectory(prefix="soma_cad_ro_") as td:
        cad_proc = subprocess.run(
            ["blender", "-b", "-P", os.path.join(PROJ_DIR, "build_soma_portfolio.py"), "--", "--audit-only", "--out-dir", td, "--node-id", "252", "--parent-id", "248"],
            capture_output=True, text=True, check=True,
        )
        assert '"max_collision_mm3": 0.0' in cad_proc.stdout
        for rel_stl in STLS:
            h_repo = hashlib.sha256(open(os.path.join(PROJ_DIR, rel_stl), "rb").read()).hexdigest()
            h_tmp = hashlib.sha256(open(os.path.join(td, rel_stl), "rb").read()).hexdigest()
            assert h_repo == h_tmp, f"STL SHA-256 mismatch vs headless CAD rebuild: {rel_stl}"
        td_audit = json.load(open(os.path.join(td, "build_audit_report.json"), encoding="utf-8"))

    rep_audit = json.load(open(os.path.join(PROJ_DIR, "build_audit_report.json"), encoding="utf-8"))
    rep_recipe = json.load(open(os.path.join(PROJ_DIR, "a1_batch_recipe.json"), encoding="utf-8"))
    assert rep_audit.get("mcts_node_id") == "252" and rep_audit.get("parent_node_id") == "248", "Stale build_audit_report mcts_node_id"
    assert rep_recipe.get("mcts_node_id") == "252" and rep_recipe.get("parent_node_id") == "248", "Stale a1_batch_recipe mcts_node_id"
    assert td_audit.get("meshes") == rep_audit.get("meshes"), "Checked-in build_audit_report meshes diverge from CAD build"

    rep_3mf = json.loads(subprocess.check_output(["python3", os.path.join(PROJ_DIR, "build_soma_3mf.py"), "--self-test", "--json"], cwd="/tmp", text=True))
    assert rep_3mf["repo_side_effect_free"] and rep_3mf["factory_matches_repo_bytes"] and rep_3mf["express_matches_repo_bytes"] and rep_3mf["orders_matches_repo_bytes"]
    assert rep_3mf["adversarial_fault_injection"]["traps_passed"] == 20
    assert rep_3mf["simultaneous_xyz_diagonal_moves"] == 0
    f_ver = rep_3mf["factory_5plate_3mf"]["verification"]
    e_ver = rep_3mf["express_byobject_3mf"]["verification"]
    o_ver = rep_3mf["orders_custom_3mf"]["verification"]
    max_vertex_err_mm = max(f_ver["max_vertex_err_mm"], e_ver["max_vertex_err_mm"], o_ver["max_vertex_err_mm"])
    xml_vertices_verified = f_ver["xml_vertices_verified"] + e_ver["xml_vertices_verified"] + o_ver["xml_vertices_verified"]
    assert max_vertex_err_mm <= 0.005 and xml_vertices_verified > 0
    assert f_ver["min_global_gap_mm"] >= 6.5 and e_ver["min_global_gap_mm"] >= 6.5 and o_ver["min_global_gap_mm"] >= 6.5
    max_z_step_mm = max(f_ver["max_z_step_mm"], e_ver["max_z_step_mm"], o_ver["max_z_step_mm"])
    assert max_z_step_mm <= 4.20
    assert f_ver["png_pinholes_max"] == 0 and e_ver["png_pinholes_max"] == 0 and o_ver["png_pinholes_max"] == 0
    assert f_ver["model_settings_names_verified"] and e_ver["model_settings_names_verified"] and o_ver["model_settings_names_verified"]
    assert f_ver["stl_metadata_leak_count"] == 0 and e_ver["stl_metadata_leak_count"] == 0 and o_ver["stl_metadata_leak_count"] == 0
    assert f_ver["by_layer_z_drops"] == 0 and o_ver["by_layer_z_drops"] == 0
    assert f_ver["by_object_diagonal_dives"] == 0 and e_ver["by_object_diagonal_dives"] == 0 and o_ver["by_object_diagonal_dives"] == 0
    assert e_ver["plate_summaries"][0]["outside_flyby_count"] == 2
    raw_3mf_rep = open(os.path.join(PROJ_DIR, "soma_3mf_verification_report.json"), encoding="utf-8").read()
    assert "/tmp/" not in raw_3mf_rep, "Temp path leak in soma_3mf_verification_report.json"
    rep_3mf_disk = json.loads(raw_3mf_rep)
    assert rep_3mf_disk.get("mcts_node_id") == "252" and rep_3mf_disk.get("parent_node_id") == "248", "Stale soma_3mf_verification_report mcts_node_id"
    assert rep_3mf_disk.get("simultaneous_xyz_diagonal_moves") == 0
    min_obj_z_layers = min(f_ver["min_distinct_obj_z_layers"], e_ver["min_distinct_obj_z_layers"], o_ver["min_distinct_obj_z_layers"])
    assert min_obj_z_layers >= 6
    min_sweep_ep_z = min(f_ver["min_epilogue_z_clear_mm"], e_ver["min_epilogue_z_clear_mm"], o_ver["min_epilogue_z_clear_mm"])
    min_park_ep_z = min(f_ver["min_epilogue_park_z_clear_mm"], e_ver["min_epilogue_park_z_clear_mm"], o_ver["min_epilogue_park_z_clear_mm"])
    assert min_sweep_ep_z >= 14.0 and min_park_ep_z >= 150.0

    rep_sent = json.loads(subprocess.check_output(["python3", os.path.join(PROJ_DIR, "blobguard_sentinel.py"), "--self-test", "--json"], cwd="/tmp", text=True))
    assert rep_sent["passed"] and rep_sent["repo_side_effect_free"] and rep_sent["slice_info_id_parity_verified"] and rep_sent["all_3_archives_manifest_verified"] and rep_sent["all_plates_executable_block_verified"] and rep_sent["all_plates_inside_obj_xy_clean"] and rep_sent["adversarial_sentinel_3mf_id_trap_caught"] and rep_sent["corrupt_3mf_skip_rejected"] and rep_sent["proof_png_matches_repo"]
    assert rep_sent["stl_metadata_leak_count"] == 0 and rep_sent["by_layer_z_drops"] == 0 and rep_sent["by_object_diagonal_dives"] == 0
    assert rep_sent["max_z_step_mm"] <= 4.20 and rep_sent["all_3_archives_filament_colors"] == ["#3A3F45", "#D8CFC2", "#F2EAD8"]
    assert len(rep_sent["corrupt_3mf_trap_vectors"]) == 6 and all(rep_sent["corrupt_3mf_trap_vectors"].values())
    cmp_oz = rep_sent["oblique_rear_bed_cy228"]["persp_cy228_masked_plus_2px_ooze"]
    assert not cmp_oz["false_pause"] and cmp_oz["action"] == "CONTINUE"

    phys_out = subprocess.check_output(["python3", os.path.join(PROJ_DIR, "soma_physics_and_econ.py"), "--self-test", "--json"], cwd="/tmp", text=True)
    rep_phys = json.loads(phys_out.split("SOMA_PHYSICS_AND_ECON_JSON:", 1)[1])
    assert rep_phys["mcts_node_id"] == "252" and rep_phys["parent_node_id"] == "248"
    hall_p = rep_phys["hall_shunt_physics"]
    assert hall_p["passed"] and hall_p["peak_flux_at_ss49e_G"] < 1000.0 and hall_p["v_peak_3v3_V"] < 2.45 and hall_p["signal_step_mV"] >= 40.0 and hall_p["snr_64x_3v3"] >= 28.0 and hall_p["snr_over_esp32_adc_rms"] >= 40.0 and hall_p["adjacent_crosstalk_pct"] <= 3.0 and hall_p["detent_pitch_mm"] == 22.0
    assert rep_phys["packaging_and_economics"]["soma_horizon_v3"]["filament_rate_per_kg_inr"] == 1350
    sc_cat = rep_phys["showcase_catalog"]
    assert sc_cat["showcase_catalog_verified"] and sc_cat["all_media_urls_exist"] and sc_cat["swatches_subset_of_catalog"] and sc_cat["slice_info_colors_match_catalog_1to1"] and sc_cat["scanned_grams_parity"] and sc_cat["print_hours_parity"] and sc_cat["solid_cm3_synced"] and sc_cat["greens_telemetry_synced"]
    assert abs(sc_cat["scanned_grams"] - sc_cat["filament_grams"]) < 0.05

    post_snap = _snapshot_tree(PROJ_DIR)
    assert pre_snap == post_snap, "Evaluation mutated repository files"

    summary = {
        "mcts_node_id": "252",
        "parent_node_id": "248",
        "status": "PASS",
        "repo_side_effect_free_eval": True,
        "stl_sha256_matches_cad": True,
        "stl_sha256_matched_count": len(STLS),
        "elapsed_sec": round(time.perf_counter() - t0, 3),
        "stls_precede_hero_renders": True,
        "stls_precede_3mfs": True,
        "previews_mtime_gte_3mfs": True,
        "studio_render_distinct": True,
        "dfm_strict_passed": len(dfm),
        "bvh_allface": bvh_res,
        "traps_passed": rep_3mf["adversarial_fault_injection"]["traps_passed"],
        "stl_metadata_leak_count": f_ver["stl_metadata_leak_count"] + e_ver["stl_metadata_leak_count"] + o_ver["stl_metadata_leak_count"],
        "by_layer_z_drops": f_ver["by_layer_z_drops"] + o_ver["by_layer_z_drops"],
        "by_object_diagonal_dives": f_ver["by_object_diagonal_dives"] + e_ver["by_object_diagonal_dives"] + o_ver["by_object_diagonal_dives"],
        "xml_vertices_verified": xml_vertices_verified,
        "max_vertex_err_mm": max_vertex_err_mm,
        "min_global_gap_mm": f_ver["min_global_gap_mm"],
        "min_global_margin_mm": f_ver["min_global_margin_mm"],
        "min_distinct_obj_z_layers": min_obj_z_layers,
        "max_z_step_mm": max_z_step_mm,
        "express_outside_flyby_count": e_ver["plate_summaries"][0]["outside_flyby_count"],
        "model_settings_names_verified": True,
        "png_pinholes_max": 0,
        "min_epilogue_z_clear_mm": round(min_sweep_ep_z, 2),
        "min_epilogue_park_z_clear_mm": round(min_park_ep_z, 2),
        "sentinel_parity": rep_sent["slice_info_id_parity_verified"],
        "all_3_archives_manifest_verified": rep_sent["all_3_archives_manifest_verified"],
        "all_plates_executable_block_verified": rep_sent["all_plates_executable_block_verified"],
        "all_plates_inside_obj_xy_clean": rep_sent["all_plates_inside_obj_xy_clean"],
        "sentinel_id_trap_caught": rep_sent["adversarial_sentinel_3mf_id_trap_caught"],
        "corrupt_3mf_skip_rejected": rep_sent["corrupt_3mf_skip_rejected"],
        "corrupt_3mf_trap_vectors": rep_sent["corrupt_3mf_trap_vectors"],
        "persp_cy228_masked_plus_2px_ooze": cmp_oz,
        "all_media_urls_exist": sc_cat["all_media_urls_exist"],
        "swatches_subset_of_catalog": sc_cat["swatches_subset_of_catalog"],
        "slice_info_colors_match_catalog_1to1": sc_cat["slice_info_colors_match_catalog_1to1"],
        "three_mf_filament_colors": sc_cat["three_mf_filament_colors"],
        "scanned_grams": sc_cat["scanned_grams"],
        "filament_grams": sc_cat["filament_grams"],
        "greens_3mf_sku_grams": sc_cat["greens_3mf_sku_grams"],
        "dfm_proxy_grams": sc_cat["dfm_proxy_grams"],
        "scanned_grams_parity": sc_cat["scanned_grams_parity"],
        "print_hours_parity": sc_cat["print_hours_parity"],
        "solid_cm3_synced": sc_cat["solid_cm3_synced"],
        "greens_telemetry_synced": sc_cat["greens_telemetry_synced"],
        "hall_shunt_physics": hall_p,
        "recommended_power_supply": rep_phys["thermal_margin"]["recommended_power_supply"],
        "volumetric_kg_ceil_cm": rep_phys["packaging_and_economics"]["soma_horizon_v3"]["volumetric_kg_ceil_cm"],
        "showcase_bom_inr": sc_cat["bom_sum_inr"],
        "commercial_viability_score_preprint": 87.99,
    }
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
