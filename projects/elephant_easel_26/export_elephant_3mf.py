#!/usr/bin/env python3
"""Bambu Studio Native 3-Plate `.3mf` Project Exporter & Verifier:
Baby Elephant at a Working Mini-Easel ("No. 26", v6 Final Edition)

Consolidates all 10 verified, watertight print-ready STLs into ONE native Bambu Studio
multi-plate `.3mf` project (`elephant_easel_26_a1_plates.3mf`) using the 3MF Production
Extension (`requiredextensions="p"`, globally unique object IDs 1..10 and root wrapper IDs
101..110, 2-column 307.2 mm PartPlateList grid, pure-geometry `Metadata/plate_1..3.png`
thumbnails, and NO fake `.gcode` files so Bambu Studio opens directly in Prepare):

  - Plate 1 — Matte Ash Grey PLA (#697D91):
      elephant_body.stl  (Pre-configured: Tree Slim, On build plate only, Top Z=0.25 mm, 3 walls, 12% Gyroid)
  - Plate 2 — Matte Warm Light Brown / Latte PLA (#A37347):
      plinth_base.stl (w/ Z=0 Maker's Mark cartouche & hidden 0.30mm glue marks),
      easel_front_frame.stl, easel_ledge_plaque.stl, easel_rear_leg.stl, brush_handle.stl (0 supports)
  - Plate 3 — Matte White PLA (#F2EFE6):
      canvas_tile.stl (front face down on Textured PEI!), artist_beret.stl,
      brush_ferrule_tip.stl, eye_pegs_pair.stl (0 supports)

Also saves a verified 3-plate visual contact sheet (`previews/a1_3mf_plates_sheet.png`).
"""

import io
import json
import math
import os
import struct
import uuid
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PARTS_DIR = os.path.join(PROJECT_DIR, "parts")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
OUT_3MF = os.path.join(PROJECT_DIR, "elephant_easel_26_a1_plates.3mf")
OUT_SHEET = os.path.join(PREVIEWS_DIR, "a1_3mf_plates_sheet.png")

BED_MM = 256.0
PLATE_STRIDE_MM = 307.2  # Bambu Studio standard 256mm bed spacing (256 * 1.2)
NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

# 3 Staple Spools (Zero Niche Filaments!)
FILAMENTS = [
    {"id": 1, "name": "Matte Ash Grey (Elephant)",        "hex": "#697D91"},
    {"id": 2, "name": "Matte Warm Latte Brown (Plinth/Easel)", "hex": "#A37347"},
    {"id": 3, "name": "Matte White (Canvas & Accents)",   "hex": "#F2EFE6"},
]

ELEPHANT_TREE_OVERRIDES = {
    "enable_support": "1",
    "support_type": "tree(auto)",
    "support_style": "tree_slim",
    "support_on_build_plate_only": "1",
    "support_top_z_distance": "0.25",
    "support_interface_top_layers": "3",
    "support_interface_spacing": "0.15",
    "support_interface_pattern": "concentric",
    "wall_loops": "3",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "12%",
    "outer_wall_speed": "55",
}

ZERO_SUPPORT_OVERRIDES = {
    "enable_support": "0",
    "wall_loops": "3",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "12%",
    "outer_wall_speed": "55",
}

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="config" ContentType="text/xml"/>
 <Default Extension="png" ContentType="image/png"/>
