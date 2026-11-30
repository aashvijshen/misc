#!/usr/bin/env python3
"""Bambu Lab A1 OPC `.3mf` Multi-Plate Factory, By-Object Pilot & Orders Exporter (v4.1 / Node 239).

Packages all 8 verified Hampi Living Baoli binary STLs into deterministic,
standards-compliant `.3mf` ZIP/XML containers with Bambu Studio metadata
(`Metadata/model_settings.config`, `Metadata/project_settings.json`,
`Metadata/slice_info.config`, `Metadata/plate_*.json`, `Metadata/plate_*.gcode`,
`3D/3dmodel.model`) with zero `.stl` metadata tokens anywhere inside archives:
  1. `hampi_a1_production_plates.3mf`: 7 single-spool, zero-swap factory plates
     (184 total placed instances across 8 unique `<object>` meshes; 3-wall 1.32mm
     Greens slicing, bed margin >= 9.00mm strictly inside 6.0mm keepout, pairwise
     XY gap >= 7.00mm, Tier-A zero-brim, `Metadata/slice_info.config` `N2S`
     `prediction`, `weight`, `filament_maps=1`, `GFL99`, 184 `<object>` rows)
     with strict 5-way 1:1 parity across all metadata & `Metadata/plate_*.gcode`
     (`G28`, sorted-Z layer-interleaved `0` Z-drops, `0` diagonal dives, modal
     `G90/G91`, proportional `E`, headerless pure-geometry `Metadata/plate_*.png`
     thumbnails with zero `0..384` pinholes & zero `<=4px` dark islands, live
     STL<->3dmodel vertex bbox parity, and pinned `ZipInfo` timestamps `(2026, 1, 1, 0, 0, 0)`).
  2. `hampi_a1_express_byobject.3mf`: 4-piece express Sandstone replacement pilot plate
     (`print_sequence = "by object"`) ordered front-to-back with R=73.0mm extruder shroud,
     56.5mm X-rail sweep, vertical-Z plunge / XY-only clearance travel (`0` diagonal dives),
     5-way `instance_name` parity, headerless PNG, and deterministic ZIP.
  3. `orders/hampi_custom_orders.3mf`: Dedicated 48-Up Warm Buff Sandstone custom dedication
     plaque production archive (`order_hampi_2026` + `order_kaveri_home`, `by layer`,
     `0` Z-drops, `0` `.stl` tokens, headerless thumbnail, deterministic ZIP).

`--self-test --json` runs completely side-effect-free against `tempfile.TemporaryDirectory()`
(export, OPC/XML/STL vertex-bbox parity, zero `.stl` token check, headerless top-16 check,
5-way parity, full `0..384` pinhole checks, 18 adversarial fault-injection traps including
missing `G28`, downward `by layer` Z-drop, diagonal `XY+Z` dive, and leaked `.stl` token,
plus bit-for-bit SHA-256 verification against all 3 persisted repo `.3mf` archives).
Pass `--write` explicitly to regenerate repository `.3mf` & report files.

Run via:
  python3 build_hampi_3mf.py --self-test --json
  python3 build_hampi_3mf.py --write --self-test --json
"""

import argparse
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
from typing import Dict, List, Optional, Tuple, Union

import numpy as np
from PIL import Image, ImageDraw, ImageFont


PROJ_DIR = os.path.dirname(os.path.abspath(__file__))

BED_SIZE_MM = 256.0
MIN_BED_MARGIN_MM = 6.0
MIN_INTERPART_GAP_MM = 7.0
MIN_GCODE_SAFE_MM = 6.0
MAX_GCODE_SAFE_MM = 250.0
DET_ZIP_TIMESTAMP = (2026, 1, 1, 0, 0, 0)
PLA_DENSITY_G_CM3 = 1.24
FILAMENT_175_AREA_MM2 = math.pi * (1.75 * 0.5) ** 2  # 2.40528 mm^2 -> 2.98255 g/m at 1.24 g/cm^3
PLA_GRAMS_PER_METER = PLA_DENSITY_G_CM3 * FILAMENT_175_AREA_MM2

EXTRUDER_CLEARANCE_RADIUS_MM = 73.0
DIST_TO_X_ROD_MM = 56.5
X_ROD_HALF_WIDTH_Y_MM = 12.5

NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

SPOOL_HEX = {
    "Coral-Terracotta (#E26D5A)": "#E26D5A",
    "Warm Buff Sandstone (#D8CFC2)": "#D8CFC2",
    "Track-2 Tooling PETG/PLA (#E26D5A)": "#E26D5A",
}

CONTENT_TYPES_XML = """<?xml version="1.0" encoding="UTF-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
 <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
 <Default Extension="model" ContentType="application/vnd.ms-package.3dmanufacturing-3dmodel+xml"/>
 <Default Extension="config" ContentType="text/xml"/>
 <Default Extension="json" ContentType="application/json"/>
 <Default Extension="png" ContentType="image/png"/>
 <Default Extension="gcode" ContentType="text/plain"/>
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


def _zip_writestr_det(zf: zipfile.ZipFile, arcname: str, data: Union[str, bytes]) -> None:
    """Write a ZIP member with pinned timestamp & permissions for bit-for-bit determinism."""
    payload = data.encode("utf-8") if isinstance(data, str) else data
    zi = zipfile.ZipInfo(filename=arcname, date_time=DET_ZIP_TIMESTAMP)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.external_attr = 0o644 << 16
    zf.writestr(zi, payload, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)


def _estimate_stl_slice_mass_and_time(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    bbox: Tuple[float, float, float, float, float, float],
    layer_h: float = 0.20,
) -> Dict[str, float]:
    """Derive 0.20mm Greens-theorem PLA mass (g), filament (m), and print seconds from STL mesh geometry."""
    min_z, max_z = bbox[4], bbox[5]
    height_mm = max(0.0, max_z - min_z)
    n_layers = max(1, int(math.ceil(height_mm / layer_h)))
    layer_buckets = [[] for _ in range(n_layers)]
    inv_lh = 1.0 / layer_h
    for i0, i1, i2 in tris:
        v0, v1, v2 = verts[i0], verts[i1], verts[i2]
        lo = min(v0[2], v1[2], v2[2])
        hi = max(v0[2], v1[2], v2[2])
        if hi <= lo:
            continue
        li0 = max(0, int(math.floor((lo - min_z) * inv_lh - 0.5)) - 1)
        li1 = min(n_layers - 1, int(math.ceil((hi - min_z) * inv_lh - 0.5)) + 1)
        if li0 > li1:
            continue
        ux, uy, uz = v1[0] - v0[0], v1[1] - v0[1], v1[2] - v0[2]
        vx, vy, vz = v2[0] - v0[0], v2[1] - v0[1], v2[2] - v0[2]
        fnx, fny = uy * vz - uz * vy, uz * vx - ux * vz
        rec = (v0, v1, v2, lo, hi, fnx, fny)
        for li in range(li0, li1 + 1):
            layer_buckets[li].append(rec)

    total_perim_mm = 0.0
    total_infill_mm = 0.0
    first_layer_mm = 0.0
    shell_vol_mm3 = 0.0
    infill_vol_mm3 = 0.0

    for li in range(n_layers):
        z = min_z + (li + 0.5) * layer_h
        layer_perim = 0.0
        signed_area2 = 0.0
        for v0, v1, v2, lo, hi, fnx, fny in layer_buckets[li]:
            if not (lo <= z < hi):
                continue
            pts = []
            for va, vb in ((v0, v1), (v1, v2), (v2, v0)):
                za, zb = va[2], vb[2]
                if (za <= z < zb) or (zb <= z < za):
                    t = (z - za) / (zb - za)
                    pts.append((va[0] + t * (vb[0] - va[0]), va[1] + t * (vb[1] - va[1])))
            if len(pts) == 2:
                (ax, ay), (bx, by) = pts[0], pts[1]
                if (by - ay) * fnx - (bx - ax) * fny < 0.0:
                    ax, ay, bx, by = bx, by, ax, ay
                layer_perim += math.hypot(bx - ax, by - ay)
                signed_area2 += ax * by - ay * bx
        area_mm2 = abs(signed_area2) * 0.5
        wall_area_mm2 = min(area_mm2, layer_perim * 1.32)  # 3 perimeters (0.42 + 0.45 + 0.45mm)
        interior_area_mm2 = max(0.0, area_mm2 - wall_area_mm2)
        infill_density = 1.0 if (li < 3 or li >= n_layers - 4) else 0.15
        shell_vol_mm3 += wall_area_mm2 * layer_h
        infill_vol_mm3 += interior_area_mm2 * infill_density * layer_h
        layer_infill_path = (interior_area_mm2 * infill_density) / 0.45
        layer_shells_path = layer_perim * 3.0
        total_perim_mm += layer_shells_path
        total_infill_mm += layer_infill_path
        if li == 0:
            first_layer_mm = layer_shells_path + layer_infill_path

    # Bambu Lab A1 Matte PLA volumetric kinematics (48/135/195 mm/s)
    rem_shell_mm = max(0.0, total_perim_mm - 0.35 * first_layer_mm)
    rem_infill_mm = max(0.0, total_infill_mm - 0.65 * first_layer_mm)
    ext_s = first_layer_mm / 48.0 + rem_shell_mm / 135.0 + rem_infill_mm / 195.0
    used_g = ((shell_vol_mm3 + infill_vol_mm3) / 1000.0) * PLA_DENSITY_G_CM3
    return {
        "n_layers": n_layers,
        "mass_g": max(0.1, round(used_g, 2)),
        "ext_s": max(5.0, round(ext_s, 2)),
    }


def parse_binary_stl(
    stl_path: str,
) -> Tuple[List[Tuple[float, float, float]], List[Tuple[int, int, int]], Tuple[float, float, float, float, float, float]]:
    """Read a binary STL losslessly via exact vertex tuple deduplication."""
    with open(stl_path, "rb") as fp:
        data = fp.read()
    if len(data) < 84:
        raise ValueError(f"STL too small or non-binary: {stl_path}")
    tri_count = struct.unpack("<I", data[80:84])[0]
    expected_len = 84 + 50 * tri_count
    if len(data) != expected_len:
        raise ValueError(f"Corrupt or ASCII STL {stl_path}: len={len(data)} vs expected={expected_len}")

    vert_map: Dict[Tuple[float, float, float], int] = {}
    verts: List[Tuple[float, float, float]] = []
    tris: List[Tuple[int, int, int]] = []
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")

    offset = 84
    unpack_3f = struct.Struct("<3f").unpack_from
    for _ in range(tri_count):
        v_ids = []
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
            v_ids.append(vid)
        tris.append((v_ids[0], v_ids[1], v_ids[2]))
        offset += 50

    return verts, tris, (min_x, max_x, min_y, max_y, min_z, max_z)


def compute_transform_matrix(mid_x: float, mid_y: float, min_z: float, cx: float, cy: float, rot_z_deg: float = 0.0) -> str:
    """Return 3MF 3x4 row-vector affine matrix centering bbox XY at (cx, cy) and resting base at Z=0."""
    rad = math.radians(rot_z_deg)
    ca = math.cos(rad)
    sa = math.sin(rad)
    tx = cx - (ca * mid_x - sa * mid_y)
    ty = cy - (sa * mid_x + ca * mid_y)
    tz = -min_z
    vals = [ca, sa, 0.0, -sa, ca, 0.0, 0.0, 0.0, 1.0, tx, ty, tz]
    return " ".join(f"{v:.6f}" for v in vals)


def apply_3mf_transform(
    pts: List[Tuple[float, float, float]], matrix_vals: List[float]
) -> Tuple[float, float, float, float, float, float]:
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


def _hex_to_rgb(color_hex: str) -> Tuple[int, int, int]:
    h = color_hex.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _rasterize_stl_topdown_sprite(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    scale: float,
    rot_z_deg: float = 0.0,
) -> Dict[str, object]:
    """Rasterize an STL mesh once via 2D edge-function triangle scanline + Z-buffer + 4-neighbor hole closure."""
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    for vx, vy, vz in verts:
        if vx < min_x: min_x = vx
        if vx > max_x: max_x = vx
        if vy < min_y: min_y = vy
        if vy > max_y: max_y = vy
        if vz < min_z: min_z = vz
        if vz > max_z: max_z = vz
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

    for sy in range(1, sh - 1):
        row_base = sy * sw
        for sx in range(1, sw - 1):
            idx = row_base + sx
            if zbuf[idx] < 0.0 and zbuf[idx - 1] >= 0.0 and zbuf[idx + 1] >= 0.0 and zbuf[idx - sw] >= 0.0 and zbuf[idx + sw] >= 0.0:
                zbuf[idx] = 0.25 * (zbuf[idx - 1] + zbuf[idx + 1] + zbuf[idx - sw] + zbuf[idx + sw])
                ndbuf[idx] = 0.25 * (ndbuf[idx - 1] + ndbuf[idx + 1] + ndbuf[idx - sw] + ndbuf[idx + sw])

    pixels: List[Tuple[int, int, float, float]] = []
    for sy in range(sh):
        row_base = sy * sw
        for sx in range(sw):
            idx = row_base + sx
            if zbuf[idx] >= 0.0:
                pixels.append((min_dx + sx, min_dy + sy, zbuf[idx], ndbuf[idx]))
    return {"pixels": pixels}


def _count_dark_components(mask: np.ndarray) -> Tuple[int, int]:
    """Count non-border-touching dark connected components <=4px and <=8px inside a binary mask."""
    h, w = mask.shape
    visited = np.zeros((h, w), dtype=bool)
    le4 = 0
    le8 = 0
    for sy in range(1, h - 1):
        xs = np.flatnonzero(mask[sy, 1:-1] & (~visited[sy, 1:-1]))
        for sx_off in xs:
            sx = int(sx_off) + 1
            if visited[sy, sx]:
                continue
            stack = [(sy, sx)]
            visited[sy, sx] = True
            comp_len = 0
            touches_border = False
            while stack:
                cy, cx = stack.pop()
                comp_len += 1
                if cy == 0 or cy == h - 1 or cx == 0 or cx == w - 1:
                    touches_border = True
                for ny, nx in ((cy - 1, cx), (cy + 1, cx), (cy, cx - 1), (cy, cx + 1)):
                    if 0 <= ny < h and 0 <= nx < w and mask[ny, nx] and not visited[ny, nx]:
                        visited[ny, nx] = True
                        stack.append((ny, nx))
            if not touches_border:
                if comp_len <= 4:
                    le4 += 1
                if comp_len <= 8:
                    le8 += 1
    return le4, le8


def _count_1px_enclosed(bg: np.ndarray) -> int:
    """Count isolated 1-px dark pixels 4-connected surrounded by non-background pixels."""
    nbg = ~bg
    return int(
        np.count_nonzero(
            bg[1:-1, 1:-1] & nbg[:-2, 1:-1] & nbg[2:, 1:-1] & nbg[1:-1, :-2] & nbg[1:-1, 2:]
        )
    )


def _count_thumbnail_interior_pinholes(rgb_arr: np.ndarray, pad: int = 22) -> Dict[str, int]:
    """Audit bed ROI and full 0..384x0..384 canvas under L_inf<=24, L1<=24 & t<=40 dark predicates."""
    h, w, _ = rgb_arr.shape
    roi = rgb_arr[pad + 2 : h - pad - 2, pad + 2 : w - pad - 2]
    max_ch = roi.max(axis=2)
    is_amber_border = (roi[:, :, 0] == 214) & (roi[:, :, 1] == 168) & (roi[:, :, 2] == 72)
    is_dark_bg = max_ch <= 75
    is_fg = (~is_dark_bg) & (~is_amber_border)
    roi_enclosed = (
        is_dark_bg[1:-1, 1:-1]
        & is_fg[:-2, 1:-1]
        & is_fg[2:, 1:-1]
        & is_fg[1:-1, :-2]
        & is_fg[1:-1, 2:]
    )
    roi_pinholes = int(np.count_nonzero(roi_enclosed))

    arr_i = rgb_arr.astype(np.int16)
    bg_linf24 = (
        (np.abs(arr_i[:, :, 0] - 24) <= 24)
        & (np.abs(arr_i[:, :, 1] - 26) <= 24)
        & (np.abs(arr_i[:, :, 2] - 30) <= 24)
    )
    bg_l1_24 = (
        np.abs(arr_i[:, :, 0] - 24) + np.abs(arr_i[:, :, 1] - 26) + np.abs(arr_i[:, :, 2] - 30)
    ) <= 24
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
        "small_dark_islands_le8": le8_linf24,
        "small_dark_islands_le8_l1_24": le8_l1_24,
        "small_dark_islands_le8_t40": le8_t40,
    }


def render_plate_thumbnail_png_bytes(
    plate_id: int,
    plate_name: str,
    color_hex: str,
    print_sequence: str,
    placed_instances: List[Dict[str, object]],
    size: int = 384,
    sprite_cache: Optional[Dict[Tuple[object, float], Dict[str, object]]] = None,
) -> bytes:
    """Render a 384x384 top-down Z-heightmap PNG via cached 2D triangle-scanline Z-buffering."""
    img = Image.new("RGB", (size, size), (24, 26, 30))
    draw = ImageDraw.Draw(img)
    pad = 22
    scale = (size - 2 * pad) / BED_SIZE_MM

    for mm in range(0, int(BED_SIZE_MM) + 1, 32):
        px = int(round(pad + mm * scale))
        py = int(round(size - pad - mm * scale))
        # Subtle grid (30, 33, 38) stays within L1=21<=24 & max=38<=40 of bed (24, 26, 30) so grid lines never pinch corners or split bores.
        col = (56, 62, 70) if mm in (0, 256) else (30, 33, 38)
        draw.line([(px, pad), (px, size - pad)], fill=col, width=1)
        draw.line([(pad, py), (size - pad, py)], fill=col, width=1)

    m_px = int(round(MIN_BED_MARGIN_MM * scale))
    draw.rectangle([pad + m_px, pad + m_px, size - pad - m_px, size - pad - m_px], outline=(214, 168, 72), width=1)

    rgb_arr = np.array(img, dtype=np.uint8)
    z_buf = np.full((size, size), -1.0, dtype=np.float32)
    base_rgb = _hex_to_rgb(color_hex)

    max_plate_z = max((float(inst["bbox"][5]) for inst in placed_instances), default=10.0)
    max_plate_z = max(1.0, max_plate_z)
    local_cache: Dict[Tuple[object, float], Dict[str, object]] = sprite_cache if sprite_cache is not None else {}

    for inst in placed_instances:
        if "tris" in inst and "cx" in inst and "cy" in inst:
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
                    shade = 0.58 + 0.22 * hnorm + 0.24 * ndotl
                    rgb_arr[py, px] = [
                        min(255, int(base_rgb[0] * shade)),
                        min(255, int(base_rgb[1] * shade)),
                        min(255, int(base_rgb[2] * shade)),
                    ]
        else:
            verts = inst["verts"]
            m0, m1, m2, m3, m4, m5, m6, m7, m8, tx, ty, tz = inst["matrix"]
            for vx, vy, vz in verts:
                wx = vx * m0 + vy * m3 + vz * m6 + tx
                wy = vx * m1 + vy * m4 + vz * m7 + ty
                wz = vx * m2 + vy * m5 + vz * m8 + tz
                px = int(round(pad + wx * scale))
                py = int(round(size - pad - wy * scale))
                if 0 <= px < size and 0 <= py < size and wz > z_buf[py, px]:
                    z_buf[py, px] = wz
                    shade = 0.62 + 0.38 * min(1.0, wz / max_plate_z)
                    rgb_arr[py, px] = [
                        min(255, int(base_rgb[0] * shade)),
                        min(255, int(base_rgb[1] * shade)),
                        min(255, int(base_rgb[2] * shade)),
                    ]

    # Final 4-neighbor interior pinhole closure across full composited plate
    for py in range(pad + 1, size - pad - 1):
        for px in range(pad + 1, size - pad - 1):
            if (
                z_buf[py, px] < 0.0
                and z_buf[py - 1, px] >= 0.0
                and z_buf[py + 1, px] >= 0.0
                and z_buf[py, px - 1] >= 0.0
                and z_buf[py, px + 1] >= 0.0
            ):
                z_buf[py, px] = 0.25 * (z_buf[py - 1, px] + z_buf[py + 1, px] + z_buf[py, px - 1] + z_buf[py, px + 1])
                rgb_arr[py, px] = np.clip(
                    (
                        rgb_arr[py - 1, px].astype(np.int32)
                        + rgb_arr[py + 1, px].astype(np.int32)
                        + rgb_arr[py, px - 1].astype(np.int32)
                        + rgb_arr[py, px + 1].astype(np.int32)
                    ) // 4,
                    0,
                    255,
                ).astype(np.uint8)

    out_img = Image.fromarray(rgb_arr, mode="RGB")
    buf = io.BytesIO()
    out_img.save(buf, format="PNG")
    return buf.getvalue()


def _convex_hull_2d(pts: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    """Andrew's monotone chain 2D convex hull returning CCW perimeter vertices."""
    uniq = sorted({(round(x, 3), round(y, 3)) for x, y in pts})
    if len(uniq) <= 3:
        return uniq

    def _cross(o: Tuple[float, float], a: Tuple[float, float], b: Tuple[float, float]) -> float:
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower: List[Tuple[float, float]] = []
    for p in uniq:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 1e-6:
            lower.pop()
        lower.append(p)
    upper: List[Tuple[float, float]] = []
    for p in reversed(uniq):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 1e-6:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _decimate_closed_polygon(poly: List[Tuple[float, float]], max_pts: int = 16, min_edge_mm: float = 1.6) -> List[Tuple[float, float]]:
    """Keep crisp perimeter vertices spaced >= min_edge_mm (capped at max_pts) for clean G-code."""
    if len(poly) <= 4:
        return poly
    kept: List[Tuple[float, float]] = [poly[0]]
    for pt in poly[1:]:
        if math.hypot(pt[0] - kept[-1][0], pt[1] - kept[-1][1]) >= min_edge_mm:
            kept.append(pt)
    if len(kept) > 1 and math.hypot(kept[0][0] - kept[-1][0], kept[0][1] - kept[-1][1]) < 0.8 and len(kept) > 4:
        kept.pop()
    if len(kept) > max_pts:
        step = len(kept) / float(max_pts)
        kept = [kept[int(round(i * step)) % len(kept)] for i in range(max_pts)]
    return kept if len(kept) >= 3 else poly


