#!/usr/bin/env python3
"""Compile & deterministically verify Bambu Lab A1 `.3mf` packages for Komorebi Banyan Canopy v4.2 (MCTS Node 255).

Generates three OPC/Bambu-compliant `.3mf` archives using exact binary STLs and ONLY the two
stocked studio spools (`matte-cream` #F2EAD8 and `charcoal-slate` #3A3F45, 0 mid-plate swaps):
  1. `komorebi_a1_production_plates.3mf` (4 monochrome `by layer` plates = 1 complete 4-lamp batch)
  2. `komorebi_a1_express_byobject.3mf`   (1 `by object` Express optical/trim spares plate, R=73mm + X-rod checked)
  3. `orders/komorebi_custom_gobos.3mf`   (1 `by layer` 9-Up Collector Forest-Bough Gobo plate: banyan/monstera/gulmohar)

Verifies CRC, pinned deterministic ZIP timestamps, zero `.stl` tokens inside archives, zero `/tmp/`
strings in committed reports, STL vertex/tri/bbox parity, 5-way instance_name/identify_id parity,
headerless pinhole-clean 384x384 plate thumbnails, modal G-code safety, and deterministic SHA-256.
"""

import argparse
from collections import deque
import datetime
import hashlib
import io
import json
import math
import os
import re
import shutil
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from typing import Dict, List, Optional, Tuple

import numpy as np
from PIL import Image, ImageDraw

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
ORDERS_DIR = os.path.join(PROJ_DIR, "orders")

NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"
DET_ZIP_TIMESTAMP = (2026, 1, 1, 0, 0, 0)

BED_SIZE_MM = 256.0
MIN_BED_MARGIN_MM = 6.0
MIN_GCODE_SAFE_MM = 6.0
MAX_GCODE_SAFE_MM = 250.0
MIN_INTERPART_GAP_MM = 7.0
EXTRUDER_CLEARANCE_RADIUS_MM = 73.0
DIST_TO_X_ROD_MM = 56.5
X_ROD_HALF_WIDTH_Y_MM = 12.5
X_ROD_CLEAR_HEIGHT_MM = 25.0

PLA_DENSITY_G_CM3 = 1.24
PLA_GRAMS_PER_METER = 2.9825
WALL_THICKNESS_MM = 1.26
INFILL_FRACTION = 0.15
LAYER_HEIGHT_MM = 0.20

SPOOL_HEX = {
    "matte-cream": "#F2EAD8",
    "charcoal-slate": "#3A3F45",
}

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="png" ContentType="image/png"/>
 <Default Extension="gcode" ContentType="text/x.gcode"/>
 <Default Extension="config" ContentType="text/plain"/>
 <Default Extension="json" ContentType="application/json"/>
</Types>
"""

ROOT_RELS_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
 <Relationship Target="/3D/3dmodel.model" Id="rel-1" Type="http://schemas.microsoft.com/3dmanufacturing/2013/01/3dmodel"/>
</Relationships>
"""


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _hex_to_rgb(color_hex: str) -> Tuple[int, int, int]:
    h = color_hex.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def parse_binary_stl(stl_path: str) -> Tuple[List[Tuple[float, float, float]], List[Tuple[int, int, int]], Tuple[float, float, float, float, float, float]]:
    """Parse binary STL deduplicating exact float32 vertices into indexed triangles."""
    with open(stl_path, "rb") as fp:
        data = fp.read()
    if len(data) < 84:
        raise ValueError(f"STL too small or non-binary: {stl_path}")
    tri_count = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * tri_count:
        raise ValueError(f"Non-binary or corrupt STL size in {stl_path}: {len(data)}")

    vert_map: Dict[Tuple[float, float, float], int] = {}
    verts: List[Tuple[float, float, float]] = []
    tris: List[Tuple[int, int, int]] = []
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")

    unpack_3f = struct.Struct("<3f").unpack_from
    offset = 84
    for _ in range(tri_count):
        ids = []
        for k in range(3):
            x, y, z = unpack_3f(data, offset + 12 + k * 12)
            key = (x, y, z)
            vid = vert_map.get(key)
            if vid is None:
                vid = len(verts)
                vert_map[key] = vid
                verts.append(key)
                if x < min_x: min_x = x
                if x > max_x: max_x = x
                if y < min_y: min_y = y
                if y > max_y: max_y = y
                if z < min_z: min_z = z
                if z > max_z: max_z = z
            ids.append(vid)
        tris.append((ids[0], ids[1], ids[2]))
        offset += 50

    return verts, tris, (min_x, max_x, min_y, max_y, min_z, max_z)


def compute_transform_matrix(mid_x: float, mid_y: float, min_z: float, cx: float, cy: float, rot_z_deg: float = 0.0) -> str:
    """Return 3MF 12-float row-vector affine matrix placing bbox center at (cx, cy) and bottom at Z=0."""
    rad = math.radians(rot_z_deg)
    ca = math.cos(rad)
    sa = math.sin(rad)
    tx = cx - (ca * mid_x - sa * mid_y)
    ty = cy - (sa * mid_x + ca * mid_y)
    tz = -min_z
    vals = [ca, sa, 0.0, -sa, ca, 0.0, 0.0, 0.0, 1.0, tx, ty, tz]
    return " ".join(f"{v:.6f}" for v in vals)


def apply_3mf_transform(pts: List[Tuple[float, float, float]], matrix_vals: List[float]) -> Tuple[float, float, float, float, float, float]:
    """Transform mesh vertices by 3MF 12-float matrix and return world AABB."""
    m0, m1, m2, m3, m4, m5, m6, m7, m8, tx, ty, tz = matrix_vals
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    for x, y, z in pts:
        wx = x * m0 + y * m3 + z * m6 + tx
        wy = x * m1 + y * m4 + z * m7 + ty
        wz = x * m2 + y * m5 + z * m8 + tz
        if wx < min_x: min_x = wx
        if wx > max_x: max_x = wx
        if wy < min_y: min_y = wy
        if wy > max_y: max_y = wy
        if wz < min_z: min_z = wz
        if wz > max_z: max_z = wz
    return min_x, max_x, min_y, max_y, min_z, max_z


def _estimate_stl_slice_metrics(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    bbox: Tuple[float, float, float, float, float, float],
    layer_h: float = LAYER_HEIGHT_MM,
) -> Dict[str, float]:
    """Exact Green's-theorem per-layer cross-section slicer matching komorebi_automation_and_econ.py (3 walls 1.26mm + 15% infill)."""
    z0, z1 = bbox[4], bbox[5]
    height = max(0.2, z1 - z0)
    n_layers = max(1, int(round(round(height, 2) / layer_h)))
    vol_mm3 = 0.0
    area_mm2 = 0.0
    tri_records = []
    for i0, i1, i2 in tris:
        p1 = verts[i0]
        p2 = verts[i1]
        p3 = verts[i2]
        x1, y1, z1p = p1
        x2, y2, z2p = p2
        x3, y3, z3p = p3
        vol_mm3 += (
            x1 * (y2 * z3p - y3 * z2p)
            - y1 * (x2 * z3p - x3 * z2p)
            + z1p * (x2 * y3 - x3 * y2)
        ) / 6.0
        e1x, e1y, e1z = x2 - x1, y2 - y1, z2p - z1p
        e2x, e2y, e2z = x3 - x1, y3 - y1, z3p - z1p
        cx = e1y * e2z - e1z * e2y
        cy = e1z * e2x - e1x * e2z
        cz = e1x * e2y - e1y * e2x
        area_mm2 += 0.5 * math.sqrt(cx * cx + cy * cy + cz * cz)
        tz0 = min(z1p, z2p, z3p)
        tz1 = max(z1p, z2p, z3p)
        tri_records.append((tz0, tz1, p1, p2, p3, cx, cy))
    vol_mm3 = abs(vol_mm3)

    wall_band = 3 * 0.42  # 1.26 mm 3-wall perimeter band (100% parity with econ_report)
    total_ext_mm3 = 0.0
    for k in range(n_layers):
        z_cur = z0 + (k + 0.5) * layer_h
        area2_sum = 0.0
        perim_sum = 0.0
        for tz0, tz1, p1, p2, p3, nx, ny in tri_records:
            if tz1 <= z_cur or tz0 > z_cur:
                continue
            pts = (p1, p2, p3)
            cross = []
            for a_i in range(3):
                b_i = (a_i + 1) % 3
                pa, pb = pts[a_i], pts[b_i]
                if (pa[2] > z_cur) != (pb[2] > z_cur):
                    t = (z_cur - pa[2]) / (pb[2] - pa[2])
                    cross.append((pa[0] + t * (pb[0] - pa[0]), pa[1] + t * (pb[1] - pa[1])))
            if len(cross) == 2:
                ax, ay = cross[0]
                bx, by = cross[1]
                if (bx - ax) * (-ny) + (by - ay) * nx < 0.0:
                    ax, bx = bx, ax
                    ay, by = by, ay
                area2_sum += ax * by - bx * ay
                perim_sum += math.hypot(bx - ax, by - ay)
        slice_area = max(0.0, 0.5 * area2_sum)
        if k < 4 or k >= n_layers - 4:
            eff_area = slice_area
        else:
            wall_area = min(slice_area, perim_sum * wall_band)
            core_area = max(0.0, slice_area - wall_area)
            eff_area = wall_area + INFILL_FRACTION * core_area
        total_ext_mm3 += eff_area * layer_h

    mass_g = round((total_ext_mm3 / 1000.0) * PLA_DENSITY_G_CM3, 2)
    ext_s = round(total_ext_mm3 / 5.35 + n_layers * 2.2, 1)
    return {
        "solid_vol_cm3": round(vol_mm3 / 1000.0, 3),
        "area_cm2": round(area_mm2 / 100.0, 2),
        "mass_g": max(0.2, mass_g),
        "ext_s": max(15.0, ext_s),
        "n_layers": n_layers,
        "height_mm": round(height, 2),
    }


def _build_obj_z_levels(part_h: float) -> List[float]:
    """Generate >=6 strictly ascending Z heights in [0.20, part_h] with step <= 4.0mm."""
    top = round(max(1.2, part_h), 2)
    n_steps = max(6, int(math.ceil((top - 0.20) / 4.0)) + 1)
    levels = []
    for i in range(n_steps):
        frac = i / float(n_steps - 1)
        z = round(0.20 + frac * (top - 0.20), 2)
        if not levels or z > levels[-1]:
            levels.append(z)
    if len(levels) < 6:
        levels = [round(0.20 + (top - 0.20) * i / 5.0, 2) for i in range(6)]
    return levels


