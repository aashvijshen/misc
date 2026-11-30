#!/usr/bin/env python3
"""Read-only Full Suite Verification Gate for Matsya Koi Wave Lamp (MCTS Node 263)."""

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import zipfile

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_3D_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", ".."))
SCANNER_PATH = os.path.join(ROOT_3D_DIR, "tools", "showcase", "stl_scanner.py")
DFM_AUDIT_PATH = os.path.join(ROOT_3D_DIR, "orion_briefs", "dfm_audit.py")
SENTINEL_PATH = os.path.join(ROOT_3D_DIR, "projects", "a1_solo_farm_stack", "a1_lan_vision_sentinel.py")


def _load_mod(name: str, path: str):
    spec = importlib.util.spec_from_file_location(name, path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def verify_all() -> dict:
    rep_path = os.path.join(PROJECT_DIR, "verification_report.json")
    rep_3mf_path = os.path.join(PROJECT_DIR, "matsya_3mf_verification_report.json")
    sc_path = os.path.join(PROJECT_DIR, "showcase_catalog_entry.json")

    for jp in (rep_path, rep_3mf_path, sc_path):
        assert os.path.exists(jp), f"Missing required report/manifest: {jp}"
        with open(jp, "r", encoding="utf-8") as fp:
            raw = fp.read()
        assert "/tmp/" not in raw, f"Forbidden /tmp/ string detected in {jp}!"

    with open(rep_path, "r", encoding="utf-8") as fp:
        cad_rep = json.load(fp)
    with open(rep_3mf_path, "r", encoding="utf-8") as fp:
        m3mf_rep = json.load(fp)
    with open(sc_path, "r", encoding="utf-8") as fp:
        sc = json.load(fp)

    # 1. CAD & 4-Epsilon 100%-Face BVH Invariants across all 13 STLs
    dfm_entries = cad_rep["dfm_100pct_bvh"]
    assert len(dfm_entries) == 13, f"Expected 13 audited STLs, got {len(dfm_entries)}"
    assert cad_rep.get("mcts_node_id") == "263", f"Unexpected CAD node id: {cad_rep.get('mcts_node_id')}"
    stl_paths = []
    for d in dfm_entries:
        assert d["nm"] == 0 and d["bd"] == 0 and d["deg"] == 0, f"Mesh defect on {d['file']}: {d}"
        assert d["oh45_raw_mm2"] == 0.0, f"OH45 nonzero on {d['file']}: {d['oh45_raw_mm2']}"
        assert d["thin_lt_1_25_mm"] == 0, f"Thin faces <1.25mm on {d['file']}: {d['thin_lt_1_25_mm']}"
        assert d["bvh_4eps_thin_opp_graz_lt_1_20"] == 0, f"4-eps BVH thin/graz <1.20mm on {d['file']}: {d}"
        assert d["bvh_4eps_misses"] == 0, f"4-eps BVH misses on {d['file']}: {d['bvh_4eps_misses']}"
        stl_paths.append(os.path.join(PROJECT_DIR, d["file"]))

    # 1b. Live read-only orion_briefs/dfm_audit.py --gap 5.0 --strict across all 13 STLs
    dfm_proc = subprocess.run(
        [sys.executable, DFM_AUDIT_PATH, "--gap", "5.0", "--strict", "--json", *stl_paths],
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        check=True,
    )
    live_dfm = json.loads(dfm_proc.stdout)
    assert len(live_dfm) == 13
    for lr in live_dfm:
        assert lr["watertight"] and lr["fits_a1_256"] and lr["shells"] == 1, lr
        assert abs(lr["z_min_mm"]) < 0.02 and lr["overhang_gt45_mm2"] == 0.0, lr

    # 2. Assembly (19 pairs) & Carton Pack (with EPE dividers, >= 190 pairs) Exact Boolean Invariants
    assert cad_rep["max_assembly_interference_mm3"] == 0.0, cad_rep["assembly_checks"]
    assert cad_rep["carton_pack"]["pack_boolean_pairs"] >= 190
    assert cad_rep["carton_pack"]["max_pack_interference_mm3"] == 0.0
    assert cad_rep["carton_pack"]["shiprocket_ceil_cm_kg"] <= 0.45

    # 3. Live stl_scanner parity (7 root STLs <= 88g)
    mod_sc = _load_mod("stl_scanner", SCANNER_PATH)
    scan_res = mod_sc.scan_single_project("matsya_koi_wave_lamp")
    assert len(scan_res["scannedParts"]) == 7, scan_res
    assert scan_res["scannedGrams"] <= 88.0, f"Root PLA > 88g: {scan_res['scannedGrams']}"

    # 4. Live OPC .3mf read-only re-verification + read-only selftest
    mod_a1 = _load_mod(
        "a1_3mf_plate_exporter",
        os.path.join(ROOT_3D_DIR, "projects", "a1_solo_farm_stack", "a1_3mf_plate_exporter.py"),
    )
    f_ver = mod_a1.verify_3mf_package(
        os.path.join(PROJECT_DIR, "matsya_a1_production_plates.3mf"),
        {
            "MatsyaSlateCradle": os.path.join(PROJECT_DIR, "matsya_slate_cradle.stl"),
            "MatsyaLightBayonetCassette": os.path.join(PROJECT_DIR, "cassettes", "matsya_light_bayonet_cassette.stl"),
            "MatsyaEyePins8upCassette": os.path.join(PROJECT_DIR, "cassettes", "matsya_eye_pins_8up_cassette.stl"),
            "MatsyaWaveDiffuser": os.path.join(PROJECT_DIR, "matsya_wave_diffuser.stl"),
            "MatsyaKoiSculpture": os.path.join(PROJECT_DIR, "matsya_koi_sculpture.stl"),
            "MatsyaLotusBlossomCassette": os.path.join(PROJECT_DIR, "cassettes", "matsya_lotus_blossom_cassette.stl"),
            "MatsyaKohakuCrownCassette": os.path.join(PROJECT_DIR, "cassettes", "matsya_kohaku_crown_cassette.stl"),
        },
    )
    e_ver = mod_a1.verify_3mf_package(
        os.path.join(PROJECT_DIR, "matsya_koi_wave_express_byobject.3mf"),
        {
            "Obj1_LotusBlossom": os.path.join(PROJECT_DIR, "matsya_lotus_blossom.stl"),
            "Obj2_BayonetCap": os.path.join(PROJECT_DIR, "matsya_light_bayonet_cap.stl"),
            "Obj3_SlateCradle": os.path.join(PROJECT_DIR, "matsya_slate_cradle.stl"),
            "Obj4_KoiSculpture": os.path.join(PROJECT_DIR, "matsya_koi_sculpture.stl"),
            "Obj5_EyePins": os.path.join(PROJECT_DIR, "matsya_eye_pins_cassette.stl"),
            "Obj6_KohakuCrown": os.path.join(PROJECT_DIR, "matsya_kohaku_crown.stl"),
            "Obj7_WaveDiffuser": os.path.join(PROJECT_DIR, "matsya_wave_diffuser.stl"),
        },
    )
    o_ver = mod_a1.verify_3mf_package(
        os.path.join(PROJECT_DIR, "orders", "matsya_custom_seal_orders.3mf"),
        {"MatsyaCustomSealCassette": os.path.join(PROJECT_DIR, "orders", "matsya_custom_seal_cassette.stl")},
    )
    assert f_ver["plates_verified"] == 7 and e_ver["plates_verified"] == 2 and o_ver["plates_verified"] == 1
    assert e_ver["zero_ams_swaps_verified"] == 3
    assert m3mf_rep["five_way_mismatches"] == 0 and m3mf_rep["world_bbox_mismatches"] == 0
    assert m3mf_rep["max_thumbnail_pinholes"] == 0 and m3mf_rep["max_thumbnail_diff24_1px"] == 0

    # 4b. Track-2 read-only a1_lan_vision_sentinel OPC parity + #808080 absence + calibrated 22 g/h timer checks
    mod_sent = _load_mod("a1_lan_vision_sentinel", SENTINEL_PATH)
    f_3mf = os.path.join(PROJECT_DIR, "matsya_a1_production_plates.3mf")
    e_3mf = os.path.join(PROJECT_DIR, "matsya_koi_wave_express_byobject.3mf")
    o_3mf = os.path.join(PROJECT_DIR, "orders", "matsya_custom_seal_orders.3mf")
    sentinel_inst_count = 0
    for pid in range(1, 8):
        sentinel_inst_count += len(mod_sent.load_plate_instances_from_3mf(f_3mf, plate_id=pid))
    for pid in (1, 2):
        sentinel_inst_count += len(mod_sent.load_plate_instances_from_3mf(e_3mf, plate_id=pid))
    sentinel_inst_count += len(mod_sent.load_plate_instances_from_3mf(o_3mf, plate_id=1))

    import xml.etree.ElementTree as ET
    with zipfile.ZipFile(f_3mf, "r") as zf:
        s_root = ET.fromstring(zf.read("Metadata/slice_info.config").decode("utf-8"))
        for sp in s_root.findall("./plate"):
            smeta = {m.attrib["key"]: m.attrib["value"] for m in sp.findall("./metadata")}
            assert smeta.get("filament_maps") == "1", f"Factory plate {smeta.get('index')} filament_maps != '1': {smeta}"
        for pid in range(1, 8):
            pj = json.loads(zf.read(f"Metadata/plate_{pid}.json").decode("utf-8"))
            assert "#808080" not in json.dumps(pj), f"Generic #808080 in Factory plate_{pid}"
            if pid == 7:
                rate_p7 = float(pj["est_weight_g"]) / (float(pj["est_prediction_s"]) / 3600.0)
                assert 21.0 <= rate_p7 <= 23.0, f"Factory P7 timer off 22 g/h target: {rate_p7:.2f} g/h"
    with zipfile.ZipFile(e_3mf, "r") as ze:
        for pid in (1, 2):
            pj = json.loads(ze.read(f"Metadata/plate_{pid}.json").decode("utf-8"))
            assert "#808080" not in json.dumps(pj), f"Generic #808080 in Express plate_{pid}"
    with zipfile.ZipFile(o_3mf, "r") as zo:
        pj = json.loads(zo.read("Metadata/plate_1.json").decode("utf-8"))
        assert "#808080" not in json.dumps(pj), "Generic #808080 in Orders plate_1"

    # 5. Physics, Economics, & Showcase Catalog Parity (read-only)
    mod_pe = _load_mod("matsya_physics_and_econ", os.path.join(PROJECT_DIR, "matsya_physics_and_econ.py"))
    pe = mod_pe.compute_metrics(PROJECT_DIR)
    assert pe["physics"]["tip_angle_min_deg"] > 50.0, pe["physics"]
    assert pe["physics"]["tig_3g_shock_safety_factor"] >= 8.0, pe["physics"]
    assert pe["physics"]["pla_hdt_headroom_c"] >= 8.0, pe["physics"]
    assert pe["shipping_05kg_slab"]["shiprocket_slab_pass"] is True
    assert pe["showcase_catalog_checks"]["swatches_subset_of_stocked"] is True
    assert pe["showcase_catalog_checks"]["hw_bom_exact_144"] is True
    assert pe["showcase_catalog_checks"]["pack_freight_exact_138"] is True
    assert pe["showcase_catalog_checks"]["diagnostic_flags_valid"] is True
    assert pe["showcase_catalog_checks"]["all_media_urls_exist"] is True, pe["showcase_catalog_checks"]
    assert pe["showcase_catalog_checks"]["filament_scanned_exact_parity"] is True
    assert pe["unit_economics_inr"][1]["gross_margin_pct"] >= 60.0

    # Verify showcase media & plate sheet non-empty on disk
    for m in sc["media"]:
        u = m["url"].lstrip("/")
        parts = u.split("/")
        disk_p = os.path.join(ROOT_3D_DIR, "projects", *parts[1:])
        assert os.path.exists(disk_p) and os.path.getsize(disk_p) > 4096, f"Missing/tiny media PNG: {disk_p}"

    return {
        "suite_verified": True,
        "mcts_node_id": "263",
        "stls_audited": len(dfm_entries),
        "live_dfm_strict_passed": len(live_dfm),
        "bvh_4eps_max_thin_lt_1_20": max(d["bvh_4eps_thin_opp_graz_lt_1_20"] for d in dfm_entries),
        "bvh_4eps_max_misses": max(d["bvh_4eps_misses"] for d in dfm_entries),
        "max_oh45_mm2": max(d["oh45_raw_mm2"] for d in dfm_entries),
        "max_thin_lt_1_25_mm": max(d["thin_lt_1_25_mm"] for d in dfm_entries),
        "max_assembly_interference_mm3": cad_rep["max_assembly_interference_mm3"],
        "pack_boolean_pairs": cad_rep["carton_pack"]["pack_boolean_pairs"],
        "max_pack_interference_mm3": cad_rep["carton_pack"]["max_pack_interference_mm3"],
        "factory_filament_maps_slot1": True,
        "stl_scanner_raw_grams": scan_res["scannedGrams"],
        "amortized_pla_g": pe["pla_mass_g_per_lamp"],
        "spool_count": pe["spool_count"],
        "manual_spool_swaps": pe["manual_spool_swaps_batched"],
        "plates_verified": 10,
        "sentinel_3mf_instances_verified": sentinel_inst_count,
        "by_object_zero_ams_pauses": e_ver["zero_ams_swaps_verified"],
        "min_3mf_gap_mm": min(f_ver["min_global_gap_mm"], e_ver["min_global_gap_mm"], o_ver["min_global_gap_mm"]),
        "tip_angle_min_deg": pe["physics"]["tip_angle_min_deg"],
        "tig_3g_shock_sf": pe["physics"]["tig_3g_shock_safety_factor"],
        "pla_hdt_headroom_c": pe["physics"]["pla_hdt_headroom_c"],
        "shiprocket_ceil_cm_kg": pe["shipping_05kg_slab"]["shiprocket_ceil_cm_kg"],
        "d2c_contrib_inr": pe["unit_economics_inr"][1]["unit_contribution_inr"],
        "d2c_gm_pct": pe["unit_economics_inr"][1]["gross_margin_pct"],
        "media_verified_count": len(sc["media"]),
        "zero_tmp_paths_in_json": True,
    }


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    res = verify_all()
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(f"[Matsya Verify Suite] PASS Node 263: {res['stls_audited']} STLs, {res['plates_verified']} 3MF plates, tip={res['tip_angle_min_deg']}deg")


if __name__ == "__main__":
    main()
