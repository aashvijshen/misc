#!/usr/bin/env python3
"""Bambu Studio Native 7-Plate `.3mf` Project Exporter & Verifier for Autumn Woodland Vipaka v3.5
(Option A: Algonquin 3-Tree Maple Grove + Sleek Layered Pagoda Decks + Diagonal Creek + Footbridge & Stump).

Consolidates ALL 7 ready-to-slice Bambu Lab A1 plates into ONE single `.3mf` project file
(`autumn_maple_a1_plates.3mf`) using the 3MF Production Extension (`3x3` Bambu Studio grid,
globally unique mesh/wrapper IDs):

  - Plate 1: Algonquin Logger Crib Pot (L1)      (Pre-set Fuzzy Skin Contour 0.25mm, 0 supports, Walnut/Cedar PLA)
  - Plate 2: Woodland Creek & Log-Step Floor Lid (0 supports, Smooth Walls, Earthy Woodland Loam PLA)
  - Plate 3: Timber Footbridge + Stump Squirrel  (0 supports, 2 crisp wooden pieces: Arched Bridge + Stump Bowl & Squirrel)
  - Plate 4: 3-Tree Yose-ue Algonquin Maple Grove(0 supports, 3 separate Poka-Yoke hex trunks side-by-side)
  - Plate 5: 7x Sleek Pagoda Maple-Bough Decks   (Pre-set Tree Auto, On build plate only, Top Z = 0.25 mm)
  - Plate 6: 100x Universal 3-Rib Autumn Tokens  (0 supports, 4 neat 5x5 blocks of 25x each)
  - Plate 7: Drop-In Sky-Blue Woodland Creek     (0 supports, 10-min flat print, slots cleanly under Footbridge!)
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
OUT_3MF = os.path.join(VARIANT_DIR, "autumn_maple_a1_plates.3mf")
OUT_SHEET = os.path.join(PREVIEWS_DIR, "a1_3mf_plates_sheet.png")

BED_MM = 256.0
PLATE_STRIDE_MM = 307.2
NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

# 7-Filament Autumn Woodland Palette (Zero-AMS 1-color-per-plate workflow)
FILAMENTS = [
    {"id": 1, "name": "Algonquin Cedar/Walnut (Logger Pot)",   "hex": "#6E4730"},
    {"id": 2, "name": "Woodland Loam Moss (Creek Floor Lid)",  "hex": "#5E5B34"},
    {"id": 3, "name": "Warm Birch Timber (Bridge & Stump)",    "hex": "#9C6D46"},
    {"id": 4, "name": "Maple Bark Brown (3-Tree Grove)",       "hex": "#4E2C1E"},
    {"id": 5, "name": "Turning Golden-Olive (7x Pagoda Decks)", "hex": "#B2A038"},
    {"id": 6, "name": "Crimson Maple (100x Autumn Tokens)",    "hex": "#C83428"},
    {"id": 7, "name": "Algonquin Creek Blue (Water Ribbon)",   "hex": "#4E94B8"},
]

FUZZY_POT_OVERRIDES = {
    "enable_support": "0",
    "fuzzy_skin": "external",
    "fuzzy_skin_thickness": "0.25",
    "fuzzy_skin_point_distance": "0.65",
}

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
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"vipaka.autumn.v35.{tag}"))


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


def split_connected_islands(verts: np.ndarray, tris: np.ndarray) -> List[Tuple[np.ndarray, np.ndarray]]:
    n_v = len(verts)
    parent = np.arange(n_v, dtype=np.int32)

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    t0, t1, t2 = tris[:, 0].tolist(), tris[:, 1].tolist(), tris[:, 2].tolist()
    for a, b, c in zip(t0, t1, t2):
        ra, rb, rc = find(a), find(b), find(c)
        r = min(ra, rb, rc)
        parent[ra] = parent[rb] = parent[rc] = r

    roots = [find(i) for i in range(n_v)]
    tri_groups: Dict[int, List[int]] = defaultdict(list)
    for ti, a in enumerate(t0):
        tri_groups[roots[a]].append(ti)

    islands = []
    for t_idxs in tri_groups.values():
        sub_t = tris[np.asarray(t_idxs, dtype=np.int32)]
        used_v, inv = np.unique(sub_t.ravel(), return_inverse=True)
        islands.append((verts[used_v], inv.reshape(-1, 3).astype(np.int32)))
    return islands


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
            qx = np.clip(px_v + ox, 1, size - 2)
            qy = np.clip(py_v + oy, 1, size - 2)
            fg[qy, qx] = True
            np.maximum.at(zbuf, (qy, qx), z_rel)
        fg[py_t, px_t] = True
        np.maximum.at(zbuf, (py_t, px_t), cz_t)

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
            if x1 < x0 or y1 < y0: continue
            ax, ay = float(p0x[ti]), float(p0y[ti])
            bx, by = float(p1x[ti]), float(p1y[ti])
            cxv, cyv = float(p2x[ti]), float(p2y[ti])
            area2 = (bx - ax) * (cyv - ay) - (by - ay) * (cxv - ax)
            if abs(area2) < 0.05: continue
            gx = np.arange(x0, x1 + 1, dtype=np.float32)[None, :] + 0.5
            gy = np.arange(y0, y1 + 1, dtype=np.float32)[:, None] + 0.5
            e0 = (bx - ax) * (gy - ay) - (by - ay) * (gx - ax)
            e1 = (cxv - bx) * (gy - by) - (cyv - by) * (gx - bx)
            e2 = (ax - cxv) * (gy - cyv) - (ay - cyv) * (gx - cxv)
            if area2 < 0.0: e0, e1, e2 = -e0, -e1, -e2
            tm = (e0 >= -0.05) & (e1 >= -0.05) & (e2 >= -0.05)
            fg[y0 : y1 + 1, x0 : x1 + 1] |= tm
            zv = float(cz_t[ti])
            zp = zbuf[y0 : y1 + 1, x0 : x1 + 1]
            zp[tm & (zv > zp)] = zv

        for _ in range(2):
            nb = (fg[:-2, 1:-1].astype(np.int8) + fg[2:, 1:-1].astype(np.int8)
                  + fg[1:-1, :-2].astype(np.int8) + fg[1:-1, 2:].astype(np.int8))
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


def build_autumn_3mf(plates_dir: str = PLATES_DIR, out_3mf: str = OUT_3MF) -> Dict[str, object]:
    """Pack all 7 Autumn Woodland Option A (v3.5) Bambu Lab A1 plates into a single native `.3mf` project."""
    print(f">>> Packing Autumn Woodland Option A v3.5 7-Plate Bambu Studio Project -> {out_3mf}")

    v_pot, t_pot = parse_binary_stl(os.path.join(plates_dir, "plate1_pot_base.stl"))
    v_lid, t_lid = parse_binary_stl(os.path.join(plates_dir, "plate2_soil_lid.stl"))
    v_brg, t_brg = parse_binary_stl(os.path.join(plates_dir, "plate3a_timber_bridge.stl"))
    v_stm, t_stm = parse_binary_stl(os.path.join(plates_dir, "plate3b_stump_squirrel.stl"))
    v_tr1, t_tr1 = parse_binary_stl(os.path.join(plates_dir, "plate4a_tree1_elder.stl"))
    v_tr2, t_tr2 = parse_binary_stl(os.path.join(plates_dir, "plate4b_tree2_companion.stl"))
    v_tr3, t_tr3 = parse_binary_stl(os.path.join(plates_dir, "plate4c_tree3_sapling.stl"))
    v_p5,  t_p5  = parse_binary_stl(os.path.join(plates_dir, "plate5_canopy_pads.stl"))
    v_crk, t_crk = parse_binary_stl(os.path.join(plates_dir, "plate7_creek_ribbon.stl"))

    v_t1, t_t1 = parse_binary_stl(os.path.join(plates_dir, "token_sugar_maple.stl"))
    v_t2, t_t2 = parse_binary_stl(os.path.join(plates_dir, "token_red_maple.stl"))
    v_t3, t_t3 = parse_binary_stl(os.path.join(plates_dir, "token_ginkgo_fan.stl"))
    v_t4, t_t4 = parse_binary_stl(os.path.join(plates_dir, "token_paper_birch.stl"))

    p5_islands = split_connected_islands(v_p5, t_p5)
    assert len(p5_islands) == 7, f"Expected 7 pagoda maple decks on Plate 5, got {len(p5_islands)}"
    p5_meta = []
    for iv, it in p5_islands:
        cv, (cx, cy, z0), dims = center_mesh_local(iv)
        p5_meta.append((cx, cy, z0, dims, cv, it))
    p5_meta.sort(key=lambda r: (-round(r[1] / 28.0), r[0]))
    p5_mid_x = 0.5 * (min(r[0] - 0.5 * r[3][0] for r in p5_meta) + max(r[0] + 0.5 * r[3][0] for r in p5_meta))
    p5_mid_y = 0.5 * (min(r[1] - 0.5 * r[3][1] for r in p5_meta) + max(r[1] + 0.5 * r[3][1] for r in p5_meta))

    meshes: Dict[int, Dict] = {}
    next_oid = 1

    def reg_mesh(name: str, verts: np.ndarray, tris: np.ndarray, extruder: int, overrides: Dict[str, str], already_centered=False) -> int:
        nonlocal next_oid
        oid = next_oid; next_oid += 1
        if already_centered:
            cv = verts
            mn, mx = cv.min(axis=0).astype(np.float64), cv.max(axis=0).astype(np.float64)
            dims = (float(mx[0] - mn[0]), float(mx[1] - mn[1]), float(mx[2] - mn[2]))
        else:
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

    oid_pot = reg_mesh("Logger_Crib_Bento_Pot_L1",    v_pot, t_pot, 1, FUZZY_POT_OVERRIDES)
    oid_lid = reg_mesh("Woodland_Creek_Floor_Lid",    v_lid, t_lid, 2, ZERO_SUPPORT_OVERRIDES)
    oid_brg = reg_mesh("Timber_Creek_Footbridge",     v_brg, t_brg, 3, ZERO_SUPPORT_OVERRIDES)
    oid_stm = reg_mesh("Cedar_Stump_Bowl_Squirrel",   v_stm, t_stm, 3, ZERO_SUPPORT_OVERRIDES)
    oid_tr1 = reg_mesh("Grove_Tree1_Elder_Maple",     v_tr1, t_tr1, 4, ZERO_SUPPORT_OVERRIDES)
    oid_tr2 = reg_mesh("Grove_Tree2_Companion_Maple", v_tr2, t_tr2, 4, ZERO_SUPPORT_OVERRIDES)
    oid_tr3 = reg_mesh("Grove_Tree3_Shoreline_Sapling", v_tr3, t_tr3, 4, ZERO_SUPPORT_OVERRIDES)

    deck_names = [
        "PagodaDeck_1_SaplingLowFL", "PagodaDeck_2_ElderMidLeft", "PagodaDeck_3_CompFrontRight",
        "PagodaDeck_4_CompBackRight","PagodaDeck_5_ElderBackLeft","PagodaDeck_6_CompSubCrown",
        "PagodaDeck_7_ElderCrownApex",
    ]
    oid_decks = [
        reg_mesh(deck_names[c_idx], cv_c, it_c, 5, TREE_SUPPORT_OVERRIDES, already_centered=True)
        for c_idx, (_, _, _, _, cv_c, it_c) in enumerate(p5_meta)
    ]

    oid_t1  = reg_mesh("Token_Canadian_Sugar_Maple", v_t1, t_t1, 6, ZERO_SUPPORT_OVERRIDES)
    oid_t2  = reg_mesh("Token_7Lobe_Red_Maple",      v_t2, t_t2, 6, ZERO_SUPPORT_OVERRIDES)
    oid_t3  = reg_mesh("Token_Golden_Ginkgo_Fan",    v_t3, t_t3, 6, ZERO_SUPPORT_OVERRIDES)
    oid_t4  = reg_mesh("Token_Algonquin_Paper_Birch", v_t4, t_t4, 6, ZERO_SUPPORT_OVERRIDES)
    oid_crk = reg_mesh("Algonquin_Blue_Creek_Ribbon",v_crk,t_crk,7, ZERO_SUPPORT_OVERRIDES)

    plates: List[Dict] = []

    def make_inst(oid: int, lx: float, ly: float, tint_hex: str = None) -> Dict:
        dz = meshes[oid]["dims"][2]
        d = {"object_id": oid, "local_x": lx, "local_y": ly, "local_z": 0.5 * dz}
        if tint_hex: d["tint_hex"] = tint_hex
        return d

    plates.append({
        "plate_id": 1, "name": "P1_Logger_Crib_Pot_Walnut_Fuzzy",
        "short_title": "Plate 1: Logger Crib Pot (L1)",
        "subtitle": "Walnut PLA · Fuzzy Skin 0.25mm · 0 Supports",
        "instances": [make_inst(oid_pot, 128.0, 128.0)],
    })
    plates.append({
        "plate_id": 2, "name": "P2_Woodland_Creek_Floor_Lid_Smooth",
        "short_title": "Plate 2: Woodland Creek Floor",
        "subtitle": "Forest Loam · Log Steps + 3 Hex Locks · 0 Supp",
        "instances": [make_inst(oid_lid, 128.0, 128.0)],
    })
    # Plate 3: Both non-rock wooden sanctuary elements side-by-side (Arched Timber Footbridge + Cedar Stump & Squirrel!)
    plates.append({
        "plate_id": 3, "name": "P3_Timber_Bridge_And_Stump_Squirrel",
        "short_title": "Plate 3: Bridge & Stump Squirrel",
        "subtitle": "Birch/Cedar PLA · 0 Rock · 0 Supports",
        "instances": [
            make_inst(oid_brg, 102.0, 128.0),
            make_inst(oid_stm, 154.0, 128.0),
        ],
    })
    # Plate 4: All 3 separate Yose-ue Maple Grove trunks laid cleanly side-by-side!
    d1x, d1y, _ = meshes[oid_tr1]["dims"]
    d2x, d2y, _ = meshes[oid_tr2]["dims"]
    d3x, d3y, _ = meshes[oid_tr3]["dims"]
    plates.append({
        "plate_id": 4, "name": "P4_3Tree_Algonquin_Maple_Grove",
        "short_title": "Plate 4: 3-Tree Maple Grove",
        "subtitle": "Mahogany Bark · 3 Poka-Yoke Trunks · 0 Supp",
        "instances": [
            make_inst(oid_tr1, 74.0,  148.0),
            make_inst(oid_tr2, 174.0, 148.0),
            make_inst(oid_tr3, 128.0,  66.0),
        ],
    })
    p5_insts = [
        make_inst(oid_decks[c_idx], 128.0 + (cx - p5_mid_x), 128.0 + (cy - p5_mid_y))
        for c_idx, (cx, cy, _, _, _, _) in enumerate(p5_meta)
    ]
    plates.append({
        "plate_id": 5, "name": "P5_7x_Pagoda_Maple_Decks_TreeSupport",
        "short_title": "Plate 5: 7x Pagoda Maple Decks",
        "subtitle": "Golden-Olive PLA · Tree (Plate Only, Z=0.25)",
        "instances": p5_insts,
    })

    # Plate 6: 4 neat 5x5 quadrants (25x each = 100 universal tokens!)
    p6_insts = []
    pitch, aisle = 14.5, 6.0
    for q_oid, qx_s, qy_s, q_hex in [
        (oid_t1, -1, +1, "#C83428"), (oid_t2, +1, +1, "#DE5B26"),
        (oid_t3, -1, -1, "#E5AE24"), (oid_t4, +1, -1, "#DF7A20"),
    ]:
        q_cx = 128.0 + qx_s * (2.5 * pitch + 0.5 * aisle)
        q_cy = 128.0 + qy_s * (2.5 * pitch + 0.5 * aisle)
        for r in range(5):
            for c in range(5):
                p6_insts.append(make_inst(q_oid, q_cx + (c - 2.0) * pitch, q_cy + (r - 2.0) * pitch, tint_hex=q_hex))
    plates.append({
        "plate_id": 6, "name": "P6_100x_Autumn_Tokens_4x25",
        "short_title": "Plate 6: 100x 3-Rib Tokens",
        "subtitle": "4x25 Quadrants (Maple · Red · Ginkgo · Birch)",
        "instances": p6_insts,
    })
    plates.append({
        "plate_id": 7, "name": "P7_SkyBlue_Woodland_Creek_Ribbon",
        "short_title": "Plate 7: Blue Creek Ribbon",
        "subtitle": "Sky-Blue/Aqua PLA · 10-min Drop-In · 0 Supp",
        "instances": [make_inst(oid_crk, 128.0, 128.0)],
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

    # Verify Plate 3 and Plate 4 parts do not overlap on the print bed!
    for pl in (plates[2], plates[3]):
        insts = pl["instances"]
        for i in range(len(insts)):
            for j in range(i + 1, len(insts)):
                a, b = insts[i], insts[j]
                dax, day, _ = meshes[a["object_id"]]["dims"]
                dbx, dby, _ = meshes[b["object_id"]]["dims"]
                sep_x = abs(a["local_x"] - b["local_x"]) - 0.5 * (dax + dbx)
                sep_y = abs(a["local_y"] - b["local_y"]) - 0.5 * (day + dby)
                assert max(sep_x, sep_y) >= 4.0, (
                    f"Plate {pl['plate_id']} bed crowding between {meshes[a['object_id']]['name']} and "
                    f"{meshes[b['object_id']]['name']}: sep_x={sep_x:.1f}, sep_y={sep_y:.1f}"
                )

    rels_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">']
    model_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}" requiredextensions="p">',
        ' <metadata name="Application">BambuStudio-01.09.07.52</metadata>',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        ' <metadata name="Title">Autumn Woodland Vipaka v3.5 — 7-Plate Algonquin Grove Project</metadata>',
        ' <resources>',
    ]
    cfg_lines = ['<?xml version="1.0" encoding="UTF-8"?>', '<config>']

    for oid in sorted(meshes):
        m = meshes[oid]
        wrapper_id = 100 + oid
        obj_rel_path = f"/3D/Objects/object_{oid}.model"
        rels_lines.append(f' <Relationship Target="{obj_rel_path}" Id="rel-{oid}" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>')
        model_lines.extend([
            f'  <object id="{wrapper_id}" p:UUID="{m["comp_uuid"]}" type="model">',
            '   <components>',
            f'    <component p:path="{obj_rel_path}" objectid="{oid}" p:UUID="{m["part_uuid"]}" transform="1 0 0 0 1 0 0 0 1 0 0 0"/>',
            '   </components>',
            '  </object>',
        ])
        cfg_lines.append(f' <object id="{wrapper_id}">')
        cfg_lines.append(f'  <metadata key="name" value="{m["name"]}"/>')
        cfg_lines.append(f'  <metadata key="extruder" value="{m["extruder"]}"/>')
        for k_ov, v_ov in m["overrides"].items():
            cfg_lines.append(f'  <metadata key="{k_ov}" value="{v_ov}"/>')
        cfg_lines.append(f'  <part id="{oid}" subtype="normal_part">')
        cfg_lines.append(f'   <metadata key="name" value="{m["name"]}"/>')
        cfg_lines.append('   <metadata key="matrix" value="1 0 0 0 0 1 0 0 0 0 1 0 0 0 0 1"/>')
        cfg_lines.append(f'   <metadata key="source_file" value="{m["name"]}.stl"/>')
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
            oid = inst["object_id"]; wrapper_id = 100 + oid
            inst_id = inst_counter[wrapper_id]; inst_counter[wrapper_id] += 1; identify_id += 1
            wx, wy, wz = ox + inst["local_x"], oy + inst["local_y"], inst["local_z"]
            xf = f"1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}"
            item_uuid = _det_uuid(f"item_{pid}_{wrapper_id}_{inst_id}")
            model_lines.append(f'  <item objectid="{wrapper_id}" p:UUID="{item_uuid}" transform="{xf}" printable="1"/>')
            cfg_lines.append('  <model_instance>')
            cfg_lines.append(f'   <metadata key="object_id" value="{wrapper_id}"/>')
            cfg_lines.append(f'   <metadata key="instance_id" value="{inst_id}"/>')
            cfg_lines.append(f'   <metadata key="identify_id" value="{identify_id}"/>')
            cfg_lines.append('  </model_instance>')
            assemble_lines.append(f'  <assemble_item object_id="{wrapper_id}" instance_id="{inst_id}" transform="{xf}" offset="0 0 0"/>')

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
        "wall_loops": "2",
        "sparse_infill_density": "15%",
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

    fixed_dt = (2026, 12, 3, 0, 0, 0)

    def _write(zf: zipfile.ZipFile, name: str, data: bytes):
        zi = zipfile.ZipInfo(name, date_time=fixed_dt)
        zi.compress_type = zipfile.ZIP_DEFLATED; zi.external_attr = 0o644 << 16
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
    tot_inst = sum(len(p["instances"]) for p in plates)
    print(f"  [Written] {out_3mf} ({size_mib:.2f} MiB | {len(plates)} plates | {len(meshes)} unique meshes | {tot_inst} instances)")
    assert size_mib < 50.0, f"3MF exceeds 50 MiB limit: {size_mib:.2f} MiB!"

    verify_3mf(out_3mf, len(plates), len(meshes), tot_inst)
    save_contact_sheet(out_3mf, plates, OUT_SHEET)
    return {"path": out_3mf, "size_mib": round(size_mib, 2), "plates": len(plates), "unique_meshes": len(meshes)}


def verify_3mf(path_3mf: str, exp_plates: int, exp_meshes: int, exp_instances: int) -> None:
    with zipfile.ZipFile(path_3mf, "r") as zf:
        assert zf.testzip() is None
        names = set(zf.namelist())
        for req in ("[Content_Types].xml", "_rels/.rels", "3D/_rels/3dmodel.model.rels", "3D/3dmodel.model",
                    "Metadata/model_settings.config", "Metadata/project_settings.config"):
            assert req in names
        assert not any(n.endswith(".gcode") for n in names)

        root_m = ET.fromstring(zf.read("3D/3dmodel.model"))
        ns = {"m": NS_3MF, "p": NS_PROD}
        assert root_m.attrib.get("requiredextensions") == "p"
        items = root_m.findall("./m:build/m:item", ns)
        assert len(items) == exp_instances

        seen_global_ids = set()
        wrapper_to_mesh = {}
        for w_obj in root_m.findall("./m:resources/m:object", ns):
            wid = int(w_obj.attrib["id"])
            assert wid not in seen_global_ids
            seen_global_ids.add(wid)
            comps = w_obj.findall("./m:components/m:component", ns)
            assert len(comps) == 1
            wrapper_to_mesh[wid] = (comps[0].attrib[f"{{{NS_PROD}}}path"].lstrip("/"), int(comps[0].attrib["objectid"]))

        cfg = ET.fromstring(zf.read("Metadata/model_settings.config"))
        cfg_plates = cfg.findall("./plate")
        assert len(cfg_plates) == exp_plates
        assert sum(1 for obj in cfg.findall("./object")
                   if any(md.attrib.get("key") == "enable_support" and md.attrib.get("value") == "1" for md in obj.findall("./metadata"))) == 7
        assert sum(1 for obj in cfg.findall("./object")
                   if any(md.attrib.get("key") == "fuzzy_skin" and md.attrib.get("value") == "external" for md in obj.findall("./metadata"))) == 1

        mesh_dims_by_id = {}
        for oid in range(1, exp_meshes + 1):
            sub_root = ET.fromstring(zf.read(f"3D/Objects/object_{oid}.model"))
            sub_id = int(sub_root.findall("./m:resources/m:object", ns)[0].attrib["id"])
            assert sub_id == oid and sub_id not in seen_global_ids
            seen_global_ids.add(sub_id)
            vs = sub_root.findall(".//m:vertex", ns)
            xs = [float(v.attrib["x"]) for v in vs]; ys = [float(v.attrib["y"]) for v in vs]; zs = [float(v.attrib["z"]) for v in vs]
            mesh_dims_by_id[sub_id] = (round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1), round(max(zs) - min(zs), 1))

        pot_dims = mesh_dims_by_id[1]
        asm_by_key = {(int(ai.attrib["object_id"]), int(ai.attrib["instance_id"])): tuple(float(t) for t in ai.attrib["transform"].split()[9:12])
                      for ai in cfg.findall("./assemble/assemble_item")}
        build_by_key = {}
        b_cnt = defaultdict(int)
        for it in items:
            wid = int(it.attrib["objectid"]); iid = b_cnt[wid]; b_cnt[wid] += 1
            build_by_key[(wid, iid)] = tuple(float(t) for t in it.attrib["transform"].split()[9:12])

        for pl_el in cfg_plates:
            pid = int(next(m.attrib["value"] for m in pl_el.findall("./metadata") if m.attrib["key"] == "plater_id"))
            ox, oy = plate_origin_xy(pid, exp_plates)
            pl_wids = set()
            for mi in pl_el.findall("./model_instance"):
                wid = int(next(m.attrib["value"] for m in mi.findall("./metadata") if m.attrib["key"] == "object_id"))
                iid = int(next(m.attrib["value"] for m in mi.findall("./metadata") if m.attrib["key"] == "instance_id"))
                pl_wids.add(wid)
                bx, by, bz = build_by_key[(wid, iid)]
                ax, ay, az = asm_by_key[(wid, iid)]
                assert abs(bx - ax) < 1e-3 and abs(by - ay) < 1e-3 and abs(bz - az) < 1e-3
                mid = wrapper_to_mesh[wid][1]; dx, dy, _ = mesh_dims_by_id[mid]
                lx, ly = bx - ox, by - oy
                assert (lx - 0.5 * dx) >= 3.0 and (lx + 0.5 * dx) <= BED_MM - 3.0
                assert (ly - 0.5 * dy) >= 3.0 and (ly + 0.5 * dy) <= BED_MM - 3.0
            resolved = [(wid, wrapper_to_mesh[wid][1], mesh_dims_by_id[wrapper_to_mesh[wid][1]]) for wid in sorted(pl_wids)]
            if pid > 1:
                for _, mid, dims in resolved:
                    assert mid != 1 and dims != pot_dims
            print(f"  [Plate {pid} Verified @ ({ox:5.1f},{oy:6.1f})] {len(pl_el.findall('./model_instance')):3d} inst -> meshes={[(mid, d) for _, mid, d in resolved]}")

        assert len(seen_global_ids) == 2 * exp_meshes
    print(f"  [PASS] Globally unique IDs ({2*exp_meshes}/{2*exp_meshes}) + 3-col Bambu grid + 7 plates verified!")


def save_contact_sheet(path_3mf: str, plates: List[Dict], out_png: str) -> None:
    thumbs = []
    with zipfile.ZipFile(path_3mf, "r") as zf:
        for pl in plates:
            with Image.open(io.BytesIO(zf.read(f"Metadata/plate_{pl['plate_id']}.png"))) as im:
                thumbs.append((pl, im.convert("RGB").resize((320, 320), Image.Resampling.LANCZOS)))

    cols, rows = 4, 2
    pad = 18
    cell_w, cell_h = 340, 392
    canvas = Image.new("RGB", (pad + cols * cell_w, 84 + rows * cell_h + pad), (20, 22, 27))
    draw = ImageDraw.Draw(canvas)
    try:
        f_hdr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
        f_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 14)
        f_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
        f_sm  = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        f_hdr = f_sub = f_lbl = f_sm = ImageFont.load_default()

    draw.text((pad, 14), "Autumn Woodland Vipaka v3.5 (Option A: Algonquin 3-Tree Grove) — autumn_maple_a1_plates.3mf", fill=(246, 240, 232), font=f_hdr)
    draw.text((pad, 48), "7 Ready-to-Slice Bambu Lab A1 Plates · Plate 1 Fuzzy Skin (0.25mm) · Plate 5 Tree Auto (Plate Only, Z=0.25) · Zero Rock!", fill=(238, 186, 146), font=f_sub)

    for idx, (pl, pim) in enumerate(thumbs):
        r, c = divmod(idx, cols)
        x0 = pad + c * cell_w; y0 = 86 + r * cell_h
        canvas.paste(pim, (x0, y0))
        draw.text((x0, y0 + 328), pl["short_title"], fill=(242, 236, 226), font=f_lbl)
        draw.text((x0, y0 + 350), pl["subtitle"], fill=(176, 184, 196), font=f_sm)

    # Info card in slot #8 (bottom-right)
    x0 = pad + 3 * cell_w; y0 = 86 + 1 * cell_h
    draw.rounded_rectangle([x0, y0, x0 + 320, y0 + 320], radius=12, fill=(32, 35, 42), outline=(66, 72, 84), width=2)
    notes = [
        "Algonquin Grove Quick Guide",
        "",
        "- Open autumn_maple_a1_plates.3mf",
        "- Plate 1: Pre-set Fuzzy Skin 0.25mm",
        "- Plate 2: Smooth Woodland Floor",
        "- Plate 3: Bridge + Stump Squirrel",
        "- Plate 4: 3 Poka-Yoke Grove Trunks",
        "  (3 distinct hex sizes — foolproof!)",
        "- Plate 5: 7 Pagoda Decks (Tree Auto)",
        "  count 1–7 hub pips underneath!",
        "- Plate 6: 4x25 3-Rib Autumn Tokens",
        "- Plate 7: Optional Blue Creek Ribbon",
    ]
    for li, ln in enumerate(notes):
        draw.text((x0 + 18, y0 + 16 + li * 23), ln, fill=(240, 234, 224) if li == 0 else (196, 204, 216), font=f_lbl if li == 0 else f_sm)

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    canvas.save(out_png, optimize=True)
    print(f"  [Sheet] Saved 7-plate contact sheet -> {out_png}")


if __name__ == "__main__":
    build_autumn_3mf()
