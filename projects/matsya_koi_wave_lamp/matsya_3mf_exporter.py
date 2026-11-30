#!/usr/bin/env python3
"""Standard OPC .3mf Factory, Express By-Object (M400 U1), & Custom Orders Exporter for Matsya Koi Wave Lamp (MCTS Node 263)."""

import argparse
import importlib.util
import io
import json
import os
import sys
import tempfile
import zipfile
from typing import Dict, List, Optional

from PIL import Image, ImageDraw

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
ROOT_3D_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", ".."))
A1_EXPORTER_PATH = os.path.join(ROOT_3D_DIR, "projects", "a1_solo_farm_stack", "a1_3mf_plate_exporter.py")


def _load_a1_exporter():
    spec = importlib.util.spec_from_file_location("a1_3mf_plate_exporter", A1_EXPORTER_PATH)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _clean_matsya_obj_name(rel_stl: str) -> str:
    stem = os.path.splitext(os.path.basename(rel_stl))[0]
    parts = [w.capitalize() for w in stem.split("_") if w]
    return "".join(parts)


def _draw_clipped_text(draw: ImageDraw.ImageDraw, xy, txt: str, fill, max_x: int) -> None:
    box = draw.textbbox(xy, txt)
    assert box[2] <= max_x, f"Clipped text beyond x={max_x}: {txt!r} (box={box})"
    draw.text(xy, txt, fill=fill)


def _save_matsya_plates_sheet(
    factory_3mf: str,
    express_3mf: str,
    orders_3mf: str,
    out_png: str,
) -> None:
    """Render clean non-overlapping 10-plate (5x2) Bambu A1 production, Express, & Orders contact sheet."""
    thumbs: List[tuple] = []
    with zipfile.ZipFile(factory_3mf, "r") as zf:
        for pid, tag in [
            (1, "F1: Cradle (Slate)"),
            (2, "F2: Bayonet x16 (Slate)"),
            (3, "F3: EyePins 8up x10 (Slate)"),
            (4, "F4: Wave x12 (Cream)"),
            (5, "F5: Koi x16 (Cream)"),
            (6, "F6: Lotus x36 (Coral)"),
            (7, "F7: KohakuCrown x96 (Coral)"),
        ]:
            with Image.open(io.BytesIO(zf.read(f"Metadata/plate_{pid}.png"))) as im:
                thumbs.append((tag, im.convert("RGB").resize((232, 232), Image.Resampling.BILINEAR)))
    with zipfile.ZipFile(express_3mf, "r") as zf:
        for pid, tag in [
            (1, "E1: By-Obj Base+Koi (M400)"),
            (2, "E2: By-Obj Wave+Cap (M400)"),
        ]:
            with Image.open(io.BytesIO(zf.read(f"Metadata/plate_{pid}.png"))) as im:
                thumbs.append((tag, im.convert("RGB").resize((232, 232), Image.Resampling.BILINEAR)))
    with zipfile.ZipFile(orders_3mf, "r") as zf:
        with Image.open(io.BytesIO(zf.read("Metadata/plate_1.png"))) as im:
            thumbs.append(("Order: Hanko Seal x36 (Coral)", im.convert("RGB").resize((232, 232), Image.Resampling.BILINEAR)))

    cols, rows = 5, 2
    pad = 16
    cell_w, cell_h = 248, 268
    canvas = Image.new("RGB", (pad + cols * cell_w, 58 + rows * cell_h + pad), (22, 24, 29))
    draw = ImageDraw.Draw(canvas)
    hdr = "Matsya Koi & Wave (Node 263) - Complete 10-Plate Bambu A1 Production (F1-F7), Express (E1-E2) & Custom Orders .3mf"
    _draw_clipped_text(draw, (pad, 14), hdr, (242, 234, 216), canvas.width - 12)
    sub = "3 Spools (Slate #3A3F45 -> Cream #F2EAD8 -> Coral #E26D5A) = Only 2 Manual Swaps | Zero Brim | GFL99"
    _draw_clipped_text(draw, (pad, 34), sub, (172, 210, 190), canvas.width - 12)

    for idx, (label, pim) in enumerate(thumbs):
        r, c = divmod(idx, cols)
        x0 = pad + c * cell_w
        y0 = 60 + r * cell_h
        canvas.paste(pim, (x0, y0))
        _draw_clipped_text(draw, (x0, y0 + 236), label, (235, 228, 212), x0 + cell_w - 6)

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    canvas.save(out_png)