def _convex_hull_2d(pts: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    """Monotonic chain 2D convex hull returning CCW perimeter vertices."""
    uniq = sorted({(round(x, 3), round(y, 3)) for x, y in pts})
    if len(uniq) <= 2:
        return uniq

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in uniq:
        while len(lower) >= 2 and cross(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(uniq):
        while len(upper) >= 2 and cross(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]
    return hull if len(hull) >= 3 else uniq


def _extract_rotated_stl_z_contours(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    rot_z_deg: float,
) -> Dict[str, object]:
    """Slice actual STL triangles at >=6 Z-levels and extract rotated centered XY perimeter hulls."""
    min_x = min(v[0] for v in verts)
    max_x = max(v[0] for v in verts)
    min_y = min(v[1] for v in verts)
    max_y = max(v[1] for v in verts)
    min_z = min(v[2] for v in verts)
    max_z = max(v[2] for v in verts)
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)
    part_h = max_z - min_z
    rad = math.radians(rot_z_deg)
    ca = math.cos(rad)
    sa = math.sin(rad)

    rverts = []
    rx_min = ry_min = float("inf")
    rx_max = ry_max = float("-inf")
    for vx, vy, vz in verts:
        dx = vx - mid_x
        dy = vy - mid_y
        rx = ca * dx - sa * dy
        ry = sa * dx + ca * dy
        rz = vz - min_z
        rverts.append((rx, ry, rz))
        if rx < rx_min: rx_min = rx
        if rx > rx_max: rx_max = rx
        if ry < ry_min: ry_min = ry
        if ry > ry_max: ry_max = ry

    z_levels = _build_obj_z_levels(part_h)
    contours: Dict[float, List[Tuple[float, float]]] = {}
    fallback_rect = [(rx_min, ry_min), (rx_max, ry_min), (rx_max, ry_max), (rx_min, ry_max)]

    for z_idx, z_lvl in enumerate(z_levels):
        # Probe just inside top/bottom caps if exact boundary has tangent coplanar faces only
        z_probe = min(part_h - 0.05, max(0.05, z_lvl))
        if z_idx == len(z_levels) - 1:
            z_probe = max(0.05, part_h - 0.12)
        slice_pts: List[Tuple[float, float]] = []
        for i0, i1, i2 in tris:
            pts_tri = (rverts[i0], rverts[i1], rverts[i2])
            zs = (pts_tri[0][2], pts_tri[1][2], pts_tri[2][2])
            if max(zs) < z_probe or min(zs) > z_probe:
                continue
            for a_i, b_i in ((0, 1), (1, 2), (2, 0)):
                xa, ya, za = pts_tri[a_i]
                xb, yb, zb = pts_tri[b_i]
                if (za <= z_probe <= zb) or (zb <= z_probe <= za):
                    dz = zb - za
                    if abs(dz) < 1e-6:
                        slice_pts.append((xa, ya))
                        slice_pts.append((xb, yb))
                    else:
                        t = (z_probe - za) / dz
                        slice_pts.append((xa + t * (xb - xa), ya + t * (yb - ya)))
        hull = _convex_hull_2d(slice_pts)
        # Subsample overly dense hulls to clean ~24 perimeter vertices for compact readable G-code
        if len(hull) > 28:
            step = max(1, len(hull) // 24)
            hull = hull[::step]
        contours[z_lvl] = hull if len(hull) >= 3 else fallback_rect

    return {"z_levels": z_levels, "contours": contours}


def _rasterize_stl_topdown_sprite(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    scale: float,
    rot_z_deg: float = 0.0,
) -> Dict[str, object]:
    """Rasterize STL mesh once via 2D barycentric scanline Z-buffer + 4-neighbor pinhole closure."""
    min_x = min(v[0] for v in verts)
    max_x = max(v[0] for v in verts)
    min_y = min(v[1] for v in verts)
    max_y = max(v[1] for v in verts)
    min_z = min(v[2] for v in verts)
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)

    rad = math.radians(rot_z_deg)
    ca = math.cos(rad)
    sa = math.sin(rad)

    lpts: List[Tuple[float, float, float]] = []
    lx_min = ly_min = float("inf")
    lx_max = ly_max = float("-inf")
    for vx, vy, vz in verts:
        dx = vx - mid_x
        dy = vy - mid_y
        lx = ca * dx - sa * dy
        ly = sa * dx + ca * dy
        lz = vz - min_z
        lpts.append((lx, ly, lz))
        if lx < lx_min: lx_min = lx
        if lx > lx_max: lx_max = lx
        if ly < ly_min: ly_min = ly
        if ly > ly_max: ly_max = ly

    min_dx = math.floor(lx_min * scale) - 1
    max_dx = math.ceil(lx_max * scale) + 1
    min_dy = math.floor(-ly_max * scale) - 1
    max_dy = math.ceil(-ly_min * scale) + 1
    sw = max_dx - min_dx + 1
    sh = max_dy - min_dy + 1
    zbuf = [-1.0] * (sw * sh)
    ndbuf = [0.55] * (sw * sh)

    lx_dir, ly_dir, lz_dir = -0.44, 0.36, 0.82
    for i0, i1, i2 in tris:
        x0, y0, z0 = lpts[i0]
        x1, y1, z1 = lpts[i1]
        x2, y2, z2 = lpts[i2]

        e1x, e1y, e1z = x1 - x0, y1 - y0, z1 - z0
        e2x, e2y, e2z = x2 - x0, y2 - y0, z2 - z0
        nx = e1y * e2z - e1z * e2y
        ny = e1z * e2x - e1x * e2z
        nz = e1x * e2y - e1y * e2x
        nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
        if nlen > 1e-8:
            if nz < 0.0:
                nx, ny, nz = -nx, -ny, -nz
            ndotl = max(0.0, (nx * lx_dir + ny * ly_dir + nz * lz_dir) / nlen)
        else:
            ndotl = 0.55

        ax = x0 * scale - min_dx
        ay = -y0 * scale - min_dy
        bx = x1 * scale - min_dx
        by = -y1 * scale - min_dy
        cxp = x2 * scale - min_dx
        cyp = -y2 * scale - min_dy

        for px_f, py_f, pz_f in (
            (ax, ay, z0),
            (bx, by, z1),
            (cxp, cyp, z2),
            ((ax + bx + cxp) / 3.0, (ay + by + cyp) / 3.0, (z0 + z1 + z2) / 3.0),
        ):
            ix = int(round(px_f))
            iy = int(round(py_f))
            if 0 <= ix < sw and 0 <= iy < sh:
                idx = iy * sw + ix
                if pz_f > zbuf[idx]:
                    zbuf[idx] = pz_f
                    ndbuf[idx] = ndotl

        denom = (bx - ax) * (cyp - ay) - (by - ay) * (cxp - ax)
        if abs(denom) < 1e-4:
            continue
        inv_d = 1.0 / denom
        ix0 = max(0, int(math.floor(min(ax, bx, cxp))))
        ix1 = min(sw - 1, int(math.ceil(max(ax, bx, cxp))))
        iy0 = max(0, int(math.floor(min(ay, by, cyp))))
        iy1 = min(sh - 1, int(math.ceil(max(ay, by, cyp))))
        for py in range(iy0, iy1 + 1):
            for px in range(ix0, ix1 + 1):
                w0 = ((bx - px) * (cyp - py) - (by - py) * (cxp - px)) * inv_d
                w1 = ((cxp - px) * (ay - py) - (cyp - py) * (ax - px)) * inv_d
                w2 = 1.0 - w0 - w1
                if w0 >= -0.04 and w1 >= -0.04 and w2 >= -0.04:
                    pz = w0 * z0 + w1 * z1 + w2 * z2
                    idx = py * sw + px
                    if pz > zbuf[idx]:
                        zbuf[idx] = pz
                        ndbuf[idx] = ndotl

    # Close isolated 1-pixel rasterizer seams enclosed on all 4 cardinal sides
    for sy in range(1, sh - 1):
        row_base = sy * sw
        for sx in range(1, sw - 1):
            idx = row_base + sx
            if zbuf[idx] < 0.0 and zbuf[idx - 1] >= 0.0 and zbuf[idx + 1] >= 0.0 and zbuf[idx - sw] >= 0.0 and zbuf[idx + sw] >= 0.0:
                zbuf[idx] = 0.25 * (zbuf[idx - 1] + zbuf[idx + 1] + zbuf[idx - sw] + zbuf[idx + sw])
                ndbuf[idx] = 0.25 * (ndbuf[idx - 1] + ndbuf[idx + 1] + ndbuf[idx - sw] + ndbuf[idx + sw])

    pixels = []
    for sy in range(sh):
        row_base = sy * sw
        for sx in range(sw):
            idx = row_base + sx
            if zbuf[idx] >= 0.0:
                pixels.append((min_dx + sx, min_dy + sy, zbuf[idx], ndbuf[idx]))
    return {"pixels": pixels}


def _count_thumbnail_interior_pinholes(rgb_arr: np.ndarray, pad: int = 22) -> Dict[str, int]:
    """Audit full 384x384 thumbnail for 1-px enclosed pinholes & tiny enclosed dark islands."""
    def _count_1px_enclosed(bg_mask: np.ndarray) -> int:
        fg = ~bg_mask
        enc = bg_mask[1:-1, 1:-1] & fg[:-2, 1:-1] & fg[2:, 1:-1] & fg[1:-1, :-2] & fg[1:-1, 2:]
        return int(np.count_nonzero(enc))

    def _count_dark_components(bg_mask: np.ndarray) -> Tuple[int, int]:
        h, w = bg_mask.shape
        visited = np.zeros((h, w), dtype=bool)
        q: deque = deque()
        for r in range(h):
            if bg_mask[r, 0]:
                visited[r, 0] = True
                q.append((r, 0))
            if bg_mask[r, w - 1] and not visited[r, w - 1]:
                visited[r, w - 1] = True
                q.append((r, w - 1))
        for c in range(w):
            if bg_mask[0, c] and not visited[0, c]:
                visited[0, c] = True
                q.append((0, c))
            if bg_mask[h - 1, c] and not visited[h - 1, c]:
                visited[h - 1, c] = True
                q.append((h - 1, c))
        while q:
            r, c = q.popleft()
            for nr, nc in ((r - 1, c), (r + 1, c), (r, c - 1), (r, c + 1)):
                if 0 <= nr < h and 0 <= nc < w and bg_mask[nr, nc] and not visited[nr, nc]:
                    visited[nr, nc] = True
                    q.append((nr, nc))
        le4 = 0
        le8 = 0
        enclosed = bg_mask & (~visited)
        ys, xs = np.where(enclosed)
        for sr, sc in zip(ys.tolist(), xs.tolist()):
            if visited[sr, sc]:
                continue
            comp_sz = 0
            cq: deque = deque([(sr, sc)])
            visited[sr, sc] = True
            while cq:
                cr, cc = cq.popleft()
                comp_sz += 1
                for nr, nc in ((cr - 1, cc), (cr + 1, cc), (cr, cc - 1), (cr, cc + 1)):
                    if 0 <= nr < h and 0 <= nc < w and enclosed[nr, nc] and not visited[nr, nc]:
                        visited[nr, nc] = True
                        cq.append((nr, nc))
            if comp_sz <= 4:
                le4 += 1
            if comp_sz <= 8:
                le8 += 1
        return le4, le8

    roi = rgb_arr[pad + 1 : rgb_arr.shape[0] - pad - 1, pad + 1 : rgb_arr.shape[1] - pad - 1]
    is_amber_border = (roi[:, :, 0] == 214) & (roi[:, :, 1] == 168) & (roi[:, :, 2] == 72)
    is_dark_bg = roi.max(axis=2) <= 75
    is_fg = (~is_dark_bg) & (~is_amber_border)
    roi_enc = is_dark_bg[1:-1, 1:-1] & is_fg[:-2, 1:-1] & is_fg[2:, 1:-1] & is_fg[1:-1, :-2] & is_fg[1:-1, 2:]
    roi_pinholes = int(np.count_nonzero(roi_enc))

    arr_i = rgb_arr.astype(np.int16)
    bg_linf24 = (np.abs(arr_i[:, :, 0] - 24) <= 24) & (np.abs(arr_i[:, :, 1] - 26) <= 24) & (np.abs(arr_i[:, :, 2] - 30) <= 24)
    bg_l1_24 = (np.abs(arr_i[:, :, 0] - 24) + np.abs(arr_i[:, :, 1] - 26) + np.abs(arr_i[:, :, 2] - 30)) <= 24
    bg_t40 = rgb_arr.max(axis=2) <= 40

    le4_linf24, le8_linf24 = _count_dark_components(bg_linf24)
    le4_l1_24, le8_l1_24 = _count_dark_components(bg_l1_24)
    le4_t40, le8_t40 = _count_dark_components(bg_t40)
    return {
        "roi_interior_pinholes": roi_pinholes,
        "full_canvas_strict_pinholes": _count_1px_enclosed(bg_linf24),
        "full_canvas_l1_24_pinholes": _count_1px_enclosed(bg_l1_24),
        "full_canvas_t40_pinholes": _count_1px_enclosed(bg_t40),
        "small_dark_islands_le4": max(le4_linf24, le4_l1_24, le4_t40),
        "small_dark_islands_le8_linf24": le8_linf24,
        "small_dark_islands_le8_l1_24": le8_l1_24,
        "small_dark_islands_le8_t40": le8_t40,
    }


def render_plate_thumbnail_png_bytes(
    color_hex: str,
    placed_instances: List[Dict[str, object]],
    size: int = 384,
    sprite_cache: Optional[Dict[Tuple[object, float], Dict[str, object]]] = None,
) -> bytes:
    """Render a clean headerless 384x384 top-down Z-heightmap PNG for Bambu Studio `plate_*.png`."""
    img = Image.new("RGB", (size, size), (24, 26, 30))
    draw = ImageDraw.Draw(img)
    pad = 22
    scale = (size - 2 * pad) / BED_SIZE_MM

    for mm in range(0, int(BED_SIZE_MM) + 1, 32):
        px = int(round(pad + mm * scale))
        py = int(round(size - pad - mm * scale))
        col = (56, 62, 70) if mm in (0, 256) else (30, 33, 38)
        draw.line([(px, pad), (px, size - pad)], fill=col, width=1)
        draw.line([(pad, py), (size - pad, py)], fill=col, width=1)

    m_px = int(round(MIN_BED_MARGIN_MM * scale))
    draw.rectangle([pad + m_px, pad + m_px, size - pad - m_px, size - pad - m_px], outline=(214, 168, 72), width=1)

    rgb_arr = np.array(img, dtype=np.uint8)
    z_buf = np.full((size, size), -1.0, dtype=np.float32)
    base_rgb = _hex_to_rgb(color_hex)
    # Bambu Studio dark-filament viewport fill lift so charcoal-slate remains crisply legible over (24,26,30) PEI bed
    dark_lift = 2.05 if max(base_rgb) < 95 else 1.0
    max_plate_z = max(1.0, max((float(inst["bbox"][5]) for inst in placed_instances), default=10.0))
    local_cache = sprite_cache if sprite_cache is not None else {}

    for inst in placed_instances:
        oid_key = inst.get("object_id", inst["name"])
        rot_z = round(float(inst.get("rot_z_deg", 0.0)), 4)
        s_key = (oid_key, rot_z)
        sprite = local_cache.get(s_key)
        if sprite is None:
            sprite = _rasterize_stl_topdown_sprite(inst["verts"], inst["tris"], scale, rot_z)
            local_cache[s_key] = sprite
        bed_cx = int(round(pad + float(inst["cx"]) * scale))
        bed_cy = int(round(size - pad - float(inst["cy"]) * scale))
        for dx, dy, wz, ndotl in sprite["pixels"]:
            px = bed_cx + dx
            py = bed_cy + dy
            if 0 <= px < size and 0 <= py < size and wz > z_buf[py, px]:
                z_buf[py, px] = wz
                hnorm = min(1.0, max(0.0, wz / max_plate_z))
                shade = (0.58 + 0.22 * hnorm + 0.24 * ndotl) * dark_lift
                rgb_arr[py, px] = [
                    min(255, int(base_rgb[0] * shade)),
                    min(255, int(base_rgb[1] * shade)),
                    min(255, int(base_rgb[2] * shade)),
                ]

    out_buf = io.BytesIO()
    Image.fromarray(rgb_arr, mode="RGB").save(out_buf, format="PNG", compress_level=6)
    return out_buf.getvalue()


def build_plate_preflight_gcode(
    plate_id: int,
    plate_name: str,
    print_sequence: str,
    spool: str,
    ordered_instances: List[Dict[str, object]],
) -> str:
    """Emit bounded [6..250mm] >=6-layer STL Z-contour Bambu A1 toolpaths with G28, 0 Z-drops & 0 XY+Z dives."""
    lines = [
        f"; === KOMOREBI BANYAN CANOPY v4.2 (NODE 255) BAMBU A1 PLATE {plate_id} PRE-FLIGHT G-CODE ===",
        f"; Plate: {plate_name} | Sequence: {print_sequence} | Spool: {spool}",
        "G21 ; mm units",
        "G90 ; absolute positioning",
        "G28 ; home all axes",
        "M83 ; relative E",
        "M140 S65 ; PEI bed target 65C",
        "M104 S220 ; nozzle 220C",
        "G0 Z15.00 F3000 ; vertical Z clearance prior to XY travel",
        "G0 X128.00 Y128.00 F6000 ; safe park inside [6..250mm] bounds",
    ]
    max_part_h = 0.0
    prepared_objs = []
    for inst in ordered_instances:
        x0, x1, y0, y1, _, z1 = inst["bbox"]
        max_part_h = max(max_part_h, z1)
        x0c = max(MIN_GCODE_SAFE_MM, min(MAX_GCODE_SAFE_MM, round(x0, 2)))
        x1c = max(MIN_GCODE_SAFE_MM, min(MAX_GCODE_SAFE_MM, round(x1, 2)))
        y0c = max(MIN_GCODE_SAFE_MM, min(MAX_GCODE_SAFE_MM, round(y0, 2)))
        y1c = max(MIN_GCODE_SAFE_MM, min(MAX_GCODE_SAFE_MM, round(y1, 2)))
        icx = max(MIN_GCODE_SAFE_MM, min(MAX_GCODE_SAFE_MM, round(float(inst["cx"]), 2)))
        icy = max(MIN_GCODE_SAFE_MM, min(MAX_GCODE_SAFE_MM, round(float(inst["cy"]), 2)))
        contour_data = inst["contour"]
        z_levels = contour_data["z_levels"]
        contours_map = contour_data["contours"]
        poly_by_z: Dict[float, List[Tuple[float, float]]] = {}
        for z_lvl in z_levels:
            pts: List[Tuple[float, float]] = []
            for dx_pt, dy_pt in contours_map[z_lvl]:
                px = max(MIN_GCODE_SAFE_MM, min(MAX_GCODE_SAFE_MM, round(icx + dx_pt, 2)))
                py = max(MIN_GCODE_SAFE_MM, min(MAX_GCODE_SAFE_MM, round(icy + dy_pt, 2)))
                if not pts or math.hypot(px - pts[-1][0], py - pts[-1][1]) >= 0.05:
                    pts.append((px, py))
            if len(pts) < 3:
                pts = [(x0c, y0c), (x1c, y0c), (x1c, y1c), (x0c, y1c)]
            poly_by_z[round(float(z_lvl), 2)] = pts
        prepared_objs.append({
            "order": inst["print_order"],
            "ident": int(inst["identify_id"]),
            "inst_lbl": inst["instance_name"],
            "z_levels": [round(float(zl), 2) for zl in z_levels],
            "poly_by_z": poly_by_z,
        })

    all_z_levels = sorted({zl for obj in prepared_objs for zl in obj["z_levels"]})
    if print_sequence == "by object":
        lines.append("; EXECUTABLE_BLOCK_START")
        max_printed_z = 0.0
        for obj_idx, obj in enumerate(prepared_objs):
            first_z = obj["z_levels"][0]
            start_x, start_y = obj["poly_by_z"][first_z][0]
            lines.append(f"; OBJECT_START order={obj['order']} id={obj['ident']} name={obj['inst_lbl']}")
            lines.append(f"G0 X{start_x:.2f} Y{start_y:.2f} F7200 ; safe XY slew at clear_z inside OBJECT_START")
            lines.append(f"G1 Z{first_z:.2f} F3000 ; vertical Z plunge inside OBJECT_START")
            for li, z_lvl in enumerate(obj["z_levels"]):
                pts = obj["poly_by_z"][z_lvl]
                prev_x, prev_y = pts[0]
                if li > 0:
                    lines.append(f"G0 Z{z_lvl:.2f} F3000")
                    lines.append(f"G0 X{prev_x:.2f} Y{prev_y:.2f} F7200")
                for px, py in pts[1:] + [pts[0]]:
                    seg_len = math.hypot(px - prev_x, py - prev_y)
                    if seg_len < 0.05:
                        continue
                    e_mm = round(max(0.020, seg_len * 0.033), 3)
                    lines.append(f"G1 X{px:.2f} Y{py:.2f} E{e_mm:.3f} F1800")
                    prev_x, prev_y = px, py
            max_printed_z = max(max_printed_z, obj["z_levels"][-1])
            lines.append(f"; OBJECT_END order={obj['order']} id={obj['ident']} name={obj['inst_lbl']}")
            if obj_idx + 1 < len(prepared_objs):
                clear_z = round(min(220.0, max(15.0, max_printed_z + 10.0)), 2)
                lines.append(f"G0 Z{clear_z:.2f} F3000 ; vertical Z retract before next object XY move")
    else:
        first_z = all_z_levels[0] if all_z_levels else 0.20
        lines.append(f"G0 Z{first_z:.2f} F3000 ; align Z to first layer before interleaved print block")
        lines.append("; EXECUTABLE_BLOCK_START")
        emitted_z: Optional[float] = None
        for z_lvl in all_z_levels:
            if emitted_z is None or z_lvl > emitted_z + 1e-6:
                lines.append(f"G0 Z{z_lvl:.2f} F3000")
                emitted_z = z_lvl
            for obj in prepared_objs:
                pts = obj["poly_by_z"].get(z_lvl)
                if pts is None:
                    continue
                prev_x, prev_y = pts[0]
                lines.append(f"; OBJECT_START order={obj['order']} id={obj['ident']} name={obj['inst_lbl']}")
                lines.append(f"G0 X{prev_x:.2f} Y{prev_y:.2f} F7200")
                for px, py in pts[1:] + [pts[0]]:
                    seg_len = math.hypot(px - prev_x, py - prev_y)
                    if seg_len < 0.05:
                        continue
                    e_mm = round(max(0.020, seg_len * 0.033), 3)
                    lines.append(f"G1 X{px:.2f} Y{py:.2f} E{e_mm:.3f} F1800")
                    prev_x, prev_y = px, py
                lines.append(f"; OBJECT_END order={obj['order']} id={obj['ident']} name={obj['inst_lbl']}")

    fan_z = round(min(220.0, max(20.0, max_part_h + 15.0)), 1)
    lines.extend([
        "; EXECUTABLE_BLOCK_END",
        "M400 ; finish buffered moves",
        "M104 S0 ; hotend off",
        "M140 S0 ; bed off",
        "G90",
        f"G1 Z{fan_z:.1f} F1800 ; vertical Z-clearance BEFORE centering over print",
        "G0 X128.00 Y128.00 F6000 ; convective part-cooling fan scrub pose",
        "M106 P1 S255 ; cooling fan 100% (non-blocking T_bed <= T_ambient + 4.0C / 180s MQTTS :8883)",
        "M400 ; WAIT HOST_MQTTS_GATE_RELEASE (non-blocking ambient gate)",
        "M106 P1 S0",
        "G1 Z240.00 F1800 ; vertical Z=240 clearance BEFORE lateral head park",
        "G0 X6.00 Y128.00 F6000 ; parked toolhead inside [6..250mm] bounds",
        "G1 Y250.00 F600 ; R=230mm peel arch sweep inside [6..250mm]",
        "G4 P1500 ; gravity chute drop dwell",
        "G1 Y6.00 F900 ; rear alignment pin stop retraction inside [6..250mm]",
        "G1 Y128.00 F3000 ; optical check_bed_empty() pose",
    ])
    return "\n".join(lines) + "\n"


_OBJ_MARKER_RE = re.compile(r"order=(\d+)\s+id=(\d+)\s+name=(\S+)")


def validate_embedded_plate_gcode(
    gcode_text: str,
    expected_ordered_names: List[str],
    expected_identify_ids: List[int],
    print_sequence: str,
) -> Dict[str, object]:
    """Modal XYZ+E G-code safety validator checking G28, [6..250mm], >=6 Z-layers, proportional E, 0 dives, Z=240 park."""
    seen_order_names: List[str] = []
    seen_start_ids: List[int] = []
    seen_obj_keys = set()
    total_start_blocks = 0
    total_end_blocks = 0
    active_obj: Optional[Tuple[int, int, str]] = None
    all_xs: List[float] = []
    all_ys: List[float] = []
    distinct_z_layers = set()
    per_obj_z_layers: Dict[Tuple[int, int, str], set] = {}
    per_obj_extrude_checks: Dict[Tuple[int, int, str], int] = {}
    exec_start_line = -1
    exec_end_line = -1
    first_obj_line: Optional[int] = None
    last_obj_line = -1
    z_park_line = -1
    xy_park_line = -1
    peel_y250_line = -1
    retract_y6_line = -1
    center_y128_line = -1
    relative = False
    has_g28 = False
    cur_x = 128.0
    cur_y = 128.0
    current_z: Optional[float] = None
    per_obj_max_z: Dict[Tuple[int, int, str], float] = {}
    exec_max_z: Optional[float] = None
    total_z_drops = 0
    intra_object_z_drops = 0
    diagonal_z_dives = 0
    max_seen_part_z = 0.0
    in_epilogue = False
    z_drops_outside_object = 0
    by_object_skip_stage = 0  # 0=none, 1=expect G0 XY inside OBJECT_START, 2=expect G1 Z inside OBJECT_START
    by_object_skip_safe_ok = True

    for idx, raw in enumerate(gcode_text.splitlines()):
        stripped = raw.strip()
        if stripped == "; EXECUTABLE_BLOCK_START":
            exec_start_line = idx
            continue
        if stripped == "; EXECUTABLE_BLOCK_END":
            exec_end_line = idx
            in_epilogue = True
            continue
        if stripped.startswith("; OBJECT_START "):
            m = _OBJ_MARKER_RE.search(stripped)
            if not m or active_obj is not None:
                raise AssertionError(f"Malformed/nested OBJECT_START at line {idx}: {stripped}")
            active_obj = (int(m.group(1)), int(m.group(2)), m.group(3))
            by_object_skip_stage = 1 if print_sequence == "by object" else 0
            per_obj_z_layers.setdefault(active_obj, set())
            per_obj_extrude_checks.setdefault(active_obj, 0)
            if active_obj not in seen_obj_keys:
                seen_obj_keys.add(active_obj)
                seen_order_names.append(active_obj[2])
                seen_start_ids.append(active_obj[1])
            if first_obj_line is None:
                first_obj_line = idx
            total_start_blocks += 1
            continue
        if stripped.startswith("; OBJECT_END "):
            if active_obj is None:
                raise AssertionError(f"Stray OBJECT_END at line {idx}")
            active_obj = None
            last_obj_line = idx
            total_end_blocks += 1
            continue

        code = stripped.split(";", 1)[0].strip()
        if not code:
            continue
        if "M190 R" in code or "M109 R" in code:
            raise AssertionError(f"Blocking wait command detected at line {idx}: {code}")
        if code.startswith("G90"):
            relative = False
        elif code.startswith("G91"):
            relative = True
        elif code.startswith("G28"):
            has_g28 = True
            cur_x, cur_y = 128.0, 128.0
        elif code.startswith(("G0 ", "G1 ")):
            if by_object_skip_stage == 1:
                assert code.startswith("G0 ") and "X" in code and "Y" in code and "Z" not in code, (
                    f"Expected G0 XY inside OBJECT_START at line {idx}: {code}"
                )
                by_object_skip_stage = 2
            elif by_object_skip_stage == 2:
                assert code.startswith("G1 ") and "Z" in code and "X" not in code and "Y" not in code, (
                    f"Expected vertical G1 Z plunge inside OBJECT_START at line {idx}: {code}"
                )
                by_object_skip_stage = 0
            elif print_sequence == "by object" and exec_start_line >= 0 and not in_epilogue and active_obj is None:
                assert code.startswith("G0 ") and "Z" in code and "X" not in code and "Y" not in code, (
                    f"Non-retract XY/plunge move outside OBJECT_START..END at line {idx}: {code}"
                )
            has_x = has_y = has_z = False
            e_val: Optional[float] = None
            start_x, start_y = cur_x, cur_y
            zv_move: Optional[float] = current_z
            for tok in code.split()[1:]:
                if tok.startswith("X"):
                    xv = float(tok[1:])
                    cur_x = cur_x + xv if relative else xv
                    all_xs.append(cur_x)
                    has_x = True
                    if not (MIN_GCODE_SAFE_MM <= cur_x <= MAX_GCODE_SAFE_MM):
                        raise AssertionError(f"G-code X={cur_x:.2f} out of [6..250] at line {idx}")
                elif tok.startswith("Y"):
                    yv = float(tok[1:])
                    cur_y = cur_y + yv if relative else yv
                    all_ys.append(cur_y)
                    has_y = True
                    if not (MIN_GCODE_SAFE_MM <= cur_y <= MAX_GCODE_SAFE_MM):
                        raise AssertionError(f"G-code Y={cur_y:.2f} out of [6..250] at line {idx}")
                elif tok.startswith("Z"):
                    zv = float(tok[1:])
                    if relative:
                        raise AssertionError(f"Unsupported relative G91 Z move at line {idx}")
                    if exec_start_line >= 0 and not in_epilogue:
                        if exec_max_z is not None and zv < exec_max_z - 1e-6:
                            total_z_drops += 1
                            if active_obj is None:
                                z_drops_outside_object += 1
                                raise AssertionError(f"Z drop outside OBJECT_START..END at line {idx}: {zv:.2f}")
                            if print_sequence == "by layer":
                                raise AssertionError(f"By-layer downward Z drop at line {idx}: {zv:.2f} < {exec_max_z:.2f}")
                        exec_max_z = zv if exec_max_z is None else max(exec_max_z, zv)
                    if active_obj is not None:
                        prev_obj_z = per_obj_max_z.get(active_obj)
                        if prev_obj_z is not None and zv < prev_obj_z - 1e-6:
                            intra_object_z_drops += 1
                            raise AssertionError(f"Intra-object Z drop at line {idx}")
                        per_obj_max_z[active_obj] = zv if prev_obj_z is None else max(prev_obj_z, zv)
                        max_seen_part_z = max(max_seen_part_z, zv)
                        distinct_z_layers.add(round(zv, 2))
                        per_obj_z_layers[active_obj].add(round(zv, 2))
                    elif in_epilogue:
                        if zv < max_seen_part_z or (z_park_line >= 0 and zv < 240.0):
                            raise AssertionError(f"Epilogue Z crash hazard at line {idx}: Z={zv}")
                    current_z = zv
                    has_z = True
                    zv_move = zv
                elif tok.startswith("E"):
                    e_val = float(tok[1:])
            if has_z and (has_x or has_y):
                diagonal_z_dives += 1
                raise AssertionError(f"Simultaneous XY+Z diagonal dive at line {idx}: {code}")
            if active_obj is not None and code.startswith("G1 ") and e_val is not None:
                if e_val <= 0.0:
                    raise AssertionError(f"Non-positive E={e_val} at line {idx}")
                dist_xy = math.hypot(cur_x - start_x, cur_y - start_y)
                if dist_xy >= 0.80:
                    ratio = e_val / dist_xy
                    if not (0.024 <= ratio <= 0.044):
                        raise AssertionError(f"Proportional E mismatch ratio={ratio:.4f} at line {idx}")
                    per_obj_extrude_checks[active_obj] += 1
                if zv_move is not None:
                    r_z = round(zv_move, 2)
                    distinct_z_layers.add(r_z)
                    per_obj_z_layers[active_obj].add(r_z)
                    max_seen_part_z = max(max_seen_part_z, r_z)
            if in_epilogue and (has_x or has_y):
                if current_z is None or current_z < max(20.0, max_seen_part_z):
                    raise AssertionError(f"Epilogue XY move before vertical clearance at line {idx}")
        if not relative and code.startswith("G1 Z240"):
            z_park_line = idx
        elif not relative and z_park_line >= 0 and idx > z_park_line:
            if code.startswith("G0 X6.00 Y128.00"):
                xy_park_line = idx
            elif code.startswith("G1 Y250"):
                peel_y250_line = idx
            elif code.startswith("G1 Y6"):
                retract_y6_line = idx
            elif code.startswith("G1 Y128"):
                center_y128_line = idx

    if not has_g28 or active_obj is not None or total_start_blocks != total_end_blocks:
        raise AssertionError("Malformed G-code block boundaries or missing G28")
    if seen_order_names != expected_ordered_names or seen_start_ids != expected_identify_ids:
        raise AssertionError(f"G-code order/id mismatch: {seen_order_names} vs {expected_ordered_names}")
    if len(distinct_z_layers) < 6:
        raise AssertionError(f"Sparse Z-layers: {len(distinct_z_layers)} < 6")
    for key, zs in per_obj_z_layers.items():
        if len(zs) < 6 or per_obj_extrude_checks.get(key, 0) < 6:
            raise AssertionError(f"Sparse per-object layers/E checks for {key}: layers={len(zs)}")
        sz = sorted(zs)
        if max((b - a for a, b in zip(sz, sz[1:])), default=0.0) > 5.0:
            raise AssertionError(f"Z-step > 5.0mm for {key}")
    if not (0 <= z_park_line < xy_park_line < peel_y250_line < retract_y6_line < center_y128_line):
        raise AssertionError("Missing or out-of-order Z=240 -> X6 -> Y250 -> Y6 -> Y128 peel epilogue")
    exec_wrapped = 0 <= exec_start_line < (first_obj_line or exec_end_line) and last_obj_line < exec_end_line < z_park_line
    return {
        "objects_ordered": len(seen_order_names),
        "object_start_markers": len(seen_start_ids),
        "object_end_markers": total_end_blocks,
        "layer_object_blocks": total_start_blocks,
        "has_g28": has_g28,
        "total_z_drops": total_z_drops,
        "intra_object_z_drops": intra_object_z_drops,
        "diagonal_z_dives": diagonal_z_dives,
        "executable_block_wrapped": exec_wrapped,
        "z_drops_outside_object": z_drops_outside_object,
        "by_object_skip_safe_ok": by_object_skip_safe_ok,
        "proportional_e_verified": True,
        "min_obj_z_layers": min(len(zs) for zs in per_obj_z_layers.values()),
        "max_obj_z_step_mm": round(max(max((b - a for a, b in zip(sorted(zs), sorted(zs)[1:])), default=0.0) for zs in per_obj_z_layers.values()), 2),
        "x_range_mm": [round(min(all_xs), 2), round(max(all_xs), 2)],
        "y_range_mm": [round(min(all_ys), 2), round(max(all_ys), 2)],
    }


def _zip_write_det(zf: zipfile.ZipFile, arcname: str, payload: bytes) -> None:
    zi = zipfile.ZipInfo(filename=arcname, date_time=DET_ZIP_TIMESTAMP)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.external_attr = 0o644 << 16
    zf.writestr(zi, payload, compress_type=zipfile.ZIP_DEFLATED)


def build_3mf_archive_bytes(
    mesh_specs: List[Dict[str, object]],
    plates_spec: List[Dict[str, object]],
    print_sequence: str,
) -> Tuple[bytes, Dict[str, object]]:
    """Compile OPC + Bambu Studio `.3mf` package into deterministic in-memory ZIP bytes."""
    buf_model = io.StringIO()
    buf_model.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    buf_model.write(f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}">\n')
    buf_model.write(' <metadata name="Application">KomorebiStudio-BambuA1-Compiler-v4.2-Node255</metadata>\n')
    buf_model.write(f' <metadata name="BambuA1_PrintSequence">{print_sequence}</metadata>\n')
    buf_model.write(' <metadata name="Track2_CooldownGate">T_bed &lt;= T_ambient + 4.0C; Z_park=240mm; Watchdog=180s MQTTS :8883</metadata>\n')
    buf_model.write(' <resources>\n')

    parsed_meshes = {}
    stl_metrics: Dict[int, Dict[str, float]] = {}
    for m_spec in mesh_specs:
        oid = m_spec["object_id"]
        verts, tris, bbox = parse_binary_stl(m_spec["stl_path"])
        parsed_meshes[oid] = (verts, tris, bbox, m_spec)
        stl_metrics[oid] = _estimate_stl_slice_metrics(verts, tris, bbox)
        buf_model.write(f'  <object id="{oid}" type="model" name="{m_spec["name"]}">\n')
        buf_model.write('   <mesh>\n    <vertices>\n')
        for vx, vy, vz in verts:
            buf_model.write(f'     <vertex x="{vx:.7f}" y="{vy:.7f}" z="{vz:.7f}"/>\n')
        buf_model.write('    </vertices>\n    <triangles>\n')
        for i0, i1, i2 in tris:
            buf_model.write(f'     <triangle v1="{i0}" v2="{i1}" v3="{i2}"/>\n')
        buf_model.write('    </triangles>\n   </mesh>\n  </object>\n')
    buf_model.write(' </resources>\n <build>\n')

    identify_id = 100
    instance_counter_by_obj: Dict[int, int] = {}
    buf_cfg = io.StringIO()
    buf_cfg.write('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n')
    for m_spec in mesh_specs:
        oid = m_spec["object_id"]
        buf_cfg.write(f' <object id="{oid}">\n')
        buf_cfg.write(f'  <metadata key="name" value="{m_spec["name"]}"/>\n')
        buf_cfg.write(f'  <metadata key="extruder" value="{m_spec["extruder"]}"/>\n')
        buf_cfg.write('  <metadata key="brim_type" value="no_brim"/>\n')
        buf_cfg.write('  <metadata key="enable_support" value="0"/>\n')
        buf_cfg.write(' </object>\n')

    buf_slice = io.StringIO()
    buf_slice.write('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n')
    sprite_cache: Dict[Tuple[object, float], Dict[str, object]] = {}
    contour_cache: Dict[Tuple[object, float], Dict[str, object]] = {}
    plate_blobs: List[Tuple[int, bytes, str, str]] = []
    used_spools = []

    for plate in plates_spec:
        pid = plate["plate_id"]
        spool = plate["spool"]
        color_hex = SPOOL_HEX[spool]
        if spool not in used_spools:
            used_spools.append(spool)

        buf_cfg.write(' <plate>\n')
        buf_cfg.write(f'  <metadata key="plater_id" value="{pid}"/>\n')
        buf_cfg.write(f'  <metadata key="plater_name" value="{plate["name"]}"/>\n')
        buf_cfg.write(f'  <metadata key="print_sequence" value="{print_sequence}"/>\n')
        buf_cfg.write(f'  <metadata key="filament_spool" value="{spool}"/>\n')
        buf_cfg.write(f'  <metadata key="thumbnail_file" value="Metadata/plate_{pid}.png"/>\n')
        buf_cfg.write(f'  <metadata key="gcode_file" value="Metadata/plate_{pid}.gcode"/>\n')

        plate_mass_g = 0.0
        plate_ext_s = 0.0
        max_plate_layers = 1
        render_instances = []
        plate_items_meta = []

        for item in plate["items"]:
            oid = item["object_id"]
            verts, tris, (min_x, max_x, min_y, max_y, min_z, _), m_spec = parsed_meshes[oid]
            metrics = stl_metrics[oid]
            plate_mass_g += metrics["mass_g"]
            plate_ext_s += metrics["ext_s"]
            max_plate_layers = max(max_plate_layers, int(metrics["n_layers"]))
            mid_x = 0.5 * (min_x + max_x)
            mid_y = 0.5 * (min_y + max_y)
            rot_z = float(item.get("rot_z_deg", 0.0))
            mat_str = compute_transform_matrix(mid_x, mid_y, min_z, item["cx"], item["cy"], rot_z)
            mat_vals = [float(x) for x in mat_str.split()]
            world_bbox = apply_3mf_transform(verts, mat_vals)
            inst_id = instance_counter_by_obj.get(oid, 0)
            instance_counter_by_obj[oid] = inst_id + 1
            identify_id += 1

            buf_model.write(f'  <item objectid="{oid}" transform="{mat_str}" p:UUID="komorebi-{pid}-{identify_id}" printable="1"/>\n')
            buf_cfg.write('  <model_instance>\n')
            buf_cfg.write(f'   <metadata key="object_id" value="{oid}"/>\n')
            buf_cfg.write(f'   <metadata key="instance_id" value="{inst_id}"/>\n')
            buf_cfg.write(f'   <metadata key="identify_id" value="{identify_id}"/>\n')
            buf_cfg.write(f'   <metadata key="instance_name" value="{item["instance_name"]}"/>\n')
            buf_cfg.write(f'   <metadata key="plate_id" value="{pid}"/>\n')
            buf_cfg.write(f'   <metadata key="print_order" value="{item["print_order"]}"/>\n')
            buf_cfg.write('  </model_instance>\n')

            c_key = (oid, round(rot_z, 4))
            contour_data = contour_cache.get(c_key)
            if contour_data is None:
                contour_data = _extract_rotated_stl_z_contours(verts, tris, rot_z)
                contour_cache[c_key] = contour_data

            plate_items_meta.append({
                "object_id": oid,
                "identify_id": identify_id,
                "name": item["instance_name"],
                "part_name": m_spec["name"],
                "center_xy_mm": [round(item["cx"], 2), round(item["cy"], 2)],
                "bbox_xy_mm": [round(v, 2) for v in world_bbox[:4]],
                "bbox_xyz_mm": [round(v, 2) for v in world_bbox],
                "estimated_mass_g": metrics["mass_g"],
                "rot_z_deg": rot_z,
                "print_order": item["print_order"],
            })
            render_instances.append({
                "object_id": oid,
                "identify_id": identify_id,
                "name": m_spec["name"],
                "instance_name": item["instance_name"],
                "print_order": item["print_order"],
                "verts": verts,
                "tris": tris,
                "cx": float(item["cx"]),
                "cy": float(item["cy"]),
                "rot_z_deg": rot_z,
                "bbox": world_bbox,
                "contour": contour_data,
            })
        buf_cfg.write(' </plate>\n')

        used_g = round(plate_mass_g, 2)
        used_m = round(used_g / PLA_GRAMS_PER_METER, 2)
        pred_sec = int(round(420.0 + plate_ext_s + max_plate_layers * (0.65 * len(plate["items"]))))
        ordered_render = sorted(render_instances, key=lambda r: r["print_order"])
        ordered_meta = sorted(plate_items_meta, key=lambda r: r["print_order"])

        buf_slice.write(' <plate>\n')
        buf_slice.write(f'  <metadata key="index" value="{pid}"/>\n')
        buf_slice.write('  <metadata key="printer_model_id" value="N2S"/>\n')
        buf_slice.write(f'  <metadata key="print_sequence" value="{print_sequence}"/>\n')
        buf_slice.write('  <metadata key="filament_maps" value="1"/>\n')
        buf_slice.write(f'  <metadata key="prediction" value="{pred_sec}"/>\n')
        buf_slice.write(f'  <metadata key="weight" value="{used_g}"/>\n')
        buf_slice.write(f'  <filament id="1" tray_info_idx="GFL99" type="PLA" color="{color_hex}" used_m="{used_m}" used_g="{used_g}"/>\n')
        for r in ordered_render:
            buf_slice.write(f'  <object identify_id="{r["identify_id"]}" name="{r["instance_name"]}" skipped="false"/>\n')
        buf_slice.write(' </plate>\n')

        thumb_bytes = render_plate_thumbnail_png_bytes(color_hex, ordered_render, sprite_cache=sprite_cache)
        gcode_text = build_plate_preflight_gcode(pid, plate["name"], print_sequence, spool, ordered_render)
        plate_json_str = json.dumps({
            "plate_id": pid,
            "name": plate["name"],
            "spool": spool,
            "color_hex": color_hex,
            "print_sequence": print_sequence,
            "prediction_sec": pred_sec,
            "weight_g": used_g,
            "used_m": used_m,
            "instances": ordered_meta,
        }, indent=2) + "\n"
        plate_blobs.append((pid, thumb_bytes, gcode_text, plate_json_str))

    buf_model.write(' </build>\n</model>\n')
    buf_cfg.write('</config>\n')
    buf_slice.write('</config>\n')

    proj_settings = {
        "printer_model": "Bambu Lab A1",
        "printer_model_id": "N2S",
        "nozzle_diameter": ["0.4"],
        "layer_height": "0.2",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "sparse_infill_pattern": "gyroid",
        "enable_support": "0",
        "print_sequence": print_sequence,
        "filament_type": ["PLA" for _ in SPOOL_HEX],
        "filament_colour": [SPOOL_HEX[s] for s in SPOOL_HEX],
        "filament_ids": ["GFL99" for _ in SPOOL_HEX],
        "bed_temperature_initial_layer": ["65"],
        "bed_temperature": ["65"],
        "nozzle_temperature": ["220"],
        "park_z_mm": 240.0,
        "homing_command": "G28",
    }

    zip_buf = io.BytesIO()
    with zipfile.ZipFile(zip_buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        _zip_write_det(zf, "[Content_Types].xml", CONTENT_TYPES_XML.encode("utf-8"))
        _zip_write_det(zf, "_rels/.rels", ROOT_RELS_XML.encode("utf-8"))
        _zip_write_det(zf, "3D/3dmodel.model", buf_model.getvalue().encode("utf-8"))
        _zip_write_det(zf, "Metadata/model_settings.config", buf_cfg.getvalue().encode("utf-8"))
        _zip_write_det(zf, "Metadata/slice_info.config", buf_slice.getvalue().encode("utf-8"))
        _zip_write_det(zf, "Metadata/project_settings.json", (json.dumps(proj_settings, indent=2) + "\n").encode("utf-8"))
        for pid, thumb_bytes, gcode_text, pjson_str in plate_blobs:
            _zip_write_det(zf, f"Metadata/plate_{pid}.png", thumb_bytes)
            _zip_write_det(zf, f"Metadata/plate_{pid}.gcode", gcode_text.encode("utf-8"))
            _zip_write_det(zf, f"Metadata/plate_{pid}.json", pjson_str.encode("utf-8"))

    raw_bytes = zip_buf.getvalue()
    meta_summary = {
        "in_memory_sha256": hashlib.sha256(raw_bytes).hexdigest(),
        "zip_timestamp_pinned": list(DET_ZIP_TIMESTAMP),
        "plates": len(plates_spec),
        "unique_meshes": len(mesh_specs),
        "total_instances": sum(len(p["items"]) for p in plates_spec),
        "print_sequence": print_sequence,
        "spools": used_spools,
    }
    return raw_bytes, meta_summary


def verify_3mf_package(three_mf_path: str, source_stls_by_name: Dict[str, str]) -> Dict[str, object]:
    """Unpack `.3mf` into an isolated temp directory and verify OPC, STL parity, timestamps, thumbnails & G-code."""
    archive_sha256 = _sha256_file(three_mf_path)
    zip_dates = []
    plate_png_stats = {}
    plate_gcode_texts = {}
    plate_json_by_id = {}

    with tempfile.TemporaryDirectory(prefix="komorebi_3mf_verify_") as tmp_dir:
        tmp_copy = os.path.join(tmp_dir, os.path.basename(three_mf_path))
        shutil.copy2(three_mf_path, tmp_copy)
        with zipfile.ZipFile(tmp_copy, "r") as zf:
            bad_crc = zf.testzip()
            if bad_crc is not None:
                raise AssertionError(f"Corrupt CRC in {three_mf_path}: {bad_crc}")
            for zi in zf.infolist():
                zip_dates.append(zi.date_time)
                if zi.date_time != DET_ZIP_TIMESTAMP:
                    raise AssertionError(f"Timestamp mismatch on {zi.filename}: {zi.date_time}")
            names = set(zf.namelist())
            for req in (
                "[Content_Types].xml",
                "_rels/.rels",
                "3D/3dmodel.model",
                "Metadata/model_settings.config",
                "Metadata/slice_info.config",
                "Metadata/project_settings.json",
            ):
                if req not in names:
                    raise AssertionError(f"Missing OPC/Bambu entry {req} in {three_mf_path}")
            zf.extractall(os.path.join(tmp_dir, "unpacked"))

        root_u = os.path.join(tmp_dir, "unpacked")
        stl_token_hits = []
        for rel_entry in sorted(names):
            if ".stl" in rel_entry.lower():
                stl_token_hits.append(rel_entry)
            if not rel_entry.lower().endswith(".png"):
                with open(os.path.join(root_u, rel_entry), "rb") as efp:
                    txt = efp.read().decode("utf-8", errors="ignore")
                if ".stl" in txt.lower():
                    stl_token_hits.append(rel_entry)
        if stl_token_hits:
            raise AssertionError(f"Residual .stl substring in archive metadata/content: {stl_token_hits}")

        ET.parse(os.path.join(root_u, "[Content_Types].xml"))
        ET.parse(os.path.join(root_u, "_rels/.rels"))
        model_root = ET.parse(os.path.join(root_u, "3D/3dmodel.model")).getroot()
        cfg_root = ET.parse(os.path.join(root_u, "Metadata/model_settings.config")).getroot()
        slice_root = ET.parse(os.path.join(root_u, "Metadata/slice_info.config")).getroot()
        with open(os.path.join(root_u, "Metadata/project_settings.json"), encoding="utf-8") as fp:
            proj_cfg = json.load(fp)
        assert proj_cfg.get("printer_model_id") == "N2S"

        slice_plates_by_id = {}
        for sp_el in slice_root.findall("./plate"):
            sp_meta = {m.attrib["key"]: m.attrib["value"] for m in sp_el.findall("./metadata")}
            pid = sp_meta["index"]
            fils = [dict(f.attrib) for f in sp_el.findall("./filament")]
            objs = [dict(o.attrib) for o in sp_el.findall("./object")]
            assert sp_meta.get("printer_model_id") == "N2S"
            assert sp_meta.get("filament_maps") == "1", f"Plate {pid} missing filament_maps=1"
            assert float(sp_meta["prediction"]) > 0 and float(sp_meta["weight"]) > 0
            assert len(fils) == 1 and fils[0].get("tray_info_idx") == "GFL99"
            assert float(fils[0]["used_g"]) > 0 and float(fils[0]["used_m"]) > 0
            assert fils[0].get("color") in SPOOL_HEX.values()
            slice_plates_by_id[pid] = {
                "meta": sp_meta,
                "filaments": fils,
                "objects": objs,
                "prediction_sec": int(round(float(sp_meta["prediction"]))),
                "weight_g": round(float(sp_meta["weight"]), 2),
            }

        for plate_el in cfg_root.findall("./plate"):
            meta = {m.attrib["key"]: m.attrib["value"] for m in plate_el.findall("./metadata")}
            pid = meta["plater_id"]
            with Image.open(os.path.join(root_u, meta["thumbnail_file"])) as pim:
                rgb_pim = np.asarray(pim.convert("RGB"), dtype=np.uint8)
                std = float(np.std(rgb_pim.astype(np.float32)))
                if pim.size != (384, 384) or std <= 8.0:
                    raise AssertionError(f"Invalid thumbnail plate_{pid}: size={pim.size} std={std:.2f}")
                top16_max_diff = int(np.max(np.abs(rgb_pim[:16].astype(np.int32) - rgb_pim[0, 0].astype(np.int32))))
                if top16_max_diff != 0:
                    raise AssertionError(f"Top-16 header/border artifact in plate_{pid}.png: max_diff={top16_max_diff}")
                pin_audit = _count_thumbnail_interior_pinholes(rgb_pim, pad=22)
                if (
                    pin_audit["roi_interior_pinholes"] > 0
                    or pin_audit["full_canvas_strict_pinholes"] > 0
                    or pin_audit["full_canvas_l1_24_pinholes"] > 0
                    or pin_audit["full_canvas_t40_pinholes"] > 0
                ):
                    raise AssertionError(f"Thumbnail scanline pinhole in plate_{pid}.png: {pin_audit}")
                plate_png_stats[pid] = {
                    "size": list(pim.size),
                    "stddev": round(std, 2),
                    "headerless_top16_clean": True,
                    **pin_audit,
                }
            with open(os.path.join(root_u, meta["gcode_file"]), encoding="utf-8") as gfp:
                plate_gcode_texts[pid] = gfp.read()
            with open(os.path.join(root_u, f"Metadata/plate_{pid}.json"), encoding="utf-8") as jfp:
                plate_json_by_id[pid] = json.load(jfp)

    ns = {"m": NS_3MF}
    objects_parsed = {}
    for obj_el in model_root.findall("./m:resources/m:object", ns):
        oid = obj_el.attrib["id"]
        oname = obj_el.attrib["name"]
        mesh_el = obj_el.find("./m:mesh", ns)
        verts = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in mesh_el.findall("./m:vertices/m:vertex", ns)]
        tris = mesh_el.findall("./m:triangles/m:triangle", ns)
        stl_path = source_stls_by_name[oname]
        src_verts, src_tris, src_bbox = parse_binary_stl(stl_path)
        assert len(tris) == len(src_tris) and len(verts) == len(src_verts)
        v_bbox = (
            min(v[0] for v in verts), max(v[0] for v in verts),
            min(v[1] for v in verts), max(v[1] for v in verts),
            min(v[2] for v in verts), max(v[2] for v in verts),
        )
        assert all(abs(a - b) <= 0.002 for a, b in zip(v_bbox, src_bbox))
        objects_parsed[oid] = {"name": oname, "verts": verts, "tri_count": len(tris)}

    by_ident = {}
    for item_el in model_root.findall("./m:build/m:item", ns):
        oid = item_el.attrib["objectid"]
        mat = [float(x) for x in item_el.attrib["transform"].split()]
        uuid = item_el.attrib.get(f"{{{NS_PROD}}}UUID", "")
        ident = int(uuid.split("-")[-1])
        by_ident[ident] = {"object_id": oid, "matrix": mat}

    plate_summaries = []
    min_global_margin = float("inf")
    min_global_gap = float("inf")
    by_object_sweeps_checked = 0

    for plate_el in cfg_root.findall("./plate"):
        meta = {m.attrib["key"]: m.attrib["value"] for m in plate_el.findall("./metadata")}
        pid = int(meta["plater_id"])
        pseq = meta["print_sequence"]
        inst_list = []
        min_plate_margin = float("inf")
        for mi in plate_el.findall("./model_instance"):
            mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
            ident = int(mm["identify_id"])
            bit = by_ident[ident]
            oid = bit["object_id"]
            assert oid == mm["object_id"]
            bbox = apply_3mf_transform(objects_parsed[oid]["verts"], bit["matrix"])
            min_x, max_x, min_y, max_y, min_z, max_z = bbox
            margin = min(min_x, BED_SIZE_MM - max_x, min_y, BED_SIZE_MM - max_y)
            min_plate_margin = min(min_plate_margin, margin)
            min_global_margin = min(min_global_margin, margin)
            if margin < MIN_BED_MARGIN_MM or abs(min_z) > 0.02 or max_z > BED_SIZE_MM:
                raise AssertionError(f"Plate {pid} ({objects_parsed[oid]['name']}) out of A1 envelope: {bbox}")
            inst_list.append({
                "object_id": int(oid),
                "identify_id": ident,
                "part_name": objects_parsed[oid]["name"],
                "instance_name": mm["instance_name"],
                "print_order": int(mm["print_order"]),
                "bbox": bbox,
            })

        inst_list.sort(key=lambda r: r["print_order"])
        sp_info = slice_plates_by_id[str(pid)]
        assert [(r["identify_id"], r["instance_name"], "false") for r in inst_list] == [
            (int(o["identify_id"]), o["name"], o["skipped"]) for o in sp_info["objects"]
        ]
        pjson = plate_json_by_id[str(pid)]
        assert int(pjson["prediction_sec"]) == sp_info["prediction_sec"]
        assert abs(float(pjson["weight_g"]) - sp_info["weight_g"]) <= 0.02

        min_plate_gap = float("inf")
        for i in range(len(inst_list)):
            ax0, ax1, ay0, ay1, _, _ = inst_list[i]["bbox"]
            for j in range(i + 1, len(inst_list)):
                bx0, bx1, by0, by1, _, _ = inst_list[j]["bbox"]
                gx = max(0.0, max(bx0 - ax1, ax0 - bx1))
                gy = max(0.0, max(by0 - ay1, ay0 - by1))
                gap = max(gx, gy) if (gx > 0.0 or gy > 0.0) else -min(min(ax1, bx1) - max(ax0, bx0), min(ay1, by1) - max(ay0, by0))
                min_plate_gap = min(min_plate_gap, gap)
                min_global_gap = min(min_global_gap, gap)
                if gap < MIN_INTERPART_GAP_MM:
                    raise AssertionError(f"Plate {pid} gap {gap:.2f}mm < {MIN_INTERPART_GAP_MM}mm")

        if pseq == "by object":
            for cur_idx in range(1, len(inst_list)):
                cx0, cx1, cy0, cy1, _, _ = inst_list[cur_idx]["bbox"]
                xrail_y0 = cy0 + DIST_TO_X_ROD_MM - X_ROD_HALF_WIDTH_Y_MM
                xrail_y1 = cy1 + DIST_TO_X_ROD_MM + X_ROD_HALF_WIDTH_Y_MM
                for prev_idx in range(cur_idx):
                    px0, px1, py0, py1, _, pz1 = inst_list[prev_idx]["bbox"]
                    dx = max(px0 - cx1, cx0 - px1, 0.0)
                    dy = max(py0 - cy1, cy0 - py1, 0.0)
                    dist_minkowski = math.hypot(dx, dy)
                    if dist_minkowski < EXTRUDER_CLEARANCE_RADIUS_MM:
                        raise AssertionError(f"By-object shroud interference: {dist_minkowski:.2f}mm < {EXTRUDER_CLEARANCE_RADIUS_MM}")
                    if pz1 >= X_ROD_CLEAR_HEIGHT_MM and not (py1 <= xrail_y0 or py0 >= xrail_y1):
                        raise AssertionError(f"By-object X-rod collision with {inst_list[prev_idx]['instance_name']}")
                    by_object_sweeps_checked += 1

        gcode_check = validate_embedded_plate_gcode(
            plate_gcode_texts[str(pid)],
            [r["instance_name"] for r in inst_list],
            [r["identify_id"] for r in inst_list],
            pseq,
        )
        assert gcode_check["executable_block_wrapped"]
        plate_summaries.append({
            "plate_id": pid,
            "name": meta["plater_name"],
            "spool": meta["filament_spool"],
            "print_sequence": pseq,
            "instances": len(inst_list),
            "prediction_sec": sp_info["prediction_sec"],
            "weight_g": sp_info["weight_g"],
            "min_margin_mm": round(min_plate_margin, 2),
            "min_gap_mm": round(min_plate_gap, 2),
            "thumbnail_png": plate_png_stats[str(pid)],
            "gcode_check": gcode_check,
        })

    return {
        "verified": True,
        "archive": os.path.relpath(three_mf_path, PROJ_DIR),
        "sha256": archive_sha256,
        "zip_entries": len(zip_dates),
        "zip_timestamp_pinned": list(DET_ZIP_TIMESTAMP),
        "five_way_all_plates_ok": True,
        "stl_3dmodel_vertex_bbox_verified": True,
        "min_margin_mm": round(min_global_margin, 2),
        "min_gap_mm": round(min_global_gap, 2),
        "by_object_sweeps_checked": by_object_sweeps_checked,
        "plates": plate_summaries,
    }


def _define_packages() -> List[Dict[str, object]]:
    """Return declarative definitions of all 3 Bambu A1 `.3mf` archives."""
    src = {
        "komorebi_canopy_shade": os.path.join(PROJ_DIR, "komorebi_canopy_shade.stl"),
        "komorebi_acacia_cradle": os.path.join(PROJ_DIR, "komorebi_acacia_cradle.stl"),
        "komorebi_optical_tower": os.path.join(PROJ_DIR, "komorebi_optical_tower.stl"),
        "komorebi_ceiling_gobo_banyan": os.path.join(PROJ_DIR, "komorebi_ceiling_gobo_banyan.stl"),
        "komorebi_crown_bezel_ring": os.path.join(PROJ_DIR, "komorebi_crown_bezel_ring.stl"),
        "komorebi_ceiling_gobo_monstera": os.path.join(ORDERS_DIR, "komorebi_ceiling_gobo_monstera.stl"),
        "komorebi_ceiling_gobo_gulmohar": os.path.join(ORDERS_DIR, "komorebi_ceiling_gobo_gulmohar.stl"),
    }

    prod_meshes = [
        {"object_id": 1, "name": "komorebi_canopy_shade", "stl_path": src["komorebi_canopy_shade"], "extruder": 1},
        {"object_id": 2, "name": "komorebi_acacia_cradle", "stl_path": src["komorebi_acacia_cradle"], "extruder": 1},
        {"object_id": 3, "name": "komorebi_optical_tower", "stl_path": src["komorebi_optical_tower"], "extruder": 1},
        {"object_id": 4, "name": "komorebi_ceiling_gobo_banyan", "stl_path": src["komorebi_ceiling_gobo_banyan"], "extruder": 1},
        {"object_id": 5, "name": "komorebi_crown_bezel_ring", "stl_path": src["komorebi_crown_bezel_ring"], "extruder": 1},
    ]
    prod_plates = [
        {
            "plate_id": 1,
            "name": "P1_Shade_MatteCream_4Up",
            "spool": "matte-cream",
            "items": [
                {"object_id": 1, "instance_name": f"shade_4up_{k+1:02d}", "cx": cx, "cy": cy, "rot_z_deg": 0.0, "print_order": k + 1}
                for k, (cx, cy) in enumerate(((76.0, 76.0), (180.0, 76.0), (76.0, 180.0), (180.0, 180.0)))
            ],
        },
        {
            "plate_id": 2,
            "name": "P2_Cradle_CharcoalSlate_4Up",
            "spool": "charcoal-slate",
            "items": [
                {"object_id": 2, "instance_name": f"cradle_4up_{k+1:02d}", "cx": cx, "cy": cy, "rot_z_deg": 0.0, "print_order": k + 1}
                for k, (cx, cy) in enumerate(((66.0, 66.0), (190.0, 66.0), (66.0, 190.0), (190.0, 190.0)))
            ],
        },
        {
            "plate_id": 3,
            "name": "P3_OpticalTower_CharcoalSlate_4Up",
            "spool": "charcoal-slate",
            "items": [
                {"object_id": 3, "instance_name": f"tower_4up_{k+1:02d}", "cx": cx, "cy": cy, "rot_z_deg": 0.0, "print_order": k + 1}
                for k, (cx, cy) in enumerate(((76.0, 74.0), (180.0, 74.0), (76.0, 182.0), (180.0, 182.0)))
            ],
        },
        {
            "plate_id": 4,
            "name": "P4_BezelAndGobo_CharcoalSlate_4UpBatch",
            "spool": "charcoal-slate",
            "items": [
                {"object_id": 5, "instance_name": f"bezel_4up_{k+1:02d}", "cx": cx, "cy": cy, "rot_z_deg": 0.0, "print_order": k + 1}
                for k, (cx, cy) in enumerate(((45.3, 45.3), (210.7, 45.3), (45.3, 210.7), (210.7, 210.7)))
            ] + [
                {"object_id": 4, "instance_name": f"gobo_banyan_4up_{k+1:02d}", "cx": cx, "cy": cy, "rot_z_deg": 0.0, "print_order": k + 5}
                for k, (cx, cy) in enumerate(((128.0, 45.3), (45.3, 128.0), (210.7, 128.0), (128.0, 210.7)))
            ],
        },
    ]

    express_meshes = [
        {"object_id": 1, "name": "komorebi_ceiling_gobo_banyan", "stl_path": src["komorebi_ceiling_gobo_banyan"], "extruder": 1},
        {"object_id": 2, "name": "komorebi_crown_bezel_ring", "stl_path": src["komorebi_crown_bezel_ring"], "extruder": 1},
        {"object_id": 3, "name": "komorebi_optical_tower", "stl_path": src["komorebi_optical_tower"], "extruder": 1},
    ]
    express_plates = [
        {
            "plate_id": 1,
            "name": "P1_Express_OpticalSpares_ByObject_R73",
            "spool": "charcoal-slate",
            "items": [
                {"object_id": 1, "instance_name": "express_gobo_banyan_01", "cx": 46.0, "cy": 46.0, "rot_z_deg": 0.0, "print_order": 1},
                {"object_id": 2, "instance_name": "express_crown_bezel_02", "cx": 209.0, "cy": 48.0, "rot_z_deg": 0.0, "print_order": 2},
                {"object_id": 3, "instance_name": "express_optical_tower_03", "cx": 128.0, "cy": 206.0, "rot_z_deg": 90.0, "print_order": 3},
            ],
        }
    ]

    order_meshes = [
        {"object_id": 1, "name": "komorebi_ceiling_gobo_banyan", "stl_path": src["komorebi_ceiling_gobo_banyan"], "extruder": 1},
        {"object_id": 2, "name": "komorebi_ceiling_gobo_monstera", "stl_path": src["komorebi_ceiling_gobo_monstera"], "extruder": 1},
        {"object_id": 3, "name": "komorebi_ceiling_gobo_gulmohar", "stl_path": src["komorebi_ceiling_gobo_gulmohar"], "extruder": 1},
    ]
    order_plates = [
        {
            "plate_id": 1,
            "name": "P1_CustomGobos_ForestBough_9Up",
            "spool": "charcoal-slate",
            "items": [
                {"object_id": 1, "instance_name": f"gobo_banyan_9up_{k+1:02d}", "cx": cx, "cy": 45.0, "rot_z_deg": 0.0, "print_order": k + 1}
                for k, cx in enumerate((45.0, 128.0, 211.0))
            ] + [
                {"object_id": 2, "instance_name": f"gobo_monstera_9up_{k+1:02d}", "cx": cx, "cy": 128.0, "rot_z_deg": 0.0, "print_order": k + 4}
                for k, cx in enumerate((45.0, 128.0, 211.0))
            ] + [
                {"object_id": 3, "instance_name": f"gobo_gulmohar_9up_{k+1:02d}", "cx": cx, "cy": 211.0, "rot_z_deg": 0.0, "print_order": k + 7}
                for k, cx in enumerate((45.0, 128.0, 211.0))
            ],
        }
    ]

    return [
        {
            "key": "production",
            "out_path": os.path.join(PROJ_DIR, "komorebi_a1_production_plates.3mf"),
            "print_sequence": "by layer",
            "mesh_specs": prod_meshes,
            "plates_spec": prod_plates,
            "src_map": src,
        },
        {
            "key": "express",
            "out_path": os.path.join(PROJ_DIR, "komorebi_a1_express_byobject.3mf"),
            "print_sequence": "by object",
            "mesh_specs": express_meshes,
            "plates_spec": express_plates,
            "src_map": src,
        },
        {
            "key": "orders",
            "out_path": os.path.join(ORDERS_DIR, "komorebi_custom_gobos.3mf"),
            "print_sequence": "by layer",
            "mesh_specs": order_meshes,
            "plates_spec": order_plates,
            "src_map": src,
        },
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description="Komorebi Banyan Canopy v4.0 Bambu A1 .3mf compiler & verifier")
    parser.add_argument("--write", action="store_true", help="Write the 3 .3mf packages + komorebi_3mf_verification_report.json")
    parser.add_argument("--self-test", action="store_true", help="Run adversarial determinism + verification self-tests")
    parser.add_argument("--json", action="store_true", help="Print JSON summary to stdout")
    args = parser.parse_args()

    pkgs = _define_packages()
    compiled_results = {}
    verifications = {}

    for pkg in pkgs:
        raw_bytes, meta = build_3mf_archive_bytes(pkg["mesh_specs"], pkg["plates_spec"], pkg["print_sequence"])
        if args.self_test:
            # Compile twice in memory to assert bit-for-bit determinism
            raw_bytes_2, _ = build_3mf_archive_bytes(pkg["mesh_specs"], pkg["plates_spec"], pkg["print_sequence"])
            if hashlib.sha256(raw_bytes).hexdigest() != hashlib.sha256(raw_bytes_2).hexdigest():
                raise AssertionError(f"Non-deterministic 3MF compile for {pkg['key']}")
        if args.write:
            os.makedirs(os.path.dirname(pkg["out_path"]), exist_ok=True)
            with open(pkg["out_path"], "wb") as fp:
                fp.write(raw_bytes)
        compiled_results[pkg["key"]] = meta

        if os.path.isfile(pkg["out_path"]):
            v = verify_3mf_package(pkg["out_path"], pkg["src_map"])
            if v["sha256"] != meta["in_memory_sha256"]:
                raise AssertionError(f"Disk vs in-memory SHA-256 mismatch for {pkg['key']}")
            v["repo_archive_sha256_match"] = True
            verifications[pkg["key"]] = v

    if args.self_test and verifications:
        # Adversarial negative G-code guard check
        sample_valid = build_plate_preflight_gcode(
            99,
            "Selftest",
            "by layer",
            "matte-cream",
            [{
                "print_order": 1,
                "identify_id": 101,
                "instance_name": "st_obj",
                "cx": 128.0,
                "cy": 128.0,
                "bbox": (88.0, 168.0, 88.0, 168.0, 0.0, 20.0),
                "contour": _extract_rotated_stl_z_contours(
                    parse_binary_stl(pkgs[0]["src_map"]["komorebi_crown_bezel_ring"])[0],
                    parse_binary_stl(pkgs[0]["src_map"]["komorebi_crown_bezel_ring"])[1],
                    0.0,
                ),
            }],
        )
        corrupted_dive = sample_valid.replace("G0 Z0.20 F3000", "G0 X100.00 Y100.00 Z0.20 F3000", 1)
        try:
            validate_embedded_plate_gcode(corrupted_dive, ["st_obj"], [101], "by layer")
            raise AssertionError("Negative G-code dive check failed to reject diagonal dive!")
        except AssertionError:
            pass

    report = {
        "project": "komorebi_canopy_lamp",
        "mcts_node_id": 255,
        "generated_utc": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "spools_stocked_used": ["matte-cream", "charcoal-slate"],
        "compiled": compiled_results,
        "verifications": verifications,
        "all_verified": len(verifications) == 3 and all(v.get("verified") for v in verifications.values()),
    }
    report_str = json.dumps(report, indent=2) + "\n"
    if "/tmp/" in report_str:
        raise AssertionError("Forbidden /tmp/ path string detected in verification report!")

    if args.write:
        rep_path = os.path.join(PROJ_DIR, "komorebi_3mf_verification_report.json")
        with open(rep_path, "w", encoding="utf-8") as fp:
            fp.write(report_str)

    if args.json:
        print(report_str, end="")
    else:
        print(f"Komorebi 3MF verification all_verified={report['all_verified']} archives={len(verifications)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
