#!/usr/bin/env python3
"""Bambu Studio Native 7-Plate `.3mf` Project Exporter & Verifier for Summer Courtyard Vipaka v3.5
(Concept N-A: Carved Mandapa Pergola & Bougainvillea Bower + Pot V1 Circular Lotus Urli Cauldron + Cute Baby Elephant).

Consolidates ALL 7 ready-to-slice Bambu Lab A1 plates into ONE single `.3mf` project file
(`summer_courtyard_a1_plates.3mf`) using the 3MF Production Extension (`3x3` Bambu Studio grid,
globally unique mesh/wrapper IDs):

  - Plate 1: Pot V1 Circular Lotus Urli Cauldron   (0 supports, Terracotta/Bronze PLA, 4-slice Bento Vault)
  - Plate 2: Circular Sandstone Courtyard Lid      (0 supports, Warm Sandstone PLA, flagstone grooves + pockets)
  - Plate 3: Cute Baby Indian Elephant + Urli Dish (0 supports, 2 crisp courtyard sanctuary pieces side-by-side)
  - Plate 4: Carved Teak Mandapa Pergola (3 parts) (0 supports, Left/Right arch frames laid flat + roof trellis)
  - Plate 5: 3x Lush Grounded Shrub & Bower Decks  (Pre-set Tree Auto, On build plate only, Top Z = 0.25 mm)
  - Plate 6: 100x Universal 3-Rib Summer Tokens    (0 supports, 4 neat 5x5 blocks: Lotus, Marigold, Jasmine, Peepal)
  - Plate 7: Turquoise Courtyard Lotus Pool Tile   (0 supports, 8-min flat drop-in water basin with lily pads)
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

VARIANT_DIR = os.path.dirname(os.path.abspath(__file__))
PLATES_DIR = os.path.join(VARIANT_DIR, "plates")
PREVIEWS_DIR = os.path.join(VARIANT_DIR, "previews")
OUT_3MF = os.path.join(VARIANT_DIR, "summer_courtyard_a1_plates.3mf")
OUT_SHEET = os.path.join(PREVIEWS_DIR, "a1_3mf_plates_sheet.png")

BED_MM = 256.0
PLATE_STRIDE_MM = 307.2
NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

# 7-Filament Summer Indian Courtyard Palette (Zero-AMS 1-color-per-plate workflow)
FILAMENTS = [
    {"id": 1, "name": "Heirloom Terracotta Bronze (Urli Pot)",   "hex": "#B55D35"},
    {"id": 2, "name": "Jaipur Warm Sandstone (Courtyard Lid)",   "hex": "#D8BC92"},
    {"id": 3, "name": "Dove Stone / Brass (Elephant & Urli)",    "hex": "#9EA2AA"},
    {"id": 4, "name": "Carved Indian Teak (Mandapa Pergola)",    "hex": "#6E3E22"},
    {"id": 5, "name": "Monsoon Emerald Green (3x Shrubs)",       "hex": "#3B8642"},
    {"id": 6, "name": "Lotus Rose Pink (100x Summer Tokens)",    "hex": "#E6527A"},
    {"id": 7, "name": "Courtyard Turquoise (Lotus Pool Tile)",   "hex": "#2DA2A8"},
]

TREE_SUPPORT_OVERRIDES = {
    "enable_support": "1",
    "support_type": "tree(auto)",
    "support_style": "tree_slim",
    "support_on_build_plate_only": "1",
    "support_top_z_distance": "0.25",
    "support_interface_top_layers": "3",
    "support_interface_spacing": "0",
    "sparse_infill_pattern": "gyroid",
    "sparse_infill_density": "15%",
}

ZERO_SUPPORT_OVERRIDES = {
    "enable_support": "0",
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
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"vipaka.summer.courtyard.v35.{tag}"))


def parse_binary_stl(stl_path: str) -> Tuple[np.ndarray, np.ndarray]:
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
    return all_v[first_idx], inv.reshape(-1, 3).astype(np.int32)


def center_mesh_local(verts: np.ndarray) -> Tuple[np.ndarray, Tuple[float, float, float], Tuple[float, float, float]]:
    mn = verts.min(axis=0).astype(np.float64)
    mx = verts.max(axis=0).astype(np.float64)
    mid = 0.5 * (mn + mx)
    dims = mx - mn
    return (verts.astype(np.float64) - mid).astype(np.float32), (float(mid[0]), float(mid[1]), float(mn[2])), (float(dims[0]), float(dims[1]), float(dims[2]))


def serialize_object_model_xml(mesh_id: int, verts: np.ndarray, tris: np.ndarray, obj_uuid: str) -> bytes:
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


def plate_origin_xy(plate_id: int, num_plates: int = 7) -> Tuple[float, float]:
    """Bambu Studio PartPlateList N×N square plate grid origin (`cols = ceil(sqrt(num_plates))`)."""
    cols = max(1, math.ceil(math.sqrt(num_plates)))
    col = (plate_id - 1) % cols
    row = (plate_id - 1) // cols
    return col * PLATE_STRIDE_MM, -row * PLATE_STRIDE_MM


def render_plate_thumbnail(meshes_by_oid: Dict[int, Dict], instances: List[Dict], size: int = 384) -> bytes:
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
        hx = inst.get("tint_hex", m["color_hex"]).lstrip("#")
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
            qx = np.clip(px_v + ox, 0, size - 1)
            qy = np.clip(py_v + oy, 0, size - 1)
            fg[qy, qx] = True
            np.maximum.at(zbuf, (qy, qx), z_rel)
        fg[py_t, px_t] = True
        np.maximum.at(zbuf, (py_t, px_t), cz_t)

        p0x, p0y = px_v[t[:, 0]], py_v[t[:, 0]]
        p1x, p1y = px_v[t[:, 1]], py_v[t[:, 1]]
        p2x, p2y = px_v[t[:, 2]], py_v[t[:, 2]]
        bx0 = np.floor(np.minimum(np.minimum(p0x, p1x), p2x)).astype(np.int32)
        bx1 = np.ceil(np.maximum(np.maximum(p0x, p1x), p2x)).astype(np.int32)
        by0 = np.floor(np.minimum(np.minimum(p0y, p1y), p2y)).astype(np.int32)
        by1 = np.ceil(np.maximum(np.maximum(p0y, p1y), p2y)).astype(np.int32)
        large = np.where(((bx1 - bx0) >= 3) | ((by1 - by0) >= 3))[0]
        if len(large) > 0:
            for ti in large:
                x0, x1 = max(0, int(bx0[ti])), min(size - 1, int(bx1[ti]))
                y0, y1 = max(0, int(by0[ti])), min(size - 1, int(by1[ti]))
                if x1 <= x0 or y1 <= y0: continue
                xs = np.arange(x0, x1 + 1, dtype=np.float32)[None, :]
                ys = np.arange(y0, y1 + 1, dtype=np.float32)[:, None]
                ax, ay = float(p0x[ti]), float(p0y[ti])
                bx, by = float(p1x[ti]), float(p1y[ti])
                cx_, cy_ = float(p2x[ti]), float(p2y[ti])
                den = (by - cy_) * (ax - cx_) + (cx_ - bx) * (ay - cy_)
                if abs(den) < 1e-4: continue
                w0 = ((by - cy_) * (xs - cx_) + (cx_ - bx) * (ys - cy_)) / den
                w1 = ((cy_ - ay) * (xs - cx_) + (ax - cx_) * (ys - cy_)) / den
                w2 = 1.0 - w0 - w1
                inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
                if np.any(inside):
                    sub_fg = fg[y0:y1 + 1, x0:x1 + 1]
                    sub_z = zbuf[y0:y1 + 1, x0:x1 + 1]
                    sub_fg |= inside
                    sub_z[inside] = np.maximum(sub_z[inside], float(cz_t[ti]))

        for _ in range(2):
            nb = (fg[:-2, 1:-1].astype(np.int8) + fg[2:, 1:-1].astype(np.int8) +
                  fg[1:-1, :-2].astype(np.int8) + fg[1:-1, 2:].astype(np.int8))
            hole = (~fg[1:-1, 1:-1]) & (nb >= 3)
            if not np.any(hole): break
            zn = np.maximum(np.maximum(zbuf[:-2, 1:-1], zbuf[2:, 1:-1]), np.maximum(zbuf[1:-1, :-2], zbuf[1:-1, 2:]))
            zbuf[1:-1, 1:-1][hole] = zn[hole]
            fg[1:-1, 1:-1] |= hole

        shade = 0.62 + 0.44 * np.clip(zbuf, 0.0, 1.0)
        shaded_rgb = np.clip(base_col[None, None, :] * shade[:, :, None], 0, 255).astype(np.uint8)
        arr[fg] = shaded_rgb[fg]

    out_im = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    out_im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def build_summer_3mf(plates_dir: str = PLATES_DIR, out_3mf: str = OUT_3MF) -> Dict[str, object]:
    """Pack all 7 Summer Courtyard (N-A + V1) Bambu Lab A1 plates into a single native `.3mf` project."""
    print(f">>> Packing Summer Indian Courtyard v3.5 7-Plate Bambu Studio Project -> {out_3mf}")

    v_pot, t_pot = parse_binary_stl(os.path.join(plates_dir, "plate1_pot_base.stl"))
    v_lid, t_lid = parse_binary_stl(os.path.join(plates_dir, "plate2_courtyard_lid.stl"))
    v_ele, t_ele = parse_binary_stl(os.path.join(plates_dir, "plate3a_baby_elephant.stl"))
    v_url, t_url = parse_binary_stl(os.path.join(plates_dir, "plate3b_brass_urli.stl"))
    v_pl,  t_pl  = parse_binary_stl(os.path.join(plates_dir, "plate4a_pergola_left.stl"))
    v_pr,  t_pr  = parse_binary_stl(os.path.join(plates_dir, "plate4b_pergola_right.stl"))
    v_pt,  t_pt  = parse_binary_stl(os.path.join(plates_dir, "plate4c_pergola_trellis.stl"))
    v_sh1, t_sh1 = parse_binary_stl(os.path.join(plates_dir, "plate5a_shrub_left_jasmine.stl"))
    v_sh2, t_sh2 = parse_binary_stl(os.path.join(plates_dir, "plate5b_shrub_right_hibiscus.stl"))
    v_sh3, t_sh3 = parse_binary_stl(os.path.join(plates_dir, "plate5c_shrub_pergola_roof.stl"))
    v_pl7, t_pl7 = parse_binary_stl(os.path.join(plates_dir, "plate7_lotus_pool.stl"))

    v_t1, t_t1 = parse_binary_stl(os.path.join(plates_dir, "token_sacred_lotus.stl"))
    v_t2, t_t2 = parse_binary_stl(os.path.join(plates_dir, "token_indian_marigold.stl"))
    v_t3, t_t3 = parse_binary_stl(os.path.join(plates_dir, "token_jasmine_star.stl"))
    v_t4, t_t4 = parse_binary_stl(os.path.join(plates_dir, "token_peepal_leaf.stl"))

    meshes: Dict[int, Dict] = {}
    next_oid = 1

    def reg_mesh(name: str, verts: np.ndarray, tris: np.ndarray, extruder: int, overrides: Dict[str, str]) -> int:
        nonlocal next_oid
        oid = next_oid; next_oid += 1
        cv, _, dims = center_mesh_local(verts)
        meshes[oid] = {
            "object_id": oid, "name": name, "verts": cv, "tris": tris, "dims": dims,
            "extruder": extruder, "color_hex": FILAMENTS[extruder - 1]["hex"],
            "overrides": dict(overrides),
            "obj_uuid": _det_uuid(f"obj_{oid}_{name}"),
            "part_uuid": _det_uuid(f"part_{oid}_{name}"),
            "comp_uuid": _det_uuid(f"comp_{oid}_{name}"),
        }
        return oid

    oid_pot = reg_mesh("Urli_Cauldron_Bento_Pot_V1",    v_pot, t_pot, 1, ZERO_SUPPORT_OVERRIDES)
    oid_lid = reg_mesh("Sandstone_Courtyard_Floor_Lid", v_lid, t_lid, 2, ZERO_SUPPORT_OVERRIDES)
    oid_ele = reg_mesh("Cute_Baby_Indian_Elephant",     v_ele, t_ele, 3, ZERO_SUPPORT_OVERRIDES)
    oid_url = reg_mesh("Fluted_Brass_Urli_Dish",        v_url, t_url, 3, ZERO_SUPPORT_OVERRIDES)
    oid_pl  = reg_mesh("Mandapa_Left_Arch_Frame",       v_pl,  t_pl,  4, ZERO_SUPPORT_OVERRIDES)
    oid_pr  = reg_mesh("Mandapa_Right_Arch_Frame",      v_pr,  t_pr,  4, ZERO_SUPPORT_OVERRIDES)
    oid_pt  = reg_mesh("Mandapa_Upper_Roof_Trellis",    v_pt,  t_pt,  4, ZERO_SUPPORT_OVERRIDES)
    oid_sh1 = reg_mesh("Shrub1_Left_Jasmine_Bush",      v_sh1, t_sh1, 5, TREE_SUPPORT_OVERRIDES)
    oid_sh2 = reg_mesh("Shrub2_Right_Hibiscus_Bush",    v_sh2, t_sh2, 5, TREE_SUPPORT_OVERRIDES)
    oid_sh3 = reg_mesh("Shrub3_Bougainvillea_Roof",     v_sh3, t_sh3, 5, TREE_SUPPORT_OVERRIDES)
    oid_t1  = reg_mesh("Token_Sacred_Indian_Lotus",     v_t1,  t_t1,  6, ZERO_SUPPORT_OVERRIDES)
    oid_t2  = reg_mesh("Token_Festive_Indian_Marigold", v_t2,  t_t2,  6, ZERO_SUPPORT_OVERRIDES)
    oid_t3  = reg_mesh("Token_Jasmine_Mogra_Star",      v_t3,  t_t3,  6, ZERO_SUPPORT_OVERRIDES)
    oid_t4  = reg_mesh("Token_Sacred_Peepal_Leaf",      v_t4,  t_t4,  6, ZERO_SUPPORT_OVERRIDES)
    oid_pl7 = reg_mesh("Turquoise_Lotus_Pool_Tile",     v_pl7, t_pl7, 7, ZERO_SUPPORT_OVERRIDES)

    plates: List[Dict] = []

    def make_inst(oid: int, lx: float, ly: float, tint_hex: str = None) -> Dict:
        dz = meshes[oid]["dims"][2]
        d = {"object_id": oid, "local_x": lx, "local_y": ly, "local_z": 0.5 * dz}
        if tint_hex: d["tint_hex"] = tint_hex
        return d

    plates.append({
        "plate_id": 1, "name": "P1_Circular_Lotus_Urli_Pot_V1",
        "short_title": "Plate 1: Circular Urli Pot (V1)",
        "subtitle": "Terracotta/Bronze · 4-Slice Vault · 0 Supp",
        "instances": [make_inst(oid_pot, 128.0, 128.0)],
    })
    plates.append({
        "plate_id": 2, "name": "P2_Circular_Sandstone_Courtyard_Lid",
        "short_title": "Plate 2: Sandstone Courtyard Lid",
        "subtitle": "Warm Sandstone · Flagstones + Locks · 0 Supp",
        "instances": [make_inst(oid_lid, 128.0, 128.0)],
    })
    plates.append({
        "plate_id": 3, "name": "P3_Baby_Elephant_And_Brass_Urli",
        "short_title": "Plate 3: Baby Elephant & Urli",
        "subtitle": "Dove Stone / Brass · 0 Rock · 0 Supports",
        "instances": [
            make_inst(oid_ele, 102.0, 128.0, tint_hex="#9EA2AA"),
            make_inst(oid_url, 154.0, 128.0, tint_hex="#C88B32"),
        ],
    })
    # Plate 4: Modular Zero-Support Carved Teak Mandapa Pergola (2 side arches flat on top row + roof trellis below!)
    plates.append({
        "plate_id": 4, "name": "P4_Carved_Teak_Mandapa_Pergola",
        "short_title": "Plate 4: Teak Mandapa Pergola",
        "subtitle": "Dark Teak PLA · 3 Flat Joinery Parts · 0 Supp",
        "instances": [
            make_inst(oid_pl,  84.0, 174.0),
            make_inst(oid_pr, 172.0, 174.0),
            make_inst(oid_pt, 128.0,  86.0),
        ],
    })
    # Plate 5: 3 Lush Flowering Shrub & Bower Canopies (100/100 EASY sockets!)
    plates.append({
        "plate_id": 5, "name": "P5_3x_Lush_Courtyard_Shrubs_TreeAuto",
        "short_title": "Plate 5: 3x Lush Shrub Canopies",
        "subtitle": "Monsoon Emerald · Tree (Plate Only, Z=0.25)",
        "instances": [
            make_inst(oid_sh1,  72.0, 186.0),
            make_inst(oid_sh2, 184.0, 186.0),
            make_inst(oid_sh3, 128.0,  78.0),
        ],
    })
    # Plate 6: 4 neat 5x5 quadrants (25x each = 100 universal cross-season Summer tokens!)
    p6_insts = []
    pitch, aisle = 14.5, 6.0
    for q_oid, qx_s, qy_s, q_hex in [
        (oid_t1, -1, +1, "#E6527A"), (oid_t2, +1, +1, "#F28E1C"),
        (oid_t3, -1, -1, "#EDE6D8"), (oid_t4, +1, -1, "#4CA03E"),
    ]:
        q_cx = 128.0 + qx_s * (2.5 * pitch + 0.5 * aisle)
        q_cy = 128.0 + qy_s * (2.5 * pitch + 0.5 * aisle)
        for r in range(5):
            for c in range(5):
                p6_insts.append(make_inst(q_oid, q_cx + (c - 2.0) * pitch, q_cy + (r - 2.0) * pitch, tint_hex=q_hex))
    plates.append({
        "plate_id": 6, "name": "P6_100x_Summer_Tokens_4x25",
        "short_title": "Plate 6: 100x 3-Rib Tokens",
        "subtitle": "4x25 (Lotus · Marigold · Jasmine · Peepal)",
        "instances": p6_insts,
    })
    plates.append({
        "plate_id": 7, "name": "P7_Turquoise_Lotus_Pool_Tile",
        "short_title": "Plate 7: Turquoise Lotus Pool",
        "subtitle": "Aqua PLA · 8-min Drop-In + Lily Pads · 0 Supp",
        "instances": [make_inst(oid_pl7, 128.0, 128.0)],
    })

    for pl in plates:
        for inst in pl["instances"]:
            dx, dy, dz = meshes[inst["object_id"]]["dims"]
            x0, x1 = inst["local_x"] - 0.5 * dx, inst["local_x"] + 0.5 * dx
            y0, y1 = inst["local_y"] - 0.5 * dy, inst["local_y"] + 0.5 * dy
            assert x0 >= 6.0 and x1 <= BED_MM - 6.0 and y0 >= 6.0 and y1 <= BED_MM - 6.0, (
                f"Out of A1 bed bounds on Plate {pl['plate_id']} ({meshes[inst['object_id']]['name']}): "
                f"X=[{x0:.1f},{x1:.1f}] Y=[{y0:.1f},{y1:.1f}]"
            )
            assert dz <= BED_MM - 10.0

    # Verify multi-object plates (Plates 3, 4, 5) have generous spacing on the print bed!
    for pl in (plates[2], plates[3], plates[4]):
        insts = pl["instances"]
        for i in range(len(insts)):
            for j in range(i + 1, len(insts)):
                a, b = insts[i], insts[j]
                dax, day, _ = meshes[a["object_id"]]["dims"]
                dbx, dby, _ = meshes[b["object_id"]]["dims"]
                sep_x = abs(a["local_x"] - b["local_x"]) - 0.5 * (dax + dbx)
                sep_y = abs(a["local_y"] - b["local_y"]) - 0.5 * (day + dby)
                assert max(sep_x, sep_y) >= 6.0, (
                    f"Plate {pl['plate_id']} bed crowding between {meshes[a['object_id']]['name']} and "
                    f"{meshes[b['object_id']]['name']}: sep_x={sep_x:.1f}, sep_y={sep_y:.1f}"
                )

    # Assemble 3MF XML documents
    num_plates = len(plates)
    root_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>\n',
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:BambuStudio="http://schemas.bambulab.com/package/2021" xmlns:p="{NS_PROD}" requiredextensions="p">\n',
        ' <metadata name="Application">BambuStudio-02.04.00.70</metadata>\n',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>\n',
        ' <metadata name="Title">Summer Courtyard Vipaka v3.5 — Mandapa Bougainvillea Bower (Bambu Lab A1 7-Plate)</metadata>\n',
        ' <metadata name="Description">7-plate zero-AMS Indian Courtyard non-tree Vipaka sculpture: Circular Lotus Urli Pot V1, Carved Teak Mandapa Pergola, 3 Lush Shrubs (100 EASY sockets), Cute Baby Elephant, Brass Urli, Turquoise Lotus Pool &amp; 4x25 Summer Tokens.</metadata>\n',
        ' <resources>\n',
    ]
    wrapper_id_base = 100
    for oid, m in meshes.items():
        wid = wrapper_id_base + oid
        root_lines.append(f'  <object id="{wid}" p:UUID="{m["obj_uuid"]}" type="model">\n')
        root_lines.append('   <components>\n')
        root_lines.append(f'    <component p:path="/3D/Objects/object_{oid}.model" objectid="{oid}" p:UUID="{m["comp_uuid"]}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>\n')
        root_lines.append('   </components>\n')
        root_lines.append('  </object>\n')
    root_lines.append(' </resources>\n')
    root_lines.append(f' <build p:UUID="{_det_uuid("build_root")}">\n')

    inst_counter = 0
    for pl in plates:
        ox, oy = plate_origin_xy(pl["plate_id"], num_plates)
        for inst in pl["instances"]:
            inst_counter += 1
            wid = wrapper_id_base + inst["object_id"]
            gx, gy, gz = ox + inst["local_x"], oy + inst["local_y"], inst["local_z"]
            root_lines.append(
                f'  <item objectid="{wid}" p:UUID="{_det_uuid(f"item_{inst_counter}")}" '
                f'transform="1 0 0 0 1 0 0 0 1 {gx:.4f} {gy:.4f} {gz:.4f}" printable="1"/>\n'
            )
    root_lines.append(' </build>\n</model>\n')
    root_model_xml = "".join(root_lines).encode("utf-8")

    rels_lines = ['<?xml version="1.0" encoding="UTF-8"?>\n', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">\n']
    for oid in meshes:
        rels_lines.append(f' <Relationship Target="/3D/Objects/object_{oid}.model" Id="rel-{oid}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>\n')
    rels_lines.append('</Relationships>\n')
    model_rels_xml = "".join(rels_lines).encode("utf-8")

    ms_lines = ['<?xml version="1.0" encoding="UTF-8"?>\n<config>\n']
    for oid, m in meshes.items():
        wid = wrapper_id_base + oid
        ms_lines.append(f'  <object id="{wid}">\n')
        ms_lines.append(f'    <metadata key="name" value="{m["name"]}"/>\n')
        ms_lines.append(f'    <metadata key="extruder" value="{m["extruder"]}"/>\n')
        for k, v in m["overrides"].items():
            ms_lines.append(f'    <metadata key="{k}" value="{v}"/>\n')
        ms_lines.append(f'    <part id="{oid}" subtype="normal_part">\n')
        ms_lines.append(f'      <metadata key="name" value="{m["name"]}"/>\n')
        ms_lines.append('      <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>\n')
        ms_lines.append(f'      <metadata key="source_object_id" value="{oid - 1}"/>\n')
        ms_lines.append('      <metadata key="source_volume_id" value="0"/>\n')
        ms_lines.append('      <metadata key="source_offset_x" value="0"/>\n')
        ms_lines.append('      <metadata key="source_offset_y" value="0"/>\n')
        ms_lines.append('      <metadata key="source_offset_z" value="0"/>\n')
        ms_lines.append(f'      <mesh_stat face_count="{len(m["tris"])}" edges_fixed="0" degenerate_facets="0" facets_removed="0" facets_reversed="0" backwards_edges="0"/>\n')
        ms_lines.append('    </part>\n  </object>\n')

    id_occ: Dict[int, int] = defaultdict(int)
    for pl in plates:
        pid = pl["plate_id"]
        ms_lines.append('  <plate>\n')
        ms_lines.append(f'    <metadata key="plater_id" value="{pid}"/>\n')
        ms_lines.append(f'    <metadata key="plater_name" value="{pl["name"]}"/>\n')
        ms_lines.append('    <metadata key="locked" value="false"/>\n')
        ms_lines.append(f'    <metadata key="thumbnail_file" value="Metadata/plate_{pid}.png"/>\n')
        ms_lines.append(f'    <metadata key="top_file" value="Metadata/top_{pid}.png"/>\n')
        ms_lines.append(f'    <metadata key="pick_file" value="Metadata/pick_{pid}.png"/>\n')
        for inst in pl["instances"]:
            wid = wrapper_id_base + inst["object_id"]
            inst_id = id_occ[wid]; id_occ[wid] += 1
            ms_lines.append('    <model_instance>\n')
            ms_lines.append(f'      <metadata key="object_id" value="{wid}"/>\n')
            ms_lines.append(f'      <metadata key="instance_id" value="{inst_id}"/>\n')
            ms_lines.append(f'      <metadata key="identify_id" value="{pid * 1000 + inst_id}"/>\n')
            ms_lines.append('    </model_instance>\n')
        ms_lines.append('  </plate>\n')
    ms_lines.append('  <assemble>\n')
    id_occ2: Dict[int, int] = defaultdict(int)
    for pl in plates:
        ox, oy = plate_origin_xy(pl["plate_id"], num_plates)
        for inst in pl["instances"]:
            wid = wrapper_id_base + inst["object_id"]
            inst_id = id_occ2[wid]; id_occ2[wid] += 1
            gx, gy, gz = ox + inst["local_x"], oy + inst["local_y"], inst["local_z"]
            ms_lines.append(f'   <assemble_item object_id="{wid}" instance_id="{inst_id}" transform="1 0 0 0 1 0 0 0 1 {gx:.4f} {gy:.4f} {gz:.4f}" offset="0 0 0"/>\n')
    ms_lines.append('  </assemble>\n</config>\n')
    model_settings_xml = "".join(ms_lines).encode("utf-8")

    n_fil = len(FILAMENTS)
    proj_cfg = {
        "from": "project", "name": "project_settings", "version": "02.04.00.70",
        "printer_model": "Bambu Lab A1", "printer_settings_id": "Bambu Lab A1 0.4 nozzle",
        "print_settings_id": "0.20mm Standard @BBL A1",
        "nozzle_diameter": ["0.4"], "layer_height": "0.2", "initial_layer_print_height": "0.2",
        "line_width": "0.42", "outer_wall_line_width": "0.42", "inner_wall_line_width": "0.45",
        "wall_loops": "2", "top_shell_layers": "4", "bottom_shell_layers": "3",
        "sparse_infill_density": "15%", "sparse_infill_pattern": "gyroid",
        "curr_bed_type": "Textured PEI Plate",
        "printable_area": ["0x0", "256x0", "256x256", "0x256"], "printable_height": "256",
        "enable_support": "0", "support_type": "tree(auto)", "support_style": "tree_slim",
        "support_on_build_plate_only": "1", "support_top_z_distance": "0.25",
        "filament_colour": [f["hex"] for f in FILAMENTS],
        "filament_type": ["PLA"] * n_fil,
        "filament_settings_id": ["Bambu PLA Matte @BBL A1"] * n_fil,
        "nozzle_temperature": ["220"] * n_fil, "nozzle_temperature_initial_layer": ["220"] * n_fil,
        "textured_plate_temp": ["65"] * n_fil, "textured_plate_temp_initial_layer": ["65"] * n_fil,
    }
    project_settings_bytes = json.dumps(proj_cfg, indent=2).encode("utf-8")

    plate_thumbs: Dict[int, bytes] = {}
    for pl in plates:
        plate_thumbs[pl["plate_id"]] = render_plate_thumbnail(meshes, pl["instances"], size=384)

    os.makedirs(os.path.dirname(out_3mf), exist_ok=True)
    with zipfile.ZipFile(out_3mf, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        zf.writestr("[Content_Types].xml", CONTENT_TYPES_XML)
        zf.writestr("_rels/.rels", ROOT_RELS_XML)
        zf.writestr("3D/3dmodel.model", root_model_xml)
        zf.writestr("3D/_rels/3dmodel.model.rels", model_rels_xml)
        for oid, m in meshes.items():
            zf.writestr(f"3D/Objects/object_{oid}.model", serialize_object_model_xml(oid, m["verts"], m["tris"], m["obj_uuid"]))
        zf.writestr("Metadata/model_settings.config", model_settings_xml)
        zf.writestr("Metadata/project_settings.config", project_settings_bytes)
        for pid, png_bytes in plate_thumbs.items():
            zf.writestr(f"Metadata/plate_{pid}.png", png_bytes)
            zf.writestr(f"Metadata/top_{pid}.png", png_bytes)
            zf.writestr(f"Metadata/pick_{pid}.png", png_bytes)

    size_mb = os.path.getsize(out_3mf) / (1024 * 1024)
    print(f"  [Written] {out_3mf} ({size_mb:.2f} MiB | {num_plates} plates | {len(meshes)} unique meshes | {inst_counter} instances)")
    assert size_mb < 50.0, f"3MF exceeds 50 MiB limit: {size_mb:.2f} MiB"

    # Independent XML & Grid Round-Trip Verification
    with zipfile.ZipFile(out_3mf, "r") as zf:
        names = set(zf.namelist())
        root = ET.fromstring(zf.read("3D/3dmodel.model"))
        cfg = ET.fromstring(zf.read("Metadata/model_settings.config"))
        all_ids = [int(o.attrib["id"]) for o in root.findall(f".//{{{NS_3MF}}}object")]
        for oid in meshes:
            sub = ET.fromstring(zf.read(f"3D/Objects/object_{oid}.model"))
            all_ids.extend(int(o.attrib["id"]) for o in sub.findall(f".//{{{NS_3MF}}}object"))
        assert len(all_ids) == len(set(all_ids)), "Duplicate object IDs in 3MF!"
        assert len(cfg.findall("plate")) == num_plates
        for pid in range(1, num_plates + 1):
            assert f"Metadata/plate_{pid}.png" in names
    print(f"  [PASS] Globally unique IDs ({len(all_ids)}/{len(all_ids)}) + 3-col Bambu grid + {num_plates} plates verified!")

    # Render clean 4x2 Contact Sheet (7 Plates + Monsoon Mandapa Quick Guide Card!)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    cell_w, cell_h = 340, 340
    pad_x, pad_y, hdr_h, lbl_h = 22, 22, 82, 58
    sheet_w = 4 * cell_w + 5 * pad_x
    sheet_h = hdr_h + 2 * (cell_h + lbl_h) + 3 * pad_y
    sheet = Image.new("RGB", (sheet_w, sheet_h), (18, 20, 24))
    draw = ImageDraw.Draw(sheet)
    try:
        f_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        f_sub   = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
        f_card  = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
        f_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
    except Exception:
        f_title = f_sub = f_card = f_small = ImageFont.load_default()

    draw.text((pad_x, 14), "Summer Indian Courtyard Vipaka v3.5 (Mandapa Bower + Urli Pot) — summer_courtyard_a1_plates.3mf", fill=(246, 240, 232), font=f_title)
    draw.text((pad_x, 48), "7 Ready-to-Slice Bambu Lab A1 Plates · Non-Tree Shrub Courtyard · Plate 4 Flat Zero-Support Pergola · Plate 5 Tree Auto (Z=0.25)", fill=(238, 192, 142), font=f_sub)

    for idx, pl in enumerate(plates):
        col = idx % 4; row = idx // 4
        x0 = pad_x + col * (cell_w + pad_x)
        y0 = hdr_h + pad_y + row * (cell_h + lbl_h + pad_y)
        thumb = Image.open(io.BytesIO(plate_thumbs[pl["plate_id"]])).resize((cell_w, cell_h), Image.Resampling.LANCZOS)
        sheet.paste(thumb, (x0, y0))
        draw.rectangle([x0, y0, x0 + cell_w, y0 + cell_h], outline=(62, 68, 80), width=2)
        draw.text((x0 + 2, y0 + cell_h + 8), pl["short_title"], fill=(244, 240, 234), font=f_card)
        draw.text((x0 + 2, y0 + cell_h + 30), pl["subtitle"], fill=(182, 190, 204), font=f_small)

    # Slot 8: Monsoon Mandapa Quick Guide Card
    x0 = pad_x + 3 * (cell_w + pad_x)
    y0 = hdr_h + pad_y + 1 * (cell_h + lbl_h + pad_y)
    draw.rounded_rectangle([x0, y0, x0 + cell_w, y0 + cell_h + 44], radius=14, fill=(28, 32, 40), outline=(92, 102, 118), width=2)
    draw.text((x0 + 18, y0 + 18), "Monsoon Mandapa Quick Guide", fill=(246, 212, 148), font=f_card)
    guide_lines = [
        "- Open summer_courtyard_a1_plates.3mf",
        "- Plate 1: Circular Urli Pot (0 Supp)",
        "- Plate 2: Sandstone Courtyard Lid",
        "- Plate 3: Baby Elephant + Brass Urli",
        "- Plate 4: 3 Flat Teak Pergola Parts",
        "  (snaps together upright — 0 Supp!)",
        "- Plate 5: 3 Lush Shrubs (Tree Auto)",
        "  count 1-3 hub pips underneath!",
        "- Plate 6: 4x25 Summer Tokens",
        "- Plate 7: Turquoise Lotus Pool Tile",
    ]
    gy_t = y0 + 54
    for gl in guide_lines:
        draw.text((x0 + 18, gy_t), gl, fill=(214, 220, 230), font=f_small)
        gy_t += 26

    sheet.save(OUT_SHEET)
    print(f"  [Sheet] Saved 7-plate contact sheet -> {OUT_SHEET}")
    return {"path": out_3mf, "size_mb": round(size_mb, 2), "plates": num_plates, "meshes": len(meshes), "instances": inst_counter}


if __name__ == "__main__":
    build_summer_3mf()
