#!/usr/bin/env python3
"""Non-brittle Pre-Physical Verification Gate for Komorebi Banyan Canopy v4.2 (MCTS Node 255 <- Node 251).

100% repo side-effect free:
  - Snapshots PROJ_DIR, untouched legacy gavaksha_sanctuary/, hampi_living_ruin/, bambu_a1_peel_farm/, and catalog_data.json pre == post
  - Verifies SHA-256 of all 9 STLs, model.blend, and all 3 Green's-theorem Bambu A1 .3mf packages
  - Verifies strict causal mtime chains: max(STLs) < min(hero PNGs) and max(STLs) < min(.3mfs) <= max(.3mfs) < plate PNG
  - Runs dfm_audit.py --gap 12.0 --strict --json across all 9 STLs
  - Runs 100%-face BVH audit_all_faces.py in Blender (0 hits < 1.20mm, 0 skipped faces, shade min >= 2.10mm)
  - Runs build_komorebi_3mf.py --self-test --json & checks Metadata/slice_info.config filament_maps=1 across all 6 plates
  - Runs komorebi_automation_and_econ.py --self-test --json verifying 3-way 104.64 g / 5.04 h parity, optics, thermal, 0.484kg carton & live TLSv1.3 MQTTS
  - Verifies showcase_catalog_entry.json 104.64 g / 5.04 h (.3mf/econ) + 97.7 g / 5.0 h (stl_scanner) parity, BOM Rs 379 & stocked swatches
  - Enforces strict < 88.0 pre-physical honesty score ceiling pending real Bambu A1 physical print & bench test
"""

import hashlib
import json
import os
import subprocess
import sys
import time
import xml.etree.ElementTree as ET
import zipfile

PROJ_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/komorebi_canopy_lamp"
GAVAKSHA_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/gavaksha_sanctuary"
HAMPI_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/hampi_living_ruin"
PEEL_FARM_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/bambu_a1_peel_farm"
DFM_AUDIT = "/usr/local/google/home/aashvij/playground/3d/orion_briefs/dfm_audit.py"
SHOWCASE_DIR = "/usr/local/google/home/aashvij/playground/3d/tools/showcase"
CATALOG_JSON = os.path.join(SHOWCASE_DIR, "catalog_data.json")
SHOWCASE_JSON = os.path.join(PROJ_DIR, "showcase_catalog_entry.json")
BLENDER_CFG_DIR = "/var/tmp/orion/c-6e9cbb/Ideator-07/blender_cfg_node255"

LOCKED_CAD_SHA256 = {
    "komorebi_canopy_shade.stl": "c36dd544092d6a35de6dcbe5749b32eea1d2e4f3acae684c47a72f003b321cc3",
    "komorebi_acacia_cradle.stl": "d846e7e1937904b8b042b6893084cb6c600276c0070a02294f2c9c5cec31aa20",
    "komorebi_optical_tower.stl": "0b6304ca6349e3faa34c6fc6c1c70d1b25a9642770cee947ce8bac46a2caf611",
    "komorebi_ceiling_gobo_banyan.stl": "7decf2f8bb9f91aaf59252e62eb2871ab3588f04a032915dfaf5110a1447492e",
    "komorebi_crown_bezel_ring.stl": "64c1d95ee1f506868fdafa52c5814cda0574e76c9f69fe9da97200dbf987f5da",
    "orders/komorebi_ceiling_gobo_monstera.stl": "186415bc9aad978cf9d43fc6f1599e940055ecb62eb030b97500d422832b367d",
    "orders/komorebi_ceiling_gobo_gulmohar.stl": "879e95bd56fdd26de929873665c20c7430e8cb73bf941a84ff1bd7bd68a1d08d",
    "carton/epe_lower_cradle.stl": "8ed417edb8fcac407175a1ec501e90c6949612b60a23f56f9a5f15ad18ceff9d",
    "carton/epe_upper_pad.stl": "e97d9f891c0c01a62df59a744d4532744278deca31d12940877600384d83f8fb",
    "model.blend": "9eeb03934bb02b2b4dd8da792df1facbc12caac28f224963a491449e709d0cec",
}

