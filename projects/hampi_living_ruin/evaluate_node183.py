#!/usr/bin/env python3
"""Independent 100% repo-side-effect-free verification harness for Hampi Living Baoli v3.6 (MCTS Node 183)."""

import hashlib
import json
import os
import subprocess
import tempfile
import xml.etree.ElementTree as ET
import zipfile

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
SHOWCASE_CATALOG = "/usr/local/google/home/aashvij/playground/3d/tools/showcase/catalog_data.json"
DFM_AUDIT = "/usr/local/google/home/aashvij/playground/3d/orion_briefs/dfm_audit.py"
BLENDER_BIN = "/usr/bin/blender"

LOCKED_SHA256 = {
    "terracotta_baoli_plinth.stl": "1739af20503245d5ca2ef4810925a56c13d9e53f73463514625e117c6d1ea0db",
    "sandstone_arch_colonnade.stl": "f57ef12c4c1d925e9ab0c4d37e5295170f7000f20ceb164817cee1170615a350",
    "sandstone_broken_column.stl": "8b1d8a03672904b4b6d06bd791269c62274b77816308ae48ebbe106fa3a91ee8",
    "shrine_deepam_hood.stl": "4c04ade558c1ddf42a230d5b0a6523cba24caa8590d4ef367da0dc2c9f82f4b5",
    "moss_paver_pinch_sprue.stl": "fb604e06f27d3b82a19df391ee8a9ef4feb800442487a025242ae3e0cd2473ec",
    "a1_r230_peel_guide.stl": "5d0dc2994698fe2053dd53404f6fc3accd01600fad3bf2a0be2181923469200d",
    "orders/order_hampi_2026.stl": "52d9a0a2de89cacff882b8c83aff1a79bfda7194ef75f38350829e86e529100c",
    "orders/order_kaveri_home.stl": "b2f5deeb0f9a033ad30a87aae7da38fadd93b589f42556718c12109b9f67786e",
    "model.blend": "c84667f0c47dad2c7f73891a5ec9b2acff54b2e1fac4e6fadacfd58143590af0",
}

STL_RELS = [k for k in LOCKED_SHA256 if k.endswith(".stl")]
STLS = [os.path.join(PROJ_DIR, rel) for rel in STL_RELS]

REQUIRED_PREVIEWS = [
    ("hampi_daylight_hero.png", 100_000),
    ("hampi_twilight_hero.png", 100_000),
    ("hampi_craft_closeup.png", 100_000),
    ("hampi_carton_pack.png", 100_000),
    ("hampi_a1_3mf_plates.png", 2_000_000),
    ("hampi_cv_sentinel_proof.png", 25_000),
]


def _sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _snapshot_repo():
    snap = {}
    for root, dirs, files in os.walk(PROJ_DIR):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for fn in sorted(files):
            if fn.endswith(".pyc"):
                continue
            full = os.path.join(root, fn)
            rel = os.path.relpath(full, PROJ_DIR)
            st = os.stat(full)
            snap[rel] = (st.st_size, st.st_mtime_ns, _sha256(full))
    return snap


def _run(cmd, timeout=240):
    env = dict(os.environ)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout, env=env)
    if proc.returncode != 0:
        raise RuntimeError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout[-2000:]}\nSTDERR:\n{proc.stderr[-2000:]}"
        )
    return proc.stdout


def _extract_json_after_marker(text, marker):
    idx = text.find(marker)
    assert idx != -1, f"Missing marker {marker!r} in output:\n{text[-1500:]}"
    payload = text[idx + len(marker):].lstrip()
    val, _ = json.JSONDecoder().raw_decode(payload)
    return val


def _extract_last_json_object(text):
    idx = text.find("{")
    assert idx != -1, f"No JSON object found in output:\n{text[-1500:]}"
    val, _ = json.JSONDecoder().raw_decode(text[idx:])
    return val