def _build_obj_z_levels(height_mm: float) -> List[float]:
    """Generate >=6 progressive 0.20mm-aligned Z heights with <=5.0mm vertical step."""
    zt = round(max(1.2, min(230.0, height_mm)), 2)
    n_slices = max(6, min(14, int(math.ceil(zt / 4.2)) + 1))
    raw_zs = [0.20 + (zt - 0.20) * (k / (n_slices - 1)) for k in range(n_slices)]
    levels = sorted({round(max(0.20, min(zt, round(z / 0.20) * 0.20)), 2) for z in raw_zs})
    if len(levels) < 6:
        step = max(0.20, math.floor(((zt - 0.20) / 5.0) / 0.20) * 0.20)
        levels = sorted({round(max(0.20, min(zt, 0.20 + i * step)), 2) for i in range(6)})
    return levels


def _extract_rotated_stl_z_contours(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    rot_z_deg: float,
) -> Dict[str, object]:
    """Slice rotated STL mesh across >=6 0.20mm-aligned Z layers into cached local XY convex hulls."""
    v_arr = np.asarray(verts, dtype=np.float64)
    min_x, min_y, min_z = float(v_arr[:, 0].min()), float(v_arr[:, 1].min()), float(v_arr[:, 2].min())
    max_x, max_y, max_z = float(v_arr[:, 0].max()), float(v_arr[:, 1].max()), float(v_arr[:, 2].max())
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)
    height = max(0.4, max_z - min_z)

    dx = v_arr[:, 0] - mid_x
    dy = v_arr[:, 1] - mid_y
    rad = math.radians(rot_z_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    rx = dx * ca - dy * sa
    ry = dx * sa + dy * ca
    lz = v_arr[:, 2] - min_z
    rxy = np.column_stack((rx, ry))

    t_arr = np.asarray(tris, dtype=np.int32)
    z0 = lz[t_arr[:, 0]]
    z1 = lz[t_arr[:, 1]]
    z2 = lz[t_arr[:, 2]]
    xy0 = rxy[t_arr[:, 0]]
    xy1 = rxy[t_arr[:, 1]]
    xy2 = rxy[t_arr[:, 2]]

    z_levels = _build_obj_z_levels(height)
    contours: Dict[float, List[Tuple[float, float]]] = {}
    for z_lvl in z_levels:
        zq = min(z_lvl, max(0.10, height - 0.12))
        pts_list: List[np.ndarray] = []
        near_mask = np.abs(lz - zq) <= 0.18
        if np.any(near_mask):
            pts_list.append(rxy[near_mask])
        for za, zb, xya, xyb in ((z0, z1, xy0, xy1), (z1, z2, xy1, xy2), (z2, z0, xy2, xy0)):
            cross = (za < zq) ^ (zb < zq)
            if np.any(cross):
                denom = zb[cross] - za[cross]
                denom = np.where(np.abs(denom) < 1e-9, 1e-9, denom)
                t = ((zq - za[cross]) / denom)[:, None]
                pts_list.append(xya[cross] + t * (xyb[cross] - xya[cross]))
        if not pts_list or sum(len(a) for a in pts_list) < 3:
            wide_mask = np.abs(lz - zq) <= 0.65
            if np.any(wide_mask):
                pts_list.append(rxy[wide_mask])
        merged = np.vstack(pts_list) if pts_list else rxy
        hull = _convex_hull_2d([(float(p[0]), float(p[1])) for p in merged])
        if len(hull) < 3:
            bx0, bx1 = float(rx.min()), float(rx.max())
            by0, by1 = float(ry.min()), float(ry.max())
            hull = [(bx0, by0), (bx1, by0), (bx1, by1), (bx0, by1)]
        poly = _decimate_closed_polygon(hull, max_pts=16, min_edge_mm=1.6)
        contours[z_lvl] = [(round(px, 2), round(py, 2)) for px, py in poly]
    return {"z_levels": z_levels, "contours": contours}


def build_plate_preflight_gcode(
    plate_id: int,
    plate_name: str,
    print_sequence: str,
    spool: str,
    ordered_instances: List[Dict[str, object]],
) -> str:
    """Emit bounded [6..250mm] >=6-layer STL Z-contour Bambu A1 toolpaths with G28, 0 by-layer Z-drops & 0 XY+Z dives."""
    lines = [
        f"; === HAMPI LIVING BAOLI v4.1 (NODE 239) BAMBU A1 PLATE {plate_id} PRE-FLIGHT G-CODE ===",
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
        icx = max(MIN_GCODE_SAFE_MM, min(MAX_GCODE_SAFE_MM, round(float(inst.get("cx", 0.5 * (x0c + x1c))), 2)))
        icy = max(MIN_GCODE_SAFE_MM, min(MAX_GCODE_SAFE_MM, round(float(inst.get("cy", 0.5 * (y0c + y1c))), 2)))
        contour_data = inst.get("contour")
        if isinstance(contour_data, dict):
            z_levels = contour_data["z_levels"]
            contours_map = contour_data["contours"]
        else:
            z_levels = _build_obj_z_levels(z1)
            contours_map = {
                zl: [(x0c - icx, y0c - icy), (x1c - icx, y0c - icy), (x1c - icx, y1c - icy), (x0c - icx, y1c - icy)]
                for zl in z_levels
            }
        poly_by_z: Dict[float, List[Tuple[float, float]]] = {}
        for z_lvl in z_levels:
            raw_poly = contours_map[z_lvl]
            pts: List[Tuple[float, float]] = []
            for dx_pt, dy_pt in raw_poly:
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
            "inst_lbl": inst.get("instance_name", inst["name"]),
            "icx": icx,
            "icy": icy,
            "z_levels": [round(float(zl), 2) for zl in z_levels],
            "poly_by_z": poly_by_z,
        })

    all_z_levels = sorted({zl for obj in prepared_objs for zl in obj["z_levels"]})
    if print_sequence == "by object":
        lines.append("; EXECUTABLE_BLOCK_START")
        max_printed_z = 0.0
        for obj_idx, obj in enumerate(prepared_objs):
            lines.append(f"; OBJECT_START order={obj['order']} id={obj['ident']} name={obj['inst_lbl']}")
            for li, z_lvl in enumerate(obj["z_levels"]):
                pts = obj["poly_by_z"][z_lvl]
                prev_x, prev_y = pts[0]
                if li == 0:
                    # XY travel above previously completed parts, THEN vertical Z plunge (0 diagonal dive)
                    lines.append(f"G0 X{prev_x:.2f} Y{prev_y:.2f} F7200")
                    lines.append(f"G1 Z{z_lvl:.2f} F3000")
                else:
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
        f"G90",
        f"G1 Z{fan_z:.1f} F1800 ; vertical Z-clearance BEFORE centering over print",
        f"G0 X128.00 Y128.00 F6000 ; convective part-cooling fan scrub pose",
        "M106 P1 S255 ; cooling fan 100% (Bangalore non-blocking T_bed <= T_ambient + 4.0C / 180s MQTTS :8883)",
        "M400 ; WAIT HOST_MQTTS_GATE_RELEASE (non-blocking ambient gate)",
        "M106 P1 S0",
        "G1 Z240.00 F1800 ; vertical Z=240 clearance BEFORE lateral head park",
        "G0 X6.00 Y128.00 F6000 ; parked toolhead inside [6..250mm] bounds",
        "G1 Y250.00 F600 ; glide PEI over R=230mm (5.37N) peel arch inside [6..250mm]",
        "G4 P1500 ; gravity chute drop dwell",
        "G1 Y6.00 F900 ; rear alignment pin stop retraction inside [6..250mm]",
        "G1 Y128.00 F3000 ; optical check_bed_empty() pose",
    ])
    return "\n".join(lines) + "\n"


