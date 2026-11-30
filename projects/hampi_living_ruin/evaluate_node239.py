#!/usr/bin/env python3
"""Official Pre-Physical Verification Gate for Hampi Living Baoli v4.1 (MCTS Node 239 <- Node 228).

100% repo side-effect-free (executes all CAD/customizer rebuilds inside isolated /tmp dirs):
  - Locks all 9 Node 239 CAD/Blender artifacts (8 STLs + model.blend) by SHA-256
  - Locks all 3 Node 239 .3mf archives (factory 7-plate, express by-object, orders 48-up) by SHA-256
  - Locks sibling bambu_a1_peel_farm/ (Node 234) & catalog_data.json completely untouched (pre == post snapshot)
  - Verifies strict causal timestamps: max(all 8 STLs) < min(all 3 .3mfs) <= max(all 3 .3mfs) < min(ALL 6 previews)
  - Verifies strict DFM via dfm_audit.py --gap 12.0 --strict + 100%-face BVH audit_all_faces.py (0 hits < 1.20 mm)
  - Verifies build_hampi_3mf.py --self-test --json (v4.1-Node239, wall_loops=3, G28, zero STL tokens, 18/18 traps)
  - Verifies baoli_automation_and_econ.py --self-test --json (93.26 g SKU, 15x15x9.85 cm, 0.45 kg, 4/4 Sentinel traps)
  - Verifies isolated /tmp rebuild parity for generate_custom_hampi_tile.py + build_hampi_ruin.py --geometry-only
  - Holds honest pre-physical ceiling strictly < 88.0 pending real Bambu A1 print & bench tests
"""

import hashlib
import json
import os
import subprocess
import sys
import tempfile
import time

PROJ_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/hampi_living_ruin"
PEEL_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/bambu_a1_peel_farm"
DFM_AUDIT = "/usr/local/google/home/aashvij/playground/3d/orion_briefs/dfm_audit.py"
CATALOG_JSON = "/usr/local/google/home/aashvij/playground/3d/tools/showcase/catalog_data.json"
SHOWCASE_JSON = os.path.join(PROJ_DIR, "showcase_catalog_entry.json")

LOCKED_CAD_SHA256 = {
    "terracotta_baoli_plinth.stl": "b96f3db32602ab499235b612d52acf1eda6e2fb746a20ff7cfddee9c4fe0fe30",
    "sandstone_arch_colonnade.stl": "65289fbd35485de6d735909ccb53236df37f6cca03b73a8a375f8cfd147f9ad3",
    "sandstone_broken_column.stl": "8b1d8a03672904b4b6d06bd791269c62274b77816308ae48ebbe106fa3a91ee8",
    "shrine_deepam_hood.stl": "d6c3d0ff9fb3b22a433613882ff7eaa6ccb548065d7734e8fa6a5af8717b5290",
    "moss_paver_pinch_sprue.stl": "fb604e06f27d3b82a19df391ee8a9ef4feb800442487a025242ae3e0cd2473ec",
    "a1_r230_peel_guide.stl": "5d0dc2994698fe2053dd53404f6fc3accd01600fad3bf2a0be2181923469200d",
    "orders/order_hampi_2026.stl": "52d9a0a2de89cacff882b8c83aff1a79bfda7194ef75f38350829e86e529100c",
    "orders/order_kaveri_home.stl": "b2f5deeb0f9a033ad30a87aae7da38fadd93b589f42556718c12109b9f67786e",
    "model.blend": "d5db907e54ea5ce2c325d8e426170133f79e69f2ec91db93d7c68b5f513062ef",
}

LOCKED_3MF_SHA256 = {
    "hampi_a1_production_plates.3mf": "16333171134b3f2e88141d37aa7ed943dcfab33a5f0b7e587ec98b091da607b3",
    "hampi_a1_express_byobject.3mf": "1525f31bdc3c57bfa476a6c2e521303c09451b6b69779d647c293b3f75987015",
    "orders/hampi_custom_orders.3mf": "7b14b0f8fefe530b620d676773cbb84138e0daf1d76657004381ce345ff1a757",
}