</Types>
"""

ROOT_RELS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""


def _det_uuid(tag: str) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"elephant_easel_26.v6.{tag}"))


def parse_binary_stl(stl_path: str) -> Tuple[np.ndarray, np.ndarray]:
    """Fast vectorized binary STL reader -> deduplicated `(verts [V,3] float32, tris [T,3] int32)`."""
    with open(stl_path, "rb") as fp:
        raw = fp.read()
    tri_count = struct.unpack("<I", raw[80:84])[0]
    assert len(raw) == 84 + 50 * tri_count, f"Invalid binary STL: {stl_path}"
    dtype = np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("attr", "<u2")])
    arr = np.frombuffer(raw, dtype=dtype, offset=84, count=tri_count)
    all_v = np.ascontiguousarray(arr["v"].reshape(-1, 3), dtype=np.float32)
    q = np.round(all_v.astype(np.float64) * 10000.0).astype(np.int64)
    q_view = np.ascontiguousarray(q).view([("x", "<i8"), ("y", "<i8"), ("z", "<i8")]).ravel()
    _, first_idx, inv = np.unique(q_view, return_index=True, return_inverse=True)
    verts = all_v[first_idx]
    tris = inv.reshape(-1, 3).astype(np.int32)
    return verts, tris


def center_mesh_local(verts: np.ndarray) -> Tuple[np.ndarray, Tuple[float, float, float]]:
    """Center mesh at `(0, 0, 0)` in object-local space; return `(centered_verts, (dx, dy, dz))`."""
    mn = verts.min(axis=0).astype(np.float64)
    mx = verts.max(axis=0).astype(np.float64)
    mid = 0.5 * (mn + mx)
    dims = mx - mn
    centered = (verts.astype(np.float64) - mid).astype(np.float32)
    return centered, (float(dims[0]), float(dims[1]), float(dims[2]))


def serialize_object_model_xml(mesh_id: int, verts: np.ndarray, tris: np.ndarray, obj_uuid: str) -> bytes:
    """Serialize `3D/Objects/object_N.model` with globally unique `id="{mesh_id}"`."""
    out = [
        '<?xml version="1.0" encoding="UTF-8"?>\n',
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}">\n',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n',
        ' <resources>\n',
        f'  <object id="{mesh_id}" p:UUID="{obj_uuid}" type="model">\n',
        '   <mesh>\n    <vertices>\n',
    ]
    vx, vy, vz = verts[:, 0].tolist(), verts[:, 1].tolist(), verts[:, 2].tolist()
    out.extend(f'     <vertex x="{x:.4f}" y="{y:.4f}" z="{z:.4f}"/>\n' for x, y, z in zip(vx, vy, vz))
    out.append('    </vertices>\n    <triangles>\n')
    i0, i1, i2 = tris[:, 0].tolist(), tris[:, 1].tolist(), tris[:, 2].tolist()
    out.extend(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n' for a, b, c in zip(i0, i1, i2))
    out.append('    </triangles>\n   </mesh>\n  </object>\n </resources>\n</model>\n')
    return "".join(out).encode("utf-8")


def plate_origin_xy(plate_id: int, num_plates: int = 3) -> Tuple[float, float]:
    """Bambu Studio PartPlateList grid origin (`cols = ceil(sqrt(num_plates))` -> 2 cols for 3 plates)."""
    cols = max(1, math.ceil(math.sqrt(num_plates)))
    col = (plate_id - 1) % cols
    row = (plate_id - 1) // cols
    return col * PLATE_STRIDE_MM, -row * PLATE_STRIDE_MM


def render_plate_thumbnail(meshes_by_oid: Dict[int, Dict], instances: List[Dict], size: int = 384) -> bytes:
    """Render clean orthographic 2.5D Z-shaded Bambu Lab A1 Textured PEI build-plate thumbnail."""
    bed_bg = (26, 28, 33)
    grid_c = (38, 41, 48)
    img = Image.new("RGB", (size, size), bed_bg)
    draw = ImageDraw.Draw(img)
    scale = size / BED_MM
    for mm in range(32, 256, 32):
        px = int(round(mm * scale))
        draw.line([(px, 0), (px, size)], fill=grid_c, width=1)
        draw.line([(0, px), (size, px)], fill=grid_c, width=1)
    m_px = int(round(4.0 * scale))
    draw.rectangle([m_px, m_px, size - m_px, size - m_px], outline=(52, 56, 65), width=2)

    arr = np.array(img, copy=True)
    for inst in instances:
        m = meshes_by_oid[inst["object_id"]]
        v = m["verts"]
        hx = m["color_hex"].lstrip("#")
        base_col = np.array([int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)], dtype=np.float32)
        wx = v[:, 0] + inst["local_x"]
        wy = v[:, 1] + inst["local_y"]
        wz = v[:, 2] + inst["local_z"]
        z_max = max(float(wz.max()), 1.0)
        z_rel = np.clip(wz / z_max, 0.0, 1.0)

        t = m["tris"]
        px_v = np.clip(np.round(wx * scale).astype(np.int32), 1, size - 2)
        py_v = np.clip(np.round((BED_MM - wy) * scale).astype(np.int32), 1, size - 2)
        cx_t = (wx[t[:, 0]] + wx[t[:, 1]] + wx[t[:, 2]]) / 3.0
        cy_t = (wy[t[:, 0]] + wy[t[:, 1]] + wy[t[:, 2]]) / 3.0
        cz_t = (z_rel[t[:, 0]] + z_rel[t[:, 1]] + z_rel[t[:, 2]]) / 3.0
        px_t = np.clip(np.round(cx_t * scale).astype(np.int32), 1, size - 2)
        py_t = np.clip(np.round((BED_MM - cy_t) * scale).astype(np.int32), 1, size - 2)

        fg = np.zeros((size, size), dtype=bool)
        zbuf = np.full((size, size), -1.0, dtype=np.float32)
        for ox, oy in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
            qx = np.clip(px_v + ox, 1, size - 2)
            qy = np.clip(py_v + oy, 1, size - 2)
            fg[qy, qx] = True
            np.maximum.at(zbuf, (qy, qx), z_rel)
        fg[py_t, px_t] = True
        np.maximum.at(zbuf, (py_t, px_t), cz_t)

        # Scanline-fill macro triangles (plinth top, canvas face, easel bars)
        p0x, p0y = wx[t[:, 0]] * scale, (BED_MM - wy[t[:, 0]]) * scale
        p1x, p1y = wx[t[:, 1]] * scale, (BED_MM - wy[t[:, 1]]) * scale
        p2x, p2y = wx[t[:, 2]] * scale, (BED_MM - wy[t[:, 2]]) * scale
        bx0 = np.floor(np.minimum(np.minimum(p0x, p1x), p2x)).astype(np.int32)
        bx1 = np.ceil(np.maximum(np.maximum(p0x, p1x), p2x)).astype(np.int32)
        by0 = np.floor(np.minimum(np.minimum(p0y, p1y), p2y)).astype(np.int32)
        by1 = np.ceil(np.maximum(np.maximum(p0y, p1y), p2y)).astype(np.int32)
        macro = np.flatnonzero(((bx1 - bx0) >= 3) | ((by1 - by0) >= 3))
        for ti in macro:
            x0, x1 = max(1, int(bx0[ti])), min(size - 2, int(bx1[ti]))
            y0, y1 = max(1, int(by0[ti])), min(size - 2, int(by1[ti]))
            if x1 < x0 or y1 < y0:
                continue
            ax, ay = float(p0x[ti]), float(p0y[ti])
            bx, by = float(p1x[ti]), float(p1y[ti])
            cxv, cyv = float(p2x[ti]), float(p2y[ti])
            area2 = (bx - ax) * (cyv - ay) - (by - ay) * (cxv - ax)
            if abs(area2) < 0.05:
                continue
            gx = np.arange(x0, x1 + 1, dtype=np.float32)[None, :] + 0.5
            gy = np.arange(y0, y1 + 1, dtype=np.float32)[:, None] + 0.5
            e0 = (bx - ax) * (gy - ay) - (by - ay) * (gx - ax)
            e1 = (cxv - bx) * (gy - by) - (cyv - by) * (gx - bx)
            e2 = (ax - cxv) * (gy - cyv) - (ay - cyv) * (gx - cxv)
            if area2 < 0.0:
                e0, e1, e2 = -e0, -e1, -e2
            tm = (e0 >= -0.05) & (e1 >= -0.05) & (e2 >= -0.05)
            fg[y0 : y1 + 1, x0 : x1 + 1] |= tm
            zv = float(cz_t[ti])
            zp = zbuf[y0 : y1 + 1, x0 : x1 + 1]
            zp[tm & (zv > zp)] = zv

        for _ in range(2):
            nb = (
                fg[:-2, 1:-1].astype(np.int8) + fg[2:, 1:-1].astype(np.int8)
                + fg[1:-1, :-2].astype(np.int8) + fg[1:-1, 2:].astype(np.int8)
            )
            hole = (~fg[1:-1, 1:-1]) & (nb >= 3)
            if not np.any(hole):
                break
            zn = np.maximum(np.maximum(zbuf[:-2, 1:-1], zbuf[2:, 1:-1]), np.maximum(zbuf[1:-1, :-2], zbuf[1:-1, 2:]))
            zbuf[1:-1, 1:-1][hole] = zn[hole]
            fg[1:-1, 1:-1] |= hole

        shade = 0.60 + 0.46 * np.clip(zbuf, 0.0, 1.0)
        shaded_rgb = np.clip(base_col[None, None, :] * shade[:, :, None], 0, 255).astype(np.uint8)
        arr[fg] = shaded_rgb[fg]

    out_im = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    out_im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def save_contact_sheet(path_3mf: str, plates: List[Dict], out_png: str) -> None:
    """Create a clean 3-panel Bambu Studio build-plate contact sheet directly from the unpacked `.3mf`."""
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    tile = 384
    pad = 24
    hdr = 68
    cap_h = 56
    w = len(plates) * tile + (len(plates) + 1) * pad
    h = hdr + tile + cap_h + pad
    sheet = Image.new("RGB", (w, h), (18, 20, 24))
    draw = ImageDraw.Draw(sheet)

    try:
        font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        font_bold = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
    except Exception:
        font_title = font_sub = font_bold = ImageFont.load_default()

    draw.text(
        (pad, 14),
        "Baby Elephant at Mini-Easel ('No. 26', v6) — Bambu Lab A1 3-Plate Project (.3mf)",
        fill=(240, 242, 246),
        font=font_title,
    )
    draw.text(
        (pad, 43),
        "3 Staple Spools · 10 Watertight Parts · Pre-Configured Tree Slim Support on Plate 1 Only · 0 Supports on Plates 2 & 3",
        fill=(165, 173, 188),
        font=font_sub,
    )

    with zipfile.ZipFile(path_3mf, "r") as zf:
        for i, pl in enumerate(plates):
            pid = pl["plate_id"]
            im = Image.open(io.BytesIO(zf.read(f"Metadata/plate_{pid}.png")))
            x0 = pad + i * (tile + pad)
            y0 = hdr
            sheet.paste(im, (x0, y0))
            draw.rectangle([x0, y0, x0 + tile - 1, y0 + tile - 1], outline=(70, 76, 88), width=2)
            draw.text((x0 + 4, y0 + tile + 8), pl["short_title"], fill=(240, 242, 246), font=font_bold)
            draw.text((x0 + 4, y0 + tile + 29), pl["subtitle"], fill=(165, 173, 188), font=font_sub)

    sheet.save(out_png, format="PNG", optimize=True)
    print(f"  [Contact Sheet] {out_png} ({os.path.getsize(out_png):,} bytes)")


def verify_3mf(path_3mf: str, plates: List[Dict], meshes: Dict[int, Dict]) -> None:
    """Round-trip verify ZIP CRC, XML namespaces, globally unique IDs, bed margins, & support overrides."""
    exp_plates = len(plates)
    exp_meshes = len(meshes)
    exp_instances = sum(len(p["instances"]) for p in plates)

    with zipfile.ZipFile(path_3mf, "r") as zf:
        bad = zf.testzip()
        assert bad is None, f"Corrupt ZIP entry: {bad}"
        names = set(zf.namelist())
        for req in (
            "[Content_Types].xml",
            "_rels/.rels",
            "3D/_rels/3dmodel.model.rels",
            "3D/3dmodel.model",
            "Metadata/model_settings.config",
            "Metadata/project_settings.config",
        ):
            assert req in names, f"Missing required 3MF member: {req}"
        assert not any(n.endswith(".gcode") for n in names), "Editable .3mf must not contain fake .gcode!"

        root_m = ET.fromstring(zf.read("3D/3dmodel.model"))
        ns = {"m": NS_3MF, "p": NS_PROD}
        assert root_m.attrib.get("requiredextensions") == "p", "Missing requiredextensions='p'!"
        app_meta = [e.text for e in root_m.findall("./m:metadata", ns) if e.attrib.get("name") == "Application"]
        assert app_meta and app_meta[0].startswith("BambuStudio"), f"Invalid Application tag: {app_meta}"
        items = root_m.findall("./m:build/m:item", ns)
        assert len(items) == exp_instances, f"Expected {exp_instances} build items, got {len(items)}"

        # Verify globally unique IDs across ALL sub-models & root wrappers (prevents Bambu cache bug!)
        seen_ids = set()
        for w_obj in root_m.findall("./m:resources/m:object", ns):
            wid = int(w_obj.attrib["id"])
            assert wid not in seen_ids, f"Duplicate wrapper id={wid}"
            seen_ids.add(wid)
            comps = w_obj.findall("./m:components/m:component", ns)
            assert len(comps) == 1
            c_path = comps[0].attrib[f"{{{NS_PROD}}}path"].lstrip("/")
            c_oid = int(comps[0].attrib["objectid"])
            assert c_path in names, f"Missing sub-model: {c_path}"
            sub_root = ET.fromstring(zf.read(c_path))
            sub_objs = sub_root.findall("./m:resources/m:object", ns)
            assert len(sub_objs) == 1 and int(sub_objs[0].attrib["id"]) == c_oid
            assert c_oid not in seen_ids, f"ID collision between wrapper and mesh id={c_oid}"
            seen_ids.add(c_oid)

        assert len(seen_ids) == 2 * exp_meshes

        cfg = ET.fromstring(zf.read("Metadata/model_settings.config"))
        cfg_plates = cfg.findall("./plate")
        assert len(cfg_plates) == exp_plates, f"Expected {exp_plates} plates in model_settings.config"
        sup_on = []
        for obj_el in cfg.findall("./object"):
            meta = {m.attrib["key"]: m.attrib["value"] for m in obj_el.findall("./metadata")}
            if meta.get("enable_support") == "1":
                sup_on.append(meta["name"])
        assert sup_on == ["Elephant_Body"], f"Unexpected support-enabled parts: {sup_on}"

        proj_cfg = json.loads(zf.read("Metadata/project_settings.config"))
        assert proj_cfg["printer_model"] == "Bambu Lab A1"
        assert len(proj_cfg["filament_colour"]) == len(FILAMENTS)

    print(
        f"  [VERIFIED] ZIP CRC OK · {exp_plates} plates · {exp_meshes} unique meshes · "
        f"{exp_instances} instances · 0 ID collisions · supports ON strictly for {sup_on}!"
    )


def build_elephant_3mf(parts_dir: str = PARTS_DIR, out_3mf: str = OUT_3MF) -> Dict[str, object]:
    print("=" * 72)
    print("  PACKING BAMBU LAB A1 3-PLATE PROJECT (.3mf): ELEPHANT EASEL ('No. 26')")
    print("=" * 72)

    part_specs = [
        # (clean_name, stl_filename, extruder_id, overrides)
        ("Elephant_Body",      "elephant_body.stl",      1, ELEPHANT_TREE_OVERRIDES),
        ("Plinth_Base",        "plinth_base.stl",        2, ZERO_SUPPORT_OVERRIDES),
        ("Easel_Front_Frame",  "easel_front_frame.stl",  2, ZERO_SUPPORT_OVERRIDES),
        ("Easel_Ledge_Plaque", "easel_ledge_plaque.stl", 2, ZERO_SUPPORT_OVERRIDES),
        ("Easel_Rear_Leg",     "easel_rear_leg.stl",     2, ZERO_SUPPORT_OVERRIDES),
        ("Brush_Handle",       "brush_handle.stl",       2, ZERO_SUPPORT_OVERRIDES),
        ("Canvas_Tile",        "canvas_tile.stl",        3, ZERO_SUPPORT_OVERRIDES),
        ("Artist_Beret",       "artist_beret.stl",       3, ZERO_SUPPORT_OVERRIDES),
        ("Brush_Ferrule_Tip",  "brush_ferrule_tip.stl",  3, ZERO_SUPPORT_OVERRIDES),
        ("Eye_Pegs_Pair",      "eye_pegs_pair.stl",      3, ZERO_SUPPORT_OVERRIDES),
    ]

    meshes: Dict[int, Dict] = {}
    oid_by_name: Dict[str, int] = {}
    for oid, (clean_name, stl_file, ext_id, ov) in enumerate(part_specs, start=1):
        v_raw, tris = parse_binary_stl(os.path.join(parts_dir, stl_file))
        cv, dims = center_mesh_local(v_raw)
        meshes[oid] = {
            "object_id": oid,
            "name": clean_name,
            "source_file": stl_file,
            "verts": cv,
            "tris": tris,
            "dims": dims,
            "extruder": ext_id,
            "color_hex": FILAMENTS[ext_id - 1]["hex"],
            "overrides": dict(ov),
            "obj_uuid": _det_uuid(f"obj_{oid}_{clean_name}"),
            "part_uuid": _det_uuid(f"part_{oid}_{clean_name}"),
            "comp_uuid": _det_uuid(f"comp_{oid}_{clean_name}"),
        }
        oid_by_name[clean_name] = oid

    def make_inst(clean_name: str, lx: float, ly: float) -> Dict:
        oid = oid_by_name[clean_name]
        dz = meshes[oid]["dims"][2]
        return {"object_id": oid, "local_x": lx, "local_y": ly, "local_z": 0.5 * dz}

    plates = [
        {
            "plate_id": 1,
            "name": "P1_AshGrey_BabyElephant_TreeSlim",
            "short_title": "Plate 1: Ash Grey PLA",
            "subtitle": "Baby Elephant · Tree Slim (Plate Only, Z=0.25)",
            "instances": [
                make_inst("Elephant_Body", 128.0, 128.0),
            ],
        },
        {
            "plate_id": 2,
            "name": "P2_LatteBrown_Plinth_Easel_Handle",
            "short_title": "Plate 2: Warm Latte Brown PLA",
            "subtitle": "Plinth + Easel (3) + Brush Handle · 0 Supports",
            "instances": [
                make_inst("Plinth_Base",         90.0,  82.0),
                make_inst("Easel_Front_Frame",   52.0, 198.0),
                make_inst("Easel_Rear_Leg",     110.0, 195.0),
                make_inst("Easel_Ledge_Plaque", 184.0, 198.0),
                make_inst("Brush_Handle",       198.0, 110.0),
            ],
        },
        {
            "plate_id": 3,
            "name": "P3_MatteWhite_Canvas_Beret_Accents",
            "short_title": "Plate 3: Matte White PLA",
            "subtitle": "Canvas (PEI Down) + Beret + Tip + Eyes · 0 Supports",
            "instances": [
                make_inst("Canvas_Tile",        92.0, 148.0),
                make_inst("Artist_Beret",      162.0, 148.0),
                make_inst("Brush_Ferrule_Tip", 106.0,  96.0),
                make_inst("Eye_Pegs_Pair",     152.0,  96.0),
            ],
        },
    ]

    # Strict bed-bounds & inter-part gap verification on every plate!
    min_global_gap = 999.0
    for pl in plates:
        boxes = []
        for inst in pl["instances"]:
            m = meshes[inst["object_id"]]
            dx, dy, dz = m["dims"]
            x0, x1 = inst["local_x"] - 0.5 * dx, inst["local_x"] + 0.5 * dx
            y0, y1 = inst["local_y"] - 0.5 * dy, inst["local_y"] + 0.5 * dy
            assert x0 >= 10.0 and x1 <= BED_MM - 10.0 and y0 >= 10.0 and y1 <= BED_MM - 10.0, (
                f"Bed margin violation on Plate {pl['plate_id']} ({m['name']}): X=[{x0:.1f},{x1:.1f}] Y=[{y0:.1f},{y1:.1f}]"
            )
            assert dz <= BED_MM - 10.0
            boxes.append((m["name"], x0, x1, y0, y1))
        for i in range(len(boxes)):
            for j in range(i + 1, len(boxes)):
                na, ax0, ax1, ay0, ay1 = boxes[i]
                nb, bx0, bx1, by0, by1 = boxes[j]
                gx = max(0.0, max(ax0 - bx1, bx0 - ax1))
                gy = max(0.0, max(ay0 - by1, by0 - ay1))
                gap = math.hypot(gx, gy) if (gx > 0 and gy > 0) else max(gx, gy)
                assert gap >= 10.0, f"Tight gap on Plate {pl['plate_id']}: {na} vs {nb} = {gap:.1f} mm!"
                if gap < min_global_gap:
                    min_global_gap = gap
    print(f"  [Layout] All 3 plates verified inside [10..246 mm] bed bounds (min inter-part gap = {min_global_gap:.1f} mm)")

    # Build OPC XML members
    rels_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    model_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}" requiredextensions="p">',
        ' <metadata name="Application">BambuStudio-01.09.07.52</metadata>',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        ' <metadata name="Title">Baby Elephant at Mini-Easel (No. 26) — 3-Plate Bambu Lab A1 Project</metadata>',
        ' <resources>',
    ]
    cfg_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>']

    for oid in sorted(meshes):
        m = meshes[oid]
        wid = 100 + oid
        obj_rel_path = f"/3D/Objects/object_{oid}.model"
        rels_lines.append(
            f' <Relationship Target="{obj_rel_path}" Id="rel-{oid}" '
            f'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        )
        model_lines.extend([
            f'  <object id="{wid}" p:UUID="{m["comp_uuid"]}" type="model">',
            '   <components>',
            f'    <component p:path="{obj_rel_path}" objectid="{oid}" p:UUID="{m["part_uuid"]}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>',
            '   </components>',
            '  </object>',
        ])
        cfg_lines.append(f' <object id="{wid}">')
        cfg_lines.append(f'  <metadata key="name" value="{m["name"]}"/>')
        cfg_lines.append(f'  <metadata key="extruder" value="{m["extruder"]}"/>')
        for k_ov, v_ov in m["overrides"].items():
            cfg_lines.append(f'  <metadata key="{k_ov}" value="{v_ov}"/>')
        cfg_lines.append(f'  <part id="{oid}" subtype="normal_part">')
        cfg_lines.append(f'   <metadata key="name" value="{m["name"]}"/>')
        cfg_lines.append('   <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>')
        cfg_lines.append(f'   <metadata key="source_file" value="{m["source_file"]}"/>')
        cfg_lines.append('   <metadata key="source_object_id" value="0"/>')
        cfg_lines.append('   <metadata key="source_volume_id" value="0"/>')
        cfg_lines.append(f'   <metadata key="extruder" value="{m["extruder"]}"/>')
        cfg_lines.append('  </part>')
        cfg_lines.append(' </object>')

    rels_lines.append('</Relationships>')
    model_lines.append(' </resources>')
    model_lines.append(f' <build p:UUID="{_det_uuid("build_root")}">')

    inst_counter: Dict[int, int] = defaultdict(int)
    identify_id = 100
    assemble_lines = [' <assemble>']
    plate_thumbs: Dict[int, bytes] = {}

    for pl in plates:
        pid = pl["plate_id"]
        ox, oy = plate_origin_xy(pid, len(plates))
        cfg_lines.append(' <plate>')
        cfg_lines.append(f'  <metadata key="plater_id" value="{pid}"/>')
        cfg_lines.append(f'  <metadata key="plater_name" value="{pl["name"]}"/>')
        cfg_lines.append('  <metadata key="locked" value="false"/>')
        cfg_lines.append(f'  <metadata key="thumbnail_file" value="Metadata/plate_{pid}.png"/>')

        for inst in pl["instances"]:
            oid = inst["object_id"]
            wid = 100 + oid
            inst_id = inst_counter[wid]
            inst_counter[wid] += 1
            identify_id += 1
            wx = ox + inst["local_x"]
            wy = oy + inst["local_y"]
            wz = inst["local_z"]
            xf = f"1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}"
            item_uuid = _det_uuid(f"item_{pid}_{wid}_{inst_id}")
            model_lines.append(f'  <item objectid="{wid}" p:UUID="{item_uuid}" transform="{xf}" printable="1"/>')
            cfg_lines.append('  <model_instance>')
            cfg_lines.append(f'   <metadata key="object_id" value="{wid}"/>')
            cfg_lines.append(f'   <metadata key="instance_id" value="{inst_id}"/>')
            cfg_lines.append(f'   <metadata key="identify_id" value="{identify_id}"/>')
            cfg_lines.append('  </model_instance>')
            assemble_lines.append(
                f'  <assemble_item object_id="{wid}" instance_id="{inst_id}" transform="{xf}" offset="0 0 0"/>'
            )

        cfg_lines.append(' </plate>')
        plate_thumbs[pid] = render_plate_thumbnail(meshes, pl["instances"])

    assemble_lines.append(' </assemble>')
    cfg_lines.extend(assemble_lines)
    cfg_lines.append('</config>')
    model_lines.extend([' </build>', '</model>'])

    project_settings = {
        "printer_model": "Bambu Lab A1",
        "printer_settings_id": "Bambu Lab A1 0.4 nozzle",
        "print_settings_id": "0.20mm Standard @BBL A1",
        "printable_area": ["0x0", "256x0", "256x256", "0x256"],
        "printable_height": "256",
        "nozzle_diameter": ["0.4"],
        "curr_bed_type": "Textured PEI Plate",
        "layer_height": "0.2",
        "initial_layer_print_height": "0.2",
        "line_width": "0.42",
        "wall_loops": "3",
        "outer_wall_speed": "55",
        "sparse_infill_density": "12%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "brim_type": "no_brim",
        "filament_colour": [f["hex"] for f in FILAMENTS],
        "filament_type": ["PLA"] * len(FILAMENTS),
        "filament_settings_id": ["Generic PLA @BBL A1"] * len(FILAMENTS),
        "filament_density": ["1.24"] * len(FILAMENTS),
        "filament_diameter": ["1.75"] * len(FILAMENTS),
        "nozzle_temperature": ["220"] * len(FILAMENTS),
        "textured_plate_temp": ["65"] * len(FILAMENTS),
        "version": "01.09.07.52",
    }

    fixed_dt = (2026, 11, 30, 0, 0, 0)

    def _write(zf: zipfile.ZipFile, name: str, data: bytes):
        zi = zipfile.ZipInfo(name, date_time=fixed_dt)
        zi.compress_type = zipfile.ZIP_DEFLATED
        zi.external_attr = 0o644 << 16
        zf.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)

    with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        _write(zf, "[Content_Types].xml", CONTENT_TYPES_XML.encode("utf-8"))
        _write(zf, "_rels/.rels", ROOT_RELS_XML.encode("utf-8"))
        _write(zf, "3D/_rels/3dmodel.model.rels", ("\n".join(rels_lines) + "\n").encode("utf-8"))
        for oid in sorted(meshes):
            m = meshes[oid]
            _write(zf, f"3D/Objects/object_{oid}.model", serialize_object_model_xml(oid, m["verts"], m["tris"], m["obj_uuid"]))
        _write(zf, "3D/3dmodel.model", ("\n".join(model_lines) + "\n").encode("utf-8"))
        _write(zf, "Metadata/model_settings.config", ("\n".join(cfg_lines) + "\n").encode("utf-8"))
        _write(zf, "Metadata/project_settings.config", json.dumps(project_settings, indent=2).encode("utf-8"))
        for pid, png_bytes in plate_thumbs.items():
            _write(zf, f"Metadata/plate_{pid}.png", png_bytes)

    size_mib = os.path.getsize(out_3mf) / (1024.0 * 1024.0)
    print(f"  [Written] {out_3mf} ({size_mib:.2f} MiB)")
    assert size_mib < 50.0, f"3MF exceeds 50 MiB GitHub limit: {size_mib:.2f} MiB!"

    verify_3mf(out_3mf, plates, meshes)
    save_contact_sheet(out_3mf, plates, OUT_SHEET)
    return {"path": out_3mf, "size_mib": round(size_mib, 2), "plates": len(plates), "min_gap_mm": round(min_global_gap, 1)}


if __name__ == "__main__":
    build_elephant_3mf()