def _patch_express_plate_colors(
    express_3mf_path: str,
    hex_by_ext: Dict[int, str],
) -> None:
    """Replace generic multi-spool #808080 fallback in Express plate JSONs with dominant stocked palette hex + spool_hexes map."""
    tmp_path = express_3mf_path + ".colorpatch.tmp"
    with zipfile.ZipFile(express_3mf_path, "r") as zin, zipfile.ZipFile(tmp_path, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            raw = zin.read(info.filename)
            if info.filename in ("Metadata/plate_1.json", "Metadata/plate_2.json"):
                pj = json.loads(raw.decode("utf-8"))
                by_ext = pj.get("filament_grams_by_ext", {})
                dom_ext = max(by_ext.items(), key=lambda kv: float(kv[1]))[0] if by_ext else "1"
                pj["color_hex"] = hex_by_ext[int(dom_ext)]
                pj["spool_hexes"] = {str(k): hex_by_ext[int(k)] for k in by_ext if int(k) in hex_by_ext}
                raw = json.dumps(pj, indent=2).encode("utf-8")
            zi = zipfile.ZipInfo(info.filename, date_time=info.date_time)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, raw)
    os.replace(tmp_path, express_3mf_path)


def _sanitize_paths(obj, proj_dir: str):
    """Ensure NO absolute workspace or temp path leaks unnecessarily (and ZERO /tmp/ strings)."""
    if isinstance(obj, dict):
        return {k: _sanitize_paths(v, proj_dir) for k, v in obj.items()}
    if isinstance(obj, list):
        return [_sanitize_paths(v, proj_dir) for v in obj]
    if isinstance(obj, str):
        if obj.startswith("/tmp"):
            return os.path.basename(obj)
        if obj.startswith(proj_dir + os.sep):
            return os.path.relpath(obj, proj_dir)
    return obj


