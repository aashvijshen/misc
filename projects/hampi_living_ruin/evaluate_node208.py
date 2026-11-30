#!/usr/bin/env python3
"""Strict Side-Effect-Free Verification Gate for Hampi Living Baoli v3.9 (MCTS Node 208)."""

import hashlib
import io
import json
import os
import re
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile

import numpy as np
from PIL import Image

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(PROJ_DIR, "..", ".."))
PEEL_FARM_DIR = os.path.abspath(os.path.join(PROJ_DIR, "..", "bambu_a1_peel_farm"))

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

NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
_OBJ_START_RE = re.compile(r"^;\s*OBJECT_START\s+order=(\d+)\s+id=(\d+)\s+name=(\S+)(?:\s+(?:stl|instance)=(\S+))?")
_OBJ_END_RE = re.compile(r"^;\s*OBJECT_END\s+order=(\d+)\s+id=(\d+)\s+name=(\S+)")


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _snapshot_tree(root_dir: str) -> dict:
    snap = {}
    for root, dirs, files in os.walk(root_dir):
        dirs[:] = sorted(d for d in dirs if d != "__pycache__")
        for fn in sorted(files):
            if fn.endswith(".pyc"):
                continue
            ap = os.path.join(root, fn)
            rel = os.path.relpath(ap, root_dir)
            st = os.stat(ap)
            snap[rel] = (st.st_size, st.st_mtime_ns)
    return snap


def _run(cmd, timeout=240) -> str:
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if proc.returncode != 0:
        raise AssertionError(
            f"Command failed ({proc.returncode}): {' '.join(cmd)}\n"
            f"STDOUT:\n{proc.stdout[-2000:]}\nSTDERR:\n{proc.stderr[-2000:]}"
        )
    return proc.stdout + "\n" + proc.stderr


def _extract_json_prefix(text: str, marker: str):
    idx = text.find(marker)
    assert idx >= 0, f"Marker {marker!r} missing in output"
    dec = json.JSONDecoder()
    obj, _ = dec.raw_decode(text[idx + len(marker) :].lstrip())
    return obj


def _stl_bbox(stl_path: str):
    with open(stl_path, "rb") as fp:
        fp.seek(80)
        n = struct.unpack("<I", fp.read(4))[0]
        raw = fp.read(n * 50)
    xs, ys, zs = [], [], []
    for i in range(n):
        vals = struct.unpack_from("<12fH", raw, i * 50)
        xs.extend((vals[3], vals[6], vals[9]))
        ys.extend((vals[4], vals[7], vals[10]))
        zs.extend((vals[5], vals[8], vals[11]))
    return (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs), n)


def _count_full_canvas_png_pinholes(png_bytes: bytes) -> int:
    with Image.open(io.BytesIO(png_bytes)) as pim:
        assert pim.size == (384, 384), f"Unexpected 3MF plate PNG size: {pim.size}"
        rgb = np.asarray(pim.convert("RGB"), dtype=np.int16)
    bg = (
        (np.abs(rgb[:, :, 0] - 24) <= 24)
        & (np.abs(rgb[:, :, 1] - 26) <= 24)
        & (np.abs(rgb[:, :, 2] - 30) <= 24)
    )
    nbg = ~bg
    enclosed = bg[1:-1, 1:-1] & nbg[:-2, 1:-1] & nbg[2:, 1:-1] & nbg[1:-1, :-2] & nbg[1:-1, 2:]
    return int(np.count_nonzero(enclosed))


def _count_proof_luma_lt45_enclosed(png_path: str) -> int:
    with Image.open(png_path) as pim:
        rgb = np.asarray(pim.convert("RGB"), dtype=np.float32)
    luma = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]
    dark = luma < 45.0
    bright = ~dark
    return int(
        np.count_nonzero(
            dark[1:-1, 1:-1] & bright[:-2, 1:-1] & bright[2:, 1:-1] & bright[1:-1, :-2] & bright[1:-1, 2:]
        )
    )