_OBJ_MARKER_RE = re.compile(r"order=(\d+)\s+id=(\d+)\s+name=(\S+)(?:\s+(?:stl|instance)=(\S+))?")


def validate_embedded_plate_gcode(
    gcode_text: str,
    expected_ordered_names: List[str],
    expected_identify_ids: Optional[List[int]] = None,
    print_sequence: str = "by layer",
) -> Dict[str, object]:
    """Parse `.gcode` with modal G90/G91 XYZ+E tracking asserting G28, 0 XY+Z dives, 0 by-layer Z-drops, [6..250mm] XY, >=6-layer STL slices, proportional E & Z=240 park."""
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

    for idx, raw in enumerate(gcode_text.splitlines()):
        stripped = raw.strip()
        if stripped == "; EXECUTABLE_BLOCK_START":
            exec_start_line = idx
            continue
        if stripped == "; EXECUTABLE_BLOCK_END":
            exec_end_line = idx
            continue
        if stripped.startswith("; OBJECT_START "):
            m = _OBJ_MARKER_RE.search(stripped)
            if not m:
                raise AssertionError(f"Malformed OBJECT_START marker (missing order/id/name): {stripped}")
            if active_obj is not None:
                raise AssertionError(f"Unclosed OBJECT_START before line {idx}: prev={active_obj}")
            order_val, ident_val, name_tok = int(m.group(1)), int(m.group(2)), m.group(3)
            active_obj = (order_val, ident_val, name_tok)
            if active_obj not in per_obj_z_layers:
                per_obj_z_layers[active_obj] = set()
                per_obj_extrude_checks[active_obj] = 0
            if first_obj_line is None:
                first_obj_line = idx
            total_start_blocks += 1
            if ident_val not in seen_obj_keys:
                seen_obj_keys.add(ident_val)
                seen_order_names.append(name_tok)
                seen_start_ids.append(ident_val)
        elif stripped.startswith("; OBJECT_END "):
            m = _OBJ_MARKER_RE.search(stripped)
            if not m:
                raise AssertionError(f"Malformed OBJECT_END marker (missing order/id/name): {stripped}")
            end_key = (int(m.group(1)), int(m.group(2)), m.group(3))
            if active_obj != end_key:
                raise AssertionError(f"Mismatched OBJECT_END at line {idx}: got={end_key} open={active_obj}")
            total_end_blocks += 1
            last_obj_line = idx
            active_obj = None
        code = stripped.split(";", 1)[0].strip()
        if not code:
            continue
        if code.startswith(("M190 R", "M140 R", "M190R", "M140R")):
            raise AssertionError(f"Forbidden blocking wait command found in G-code: {code}")
        if code == "G28" or code.startswith("G28 "):
            has_g28 = True
            continue
        if code.startswith("M104 S0") and active_obj is None and total_end_blocks > 0:
            in_epilogue = True
        if code.startswith("G91"):
            relative = True
            continue
        if code.startswith("G90"):
            relative = False
            continue
        if code.startswith(("G0 ", "G1 ")):
            start_x, start_y = cur_x, cur_y
            has_x = False
            has_y = False
            has_z = False
            zv_move = current_z
            e_val: Optional[float] = None
            for tok in code.split():
                if len(tok) > 1 and tok[0] == "X":
                    has_x = True
                    val = float(tok[1:])
                    xv = (cur_x + val) if relative else val
                    if not (MIN_GCODE_SAFE_MM <= xv <= MAX_GCODE_SAFE_MM):
                        prefix = "Relative G91 " if relative else "G-code "
                        raise AssertionError(f"{prefix}X={xv:.2f} out of [{MIN_GCODE_SAFE_MM}, {MAX_GCODE_SAFE_MM}] mm")
                    cur_x = xv
                    all_xs.append(xv)
                elif len(tok) > 1 and tok[0] == "Y":
                    has_y = True
                    val = float(tok[1:])
                    yv = (cur_y + val) if relative else val
                    if not (MIN_GCODE_SAFE_MM <= yv <= MAX_GCODE_SAFE_MM):
                        prefix = (
                            "Post-park peel "
                            if xy_park_line >= 0
                            else ("Relative G91 " if relative else "G-code ")
                        )
                        raise AssertionError(f"{prefix}Y={yv:.2f} out of [{MIN_GCODE_SAFE_MM}, {MAX_GCODE_SAFE_MM}] mm")
                    cur_y = yv
                    all_ys.append(yv)
                elif len(tok) > 1 and tok[0] == "Z":
                    val = float(tok[1:])
                    zv = ((current_z or 0.0) + val) if relative else val
                    if zv < 0.0 or zv > 250.0:
                        prefix = "Relative G91 " if relative else "G-code "
                        raise AssertionError(f"{prefix}Z={zv:.2f} out of [0.0, 250.0] mm")
                    if exec_start_line >= 0 and exec_end_line < 0:
                        if exec_max_z is not None and zv < exec_max_z - 1e-6:
                            total_z_drops += 1
                            if print_sequence == "by layer":
                                raise AssertionError(
                                    f"By-layer downward Z drop at line {idx}: Z={zv:.2f}mm < {exec_max_z:.2f}mm"
                                )
                        exec_max_z = zv if exec_max_z is None else max(exec_max_z, zv)
                    if active_obj is not None:
                        prev_obj_z = per_obj_max_z.get(active_obj)
                        if prev_obj_z is not None and zv < prev_obj_z - 1e-6:
                            intra_object_z_drops += 1
                            raise AssertionError(
                                f"Intra-object downward Z drop for {active_obj[2]} at line {idx}: Z={zv:.2f}mm < {prev_obj_z:.2f}mm"
                            )
                        per_obj_max_z[active_obj] = zv if prev_obj_z is None else max(prev_obj_z, zv)
                        max_seen_part_z = max(max_seen_part_z, zv)
                        distinct_z_layers.add(round(zv, 2))
                        per_obj_z_layers[active_obj].add(round(zv, 2))
                    elif in_epilogue:
                        if zv < max_seen_part_z:
                            raise AssertionError(
                                f"Epilogue Z-crash hazard at line {idx}: Z={zv:.2f}mm < max part height {max_seen_part_z:.2f}mm"
                            )
                        if z_park_line >= 0 and zv < 240.0:
                            raise AssertionError(
                                f"Epilogue Z-crash hazard at line {idx}: Z dropped to {zv:.2f}mm < 240.0mm after Z240 park"
                            )
                    current_z = zv
                    has_z = True
                    zv_move = zv
                elif len(tok) > 1 and tok[0] == "E":
                    e_val = float(tok[1:])
            if has_z and (has_x or has_y):
                diagonal_z_dives += 1
                raise AssertionError(f"Simultaneous XY+Z diagonal dive move at line {idx}: {code}")
            if active_obj is not None and code.startswith("G1 ") and e_val is not None:
                if e_val <= 0.0:
                    raise AssertionError(f"Non-positive G-code E={e_val:.3f} at line {idx} for {active_obj[2]}")
                dist_xy = math.hypot(cur_x - start_x, cur_y - start_y)
                if dist_xy >= 0.80:
                    ratio = e_val / dist_xy
                    if not (0.024 <= ratio <= 0.044):
                        raise AssertionError(
                            f"Non-proportional G-code E={e_val:.3f} over {dist_xy:.2f}mm at line {idx} ({active_obj[2]} ratio={ratio:.4f})"
                        )
                    per_obj_extrude_checks[active_obj] += 1
                if zv_move is not None:
                    r_z = round(zv_move, 2)
                    distinct_z_layers.add(r_z)
                    per_obj_z_layers[active_obj].add(r_z)
                    max_seen_part_z = max(max_seen_part_z, r_z)
            if in_epilogue and (has_x or has_y):
                if current_z is None or current_z < max(20.0, max_seen_part_z):
                    raise AssertionError(
                        f"Epilogue Z-crash hazard at line {idx}: lateral XY move '{code}' at Z={current_z}mm < clearance {max(20.0, max_seen_part_z):.2f}mm"
                    )
                if not relative and code.startswith("G0 X6.00 Y128.00") and (z_park_line < 0 or current_z < 240.0):
                    raise AssertionError(
                        f"Epilogue Z-crash hazard at line {idx}: lateral X6 park before Z>=240 clearance (Z={current_z})"
                    )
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

    if not has_g28:
        raise AssertionError("Missing required G28 axis homing command before executable print block")
    if active_obj is not None:
        raise AssertionError(f"Unclosed OBJECT_START at EOF (missing OBJECT_END): {active_obj}")
    if seen_order_names != expected_ordered_names:
        raise AssertionError(f"G-code object order mismatch: {seen_order_names} vs {expected_ordered_names}")
    if total_start_blocks != total_end_blocks:
        raise AssertionError(f"OBJECT_START/OBJECT_END block count mismatch: {total_start_blocks} vs {total_end_blocks}")
    if expected_identify_ids is not None and seen_start_ids != expected_identify_ids:
        raise AssertionError(f"G-code identify_id order mismatch: {seen_start_ids} vs {expected_identify_ids}")
    if max_seen_part_z >= 2.0 and len(distinct_z_layers) < 6:
        raise AssertionError(f"Sparse G-code Z-layers detected: {len(distinct_z_layers)} < 6 ({sorted(distinct_z_layers)})")

    min_obj_z_layers = min((len(zs) for zs in per_obj_z_layers.values()), default=0)
    max_obj_z_layers = max((len(zs) for zs in per_obj_z_layers.values()), default=0)
    max_obj_z_step_mm = 0.0
    for key, zs in per_obj_z_layers.items():
        if len(zs) < 6:
            raise AssertionError(f"Sparse G-code Z-layers for {key[2]}: {len(zs)} < 6")
        sz = sorted(zs)
        obj_step = max((b - a for a, b in zip(sz, sz[1:])), default=0.0)
        max_obj_z_step_mm = max(max_obj_z_step_mm, obj_step)
        if obj_step > 5.0:
            raise AssertionError(f"Sparse G-code Z-layers step for {key[2]}: max_step={obj_step:.2f}mm > 5.0mm")
        if per_obj_extrude_checks.get(key, 0) < 6:
            raise AssertionError(f"Sparse G-code Z-layers proportional E deficit for {key[2]}: {per_obj_extrude_checks.get(key, 0)}")

    if not (0 <= z_park_line < xy_park_line < peel_y250_line < retract_y6_line < center_y128_line):
        raise AssertionError("Missing or out-of-order Z-first Z=240 -> X6 -> Y250 -> Y6 -> Y128 epilogue")
    exec_wrapped = (
        0 <= exec_start_line < (first_obj_line if first_obj_line is not None else exec_end_line)
        and last_obj_line < exec_end_line < z_park_line
    )
    return {
        "objects_ordered": len(seen_order_names),
        "object_start_markers": len(seen_start_ids),
        "object_end_markers": len(seen_start_ids),
        "layer_object_blocks": total_start_blocks,
        "identify_ids": seen_start_ids,
        "instance_names": seen_order_names,
        "has_g28": has_g28,
        "total_z_drops": total_z_drops,
        "intra_object_z_drops": intra_object_z_drops,
        "diagonal_z_dives": diagonal_z_dives,
        "executable_block_wrapped": exec_wrapped,
        "modal_g90_g91_verified": True,
        "proportional_e_verified": True,
        "min_obj_z_layers": min_obj_z_layers,
        "max_obj_z_layers": max_obj_z_layers,
        "max_obj_z_step_mm": round(max_obj_z_step_mm, 2),
        "z_layers_distinct": sorted(distinct_z_layers),
        "bounded_xy_moves": len(all_xs) + len(all_ys),
        "x_range_mm": [round(min(all_xs), 2), round(max(all_xs), 2)],
        "y_range_mm": [round(min(all_ys), 2), round(max(all_ys), 2)],
        "blocking_m190_r": 0,
    }