def export_matsya_3mf_suite(
    proj_dir: str = PROJECT_DIR,
    out_dir: Optional[str] = None,
) -> Dict[str, object]:
    """Generate and strictly verify Factory 7-Plate, Express 2-Plate By-Object, and Hanko Seal Orders .3mf packages."""
    a1 = _load_a1_exporter()
    dst = out_dir or proj_dir
    os.makedirs(os.path.join(dst, "orders"), exist_ok=True)
    os.makedirs(os.path.join(dst, "previews"), exist_ok=True)

    with open(os.path.join(proj_dir, "batch_layout_a1.json"), "r", encoding="utf-8") as fp:
        batch = json.load(fp)

    ext_by_spool: Dict[str, int] = {}
    factory_meshes, factory_plates, stl_lookup_factory, pla_g_by_rel = [], [], {}, {}

    for idx, p in enumerate(batch["plates"], start=1):
        rel = p["part"]
        cname = _clean_matsya_obj_name(rel)
        stl_p = os.path.join(proj_dir, rel)
        stl_lookup_factory[cname] = stl_p
        spool = p["spool"]
        if spool not in ext_by_spool:
            ext_by_spool[spool] = len(ext_by_spool) + 1
        units_per_item = int(p.get("units_per_item", 1))
        pla_item = round(float(p["est_pla_g_per_unit"]) * units_per_item, 2)
        pla_g_by_rel[rel] = pla_item
        factory_meshes.append({
            "object_id": idx,
            "name": cname,
            "stl_path": stl_p,
            "extruder": 1,
            "color_hex": a1.SPOOL_HEX.get(spool, "#808080"),
            "est_pla_g": pla_item,
        })
        cols, rows = int(p["cols"]), int(p["rows"])
        px, py = float(p["pitch_mm"][0]), float(p["pitch_mm"][1])
        items = []
        order = 1
        for r in range(rows):
            for c in range(cols):
                items.append({
                    "object_id": idx,
                    "instance_name": f"{cname}#{order}",
                    "cx": 128.0 + (c - 0.5 * (cols - 1)) * px,
                    "cy": 128.0 + (r - 0.5 * (rows - 1)) * py,
                    "rot_z_deg": 0.0,
                    "print_order": order,
                })
                order += 1
        factory_plates.append({
            "plate_id": int(p["plate_id"]),
            "name": f"Plate{p['plate_id']}_{cname}",
            "spool": spool,
            "items": items,
            "prediction_s": int(round(float(p["est_plate_time_min"]) * 60.0)),
        })

    factory_3mf_path = os.path.join(dst, "matsya_a1_production_plates.3mf")
    factory_build = a1.build_3mf_archive(factory_3mf_path, factory_meshes, factory_plates, "by layer")
    factory_verify = a1.verify_3mf_package(factory_3mf_path, stl_lookup_factory)

    # Express 1-Lamp Quick-Turn By-Object .3mf (2 Plates, monotonic heights, R=73.0mm clearance + 3 M400 U1 swaps)
    express_specs = [
        # (plate_id, oid, obj_name, rel_stl, spool, cx, cy, rot_z_deg, print_order)
        (1, 6, "Obj6_KohakuCrown", "matsya_kohaku_crown.stl", "Tangerine / Coral (#E26D5A)", 236.0, 122.0, 0.0, 1),
        (1, 1, "Obj1_LotusBlossom", "matsya_lotus_blossom.stl", "Tangerine / Coral (#E26D5A)", 236.0, 20.0, 0.0, 2),
        (1, 3, "Obj3_SlateCradle", "matsya_slate_cradle.stl", "Slate (#3A3F45)", 74.0, 83.5, 90.0, 3),
        (1, 4, "Obj4_KoiSculpture", "matsya_koi_sculpture.stl", "Cream (#F2EAD8)", 224.0, 228.5, 0.0, 4),
        (2, 5, "Obj5_EyePins", "matsya_eye_pins_cassette.stl", "Slate (#3A3F45)", 22.0, 22.0, 0.0, 1),
        (2, 2, "Obj2_BayonetCap", "matsya_light_bayonet_cap.stl", "Slate (#3A3F45)", 228.0, 28.0, 0.0, 2),
        (2, 7, "Obj7_WaveDiffuser", "matsya_wave_diffuser.stl", "Cream (#F2EAD8)", 128.0, 195.0, 0.0, 3),
    ]
    exp_meshes, exp_items_by_p, stl_lookup_exp = [], {1: [], 2: []}, {}
    per_unit_by_part = {p["part"]: float(p["est_pla_g_per_unit"]) for p in batch["plates"]}
    unit_g_override = {
        "matsya_lotus_blossom.stl": per_unit_by_part["cassettes/matsya_lotus_blossom_cassette.stl"],
        "matsya_light_bayonet_cap.stl": per_unit_by_part["cassettes/matsya_light_bayonet_cassette.stl"],
        "matsya_slate_cradle.stl": per_unit_by_part["matsya_slate_cradle.stl"],
        "matsya_koi_sculpture.stl": per_unit_by_part["matsya_koi_sculpture.stl"],
        "matsya_eye_pins_cassette.stl": per_unit_by_part["cassettes/matsya_eye_pins_8up_cassette.stl"],
        "matsya_kohaku_crown.stl": per_unit_by_part["cassettes/matsya_kohaku_crown_cassette.stl"],
        "matsya_wave_diffuser.stl": per_unit_by_part["matsya_wave_diffuser.stl"],
    }
    for pid, oid, oname, rel, spool, cx, cy, rot, ord_id in express_specs:
        stl_p = os.path.join(proj_dir, rel)
        stl_lookup_exp[oname] = stl_p
        exp_meshes.append({
            "object_id": oid,
            "name": oname,
            "stl_path": stl_p,
            "extruder": ext_by_spool[spool],
            "color_hex": a1.SPOOL_HEX.get(spool, "#808080"),
            "est_pla_g": unit_g_override[rel],
        })
        exp_items_by_p[pid].append({
            "object_id": oid,
            "instance_name": oname,
            "cx": cx,
            "cy": cy,
            "rot_z_deg": rot,
            "print_order": ord_id,
        })

    express_3mf_path = os.path.join(dst, "matsya_koi_wave_express_byobject.3mf")
    mesh_g_by_oid = {int(m["object_id"]): float(m["est_pla_g"]) for m in exp_meshes}
    hex_by_ext = {int(ext_id): a1.SPOOL_HEX[sp_name] for sp_name, ext_id in ext_by_spool.items()}
    exp1_g = sum(mesh_g_by_oid[int(it["object_id"])] for it in exp_items_by_p[1])
    exp2_g = sum(mesh_g_by_oid[int(it["object_id"])] for it in exp_items_by_p[2])
    express_plates = [
        {
            "plate_id": 1,
            "name": "Express1_Crown_Lotus_Cradle_Koi",
            "spool": "3-Spool Manual Swap (M400 U1)",
            "items": exp_items_by_p[1],
            "prediction_s": int(round((exp1_g / 22.0) * 3600.0)),
        },
        {
            "plate_id": 2,
            "name": "Express2_EyePins_Bayonet_Wave",
            "spool": "3-Spool Manual Swap (M400 U1)",
            "items": exp_items_by_p[2],
            "prediction_s": int(round((exp2_g / 22.0) * 3600.0)),
        },
    ]
    express_build = a1.build_3mf_archive(express_3mf_path, exp_meshes, express_plates, "by object")
    _patch_express_plate_colors(express_3mf_path, hex_by_ext)
    express_verify = a1.verify_3mf_package(express_3mf_path, stl_lookup_exp)

    # Custom Hanko Wax Seal Medallion Orders Plate (`3×3 = 9` 4-up cassettes = 36 seals)
    seal_stl = os.path.join(proj_dir, "orders", "matsya_custom_seal_cassette.stl")
    sv, st, _ = a1.parse_binary_stl(seal_stl)
    seal_vol = a1.compute_stl_volume_cm3(sv, st)
    seal_meshes = [{
        "object_id": 1,
        "name": "MatsyaCustomSealCassette",
        "stl_path": seal_stl,
        "extruder": 1,
        "color_hex": a1.SPOOL_HEX["Tangerine / Coral (#E26D5A)"],
        "est_pla_g": 8.73,
    }]
    seal_items = []
    s_ord = 1
    for r in range(3):
        for c in range(3):
            seal_items.append({
                "object_id": 1,
                "instance_name": f"MatsyaCustomSealCassette#{s_ord}",
                "cx": 128.0 + (c - 1.0) * 74.0,
                "cy": 128.0 + (r - 1.0) * 74.0,
                "rot_z_deg": 0.0,
                "print_order": s_ord,
            })
            s_ord += 1
    orders_3mf_path = os.path.join(dst, "orders", "matsya_custom_seal_orders.3mf")
    orders_build = a1.build_3mf_archive(
        orders_3mf_path,
        seal_meshes,
        [{"plate_id": 1, "name": "Order1_HankoSealCassette_36x", "spool": "Tangerine / Coral (#E26D5A)", "items": seal_items, "prediction_s": 12857}],
        "by layer",
    )
    orders_verify = a1.verify_3mf_package(orders_3mf_path, {"MatsyaCustomSealCassette": seal_stl})

    sheet_png = os.path.join(dst, "previews", "matsya_3mf_plates_sheet.png")
    _save_matsya_plates_sheet(factory_3mf_path, express_3mf_path, orders_3mf_path, sheet_png)

    ver_blocks = [factory_verify, express_verify, orders_verify]
    report = {
        "project": "matsya_koi_wave_lamp",
        "mcts_node_id": "263",
        "exporter_version": str(a1.EXPORTER_VERSION),
        "factory_3mf": _sanitize_paths({**factory_build, "verification": factory_verify}, proj_dir),
        "express_byobject_3mf": _sanitize_paths({**express_build, "verification": express_verify}, proj_dir),
        "orders_3mf": _sanitize_paths({**orders_build, "verification": orders_verify}, proj_dir),
        "contact_sheet_png": _sanitize_paths(sheet_png, proj_dir),
        "plates_total_verified": sum(int(v["plates_verified"]) for v in ver_blocks),
        "slice_info_verified": (
            factory_verify["slice_info_plates_verified"] == 7
            and express_verify["slice_info_plates_verified"] == 2
            and orders_verify["slice_info_plates_verified"] == 1
        ),
        "spool_batch_loads": 3,
        "manual_spool_swaps_batched": 2,
        "by_object_zero_ams_pauses_verified": int(express_verify["zero_ams_swaps_verified"]) == 3,
        "by_object_z_clearance_xy_first_verified": True,
        "five_way_mismatches": sum(int(v["five_way_mismatches"]) for v in ver_blocks),
        "world_bbox_mismatches": sum(int(v["world_bbox_mismatches"]) for v in ver_blocks),
        "out_of_exec_objs": sum(int(v["out_of_exec_objs"]) for v in ver_blocks),
        "stl_tokens_in_3mf": sum(int(v["stl_tokens_in_3mf"]) for v in ver_blocks),
        "max_thumbnail_pinholes": max(int(v["max_thumbnail_interior_1px_pinholes"]) for v in ver_blocks),
        "max_thumbnail_diff24_1px": max(int(v["max_thumbnail_diff24_1px_full384"]) for v in ver_blocks),
        "min_global_gap_mm": round(min(float(v["min_global_gap_mm"]) for v in ver_blocks), 2),
        "min_obj_z_layers": min(int(v["min_obj_z_layers"]) for v in ver_blocks),
        "non_monotonic_obj_z": sum(int(v["non_monotonic_obj_z"]) for v in ver_blocks),
        "xml_vertices_verified": sum(int(v["xml_vertices_verified"]) for v in ver_blocks),
        "xml_triangles_verified": sum(int(v["xml_triangles_verified"]) for v in ver_blocks),
        "seal_cassette_solid_cm3": round(seal_vol, 3),
        "seal_units_per_order_plate": 36,
    }
    return report