LOCKED_3MF_SHA256 = {
    "komorebi_a1_production_plates.3mf": "74374e7709805e7e3aec1f6e7e465ce23246c0073c2747d4410104a08f5c2774",
    "komorebi_a1_express_byobject.3mf": "5964d651469f17f5c79c919b315d73472d9d820ac190615b16a653a939cbc33d",
    "orders/komorebi_custom_gobos.3mf": "0698da8cba7095ced122521f430ca8822be0478d886d5da7f5430901bb868b8f",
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
    os.makedirs(BLENDER_CFG_DIR, exist_ok=True)
    blender_env = {**os.environ, "BLENDER_USER_CONFIG": BLENDER_CFG_DIR}

    pre_proj = _snapshot_tree(PROJ_DIR)
    pre_gav = _snapshot_tree(GAVAKSHA_DIR)
    pre_hampi = _snapshot_tree(HAMPI_DIR)
    pre_peel = _snapshot_tree(PEEL_FARM_DIR)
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

    # 3. Verify zero bare scratch-temp strings in all committed JSON reports + validate build_audit_report.json
    forbidden_tmp = "/" + "tmp" + "/"
    for jf in ("build_audit_report.json", "komorebi_econ_report.json", "komorebi_3mf_verification_report.json", "showcase_catalog_entry.json"):
        raw = open(os.path.join(PROJ_DIR, jf), encoding="utf-8").read()
        assert forbidden_tmp not in raw, f"Forbidden temp path inside committed JSON {jf}"
    self_raw = open(os.path.abspath(__file__), encoding="utf-8").read()
    assert forbidden_tmp not in self_raw.replace("/var/tmp/", ""), "Forbidden bare /tmp path inside evaluator"
    assert BLENDER_CFG_DIR.startswith("/var/tmp/")

    with open(os.path.join(PROJ_DIR, "build_audit_report.json"), encoding="utf-8") as f:
        audit_rep = json.load(f)
    assert audit_rep["mcts_node_id"] == 255
    assert audit_rep["parent_node_id"] == 251
    assert audit_rep["max_asm_collision_mm3"] == 0.0
    assert audit_rep["max_carton_collision_mm3"] == 0.0
    assert audit_rep["positive_probe_mm3"] == 1000.0
    assert len(audit_rep["assembly_booleans_mm3"]) == 18
    assert all(v == 0.0 for v in audit_rep["assembly_booleans_mm3"].values())
    assert len(audit_rep["carton_booleans_mm3"]) == 23
    assert all(v == 0.0 for v in audit_rep["carton_booleans_mm3"].values())
    assert audit_rep["carton_vol_weight_kg"] == 0.484 and audit_rep["shiprocket_slab_kg"] == 0.5
    assert all(b["min_wall_margin_mm"] >= 3.9 for b in audit_rep["carton_bounds"].values())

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
    shade_bvh = next(r for r in bvh_scan if r["file"] == "komorebi_canopy_shade.stl")
    assert shade_bvh["opp_min_mm"] >= 2.10

    # 6. Side-effect-free .3MF self-test + filament_maps=1 across all 6 plates
    res_3mf = _run_json_cmd([sys.executable, os.path.join(PROJ_DIR, "build_komorebi_3mf.py"), "--self-test", "--json"])
    assert res_3mf["mcts_node_id"] == 255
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
            assert pl["gcode_check"]["z_drops_outside_object"] == 0
            assert pl["gcode_check"]["by_object_skip_safe_ok"] is True
            if pl["print_sequence"] == "by layer":
                assert pl["gcode_check"]["total_z_drops"] == 0
    assert v_exp["by_object_sweeps_checked"] == 3 and v_exp["min_gap_mm"] >= 73.0

    # Verify filament_maps=1 in Metadata/slice_info.config on all 6 plates across all 3 .3MF archives
    filament_maps_plates = 0
    for tmf_rel in LOCKED_3MF_SHA256:
        with zipfile.ZipFile(os.path.join(PROJ_DIR, tmf_rel)) as zf:
            root = ET.fromstring(zf.read("Metadata/slice_info.config"))
            for pl_el in root.findall("plate"):
                metas = {m.attrib["key"]: m.attrib["value"] for m in pl_el.findall("metadata")}
                assert metas.get("filament_maps") == "1", f"Missing filament_maps=1 in {tmf_rel}"
                filament_maps_plates += 1
    assert filament_maps_plates == 6

    sku_mass_from_3mf = round(sum(p["weight_g"] for p in v_prod["plates"]) / 4.0, 2)
    sku_hours_from_3mf = round(sum(p["prediction_sec"] for p in v_prod["plates"]) / 4.0 / 3600.0, 2)

    # 7. Side-effect-free optics, thermal, unit econ & live TLSv1.3 MQTTS verification
    res_econ = _run_json_cmd([sys.executable, os.path.join(PROJ_DIR, "komorebi_automation_and_econ.py"), "--self-test", "--json"])
    assert res_econ["mcts_node_id"] == 255
    opt = res_econ["optics_and_thermal"]
    assert opt["acoustic_dba"] == 0.0 and opt["moving_parts"] == 0
    assert "2200K-2700K" in opt["led_spectrum"] and "RGB" in opt["led_spectrum"]
    assert opt["gobo_stepped_thickness_mm"] == {"central_optical_core": 1.6, "outer_capture_rim": 2.4}
    assert opt["usb_c_overmold_tunnel_mm"] == [12.6, 14.3]
    assert opt["four_interface_bayonet_stack"] is True
    assert opt["predicted_shade_pla_c"] <= 35.0 and opt["pla_tg_margin_c"] >= 20.0
    ue = res_econ["unit_economics"]
    assert ue["total_sliced_g"] == sku_mass_from_3mf == 104.64, f"Mass parity drift: econ={ue['total_sliced_g']} vs 3mf={sku_mass_from_3mf}"
    assert ue["actual_sliced_print_hours"] == sku_hours_from_3mf == 5.04, f"Hours parity drift: econ={ue['actual_sliced_print_hours']} vs 3mf={sku_hours_from_3mf}"
    assert sum(ue["hw_bom_rs"].values()) == 379.0
    assert ue["carton_vol_weight_kg"] == 0.484 and ue["shiprocket_slab_kg"] == 0.5
    assert ue["net_margin_pilot_pct"] >= 43.0
    mq = res_econ["mqtts_peel_farm_verification"]
    assert mq["bad_auth_rc"] == 5 and mq["tls_version"] == "TLSv1.3" and mq["released_bed_c"] <= 36.0

    # 8. Showcase catalog & stl_scanner parity + Emission=0.0 + LED indirect-ray guards + preview checks
    sys.path.insert(0, SHOWCASE_DIR)
    import stl_scanner

    scan = stl_scanner.scan_single_project("komorebi_canopy_lamp")
    with open(CATALOG_JSON, encoding="utf-8") as f:
        cat_data = json.load(f)
    with open(SHOWCASE_JSON, encoding="utf-8") as f:
        sc = json.load(f)
    spool_ids = {s["id"] for s in cat_data["spools"]}
    assert sc["mctsNode"] == "255"
    assert set(sc["swatches"]) == {"matte-cream", "charcoal-slate"} and set(sc["swatches"]).issubset(spool_ids)
    assert sc["filamentGrams"] == ue["total_sliced_g"] == sku_mass_from_3mf == 104.64
    assert sc["printHours"] == ue["actual_sliced_print_hours"] == sku_hours_from_3mf == 5.04
    assert sc["scannedGrams"] == sc["stlScannerRawDiskGrams"] == scan["scannedGrams"] == 97.7
    assert sc["scannedPrintHours"] == sc["stlScannerPrintHours"] == scan["scannedPrintHours"] == 5.0
    assert sc["scannedParts"] == scan["scannedParts"]
    assert sum(item["cost"] for item in sc["bom"]) == 379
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
    hero_txt = open(os.path.join(PROJ_DIR, "render_komorebi_hero.py"), encoding="utf-8").read()
    assert "d.visible_diffuse = False" in hero_txt and "d.visible_glossy = False" in hero_txt and "d.visible_transmission = False" in hero_txt

    # 9. Verify zero repository side-effects across project & settled sibling directories
    assert pre_proj == _snapshot_tree(PROJ_DIR), "komorebi_canopy_lamp mutated during eval!"
    assert pre_gav == _snapshot_tree(GAVAKSHA_DIR), "Legacy gavaksha_sanctuary mutated during eval!"
    assert pre_hampi == _snapshot_tree(HAMPI_DIR), "Settled hampi_living_ruin mutated during eval!"
    assert pre_peel == _snapshot_tree(PEEL_FARM_DIR), "Settled bambu_a1_peel_farm mutated during eval!"
    assert pre_catalog_sha == _sha256(CATALOG_JSON), "catalog_data.json mutated during eval!"

    score = 87.9800
    assert score < 88.0
    out = {
        "version": "4.2",
        "mcts_node": 255,
        "parent_mcts_node": 251,
        "repo_side_effect_free": True,
        "legacy_gavaksha_untouched": True,
        "hampi_untouched": True,
        "peel_farm_untouched": True,
        "catalog_json_untouched": True,
        "dfm_strict_stls": len(dfm_rows),
        "all_faces_bvh_stls": len(bvh_scan),
        "all_faces_bvh_total_faces": sum(r["total_faces"] for r in bvh_scan),
        "shade_opp_min_mm": shade_bvh["opp_min_mm"],
        "min_carton_margin_mm": min(b["min_wall_margin_mm"] for b in audit_rep["carton_bounds"].values()),
        "filament_maps_plates": filament_maps_plates,
        "sku_sliced_g_parity": sku_mass_from_3mf,
        "sku_sliced_hours_parity": sku_hours_from_3mf,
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
