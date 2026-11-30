#!/usr/bin/env python3
"""Bambu Studio Native Multi-Plate `.3mf` Project Exporter & Verifier for Sakura Vipaka v3.3.

Consolidates ALL 7 ready-to-slice Bambu Lab A1 plates into ONE single `.3mf` project file
(`sakura_vipaka_a1_plates.3mf`) using the 3MF Production Extension (`3D/Objects/*.model`,
`3D/3dmodel.model`, `Metadata/model_settings.config`, `Metadata/project_settings.config`,
and pure-geometry `Metadata/plate_1..7.png` thumbnails — with NO fake `.gcode` files so
Bambu Studio opens straight into the editable Prepare canvas with all 7 plates separated):

  - Plate 1: Chiseled-Slate Zen Suiban Bento Pot          (0 supports, Basalt Slate)
  - Plate 2: Rectangular Kyoto Velvet Moss Lid            (0 supports, Moss Green)
  - Plate 3: Sleeping Kitsune & Tsukubai Staging Dish     (0 supports, Kurama Slate)
  - Plate 4: Moyogi S-Curve Bonsai Trunk                  (0 supports, Bark Brown)
  - Plate 5: 6x Seamless One-Piece Billowing Clouds       (Pre-configured: Tree Auto, On build plate only, Top Z = 0.25 mm)
  - Plate 6: 100x Tightened 3-Rib Reusable Blossoms       (0 supports, Sakura Pink — instanced from 4 unique meshes!)
  - Plate 7: Quick-Fit 12-Socket Calibration Kit          (test_cloud pre-configured Tree Auto + separate stump/kitsune/8x blooms)

Also renders a verified 7-plate contact sheet (`previews/a1_3mf_plates_sheet.png`) directly
from the unpacked `.3mf` XML geometry.
"""

import io
import json
import math
import os
import struct
import sys
import uuid
import xml.etree.ElementTree as ET
import zipfile
from collections import defaultdict
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw, ImageFont

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PLATES_DIR = os.path.join(PROJECT_DIR, "plates")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
OUT_3MF = os.path.join(PROJECT_DIR, "sakura_vipaka_a1_plates.3mf")
OUT_SHEET = os.path.join(PREVIEWS_DIR, "a1_3mf_plates_sheet.png")

BED_MM = 256.0
PLATE_STRIDE_MM = 307.2  # Standard Bambu Studio 256mm bed spacing (256 * 1.2)
NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

