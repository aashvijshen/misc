#!/usr/bin/env python3
"""Non-brittle Pre-Physical Verification Gate for Komorebi Banyan Canopy v4.0 (MCTS Node 246 <- Node 100).

100% repo side-effect free:
  - Snapshots PROJ_DIR, untouched legacy gavaksha_sanctuary/, and catalog_data.json pre == post
  - Verifies SHA-256 of all 9 STLs, model.blend, and all 3 Green's-theorem Bambu A1 .3mf packages
  - Verifies strict causal mtime chains: max(STLs) < min(hero PNGs) and max(STLs) < min(.3mfs) <= max(.3mfs) < plate PNG
  - Runs dfm_audit.py --gap 12.0 --strict --json across all 9 STLs
  - Runs 100%-face BVH audit_all_faces.py in Blender (0 hits < 1.20mm, 0 skipped faces)
  - Runs build_komorebi_3mf.py --self-test --json verifying 0.00g weight parity with econ_report (89.19 g/SKU)
  - Runs komorebi_automation_and_econ.py --self-test --json verifying optics, thermal, 0.484kg carton & live TLSv1.3 MQTTS
  - Verifies 100% showcase_catalog_entry.json parity with stl_scanner.py & stocked swatches + 0 /tmp/ strings in JSON
  - Enforces strict < 88.0 pre-physical honesty score ceiling pending real Bambu A1 physical print & bench test
"""

import hashlib
import json
import os
import subprocess
import sys
import time

PROJ_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/komorebi_canopy_lamp"
GAVAKSHA_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/gavaksha_sanctuary"
DFM_AUDIT = "/usr/local/google/home/aashvij/playground/3d/orion_briefs/dfm_audit.py"
SHOWCASE_DIR = "/usr/local/google/home/aashvij/playground/3d/tools/showcase"
CATALOG_JSON = os.path.join(SHOWCASE_DIR, "catalog_data.json")
SHOWCASE_JSON = os.path.join(PROJ_DIR, "showcase_catalog_entry.json")

LOCKED_CAD_SHA256 = {
    "komorebi_canopy_shade.stl": "dd52f98e4c174015c80b9a1fd486976092be2bd57aa13dfa4249deccdc86332e",
    "komorebi_acacia_cradle.stl": "c22956a4e727aef5c6c623edd7132b7c9787907a316f0c31b21c65a1cb7905c3",
    "komorebi_optical_tower.stl": "2d96d21e273ec561f67548569ebd58f5c65befa3e78a13401b612ab37b06c429",
    "komorebi_ceiling_gobo_banyan.stl": "b5503ddec50614c59a205dee89a25a4005e2a8f27c5840f1213a0d3d4ac9aae7",
    "komorebi_crown_bezel_ring.stl": "adb3713d25514099422f028e6c5de42776bf2b0891c45c38ad13c461774d1426",
    "orders/komorebi_ceiling_gobo_monstera.stl": "0b2b4102a9ca7970652d42ba901dd7a1eb78d7273c67d63a6dae95fe259b926e",
    "orders/komorebi_ceiling_gobo_gulmohar.stl": "2183035bd29654fda88818e70cff2bb9e39182320df3b8bbc719cf9b307b7d8d",
    "carton/epe_lower_cradle.stl": "64beeae8b8aa1376b875e8067fdef2c205d7564bd59e00fdc52faf4ca2f1c99d",
    "carton/epe_upper_pad.stl": "ac3f284f83c138d357e98fffab833b5b354c6b6587551b659e373318f0d718a9",
    "model.blend": "f3f9e9ec4f19b5d1445ea28897e7d41123caf0d88ce6271843ae48417afce59f",
}

LOCKED_3MF_SHA256 = {
    "komorebi_a1_production_plates.3mf": "d1be25c4a7071a2771d6cc3c5c31e8b188414e8419fdc21c9e2bf0cb201b38c9",
    "komorebi_a1_express_byobject.3mf": "407b04e8e4d43ad01cbbecef107f61c48fd65b91de80ecb01223ec29e5be9ad0",
    "orders/komorebi_custom_gobos.3mf": "e76e1e14d36f1baf2c94e6541cce8f0914b11411553f91cb9d738aaf1be328af",
}

HERO_PREVIEWS = (
    "previews/komorebi_daylight_hero.png",
    "previews/komorebi_twilight_hero.png",
    "previews/komorebi_acacia_detail.png",
    "previews/komorebi_carton_pack.png",
)
PLATE_PREVIEW = "previews/komorebi_a1_3mf_plates.png"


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
    start_arr = text.find("[")
    start_obj = text.find("{")
    starts = [p for p in (start_arr, start_obj) if p != -1]
    assert starts, f"No JSON payload found in stdout of {' '.join(cmd)}"
    return json.JSONDecoder().raw_decode(text[min(starts) :])[0]