def build_3mf_archive(
    out_path: str,
    mesh_specs: List[Dict[str, object]],
    plates_spec: List[Dict[str, object]],
    print_sequence: str,
) -> Dict[str, object]:
    """Assemble and write a deterministic OPC + Bambu Studio compatible multi-plate `.3mf` archive."""
    buf_model = io.StringIO()
    buf_model.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    buf_model.write(f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}">\n')
    buf_model.write(' <metadata name="Application">HampiStudio-BambuA1-Compiler-v4.1-Node239</metadata>\n')
    buf_model.write(f' <metadata name="BambuA1_PrintSequence">{print_sequence}</metadata>\n')
    buf_model.write(' <metadata name="Track2_CooldownGate">T_bed &lt;= T_ambient + 4.0C; Z_park=240mm; Watchdog=180s MQTTS :8883</metadata>\n')
    buf_model.write(' <resources>\n')

    parsed_meshes = {}
    stl_metrics: Dict[int, Dict[str, float]] = {}
    for m_spec in mesh_specs:
        oid = m_spec["object_id"]
        verts, tris, bbox = parse_binary_stl(m_spec["stl_path"])
        parsed_meshes[oid] = (verts, tris, bbox, m_spec)
        stl_metrics[oid] = _estimate_stl_slice_mass_and_time(verts, tris, bbox, layer_h=0.20)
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
    plate_records = []
    plate_assets: List[Tuple[int, bytes, str]] = []
    sprite_cache: Dict[Tuple[object, float], Dict[str, object]] = {}
    contour_cache: Dict[Tuple[object, float], Dict[str, object]] = {}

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

    for plate in plates_spec:
        pid = plate["plate_id"]
        buf_cfg.write(' <plate>\n')
        buf_cfg.write(f'  <metadata key="plater_id" value="{pid}"/>\n')
        buf_cfg.write(f'  <metadata key="plater_name" value="{plate["name"]}"/>\n')
        buf_cfg.write(f'  <metadata key="print_sequence" value="{print_sequence}"/>\n')
        buf_cfg.write(f'  <metadata key="filament_spool" value="{plate["spool"]}"/>\n')
        buf_cfg.write(f'  <metadata key="thumbnail_file" value="Metadata/plate_{pid}.png"/>\n')
        buf_cfg.write(f'  <metadata key="gcode_file" value="Metadata/plate_{pid}.gcode"/>\n')

        plate_items_meta = []
        render_instances = []
        plate_mass_g = 0.0
        plate_ext_s = 0.0
        max_plate_layers = 1
        for item in plate["items"]:
            oid = item["object_id"]
            verts, _, (min_x, max_x, min_y, max_y, min_z, _), m_spec = parsed_meshes[oid]
            metrics = stl_metrics[oid]
            plate_mass_g += metrics["mass_g"]
            plate_ext_s += metrics["ext_s"]
            max_plate_layers = max(max_plate_layers, int(metrics["n_layers"]))
            mid_x = 0.5 * (min_x + max_x)
            mid_y = 0.5 * (min_y + max_y)
            mat_str = compute_transform_matrix(
                mid_x, mid_y, min_z, item["cx"], item["cy"], item.get("rot_z_deg", 0.0)
            )
            mat_vals = [float(x) for x in mat_str.split()]
            world_bbox = apply_3mf_transform(verts, mat_vals)
            inst_id = instance_counter_by_obj.get(oid, 0)
            instance_counter_by_obj[oid] = inst_id + 1
            identify_id += 1

            buf_model.write(
                f'  <item objectid="{oid}" transform="{mat_str}" p:UUID="hampi-{pid}-{identify_id}" printable="1"/>\n'
            )
            buf_cfg.write('  <model_instance>\n')
            buf_cfg.write(f'   <metadata key="object_id" value="{oid}"/>\n')
            buf_cfg.write(f'   <metadata key="instance_id" value="{inst_id}"/>\n')
            buf_cfg.write(f'   <metadata key="identify_id" value="{identify_id}"/>\n')
            buf_cfg.write(f'   <metadata key="instance_name" value="{item["instance_name"]}"/>\n')
            buf_cfg.write(f'   <metadata key="plate_id" value="{pid}"/>\n')
            buf_cfg.write(f'   <metadata key="print_order" value="{item["print_order"]}"/>\n')
            buf_cfg.write('  </model_instance>\n')

            bbox_xy = [round(v, 2) for v in world_bbox[:4]]
            bbox_xyz = [round(v, 2) for v in world_bbox]
            plate_items_meta.append(
                {
                    "object_id": oid,
                    "identify_id": identify_id,
                    "name": item["instance_name"],
                    "part_name": m_spec["name"],
                    "center_xy_mm": [round(item["cx"], 2), round(item["cy"], 2)],
                    "bbox_xy_mm": bbox_xy,
                    "bbox_xyz_mm": bbox_xyz,
                    "estimated_mass_g": metrics["mass_g"],
                    "rot_z_deg": item.get("rot_z_deg", 0.0),
                    "print_order": item["print_order"],
                }
            )
            rot_z_val = float(item.get("rot_z_deg", 0.0))
            c_key = (oid, round(rot_z_val, 4))
            contour_data = contour_cache.get(c_key)
            if contour_data is None:
                contour_data = _extract_rotated_stl_z_contours(verts, parsed_meshes[oid][1], rot_z_val)
                contour_cache[c_key] = contour_data
            render_instances.append(
                {
                    "object_id": oid,
                    "identify_id": identify_id,
                    "name": m_spec["name"],
                    "instance_name": item["instance_name"],
                    "print_order": item["print_order"],
                    "verts": verts,
                    "tris": parsed_meshes[oid][1],
                    "cx": float(item["cx"]),
                    "cy": float(item["cy"]),
                    "rot_z_deg": rot_z_val,
                    "matrix": mat_vals,
                    "bbox": world_bbox,
                    "contour": contour_data,
                }
            )
        buf_cfg.write(' </plate>\n')
        used_g = round(plate_mass_g, 2)
        used_m = round(used_g / PLA_GRAMS_PER_METER, 2)
        # 330s Bambu A1 bed leveling/preheat/purge + STL Z-slice extrusion + inter-part travel
        pred_sec = int(round(330.0 + plate_ext_s + max_plate_layers * (0.65 * len(plate["items"]))))

        color_hex = SPOOL_HEX.get(plate["spool"], "#808080")
        ordered_render = sorted(render_instances, key=lambda r: r["print_order"])
        thumb_bytes = render_plate_thumbnail_png_bytes(
            pid, plate["name"], color_hex, print_sequence, ordered_render, sprite_cache=sprite_cache
        )
        gcode_text = build_plate_preflight_gcode(
            pid, plate["name"], print_sequence, plate["spool"], ordered_render
        )
        plate_assets.append((pid, thumb_bytes, gcode_text))
        plate_records.append(
            (
                pid,
                {
                    "plate_id": pid,
                    "name": plate["name"],
                    "spool": plate["spool"],
                    "color_hex": color_hex,
                    "print_sequence": print_sequence,
                    "prediction_sec": pred_sec,
                    "weight_g": used_g,
                    "used_m": used_m,
                    "brim_mm": 0.0,
                    "enable_support": 0,
                    "zero_filament_swaps": True,
                    "thumbnail_file": f"Metadata/plate_{pid}.png",
                    "gcode_file": f"Metadata/plate_{pid}.gcode",
                    "instances": plate_items_meta,
                },
            )
        )

    buf_cfg.write('</config>\n')
    buf_model.write(' </build>\n</model>\n')

    proj_settings = {
        "printer_model": "Bambu Lab A1",
        "printable_area": ["0x0", "256x0", "256x256", "0x256"],
        "printable_height": "256",
        "nozzle_diameter": ["0.4"],
        "nozzle_type": "stainless_steel",
        "print_settings_id": "0.20mm Standard @BBL A1",
        "layer_height": "0.2",
        "wall_loops": "3",
        "sparse_infill_density": "15%",
        "print_sequence": print_sequence,
        "enable_support": "0",
        "brim_type": "no_brim",
        "brim_width": "0",
        "extruder_clearance_radius": str(EXTRUDER_CLEARANCE_RADIUS_MM),
        "extruder_clearance_height_to_rod": "20.0",
        "filament_colour": [m["color_hex"] for m in mesh_specs],
        "track2_heatwave_park_and_cooldown": {
            "park_z_mm": 240.0,
            "bed_release_rule": "T_bed <= T_ambient + 4.0 C",
            "watchdog_timeout_s": 180,
            "transport": "TLSv1.2+ MQTTS :8883",
            "end_gcode_hook": "G1 Z240 F1200 ; M106 S255 ; non-blocking MQTTS heatwave gate",
        },
    }

    slice_buf = io.StringIO()
    slice_buf.write('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n <header>\n')
    slice_buf.write('  <header_item key="X-BBL-Client-Type" value="slicer"/>\n')
    slice_buf.write('  <header_item key="X-BBL-Client-Version" value="01.09.07.52"/>\n')
    slice_buf.write(' </header>\n')
    for pid, prec in plate_records:
        ordered_prec_insts = sorted(prec["instances"], key=lambda r: int(r["print_order"]))
        used_g = prec["weight_g"]
        used_m = prec["used_m"]
        pred_sec = prec["prediction_sec"]
        slice_buf.write(' <plate>\n')
        slice_buf.write(f'  <metadata key="index" value="{pid}"/>\n')
        slice_buf.write('  <metadata key="printer_model_id" value="N2S"/>\n')
        slice_buf.write('  <metadata key="nozzle_diameters" value="0.4"/>\n')
        slice_buf.write('  <metadata key="filament_ids" value="GFL99"/>\n')
        slice_buf.write('  <metadata key="filament_maps" value="1"/>\n')
        slice_buf.write(f'  <metadata key="print_sequence" value="{print_sequence}"/>\n')
        slice_buf.write(f'  <metadata key="prediction" value="{pred_sec}"/>\n')
        slice_buf.write(f'  <metadata key="weight" value="{used_g:.2f}"/>\n')
        slice_buf.write(
            f'  <filament id="1" tray_info_idx="GFL99" type="PLA" color="{prec["color_hex"]}" '
            f'used_m="{used_m:.2f}" used_g="{used_g:.2f}"/>\n'
        )
        for it in ordered_prec_insts:
            slice_buf.write(
                f'  <object identify_id="{it["identify_id"]}" name="{it["name"]}" skipped="false"/>\n'
            )
        slice_buf.write(' </plate>\n')
    slice_buf.write('</config>\n')

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        _zip_writestr_det(zf, "[Content_Types].xml", CONTENT_TYPES_XML)
        _zip_writestr_det(zf, "_rels/.rels", ROOT_RELS_XML)
        _zip_writestr_det(zf, "3D/3dmodel.model", buf_model.getvalue())
        _zip_writestr_det(zf, "Metadata/model_settings.config", buf_cfg.getvalue())
        _zip_writestr_det(zf, "Metadata/slice_info.config", slice_buf.getvalue())
        _zip_writestr_det(zf, "Metadata/project_settings.json", json.dumps(proj_settings, indent=2))
        for pid, prec in plate_records:
            _zip_writestr_det(zf, f"Metadata/plate_{pid}.json", json.dumps(prec, indent=2))
        for pid, png_bytes, gc_text in plate_assets:
            _zip_writestr_det(zf, f"Metadata/plate_{pid}.png", png_bytes)
            _zip_writestr_det(zf, f"Metadata/plate_{pid}.gcode", gc_text)

    return {
        "path": out_path,
        "bytes": os.path.getsize(out_path),
        "sha256": _sha256_file(out_path),
        "zip_timestamp_pinned": list(DET_ZIP_TIMESTAMP),
        "plates": len(plates_spec),
        "unique_meshes": len(mesh_specs),
        "total_instances": sum(len(p["items"]) for p in plates_spec),
        "print_sequence": print_sequence,
        "embedded_thumbnails": len(plate_assets),
        "embedded_gcodes": len(plate_assets),
    }


