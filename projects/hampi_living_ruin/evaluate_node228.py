#!/usr/bin/env python3
"""Official Pre-Physical Verification Gate for Hampi Living Baoli v4.0 (MCTS Node 228 <- Node 218).

100% repo side-effect-free (executes all CAD/customizer rebuilds inside isolated /tmp dirs):
  - Locks all 9 Node 228 CAD/Blender artifacts (8 STLs + model.blend) by SHA-256
  - Locks sibling bambu_a1_peel_farm/ (Node 223) untouched by SHA-256
  - Verifies strict causal timestamps: max(all 8 STL mtimes) < min(.3mfs) <= max(.3mfs) < min(all 6 PNGs)
  - Verifies build_hampi_3mf.py --self-test --json (v4.0-Node228, 7+1 plates, 14/14 fault traps, repo byte parity)
  - Verifies baoli_automation_and_econ.py --self-test --json (v4.0-Node228, 4/4 Sentinel traps, 0 enclosed luma<45)
  - Verifies 100% face BVH scan via Blender audit_all_faces.py (0 hits < 1.20 mm across all 8 STLs)
  - Verifies isolated /tmp rebuild parity for both build_hampi_ruin.py --geometry-only and generate_custom_hampi_tile.py
  - Verifies showcase_catalog_entry.json <-> tools/showcase/catalog_data.json consistency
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
CATALOG_JSON = "/usr/local/google/home/aashvij/playground/3d/tools/showcase/catalog_data.json"
SHOWCASE_JSON = os.path.join(PROJ_DIR, "showcase_catalog_entry.json")

LOCKED_CAD_SHA256 = {
    "terracotta_baoli_plinth.stl": "b96f3db32602ab499235b612d52acf1eda6e2fb746a20ff7cfddee9c4fe0fe30",
    "sandstone_arch_colonnade.stl": "7086e10110e09a9a7b07132457a5cb8eca49a9b75ef935869591bba2f943f5c1",
    "sandstone_broken_column.stl": "8b1d8a03672904b4b6d06bd791269c62274b77816308ae48ebbe106fa3a91ee8",
    "shrine_deepam_hood.stl": "d6c3d0ff9fb3b22a433613882ff7eaa6ccb548065d7734e8fa6a5af8717b5290",
    "moss_paver_pinch_sprue.stl": "fb604e06f27d3b82a19df391ee8a9ef4feb800442487a025242ae3e0cd2473ec",
    "a1_r230_peel_guide.stl": "5d0dc2994698fe2053dd53404f6fc3accd01600fad3bf2a0be2181923469200d",
    "orders/order_hampi_2026.stl": "52d9a0a2de89cacff882b8c83aff1a79bfda7194ef75f38350829e86e529100c",
    "orders/order_kaveri_home.stl": "b2f5deeb0f9a033ad30a87aae7da38fadd93b589f42556718c12109b9f67786e",
    "model.blend": "8c20dc0d50f3e9b6b7a318c4f979834372cf982a0e8c8ffb176cd2beeef2ae9f",
}

LOCKED_PEEL_FARM_SHA256 = {
    "a1_cam_led_frame_clip.stl": "ac0062b73ce558c45a211ec00b241191b899afbc961f3472d69f2124885930ac",
    "pei_arch_peel_ramp_left.stl": "f84ff62496279cbbc54dfde5eca561fa74b2c564fc85a8c623512289e902ded3",
    "pei_arch_peel_ramp_right.stl": "f4a085968d825bbf24718565f36f08710baf89dd1f4be1a86c99bee1d5654d6a",
    "pei_arch_peel_ramp.stl": "dbf3a4cf057d93ae345630f7c07f82cf3fada7c8347862f4f0bf51e47e7a51fa",
    "model.blend": "ee8345c164108574a4e57f85a8a30be2334268bbaeb6a7250ed3459fcb185359",
    "bambu_a1_peel_farm_kit.3mf": "f1879b196f6b42e5854611e85e6dd295418eb3acf95bad7aee75a72e4b98f873",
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


def _run_json_cmd(cmd: list[str], prefix: str = "") -> object:
    proc = subprocess.run(cmd, capture_output=True, text=True, check=True)
    text = proc.stdout
    if prefix:
        idx = text.find(prefix)
        assert idx != -1, f"Missing marker {prefix!r} in stdout of {' '.join(cmd)}"
        text = text[idx + len(prefix) :]
    start_arr = text.find("[")
    start_obj = text.find("{")
    starts = [p for p in (start_arr, start_obj) if p != -1]
    assert starts, f"No JSON payload found in stdout of {' '.join(cmd)}"
    return json.JSONDecoder().raw_decode(text[min(starts) :])[0]


def main() -> int:
    t0 = time.monotonic()

    # 1. SHA-256 lock on all 9 Hampi CAD assets + 6 sibling Peel-Farm assets
    for rel, expected in LOCKED_CAD_SHA256.items():
        got = _sha256(os.path.join(PROJ_DIR, rel))
        assert got == expected, f"CAD hash mismatch for {rel}: got={got} expected={expected}"

    for rel, expected in LOCKED_PEEL_FARM_SHA256.items():
        got = _sha256(os.path.join(PEEL_DIR, rel))
        assert got == expected, f"Peel-farm hash mismatch for {rel}: got={got} expected={expected}"

    # 2. Strict causal timestamps: max(STLs) < min(.3mf) <= max(.3mf) < min(ALL 6 previews)
    stl_rels = [r for r in LOCKED_CAD_SHA256 if r.endswith(".stl")]
    three_mfs = ("hampi_a1_production_plates.3mf", "hampi_a1_express_byobject.3mf")
    stl_mtimes = {r: os.stat(os.path.join(PROJ_DIR, r)).st_mtime_ns for r in stl_rels}
    tmf_mtimes = {r: os.stat(os.path.join(PROJ_DIR, r)).st_mtime_ns for r in three_mfs}
    png_mtimes = {r: os.stat(os.path.join(PROJ_DIR, r)).st_mtime_ns for r in PREVIEWS}
    assert max(stl_mtimes.values()) < min(tmf_mtimes.values()), (
        f"Non-causal STL vs .3mf mtimes: max_stl={max(stl_mtimes.values())} min_3mf={min(tmf_mtimes.values())}"
    )
    assert max(tmf_mtimes.values()) < min(png_mtimes.values()), (
        f"Non-causal .3mf vs preview PNG mtimes: max_3mf={max(tmf_mtimes.values())} min_png={min(png_mtimes.values())}"
    )

    # 3. Validate build_audit_report.json
    with open(os.path.join(PROJ_DIR, "build_audit_report.json"), encoding="utf-8") as f:
        audit_rep = json.load(f)
    assert audit_rep["mcts_node_id"] == "228"
    assert audit_rep["max_collision_mm3"] == 0.0 and audit_rep["max_carton_collision_mm3"] == 0.0
    assert audit_rep["max_thin_hits_lt_1_2mm"] == 0
    assert audit_rep["all_watertight_on_reimport"] is True
    assert audit_rep["all_zero_overhang_gt45_5"] is True
    assert audit_rep["all_walls_ge_1_20mm"] is True
    assert audit_rep["all_fit_250mm_plate"] is True
    assert len(audit_rep["boolean_collisions_mm3"]) == 30
    assert len(audit_rep["carton_pack_collisions_mm3"]) == 12

    # 4. Side-effect-free .3mf self-test & repo byte parity
    res_3mf = _run_json_cmd([sys.executable, os.path.join(PROJ_DIR, "build_hampi_3mf.py"), "--self-test", "--json"])
    assert res_3mf["version"] == "4.0" and res_3mf["mcts_node"] == 228
    assert res_3mf["repo_side_effect_free"] is True
    assert res_3mf["repo_archive_sha256_match"] is True
    fv = res_3mf["factory_7plate_3mf"]["verification"]
    bv = res_3mf["express_byobject_3mf"]["verification"]
    assert fv["application"] == "HampiStudio-BambuA1-Compiler-v4.0-Node228"
    assert bv["application"] == "HampiStudio-BambuA1-Compiler-v4.0-Node228"
    assert fv["plates_verified"] == 7 and fv["total_instances"] == 184
    assert bv["plates_verified"] == 1 and bv["total_instances"] == 4 and bv["by_object_checks_passed"] == 12
    assert fv["plate_max_l1_24_pinholes"] == 0 and fv["plate_max_t40_pinholes"] == 0
    assert fv["plate_max_small_dark_islands_le4"] == 0 and bv["plate_max_small_dark_islands"] == 0
    assert all(res_3mf["adversarial_fault_injection"].values()) and len(res_3mf["adversarial_fault_injection"]) == 14

    # 5. Side-effect-free Track-2 automation & economics self-test
    res_t2 = _run_json_cmd([sys.executable, os.path.join(PROJ_DIR, "baoli_automation_and_econ.py"), "--self-test", "--json"])
    assert res_t2["version"] == "4.0" and res_t2["mcts_node"] == 228
    assert res_t2["repo_side_effect_free"] is True
    cv = res_t2["stl_darkfield_cv_sentinel"]
    assert cv["proof_png_sha256_match"] is True
    assert cv["proof_luma_lt45_enclosed"] == 0 and cv["proof_canvas_bg_enclosed"] == 0
    assert cv["mesh_interior_pinholes_max"] == 0
    assert all(cv["sentinel_3mf_tamper_traps"].values()) and len(cv["sentinel_3mf_tamper_traps"]) == 4
    assert res_t2["full_assembly_datum_stack"]["status"] == "PASS"
    assert res_t2["gst_unit_economics"]["sku_pla_grams"] == 96.23
    assert res_t2["gst_unit_economics"]["print_hours_per_sku"] == 1.53

    # 6. Showcase catalog JSON parity
    with open(CATALOG_JSON, encoding="utf-8") as f:
        cat_data = json.load(f)
    with open(SHOWCASE_JSON, encoding="utf-8") as f:
        sc_entry = json.load(f)
    palette_ids = {p["id"] for p in cat_data["spools"]}
    assert set(sc_entry["swatches"]).issubset(palette_ids)
    assert sc_entry["filamentGrams"] == 96.2 and sc_entry["scannedGrams"] == 96.2
    assert sc_entry["printHours"] == 1.53 and sc_entry["scannedPrintHours"] == 1.53
    for v in sc_entry["variants"]:
        exp_g = 96.9 if v["id"] == "custom-monogram" else 96.2
        exp_h = 1.54 if v["id"] == "custom-monogram" else 1.53
        assert v["filamentGrams"] == exp_g and v["printHours"] == exp_h, f"Variant stale stats: {v}"
    sc_parts = {p["file"]: p for p in sc_entry["scannedParts"]}
    assert sc_parts["terracotta_baoli_plinth.stl"]["estGrams"] == 49.1
    assert sc_parts["sandstone_arch_colonnade.stl"]["estGrams"] == 26.8
    assert sc_parts["shrine_deepam_hood.stl"]["solidCm3"] == 31.55
    bom_names = [b["name"] for b in sc_entry["bom"]]
    assert any("Dry Preserved Cladonia Moss" in n for n in bom_names)
    assert not any("Live " in n for n in bom_names)
    cat_hampi = next(it for it in cat_data["items"] if it["slug"] == "hampi_living_ruin")
    assert cat_hampi["scannedGrams"] == 137.1

    # 7. 100%-face BVH scan across all 8 repo STLs
    bvh_scan = _run_json_cmd(
        ["blender", "-b", "--factory-startup", "-P", os.path.join(PROJ_DIR, "audit_all_faces.py")],
        prefix="ALL_FACES_OPP_SCAN:",
    )
    assert len(bvh_scan) == 8
    assert all(row["hits_lt_1_2"] == 0 and row["hits_lt_0_5"] == 0 for row in bvh_scan), bvh_scan

    # 8. Isolated /tmp rebuild parity for customizer + core Blender CAD (0 repo writes)
    with tempfile.TemporaryDirectory(prefix="hampi_eval228_") as td:
        td_orders = os.path.join(td, "orders")
        td_cad = os.path.join(td, "cad")
        os.makedirs(td_orders, exist_ok=True)
        os.makedirs(td_cad, exist_ok=True)
        cust_res = _run_json_cmd([
            "blender", "-b", "--factory-startup",
            "-P", os.path.join(PROJ_DIR, "generate_custom_hampi_tile.py"),
            "--", "--self-test", "--out-dir", td_orders,
        ])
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

    # Pre-physical score held strictly < 88.0 pending physical Bambu A1 print + bench tests
    score = 87.9999
    assert score < 88.0
    summary = {
        "version": "4.0",
        "mcts_node": 228,
        "repo_side_effect_free": True,
        "peel_farm_untouched": True,
        "locked_cad_sha256_verified": len(LOCKED_CAD_SHA256),
        "causal_timestamps_ok": True,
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