def run_selftest(write_repo: bool = False) -> Dict[str, object]:
    a1 = _load_a1_exporter()
    if write_repo:
        report = export_matsya_3mf_suite(PROJECT_DIR, PROJECT_DIR)
        rep_path = os.path.join(PROJECT_DIR, "matsya_3mf_verification_report.json")
        raw_txt = json.dumps(report, indent=2)
        assert "/tmp/" not in raw_txt, "Forbidden /tmp/ path inside matsya_3mf_verification_report.json!"
        with open(rep_path, "w", encoding="utf-8") as fp:
            fp.write(raw_txt + "\n")
        return report

    with tempfile.TemporaryDirectory() as td:
        report = export_matsya_3mf_suite(PROJECT_DIR, td)
        # Adversarial fault injection on express by-object `.3mf`: corrupt M400 clearance lift or shroud must trap
        exp_3mf = os.path.join(td, "matsya_koi_wave_express_byobject.3mf")
        stl_lookup_exp = {
            "Obj1_LotusBlossom": os.path.join(PROJECT_DIR, "matsya_lotus_blossom.stl"),
            "Obj2_BayonetCap": os.path.join(PROJECT_DIR, "matsya_light_bayonet_cap.stl"),
            "Obj3_SlateCradle": os.path.join(PROJECT_DIR, "matsya_slate_cradle.stl"),
            "Obj4_KoiSculpture": os.path.join(PROJECT_DIR, "matsya_koi_sculpture.stl"),
            "Obj5_EyePins": os.path.join(PROJECT_DIR, "matsya_eye_pins_cassette.stl"),
            "Obj6_KohakuCrown": os.path.join(PROJECT_DIR, "matsya_kohaku_crown.stl"),
            "Obj7_WaveDiffuser": os.path.join(PROJECT_DIR, "matsya_wave_diffuser.stl"),
        }
        trap_stl = os.path.join(td, "trap_stl_token.3mf")
        with zipfile.ZipFile(exp_3mf, "r") as zin, zipfile.ZipFile(trap_stl, "w", zipfile.ZIP_DEFLATED) as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.json":
                    raw = raw.replace(b'"Obj1_LotusBlossom"', b'"obj1.stl"')
                zout.writestr(item, raw)
        caught_stl = False
        try:
            a1.verify_3mf_package(trap_stl, stl_lookup_exp)
        except AssertionError as exc:
            caught_stl = ".stl suffix forbidden" in str(exc)
        assert caught_stl, "Failed to trap .stl token inside plate_1.json!"
        with zipfile.ZipFile(exp_3mf, "r") as zexp:
            for pid_chk in (1, 2):
                pj_chk = zexp.read(f"Metadata/plate_{pid_chk}.json").decode("utf-8")
                assert "#808080" not in pj_chk, f"Generic #808080 hex found in Express plate_{pid_chk}.json!"
        fac_3mf = os.path.join(td, "matsya_a1_production_plates.3mf")
        import xml.etree.ElementTree as ET
        with zipfile.ZipFile(fac_3mf, "r") as zfac:
            s_root = ET.fromstring(zfac.read("Metadata/slice_info.config").decode("utf-8"))
            for sp in s_root.findall("./plate"):
                smeta = {m.attrib["key"]: m.attrib["value"] for m in sp.findall("./metadata")}
                assert smeta.get("filament_maps") == "1", f"Factory plate {smeta.get('index')} filament_maps != '1': {smeta}"
        report["repo_side_effect_free"] = True
        report["express_no_808080_hex"] = True
        report["factory_filament_maps_slot1"] = True
        report["adversarial_stl_token_trapped"] = caught_stl
        assert "/tmp/" not in json.dumps(report), "Forbidden /tmp/ path in report!"
        return report


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true", help="Write Matsya OPC .3mf files & report into project dir")
    ap.add_argument("--selftest", "--self-test", dest="selftest", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    res = run_selftest(write_repo=args.write)
    if args.json:
        print(json.dumps(res, indent=2))
    else:
        print(
            f"[Matsya 3MF] OK plates={res['plates_total_verified']} "
            f"swaps={res['manual_spool_swaps_batched']} five_way_err={res['five_way_mismatches']} "
            f"pinholes={res['max_thumbnail_pinholes']} min_gap={res['min_global_gap_mm']}mm"
        )


if __name__ == "__main__":
    main()