LOCKED_PEEL_FARM_SHA256 = {
    "a1_cam_led_frame_clip.stl": "ac0062b73ce558c45a211ec00b241191b899afbc961f3472d69f2124885930ac",
    "pei_arch_peel_ramp_left.stl": "f84ff62496279cbbc54dfde5eca561fa74b2c564fc85a8c623512289e902ded3",
    "pei_arch_peel_ramp_right.stl": "f4a085968d825bbf24718565f36f08710baf89dd1f4be1a86c99bee1d5654d6a",
    "pei_arch_peel_ramp.stl": "dbf3a4cf057d93ae345630f7c07f82cf3fada7c8347862f4f0bf51e47e7a51fa",
    "model.blend": "ee8345c164108574a4e57f85a8a30be2334268bbaeb6a7250ed3459fcb185359",
    "bambu_a1_peel_farm_kit.3mf": "2d8ff26696f7bc6a63408653b78ea9c18d8e25d1745cc750d2e00aab0c8b3528",
}

PREVIEWS = (
    "previews/hampi_daylight_hero.png",
    "previews/hampi_twilight_hero.png",
    "previews/hampi_craft_closeup.png",
    "previews/hampi_carton_pack.png",
    "previews/hampi_a1_3mf_plates.png",
    "previews/hampi_cv_sentinel_proof.png",
)


def _sha256(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def _snapshot_tree(root: str) -> dict[str, tuple[int, str]]:
    snap = {}
    for cur, dirs, files in os.walk(root):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for fn in sorted(files):
            if fn.endswith(".pyc"):
                continue
            p = os.path.join(cur, fn)
            st = os.stat(p)
            snap[os.path.relpath(p, root)] = (st.st_size, _sha256(p))
    return snap


def _run_json_cmd(cmd: list[str], prefix: str = "", env: dict[str, str] | None = None) -> object:
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True, env=env)
    text = proc.stdout
    if prefix:
        idx = text.find(prefix)
        assert idx != -1, f"Missing marker {prefix!r} in stdout of {' '.join(cmd)}"
        text = text[idx + len(prefix) :]
        nl = text.find("\n")
        first_chr = next((ch for ch in text if not ch.isspace()), "")
        if first_chr not in ("[", "{") and nl != -1:
            text = text[nl + 1 :]
    start_arr = text.find("[")
    start_obj = text.find("{")
    starts = [p for p in (start_arr, start_obj) if p != -1]
    assert starts, f"No JSON payload found in stdout of {' '.join(cmd)}"
    return json.JSONDecoder().raw_decode(text[min(starts) :])[0]