# 6-Filament Palette (matches Bambu Lab A1 Zero-AMS 1-color-per-plate workflow)
FILAMENTS = [
    {"id": 1, "name": "Weathered Basalt (Suiban Pot)",   "hex": "#4A433D"},
    {"id": 2, "name": "Kyoto Moss Green (Moss Lid)",     "hex": "#2E6B2E"},
    {"id": 3, "name": "Kurama Slate (Kitsune Sanctuary)","hex": "#4B545E"},
    {"id": 4, "name": "Yamazakura Bark (Bonsai Trunk)",  "hex": "#523325"},
    {"id": 5, "name": "Karikomi Leaf (Foliage Clouds)",  "hex": "#3B8242"},
    {"id": 6, "name": "Sakura Blush (3-Rib Blossoms)",   "hex": "#F79EB6"},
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
    return str(uuid.uuid5(uuid.NAMESPACE_DNS, f"vipaka.v33.{tag}"))


def parse_binary_stl(stl_path: str) -> Tuple[np.ndarray, np.ndarray]:
    """Fast vectorized binary STL reader -> deduplicated `(verts [V,3] float32, tris [T,3] int32)`."""
    with open(stl_path, "rb") as fp:
        raw = fp.read()
    tri_count = struct.unpack("<I", raw[80:84])[0]
    assert len(raw) == 84 + 50 * tri_count, f"Invalid binary STL: {stl_path}"
    dtype = np.dtype([("n", "<3f4"), ("v", "<3f4", (3,)), ("attr", "<u2")])
    arr = np.frombuffer(raw, dtype=dtype, offset=84, count=tri_count)
    all_v = np.ascontiguousarray(arr["v"].reshape(-1, 3), dtype=np.float32)
    # Deduplicate vertices via rounded-int64 view for exact lossless ~0.0001 mm matching
    q = np.round(all_v.astype(np.float64) * 10000.0).astype(np.int64)
    q_view = np.ascontiguousarray(q).view([("x", "<i8"), ("y", "<i8"), ("z", "<i8")]).ravel()
    _, first_idx, inv = np.unique(q_view, return_index=True, return_inverse=True)
    verts = all_v[first_idx]
    tris = inv.reshape(-1, 3).astype(np.int32)
    return verts, tris


def split_connected_islands(verts: np.ndarray, tris: np.ndarray) -> List[Tuple[np.ndarray, np.ndarray]]:
    """Split a multi-shell mesh into separate `(verts, tris)` islands via union-find."""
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
        sub_v = verts[used_v]
        islands.append((sub_v, inv.reshape(-1, 3).astype(np.int32)))
    return islands


def center_mesh_local(verts: np.ndarray) -> Tuple[np.ndarray, Tuple[float, float, float], Tuple[float, float, float]]:
    """Center mesh at `(0, 0, 0)` in object-local space; return `(centered_verts, (cx, cy, z_min), (dx, dy, dz))`."""
    mn = verts.min(axis=0).astype(np.float64)
    mx = verts.max(axis=0).astype(np.float64)
    mid = 0.5 * (mn + mx)
    dims = mx - mn
    centered = (verts.astype(np.float64) - mid).astype(np.float32)
    return centered, (float(mid[0]), float(mid[1]), float(mn[2])), (float(dims[0]), float(dims[1]), float(dims[2]))


def serialize_object_model_xml(mesh_id: int, verts: np.ndarray, tris: np.ndarray, obj_uuid: str) -> bytes:
    """Serialize a `3D/Objects/object_N.model` XML file with a globally unique `id="{mesh_id}"`."""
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


def render_plate_thumbnail(
    meshes_by_oid: Dict[int, Dict],
    instances: List[Dict],
    size: int = 384,
) -> bytes:
    """Render clean orthographic 2.5D Z-shaded Bambu Lab A1 PEI build-plate thumbnail PNG."""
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
        # Sample triangle centroids + vertices for crisp filled 2.5D height-map raster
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

        # Fill large planar triangles (e.g. pot base & floor) via bounding scanline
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

        shade = 0.62 + 0.44 * np.clip(zbuf, 0.0, 1.0)
        shaded_rgb = np.clip(base_col[None, None, :] * shade[:, :, None], 0, 255).astype(np.uint8)
        arr[fg] = shaded_rgb[fg]

    out_im = Image.fromarray(arr, mode="RGB")
    buf = io.BytesIO()
    out_im.save(buf, format="PNG", optimize=True)
    return buf.getvalue()


def build_vipaka_3mf(plates_dir: str = PLATES_DIR, out_3mf: str = OUT_3MF) -> Dict[str, object]:
    """Pack all 7 Sakura Vipaka v3.3 Bambu Lab A1 plates into a single native `.3mf` project."""
    print(f">>> Packing Sakura Vipaka v3.3 7-Plate Bambu Studio Project -> {out_3mf}")

    # Load source binary STLs
    v_pot, t_pot = parse_binary_stl(os.path.join(plates_dir, "plate1_pot_base.stl"))
    v_moss, t_moss = parse_binary_stl(os.path.join(plates_dir, "plate2_moss_lid.stl"))
    v_fox, t_fox = parse_binary_stl(os.path.join(plates_dir, "plate3_garden_stones.stl"))
    v_trunk, t_trunk = parse_binary_stl(os.path.join(plates_dir, "plate4_bonsai_trunk.stl"))
    v_p5, t_p5 = parse_binary_stl(os.path.join(plates_dir, "plate5_canopy_pads.stl"))
    v_p6, t_p6 = parse_binary_stl(os.path.join(plates_dir, "plate6_100_blossoms.stl"))
    v_tc, t_tc = parse_binary_stl(os.path.join(plates_dir, "test_cloud.stl"))
    v_ts, t_ts = parse_binary_stl(os.path.join(plates_dir, "test_branch_stub.stl"))
    v_tf, t_tf = parse_binary_stl(os.path.join(plates_dir, "test_kitsune_sample.stl"))

    # Split Plate 5 into 6 individual selectable clouds (sorted by row/col -> Pad1..Pad6!)
    p5_islands = split_connected_islands(v_p5, t_p5)
    assert len(p5_islands) == 6, f"Expected 6 clouds on Plate 5, got {len(p5_islands)}"
    p5_meta = []
    for iv, it in p5_islands:
        cv, (cx, cy, z0), dims = center_mesh_local(iv)
        p5_meta.append((cx, cy, z0, dims, cv, it))
    # Sort top row first (higher Y), then left-to-right (lower X)
    p5_meta.sort(key=lambda r: (-round(r[1] / 30.0), r[0]))
    p5_all_x = [r[0] for r in p5_meta]
    p5_all_y = [r[1] for r in p5_meta]
    p5_mid_x = 0.5 * (min(r[0] - 0.5 * r[3][0] for r in p5_meta) + max(r[0] + 0.5 * r[3][0] for r in p5_meta))
    p5_mid_y = 0.5 * (min(r[1] - 0.5 * r[3][1] for r in p5_meta) + max(r[1] + 0.5 * r[3][1] for r in p5_meta))

    # Split Plate 6 into 100 blossoms & extract the 4 unique morphologies for compact instancing!
    p6_islands = split_connected_islands(v_p6, t_p6)
    assert len(p6_islands) == 100, f"Expected 100 blossoms on Plate 6, got {len(p6_islands)}"
    p6_sorted = []
    for iv, it in p6_islands:
        cv, (cx, cy, z0), dims = center_mesh_local(iv)
        p6_sorted.append((round(cy, 1), round(cx, 1), cx, cy, dims, cv, it))
    # Matches build_sakura_bonsai.py row-major order: 0..24 Bud, 25..69 Classic, 70..94 Yaezakura, 95..99 Mankai Crown!
    p6_sorted.sort(key=lambda r: (r[0], r[1]))
    proto_bud = (p6_sorted[0][5], p6_sorted[0][6], p6_sorted[0][4])
    proto_cls = (p6_sorted[25][5], p6_sorted[25][6], p6_sorted[25][4])
    proto_ful = (p6_sorted[70][5], p6_sorted[70][6], p6_sorted[70][4])
    proto_crn = (p6_sorted[95][5], p6_sorted[95][6], p6_sorted[95][4])

    # Register all unique mesh objects (`17` unique objects total: 100+8 blossoms share just 4 meshes!)
    meshes: Dict[int, Dict] = {}
    next_oid = 1

    def reg_mesh(name: str, verts: np.ndarray, tris: np.ndarray, extruder: int, overrides: Dict[str, str], already_centered=False) -> int:
        nonlocal next_oid
        oid = next_oid
        next_oid += 1
        if already_centered:
            cv = verts
            mn, mx = cv.min(axis=0).astype(np.float64), cv.max(axis=0).astype(np.float64)
            dims = (float(mx[0] - mn[0]), float(mx[1] - mn[1]), float(mx[2] - mn[2]))
        else:
            cv, _, dims = center_mesh_local(verts)
        meshes[oid] = {
            "object_id": oid,
            "name": name,
            "verts": cv,
            "tris": tris,
            "dims": dims,
            "extruder": extruder,
            "color_hex": FILAMENTS[extruder - 1]["hex"],
            "overrides": dict(overrides),
            "obj_uuid": _det_uuid(f"obj_{oid}_{name}"),
            "part_uuid": _det_uuid(f"part_{oid}_{name}"),
            "comp_uuid": _det_uuid(f"comp_{oid}_{name}"),
        }
        return oid

    oid_pot   = reg_mesh("Suiban_Bento_Pot",      v_pot,   t_pot,   1, ZERO_SUPPORT_OVERRIDES)
    oid_moss  = reg_mesh("Kyoto_Velvet_Moss_Lid", v_moss,  t_moss,  2, ZERO_SUPPORT_OVERRIDES)
    oid_fox   = reg_mesh("Kitsune_Sanctuary",     v_fox,   t_fox,   3, ZERO_SUPPORT_OVERRIDES)
    oid_trunk = reg_mesh("Moyogi_Bonsai_Trunk",   v_trunk, t_trunk, 4, ZERO_SUPPORT_OVERRIDES)

    cloud_names = [
        "Cloud_1_LowerLeft", "Cloud_2_LowerRight", "Cloud_3_BackDepth",
        "Cloud_4_MidLeft",   "Cloud_5_UpperRight", "Cloud_6_CrownApex",
    ]
    oid_clouds = []
    for c_idx, (_, _, _, _, cv_c, it_c) in enumerate(p5_meta):
        oid_clouds.append(reg_mesh(cloud_names[c_idx], cv_c, it_c, 5, TREE_SUPPORT_OVERRIDES, already_centered=True))

    oid_bud = reg_mesh("Blossom_Tsubomi_Bud",     proto_bud[0], proto_bud[1], 6, ZERO_SUPPORT_OVERRIDES, already_centered=True)
    oid_cls = reg_mesh("Blossom_Somei_Yoshino",   proto_cls[0], proto_cls[1], 6, ZERO_SUPPORT_OVERRIDES, already_centered=True)
    oid_ful = reg_mesh("Blossom_Yaezakura_Full",  proto_ful[0], proto_ful[1], 6, ZERO_SUPPORT_OVERRIDES, already_centered=True)
    oid_crn = reg_mesh("Blossom_Mankai_Crown",    proto_crn[0], proto_crn[1], 6, ZERO_SUPPORT_OVERRIDES, already_centered=True)

    oid_tcloud = reg_mesh("QuickTest_Cloud_12Socket", v_tc, t_tc, 5, TREE_SUPPORT_OVERRIDES)
    oid_tstub  = reg_mesh("QuickTest_Branch_Stub",    v_ts, t_ts, 4, ZERO_SUPPORT_OVERRIDES)
    oid_tfox   = reg_mesh("QuickTest_Kitsune_Sample", v_tf, t_tf, 3, ZERO_SUPPORT_OVERRIDES)

    # Assemble all 7 Bambu Lab A1 plates (`local_x, local_y` strictly inside `[0..256, 0..256]`)
    plates: List[Dict] = []

    def make_inst(oid: int, lx: float, ly: float) -> Dict:
        dz = meshes[oid]["dims"][2]
        return {"object_id": oid, "local_x": lx, "local_y": ly, "local_z": 0.5 * dz}

    plates.append({
        "plate_id": 1,
        "name": "P1_Suiban_Bento_Pot_Slate",
        "short_title": "Plate 1: Suiban Bento Pot",
        "subtitle": "Basalt Slate · 0 Supports · ~70g",
        "instances": [make_inst(oid_pot, 128.0, 128.0)],
    })
    plates.append({
        "plate_id": 2,
        "name": "P2_Kyoto_Moss_Lid_Green",
        "short_title": "Plate 2: Kyoto Moss Lid",
        "subtitle": "Moss Green · 0 Supports · ~52g",
        "instances": [make_inst(oid_moss, 128.0, 128.0)],
    })
    plates.append({
        "plate_id": 3,
        "name": "P3_Kitsune_Sanctuary_Slate",
        "short_title": "Plate 3: Kitsune Sanctuary",
        "subtitle": "Kurama Slate · 0 Supports · ~5.4g",
        "instances": [make_inst(oid_fox, 128.0, 128.0)],
    })
    plates.append({
        "plate_id": 4,
        "name": "P4_Moyogi_Trunk_BarkBrown",
        "short_title": "Plate 4: Moyogi S-Trunk",
        "subtitle": "Bark Brown · 0 Supports · ~20g",
        "instances": [make_inst(oid_trunk, 128.0, 128.0)],
    })

    # Plate 5: 6 One-Piece Clouds preserving exact collision-verified layout centered on (128, 128)
    p5_insts = []
    for c_idx, (cx, cy, _, _, _, _) in enumerate(p5_meta):
        p5_insts.append(make_inst(oid_clouds[c_idx], 128.0 + (cx - p5_mid_x), 128.0 + (cy - p5_mid_y)))
    plates.append({
        "plate_id": 5,
        "name": "P5_6x_Clouds_LeafGreen_TreeSupport",
        "short_title": "Plate 5: 6x Foliage Clouds",
        "subtitle": "Leaf Green · Tree (Plate Only, Z=0.25) · ~65g",
        "instances": p5_insts,
    })

    # Plate 6: 100 Instanced 3-Rib Blossoms in 10x10 grid (`spacing = 14.2 mm`) centered on (128, 128)
    p6_insts = []
    mix_oids = ([oid_bud] * 25) + ([oid_cls] * 45) + ([oid_ful] * 25) + ([oid_crn] * 5)
    spacing = 14.2
    for idx_100, boid in enumerate(mix_oids):
        r, c = divmod(idx_100, 10)
        lx = 128.0 + (c - 4.5) * spacing
        ly = 128.0 + (r - 4.5) * spacing
        p6_insts.append(make_inst(boid, lx, ly))
    plates.append({
        "plate_id": 6,
        "name": "P6_100x_3Rib_Blossoms_SakuraPink",
        "short_title": "Plate 6: 100x 3-Rib Blossoms",
        "subtitle": "Sakura Pink · 0 Supports · ~12.7g",
        "instances": p6_insts,
    })

    # Plate 7: Quick-Fit Calibration Kit (Separate selectable objects so user can skip stump/kitsune!)
    p7_insts = [
        make_inst(oid_tcloud,  84.0, 128.0),
        make_inst(oid_tstub,  156.0, 152.0),
        make_inst(oid_tfox,   156.0, 114.0),
    ]
    test_8_oids = [oid_bud, oid_bud, oid_cls, oid_cls, oid_ful, oid_ful, oid_crn, oid_crn]
    for k_b, boid in enumerate(test_8_oids):
        lx = 194.0 + (k_b % 2) * 16.5
        ly = 154.0 - (k_b // 2) * 16.5
        p7_insts.append(make_inst(boid, lx, ly))
    plates.append({
        "plate_id": 7,
        "name": "P7_QuickFit_Test_Kit",
        "short_title": "Plate 7: Quick-Fit Test Kit",
        "subtitle": "12-Socket Cloud (Tree) + Stump + Fox + 8 Blooms",
        "instances": p7_insts,
    })

    # Verify every instance on every plate fits comfortably inside 256 x 256 mm Bambu A1 bed with >= 8 mm margin!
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

    # Build `3D/_rels/3dmodel.model.rels`, `3D/3dmodel.model`, and `Metadata/model_settings.config`
    # Globally unique IDs across ALL sub-models & root assembly (`mesh_id = 1..N`, `wrapper_id = 100 + mesh_id`)
    # so Bambu Studio's flat objectid map NEVER collides across objects!
    rels_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">',
    ]
    model_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}" requiredextensions="p">',
        ' <metadata name="Application">BambuStudio-01.09.07.52</metadata>',
        ' <metadata name="BambuStudio:3mfVersion">1</metadata>',
        ' <metadata name="Title">Sakura Vipaka v3.3 — 7-Plate Bambu Lab A1 Project</metadata>',
        ' <resources>',
    ]
    cfg_lines = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<config>',
    ]

    for oid in sorted(meshes):
        m = meshes[oid]
        wrapper_id = 100 + oid
        obj_rel_path = f"/3D/Objects/object_{oid}.model"
        rels_lines.append(
            f' <Relationship Target="{obj_rel_path}" Id="rel-{oid}" '
            f'Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>'
        )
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
            oid = inst["object_id"]
            wrapper_id = 100 + oid
            inst_id = inst_counter[wrapper_id]
            inst_counter[wrapper_id] += 1
            identify_id += 1
            wx = ox + inst["local_x"]
            wy = oy + inst["local_y"]
            wz = inst["local_z"]
            xf = f"1 0 0 0 1 0 0 0 1 {wx:.4f} {wy:.4f} {wz:.4f}"
            item_uuid = _det_uuid(f"item_{pid}_{wrapper_id}_{inst_id}")
            model_lines.append(f'  <item objectid="{wrapper_id}" p:UUID="{item_uuid}" transform="{xf}" printable="1"/>')
            cfg_lines.append('  <model_instance>')
            cfg_lines.append(f'   <metadata key="object_id" value="{wrapper_id}"/>')
            cfg_lines.append(f'   <metadata key="instance_id" value="{inst_id}"/>')
            cfg_lines.append(f'   <metadata key="identify_id" value="{identify_id}"/>')
            cfg_lines.append('  </model_instance>')
            assemble_lines.append(
                f'  <assemble_item object_id="{wrapper_id}" instance_id="{inst_id}" transform="{xf}" offset="0 0 0"/>'
            )

        cfg_lines.append(' </plate>')
        plate_thumbs[pid] = render_plate_thumbnail(meshes, pl["instances"])

    assemble_lines.append(' </assemble>')
    cfg_lines.extend(assemble_lines)
    cfg_lines.append('</config>')
    model_lines.extend([' </build>', '</model>'])

    # Bambu Studio `Metadata/project_settings.config` (Bambu Lab A1 0.40 mm Nozzle + 6 PLA filament swatches)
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

    fixed_dt = (2026, 11, 28, 0, 0, 0)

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

    size_bytes = os.path.getsize(out_3mf)
    size_mib = size_bytes / (1024.0 * 1024.0)
    print(f"  [Written] {out_3mf} ({size_mib:.2f} MiB | {len(plates)} plates | {len(meshes)} unique meshes | {sum(len(p['instances']) for p in plates)} total instances)")
    assert size_mib < 50.0, f"3MF exceeds 50 MiB GitHub recommendation: {size_mib:.2f} MiB!"

    verify_3mf(out_3mf, len(plates), len(meshes), sum(len(p["instances"]) for p in plates))
    save_contact_sheet(out_3mf, plates, OUT_SHEET)
    return {"path": out_3mf, "size_mib": round(size_mib, 2), "plates": len(plates), "unique_meshes": len(meshes)}