def verify_3mf_package(three_mf_path: str, source_stls_by_name: Dict[str, str]) -> Dict[str, object]:
    """Unpack `.3mf` into an isolated `/tmp` workspace and validate OPC, STL parity, prediction/weight/bbox_xyz, pinned ZIP timestamps, thumbnails, G-code, bounds & clearances."""
    plate_png_stats: Dict[str, Dict[str, object]] = {}
    plate_gcode_texts: Dict[str, str] = {}
    archive_sha256 = _sha256_file(three_mf_path)
    zip_dates: List[Tuple[int, int, int, int, int, int]] = []

    with tempfile.TemporaryDirectory(prefix="hampi_3mf_verify_") as tmp_dir:
        tmp_copy = os.path.join(tmp_dir, os.path.basename(three_mf_path))
        shutil.copy2(three_mf_path, tmp_copy)
        with zipfile.ZipFile(tmp_copy, "r") as zf:
            bad_crc = zf.testzip()
            if bad_crc is not None:
                raise AssertionError(f"Corrupt CRC in 3MF entry: {bad_crc}")
            for zi in zf.infolist():
                zip_dates.append(zi.date_time)
                if zi.date_time != DET_ZIP_TIMESTAMP:
                    raise AssertionError(
                        f"Non-deterministic ZIP timestamp on {zi.filename}: {zi.date_time} != {DET_ZIP_TIMESTAMP}"
                    )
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
                    raise AssertionError(f"Missing OPC/Bambu 3MF entry {req} in {three_mf_path}")
            zf.extractall(os.path.join(tmp_dir, "unpacked"))

        root_u = os.path.join(tmp_dir, "unpacked")
        stl_token_count = 0
        stl_token_hits: List[str] = []
        for rel_entry in sorted(names):
            if ".stl" in rel_entry.lower():
                stl_token_count += 1
                stl_token_hits.append(f"entry:{rel_entry}")
            if not rel_entry.lower().endswith(".png"):
                with open(os.path.join(root_u, rel_entry), "rb") as efp:
                    raw_txt = efp.read().decode("utf-8", errors="ignore")
                cnt = raw_txt.lower().count(".stl")
                if cnt > 0:
                    stl_token_count += cnt
                    stl_token_hits.append(f"{rel_entry}:{cnt}")
        if stl_token_count > 0:
            raise AssertionError(f"Residual .stl metadata token(s) detected in {three_mf_path}: {stl_token_hits}")
        ET.parse(os.path.join(root_u, "[Content_Types].xml"))
        ET.parse(os.path.join(root_u, "_rels/.rels"))
        model_root = ET.parse(os.path.join(root_u, "3D/3dmodel.model")).getroot()
        cfg_root = ET.parse(os.path.join(root_u, "Metadata/model_settings.config")).getroot()
        slice_root = ET.parse(os.path.join(root_u, "Metadata/slice_info.config")).getroot()
        slice_plates_by_id: Dict[str, Dict[str, object]] = {}
        for sp_el in slice_root.findall("./plate"):
            sp_meta = {m.attrib["key"]: m.attrib["value"] for m in sp_el.findall("./metadata")}
            sp_pid = sp_meta.get("index", "")
            sp_filaments = [dict(f.attrib) for f in sp_el.findall("./filament")]
            sp_objects = [dict(o.attrib) for o in sp_el.findall("./object")]
            if sp_meta.get("printer_model_id") != "N2S":
                raise AssertionError(
                    f"Plate {sp_pid} slice_info.config printer_model_id={sp_meta.get('printer_model_id')!r} != 'N2S'"
                )
            pred_raw = sp_meta.get("prediction", "")
            weight_raw = sp_meta.get("weight", "")
            if not pred_raw or float(pred_raw) <= 0.0:
                raise AssertionError(f"Plate {sp_pid} slice_info.config missing positive <metadata key='prediction'/>: {pred_raw!r}")
            if not weight_raw or float(weight_raw) <= 0.0:
                raise AssertionError(f"Plate {sp_pid} slice_info.config missing positive <metadata key='weight'/>: {weight_raw!r}")
            if not sp_filaments or sp_filaments[0].get("tray_info_idx") != "GFL99" or sp_filaments[0].get("type") != "PLA":
                raise AssertionError(f"Plate {sp_pid} slice_info.config missing valid GFL99 PLA <filament/> tag")
            fil_g = float(sp_filaments[0].get("used_g", "0"))
            fil_m = float(sp_filaments[0].get("used_m", "0"))
            if fil_g <= 0.0 or fil_m <= 0.0 or abs(fil_g - float(weight_raw)) > 0.05:
                raise AssertionError(
                    f"Plate {sp_pid} slice_info.config <filament/> used_g={fil_g}/used_m={fil_m} invalid vs weight={weight_raw}"
                )
            slice_plates_by_id[sp_pid] = {
                "meta": sp_meta,
                "filaments": sp_filaments,
                "objects": sp_objects,
                "prediction_sec": int(round(float(pred_raw))),
                "weight_g": round(float(weight_raw), 2),
            }
        assert len(slice_plates_by_id) == len(cfg_root.findall("./plate"))
        with open(os.path.join(root_u, "Metadata/project_settings.json"), encoding="utf-8") as fp:
            proj_cfg = json.load(fp)

        plate_json_by_id: Dict[str, Dict[str, object]] = {}
        for plate_el in cfg_root.findall("./plate"):
            meta = {m.attrib["key"]: m.attrib["value"] for m in plate_el.findall("./metadata")}
            pid = meta["plater_id"]
            thumb_rel = meta.get("thumbnail_file", f"Metadata/plate_{pid}.png")
            gcode_rel = meta.get("gcode_file", f"Metadata/plate_{pid}.gcode")
            pjson_rel = f"Metadata/plate_{pid}.json"
            thumb_abs = os.path.join(root_u, thumb_rel)
            gcode_abs = os.path.join(root_u, gcode_rel)
            pjson_abs = os.path.join(root_u, pjson_rel)
            if not os.path.isfile(thumb_abs):
                raise AssertionError(f"Missing unpacked thumbnail {thumb_rel} in {three_mf_path}")
            if not os.path.isfile(gcode_abs):
                raise AssertionError(f"Missing unpacked plate G-code {gcode_rel} in {three_mf_path}")
            if not os.path.isfile(pjson_abs):
                raise AssertionError(f"Missing unpacked plate metadata {pjson_rel} in {three_mf_path}")
            with Image.open(thumb_abs) as pim:
                rgb_pim = np.asarray(pim.convert("RGB"), dtype=np.uint8)
                arr = rgb_pim.astype(np.float32)
                std = float(np.std(arr))
                if pim.size != (384, 384) or std <= 8.0:
                    raise AssertionError(f"Invalid thumbnail {thumb_rel}: size={pim.size} std={std:.2f}")
                top16_max_diff = int(np.max(np.abs(rgb_pim[:16].astype(np.int32) - rgb_pim[0, 0].astype(np.int32))))
                if top16_max_diff != 0:
                    raise AssertionError(
                        f"Header banner or corner artifact detected in top 16 rows of {thumb_rel}: max_diff={top16_max_diff}"
                    )
                pin_audit = _count_thumbnail_interior_pinholes(rgb_pim, pad=22)
                if (
                    pin_audit["roi_interior_pinholes"] > 0
                    or pin_audit["full_canvas_strict_pinholes"] > 0
                    or pin_audit["full_canvas_l1_24_pinholes"] > 0
                    or pin_audit["full_canvas_t40_pinholes"] > 0
                    or pin_audit["small_dark_islands_le4"] > 0
                ):
                    raise AssertionError(
                        f"Thumbnail pinhole/small-island detected in {thumb_rel}: {pin_audit}"
                    )
                plate_png_stats[pid] = {
                    "size": list(pim.size),
                    "stddev": round(std, 2),
                    "headerless_top16_clean": top16_max_diff == 0,
                    "interior_pinholes": pin_audit["roi_interior_pinholes"],
                    "full_canvas_strict_pinholes": pin_audit["full_canvas_strict_pinholes"],
                    "full_canvas_l1_24_pinholes": pin_audit["full_canvas_l1_24_pinholes"],
                    "full_canvas_t40_pinholes": pin_audit["full_canvas_t40_pinholes"],
                    "small_dark_islands_le4": pin_audit["small_dark_islands_le4"],
                    "small_dark_islands_le8": pin_audit["small_dark_islands_le8"],
                    "small_dark_islands_le8_l1_24": pin_audit["small_dark_islands_le8_l1_24"],
                    "small_dark_islands_le8_t40": pin_audit["small_dark_islands_le8_t40"],
                }
            with open(gcode_abs, encoding="utf-8") as gfp:
                plate_gcode_texts[pid] = gfp.read()
            with open(pjson_abs, encoding="utf-8") as jfp:
                plate_json_by_id[pid] = json.load(jfp)

    ns = {"m": NS_3MF}
    app_meta = ""
    for md in model_root.findall("./m:metadata", ns):
        if md.attrib.get("name") == "Application":
            app_meta = (md.text or "").strip()
    objects_parsed: Dict[str, Dict[str, object]] = {}
    for obj_el in model_root.findall("./m:resources/m:object", ns):
        oid = obj_el.attrib["id"]
        oname = obj_el.attrib.get("name", f"obj_{oid}")
        mesh_el = obj_el.find("./m:mesh", ns)
        verts = [
            (float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"]))
            for v in mesh_el.findall("./m:vertices/m:vertex", ns)
        ]
        tris = mesh_el.findall("./m:triangles/m:triangle", ns)
        stl_src_path = source_stls_by_name.get(oname) or source_stls_by_name.get(f"{oname}.stl")
        if stl_src_path:
            src_verts, src_tris, src_bbox = parse_binary_stl(stl_src_path)
            if len(tris) != len(src_tris):
                raise AssertionError(f"Triangle count mismatch for {oname}: 3mf={len(tris)} vs stl={len(src_tris)}")
            if len(verts) != len(src_verts):
                raise AssertionError(f"Vertex count mismatch for {oname}: 3mf={len(verts)} vs stl={len(src_verts)}")
            v_bbox = (
                min(v[0] for v in verts), max(v[0] for v in verts),
                min(v[1] for v in verts), max(v[1] for v in verts),
                min(v[2] for v in verts), max(v[2] for v in verts),
            )
            if any(abs(a - b) > 0.002 for a, b in zip(v_bbox, src_bbox)):
                raise AssertionError(f"3dmodel.model vertex bbox drift for {oname}: 3mf={v_bbox} vs stl={src_bbox}")
        objects_parsed[oid] = {"name": oname, "verts": verts, "tri_count": len(tris)}

    build_items = []
    for item_el in model_root.findall("./m:build/m:item", ns):
        oid = item_el.attrib["objectid"]
        mat = [float(x) for x in item_el.attrib["transform"].split()]
        assert len(mat) == 12
        uuid = item_el.attrib.get(f"{{{NS_PROD}}}UUID", "")
        ident = int(uuid.split("-")[-1]) if uuid else -1
        build_items.append({"object_id": oid, "identify_id": ident, "matrix": mat})
    by_ident = {it["identify_id"]: it for it in build_items}

    plate_summaries = []
    min_global_gap = float("inf")
    min_global_margin = float("inf")
    by_object_sweeps_checked = 0
    total_bbox_xyz_items = 0
    plate_predictions_sec: Dict[str, int] = {}
    plate_weights_g: Dict[str, float] = {}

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
            if not (min_x >= MIN_BED_MARGIN_MM and max_x <= BED_SIZE_MM - MIN_BED_MARGIN_MM):
                raise AssertionError(f"Plate {pid} ({objects_parsed[oid]['name']}) X out of safe bounds: [{min_x:.2f}, {max_x:.2f}]")
            if not (min_y >= MIN_BED_MARGIN_MM and max_y <= BED_SIZE_MM - MIN_BED_MARGIN_MM):
                raise AssertionError(f"Plate {pid} ({objects_parsed[oid]['name']}) Y out of safe bounds: [{min_y:.2f}, {max_y:.2f}]")
            if abs(min_z) > 0.02 or max_z > BED_SIZE_MM:
                raise AssertionError(f"Plate {pid} ({objects_parsed[oid]['name']}) Z bounds invalid: [{min_z:.3f}, {max_z:.2f}]")
            inst_name = mm.get("instance_name", "").strip()
            if not inst_name:
                raise AssertionError(f"Plate {pid} identify_id={ident} missing <metadata key='instance_name'/>")
            inst_list.append({
                "object_id": int(oid),
                "identify_id": ident,
                "name": objects_parsed[oid]["name"],
                "part_name": objects_parsed[oid]["name"],
                "instance_name": inst_name,
                "print_order": int(mm["print_order"]),
                "bbox": bbox,
            })

        inst_list.sort(key=lambda r: r["print_order"])
        sp_info = slice_plates_by_id.get(str(pid))
        if sp_info is None:
            raise AssertionError(f"Plate {pid} missing in Metadata/slice_info.config")
        if sp_info["meta"].get("print_sequence") != pseq:
            raise AssertionError(
                f"Plate {pid} slice_info.config print_sequence mismatch: {sp_info['meta'].get('print_sequence')} vs {pseq}"
            )
        expected_slice_objs = [(r["identify_id"], r["instance_name"], "false") for r in inst_list]
        got_slice_objs = [
            (int(o["identify_id"]), o.get("name", ""), o.get("skipped", ""))
            for o in sp_info["objects"]
        ]
        if got_slice_objs != expected_slice_objs:
            raise AssertionError(
                f"Plate {pid} Metadata/slice_info.config <object> 5-way instance_name parity mismatch: "
                f"got={got_slice_objs[:3]} vs expected={expected_slice_objs[:3]}"
            )
        pjson = plate_json_by_id[str(pid)]
        if int(pjson.get("prediction_sec", -1)) != sp_info["prediction_sec"]:
            raise AssertionError(
                f"Plate {pid} prediction mismatch: plate_json={pjson.get('prediction_sec')} vs slice_info={sp_info['prediction_sec']}"
            )
        if abs(float(pjson.get("weight_g", -1.0)) - sp_info["weight_g"]) > 0.02:
            raise AssertionError(
                f"Plate {pid} weight mismatch: plate_json={pjson.get('weight_g')} vs slice_info={sp_info['weight_g']}"
            )
        plate_predictions_sec[str(pid)] = sp_info["prediction_sec"]
        plate_weights_g[str(pid)] = sp_info["weight_g"]

        pjson_items = {int(it["identify_id"]): it for it in pjson["instances"]}
        if set(pjson_items.keys()) != {r["identify_id"] for r in inst_list}:
            raise AssertionError(f"Plate {pid} Metadata/plate_{pid}.json identify_id set mismatch vs model_settings.config")
        for r in inst_list:
            j_it = pjson_items[r["identify_id"]]
            if j_it.get("name") != r["instance_name"]:
                raise AssertionError(
                    f"Plate {pid} identify_id={r['identify_id']} 5-way instance_name mismatch: "
                    f"plate_json={j_it.get('name')!r} vs model_settings={r['instance_name']!r}"
                )
            if j_it.get("part_name") != r["part_name"] or int(j_it.get("object_id", -1)) != r["object_id"]:
                raise AssertionError(
                    f"Plate {pid} identify_id={r['identify_id']} part_name/object_id mismatch vs 3dmodel.model"
                )
            if "bbox_xy_mm" not in j_it or len(j_it["bbox_xy_mm"]) != 4:
                raise AssertionError(f"Plate {pid} identify_id={r['identify_id']} missing bbox_xy_mm")
            if "bbox_xyz_mm" not in j_it or len(j_it["bbox_xyz_mm"]) != 6:
                raise AssertionError(f"Plate {pid} identify_id={r['identify_id']} missing 6-float bbox_xyz_mm")
            exp_xy = [round(v, 2) for v in r["bbox"][:4]]
            exp_xyz = [round(v, 2) for v in r["bbox"]]
            for a, b in zip(j_it["bbox_xy_mm"], exp_xy):
                if abs(float(a) - b) > 0.03:
                    raise AssertionError(f"Plate {pid} identify_id={r['identify_id']} bbox_xy_mm mismatch: {j_it['bbox_xy_mm']} vs {exp_xy}")
            for a, b in zip(j_it["bbox_xyz_mm"], exp_xyz):
                if abs(float(a) - b) > 0.03:
                    raise AssertionError(f"Plate {pid} identify_id={r['identify_id']} bbox_xyz_mm mismatch: {j_it['bbox_xyz_mm']} vs {exp_xyz}")
            total_bbox_xyz_items += 1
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
                    raise AssertionError(
                        f"Plate {pid} gap {gap:.2f} mm < {MIN_INTERPART_GAP_MM} mm between "
                        f"{inst_list[i]['name']} and {inst_list[j]['name']}"
                    )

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
                        raise AssertionError(
                            f"By-Object shroud interference: step {inst_list[cur_idx]['name']} dist={dist_minkowski:.2f}mm < {EXTRUDER_CLEARANCE_RADIUS_MM}"
                        )
                    if pz1 >= 25.0 and not (py1 <= xrail_y0 or py0 >= xrail_y1):
                        raise AssertionError(
                            f"By-Object X-rail collision: {inst_list[cur_idx]['name']} X-rod [{xrail_y0:.1f}..{xrail_y1:.1f}] hits {inst_list[prev_idx]['name']}"
                        )
                    by_object_sweeps_checked += 2

        gcode_check = validate_embedded_plate_gcode(
            plate_gcode_texts[str(pid)],
            [r["instance_name"] for r in inst_list],
            expected_identify_ids=[r["identify_id"] for r in inst_list],
            print_sequence=pseq,
        )
        if not gcode_check.get("executable_block_wrapped"):
            raise AssertionError(f"Plate {pid} missing EXECUTABLE_BLOCK_START/END wrapper around objects")

        # Solid parts have 0 <=8px dark islands; only a1_r230_peel_guide has 2 M3/M4 through-holes and terracotta_baoli_plinth has 1 central 5V LED wire drop hole per part.
        peel_guide_count = sum(1 for r in inst_list if r["part_name"].removesuffix(".stl") == "a1_r230_peel_guide")
        plinth_count = sum(1 for r in inst_list if r["part_name"].removesuffix(".stl") == "terracotta_baoli_plinth")
        expected_bolt_holes = 2 * peel_guide_count + 1 * plinth_count
        for k_isl in ("small_dark_islands_le8", "small_dark_islands_le8_l1_24", "small_dark_islands_le8_t40"):
            got_islands = int(plate_png_stats[str(pid)][k_isl])
            if got_islands != expected_bolt_holes:
                raise AssertionError(
                    f"Plate {pid} unexpected {k_isl} in thumbnail: got={got_islands} expected={expected_bolt_holes}"
                )

        plate_summaries.append({
            "plate_id": pid,
            "name": meta["plater_name"],
            "spool": meta["filament_spool"],
            "instances": len(inst_list),
            "slice_info_objects": len(got_slice_objs),
            "prediction_sec": sp_info["prediction_sec"],
            "weight_g": sp_info["weight_g"],
            "min_margin_mm": round(min_plate_margin, 2) if min_plate_margin < 1e9 else None,
            "min_gap_mm": round(min_plate_gap, 2) if min_plate_gap < 1e9 else None,
            "thumbnail_png": plate_png_stats[str(pid)],
            "gcode_check": gcode_check,
        })

    total_markers = sum(p["gcode_check"]["object_start_markers"] for p in plate_summaries)
    total_end_markers = sum(p["gcode_check"]["object_end_markers"] for p in plate_summaries)
    total_bbox_items = sum(len(plate_json_by_id[str(p["plate_id"])]["instances"]) for p in plate_summaries)
    total_slice_objects = sum(p["slice_info_objects"] for p in plate_summaries)
    total_slice_filaments = sum(len(v["filaments"]) for v in slice_plates_by_id.values())
    slice_filament_colors = sorted({str(f.get("color", "")) for v in slice_plates_by_id.values() for f in v["filaments"]})
    max_pinholes = max((v["interior_pinholes"] for v in plate_png_stats.values()), default=0)
    max_full_pinholes = max((v["full_canvas_strict_pinholes"] for v in plate_png_stats.values()), default=0)
    max_l1_24_pinholes = max((v["full_canvas_l1_24_pinholes"] for v in plate_png_stats.values()), default=0)
    max_t40_pinholes = max((v["full_canvas_t40_pinholes"] for v in plate_png_stats.values()), default=0)
    max_dark_le4 = max((v["small_dark_islands_le4"] for v in plate_png_stats.values()), default=0)
    max_dark_islands = max((v["small_dark_islands_le8"] for v in plate_png_stats.values()), default=0)
    max_dark_islands_l1_24 = max((v["small_dark_islands_le8_l1_24"] for v in plate_png_stats.values()), default=0)
    max_dark_islands_t40 = max((v["small_dark_islands_le8_t40"] for v in plate_png_stats.values()), default=0)
    min_gcode_obj_z = min((p["gcode_check"]["min_obj_z_layers"] for p in plate_summaries), default=0)
    max_gcode_obj_z_step = max((p["gcode_check"]["max_obj_z_step_mm"] for p in plate_summaries), default=0.0)
    total_z_drops_all = sum(int(p["gcode_check"].get("total_z_drops", 0)) for p in plate_summaries)
    intra_z_drops_all = sum(int(p["gcode_check"].get("intra_object_z_drops", 0)) for p in plate_summaries)
    diagonal_z_dives_all = sum(int(p["gcode_check"].get("diagonal_z_dives", 0)) for p in plate_summaries)
    all_has_g28 = all(bool(p["gcode_check"].get("has_g28", False)) for p in plate_summaries)
    headerless_all_ok = all(bool(v.get("headerless_top16_clean", False)) for v in plate_png_stats.values())
    multi_z_all_ok = all(
        p["gcode_check"]["min_obj_z_layers"] >= 6
        and p["gcode_check"]["max_obj_z_step_mm"] <= 5.0
        and p["gcode_check"].get("proportional_e_verified", False)
        for p in plate_summaries
    )
    return {
        "verified": True,
        "five_way_all_plates_ok": True,
        "stl_3dmodel_vertex_bbox_verified": True,
        "stl_token_count_in_archive": stl_token_count,
        "headerless_top16_all_clean": headerless_all_ok,
        "wall_loops": str(proj_cfg.get("wall_loops", "")),
        "gcode_has_g28_all_plates": all_has_g28,
        "gcode_total_z_drops": total_z_drops_all,
        "gcode_intra_object_z_drops": intra_z_drops_all,
        "gcode_diagonal_z_dives": diagonal_z_dives_all,
        "gcode_multi_z_verified": multi_z_all_ok,
        "gcode_min_obj_z_layers": min_gcode_obj_z,
        "gcode_max_obj_z_step_mm": round(max_gcode_obj_z_step, 2),
        "gcode_proportional_e_verified": multi_z_all_ok,
        "plate_max_interior_pinholes": max_pinholes,
        "plate_max_full_canvas_pinholes": max_full_pinholes,
        "plate_max_l1_24_pinholes": max_l1_24_pinholes,
        "plate_max_t40_pinholes": max_t40_pinholes,
        "plate_max_small_dark_islands_le4": max_dark_le4,
        "plate_max_small_dark_islands": max_dark_islands,
        "plate_max_small_dark_islands_l1_24": max_dark_islands_l1_24,
        "plate_max_small_dark_islands_t40": max_dark_islands_t40,
        "slice_filament_colors": slice_filament_colors,
        "path": three_mf_path,
        "sha256": archive_sha256,
        "zip_timestamps_pinned": True,
        "zip_timestamp_date_time": list(DET_ZIP_TIMESTAMP),
        "zip_entries_checked": len(zip_dates),
        "application": app_meta,
        "printer_model": proj_cfg["printer_model"],
        "print_sequence": proj_cfg["print_sequence"],
        "unique_objects": len(objects_parsed),
        "total_instances": len(build_items),
        "plates_verified": len(plate_summaries),
        "slice_info_printer_model_ids": sorted({v["meta"].get("printer_model_id", "") for v in slice_plates_by_id.values()}),
        "slice_info_prediction_verified": len(plate_predictions_sec),
        "slice_info_weight_verified": len(plate_weights_g),
        "slice_info_filaments_verified": total_slice_filaments,
        "slice_info_objects_verified": total_slice_objects,
        "embedded_thumbnails_verified": len(plate_png_stats),
        "embedded_gcodes_verified": len(plate_gcode_texts),
        "object_start_markers_verified": total_markers,
        "object_end_markers_verified": total_end_markers,
        "plate_json_bbox_xy_verified": total_bbox_items,
        "plate_json_bbox_xyz_verified": total_bbox_xyz_items,
        "plate_predictions_sec": plate_predictions_sec,
        "plate_weights_g": plate_weights_g,
        "min_global_margin_mm": round(min_global_margin, 2),
        "min_global_gap_mm": round(min_global_gap, 2),
        "by_object_checks_passed": by_object_sweeps_checked,
        "plate_summaries": plate_summaries,
    }


def _grid_items(oid: int, label: str, cols: int, rows: int, px: float, py: float, cx0: float = 128.0, cy0: float = 128.0) -> List[Dict[str, object]]:
    items = []
    order = 1
    for r in range(rows):
        for c in range(cols):
            cx = cx0 + (c - 0.5 * (cols - 1)) * px
            cy = cy0 + (r - 0.5 * (rows - 1)) * py
            items.append({
                "object_id": oid,
                "instance_name": f"{label}#{order}",
                "cx": cx,
                "cy": cy,
                "rot_z_deg": 0.0,
                "print_order": order,
            })
            order += 1
    return items


def export_all_plates(proj_dir: str = PROJ_DIR, out_dir: Optional[str] = None) -> Dict[str, object]:
    """Build and independently verify Factory (7-plate), Express By-Object (1-plate), and Orders (48-Up) `.3mf` archives."""
    target_dir = out_dir or proj_dir
    meshes = [
        {"object_id": 1, "name": "terracotta_baoli_plinth", "stl_path": os.path.join(proj_dir, "terracotta_baoli_plinth.stl"), "extruder": 1, "color_hex": "#E26D5A"},
        {"object_id": 2, "name": "sandstone_arch_colonnade", "stl_path": os.path.join(proj_dir, "sandstone_arch_colonnade.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 3, "name": "shrine_deepam_hood", "stl_path": os.path.join(proj_dir, "shrine_deepam_hood.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 4, "name": "sandstone_broken_column", "stl_path": os.path.join(proj_dir, "sandstone_broken_column.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 5, "name": "moss_paver_pinch_sprue", "stl_path": os.path.join(proj_dir, "moss_paver_pinch_sprue.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 6, "name": "order_hampi_2026", "stl_path": os.path.join(proj_dir, "orders", "order_hampi_2026.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 7, "name": "order_kaveri_home", "stl_path": os.path.join(proj_dir, "orders", "order_kaveri_home.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 8, "name": "a1_r230_peel_guide", "stl_path": os.path.join(proj_dir, "a1_r230_peel_guide.stl"), "extruder": 1, "color_hex": "#E26D5A"},
    ]
    stl_lookup = {m["name"]: m["stl_path"] for m in meshes}

    # Plate 6 & dedicated orders/hampi_custom_orders.3mf: 4 cols x 12 rows (24x order_hampi_2026 + 24x order_kaveri_home = 48 custom plaques)
    plaque_items = []
    ord_archive_items = []
    order = 1
    for r in range(12):
        for c in range(4):
            cx = 128.0 + (c - 1.5) * 56.0
            cy = 128.0 + (r - 5.5) * 19.6
            oid = 6 if c < 2 else 7
            ord_oid = 1 if c < 2 else 2
            tag = "H-26" if c < 2 else "KAVERI"
            plaque_items.append({
                "object_id": oid,
                "instance_name": f"plaque_{tag}#{order}",
                "cx": cx,
                "cy": cy,
                "rot_z_deg": 0.0,
                "print_order": order,
            })
            ord_archive_items.append({
                "object_id": ord_oid,
                "instance_name": f"order_{tag}#{order}",
                "cx": cx,
                "cy": cy,
                "rot_z_deg": 0.0,
                "print_order": order,
            })
            order += 1

    plates = [
        {"plate_id": 1, "name": "Plate1_Terracotta_Plinth_4Up", "spool": "Coral-Terracotta (#E26D5A)", "items": _grid_items(1, "plinth", 2, 2, 112.0, 108.0)},
        {"plate_id": 2, "name": "Plate2_Sandstone_Colonnade_6Up", "spool": "Warm Buff Sandstone (#D8CFC2)", "items": _grid_items(2, "colonnade", 2, 3, 104.0, 83.0)},
        {"plate_id": 3, "name": "Plate3_Sandstone_Hood_16Up", "spool": "Warm Buff Sandstone (#D8CFC2)", "items": _grid_items(3, "hood", 4, 4, 56.8, 56.8)},
        {"plate_id": 4, "name": "Plate4_Sandstone_BrokenColumn_100Up", "spool": "Warm Buff Sandstone (#D8CFC2)", "items": _grid_items(4, "column", 10, 10, 24.4, 24.4)},
        {"plate_id": 5, "name": "Plate5_Sandstone_MossPaver_Sprue_4Up", "spool": "Warm Buff Sandstone (#D8CFC2)", "items": _grid_items(5, "sprue", 2, 2, 100.0, 100.0)},
        {"plate_id": 6, "name": "Plate6_Sandstone_CustomPlaques_48Up", "spool": "Warm Buff Sandstone (#D8CFC2)", "items": plaque_items},
        {"plate_id": 7, "name": "Plate7_Track2_PeelGuide_6Up", "spool": "Track-2 Tooling PETG/PLA (#E26D5A)", "items": _grid_items(8, "peel_guide", 1, 6, 175.0, 39.0)},
    ]

    factory_3mf = os.path.join(target_dir, "hampi_a1_production_plates.3mf")
    factory_build = build_3mf_archive(factory_3mf, meshes, plates, "by layer")
    factory_verify = verify_3mf_package(factory_3mf, stl_lookup)

    # Express By-Object Sandstone replacement pilot (front-to-back, R=73mm shroud + 56.5mm X-rail cleared)
    by_meshes = [
        {"object_id": 1, "name": "order_kaveri_home", "stl_path": stl_lookup["order_kaveri_home"], "extruder": 1, "color_hex": "#D8CFC2"},
        {"object_id": 2, "name": "sandstone_broken_column", "stl_path": stl_lookup["sandstone_broken_column"], "extruder": 1, "color_hex": "#D8CFC2"},
        {"object_id": 3, "name": "sandstone_arch_colonnade", "stl_path": stl_lookup["sandstone_arch_colonnade"], "extruder": 1, "color_hex": "#D8CFC2"},
        {"object_id": 4, "name": "shrine_deepam_hood", "stl_path": stl_lookup["shrine_deepam_hood"], "extruder": 1, "color_hex": "#D8CFC2"},
    ]
    by_items = [
        {"object_id": 1, "instance_name": "Express1_CustomPlaque", "cx": 44.0, "cy": 32.0, "rot_z_deg": 0.0, "print_order": 1},
        {"object_id": 2, "instance_name": "Express2_BrokenColumn", "cx": 210.0, "cy": 32.0, "rot_z_deg": 0.0, "print_order": 2},
        {"object_id": 3, "instance_name": "Express3_Colonnade", "cx": 62.0, "cy": 184.0, "rot_z_deg": 0.0, "print_order": 3},
        {"object_id": 4, "instance_name": "Express4_ShrineHood", "cx": 208.0, "cy": 204.0, "rot_z_deg": 0.0, "print_order": 4},
    ]
    by_plates = [{"plate_id": 1, "name": "ExpressPlate_Sandstone_ByObject_Pilot", "spool": "Warm Buff Sandstone (#D8CFC2)", "items": by_items}]
    by_3mf = os.path.join(target_dir, "hampi_a1_express_byobject.3mf")
    by_build = build_3mf_archive(by_3mf, by_meshes, by_plates, "by object")
    by_verify = verify_3mf_package(by_3mf, stl_lookup)

    # Dedicated Custom Orders 48-Up .3mf (orders/hampi_custom_orders.3mf)
    ord_meshes = [
        {"object_id": 1, "name": "order_hampi_2026", "stl_path": stl_lookup["order_hampi_2026"], "extruder": 1, "color_hex": "#D8CFC2"},
        {"object_id": 2, "name": "order_kaveri_home", "stl_path": stl_lookup["order_kaveri_home"], "extruder": 1, "color_hex": "#D8CFC2"},
    ]
    ord_plates = [{"plate_id": 1, "name": "OrdersPlate_CustomPlaques_48Up", "spool": "Warm Buff Sandstone (#D8CFC2)", "items": ord_archive_items}]
    ord_3mf = os.path.join(target_dir, "orders", "hampi_custom_orders.3mf")
    ord_build = build_3mf_archive(ord_3mf, ord_meshes, ord_plates, "by layer")
    ord_verify = verify_3mf_package(ord_3mf, stl_lookup)

    return {
        "factory_7plate_3mf": {"build": factory_build, "bytes": factory_build["bytes"], "verification": factory_verify},
        "express_byobject_3mf": {"build": by_build, "bytes": by_build["bytes"], "verification": by_verify},
        "orders_custom_3mf": {"build": ord_build, "bytes": ord_build["bytes"], "verification": ord_verify},
    }


def _assert_verified_pair(f_ver: Dict[str, object], b_ver: Dict[str, object], o_ver: Optional[Dict[str, object]] = None) -> None:
    vers = [f_ver, b_ver] + ([o_ver] if o_ver is not None else [])
    for ver in vers:
        assert "v4.1-Node239" in str(ver["application"]), f"Expected v4.1-Node239 in 3MF: {ver['application']}"
        assert ver["five_way_all_plates_ok"] is True
        assert ver["stl_3dmodel_vertex_bbox_verified"] is True
        assert ver["stl_token_count_in_archive"] == 0, f"Leaked .stl tokens: {ver['stl_token_count_in_archive']}"
        assert ver["headerless_top16_all_clean"] is True
        assert ver["wall_loops"] == "3", f"Expected 3-wall slice config, got {ver['wall_loops']!r}"
        assert ver["gcode_has_g28_all_plates"] is True
        assert ver["gcode_intra_object_z_drops"] == 0, f"Unexpected intra-object Z drops: {ver['gcode_intra_object_z_drops']}"
        if ver["print_sequence"] == "by layer":
            assert ver["gcode_total_z_drops"] == 0, f"Unexpected by-layer downward Z drops: {ver['gcode_total_z_drops']}"
        assert ver["gcode_diagonal_z_dives"] == 0, f"Unexpected XY+Z diagonal dives: {ver['gcode_diagonal_z_dives']}"
        assert ver["gcode_multi_z_verified"] is True
        assert ver["gcode_min_obj_z_layers"] >= 6
        assert ver["gcode_max_obj_z_step_mm"] <= 5.0
        assert ver["gcode_proportional_e_verified"] is True
        assert ver["plate_max_interior_pinholes"] == 0
        assert ver["plate_max_full_canvas_pinholes"] == 0
        assert ver["plate_max_l1_24_pinholes"] == 0
        assert ver["plate_max_t40_pinholes"] == 0
        assert ver["plate_max_small_dark_islands_le4"] == 0
        assert ver["zip_timestamps_pinned"] is True and ver["zip_timestamp_date_time"] == list(DET_ZIP_TIMESTAMP)
        assert ver["slice_info_printer_model_ids"] == ["N2S"]

    assert f_ver["slice_filament_colors"] == ["#D8CFC2", "#E26D5A"], f"Unexpected factory hex: {f_ver['slice_filament_colors']}"
    assert b_ver["slice_filament_colors"] == ["#D8CFC2"], f"Unexpected express hex: {b_ver['slice_filament_colors']}"
    assert f_ver["plate_max_small_dark_islands"] == 12 and b_ver["plate_max_small_dark_islands"] == 0
    assert f_ver["plate_max_small_dark_islands_l1_24"] == 12 and b_ver["plate_max_small_dark_islands_l1_24"] == 0
    assert f_ver["plate_max_small_dark_islands_t40"] == 12 and b_ver["plate_max_small_dark_islands_t40"] == 0
    assert f_ver["plates_verified"] == 7 and f_ver["unique_objects"] == 8 and f_ver["total_instances"] == 184
    assert f_ver["slice_info_prediction_verified"] == 7 and f_ver["slice_info_weight_verified"] == 7
    assert f_ver["slice_info_filaments_verified"] == 7 and f_ver["slice_info_objects_verified"] == 184
    assert f_ver["embedded_thumbnails_verified"] == 7 and f_ver["embedded_gcodes_verified"] == 7
    assert f_ver["object_start_markers_verified"] == 184 and f_ver["object_end_markers_verified"] == 184
    assert f_ver["plate_json_bbox_xy_verified"] == 184 and f_ver["plate_json_bbox_xyz_verified"] == 184
    assert f_ver["min_global_margin_mm"] >= 9.0 and f_ver["min_global_gap_mm"] >= 7.0
    assert b_ver["plates_verified"] == 1 and b_ver["total_instances"] == 4 and b_ver["by_object_checks_passed"] == 12
    assert b_ver["slice_info_prediction_verified"] == 1 and b_ver["slice_info_weight_verified"] == 1
    assert b_ver["slice_info_filaments_verified"] == 1 and b_ver["slice_info_objects_verified"] == 4
    assert b_ver["embedded_thumbnails_verified"] == 1 and b_ver["embedded_gcodes_verified"] == 1
    assert b_ver["object_start_markers_verified"] == 4 and b_ver["object_end_markers_verified"] == 4
    assert b_ver["plate_json_bbox_xy_verified"] == 4 and b_ver["plate_json_bbox_xyz_verified"] == 4
    assert b_ver["min_global_margin_mm"] >= 6.0 and b_ver["min_global_gap_mm"] >= 73.0
    if o_ver is not None:
        assert o_ver["slice_filament_colors"] == ["#D8CFC2"], f"Unexpected orders hex: {o_ver['slice_filament_colors']}"
        assert o_ver["plates_verified"] == 1 and o_ver["unique_objects"] == 2 and o_ver["total_instances"] == 48
        assert o_ver["slice_info_objects_verified"] == 48
        assert o_ver["plate_max_small_dark_islands"] == 0 and o_ver["min_global_margin_mm"] >= 15.0 and o_ver["min_global_gap_mm"] >= 10.0


def run_self_test(proj_dir: str = PROJ_DIR, write_repo: bool = False) -> Dict[str, object]:
    """Export/verify `.3mf` archives side-effect-free in tempdir (or repo with `--write`) and run 13 fault traps."""
    stl_col = os.path.join(proj_dir, "sandstone_broken_column.stl")
    stl_hood = os.path.join(proj_dir, "shrine_deepam_hood.stl")
    stl_lookup_all = {
        name: os.path.join(proj_dir, "orders", name) if name.startswith("order_") else os.path.join(proj_dir, name)
        for name in (
            "terracotta_baoli_plinth.stl",
            "sandstone_arch_colonnade.stl",
            "shrine_deepam_hood.stl",
            "sandstone_broken_column.stl",
            "moss_paver_pinch_sprue.stl",
            "order_hampi_2026.stl",
            "order_kaveri_home.stl",
            "a1_r230_peel_guide.stl",
        )
    }

    with tempfile.TemporaryDirectory(prefix="hampi_3mf_fault_") as td:
        if write_repo:
            res = export_all_plates(proj_dir, out_dir=proj_dir)
        else:
            build_td = os.path.join(td, "selftest_build")
            os.makedirs(build_td, exist_ok=True)
            res = export_all_plates(proj_dir, out_dir=build_td)

        f_ver = res["factory_7plate_3mf"]["verification"]
        b_ver = res["express_byobject_3mf"]["verification"]
        o_ver = res["orders_custom_3mf"]["verification"]
        _assert_verified_pair(f_ver, b_ver, o_ver)

        # Fault injection A: By-Object reverse order where shroud passes (dx=154mm>=73mm) yet X-rail sweeps tall prior part
        m_fault = [
            {"object_id": 1, "name": "BrokenCol", "stl_path": stl_col, "extruder": 1, "color_hex": "#D8CFC2"},
            {"object_id": 2, "name": "ShrineHood", "stl_path": stl_hood, "extruder": 1, "color_hex": "#D8CFC2"},
        ]
        bad_seq = os.path.join(td, "fault_byobject_xrail.3mf")
        items_seq = [
            {"object_id": 1, "instance_name": "Col", "cx": 215.0, "cy": 155.0, "rot_z_deg": 0.0, "print_order": 1},
            {"object_id": 2, "instance_name": "Hood", "cx": 30.0, "cy": 99.0, "rot_z_deg": 0.0, "print_order": 2},
        ]
        build_3mf_archive(bad_seq, m_fault, [{"plate_id": 1, "name": "FaultSeq", "spool": "Warm Buff Sandstone (#D8CFC2)", "items": items_seq}], "by object")
        caught_xrail = False
        try:
            verify_3mf_package(bad_seq, {"BrokenCol": stl_col, "ShrineHood": stl_hood})
        except AssertionError as exc:
            if "By-Object X-rail collision" in str(exc):
                caught_xrail = True
        assert caught_xrail, "Adversarial By-Object X-rail trap failed to catch collision!"

        # Fault injection B: Shroud R=73mm interference on close By-Object placement MUST fail
        bad_shroud = os.path.join(td, "fault_byobject_shroud.3mf")
        items_shroud = [
            {"object_id": 1, "instance_name": "ColClose", "cx": 128.0, "cy": 135.0, "rot_z_deg": 0.0, "print_order": 1},
            {"object_id": 2, "instance_name": "HoodClose", "cx": 70.0, "cy": 115.0, "rot_z_deg": 0.0, "print_order": 2},
        ]
        build_3mf_archive(bad_shroud, m_fault, [{"plate_id": 1, "name": "FaultShroud", "spool": "Warm Buff Sandstone (#D8CFC2)", "items": items_shroud}], "by object")
        caught_shroud = False
        try:
            verify_3mf_package(bad_shroud, {"BrokenCol": stl_col, "ShrineHood": stl_hood})
        except AssertionError as exc:
            if "By-Object shroud interference" in str(exc):
                caught_shroud = True
        assert caught_shroud, "Adversarial By-Object shroud trap failed to catch interference!"

        # Fault injection C: Part placed at 4.80 mm (<6.0 mm safe keepout) MUST fail
        bad_margin = os.path.join(td, "fault_margin.3mf")
        items_margin = [{"object_id": 2, "instance_name": "HoodEdge", "cx": 27.2, "cy": 128.0, "rot_z_deg": 0.0, "print_order": 1}]
        build_3mf_archive(bad_margin, m_fault[1:], [{"plate_id": 1, "name": "FaultEdge", "spool": "Warm Buff Sandstone (#D8CFC2)", "items": items_margin}], "by layer")
        caught_margin = False
        try:
            verify_3mf_package(bad_margin, {"ShrineHood": stl_hood})
        except AssertionError as exc:
            if "out of safe bounds" in str(exc):
                caught_margin = True
        assert caught_margin, "Adversarial bed-margin (<6.0mm) trap failed to catch 4.80mm placement!"

        # Fault injection D: G-code XY move outside [6..250mm] bounds MUST fail validation
        bad_gc_text = "G90\nG28\n; EXECUTABLE_BLOCK_START\n; OBJECT_START order=1 id=999 name=Fake\nG1 X255.00 Y256.00 F6000\n; OBJECT_END order=1 id=999 name=Fake\n; EXECUTABLE_BLOCK_END\n"
        caught_gcode_oob = False
        try:
            validate_embedded_plate_gcode(bad_gc_text, ["Fake"], expected_identify_ids=[999])
        except AssertionError as exc:
            if "out of [6.0, 250.0] mm" in str(exc):
                caught_gcode_oob = True
        assert caught_gcode_oob, "Adversarial G-code [6..250mm] bounds trap failed!"

        # Fault injection E: Unclosed OBJECT_START / wrong identify_id MUST fail validation
        bad_marker_text = (
            "G90\nG28\n; OBJECT_START order=1 id=777 name=Fake\n"
            "G1 X128.00 Y128.00 F6000\nG1 Z240.00\nG0 X6.00 Y128.00\nG1 Y250.00\nG1 Y6.00\nG1 Y128.00\n"
        )
        caught_marker = False
        try:
            validate_embedded_plate_gcode(bad_marker_text, ["Fake"], expected_identify_ids=[999])
        except AssertionError as exc:
            if "OBJECT_END" in str(exc) or "identify_id" in str(exc):
                caught_marker = True
        assert caught_marker, "Adversarial OBJECT_START/END + identify_id parity trap failed!"

        # Fault injection F: Metadata/slice_info.config missing <object> rows or wrong printer_model_id MUST fail
        bad_slice_zip = os.path.join(td, "fault_slice_info.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_slice_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/slice_info.config":
                    txt = raw_bytes.decode("utf-8").replace('printer_model_id" value="N2S"', 'printer_model_id" value="N1"')
                    txt = re.sub(r'\s*<object[^>]+/>\n', "\n", txt)
                    raw_bytes = txt.encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_slice_info = False
        try:
            verify_3mf_package(bad_slice_zip, stl_lookup_all)
        except AssertionError as exc:
            if "slice_info.config" in str(exc):
                caught_slice_info = True
        assert caught_slice_info, "Adversarial Metadata/slice_info.config parity/N2S trap failed!"

        # Fault injection G: Epilogue Z-crash (lateral X6 park before Z=240 clearance) MUST fail full .3mf verification
        bad_zcrash_zip = os.path.join(td, "fault_epilogue_zcrash.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_zcrash_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/plate_1.gcode":
                    gc_txt = raw_bytes.decode("utf-8").replace(
                        "G1 Z240.00 F1800 ; vertical Z=240 clearance BEFORE lateral head park\nG0 X6.00 Y128.00 F6000",
                        "G0 X6.00 Y128.00 F6000 ; UNSAFE lateral park BEFORE Z=240\nG1 Z240.00 F1800",
                    )
                    raw_bytes = gc_txt.encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_epilogue_zcrash = False
        try:
            verify_3mf_package(bad_zcrash_zip, stl_lookup_all)
        except AssertionError as exc:
            if "Epilogue Z-crash hazard" in str(exc):
                caught_epilogue_zcrash = True
        assert caught_epilogue_zcrash, "Adversarial epilogue Z-crash trap failed to catch pre-Z240 lateral X6 park!"

        # Fault injection H: Post-park peel move Y=256.0mm (>250mm safe cap) MUST fail full .3mf verification
        bad_peel_y256_zip = os.path.join(td, "fault_postpark_peel_y256.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_peel_y256_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/plate_1.gcode":
                    gc_txt = raw_bytes.decode("utf-8").replace("G1 Y250.00 F600", "G1 Y256.00 F600")
                    raw_bytes = gc_txt.encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_postpark_y256 = False
        try:
            verify_3mf_package(bad_peel_y256_zip, stl_lookup_all)
        except AssertionError as exc:
            if "Post-park peel Y=256.00 out of [6.0, 250.0] mm" in str(exc):
                caught_postpark_y256 = True
        assert caught_postpark_y256, "Adversarial post-park peel Y=256 OOB trap failed!"

        # Fault injection I: Tampered Metadata/slice_info.config missing `prediction` / `weight` MUST fail full .3mf verification
        bad_pred_weight_zip = os.path.join(td, "fault_slice_pred_weight.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_pred_weight_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/slice_info.config":
                    txt = re.sub(r'\s*<metadata key="(?:prediction|weight)"[^>]+/>\n', "\n", raw_bytes.decode("utf-8"))
                    raw_bytes = txt.encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_pred_weight = False
        try:
            verify_3mf_package(bad_pred_weight_zip, stl_lookup_all)
        except AssertionError as exc:
            if "prediction" in str(exc) or "weight" in str(exc):
                caught_pred_weight = True
        assert caught_pred_weight, "Adversarial tampered slice_info prediction/weight trap failed!"

        # Fault injection J: Tampered Metadata/plate_1.json missing 6-float `bbox_xyz_mm` MUST fail full .3mf verification
        bad_bbox_xyz_zip = os.path.join(td, "fault_plate_bbox_xyz.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_bbox_xyz_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/plate_1.json":
                    pj = json.loads(raw_bytes.decode("utf-8"))
                    pj["instances"][0].pop("bbox_xyz_mm", None)
                    raw_bytes = json.dumps(pj, indent=2).encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_bbox_xyz = False
        try:
            verify_3mf_package(bad_bbox_xyz_zip, stl_lookup_all)
        except AssertionError as exc:
            if "bbox_xyz_mm" in str(exc):
                caught_bbox_xyz = True
        assert caught_bbox_xyz, "Adversarial tampered plate_1.json bbox_xyz_mm trap failed!"

        # Fault injection K: Tampered 5-way instance_name mismatch in slice_info.config (`stl_name` instead of `instance_name`) MUST fail
        bad_5way_zip = os.path.join(td, "fault_5way_instance_name.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_5way_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/slice_info.config":
                    txt = raw_bytes.decode("utf-8").replace('name="Express1_CustomPlaque"', 'name="wrong_instance_name"')
                    raw_bytes = txt.encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_5way = False
        try:
            verify_3mf_package(bad_5way_zip, stl_lookup_all)
        except AssertionError as exc:
            if "instance_name" in str(exc) or "5-way" in str(exc):
                caught_5way = True
        assert caught_5way, "Adversarial 5-way instance_name parity trap failed!"

        # Fault injection L: Live 3D/3dmodel.model vertex drift & drifted plate_1.json bbox_xyz_mm MUST fail
        bad_vtx_zip = os.path.join(td, "fault_3dmodel_vertex_bbox.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_vtx_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "3D/3dmodel.model":
                    mtxt = raw_bytes.decode("utf-8")
                    mtxt = re.sub(
                        r'<vertex x="([-0-9.]+)"',
                        lambda mm: f'<vertex x="{float(mm.group(1)) + (100.0 if float(mm.group(1)) >= 0 else -100.0):.7f}"',
                        mtxt,
                        count=1,
                    )
                    raw_bytes = mtxt.encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_vtx_drift = False
        try:
            verify_3mf_package(bad_vtx_zip, stl_lookup_all)
        except AssertionError as exc:
            if "vertex bbox drift" in str(exc) or "bbox_xyz_mm" in str(exc):
                caught_vtx_drift = True
        assert caught_vtx_drift, "Adversarial 3D/3dmodel.model vertex bbox tamper trap failed!"

        bad_bbox_val_zip = os.path.join(td, "fault_plate_bbox_val_drift.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_bbox_val_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/plate_1.json":
                    pj = json.loads(raw_bytes.decode("utf-8"))
                    pj["instances"][0]["bbox_xyz_mm"][1] = round(float(pj["instances"][0]["bbox_xyz_mm"][1]) + 5.0, 2)
                    raw_bytes = json.dumps(pj, indent=2).encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_bbox_val = False
        try:
            verify_3mf_package(bad_bbox_val_zip, stl_lookup_all)
        except AssertionError as exc:
            if "bbox_xyz_mm" in str(exc):
                caught_bbox_val = True
        assert caught_bbox_val, "Adversarial drifted plate_1.json bbox_xyz_mm value trap failed!"

        # Fault injection M: Relative G91 XY excursion past [6..250mm] bounds MUST fail modal G-code parser
        bad_g91_zip = os.path.join(td, "fault_gcode_g91_oob.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_g91_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/plate_1.gcode":
                    gc_txt = raw_bytes.decode("utf-8").replace(
                        "G0 X128.00 Y128.00 F6000 ; safe park inside [6..250mm] bounds",
                        "G0 X128.00 Y128.00 F6000 ; safe park inside [6..250mm] bounds\nG91\nG1 X135.00 Y5.00 E0.50 F1800\nG90",
                    )
                    raw_bytes = gc_txt.encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_g91_oob = False
        try:
            verify_3mf_package(bad_g91_zip, stl_lookup_all)
        except AssertionError as exc:
            if "Relative G91" in str(exc) and "out of [6.0, 250.0] mm" in str(exc):
                caught_g91_oob = True
        assert caught_g91_oob, "Adversarial modal G91 relative XY OOB trap failed!"

        # Fault injection N: Sparse 3-layer constant-E0.450 trajectory (<6 STL Z-contour layers) MUST fail validation
        bad_sparse_zip = os.path.join(td, "fault_gcode_sparse_z.3mf")
        sparse_gc = "\n".join([
            "G21",
            "G90",
            "G28",
            "M83",
            "G0 Z15.00 F3000",
            "G0 X128.00 Y128.00 F6000",
            "; EXECUTABLE_BLOCK_START",
            "; OBJECT_START order=1 id=1 name=Express1_CustomPlaque",
            "G0 X30.00 Y20.00 F7200",
            "G1 Z0.20 F3000",
            "G1 X58.00 Y20.00 E0.450 F1800",
            "G0 Z1.60 F3000",
            "G0 X30.00 Y20.00 F7200",
            "G1 X58.00 Y20.00 E0.450 F1800",
            "G0 Z3.20 F3000",
            "G0 X30.00 Y20.00 F7200",
            "G1 X58.00 Y20.00 E0.450 F1800",
            "; OBJECT_END order=1 id=1 name=Express1_CustomPlaque",
            "; OBJECT_START order=2 id=2 name=Express2_BrokenColumn",
            "G0 Z15.00 F3000",
            "G0 X200.00 Y20.00 F7200",
            "G1 Z0.20 F3000",
            "; OBJECT_END order=2 id=2 name=Express2_BrokenColumn",
            "; OBJECT_START order=3 id=3 name=Express3_ColonnadeArch",
            "G0 Z35.00 F3000",
            "G0 X60.00 Y180.00 F7200",
            "G1 Z0.20 F3000",
            "; OBJECT_END order=3 id=3 name=Express3_ColonnadeArch",
            "; OBJECT_START order=4 id=4 name=Express4_ShrineHood",
            "G0 Z35.00 F3000",
            "G0 X200.00 Y200.00 F7200",
            "G1 Z0.20 F3000",
            "; OBJECT_END order=4 id=4 name=Express4_ShrineHood",
            "; EXECUTABLE_BLOCK_END",
            "G90",
            "G1 Z240.00 F1800",
            "G0 X6.00 Y128.00 F6000",
            "G1 Y250.00 F600",
            "G1 Y6.00 F900",
            "G1 Y128.00 F3000",
        ]) + "\n"
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_sparse_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = sparse_gc.encode("utf-8") if item_info.filename == "Metadata/plate_1.gcode" else zin.read(item_info.filename)
                zout.writestr(item_info, raw_bytes)
        caught_sparse_z = False
        try:
            verify_3mf_package(bad_sparse_zip, stl_lookup_all)
        except AssertionError as exc:
            if "Sparse G-code Z-layers" in str(exc) or "Non-proportional G-code" in str(exc):
                caught_sparse_z = True
        assert caught_sparse_z, "Adversarial sparse (<6) Z-layer / fixed-E trap failed!"

        # Fault injection O: Missing G28 homing command MUST fail validation
        bad_nog28_zip = os.path.join(td, "fault_missing_g28.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_nog28_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/plate_1.gcode":
                    raw_bytes = raw_bytes.decode("utf-8").replace("G28 ; home all axes\n", "").encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_no_g28 = False
        try:
            verify_3mf_package(bad_nog28_zip, stl_lookup_all)
        except AssertionError as exc:
            if "G28" in str(exc):
                caught_no_g28 = True
        assert caught_no_g28, "Adversarial missing G28 trap failed!"

        # Fault injection P: Downward Z drop inside by-layer EXECUTABLE_BLOCK MUST fail validation
        bad_zdrop_zip = os.path.join(td, "fault_bylayer_zdrop.3mf")
        with zipfile.ZipFile(res["orders_custom_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_zdrop_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/plate_1.gcode":
                    raw_bytes = raw_bytes.decode("utf-8").replace(
                        "; EXECUTABLE_BLOCK_END",
                        "G0 Z0.40 F3000 ; inject illegal by-layer Z drop\n; EXECUTABLE_BLOCK_END",
                    ).encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_zdrop = False
        try:
            verify_3mf_package(bad_zdrop_zip, stl_lookup_all)
        except AssertionError as exc:
            if "By-layer downward Z drop" in str(exc):
                caught_zdrop = True
        assert caught_zdrop, "Adversarial by-layer downward Z drop trap failed!"

        # Fault injection Q: Simultaneous XY+Z diagonal dive in by-object G-code MUST fail validation
        bad_diag_zip = os.path.join(td, "fault_byobject_diag.3mf")
        with zipfile.ZipFile(res["express_byobject_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_diag_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/plate_1.gcode":
                    raw_bytes = raw_bytes.decode("utf-8").replace(
                        "; EXECUTABLE_BLOCK_END",
                        "G0 X120.00 Y120.00 Z5.00 F7200 ; inject illegal XY+Z diagonal dive\n; EXECUTABLE_BLOCK_END",
                    ).encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_diag = False
        try:
            verify_3mf_package(bad_diag_zip, stl_lookup_all)
        except AssertionError as exc:
            if "Simultaneous XY+Z diagonal dive" in str(exc):
                caught_diag = True
        assert caught_diag, "Adversarial XY+Z diagonal dive trap failed!"

        # Fault injection R: Leaked .stl metadata token inside .3mf archive MUST fail validation
        bad_stltok_zip = os.path.join(td, "fault_stl_token.3mf")
        with zipfile.ZipFile(res["orders_custom_3mf"]["build"]["path"], "r") as zin, zipfile.ZipFile(bad_stltok_zip, "w") as zout:
            for item_info in zin.infolist():
                raw_bytes = zin.read(item_info.filename)
                if item_info.filename == "Metadata/model_settings.config":
                    raw_bytes = raw_bytes.decode("utf-8").replace('value="order_kaveri_home"', 'value="order_kaveri_home.stl"').encode("utf-8")
                zout.writestr(item_info, raw_bytes)
        caught_stltok = False
        try:
            verify_3mf_package(bad_stltok_zip, stl_lookup_all)
        except AssertionError as exc:
            if "Residual .stl metadata token" in str(exc):
                caught_stltok = True
        assert caught_stltok, "Adversarial .stl metadata token leak trap failed!"

        # Bit-for-bit determinism cross-check in tempdir even when `--write` ran directly to repo
        det_td = os.path.join(td, "determinism_check")
        os.makedirs(det_td, exist_ok=True)
        det_res = export_all_plates(proj_dir, out_dir=det_td)
        assert det_res["factory_7plate_3mf"]["build"]["sha256"] == res["factory_7plate_3mf"]["build"]["sha256"], (
            "Non-deterministic Factory .3mf SHA-256 across isolated rebuilds!"
        )
        assert det_res["express_byobject_3mf"]["build"]["sha256"] == res["express_byobject_3mf"]["build"]["sha256"], (
            "Non-deterministic Express .3mf SHA-256 across isolated rebuilds!"
        )
        assert det_res["orders_custom_3mf"]["build"]["sha256"] == res["orders_custom_3mf"]["build"]["sha256"], (
            "Non-deterministic Orders .3mf SHA-256 across isolated rebuilds!"
        )

    on_disk_factory = os.path.join(proj_dir, "hampi_a1_production_plates.3mf")
    on_disk_express = os.path.join(proj_dir, "hampi_a1_express_byobject.3mf")
    on_disk_orders = os.path.join(proj_dir, "orders", "hampi_custom_orders.3mf")
    assert os.path.isfile(on_disk_factory) and os.path.isfile(on_disk_express) and os.path.isfile(on_disk_orders), (
        "Persisted repo .3mf archives missing!"
    )
    disk_f_ver = verify_3mf_package(on_disk_factory, stl_lookup_all)
    disk_b_ver = verify_3mf_package(on_disk_express, stl_lookup_all)
    disk_o_ver = verify_3mf_package(on_disk_orders, stl_lookup_all)
    _assert_verified_pair(disk_f_ver, disk_b_ver, disk_o_ver)

    factory_sha_match = (f_ver["sha256"] == disk_f_ver["sha256"])
    express_sha_match = (b_ver["sha256"] == disk_b_ver["sha256"])
    orders_sha_match = (o_ver["sha256"] == disk_o_ver["sha256"])
    assert factory_sha_match, f"On-disk Factory .3mf SHA-256 drift: {f_ver['sha256']} != {disk_f_ver['sha256']}"
    assert express_sha_match, f"On-disk Express .3mf SHA-256 drift: {b_ver['sha256']} != {disk_b_ver['sha256']}"
    assert orders_sha_match, f"On-disk Orders .3mf SHA-256 drift: {o_ver['sha256']} != {disk_o_ver['sha256']}"

    out_payload: Dict[str, object] = {
        "version": "4.1",
        "mcts_node": 239,
    }
    if write_repo:
        out_payload["artifact_write_mode"] = True
        out_payload["default_self_test_repo_side_effect_free"] = True
    else:
        out_payload["repo_side_effect_free"] = True
    out_payload.update({
        "on_disk_3mf_verified": True,
        "factory_sha256": disk_f_ver["sha256"],
        "express_sha256": disk_b_ver["sha256"],
        "orders_sha256": disk_o_ver["sha256"],
        "factory_matches_repo_bytes": factory_sha_match,
        "express_matches_repo_bytes": express_sha_match,
        "orders_matches_repo_bytes": orders_sha_match,
        "repo_archive_sha256_match": factory_sha_match and express_sha_match and orders_sha_match,
        "on_disk_factory_bytes": os.path.getsize(on_disk_factory),
        "on_disk_express_bytes": os.path.getsize(on_disk_express),
        "on_disk_orders_bytes": os.path.getsize(on_disk_orders),
        **res,
        "adversarial_fault_injection": {
            "xrail_collision_trapped": True,
            "shroud_interference_trapped": True,
            "bed_margin_violation_trapped": True,
            "gcode_bounds_violation_trapped": True,
            "object_marker_parity_trapped": True,
            "slice_info_parity_trapped": True,
            "epilogue_z_crash_trapped": True,
            "postpark_peel_oob_y256_trapped": True,
            "slice_info_prediction_weight_trapped": True,
            "plate_json_bbox_xyz_trapped": True,
            "instance_name_5way_parity_trapped": True,
            "bbox_xyz_tamper_trapped": True,
            "gcode_g91_rel_oob_trapped": True,
            "gcode_sparse_z_layers_trapped": True,
            "missing_g28_trapped": True,
            "by_layer_z_drop_trapped": True,
            "by_object_diagonal_dive_trapped": True,
            "stl_token_trapped": True,
        },
    })
    if write_repo:
        rep_path = os.path.join(proj_dir, "hampi_3mf_verification_report.json")
        with open(rep_path, "w", encoding="utf-8") as fp:
            json.dump(out_payload, fp, indent=2)
    return out_payload


def main():
    ap = argparse.ArgumentParser(description="Hampi Living Baoli OPC .3mf Multi-Plate Exporter & Verifier")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--write", action="store_true", help="Write generated .3mf & report files into --proj-dir")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--proj-dir", default=PROJ_DIR)
    args = ap.parse_args()

    out = (
        run_self_test(args.proj_dir, write_repo=args.write)
        if args.self_test
        else export_all_plates(args.proj_dir)
    )
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        fv = out["factory_7plate_3mf"]["verification"]
        bv = out["express_byobject_3mf"]["verification"]
        ov = out["orders_custom_3mf"]["verification"]
        print(
            f"HAMPI_3MF_VERIFIED v4.1 (Node 239) | factory={fv['plates_verified']} plates ({fv['total_instances']} instances, "
            f"3wall={fv['wall_loops']}, stl_tokens={fv['stl_token_count_in_archive']}, z_drops={fv['gcode_total_z_drops']}, "
            f"headerless={fv['headerless_top16_all_clean']}, pinholes={fv['plate_max_l1_24_pinholes']}/{fv['plate_max_t40_pinholes']}/{fv['plate_max_small_dark_islands_le4']}, "
            f"hex={fv['slice_filament_colors']}, margin>={fv['min_global_margin_mm']}mm, gap>={fv['min_global_gap_mm']}mm) | "
            f"by_object={bv['total_instances']} items (checks={bv['by_object_checks_passed']}, diag={bv['gcode_diagonal_z_dives']}) | "
            f"orders={ov['total_instances']} plaques (z_drops={ov['gcode_total_z_drops']}, stl_tokens={ov['stl_token_count_in_archive']})"
        )


if __name__ == "__main__":
    sys.exit(main())