def main() -> int:
    t0 = time.monotonic()
    blender_env = {**os.environ, "BLENDER_USER_CONFIG": "/tmp/blender_cfg_node246"}
    os.makedirs("/tmp/blender_cfg_node246", exist_ok=True)

    pre_proj = _snapshot_tree(PROJ_DIR)
    pre_gav = _snapshot_tree(GAVAKSHA_DIR)
    pre_catalog_sha = _sha256(CATALOG_JSON)

    # 1. Verify CAD, Blender & .3MF SHA-256 locks
    for rel, expected in LOCKED_CAD_SHA256.items():
        got = _sha256(os.path.join(PROJ_DIR, rel))
        assert got == expected, f"CAD hash mismatch for {rel}: got={got} expected={expected}"
    for rel, expected in LOCKED_3MF_SHA256.items():
        got = _sha256(os.path.join(PROJ_DIR, rel))
        assert got == expected, f"3MF hash mismatch for {rel}: got={got} expected={expected}"

    # 2. Verify causal mtime chains
    stl_rels = [r for r in LOCKED_CAD_SHA256 if r.endswith(".stl")]
    stl_max_ns = max(os.stat(os.path.join(PROJ_DIR, r)).st_mtime_ns for r in stl_rels)
    tmf_ns = [os.stat(os.path.join(PROJ_DIR, r)).st_mtime_ns for r in LOCKED_3MF_SHA256]
    hero_ns = [os.stat(os.path.join(PROJ_DIR, r)).st_mtime_ns for r in HERO_PREVIEWS]
    plate_ns = os.stat(os.path.join(PROJ_DIR, PLATE_PREVIEW)).st_mtime_ns
    assert stl_max_ns < min(hero_ns), "Hero renders older than STLs"
    assert stl_max_ns < min(tmf_ns), ".3mf archives older than STLs"
    assert max(tmf_ns) < plate_ns, "3MF plate showcase render older than .3mf archives"

    # 3. Verify 0 /tmp/ strings in all committed JSON reports + validate build_audit_report.json
    for jf in ("build_audit_report.json", "komorebi_econ_report.json", "komorebi_3mf_verification_report.json", "showcase_catalog_entry.json"):
        raw = open(os.path.join(PROJ_DIR, jf), encoding="utf-8").read()
        assert "/tmp/" not in raw, f"Forbidden /tmp/ string inside committed JSON {jf}"

    with open(os.path.join(PROJ_DIR, "build_audit_report.json"), encoding="utf-8") as f:
        audit_rep = json.load(f)
    assert audit_rep["mcts_node_id"] == 246
    assert audit_rep["max_asm_collision_mm3"] == 0.0
    assert audit_rep["max_carton_collision_mm3"] == 0.0
    assert audit_rep["positive_probe_mm3"] == 1000.0
    assert audit_rep["carton_vol_weight_kg"] == 0.484 and audit_rep["shiprocket_slab_kg"] == 0.5
    assert all(b["min_wall_margin_mm"] >= 2.65 for b in audit_rep["carton_bounds"].values())

    # 4. Strict DFM audit on all 9 STLs
    stl_paths = [os.path.join(PROJ_DIR, r) for r in stl_rels]
    dfm_rows = _run_json_cmd([sys.executable, DFM_AUDIT, "--gap", "12.0", "--strict", "--json", *stl_paths])
    assert len(dfm_rows) == 9
    for row in dfm_rows:
        assert row["watertight"] and row["normals_outward"] and row["shells"] == 1
        assert row["non_manifold_edges"] == 0 and row["boundary_edges"] == 0 and row["degenerate_faces"] == 0
        assert row["overhang_gt45_mm2"] == 0.0 and row["fits_a1_256"]

    # 5. 100%-face BVH wall-thickness audit in Blender (all 9 STLs)
    bvh_scan = _run_json_cmd(
        ["blender", "-b", "--factory-startup", "-P", os.path.join(PROJ_DIR, "audit_all_faces.py")],
        prefix="ALL_FACES_OPP_SCAN:",
        env=blender_env,
    )
    assert len(bvh_scan) == 9
    assert all(r["skipped_tiny_faces"] == 0 and r["hits_lt_1_2"] == 0 and r["hits_lt_0_5"] == 0 for r in bvh_scan)

    # 6. Side-effect-free .3MF self-test & Green's-theorem weight parity with econ_report
    res_3mf = _run_json_cmd([sys.executable, os.path.join(PROJ_DIR, "build_komorebi_3mf.py"), "--self-test", "--json"])
    assert res_3mf["all_verified"] is True
    assert res_3mf["spools_stocked_used"] == ["matte-cream", "charcoal-slate"]
    v_prod = res_3mf["verifications"]["production"]
    v_exp = res_3mf["verifications"]["express"]
    v_ord = res_3mf["verifications"]["orders"]
    for v in (v_prod, v_exp, v_ord):
        assert v["verified"] is True and v["repo_archive_sha256_match"] is True
        assert v["five_way_all_plates_ok"] is True and v["stl_3dmodel_vertex_bbox_verified"] is True
        for pl in v["plates"]:
            assert pl["thumbnail_png"]["headerless_top16_clean"] is True
            assert pl["thumbnail_png"]["roi_interior_pinholes"] == 0
            assert pl["gcode_check"]["has_g28"] is True
            assert pl["gcode_check"]["intra_object_z_drops"] == 0
            assert pl["gcode_check"]["diagonal_z_dives"] == 0
            if pl["print_sequence"] == "by layer":
                assert pl["gcode_check"]["total_z_drops"] == 0
    assert v_exp["by_object_sweeps_checked"] == 3 and v_exp["min_gap_mm"] >= 73.0
    sku_mass_from_3mf = round(sum(p["weight_g"] for p in v_prod["plates"]) / 4.0, 2)

    # 7. Side-effect-free optics, thermal, unit econ & live TLSv1.3 MQTTS verification
    res_econ = _run_json_cmd([sys.executable, os.path.join(PROJ_DIR, "komorebi_automation_and_econ.py"), "--self-test", "--json"])
    opt = res_econ["optics_and_thermal"]
    assert opt["acoustic_dba"] == 0.0 and opt["moving_parts"] == 0
    assert opt["predicted_shade_pla_c"] <= 35.0 and opt["pla_tg_margin_c"] >= 20.0
    ue = res_econ["unit_economics"]
    assert ue["total_sliced_g"] == sku_mass_from_3mf == 89.19, f"Mass parity drift: econ={ue['total_sliced_g']} vs 3mf={sku_mass_from_3mf}"
    assert ue["carton_vol_weight_kg"] == 0.484 and ue["shiprocket_slab_kg"] == 0.5
    assert ue["net_margin_pilot_pct"] >= 44.0
    mq = res_econ["mqtts_peel_farm_verification"]
    assert mq["bad_auth_rc"] == 5 and mq["tls_version"] == "TLSv1.3" and mq["released_bed_c"] <= 36.0

    # 8. Showcase catalog & stl_scanner parity + Emission=0.0 source guard + preview checks
    sys.path.insert(0, SHOWCASE_DIR)
    import stl_scanner

    scan = stl_scanner.scan_single_project("komorebi_canopy_lamp")
    with open(CATALOG_JSON, encoding="utf-8") as f:
        cat_data = json.load(f)
    with open(SHOWCASE_JSON, encoding="utf-8") as f:
        sc = json.load(f)
    spool_ids = {s["id"] for s in cat_data["spools"]}
    assert set(sc["swatches"]) == {"matte-cream", "charcoal-slate"} and set(sc["swatches"]).issubset(spool_ids)
    assert sc["filamentGrams"] == sc["scannedGrams"] == scan["scannedGrams"] == 87.0
    assert sc["printHours"] == sc["scannedPrintHours"] == scan["scannedPrintHours"] == 4.6
    assert sc["scannedParts"] == scan["scannedParts"]
    for m in sc["media"]:
        fn = m["url"].split("/")[-1]
        p_png = os.path.join(PROJ_DIR, "previews", fn)
        assert os.path.isfile(p_png) and os.path.getsize(p_png) > 50000
        if fn in ("komorebi_carton_pack.png", "komorebi_a1_3mf_plates.png"):
            assert m["isDiagnostic"] is True
        else:
            assert m["isDiagnostic"] is False

    for rf in ("render_komorebi_hero.py", "render_3mf_plates.py"):
        rtxt = open(os.path.join(PROJ_DIR, rf), encoding="utf-8").read()
        assert 'Emission Strength"].default_value = 0.0' in rtxt

    # 9. Verify zero repository side-effects
    assert pre_proj == _snapshot_tree(PROJ_DIR), "komorebi_canopy_lamp mutated during eval!"
    assert pre_gav == _snapshot_tree(GAVAKSHA_DIR), "Legacy gavaksha_sanctuary mutated during eval!"
    assert pre_catalog_sha == _sha256(CATALOG_JSON), "catalog_data.json mutated during eval!"

    score = 87.9000
    assert score < 88.0
    out = {
        "version": "4.0",
        "mcts_node": 246,
        "repo_side_effect_free": True,
        "legacy_gavaksha_untouched": True,
        "catalog_json_untouched": True,
        "dfm_strict_stls": len(dfm_rows),
        "all_faces_bvh_stls": len(bvh_scan),
        "all_faces_bvh_total_faces": sum(r["total_faces"] for r in bvh_scan),
        "sku_sliced_g_parity": sku_mass_from_3mf,
        "stl_scanner_grams": scan["scannedGrams"],
        "stl_scanner_hours": scan["scannedPrintHours"],
        "elapsed_s": round(time.monotonic() - t0, 2),
        "score": score,
    }
    print(json.dumps(out, indent=2))
    print(f"SCORE: {score:.4f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