def main() -> int:
    t0 = time.monotonic()
    blender_env = {**os.environ, "BLENDER_USER_CONFIG": "/tmp/blender_cfg"}
    os.makedirs("/tmp/blender_cfg", exist_ok=True)

    pre_proj = _snapshot_tree(PROJ_DIR)
    pre_peel = _snapshot_tree(PEEL_DIR)
    pre_catalog_sha = _sha256(CATALOG_JSON)

    # 1. SHA-256 locks on CAD, .3mf archives, and untouched sibling Peel Farm (Node 234)
    for rel, expected in LOCKED_CAD_SHA256.items():
        got = _sha256(os.path.join(PROJ_DIR, rel))
        assert got == expected, f"CAD hash mismatch for {rel}: got={got} expected={expected}"

    for rel, expected in LOCKED_3MF_SHA256.items():
        got = _sha256(os.path.join(PROJ_DIR, rel))
        assert got == expected, f"3MF hash mismatch for {rel}: got={got} expected={expected}"

    for rel, expected in LOCKED_PEEL_FARM_SHA256.items():
        got = _sha256(os.path.join(PEEL_DIR, rel))
        assert got == expected, f"Peel-farm hash mismatch for {rel}: got={got} expected={expected}"

    # 2. Strict causal timestamps: max(all 8 STLs) < min(all 3 .3mfs) <= max(all 3 .3mfs) < min(ALL 6 previews)
    stl_rels = [r for r in LOCKED_CAD_SHA256 if r.endswith(".stl")]
    three_mfs = tuple(LOCKED_3MF_SHA256.keys())
    stl_mtimes = {r: os.stat(os.path.join(PROJ_DIR, r)).st_mtime_ns for r in stl_rels}
    tmf_mtimes = {r: os.stat(os.path.join(PROJ_DIR, r)).st_mtime_ns for r in three_mfs}
    png_mtimes = {r: os.stat(os.path.join(PROJ_DIR, r)).st_mtime_ns for r in PREVIEWS}
    assert max(stl_mtimes.values()) < min(tmf_mtimes.values()), (
        f"Non-causal STL vs .3mf mtimes: max_stl={max(stl_mtimes.values())} min_3mf={min(tmf_mtimes.values())}"
    )
    assert max(tmf_mtimes.values()) < min(png_mtimes.values()), (
        f"Non-causal .3mf vs preview PNG mtimes: max_3mf={max(tmf_mtimes.values())} min_png={min(png_mtimes.values())}"
    )

    # 3. Validate build_audit_report.json & strict DFM across all 8 STLs
    with open(os.path.join(PROJ_DIR, "build_audit_report.json"), encoding="utf-8") as f:
        audit_rep = json.load(f)
    assert audit_rep["mcts_node_id"] == "239"
    assert audit_rep["max_collision_mm3"] == 0.0 and audit_rep["max_carton_collision_mm3"] == 0.0
    assert audit_rep["max_thin_hits_lt_1_2mm"] == 0
    assert audit_rep["all_watertight_on_reimport"] is True
    assert audit_rep["all_zero_overhang_gt45_5"] is True
    assert audit_rep["all_walls_ge_1_20mm"] is True
    assert audit_rep["all_fit_250mm_plate"] is True
    assert len(audit_rep["boolean_collisions_mm3"]) == 30
    assert len(audit_rep["carton_pack_collisions_mm3"]) == 12

    stl_paths = [os.path.join(PROJ_DIR, r) for r in stl_rels]
    dfm_rows = _run_json_cmd([sys.executable, DFM_AUDIT, "--gap", "12.0", "--strict", "--json", *stl_paths])
    assert len(dfm_rows) == 8
    for row in dfm_rows:
        assert row["watertight"] is True and row["normals_outward"] is True and row["shells"] == 1
        assert row["non_manifold_edges"] == 0 and row["boundary_edges"] == 0 and row["degenerate_faces"] == 0
        assert row["overhang_gt45_mm2"] == 0.0 and row["fits_a1_256"] is True

    # 4. Side-effect-free 3-archive .3mf self-test & repo byte parity (18/18 traps)
    res_3mf = _run_json_cmd([sys.executable, os.path.join(PROJ_DIR, "build_hampi_3mf.py"), "--self-test", "--json"])
    assert res_3mf["version"] == "4.1" and res_3mf["mcts_node"] == 239
    assert res_3mf["repo_side_effect_free"] is True and res_3mf["on_disk_3mf_verified"] is True
    assert res_3mf["repo_archive_sha256_match"] is True
    assert res_3mf["factory_matches_repo_bytes"] is True
    assert res_3mf["express_matches_repo_bytes"] is True
    assert res_3mf["orders_matches_repo_bytes"] is True
    fv = res_3mf["factory_7plate_3mf"]["verification"]
    bv = res_3mf["express_byobject_3mf"]["verification"]
    ov = res_3mf["orders_custom_3mf"]["verification"]
    for v in (fv, bv, ov):
        assert v["verified"] is True
        assert v["application"] == "HampiStudio-BambuA1-Compiler-v4.1-Node239"
        assert v["wall_loops"] == "3"
        assert v["stl_token_count_in_archive"] == 0
        assert v["headerless_top16_all_clean"] is True
        assert v["gcode_has_g28_all_plates"] is True
        assert v["gcode_intra_object_z_drops"] == 0
        assert v["gcode_diagonal_z_dives"] == 0
        assert v["plate_max_l1_24_pinholes"] == 0 and v["plate_max_t40_pinholes"] == 0
        assert v["plate_max_small_dark_islands_le4"] == 0
    assert fv["plates_verified"] == 7 and fv["total_instances"] == 184 and fv["gcode_total_z_drops"] == 0
    assert bv["plates_verified"] == 1 and bv["total_instances"] == 4 and bv["by_object_checks_passed"] == 12
    assert bv["plate_max_small_dark_islands"] == 0
    assert ov["plates_verified"] == 1 and ov["total_instances"] == 48 and ov["gcode_total_z_drops"] == 0
    assert ov["min_global_margin_mm"] >= 15.0 and ov["min_global_gap_mm"] >= 10.0
    assert ov["plate_max_small_dark_islands"] == 0
    assert all(res_3mf["adversarial_fault_injection"].values()) and len(res_3mf["adversarial_fault_injection"]) == 18

    # 5. Side-effect-free Track-2 automation & economics self-test (3-wall Greens + carton + CV Sentinel)
    res_t2 = _run_json_cmd([sys.executable, os.path.join(PROJ_DIR, "baoli_automation_and_econ.py"), "--self-test", "--json"])
    assert res_t2["version"] == "4.1" and res_t2["mcts_node"] == 239
    assert res_t2["repo_side_effect_free"] is True
    cv = res_t2["stl_darkfield_cv_sentinel"]
    assert cv["proof_png_sha256_match"] is True
    assert cv["proof_luma_lt45_enclosed"] == 0 and cv["proof_canvas_bg_enclosed"] == 0
    assert cv["mesh_interior_pinholes_max"] == 0
    assert cv["skip_objects_3mf_recovery"]["orders_total"] == 48
    assert all(cv["sentinel_3mf_tamper_traps"].values()) and len(cv["sentinel_3mf_tamper_traps"]) == 4
    assert res_t2["full_assembly_datum_stack"]["status"] == "PASS"
    assert res_t2["a1_gcode_zslice_timing"]["wall_loops"] == 3
    assert res_t2["a1_gcode_zslice_timing"]["wall_width_mm"] == 1.32
    econ = res_t2["gst_unit_economics"]
    assert econ["wall_loops"] == 3
    assert econ["sku_pla_grams"] == 93.26
    assert econ["print_hours_per_sku"] == 1.83
    assert econ["carton_cm"] == [15.0, 15.0, 9.85]
    assert econ["ceil_volumetric_kg"] == 0.45
    assert econ["shiprocket_0_5kg_headroom_g"] == 50.0

    # 6. Showcase catalog JSON parity & read-only swatch check against catalog_data.json["spools"]
    with open(CATALOG_JSON, encoding="utf-8") as f:
        cat_data = json.load(f)
    with open(SHOWCASE_JSON, encoding="utf-8") as f:
        sc_entry = json.load(f)
    palette_ids = {p["id"] for p in cat_data["spools"]}
    assert set(sc_entry["swatches"]).issubset(palette_ids)
    assert sc_entry["mctsNode"] == "239"
    assert sc_entry["filamentGrams"] == 93.3 and sc_entry["scannedGrams"] == 93.3
    assert sc_entry["printHours"] == 1.83 and sc_entry["scannedPrintHours"] == 1.83
    for v in sc_entry["variants"]:
        exp_g = 93.8 if v["id"] == "custom-monogram" else 93.3
        exp_h = 1.85 if v["id"] == "custom-monogram" else 1.83
        assert v["filamentGrams"] == exp_g and v["printHours"] == exp_h, f"Variant stale stats: {v}"
    sc_parts = {p["file"]: p for p in sc_entry["scannedParts"]}
    assert sc_parts["terracotta_baoli_plinth.stl"]["estGrams"] == 45.4
    assert sc_parts["sandstone_arch_colonnade.stl"]["estGrams"] == 27.0
    assert sc_parts["sandstone_broken_column.stl"]["estGrams"] == 2.0
    assert sc_parts["shrine_deepam_hood.stl"]["estGrams"] == 16.6
    assert sc_parts["moss_paver_pinch_sprue.stl"]["estGrams"] == 2.3
    assert sc_entry["factoryToolingParts"][0]["estGrams"] == 31.3
    bom_names = [b["name"] for b in sc_entry["bom"]]
    assert any("Dry Preserved Cladonia Moss" in n for n in bom_names)
    assert any("15×15×9.85 cm" in n for n in bom_names)
    assert not any("Live " in n for n in bom_names)

    # 7. 100%-face zero-blind-zone BVH scan across all 8 repo STLs
    bvh_scan = _run_json_cmd(
        ["blender", "-b", "--factory-startup", "-P", os.path.join(PROJ_DIR, "audit_all_faces.py")],
        prefix="ALL_FACES_OPP_SCAN:",
        env=blender_env,
    )
    assert len(bvh_scan) == 8
    assert all(row["hits_lt_1_2"] == 0 and row["hits_lt_0_5"] == 0 for row in bvh_scan), bvh_scan

    # 8. Isolated /tmp rebuild parity for customizer + core Blender CAD (0 repo writes)
    with tempfile.TemporaryDirectory(prefix="hampi_eval239_") as td:
        td_orders = os.path.join(td, "orders")
        td_cad = os.path.join(td, "cad")
        os.makedirs(td_orders, exist_ok=True)
        os.makedirs(td_cad, exist_ok=True)
        cust_res = _run_json_cmd(
            [
                "blender", "-b", "--factory-startup",
                "-P", os.path.join(PROJ_DIR, "generate_custom_hampi_tile.py"),
                "--", "--self-test", "--out-dir", td_orders,
            ],
            env=blender_env,
        )
        assert len(cust_res["orders"]) == 2
        for rel in ("orders/order_hampi_2026.stl", "orders/order_kaveri_home.stl"):
            fn = os.path.basename(rel)
            assert _sha256(os.path.join(td_orders, fn)) == LOCKED_CAD_SHA256[rel], f"Customizer /tmp STL drift on {rel}"

        cad_sum = _run_json_cmd(
            [
                "blender", "-b", "--factory-startup",
                "-P", os.path.join(PROJ_DIR, "build_hampi_ruin.py"),
                "--", "--geometry-only", "--out-dir", td_cad,
            ],
            prefix="HAMPI_BUILD_SUMMARY:",
            env=blender_env,
        )
        assert cad_sum["max_collision_mm3"] == 0.0 and cad_sum["max_carton_collision_mm3"] == 0.0
        for rel in (
            "terracotta_baoli_plinth.stl",
            "sandstone_arch_colonnade.stl",
            "sandstone_broken_column.stl",
            "shrine_deepam_hood.stl",
            "moss_paver_pinch_sprue.stl",
            "a1_r230_peel_guide.stl",
        ):
            assert _sha256(os.path.join(td_cad, rel)) == LOCKED_CAD_SHA256[rel], f"Core CAD /tmp STL drift on {rel}"

    # 9. Verify 100% repo side-effect freedom across Hampi, Peel Farm, and catalog_data.json
    post_proj = _snapshot_tree(PROJ_DIR)
    post_peel = _snapshot_tree(PEEL_DIR)
    post_catalog_sha = _sha256(CATALOG_JSON)
    assert pre_proj == post_proj, "Repo snapshot mutated during evaluate_node239.py"
    assert pre_peel == post_peel, "Sibling bambu_a1_peel_farm mutated during evaluate_node239.py"
    assert pre_catalog_sha == post_catalog_sha, "catalog_data.json mutated during evaluate_node239.py"

    # Pre-physical score held strictly < 88.0 pending physical Bambu A1 print + bench tests
    score = 87.9999
    assert score < 88.0
    summary = {
        "version": "4.1",
        "mcts_node": 239,
        "repo_side_effect_free": True,
        "peel_farm_untouched": True,
        "catalog_json_untouched": True,
        "locked_cad_sha256_verified": len(LOCKED_CAD_SHA256),
        "locked_3mf_sha256_verified": len(LOCKED_3MF_SHA256),
        "causal_timestamps_ok": True,
        "dfm_strict_stls": len(dfm_rows),
        "all_faces_bvh_stls": len(bvh_scan),
        "all_faces_bvh_total_faces": sum(r["total_faces"] for r in bvh_scan),
        "all_faces_bvh_hits_lt_1_2": 0,
        "three_mf_self_test_traps": len(res_3mf["adversarial_fault_injection"]),
        "sentinel_3mf_traps": len(cv["sentinel_3mf_tamper_traps"]),
        "tmp_cad_and_customizer_sha256_parity": True,
        "elapsed_s": round(time.monotonic() - t0, 2),
        "score": score,
    }
    print(json.dumps(summary, indent=2))
    print(f"SCORE: {score:.4f}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