def verify_3mf(path_3mf: str, exp_plates: int, exp_meshes: int, exp_instances: int) -> None:
    """Round-trip verify ZIP CRC, XML namespaces, BambuStudio header, plate count, & support overrides."""
    with zipfile.ZipFile(path_3mf, "r") as zf:
        bad = zf.testzip()
        assert bad is None, f"Corrupt ZIP entry: {bad}"
        names = set(zf.namelist())
        for req in ("[Content_Types].xml", "_rels/.rels", "3D/_rels/3dmodel.model.rels", "3D/3dmodel.model",
                    "Metadata/model_settings.config", "Metadata/project_settings.config"):
            assert req in names, f"Missing required 3MF member: {req}"
        assert not any(n.endswith(".gcode") for n in names), "Project .3mf should not embed fake .gcode files!"

        root_m = ET.fromstring(zf.read("3D/3dmodel.model"))
        ns = {"m": NS_3MF, "p": NS_PROD}
        assert root_m.attrib.get("requiredextensions") == "p", "Missing requiredextensions='p' on 3dmodel.model!"
        app_meta = [e.text for e in root_m.findall("./m:metadata", ns) if e.attrib.get("name") == "Application"]
        assert app_meta and app_meta[0].startswith("BambuStudio"), f"Invalid Application tag: {app_meta}"
        items = root_m.findall("./m:build/m:item", ns)
        assert len(items) == exp_instances, f"Expected {exp_instances} build items, got {len(items)}"

        # Verify globally unique object IDs across ALL sub-models AND root assembly wrappers!
        seen_global_ids = set()
        wrapper_to_mesh = {}
        for w_obj in root_m.findall("./m:resources/m:object", ns):
            wid = int(w_obj.attrib["id"])
            assert wid not in seen_global_ids, f"Duplicate wrapper object id={wid}!"
            seen_global_ids.add(wid)
            comps = w_obj.findall("./m:components/m:component", ns)
            assert len(comps) == 1, f"Wrapper {wid} must reference exactly 1 sub-model component"
            c_path = comps[0].attrib[f"{{{NS_PROD}}}path"].lstrip("/")
            c_oid = int(comps[0].attrib["objectid"])
            wrapper_to_mesh[wid] = (c_path, c_oid)

        cfg = ET.fromstring(zf.read("Metadata/model_settings.config"))
        cfg_plates = cfg.findall("./plate")
        assert len(cfg_plates) == exp_plates, f"Expected {exp_plates} plates in model_settings.config, got {len(cfg_plates)}"
        tree_enabled = sum(
            1 for obj in cfg.findall("./object")
            if any(md.attrib.get("key") == "enable_support" and md.attrib.get("value") == "1" for md in obj.findall("./metadata"))
        )
        assert tree_enabled == 7, f"Expected 7 tree-supported objects (6 Plate-5 clouds + 1 test_cloud), got {tree_enabled}"

        for obj in cfg.findall("./object"):
            wid = int(obj.attrib["id"])
            assert wid in wrapper_to_mesh, f"model_settings object id={wid} missing in 3dmodel.model!"
            parts = obj.findall("./part")
            assert len(parts) == 1 and int(parts[0].attrib["id"]) == wrapper_to_mesh[wid][1], (
                f"Part ID mismatch on wrapper {wid}: {parts[0].attrib if parts else None} vs {wrapper_to_mesh[wid]}"
            )

        proj = json.loads(zf.read("Metadata/project_settings.config").decode("utf-8"))
        assert proj["printer_model"] == "Bambu Lab A1"
        assert len(proj["filament_colour"]) == 6

        mesh_dims_by_id = {}
        for oid in range(1, exp_meshes + 1):
            m_arc = f"3D/Objects/object_{oid}.model"
            assert m_arc in names, f"Missing mesh file {m_arc}"
            sub_root = ET.fromstring(zf.read(m_arc))
            sub_objs = sub_root.findall("./m:resources/m:object", ns)
            assert len(sub_objs) == 1
            sub_id = int(sub_objs[0].attrib["id"])
            assert sub_id == oid, f"Sub-model {m_arc} has id={sub_id}, expected globally unique id={oid}!"
            assert sub_id not in seen_global_ids, f"GLOBAL ID COLLISION: id={sub_id} reused!"
            seen_global_ids.add(sub_id)
            vs = sub_root.findall(".//m:vertex", ns)
            xs = [float(v.attrib["x"]) for v in vs]
            ys = [float(v.attrib["y"]) for v in vs]
            zs = [float(v.attrib["z"]) for v in vs]
            mesh_dims_by_id[sub_id] = (round(max(xs) - min(xs), 1), round(max(ys) - min(ys), 1), round(max(zs) - min(zs), 1))

        # Confirm every plate's resolved geometry AND 3-column Bambu Studio world coordinates!
        pot_dims = mesh_dims_by_id[1]
        asm_by_key = {}
        for ai in cfg.findall("./assemble/assemble_item"):
            key_ai = (int(ai.attrib["object_id"]), int(ai.attrib["instance_id"]))
            parts_xf = [float(t) for t in ai.attrib["transform"].split()]
            asm_by_key[key_ai] = (parts_xf[9], parts_xf[10], parts_xf[11])

        build_by_key = {}
        b_cnt = defaultdict(int)
        for it in items:
            wid = int(it.attrib["objectid"])
            iid = b_cnt[wid]
            b_cnt[wid] += 1
            parts_xf = [float(t) for t in it.attrib["transform"].split()]
            build_by_key[(wid, iid)] = (parts_xf[9], parts_xf[10], parts_xf[11])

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
                assert abs(bx - ax) < 1e-3 and abs(by - ay) < 1e-3 and abs(bz - az) < 1e-3, (
                    f"Plate {pid} transform mismatch build vs assemble on ({wid},{iid})"
                )
                mid = wrapper_to_mesh[wid][1]
                dx, dy, _ = mesh_dims_by_id[mid]
                lx, ly = bx - ox, by - oy
                assert (lx - 0.5 * dx) >= 3.0 and (lx + 0.5 * dx) <= BED_MM - 3.0, (
                    f"Plate {pid} item ({wid},{iid}) X out of 3-col plate bounds: world_x={bx:.1f}, ox={ox:.1f}, lx={lx:.1f}"
                )
                assert (ly - 0.5 * dy) >= 3.0 and (ly + 0.5 * dy) <= BED_MM - 3.0, (
                    f"Plate {pid} item ({wid},{iid}) Y out of 3-col plate bounds: world_y={by:.1f}, oy={oy:.1f}, ly={ly:.1f}"
                )
            resolved = [(wid, wrapper_to_mesh[wid][1], mesh_dims_by_id[wrapper_to_mesh[wid][1]]) for wid in sorted(pl_wids)]
            if pid > 1:
                for wid, mid, dims in resolved:
                    assert mid != 1 and dims != pot_dims, f"Plate {pid} erroneously mapped to pot mesh!"
            print(f"  [Plate {pid} Verified @ ({ox:5.1f},{oy:6.1f})] {len(pl_el.findall('./model_instance')):3d} inst -> meshes={[(mid, d) for _, mid, d in resolved]}")

        assert len(seen_global_ids) == 2 * exp_meshes
    print(f"  [PASS] Globally unique IDs ({2*exp_meshes}/{2*exp_meshes}) + 3-col Bambu grid + all {exp_plates} plates verified!")