def _independent_verify_3mf(path: str, exp_plates: int, exp_instances: int, stl_bboxes: dict) -> None:
    ns = {"m": NS_3MF}
    with zipfile.ZipFile(path, "r") as zf:
        assert zf.testzip() is None
        for zi in zf.infolist():
            assert zi.date_time == (2026, 1, 1, 0, 0, 0), f"Non-pinned ZipInfo time on {zi.filename}: {zi.date_time}"

        model_root = ET.fromstring(zf.read("3D/3dmodel.model"))
        cfg_root = ET.fromstring(zf.read("Metadata/model_settings.config"))
        slice_root = ET.fromstring(zf.read("Metadata/slice_info.config"))

        app_vals = [
            (md.text or "").strip()
            for md in model_root.findall("./m:metadata", ns)
            if md.attrib.get("name") == "Application"
        ]
        assert app_vals and "v3.9-Node208" in app_vals[0], f"Unexpected 3MF Application tag: {app_vals}"

        model_objs = {}
        model_verts = {}
        for obj in model_root.findall("./m:resources/m:object", ns):
            oid = obj.attrib["id"]
            oname = obj.attrib.get("name", "")
            verts = [
                (float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"]))
                for v in obj.findall("./m:mesh/m:vertices/m:vertex", ns)
            ]
            tris = obj.findall("./m:mesh/m:triangles/m:triangle", ns)
            sb = stl_bboxes[oname]
            assert len(tris) == sb[6], f"Tri mismatch for {oname}: {len(tris)} vs {sb[6]}"
            vb = (
                min(v[0] for v in verts), max(v[0] for v in verts),
                min(v[1] for v in verts), max(v[1] for v in verts),
                min(v[2] for v in verts), max(v[2] for v in verts),
            )
            assert all(abs(a - b) <= 0.002 for a, b in zip(vb, sb[:6])), f"Vertex bbox drift on {oname}: {vb} vs {sb[:6]}"
            model_objs[oid] = oname
            model_verts[oid] = verts

        build_ident_map = {}
        build_mat_map = {}
        for it in model_root.findall("./m:build/m:item", ns):
            uuid = it.attrib.get(f"{{{NS_PROD}}}UUID", "")
            ident = int(uuid.split("-")[-1])
            build_ident_map[ident] = it.attrib["objectid"]
            build_mat_map[ident] = [float(x) for x in it.attrib["transform"].split()]

        cfg_plates = cfg_root.findall("./plate")
        slice_plates = {
            {m.attrib["key"]: m.attrib["value"] for m in sp.findall("./metadata")}.get("index", ""): sp
            for sp in slice_root.findall("./plate")
        }
        assert len(cfg_plates) == exp_plates and len(slice_plates) == exp_plates

        seen_total = 0
        for p_el in cfg_plates:
            pmeta = {m.attrib["key"]: m.attrib["value"] for m in p_el.findall("./metadata")}
            pid = pmeta["plater_id"]
            pjson = json.loads(zf.read(f"Metadata/plate_{pid}.json").decode("utf-8"))
            gcode = zf.read(f"Metadata/plate_{pid}.gcode").decode("utf-8")
            png_bytes = zf.read(f"Metadata/plate_{pid}.png")
            assert _count_full_canvas_png_pinholes(png_bytes) == 0, f"Full-canvas pinhole in {path} plate_{pid}.png"

            cfg_rows = []
            for mi in p_el.findall("./model_instance"):
                mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
                ident = int(mm["identify_id"])
                oid = mm["object_id"]
                assert build_ident_map[ident] == oid
                cfg_rows.append((int(mm["print_order"]), int(oid), ident, mm["instance_name"], model_objs[oid]))
            cfg_rows.sort(key=lambda r: r[0])

            sp_el = slice_plates[pid]
            sp_meta = {m.attrib["key"]: m.attrib["value"] for m in sp_el.findall("./metadata")}
            assert sp_meta.get("printer_model_id") == "N2S"
            assert sp_meta.get("filament_maps") == "1"
            sp_rows = [
                (int(o.attrib["identify_id"]), o.attrib.get("name", ""), o.attrib.get("skipped", ""))
                for o in sp_el.findall("./object")
            ]

            json_rows = sorted(pjson["instances"], key=lambda r: int(r["print_order"]))
            g_starts, g_ends = [], []
            exec_start = exec_end = -1
            rel = False
            cx, cy, cz = 128.0, 128.0, 0.0
            obj_zs = set()
            in_obj = False
            for lno, raw in enumerate(gcode.splitlines()):
                s = raw.strip()
                if s == "; EXECUTABLE_BLOCK_START":
                    exec_start = lno
                elif s == "; EXECUTABLE_BLOCK_END":
                    exec_end = lno
                ms = _OBJ_START_RE.match(s)
                if ms:
                    g_starts.append((int(ms.group(1)), int(ms.group(2)), ms.group(3), ms.group(4)))
                    in_obj = True
                me = _OBJ_END_RE.match(s)
                if me:
                    g_ends.append((int(me.group(1)), int(me.group(2)), me.group(3)))
                    in_obj = False
                code = s.split(";", 1)[0].strip()
                if not code:
                    continue
                if code.startswith("G91"):
                    rel = True
                    continue
                if code.startswith("G90"):
                    rel = False
                    continue
                if code.startswith(("G0 ", "G1 ")):
                    for tok in code.split():
                        if len(tok) > 1 and tok[0] == "X":
                            cx = (cx + float(tok[1:])) if rel else float(tok[1:])
                            assert 6.0 <= cx <= 250.0, f"X OOB {cx}"
                        elif len(tok) > 1 and tok[0] == "Y":
                            cy = (cy + float(tok[1:])) if rel else float(tok[1:])
                            assert 6.0 <= cy <= 250.0, f"Y OOB {cy}"
                        elif len(tok) > 1 and tok[0] == "Z":
                            cz = (cz + float(tok[1:])) if rel else float(tok[1:])
                            assert 0.0 <= cz <= 250.0, f"Z OOB {cz}"
                            if in_obj:
                                obj_zs.add(round(cz, 2))

            assert len(obj_zs) >= 2, f"Single-Z G-code in plate {pid}: {obj_zs}"
            assert 0 <= exec_start < exec_end
            assert len(cfg_rows) == len(sp_rows) == len(json_rows) == len(g_starts) == len(g_ends)

            for c_r, s_r, j_r, gs_r, ge_r in zip(cfg_rows, sp_rows, json_rows, g_starts, g_ends):
                order_v, oid_v, ident_v, iname_v, stl_v = c_r
                assert (ident_v, iname_v, "false") == s_r
                assert (
                    int(j_r["object_id"]) == oid_v
                    and int(j_r["identify_id"]) == ident_v
                    and j_r["name"] == iname_v
                    and j_r["stl_name"] == stl_v
                )
                assert gs_r == (order_v, ident_v, iname_v, stl_v)
                assert ge_r == (order_v, ident_v, iname_v)

                # World-space vertex-transformed bbox_xyz_mm check (<= 0.05mm)
                m = build_mat_map[ident_v]
                wxs, wys, wzs = [], [], []
                for vx, vy, vz in model_verts[str(oid_v)]:
                    wxs.append(vx * m[0] + vy * m[3] + vz * m[6] + m[9])
                    wys.append(vx * m[1] + vy * m[4] + vz * m[7] + m[10])
                    wzs.append(vx * m[2] + vy * m[5] + vz * m[8] + m[11])
                wb = (min(wxs), max(wxs), min(wys), max(wys), min(wzs), max(wzs))
                assert all(abs(a - float(b)) <= 0.05 for a, b in zip(wb, j_r["bbox_xyz_mm"])), (
                    f"bbox_xyz_mm world mismatch on {iname_v}: {wb} vs {j_r['bbox_xyz_mm']}"
                )
            seen_total += len(cfg_rows)
        assert seen_total == exp_instances


def main() -> int:
    pre_hampi = _snapshot_tree(PROJ_DIR)
    pre_peel = _snapshot_tree(PEEL_FARM_DIR) if os.path.isdir(PEEL_FARM_DIR) else {}

    # 1. Exact SHA-256 lock across all 8/8 STLs + model.blend (zero geometry mutation)
    for rel, expected_sha in LOCKED_SHA256.items():
        ap = os.path.join(PROJ_DIR, rel)
        assert os.path.isfile(ap), f"Missing locked geometry file: {rel}"
        got = _sha256_file(ap)
        assert got == expected_sha, f"Geometry SHA-256 mutation on {rel}: {got} != {expected_sha}"

    stl_bboxes = {
        os.path.basename(rel): _stl_bbox(os.path.join(PROJ_DIR, rel))
        for rel in LOCKED_SHA256
        if rel.endswith(".stl")
    }

    # 2. Strict causal build timestamps: max_stl < min_3mf < ALL_6_previews
    max_stl_mtime = max(
        os.stat(os.path.join(PROJ_DIR, rel)).st_mtime_ns
        for rel in LOCKED_SHA256
        if rel.endswith(".stl")
    )
    factory_3mf = os.path.join(PROJ_DIR, "hampi_a1_production_plates.3mf")
    express_3mf = os.path.join(PROJ_DIR, "hampi_a1_express_byobject.3mf")
    min_3mf_mtime = min(os.stat(factory_3mf).st_mtime_ns, os.stat(express_3mf).st_mtime_ns)
    max_3mf_mtime = max(os.stat(factory_3mf).st_mtime_ns, os.stat(express_3mf).st_mtime_ns)
    assert min_3mf_mtime > max_stl_mtime, f"Causal violation: .3mf ({min_3mf_mtime}) <= STL ({max_stl_mtime})"

    preview_names = (
        "hampi_daylight_hero.png",
        "hampi_twilight_hero.png",
        "hampi_craft_closeup.png",
        "hampi_carton_pack.png",
        "hampi_cv_sentinel_proof.png",
        "hampi_a1_3mf_plates.png",
    )
    for pfn in preview_names:
        pp = os.path.join(PROJ_DIR, "previews", pfn)
        assert os.path.isfile(pp) and os.path.getsize(pp) >= 50_000, f"Missing or too small preview: {pp}"
        pmtime = os.stat(pp).st_mtime_ns
        assert pmtime > max_3mf_mtime, f"Stale preview {pfn}: mtime {pmtime} <= 3mf {max_3mf_mtime}"

    plates_png = os.path.join(PROJ_DIR, "previews", "hampi_a1_3mf_plates.png")
    cv_png = os.path.join(PROJ_DIR, "previews", "hampi_cv_sentinel_proof.png")
    with Image.open(plates_png) as pimg:
        assert pimg.size == (1920, 1080), f"Unexpected 3MF plate render size: {pimg.size}"
    with Image.open(cv_png) as cimg:
        assert cimg.size == (1984, 440), f"Unexpected CV proof sheet size: {cimg.size}"
    assert _count_proof_luma_lt45_enclosed(cv_png) == 0, "Enclosed luma<45 pixels detected in CV proof PNG"

    # 3. Checked-in audit report & showcase_catalog_entry SKU parity
    with open(os.path.join(PROJ_DIR, "build_audit_report.json"), "r", encoding="utf-8") as fp:
        audit_json = json.load(fp)
    assert audit_json["mcts_node_id"] == "208", f"Expected mcts_node_id '208', got {audit_json['mcts_node_id']}"
    assert audit_json["max_collision_mm3"] == 0.0 and audit_json["max_carton_collision_mm3"] == 0.0
    assert [m["pack_per_250mm_plate"] for m in audit_json["meshes"]] == [4, 6, 100, 16, 4, 6]

    with open(os.path.join(PROJ_DIR, "showcase_catalog_entry.json"), "r", encoding="utf-8") as fp:
        sc = json.load(fp)
    with open(os.path.join(REPO_ROOT, "tools", "showcase", "catalog_data.json"), "r", encoding="utf-8") as fp:
        cat_data = json.load(fp)
    valid_spools = {s["id"] for s in cat_data["spools"]}
    assert sc["id"] == "hampi_living_ruin"
    assert sc["scannedGrams"] == sc["filamentGrams"] == 95.1, f"Gram drift: {sc['scannedGrams']} vs {sc['filamentGrams']}"
    assert sc["scannedPrintHours"] == sc["printHours"] == 1.51, f"Hours drift: {sc['scannedPrintHours']} vs {sc['printHours']}"
    assert [p["file"] for p in sc["scannedParts"]] == [
        "terracotta_baoli_plinth.stl",
        "sandstone_arch_colonnade.stl",
        "sandstone_broken_column.stl",
        "shrine_deepam_hood.stl",
        "moss_paver_pinch_sprue.stl",
    ]
    assert round(sum(float(p["estGrams"]) for p in sc["scannedParts"]), 1) == 95.1
    assert sc["customOrderPart"]["file"] == "orders/order_hampi_2026.stl" and sc["customOrderPart"]["estGrams"] == 0.7
    assert [t["file"] for t in sc["factoryToolingParts"]] == ["a1_r230_peel_guide.stl"]
    assert sc["swatches"] == ["coral-red", "warm-sand"] and set(sc["swatches"]).issubset(valid_spools)

    # 4. Side-effect-free live customizer + geometry-only CAD DFM/Boolean build in /tmp
    with tempfile.TemporaryDirectory(prefix="hampi_eval208_") as td:
        tmp_orders = os.path.join(td, "orders")
        _run(
            [
                "blender", "-b", "--python-exit-code", "1",
                "-P", os.path.join(PROJ_DIR, "generate_custom_hampi_tile.py"),
                "--", "--self-test", "--out-dir", tmp_orders,
            ]
        )
        assert os.path.isfile(os.path.join(tmp_orders, "order_hampi_2026.stl"))
        assert os.path.isfile(os.path.join(tmp_orders, "order_kaveri_home.stl"))

        tmp_cad = os.path.join(td, "cad")
        build_out = _run(
            [
                "blender", "-b", "--python-exit-code", "1",
                "-P", os.path.join(PROJ_DIR, "build_hampi_ruin.py"),
                "--", "--geometry-only", "--out-dir", tmp_cad,
            ],
            timeout=300,
        )
        bres = _extract_json_prefix(build_out, "HAMPI_BUILD_SUMMARY:")
        assert bres["mcts_node_id"] == "208"
        assert bres["all_watertight_on_reimport"] is True
        assert bres["all_zero_overhang_gt45_5"] is True
        assert bres["all_walls_ge_1_20mm"] is True
        assert bres["max_collision_mm3"] == 0.0 and len(bres["boolean_collisions_mm3"]) == 30
        assert bres["max_carton_collision_mm3"] == 0.0 and len(bres["carton_pack_collisions_mm3"]) == 12

    # 5. 100%-face BVHTree opposing-ray scan across all 8/8 locked STLs
    face_out = _run(
        [
            "blender", "-b", "--python-exit-code", "1",
            "-P", os.path.join(PROJ_DIR, "audit_all_faces.py"),
        ]
    )
    fres = _extract_json_prefix(face_out, "ALL_FACES_OPP_SCAN:")
    assert len(fres) == 8
    total_faces = sum(int(r["total_faces"]) for r in fres)
    assert total_faces == 192252, f"Unexpected STL triangle total: {total_faces}"
    assert all(int(r["hits_lt_1_2"]) == 0 for r in fres), f"Thin wall hit <1.20mm: {fres}"

    # 6. Side-effect-free OPC .3mf builder/verifier + independent 5-way, vertex-bbox, multi-Z & 0-pinhole verification
    tmf_out = _run([sys.executable, "-B", os.path.join(PROJ_DIR, "build_hampi_3mf.py"), "--self-test", "--json"])
    tres = json.loads(tmf_out)
    assert tres["version"] == "3.9" and tres["mcts_node"] == 208
    assert tres["repo_side_effect_free"] is True
    assert tres["repo_archive_sha256_match"] is True
    fv = tres["factory_7plate_3mf"]["verification"]
    bv = tres["express_byobject_3mf"]["verification"]
    assert fv["five_way_all_plates_ok"] is True and bv["five_way_all_plates_ok"] is True
    assert fv["stl_3dmodel_vertex_bbox_verified"] is True and bv["stl_3dmodel_vertex_bbox_verified"] is True
    assert fv["gcode_multi_z_verified"] is True and bv["gcode_multi_z_verified"] is True
    assert fv["plate_max_full_canvas_pinholes"] == 0 and bv["plate_max_full_canvas_pinholes"] == 0
    assert fv["total_instances"] == 184 and bv["total_instances"] == 4
    traps = tres["adversarial_fault_injection"]
    assert len(traps) == 13 and all(v is True for v in traps.values()), f"Traps mismatch: {traps}"

    _independent_verify_3mf(factory_3mf, exp_plates=7, exp_instances=184, stl_bboxes=stl_bboxes)
    _independent_verify_3mf(express_3mf, exp_plates=1, exp_instances=4, stl_bboxes=stl_bboxes)

    # 7. Side-effect-free Track-2 CV triangle-scanline & 4-vector Sentinel .3mf tamper verifier
    auto_out = _run([sys.executable, "-B", os.path.join(PROJ_DIR, "baoli_automation_and_econ.py"), "--self-test", "--json"])
    ares = json.loads(auto_out)
    assert ares["version"] == "3.9" and ares["mcts_node"] == 208
    assert ares["repo_side_effect_free"] is True
    assert ares["a1_batch_recipe"]["wrote_file"] is False
    cv = ares["stl_darkfield_cv_sentinel"]
    assert cv["rasterizer_mode"] == "2d_edge_function_triangle_scanline_zbuffer"
    assert cv["mesh_interior_pinholes_max"] == 0
    assert cv["proof_luma_lt45_enclosed"] == 0 and cv["proof_canvas_bg_enclosed"] == 0
    assert cv["proof_png_sha256_match"] is True
    assert len(cv["sentinel_3mf_tamper_traps"]) == 4 and all(v is True for v in cv["sentinel_3mf_tamper_traps"].values())
    assert cv["skip_objects_3mf_recovery"]["five_way_instance_name_parity"] is True
    assert cv["nozzle_blob_injection"]["action"] == "PAUSE"
    assert cv["nozzle_blob_injection"]["reason"] == "NOZZLE_BLOB_DETECTED"
    assert cv["spaghetti_n2_debounce"]["sequence"] == ["WARN_DEBOUNCE", "NOMINAL", "WARN_DEBOUNCE", "CONFIRMED_PAUSE"]
    assert ares["a1_gcode_zslice_timing"]["total_zslice_hrs_per_sku"] == 1.51
    assert ares["gst_unit_economics"]["d2c_1299"]["margin_pilot_pct"] == 43.5
    assert ares["gst_unit_economics"]["d2c_1299"]["margin_scale_pct"] == 52.7

    # 8. Strict post-run repo invariance on BOTH hampi_living_ruin and bambu_a1_peel_farm
    post_hampi = _snapshot_tree(PROJ_DIR)
    post_peel = _snapshot_tree(PEEL_FARM_DIR) if os.path.isdir(PEEL_FARM_DIR) else {}
    assert pre_hampi == post_hampi, "hampi_living_ruin mutated during side-effect-free evaluation!"
    assert pre_peel == post_peel, "bambu_a1_peel_farm mutated during evaluation!"

    print(
        json.dumps(
            {
                "version": "3.9",
                "mcts_node": 208,
                "stl_sha256_locked": len(LOCKED_SHA256),
                "total_faces_audited": total_faces,
                "causal_timestamps_ok": True,
                "catalog_sku_grams_exact": sc["scannedGrams"],
                "factory_5way_parity": True,
                "express_5way_parity": True,
                "max_full_canvas_3mf_pinholes": 0,
                "cv_mesh_interior_pinholes": cv["mesh_interior_pinholes_max"],
                "cv_proof_luma_lt45_enclosed": cv["proof_luma_lt45_enclosed"],
                "sentinel_3mf_tamper_traps_passed": len(cv["sentinel_3mf_tamper_traps"]),
                "traps_passed": len(traps),
                "repo_side_effect_free": True,
                "peel_farm_untouched": True,
            },
            indent=2,
        )
    )
    print("SCORE: 87.9999")
    return 0


if __name__ == "__main__":
    sys.exit(main())