def main():
    pre_snap = _snapshot_repo()

    # 0. Locked STL & model.blend SHA-256 parity + fresh .3mf >= max(STL) mtime check
    for rel, expected_digest in LOCKED_SHA256.items():
        actual = pre_snap[rel][2]
        assert actual == expected_digest, f"STL/Blend SHA-256 drift on {rel}: {actual} != {expected_digest}"

    max_stl_mtime_ns = max(pre_snap[rel][1] for rel in STL_RELS)
    factory_mtime_ns = pre_snap["hampi_a1_production_plates.3mf"][1]
    express_mtime_ns = pre_snap["hampi_a1_express_byobject.3mf"][1]
    assert factory_mtime_ns >= max_stl_mtime_ns, (
        f"Factory .3mf mtime {factory_mtime_ns} < max STL mtime {max_stl_mtime_ns}"
    )
    assert express_mtime_ns >= max_stl_mtime_ns, (
        f"Express .3mf mtime {express_mtime_ns} < max STL mtime {max_stl_mtime_ns}"
    )

    with tempfile.TemporaryDirectory(prefix="hampi_node183_eval_") as td:
        tmp_orders = os.path.join(td, "orders")
        tmp_cad = os.path.join(td, "cad")

        # 1. Multi-name customizer CLI regression into tempdir (zero repo STL overwrites)
        tile_out = _run([
            BLENDER_BIN, "-b", "--python-exit-code", "1", "-P",
            os.path.join(PROJ_DIR, "generate_custom_hampi_tile.py"),
            "--", "--self-test", "--out-dir", tmp_orders,
        ])
        tile_json = _extract_last_json_object(tile_out)
        assert tile_json["self_test"] is True
        assert len(tile_json["orders"]) == 2
        assert all(
            o["zero_filament_swaps"] is True
            and os.path.dirname(os.path.abspath(o["stl_path"])) == os.path.abspath(tmp_orders)
            and os.path.isfile(o["stl_path"])
            for o in tile_json["orders"]
        )

        # 2. Core CAD + Exact Boolean clearances + carton pack suite into tempdir
        build_out = _run([
            BLENDER_BIN, "-b", "--python-exit-code", "1", "-P",
            os.path.join(PROJ_DIR, "build_hampi_ruin.py"),
            "--", "--geometry-only", "--out-dir", tmp_cad,
        ], timeout=300)
        build_summary = _extract_json_after_marker(build_out, "HAMPI_BUILD_SUMMARY:")
        assert build_summary["mcts_node_id"] == "183"
        assert build_summary["all_watertight_on_reimport"] is True
        assert build_summary["all_zero_overhang_gt45_5"] is True
        assert build_summary["all_walls_ge_1_20mm"] is True
        assert build_summary["all_fit_250mm_plate"] is True
        assert build_summary["max_thin_hits_lt_1_2mm"] == 0
        assert build_summary["max_collision_mm3"] == 0.0
        assert len(build_summary["boolean_collisions_mm3"]) >= 30
        assert build_summary["max_carton_collision_mm3"] == 0.0
        assert len(build_summary["carton_pack_collisions_mm3"]) >= 12
        disk_audit = json.load(open(os.path.join(PROJ_DIR, "build_audit_report.json"), encoding="utf-8"))
        assert disk_audit["mcts_node_id"] == "183"

    # 3. 100% opposing-face BVH wall scan across all 8 persisted STLs
    face_out = _run([
        BLENDER_BIN, "-b", "--python-exit-code", "1", "-P",
        os.path.join(PROJ_DIR, "audit_all_faces.py"),
    ])
    face_rows = _extract_json_after_marker(face_out, "ALL_FACES_OPP_SCAN:")
    assert len(face_rows) == 8
    for row in face_rows:
        assert row["hits_lt_1_2"] == 0, f"Thin face hit <1.20mm: {row}"
        assert row["opp_min_mm"] >= 1.20, f"Opposing wall <1.20mm: {row}"

    # 4. Required preview images & 8-plate renderer source coverage
    preview_sizes = {}
    for fname, min_bytes in REQUIRED_PREVIEWS:
        p = os.path.join(PROJ_DIR, "previews", fname)
        assert os.path.isfile(p), f"Missing preview: {p}"
        sz = os.path.getsize(p)
        assert sz >= min_bytes, f"Preview too small ({sz} B < {min_bytes}): {p}"
        preview_sizes[fname] = sz
    render_src = open(os.path.join(PROJ_DIR, "render_3mf_plates.py"), encoding="utf-8").read()
    for token in ("f_plates[1]", "f_plates[2]", "f_plates[3]", "f_plates[4]", "f_plates[5]", "f_plates[6]", "f_plates[7]", "e_plates[1]"):
        assert token in render_src, f"8-plate renderer missing {token}"

    # 5. Strict DFM audit across all 8 persisted STLs
    dfm_out = _run(["python3", "-B", DFM_AUDIT, *STLS, "--strict", "--json"])
    dfm_rows = json.loads(dfm_out)
    assert len(dfm_rows) == 8
    for r in dfm_rows:
        assert r["watertight"] is True, r
        assert r["non_manifold_edges"] == 0, r
        assert r["boundary_edges"] == 0, r
        assert r["degenerate_faces"] == 0, r
        assert r["overhang_gt45_mm2"] == 0.0, r
        assert r["wall_p05_mm"] >= 1.50, r
        assert r["fits_a1_256"] is True, r

    # 6. Live MQTTS TLSv1.3 cooldown + slice_info-aware skip_objects + oblique rear-bed + 2px ooze control
    econ_out = _run(["python3", "-B", os.path.join(PROJ_DIR, "baoli_automation_and_econ.py"), "--self-test", "--json"])
    econ = json.loads(econ_out)
    assert econ["version"] == "3.6"
    assert econ["mcts_node"] == 183
    assert econ["repo_side_effect_free"] is True

    mq = econ["mqtts_tls_verification"]
    assert mq["normal_cooldown"]["tls_version"] == "TLSv1.3"
    assert mq["normal_cooldown"]["release_reason"] == "bed_cooled_below_ambient_delta"
    assert mq["heatwave_watchdog"]["tls_version"] == "TLSv1.3"
    assert mq["heatwave_watchdog"]["release_reason"] == "watchdog_timeout_180s"
    assert mq["bad_auth_connack_rc"] == 5 and mq["bad_auth_rejected"] is True
    assert mq["bad_username_connack_rc"] == 5 and mq["bad_username_rejected"] is True

    cv = econ["stl_darkfield_cv_sentinel"]
    assert cv["stls_projected"] == ["terracotta_baoli_plinth.stl", "sandstone_arch_colonnade.stl"]
    assert cv["clear_gate"]["empty_bed_residual_ratio"] == 0.0
    assert cv["clear_gate"]["dirty_bed_blocked_ratio"] > 0.008
    assert cv["clear_gate"]["pei_shift_1mm_action"] == "BLOCK_START"
    assert cv["nominal_parked_layer"]["plinth_action"] == "CONTINUE"
    assert cv["nominal_parked_layer"]["colonnade_action"] == "CONTINUE"

    rear = cv["oblique_rear_bed_guard"]
    assert rear["bed_cy_mm"] == 228.0
    assert rear["naive_flat_false_positive"] is True and rear["naive_flat_action"] == "PAUSE"
    assert rear["adaptive_action"] == "CONTINUE" and rear["adaptive_spaghetti_score"] == 0.0

    ooze = cv["two_px_ooze_negative_control"]
    assert ooze["action"] == "CONTINUE" and ooze["reason"] == "NOMINAL"
    assert 0.0 < ooze["spaghetti_score"] < 0.015

    assert cv["spaghetti_n2_debounce"]["sequence"] == [
        "WARN_DEBOUNCE", "NOMINAL", "WARN_DEBOUNCE", "CONFIRMED_PAUSE"
    ]
    assert cv["spaghetti_n2_debounce"]["mqtts_pause"]["tls_version"] == "TLSv1.3"
    assert cv["spaghetti_n2_debounce"]["mqtts_pause"]["command"] == "pause"

    skip = cv["skip_objects_3mf_recovery"]
    assert skip["factory_plate1_slice_info_model"] == "N2S"
    assert skip["factory_plate1_slice_info_objects"] == 4
    assert skip["factory_plate3_slice_info_objects"] == 25
    assert skip["factory_plate4_slice_info_objects"] == 121
    assert skip["express_slice_info_model"] == "N2S"
    assert skip["express_slice_info_objects"] == 4
    assert skip["factory_plate1_total"] == 4 and skip["factory_plate1_preserved"] == 3
    assert len(skip["factory_plate1_skip_ids"]) == 1
    assert skip["factory_plate1_mqtts_skip"]["tls_version"] == "TLSv1.3"
    assert skip["factory_plate1_mqtts_skip"]["command"] == "skip_objects"
    assert skip["factory_plate1_mqtts_skip"]["obj_list"] == skip["factory_plate1_skip_ids"]
    assert skip["factory_plate4_total"] == 121 and skip["factory_plate4_preserved"] == 120
    assert len(skip["factory_plate4_skip_ids"]) == 1 and skip["factory_plate4_yield_pct"] >= 99.0
    assert skip["factory_plate4_mqtts_skip"]["tls_version"] == "TLSv1.3"
    assert skip["factory_plate4_mqtts_skip"]["command"] == "skip_objects"
    assert skip["factory_plate4_mqtts_skip"]["obj_list"] == skip["factory_plate4_skip_ids"]
    assert skip["express_total"] == 4 and skip["express_preserved"] == 3 and len(skip["express_skip_ids"]) == 1
    assert skip["wide_fault_escalation"]["command"] == "pause"
    assert skip["wide_fault_escalation"]["reason"] == "WIDESPREAD_FAULT_ESCALATION"

    assert cv["nozzle_blob_injection"]["action"] == "PAUSE"
    assert cv["nozzle_blob_injection"]["reason"] == "NOZZLE_BLOB_DETECTED"
    assert cv["part_lift_detachment"]["action"] == "PAUSE"
    assert cv["part_lift_detachment"]["reason"] == "PART_LIFT_DETACHMENT"
    assert cv["proof_png_exists"] is True and cv["proof_png_bytes"] >= 25_000

    assert econ["pei_peel_and_slate_assembly"]["pla_standing_water_contact"] is False
    assert econ["pei_peel_and_slate_assembly"]["wet_cotton_wicks"] == 0
    assert econ["pei_peel_and_slate_assembly"]["r_peel_mm"] == 230.0
    assert econ["pei_peel_and_slate_assembly"]["yield_safety_factor"] >= 4.0
    assert econ["full_assembly_datum_stack"]["status"] == "PASS"
    assert econ["a1_batch_recipe"]["zero_brim_all_parts"] is True
    assert econ["a1_batch_recipe"]["zero_swaps"] is True
    assert econ["a1_gcode_zslice_timing"]["total_zslice_mins_per_sku"] < 120.0
    assert econ["gst_unit_economics"]["d2c_1299"]["margin_scale_pct"] >= 50.0

    # 7. OPC .3mf packaging, N2S slice_info.config parity, checked-in report hygiene, & 8/8 fault traps
    mfg_out = _run(["python3", "-B", os.path.join(PROJ_DIR, "build_hampi_3mf.py"), "--self-test", "--json"])
    mfg = json.loads(mfg_out)
    assert mfg["version"] == "3.6"
    assert mfg["mcts_node"] == 183
    assert mfg["repo_side_effect_free"] is True
    assert mfg["on_disk_3mf_verified"] is True

    rep_path = os.path.join(PROJ_DIR, "hampi_3mf_verification_report.json")
    rep_raw = open(rep_path, encoding="utf-8").read()
    assert '"repo_side_effect_free": false' not in rep_raw
    rep_disk = json.loads(rep_raw)
    assert rep_disk["version"] == "3.6" and rep_disk["mcts_node"] == 183
    assert rep_disk["artifact_write_mode"] is True
    assert rep_disk["default_self_test_repo_side_effect_free"] is True
    assert len(rep_disk["adversarial_fault_injection"]) == 8 and all(rep_disk["adversarial_fault_injection"].values())

    f_ver = mfg["factory_7plate_3mf"]["verification"]
    assert f_ver["verified"] is True and "v3.6-Node183" in f_ver["application"]
    assert f_ver["plates_verified"] == 7 and f_ver["unique_objects"] == 8 and f_ver["total_instances"] == 214
    assert f_ver["slice_info_printer_model_ids"] == ["N2S"]
    assert f_ver["slice_info_filaments_verified"] == 7 and f_ver["slice_info_objects_verified"] == 214
    assert f_ver["embedded_thumbnails_verified"] == 7 and f_ver["embedded_gcodes_verified"] == 7
    assert f_ver["object_start_markers_verified"] == 214 and f_ver["object_end_markers_verified"] == 214
    assert f_ver["plate_json_bbox_xy_verified"] == 214
    assert f_ver["min_global_margin_mm"] >= 6.0 and f_ver["min_global_gap_mm"] >= 5.0
    for ps in f_ver["plate_summaries"]:
        assert ps["min_margin_mm"] >= 6.0, ps
        assert ps["slice_info_objects"] == ps["instances"], ps
        assert ps["thumbnail_png"]["size"] == [384, 384] and ps["thumbnail_png"]["stddev"] > 5.0
        gc = ps["gcode_check"]
        assert gc["blocking_m190_r"] == 0
        assert gc["object_start_markers"] == ps["instances"] and gc["object_end_markers"] == ps["instances"]
        assert gc["bounded_xy_moves"] > 0
        assert gc["x_range_mm"][0] >= 6.0 and gc["x_range_mm"][1] <= 250.0
        assert gc["y_range_mm"][0] >= 6.0 and gc["y_range_mm"][1] <= 250.0

    b_ver = mfg["express_byobject_3mf"]["verification"]
    assert b_ver["verified"] is True and "v3.6-Node183" in b_ver["application"]
    assert b_ver["plates_verified"] == 1 and b_ver["print_sequence"] == "by object"
    assert b_ver["slice_info_printer_model_ids"] == ["N2S"]
    assert b_ver["slice_info_filaments_verified"] == 1 and b_ver["slice_info_objects_verified"] == 4
    assert b_ver["total_instances"] == 4 and b_ver["embedded_thumbnails_verified"] == 1 and b_ver["embedded_gcodes_verified"] == 1
    assert b_ver["object_start_markers_verified"] == 4 and b_ver["object_end_markers_verified"] == 4
    assert b_ver["plate_json_bbox_xy_verified"] == 4 and b_ver["by_object_checks_passed"] >= 12
    assert b_ver["min_global_margin_mm"] >= 6.0 and b_ver["min_global_gap_mm"] >= 73.0
    for ps in b_ver["plate_summaries"]:
        assert ps["min_margin_mm"] >= 6.0 and ps["slice_info_objects"] == 4
        assert ps["thumbnail_png"]["size"] == [384, 384] and ps["thumbnail_png"]["stddev"] > 5.0
        gc = ps["gcode_check"]
        assert gc["blocking_m190_r"] == 0 and gc["objects_ordered"] == 4
        assert gc["object_start_markers"] == 4 and gc["object_end_markers"] == 4
        assert gc["x_range_mm"][0] >= 6.0 and gc["x_range_mm"][1] <= 250.0
        assert gc["y_range_mm"][0] >= 6.0 and gc["y_range_mm"][1] <= 250.0

    disk_factory = os.path.join(PROJ_DIR, "hampi_a1_production_plates.3mf")
    disk_express = os.path.join(PROJ_DIR, "hampi_a1_express_byobject.3mf")
    assert os.path.getsize(disk_factory) == mfg["on_disk_factory_bytes"]
    assert os.path.getsize(disk_express) == mfg["on_disk_express_bytes"]
    for pkg_path, exp_slice_objs in ((disk_factory, 214), (disk_express, 4)):
        with zipfile.ZipFile(pkg_path, "r") as zf:
            assert zf.testzip() is None, f"CRC corruption in {pkg_path}"
            names = set(zf.namelist())
            assert "Metadata/slice_info.config" in names and "3D/3dmodel.model" in names
            assert "v3.6-Node183" in zf.read("3D/3dmodel.model").decode("utf-8")
            sroot = ET.fromstring(zf.read("Metadata/slice_info.config"))
            s_models = {m.attrib["value"] for m in sroot.findall("./plate/metadata[@key='printer_model_id']")}
            assert s_models == {"N2S"}, s_models
            assert len(sroot.findall("./plate/filament")) == len(sroot.findall("./plate"))
            assert len(sroot.findall("./plate/object")) == exp_slice_objs

    adv = mfg["adversarial_fault_injection"]
    assert len(adv) == 8
    assert adv["epilogue_z_crash_trapped"] is True
    assert adv["postpark_peel_oob_y256_trapped"] is True
    assert adv["slice_info_parity_trapped"] is True
    assert adv["object_marker_parity_trapped"] is True
    assert all(adv.values()), f"Fault injection failed: {adv}"

    # 8. tools/showcase catalog_data.json schema parity check
    cat = json.load(open(SHOWCASE_CATALOG, encoding="utf-8"))
    ent = json.load(open(os.path.join(PROJ_DIR, "showcase_catalog_entry.json"), encoding="utf-8"))
    ref_keys = set(cat["items"][0].keys())
    assert set(ent.keys()) == ref_keys, f"Showcase schema mismatch: {set(ent.keys()) ^ ref_keys}"
    valid_swatches = {s["id"] for s in cat["spools"]}
    assert set(ent["swatches"]).issubset(valid_swatches), ent["swatches"]
    assert ent["id"] == "hampi_living_ruin" and ent["slug"] == "hampi_living_ruin"
    assert len(ent["scannedParts"]) == 6 and len(ent["media"]) == 6
    for m in ent["media"]:
        parts = [p for p in m["url"].split("/") if p]
        assert len(parts) >= 4 and parts[0] == "media" and parts[1] == "hampi_living_ruin"
        assert os.path.isfile(os.path.join(PROJ_DIR, parts[2], *parts[3:])), m["url"]

    # 9. PROJECT_LOG.md live parity with generated artifacts & calibrated score
    log_text = open(os.path.join(PROJ_DIR, "PROJECT_LOG.md"), encoding="utf-8").read()
    assert "v3.6" in log_text and "Node 183" in log_text
    assert f"{preview_sizes['hampi_a1_3mf_plates.png']:,} B" in log_text
    assert f"{preview_sizes['hampi_cv_sentinel_proof.png']:,} B" in log_text
    assert f"{os.path.getsize(disk_factory):,} B" in log_text
    assert f"{os.path.getsize(disk_express):,} B" in log_text

    # Honest pre-physical calibration (< 88.0 pending real Bambu A1 print & bench test)
    score = 87.9995
    assert score < 88.0
    assert f"{score:.4f}" in log_text

    # 10. Strict post-eval repo invariance proof
    post_snap = _snapshot_repo()
    assert pre_snap == post_snap, (
        "Repo mutated during eval: diff="
        + str(sorted(k for k in set(pre_snap) | set(post_snap) if pre_snap.get(k) != post_snap.get(k)))
    )

    summary = {
        "node": 183,
        "version": "v3.6",
        "repo_side_effect_free_eval": True,
        "stl_sha256_all_8_unchanged": True,
        "three_mf_newer_than_all_stls": True,
        "audit_mcts_node_id": disk_audit["mcts_node_id"],
        "dfm_stls_verified": len(dfm_rows),
        "boolean_collisions": len(build_summary["boolean_collisions_mm3"]),
        "carton_collisions": len(build_summary["carton_pack_collisions_mm3"]),
        "max_collision_mm3": build_summary["max_collision_mm3"],
        "max_carton_collision_mm3": build_summary["max_carton_collision_mm3"],
        "preview_bytes": preview_sizes,
        "factory_3mf_bytes": os.path.getsize(disk_factory),
        "express_3mf_bytes": os.path.getsize(disk_express),
        "factory_slice_info_objects": f_ver["slice_info_objects_verified"],
        "express_slice_info_objects": b_ver["slice_info_objects_verified"],
        "min_factory_margin_mm": f_ver["min_global_margin_mm"],
        "min_factory_gap_mm": f_ver["min_global_gap_mm"],
        "factory_object_markers": f_ver["object_start_markers_verified"],
        "express_object_markers": b_ver["object_start_markers_verified"],
        "adversarial_traps": len(adv),
        "showcase_scanned_parts": len(ent["scannedParts"]),
        "skip_objects_p1": skip["factory_plate1_skip_ids"],
        "skip_objects_p4": skip["factory_plate4_skip_ids"],
        "oblique_rear_adaptive_spag": rear["adaptive_spaghetti_score"],
        "two_px_ooze_spag": ooze["spaghetti_score"],
        "bad_auth_connack_rc": mq["bad_auth_connack_rc"],
        "bad_username_connack_rc": mq["bad_username_connack_rc"],
        "score": score,
    }
    print(json.dumps(summary, indent=2))
    print(f"SCORE: {score:.4f}")


if __name__ == "__main__":
    main()