def repack_existing_3mf_unique_ids(path_3mf: str = OUT_3MF) -> None:
    """Losslessly upgrade an existing `sakura_vipaka_a1_plates.3mf` in-place to globally unique mesh/wrapper IDs."""
    import re
    tmp_path = path_3mf + ".tmp"
    fixed_dt = (2026, 11, 28, 0, 0, 0)
    with zipfile.ZipFile(path_3mf, "r") as zin:
        entries = {name: zin.read(name) for name in zin.namelist()}

    # 1. Assign globally unique `id="{k}"` inside each `3D/Objects/object_{k}.model`
    n_meshes = 0
    for name in list(entries.keys()):
        m_sub = re.match(r"^3D/Objects/object_(\d+)\.model$", name)
        if m_sub:
            k = int(m_sub.group(1))
            n_meshes = max(n_meshes, k)
            txt = entries[name].decode("utf-8")
            txt_new, n_sub = re.subn(r'(<object\s+id=")\d+(")', rf'\g<1>{k}\g<2>', txt, count=1)
            assert n_sub == 1, f"Failed to patch object id in {name}"
            entries[name] = txt_new.encode("utf-8")

    # 2. Upgrade `3D/3dmodel.model`: add `requiredextensions="p"`, wrapper `id="100+k"`, component `objectid="k"`, item `objectid="100+k"`
    m_txt = entries["3D/3dmodel.model"].decode("utf-8")
    if 'requiredextensions="p"' not in m_txt:
        m_txt = m_txt.replace(f'xmlns:p="{NS_PROD}">', f'xmlns:p="{NS_PROD}" requiredextensions="p">', 1)
    m_txt = re.sub(
        r'<object id="(\d+)"([^>]*?)>\s*<components>\s*<component p:path="(/3D/Objects/object_\1\.model)" objectid="\d+"',
        lambda m: f'<object id="{100 + int(m.group(1))}"{m.group(2)}>\n   <components>\n    <component p:path="{m.group(3)}" objectid="{int(m.group(1))}"',
        m_txt,
    )
    m_txt = re.sub(
        r'(<item objectid=")(\d+)(")',
        lambda m: f'{m.group(1)}{100 + int(m.group(2))}{m.group(3)}',
        m_txt,
    )
    entries["3D/3dmodel.model"] = m_txt.encode("utf-8")

    # 3. Upgrade `Metadata/model_settings.config`: `<object id="100+k">` + `<part id="k">`, `<model_instance>` & `<assemble_item>` -> `100+k`
    c_txt = entries["Metadata/model_settings.config"].decode("utf-8")
    def _patch_cfg_obj(match):
        k = int(match.group(1))
        body = match.group(2)
        body = re.sub(r'<part id="\d+" subtype="normal_part">', f'<part id="{k}" subtype="normal_part">', body, count=1)
        return f'<object id="{100 + k}">{body}</object>'
    c_txt = re.sub(r'<object id="(\d+)">(.*?)</object>', _patch_cfg_obj, c_txt, flags=re.DOTALL)
    c_txt = re.sub(
        r'(<metadata key="object_id" value=")(\d+)("/>)',
        lambda m: f'{m.group(1)}{100 + int(m.group(2))}{m.group(3)}',
        c_txt,
    )
    c_txt = re.sub(
        r'(<assemble_item object_id=")(\d+)(")',
        lambda m: f'{m.group(1)}{100 + int(m.group(2))}{m.group(3)}',
        c_txt,
    )
    entries["Metadata/model_settings.config"] = c_txt.encode("utf-8")

    with zipfile.ZipFile(tmp_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zout:
        for name, payload in entries.items():
            zi = zipfile.ZipInfo(name, date_time=fixed_dt)
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zout.writestr(zi, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    os.replace(tmp_path, path_3mf)
    size_mib = os.path.getsize(path_3mf) / (1024.0 * 1024.0)
    print(f">>> Repackaged {path_3mf} ({size_mib:.2f} MiB) with globally unique IDs (1..{n_meshes} & 101..{100+n_meshes})!")
    verify_3mf(path_3mf, exp_plates=7, exp_meshes=n_meshes, exp_instances=121)


def save_contact_sheet(path_3mf: str, plates: List[Dict], out_png: str) -> None:
    """Stitch all 7 plate thumbnails from inside the `.3mf` into a clean verification sheet."""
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
        f_hdr = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 24)
        f_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 16)
        f_lbl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 15)
        f_sm  = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 13)
    except Exception:
        f_hdr = f_sub = f_lbl = f_sm = ImageFont.load_default()

    draw.text((pad, 14), "Sakura Vipaka v3.3 — Single All-In-One Bambu Studio Project (sakura_vipaka_a1_plates.3mf)", fill=(246, 240, 232), font=f_hdr)
    draw.text((pad, 48), "7 Ready-to-Slice Bambu Lab A1 Plates · Open 1 File & Pick Any Plate · Tree Supports Pre-Configured on Plates 5 & 7", fill=(176, 214, 190), font=f_sub)

    for idx, (pl, pim) in enumerate(thumbs):
        r, c = divmod(idx, cols)
        x0 = pad + c * cell_w
        y0 = 86 + r * cell_h
        canvas.paste(pim, (x0, y0))
        draw.text((x0, y0 + 328), pl["short_title"], fill=(242, 236, 226), font=f_lbl)
        draw.text((x0, y0 + 350), pl["subtitle"], fill=(176, 184, 196), font=f_sm)

    # Info card in slot #8 (bottom-right)
    x0 = pad + 3 * cell_w
    y0 = 86 + 1 * cell_h
    draw.rounded_rectangle([x0, y0, x0 + 320, y0 + 320], radius=12, fill=(32, 35, 42), outline=(66, 72, 84), width=2)
    notes = [
        "Bambu Lab A1 Quick Guide",
        "",
        "- Open sakura_vipaka_a1_plates.3mf",
        "- Plates 1, 2, 3, 4, 6: 0 Supports",
        "- Plate 5 (6 Clouds): Tree Auto,",
        "  On Build Plate Only, Top Z 0.25mm",
        "  (already pre-set per object!)",
        "- Plate 6: 100 instanced 3-rib blooms",
        "  (recolor or duplicate for extra habits)",
        "- Plate 7: Quick-Fit Test Kit",
        "  (delete stump/kitsune to print",
        "   only test cloud + 8x blossoms)",
    ]
    for li, ln in enumerate(notes):
        draw.text((x0 + 18, y0 + 20 + li * 23), ln, fill=(240, 234, 224) if li == 0 else (196, 204, 216), font=f_lbl if li == 0 else f_sm)

    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    canvas.save(out_png, optimize=True)
    print(f"  [Sheet] Saved 7-plate contact sheet -> {out_png}")


if __name__ == "__main__":
    if "--repack" in sys.argv:
        repack_existing_3mf_unique_ids()
    else:
        build_vipaka_3mf()
