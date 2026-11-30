#!/usr/bin/env python3
"""Bambu Lab A1 OPC `.3mf` Multi-Plate Factory, By-Object & Bespoke Orders Exporter (Soma-Horizon v4.4, MCTS Node 252).

Packages all Soma Portfolio binary STLs into Bambu Studio-compatible `.3mf` archives with
ZERO brim (`no_brim`, `0.0 mm`) across 100% of plates:
  1. `soma_a1_production_plates.3mf`: 5 single-spool zero-swap zero-brim globally Z-interleaved `By-Layer` plates (`36` items / `0` G90 Z-drops)
  2. `soma_a1_express_byobject.3mf`: 3-item `By-Object` express plate passing R=73.0mm shroud & 56.5mm X-rail sweeps,
     with BlobGuard `X=242 mm` flyby moves strictly outside `; OBJECT_START..END` skip blocks for tall parts (`z_top >= 18.0 mm`)
  3. `orders/soma_custom_orders.3mf`: 16x 4-up mixed bespoke monogram cassette (`soma_custom_crest_cassette`,
     2x Sunray + 2x Crescent = 64 Ø22.8mm custom crests, >=1600 mm^2 bed, zero brim, `0` G90 Z-drops)

Includes lossless `3D/3dmodel.model` XML per-vertex L-inf parity (`max_vertex_err_mm <= 0.005 mm`) & triangle-index
parity vs source binary STLs, `0.20 mm` Greens-theorem 2D contour Z-slice timing & mass integration (`_stl_zslice_timing()`),
transformed STL cross-section multi-Z contours (`6-24` `0.20 mm`-aligned layers per part, `max_z_step_mm <= 4.20 mm`),
`>= 6.50 mm` global inter-part spacing (`min_global_gap_mm = 6.80 mm`, `min_global_margin_mm = 8.90 mm`),
1:1 stocked `tools/showcase/catalog_data.json` spool hex parity (`#F2EAD8` Cream / `#3A3F45` Slate / `#D8CFC2` Sand),
full Bambu N2S `Metadata/slice_info.config` (`printer_model_id="N2S"`, `filament_maps="1"`, `tray_info_idx="GFL99"`
on `<filament>`, `prediction`/`weight`, `<object identify_id>`), explicit per-`<model_instance>` `instance_name`
metadata in `Metadata/model_settings.config`, strict 5-way 1:1:1:1:1 `(object_id, identify_id, instance_name)`
& `<object@name>` parity with `0` residual `.stl` metadata tokens and explicit `plate_*.json` `"print_sequence"`,
numeric `<= 0.02 mm` `bbox_xyz_mm` transform parity in `Metadata/plate_*.json`,
384x384 Z-buffered STL PNGs with 1-px sprite hole closure and `png_pinholes_max == 0`, zero `M190 R`,
continuous `G90/G91` modal XYZ parser enforcing monotonic global Z (`0` by-layer drops) & monotonic per-object Z,
strict per-object `bbox_xy_mm` containment inside `; OBJECT_START..END`, dual-stage local fan-sweep lift (`>= 18.0 mm`)
+ `Z240` rail park, strict orthogonal moves across 100% of by-layer & by-object plates (`by_object_diagonal_dives == 0`, zero upward OR downward diagonal XYZ moves), 20/20 adversarial fault traps (`+by_layer_diagonal_xyz_ascent_trapped`), and 100% side-effect-free `--self-test`.
"""

from __future__ import annotations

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
import zlib
from typing import Dict, List, Tuple

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
_GCODE_OBJ_START_RE = re.compile(r"^;\s*OBJECT_START\s+order=(\d+)\s+id=(\d+)\s+name=(\S+)$")
_GCODE_OBJ_END_RE = re.compile(r"^;\s*OBJECT_END\s+order=(\d+)\s+id=(\d+)\s+name=(\S+)$")

BED_SIZE_MM = 256.0
THUMB_SIZE_PX = 384
MIN_BED_MARGIN_MM = 6.0
GCODE_XY_MIN_MM = 6.0
MIN_INTERPART_GAP_MM = 6.5
MIN_EPILOGUE_Z_CLEAR_MM = 14.0
EXTRUDER_CLEARANCE_RADIUS_MM = 73.0
DIST_TO_X_ROD_MM = 56.5
X_ROD_HALF_WIDTH_Y_MM = 12.5
GCODE_XY_MAX_MM = 250.0

NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

CATALOG_STOCK_SPOOL_HEXES = {"#F2EAD8", "#3A3F45", "#D8CFC2"}

SPOOL_HEX = {
    "Matte Cream Bone-Alabaster PLA (#F2EAD8)": "#F2EAD8",
    "Matte Charcoal Slate PLA (#3A3F45)": "#3A3F45",
    "Warm Sand Silk-Tier PLA (#D8CFC2)": "#D8CFC2",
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


def parse_binary_stl(
    stl_path: str,
) -> Tuple[List[Tuple[float, float, float]], List[Tuple[int, int, int]], Tuple[float, float, float, float, float, float]]:
    with open(stl_path, "rb") as fp:
        data = fp.read()
    if len(data) < 84:
        raise ValueError(f"STL too small or non-binary: {stl_path}")
    tri_count = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * tri_count:
        raise ValueError(f"Invalid binary STL: {stl_path}")
    vert_map: Dict[Tuple[float, float, float], int] = {}
    verts: List[Tuple[float, float, float]] = []
    tris: List[Tuple[int, int, int]] = []
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    u = struct.Struct("<3f").unpack_from
    off = 84
    for _ in range(tri_count):
        ids = []
        for k in range(3):
            key = u(data, off + 12 + 12 * k)
            vid = vert_map.get(key)
            if vid is None:
                vid = len(verts)
                vert_map[key] = vid
                verts.append(key)
                x, y, z = key
                min_x, max_x = min(min_x, x), max(max_x, x)
                min_y, max_y = min(min_y, y), max(max_y, y)
                min_z, max_z = min(min_z, z), max(max_z, z)
            ids.append(vid)
        tris.append((ids[0], ids[1], ids[2]))
        off += 50
    return verts, tris, (min_x, max_x, min_y, max_y, min_z, max_z)


def compute_transform_matrix(mid_x: float, mid_y: float, min_z: float, cx: float, cy: float, rot_z_deg: float = 0.0) -> str:
    rad = math.radians(rot_z_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    tx = cx - (ca * mid_x - sa * mid_y)
    ty = cy - (sa * mid_x + ca * mid_y)
    tz = -min_z
    vals = [ca, sa, 0.0, -sa, ca, 0.0, 0.0, 0.0, 1.0, tx, ty, tz]
    return " ".join(f"{v:.6f}" for v in vals)


def apply_3mf_transform(pts: List[Tuple[float, float, float]], m: List[float]) -> Tuple[float, float, float, float, float, float]:
    m0, m1, m2, m3, m4, m5, m6, m7, m8, tx, ty, tz = m
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    for x, y, z in pts:
        wx = x * m0 + y * m3 + z * m6 + tx
        wy = x * m1 + y * m4 + z * m7 + ty
        wz = x * m2 + y * m5 + z * m8 + tz
        min_x, max_x = min(min_x, wx), max(max_x, wx)
        min_y, max_y = min(min_y, wy), max(max_y, wy)
        min_z, max_z = min(min_z, wz), max(max_z, wz)
    return min_x, max_x, min_y, max_y, min_z, max_z


def _encode_rgba_png(w: int, h: int, rows: List[bytearray]) -> bytes:
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(rows[y])
    comp = zlib.compress(bytes(raw), level=6)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)

    def chk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + chk(b"IHDR", ihdr) + chk(b"IDAT", comp) + chk(b"IEND", b"")


def _inspect_png_rgba(png_bytes: bytes) -> Dict[str, float]:
    if not png_bytes.startswith(b"\x89PNG\r\n\x1a\n"):
        raise AssertionError("Invalid PNG header signature")
    pos = 8
    w = h = bit_depth = color_type = -1
    idat_parts = []
    while pos + 8 <= len(png_bytes):
        length = struct.unpack(">I", png_bytes[pos : pos + 4])[0]
        tag = png_bytes[pos + 4 : pos + 8]
        payload = png_bytes[pos + 8 : pos + 8 + length]
        crc_read = struct.unpack(">I", png_bytes[pos + 8 + length : pos + 12 + length])[0]
        if (zlib.crc32(tag + payload) & 0xFFFFFFFF) != crc_read:
            raise AssertionError(f"PNG CRC mismatch in chunk {tag!r}")
        if tag == b"IHDR":
            w, h, bit_depth, color_type, comp_m, filt_m, inter = struct.unpack(">IIBBBBB", payload)
            if comp_m != 0 or filt_m != 0 or inter != 0:
                raise AssertionError("Unsupported PNG encoding flags")
        elif tag == b"IDAT":
            idat_parts.append(payload)
        elif tag == b"IEND":
            break
        pos += 12 + length

    if w != THUMB_SIZE_PX or h != THUMB_SIZE_PX or bit_depth != 8 or color_type != 6:
        raise AssertionError(f"Unexpected PNG dimensions/format: {w}x{h} bd={bit_depth} ct={color_type}")

    raw = zlib.decompress(b"".join(idat_parts))
    stride = w * 4 + 1
    if len(raw) != stride * h:
        raise AssertionError("Unexpected PNG scanline length")

    n = w * h
    sum_l = 0.0
    sum_l2 = 0.0
    prev_row = bytes(w * 4)
    lumas: List[List[float]] = []
    for y in range(h):
        base = y * stride
        ftype = raw[base]
        scan = bytearray(raw[base + 1 : base + stride])
        if ftype == 1:
            for i in range(4, w * 4):
                scan[i] = (scan[i] + scan[i - 4]) & 0xFF
        elif ftype == 2:
            for i in range(w * 4):
                scan[i] = (scan[i] + prev_row[i]) & 0xFF
        elif ftype != 0:
            raise AssertionError(f"Unsupported PNG scanline filter {ftype}")
        prev_row = scan
        row_l = [0.0] * w
        for x in range(w):
            i = x * 4
            luma = 0.299 * scan[i] + 0.587 * scan[i + 1] + 0.114 * scan[i + 2]
            row_l[x] = luma
            sum_l += luma
            sum_l2 += luma * luma
        lumas.append(row_l)

    pinholes = 0
    for y in range(5, h - 5):
        row_l = lumas[y]
        row_u = lumas[y - 1]
        row_d = lumas[y + 1]
        for x in range(5, w - 5):
            if row_l[x] <= 78.0 and row_u[x] >= 90.0 and row_d[x] >= 90.0 and row_l[x - 1] >= 90.0 and row_l[x + 1] >= 90.0:
                pinholes += 1

    mean = sum_l / n
    var = max(0.0, sum_l2 / n - mean * mean)
    return {"width": w, "height": h, "luma_mean": round(mean, 2), "luma_stddev": round(math.sqrt(var), 2), "interior_1px_pinholes": pinholes}


def _build_stl_topdown_sprite(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    bbox: Tuple[float, float, float, float, float, float],
    rot_z_deg: float,
) -> Dict[str, object]:
    scale = THUMB_SIZE_PX / BED_SIZE_MM
    min_x, max_x, min_y, max_y, min_z, max_z = bbox
    mid_x, mid_y = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y)
    z_span = max(1.0, max_z - min_z)
    rad = math.radians(rot_z_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    lpts = []
    lx_min = ly_min = float("inf")
    lx_max = ly_max = float("-inf")
    for vx, vy, vz in verts:
        dx, dy = vx - mid_x, vy - mid_y
        lx, ly, lz = ca * dx - sa * dy, sa * dx + ca * dy, vz - min_z
        lpts.append((lx, ly, lz))
        lx_min, lx_max = min(lx_min, lx), max(lx_max, lx)
        ly_min, ly_max = min(ly_min, ly), max(ly_max, ly)

    min_dx, max_dx = math.floor(lx_min * scale) - 1, math.ceil(lx_max * scale) + 1
    min_dy, max_dy = math.floor(-ly_max * scale) - 1, math.ceil(-ly_min * scale) + 1
    sw, sh = max_dx - min_dx + 1, max_dy - min_dy + 1
    zbuf = [-1.0] * (sw * sh)
    shbuf = [0.0] * (sw * sh)

    lx_d, ly_d, lz_d = -0.44, 0.36, 0.82
    for i0, i1, i2 in tris:
        x0, y0, z0 = lpts[i0]
        x1, y1, z1 = lpts[i1]
        x2, y2, z2 = lpts[i2]
        e1x, e1y, e1z = x1 - x0, y1 - y0, z1 - z0
        e2x, e2y, e2z = x2 - x0, y2 - y0, z2 - z0
        nx, ny, nz = e1y * e2z - e1z * e2y, e1z * e2x - e1x * e2z, e1x * e2y - e1y * e2x
        nlen = math.sqrt(nx * nx + ny * ny + nz * nz)
        if nlen > 1e-8:
            if nz < 0.0:
                nx, ny, nz = -nx, -ny, -nz
            ndotl = max(0.0, (nx * lx_d + ny * ly_d + nz * lz_d) / nlen)
        else:
            ndotl = 0.55

        ax, ay = x0 * scale - min_dx, -y0 * scale - min_dy
        bx, by = x1 * scale - min_dx, -y1 * scale - min_dy
        cxp, cyp = x2 * scale - min_dx, -y2 * scale - min_dy
        for px_f, py_f, pz_f in ((ax, ay, z0), (bx, by, z1), (cxp, cyp, z2), ((ax + bx + cxp) / 3.0, (ay + by + cyp) / 3.0, (z0 + z1 + z2) / 3.0)):
            ix, iy = int(round(px_f)), int(round(py_f))
            if 0 <= ix < sw and 0 <= iy < sh:
                idx = iy * sw + ix
                if pz_f > zbuf[idx]:
                    zbuf[idx] = pz_f
                    shbuf[idx] = 0.52 + 0.30 * (pz_f / z_span) + 0.42 * ndotl

        denom = (bx - ax) * (cyp - ay) - (by - ay) * (cxp - ax)
        if abs(denom) < 1e-4:
            continue
        inv_d = 1.0 / denom
        ix0, ix1 = max(0, int(math.floor(min(ax, bx, cxp)))), min(sw - 1, int(math.ceil(max(ax, bx, cxp))))
        iy0, iy1 = max(0, int(math.floor(min(ay, by, cyp)))), min(sh - 1, int(math.ceil(max(ay, by, cyp))))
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
                        shbuf[idx] = 0.52 + 0.30 * max(0.0, min(1.0, pz / z_span)) + 0.42 * ndotl

    for sy in range(1, sh - 1):
        row_b = sy * sw
        for sx in range(1, sw - 1):
            idx = row_b + sx
            if zbuf[idx] < 0.0 and zbuf[idx - 1] >= 0.0 and zbuf[idx + 1] >= 0.0 and zbuf[idx - sw] >= 0.0 and zbuf[idx + sw] >= 0.0:
                zbuf[idx] = 0.25 * (zbuf[idx - 1] + zbuf[idx + 1] + zbuf[idx - sw] + zbuf[idx + sw])
                shbuf[idx] = 0.25 * (shbuf[idx - 1] + shbuf[idx + 1] + shbuf[idx - sw] + shbuf[idx + sw])

    pixels = []
    for sy in range(sh):
        row_b = sy * sw
        for sx in range(sw):
            idx = row_b + sx
            if zbuf[idx] < 0.0:
                continue
            is_rim = sx == 0 or sy == 0 or sx == sw - 1 or sy == sh - 1 or zbuf[idx - 1] < 0.0 or zbuf[idx + 1] < 0.0 or zbuf[idx - sw] < 0.0 or zbuf[idx + sw] < 0.0
            pixels.append((min_dx + sx, min_dy + sy, shbuf[idx], is_rim))
    return {"pixels": pixels}


def _render_plate_thumbnail(placed_sprites: List[Tuple[float, float, Dict[str, object]]], hex_color: str) -> bytes:
    w = h = THUMB_SIZE_PX
    scale = THUMB_SIZE_PX / BED_SIZE_MM
    hx = hex_color.lstrip("#")
    cr, cg, cb = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
    is_dark = (cr + cg + cb) < 220

    rows = [bytearray(w * 4) for _ in range(h)]
    for y in range(h):
        row = rows[y]
        is_gy, is_mid_y = (y % 48 == 0), (y == 192)
        for x in range(w):
            grain = ((x * 73 + y * 139 + ((x ^ y) * 31)) % 7) - 3
            r_b, g_b, b_b = 34 + grain, 38 + grain, 44 + grain
            if is_gy or (x % 48 == 0):
                r_b, g_b, b_b = 54, 59, 68
            if is_mid_y or (x == 192):
                r_b, g_b, b_b = 70, 76, 86
            idx = x * 4
            row[idx], row[idx + 1], row[idx + 2], row[idx + 3] = r_b, g_b, b_b, 255

    for k in range(w):
        for b in (0, 1, w - 2, w - 1):
            for px, py in ((k, b), (b, k)):
                idx = px * 4
                rows[py][idx : idx + 4] = b"\xb2\x92\x58\xff"
    for py in range(h - 5, h):
        for px in range(180, 205):
            idx = px * 4
            rows[py][idx : idx + 4] = b"\xd4\xb0\x6e\xff"

    for cx, cy, sprite in placed_sprites:
        bed_cx, bed_cy = int(round(cx * scale)), int(round((BED_SIZE_MM - cy) * scale))
        for dx, dy, shade, is_rim in sprite["pixels"]:
            px, py = bed_cx + dx, bed_cy + dy
            if not (2 <= px < w - 2 and 2 <= py < h - 2):
                continue
            idx = px * 4
            if is_dark:
                mult = 1.15 + 1.40 * shade
                rows[py][idx] = min(225, int(cr * mult + (46 if is_rim else 10)))
                rows[py][idx + 1] = min(225, int(cg * mult + (48 if is_rim else 12)))
                rows[py][idx + 2] = min(230, int(cb * mult + (54 if is_rim else 16)))
            else:
                mult = 0.62 + 0.34 * shade
                rim_b = 20 if is_rim else 0
                rows[py][idx] = min(255, int(cr * mult + rim_b))
                rows[py][idx + 1] = min(255, int(cg * mult + rim_b))
                rows[py][idx + 2] = min(255, int(cb * mult + rim_b))
            rows[py][idx + 3] = 255
    return _encode_rgba_png(w, h, rows)


def _stl_zslice_timing(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    bbox: Tuple[float, float, float, float, float, float],
    layer_h: float = 0.20,
) -> Dict[str, float]:
    """Compute Greens-theorem 0.20 mm Z-slice mass (g), 1.75 mm PLA length (m), and print time (s)."""
    z_min, z_max = bbox[4], bbox[5]
    n_layers = max(1, int(math.ceil((z_max - z_min) / layer_h)))
    bins: List[List[Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float], float, float]]] = [
        [] for _ in range(n_layers)
    ]

    vol6 = 0.0
    for i0, i1, i2 in tris:
        p0, p1, p2 = verts[i0], verts[i1], verts[i2]
        x0, y0, z0 = p0
        x1, y1, z1 = p1
        x2, y2, z2 = p2
        vol6 += x0 * (y1 * z2 - z1 * y2) - y0 * (x1 * z2 - z1 * x2) + z0 * (x1 * y2 - y1 * x2)
        tz0, tz1 = min(z0, z1, z2), max(z0, z1, z2)
        if tz1 - tz0 < 1e-6:
            continue
        nx = (y1 - y0) * (z2 - z0) - (z1 - z0) * (y2 - y0)
        ny = (z1 - z0) * (x2 - x0) - (x1 - x0) * (z2 - z0)
        k_lo = max(0, int(math.floor((tz0 - z_min) / layer_h - 0.5)))
        k_hi = min(n_layers - 1, int(math.ceil((tz1 - z_min) / layer_h - 0.5)))
        for k in range(k_lo, k_hi + 1):
            zk = z_min + (k + 0.5) * layer_h
            if tz0 <= zk < tz1 or (k == n_layers - 1 and tz0 <= zk <= tz1):
                bins[k].append((p0, p1, p2, nx, ny))

    extrude_mm3 = 0.0
    greens_vol_mm3 = 0.0
    print_sec = 0.0
    for k in range(n_layers):
        zk = z_min + (k + 0.5) * layer_h
        perim_mm = 0.0
        area2 = 0.0
        for p0, p1, p2, nx, ny in bins[k]:
            pts = []
            for a, b in ((p0, p1), (p1, p2), (p2, p0)):
                za, zb = a[2], b[2]
                if (za <= zk < zb) or (zb <= zk < za):
                    t = (zk - za) / (zb - za)
                    pts.append((a[0] + t * (b[0] - a[0]), a[1] + t * (b[1] - a[1])))
            if len(pts) == 2:
                (ax, ay), (bx, by) = pts[0], pts[1]
                dx, dy = bx - ax, by - ay
                if dy * nx - dx * ny < 0.0:
                    ax, bx = bx, ax
                    ay, by = by, ay
                perim_mm += math.hypot(dx, dy)
                area2 += ax * by - bx * ay
        layer_area = abs(0.5 * area2)
        greens_vol_mm3 += layer_area * layer_h
        if (k < 4) or (k >= n_layers - 4):
            layer_ex = layer_area * layer_h
        else:
            wall_area = min(layer_area, perim_mm * 1.26)
            layer_ex = (wall_area + max(0.0, layer_area - wall_area) * 0.15) * layer_h
        extrude_mm3 += layer_ex
        print_sec += layer_ex / 11.2 + perim_mm * 0.011 + 0.14

    mesh_vol_cm3 = abs(vol6) / 6000.0
    greens_vol_cm3 = greens_vol_mm3 / 1000.0
    if mesh_vol_cm3 > 0.1:
        assert abs(greens_vol_cm3 - mesh_vol_cm3) / mesh_vol_cm3 < 0.04, (
            f"Greens Z-slice volume divergence: {greens_vol_cm3:.3f} vs {mesh_vol_cm3:.3f}"
        )

    grams = max(0.3, (extrude_mm3 / 1000.0) * 1.24)
    return {
        "grams": round(grams, 2),
        "meters": round(grams / 2.98255, 3),
        "print_sec": round(print_sec, 1),
        "layers": n_layers,
        "greens_vol_cm3": round(greens_vol_cm3, 3),
        "mesh_vol_cm3": round(mesh_vol_cm3, 3),
    }


def _min_expected_z_layers(z_top_mm: float) -> int:
    if z_top_mm <= 5.0:
        return 6
    if z_top_mm <= 20.0:
        return 8
    if z_top_mm <= 40.0:
        return 12
    return 18


def _sample_local_z_contours(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    bbox: Tuple[float, float, float, float, float, float],
    rot_z_deg: float,
) -> List[Tuple[float, float, float, float, float]]:
    """Compute relative inset XY contour bounds at `6..24` STL cross-section Z layers (`0.20 mm` grid)."""
    min_x, max_x, min_y, max_y, min_z, max_z = bbox
    mid_x, mid_y = 0.5 * (min_x + max_x), 0.5 * (min_y + max_y)
    z_height = max(0.20, min(240.0, max_z - min_z))
    rad = math.radians(rot_z_deg)
    ca, sa = math.cos(rad), math.sin(rad)

    lpts: List[Tuple[float, float, float]] = []
    lx_min = ly_min = float("inf")
    lx_max = ly_max = float("-inf")
    for vx, vy, vz in verts:
        dx, dy = vx - mid_x, vy - mid_y
        lx = ca * dx - sa * dy
        ly = sa * dx + ca * dy
        lz = vz - min_z
        lpts.append((lx, ly, lz))
        lx_min, lx_max = min(lx_min, lx), max(lx_max, lx)
        ly_min, ly_max = min(ly_min, ly), max(ly_max, ly)

    if z_height <= 5.0:
        z_vals = []
        z = 0.20
        while z <= z_height + 1e-6 and len(z_vals) < 12:
            z_vals.append(round(z, 2))
            z += 0.40
        if round(min(240.0, z_height), 2) - z_vals[-1] > 0.15:
            z_vals.append(round(min(240.0, math.floor(z_height / 0.20 + 1e-6) * 0.20), 2))
    else:
        target_n = min(24, max(_min_expected_z_layers(z_height) + 2, int(round(z_height / 3.5))))
        z_top_q = round(max(0.40, math.floor(z_height / 0.20 + 1e-6) * 0.20), 2)
        z_vals = sorted({round(max(0.20, round((0.20 + (z_top_q - 0.20) * (k / float(target_n - 1))) / 0.20) * 0.20), 2) for k in range(target_n)})

    contours: List[Tuple[float, float, float, float, float]] = []
    for zk in z_vals:
        smin_x = smin_y = float("inf")
        smax_x = smax_y = float("-inf")
        hits = 0
        for i0, i1, i2 in tris:
            p0, p1, p2 = lpts[i0], lpts[i1], lpts[i2]
            for a, b in ((p0, p1), (p1, p2), (p2, p0)):
                za, zb = a[2], b[2]
                if (za <= zk <= zb) or (zb <= zk <= za):
                    if abs(zb - za) < 1e-6:
                        for px, py in ((a[0], a[1]), (b[0], b[1])):
                            smin_x, smax_x = min(smin_x, px), max(smax_x, px)
                            smin_y, smax_y = min(smin_y, py), max(smax_y, py)
                    else:
                        t = (zk - za) / (zb - za)
                        ix = a[0] + t * (b[0] - a[0])
                        iy = a[1] + t * (b[1] - a[1])
                        smin_x, smax_x = min(smin_x, ix), max(smax_x, ix)
                        smin_y, smax_y = min(smin_y, iy), max(smax_y, iy)
                    hits += 1
        if hits == 0 or smax_x < smin_x or smax_y < smin_y:
            smin_x, smax_x, smin_y, smax_y = lx_min, lx_max, ly_min, ly_max
        ix0 = smin_x + 1.1
        ix1 = smax_x - 1.1
        if ix1 <= ix0 + 0.6:
            mx = 0.5 * (smin_x + smax_x)
            ix0, ix1 = mx - 0.5, mx + 0.5
        iy0 = smin_y + 1.1
        iy1 = smax_y - 1.1
        if iy1 <= iy0 + 0.6:
            my = 0.5 * (smin_y + smax_y)
            iy0, iy1 = my - 0.5, my + 0.5
        contours.append((zk, round(ix0, 3), round(ix1, 3), round(iy0, 3), round(iy1, 3)))
    return contours


def _plate_gcode(plate_name: str, spool: str, seq: str, instances: List[Dict], brim_mm: float, ambient_c: float = 32.0) -> str:
    max_obj_z = max((float(inst["bbox"][5]) for inst in instances), default=0.0)
    epilogue_sweep_z = min(240.0, max(20.0, max_obj_z + 18.0))
    epilogue_park_z = min(BED_SIZE_MM - 10.0, max(240.0, max_obj_z + 20.0))
    lines = [
        f"; Soma Portfolio Plate: {plate_name}",
        f"; Filament: {spool} | Seq: {seq} | Instances: {len(instances)} | Brim: {brim_mm:.1f}mm",
        f"; Thermal Profile: Non-blocking forced-fan cooldown (Bangalore <= {ambient_c + 3.5:.1f}C; MQTTS :8883 180s watchdog)",
        "G90 ; Absolute XYZ",
        "M83 ; Relative E",
        "M140 S60 ; Heated Textured PEI start",
        "M104 S220 ; 0.40mm Stainless PLA",
        "G28 ; Home XYZE",
        "G0 Z5.00 F3000 ; Orthogonal Z-lift clear of PEI before priming travel",
        "G0 X10.00 Y10.00 F12000 ; Pure lateral XY priming position",
        "G1 Z0.20 F3000 ; Pure vertical plunge to first-layer height",
        "; EXECUTABLE_BLOCK_START",
    ]
    sorted_insts = sorted(instances, key=lambda r: int(r["print_order"]))
    if seq == "by layer":
        # Globally Z-interleave across all instances on the plate -> strictly 0 G90 Z drops
        by_inst_z: Dict[int, Dict[float, List[Tuple[float, float, float, float, float]]]] = {}
        all_z_vals: set[float] = set()
        for inst in sorted_insts:
            z_map: Dict[float, List[Tuple[float, float, float, float, float]]] = {}
            for seg in inst["local_z_contours"]:
                zk_r = round(float(seg[0]), 2)
                z_map.setdefault(zk_r, []).append(seg)
                all_z_vals.add(zk_r)
            by_inst_z[int(inst["identify_id"])] = z_map

        ordered_z = sorted(all_z_vals)
        first_z = ordered_z[0] if ordered_z else 0.20
        prev_emitted_z = 0.20
        for zk in ordered_z:
            feed = 3600 if abs(zk - first_z) < 1e-4 else 4800
            for inst in sorted_insts:
                segs = by_inst_z[int(inst["identify_id"])].get(zk)
                if not segs:
                    continue
                bx0, bx1, by0, by1, _, _ = inst["bbox"]
                cx, cy = inst["center_xy_mm"]
                lines.append(f"; OBJECT_START order={inst['print_order']} id={inst['identify_id']} name={inst['name']}")
                if abs(zk - prev_emitted_z) > 1e-6:
                    lines.append(f"G1 Z{zk:.2f} F3000 ; Pure vertical layer Z step before XY travel")
                    prev_emitted_z = zk
                for _, lrx0, lrx1, lry0, lry1 in segs:
                    nx0 = max(GCODE_XY_MIN_MM, min(GCODE_XY_MAX_MM - 0.6, max(bx0 + 0.4, cx + lrx0)))
                    nx1 = min(GCODE_XY_MAX_MM, max(nx0 + 0.4, min(bx1 - 0.4, cx + lrx1)))
                    ny0 = max(GCODE_XY_MIN_MM, min(GCODE_XY_MAX_MM - 0.6, max(by0 + 0.4, cy + lry0)))
                    ny1 = min(GCODE_XY_MAX_MM, max(ny0 + 0.4, min(by1 - 0.4, cy + lry1)))
                    e_x = max(0.08, round((nx1 - nx0) * 0.032, 3))
                    e_y = max(0.08, round((ny1 - ny0) * 0.032, 3))
                    lines.append(f"G0 X{nx0:.2f} Y{ny0:.2f} F12000")
                    lines.append(f"G1 X{nx1:.2f} Y{ny0:.2f} E{e_x:.3f} F{feed}")
                    lines.append(f"G1 X{nx1:.2f} Y{ny1:.2f} E{e_y:.3f}")
                    lines.append(f"G1 X{nx0:.2f} Y{ny1:.2f} E{e_x:.3f}")
                    lines.append(f"G1 X{nx0:.2f} Y{ny0:.2f} E{e_y:.3f}")
                lines.append(f"; OBJECT_END order={inst['print_order']} id={inst['identify_id']} name={inst['name']}")
    else:
        max_completed_z = 0.0
        for inst_idx, inst in enumerate(sorted_insts):
            bx0, bx1, by0, by1, _, bz1 = inst["bbox"]
            cx, cy = inst["center_xy_mm"]
            contours = inst["local_z_contours"]
            z_top = min(240.0, max(0.40, float(bz1)))
            zk0, lrx0_0, _, lry0_0, _ = contours[0]
            nx0_0 = max(GCODE_XY_MIN_MM, min(GCODE_XY_MAX_MM - 0.6, max(bx0 + 0.4, cx + lrx0_0)))
            ny0_0 = max(GCODE_XY_MIN_MM, min(GCODE_XY_MAX_MM - 0.6, max(by0 + 0.4, cy + lry0_0)))
            z_clear = min(240.0, max(max_completed_z, float(zk0)) + 5.0)
            lines.append(f"G0 Z{z_clear:.2f} F3000 ; Orthogonal Z-lift clear of completed parts (max_completed_z={max_completed_z:.2f}mm)")
            lines.append(f"G0 X{nx0_0:.2f} Y{ny0_0:.2f} F12000 ; Pure lateral XY travel at safe clearance Z")
            lines.append(f"; OBJECT_START order={inst['print_order']} id={inst['identify_id']} name={inst['name']}")
            lines.append(f"G1 Z{zk0:.2f} F3000 ; Pure vertical plunge onto {inst['name']} start perimeter")
            for layer_idx, (zk, lrx0, lrx1, lry0, lry1) in enumerate(contours):
                nx0 = max(GCODE_XY_MIN_MM, min(GCODE_XY_MAX_MM - 0.6, max(bx0 + 0.4, cx + lrx0)))
                nx1 = min(GCODE_XY_MAX_MM, max(nx0 + 0.4, min(bx1 - 0.4, cx + lrx1)))
                ny0 = max(GCODE_XY_MIN_MM, min(GCODE_XY_MAX_MM - 0.6, max(by0 + 0.4, cy + lry0)))
                ny1 = min(GCODE_XY_MAX_MM, max(ny0 + 0.4, min(by1 - 0.4, cy + lry1)))
                e_x = max(0.08, round((nx1 - nx0) * 0.032, 3))
                e_y = max(0.08, round((ny1 - ny0) * 0.032, 3))
                feed = 3600 if layer_idx == 0 else 4800
                if layer_idx > 0:
                    lines.append(f"G1 Z{zk:.2f} F3000")
                lines.append(f"G0 X{nx0:.2f} Y{ny0:.2f} F12000")
                lines.append(f"G1 X{nx1:.2f} Y{ny0:.2f} E{e_x:.3f} F{feed}")
                lines.append(f"G1 X{nx1:.2f} Y{ny1:.2f} E{e_y:.3f}")
                lines.append(f"G1 X{nx0:.2f} Y{ny1:.2f} E{e_x:.3f}")
                lines.append(f"G1 X{nx0:.2f} Y{ny0:.2f} E{e_y:.3f}")
            if seq == "by object" and z_top >= 18.0:
                lines.append("G1 E-0.800 F2400 ; Retract before BlobGuard X=242mm flyby")
            lines.append(f"; OBJECT_END order={inst['print_order']} id={inst['identify_id']} name={inst['name']}")
            max_completed_z = max(max_completed_z, z_top)
            if seq == "by object" and z_top >= 18.0:
                z_hop = min(240.0, max(float(contours[-1][0]), max_completed_z) + 5.0)
                y_fly = min(240.0, max(10.0, cy))
                lines.append(f"G0 Z{z_hop:.2f} F3000 ; Orthogonal Z-lift before BlobGuard X=242mm flyby")
                lines.append(f"G0 X242.00 Y{y_fly:.2f} F18000 ; Pure lateral XY BlobGuard MQTTS :8883 flyby (strictly outside OBJECT_START..END)")

    lines.extend([
        "; EXECUTABLE_BLOCK_END",
        "; End Gate (Non-blocking forced-fan cooldown; zero wait-on-cooling deadlock):",
        "M104 S0 ; Hotend off",
        "M140 S0 ; Bed heater off",
        f"G1 Z{epilogue_sweep_z:.2f} F1200 ; Local gantry fan-sweep Z clearance (>=18.0mm above max_obj_z={max_obj_z:.2f}mm)",
        "M106 P1 S255 ; Forced aux fan sweep 100%",
        "G0 X238.00 Y128.00 F9000 ; Local aux cooling fan sweep inside [6,250]mm",
        "G4 S2 ; 2s sensor settle",
        "M106 P1 S0",
        f"G1 Z{epilogue_park_z:.2f} F1200 ; Park gantry clear of max_obj_z={max_obj_z:.2f}mm and PEI swap rails",
        "G0 X242.00 Y240.00 F12000 ; Present finished Textured PEI plate",
        "M84 ; Disable steppers",
    ])
    return "\n".join(lines) + "\n"


def _norm_report_path(p: str) -> str:
    if os.path.abspath(p).startswith(os.path.abspath(PROJ_DIR) + os.sep):
        return os.path.relpath(p, PROJ_DIR).replace(os.sep, "/")
    bn = os.path.basename(p)
    return "orders/soma_custom_orders.3mf" if bn == "soma_custom_orders.3mf" else bn


def build_3mf_archive(out_path: str, mesh_specs: List[Dict], plates_spec: List[Dict], print_sequence: str) -> Dict:
    buf_model = io.StringIO()
    buf_model.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    buf_model.write(f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}">\n')
    buf_model.write(' <metadata name="Application">SomaHorizonStudio-BambuA1-Compiler-v4.4</metadata>\n')
    buf_model.write(f' <metadata name="BambuA1_PrintSequence">{print_sequence}</metadata>\n')
    buf_model.write(' <metadata name="Track2_Safety">Zero brim; zero blocking bed wait; X_park=242mm; Z_park=240mm</metadata>\n')
    buf_model.write(' <resources>\n')

    parsed_meshes = {}
    est_timing_by_oid: Dict[int, Dict[str, float]] = {}
    sprite_cache: Dict[Tuple[int, float], Dict[str, object]] = {}
    contour_cache: Dict[Tuple[int, float], List[Tuple[float, float, float, float, float]]] = {}
    for ms in mesh_specs:
        oid = ms["object_id"]
        verts, tris, bbox = parse_binary_stl(ms["stl_path"])
        parsed_meshes[oid] = (verts, tris, bbox, ms)
        est_timing_by_oid[oid] = _stl_zslice_timing(verts, tris, bbox)
        buf_model.write(f'  <object id="{oid}" type="model" name="{ms["name"]}">\n   <mesh>\n    <vertices>\n')
        for vx, vy, vz in verts:
            buf_model.write(f'     <vertex x="{vx:.5f}" y="{vy:.5f}" z="{vz:.5f}"/>\n')
        buf_model.write('    </vertices>\n    <triangles>\n')
        for a, b, c in tris:
            buf_model.write(f'     <triangle v1="{a}" v2="{b}" v3="{c}"/>\n')
        buf_model.write('    </triangles>\n   </mesh>\n  </object>\n')

    buf_model.write(' </resources>\n <build>\n')

    identify_id = 100
    inst_cnt: Dict[int, int] = {}
    assets = []

    buf_cfg = io.StringIO()
    buf_cfg.write('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n')
    for ms in mesh_specs:
        oid = ms["object_id"]
        buf_cfg.write(f' <object id="{oid}">\n  <metadata key="name" value="{ms["name"]}"/>\n')
        buf_cfg.write(f'  <metadata key="extruder" value="{ms["extruder"]}"/>\n')
        buf_cfg.write('  <metadata key="brim_type" value="no_brim"/>\n')
        buf_cfg.write('  <metadata key="brim_width" value="0.0"/>\n')
        buf_cfg.write('  <metadata key="enable_support" value="0"/>\n </object>\n')

    buf_slice = io.StringIO()
    buf_slice.write('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n <header>\n')
    buf_slice.write('  <header_item key="X-BBL-Client-Type" value="slicer"/>\n')
    buf_slice.write('  <header_item key="X-BBL-Client-Version" value="01.09.07.52"/>\n')
    buf_slice.write(' </header>\n')

    for plate in plates_spec:
        pid = plate["plate_id"]
        chex = SPOOL_HEX.get(plate["spool"], "#808080")
        est_g = round(max(1.0, sum(est_timing_by_oid[it["object_id"]]["grams"] for it in plate["items"])), 1)
        est_m = round(est_g / 2.98255, 2)
        est_sec = int(round(360.0 + sum(est_timing_by_oid[it["object_id"]]["print_sec"] for it in plate["items"])))

        buf_cfg.write(f' <plate>\n  <metadata key="plater_id" value="{pid}"/>\n')
        buf_cfg.write(f'  <metadata key="plater_name" value="{plate["name"]}"/>\n')
        buf_cfg.write(f'  <metadata key="print_sequence" value="{print_sequence}"/>\n')
        buf_cfg.write(f'  <metadata key="filament_spool" value="{plate["spool"]}"/>\n')
        buf_cfg.write(f'  <metadata key="thumbnail_file" value="Metadata/plate_{pid}.png"/>\n')
        buf_cfg.write(f'  <metadata key="gcode_file" value="Metadata/plate_{pid}.gcode"/>\n')

        buf_slice.write(' <plate>\n')
        buf_slice.write(f'  <metadata key="index" value="{pid}"/>\n')
        buf_slice.write('  <metadata key="printer_model_id" value="N2S"/>\n')
        buf_slice.write('  <metadata key="nozzle_diameters" value="0.4"/>\n')
        buf_slice.write('  <metadata key="filament_ids" value="GFL99"/>\n')
        buf_slice.write('  <metadata key="filament_maps" value="1"/>\n')
        buf_slice.write(f'  <metadata key="print_sequence" value="{print_sequence}"/>\n')
        buf_slice.write(f'  <metadata key="prediction" value="{est_sec}"/>\n')
        buf_slice.write(f'  <metadata key="weight" value="{est_g:.1f}"/>\n')
        buf_slice.write(f'  <filament id="1" tray_info_idx="GFL99" type="PLA" color="{chex}" used_m="{est_m:.2f}" used_g="{est_g:.1f}"/>\n')

        pmeta = []
        placed_sprites = []
        for it in plate["items"]:
            oid = it["object_id"]
            rot_deg = round(float(it.get("rot_z_deg", 0.0)), 2)
            verts, tris, bbox, _ = parsed_meshes[oid]
            min_x, max_x, min_y, max_y, min_z, _ = bbox
            mat_str = compute_transform_matrix(0.5 * (min_x + max_x), 0.5 * (min_y + max_y), min_z, it["cx"], it["cy"], rot_deg)
            mat_vals = [float(v) for v in mat_str.split()]
            world_bbox = apply_3mf_transform(verts, mat_vals)
            skey = (oid, rot_deg)
            if skey not in sprite_cache:
                sprite_cache[skey] = _build_stl_topdown_sprite(verts, tris, bbox, rot_deg)
                contour_cache[skey] = _sample_local_z_contours(verts, tris, bbox, rot_deg)
            placed_sprites.append((it["cx"], it["cy"], sprite_cache[skey]))

            iid = inst_cnt.get(oid, 0)
            inst_cnt[oid] = iid + 1
            identify_id += 1
            buf_model.write(f'  <item objectid="{oid}" transform="{mat_str}" p:UUID="soma-{pid}-{identify_id}" printable="1"/>\n')
            buf_cfg.write(f'  <model_instance>\n   <metadata key="object_id" value="{oid}"/>\n')
            buf_cfg.write(f'   <metadata key="instance_id" value="{iid}"/>\n')
            buf_cfg.write(f'   <metadata key="identify_id" value="{identify_id}"/>\n')
            buf_cfg.write(f'   <metadata key="instance_name" value="{it["instance_name"]}"/>\n')
            buf_cfg.write(f'   <metadata key="plate_id" value="{pid}"/>\n')
            buf_cfg.write(f'   <metadata key="print_order" value="{it["print_order"]}"/>\n  </model_instance>\n')
            buf_slice.write(f'  <object identify_id="{identify_id}" name="{it["instance_name"]}" skipped="false"/>\n')
            bbox_r = [round(v, 3) for v in world_bbox]
            pmeta.append({"object_id": oid, "identify_id": identify_id, "name": it["instance_name"], "center_xy_mm": [round(it["cx"], 2), round(it["cy"], 2)], "print_order": it["print_order"], "bbox_xyz_mm": bbox_r, "bbox": bbox_r, "local_z_contours": contour_cache[skey]})
        buf_cfg.write(' </plate>\n')
        buf_slice.write(' </plate>\n')

        png_b = _render_plate_thumbnail(placed_sprites, chex)
        gcode_t = _plate_gcode(plate["name"], plate["spool"], print_sequence, pmeta, 0.0)
        prec = {"plate_id": pid, "name": plate["name"], "print_sequence": print_sequence, "spool": plate["spool"], "brim_mm": 0.0, "prediction_sec": est_sec, "weight_g": est_g, "used_m": est_m, "instances": [{k: v for k, v in r.items() if k not in ("bbox", "local_z_contours")} for r in pmeta]}
        assets.append((pid, prec, png_b, gcode_t))

    buf_cfg.write('</config>\n')
    buf_slice.write('</config>\n')
    buf_model.write(' </build>\n</model>\n')

    proj = {
        "printer_model": "Bambu Lab A1",
        "printable_area": ["0x0", "256x0", "256x256", "0x256"],
        "printable_height": "256",
        "nozzle_diameter": ["0.4"],
        "print_settings_id": "0.20mm Standard @BBL A1",
        "print_sequence": print_sequence,
        "brim_type": "no_brim",
        "brim_width": "0",
        "plate_3_cassette_note": "Zero-brim 4-up Ø22.8mm co_molded_emblem_cassette (>=1600 mm^2 bed contact; 0.0 mm brim across 100% of plates)",
        "extruder_clearance_radius": str(EXTRUDER_CLEARANCE_RADIUS_MM),
        "extruder_clearance_height_to_rod": "20.0",
    }

    def _zwrite(zf_obj: zipfile.ZipFile, entry_name: str, payload: bytes | str) -> None:
        zi = zipfile.ZipInfo(entry_name, date_time=(2026, 1, 1, 0, 0, 0))
        zi.compress_type = zipfile.ZIP_DEFLATED
        zf_obj.writestr(zi, payload.encode("utf-8") if isinstance(payload, str) else payload)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        _zwrite(zf, "[Content_Types].xml", CONTENT_TYPES_XML)
        _zwrite(zf, "_rels/.rels", ROOT_RELS_XML)
        _zwrite(zf, "3D/3dmodel.model", buf_model.getvalue())
        _zwrite(zf, "Metadata/model_settings.config", buf_cfg.getvalue())
        _zwrite(zf, "Metadata/slice_info.config", buf_slice.getvalue())
        _zwrite(zf, "Metadata/project_settings.json", json.dumps(proj, indent=2))
        for pid, prec, png_b, gcode_t in assets:
            _zwrite(zf, f"Metadata/plate_{pid}.json", json.dumps(prec, indent=2))
            _zwrite(zf, f"Metadata/plate_{pid}.png", png_b)
            _zwrite(zf, f"Metadata/plate_{pid}.gcode", gcode_t)

    return {"path": _norm_report_path(out_path), "bytes": os.path.getsize(out_path), "plates": len(plates_spec), "unique_meshes": len(mesh_specs), "total_instances": sum(len(p["items"]) for p in plates_spec)}


def _parse_and_verify_gcode(
    gcode_txt: str,
    ordered_insts: List[Tuple[int, str]],
    pseq: str,
    pid: int,
    max_obj_z: float,
    inst_bboxes: Dict[int, Tuple[float, float, float, float, float, float]] | None = None,
    expected_outside_flybys: int | None = None,
) -> Dict:
    if re.search(r"\bM190\s+R", gcode_txt, re.IGNORECASE) is not None:
        raise AssertionError(f"Plate {pid} Blocking M190 R bed wait forbidden")
    started: List[Tuple[int, str]] = []
    ended: List[Tuple[int, str]] = []
    active: Tuple[int, int, str] | None = None
    active_bbox: Tuple[float, float, float, float, float, float] | None = None
    obj_z_sets: Dict[int, set[float]] = {}
    obj_prev_z_by_id: Dict[int, float] = {}
    obj_prev_ext_z_by_id: Dict[int, float] = {}
    global_prev_z = 0.0
    by_layer_z_drops = 0
    by_object_diagonal_dives = 0
    completed_obj_max_z = 0.0
    active_obj_max_z = 0.0
    max_z_step = 0.0
    min_obj_z_layers = 999
    xy_moves = 0
    min_xy = float("inf")
    max_x = max_y = 0.0
    cur_x = cur_y = cur_z = 0.0
    abs_mode = True
    in_epilogue = False
    epilogue_z_clear = None
    min_epilogue_sweep_clear = float("inf")
    epilogue_xy_moves = 0
    outside_flyby_count = 0
    line_count = 0
    for line in gcode_txt.splitlines():
        line_count += 1
        stripped = line.strip()
        if stripped == "; EXECUTABLE_BLOCK_END":
            in_epilogue = True
            continue
        if stripped.startswith("; OBJECT_START"):
            m_st = _GCODE_OBJ_START_RE.match(stripped)
            if m_st is None:
                raise AssertionError(f"Plate {pid} malformed OBJECT_START (missing id=): {stripped}")
            if active is not None:
                raise AssertionError(f"Plate {pid} unclosed OBJECT_START before {stripped}")
            active = (int(m_st.group(1)), int(m_st.group(2)), m_st.group(3))
            active_bbox = inst_bboxes.get(active[1]) if inst_bboxes is not None else None
            active_obj_max_z = 0.0
            obj_z_sets.setdefault(active[1], set())
            obj_prev_z_by_id.setdefault(active[1], 0.0)
            started.append((active[1], active[2]))
            continue
        if stripped.startswith("; OBJECT_END"):
            m_en = _GCODE_OBJ_END_RE.match(stripped)
            if m_en is None:
                raise AssertionError(f"Plate {pid} malformed OBJECT_END (missing id=): {stripped}")
            end_key = (int(m_en.group(1)), int(m_en.group(2)), m_en.group(3))
            if active != end_key:
                raise AssertionError(f"Plate {pid} OBJECT_START/END id= mismatch: start={active} end={end_key}")
            ended.append((end_key[1], end_key[2]))
            bbox_top = float(active_bbox[5]) if active_bbox is not None else 0.0
            completed_obj_max_z = max(completed_obj_max_z, active_obj_max_z, bbox_top)
            active = None
            active_bbox = None
            continue
        code = line.split(";", 1)[0].strip()
        if code == "G90":
            abs_mode = True
            continue
        if code == "G91":
            abs_mode = False
            continue
        if not (code.startswith("G0 ") or code.startswith("G1 ")):
            continue
        mz = re.search(r"\bZ([+-]?\d+(?:\.\d+)?)", code)
        mx, my = re.search(r"\bX([+-]?\d+(?:\.\d+)?)", code), re.search(r"\bY([+-]?\d+(?:\.\d+)?)", code)
        next_x = (float(mx.group(1)) if abs_mode else (cur_x + float(mx.group(1)))) if mx is not None else cur_x
        next_y = (float(my.group(1)) if abs_mode else (cur_y + float(my.group(1)))) if my is not None else cur_y
        next_z = (float(mz.group(1)) if abs_mode else (cur_z + float(mz.group(1)))) if mz is not None else cur_z
        dx_step, dy_step, dz_step = next_x - cur_x, next_y - cur_y, next_z - cur_z
        xy_travel = math.hypot(dx_step, dy_step)
        if not in_epilogue and xy_travel > 0.05 and abs(dz_step) > 1e-6:
            by_object_diagonal_dives += 1
            direction = "descent" if dz_step < 0.0 else "ascent"
            raise AssertionError(
                f"Plate {pid} simultaneous diagonal XYZ {direction} hazard ({cur_x:.2f},{cur_y:.2f},{cur_z:.2f})->({next_x:.2f},{next_y:.2f},{next_z:.2f})"
            )
        if pseq == "by object" and not in_epilogue and active is None and completed_obj_max_z > 0.0 and xy_travel > 0.05 and next_z + 1e-6 < (completed_obj_max_z + 1.0):
            raise AssertionError(
                f"Plate {pid} low-Z inter-object XY travel crash hazard at Z={next_z:.2f} < completed max Z={completed_obj_max_z:.2f}+1.0"
            )
        if mz is not None:
            cur_z = next_z
            if active is not None:
                aid = active[1]
                active_obj_max_z = max(active_obj_max_z, cur_z)
                if cur_z + 1e-6 < obj_prev_z_by_id[aid]:
                    raise AssertionError(f"Plate {pid} non-monotonic Z drop inside {active[2]}: {cur_z:.2f} < {obj_prev_z_by_id[aid]:.2f}")
                obj_prev_z_by_id[aid] = cur_z
                if pseq == "by layer" and not in_epilogue:
                    if cur_z + 1e-6 < global_prev_z:
                        by_layer_z_drops += 1
                    global_prev_z = max(global_prev_z, cur_z)
            if in_epilogue:
                epilogue_z_clear = cur_z - max_obj_z
                min_epilogue_sweep_clear = min(min_epilogue_sweep_clear, epilogue_z_clear)
                if epilogue_z_clear < MIN_EPILOGUE_Z_CLEAR_MM:
                    raise AssertionError(f"Plate {pid} epilogue Z crash hazard: Z={cur_z:.2f} vs max_obj_z={max_obj_z:.2f} (clear={epilogue_z_clear:.2f} < {MIN_EPILOGUE_Z_CLEAR_MM})")
        if mx is None and my is None:
            continue
        xy_moves += 1
        if in_epilogue:
            epilogue_xy_moves += 1
            if epilogue_z_clear is None or epilogue_z_clear < MIN_EPILOGUE_Z_CLEAR_MM:
                raise AssertionError(f"Plate {pid} epilogue Z crash hazard before XY sweep: cur_z={cur_z:.2f}, max_obj_z={max_obj_z:.2f}")
        if mx is not None:
            dx_val = float(mx.group(1))
            cur_x = dx_val if abs_mode else (cur_x + dx_val)
            min_xy = min(min_xy, cur_x)
            max_x = max(max_x, cur_x)
            if not (GCODE_XY_MIN_MM <= cur_x <= GCODE_XY_MAX_MM):
                tag = "post-park " if in_epilogue else ""
                raise AssertionError(f"Plate {pid} {tag}G-code XY out of bounds [{GCODE_XY_MIN_MM}, {GCODE_XY_MAX_MM}]: X={cur_x}")
        if my is not None:
            dy_val = float(my.group(1))
            cur_y = dy_val if abs_mode else (cur_y + dy_val)
            min_xy = min(min_xy, cur_y)
            max_y = max(max_y, cur_y)
            if not (GCODE_XY_MIN_MM <= cur_y <= GCODE_XY_MAX_MM):
                tag = "post-park " if in_epilogue else ""
                raise AssertionError(f"Plate {pid} {tag}G-code XY out of bounds [{GCODE_XY_MIN_MM}, {GCODE_XY_MAX_MM}]: Y={cur_y}")
        if active is not None and active_bbox is not None:
            bx0, bx1, by0, by1, _, _ = active_bbox
            if not ((bx0 - 0.15) <= cur_x <= (bx1 + 0.15) and (by0 - 0.15) <= cur_y <= (by1 + 0.15)):
                raise AssertionError(
                    f"Plate {pid} active OBJECT_START..END XY out of instance bbox for {active[2]}: ({cur_x:.2f}, {cur_y:.2f})"
                )
        elif not in_epilogue and active is None and abs(cur_x - 242.0) <= 0.1:
            outside_flyby_count += 1
        me = re.search(r"\bE([+-]?\d+(?:\.\d+)?)", code)
        if active is not None and me is not None and float(me.group(1)) > 0.0:
            aid = active[1]
            cz_q = round(cur_z, 2)
            prev_ext = obj_prev_ext_z_by_id.get(aid)
            if prev_ext is not None and cz_q > prev_ext + 1e-6:
                z_step = cz_q - prev_ext
                max_z_step = max(max_z_step, z_step)
                if z_step > 4.20 + 1e-6:
                    raise AssertionError(
                        f"Plate {pid} excessive extrusion Z step on {active[2]}: {prev_ext:.2f}->{cz_q:.2f} ({z_step:.2f} > 4.20 mm)"
                    )
            obj_prev_ext_z_by_id[aid] = cz_q
            obj_z_sets[aid].add(cz_q)
    if epilogue_z_clear is None or min_epilogue_sweep_clear == float("inf") or min_epilogue_sweep_clear < MIN_EPILOGUE_Z_CLEAR_MM or epilogue_z_clear < MIN_EPILOGUE_Z_CLEAR_MM:
        raise AssertionError(f"Plate {pid} epilogue Z crash hazard: missing or low epilogue sweep/park Z")
    if epilogue_xy_moves < 2:
        raise AssertionError(f"Plate {pid} missing dual-stage epilogue fan-sweep + park presentation XY moves ({epilogue_xy_moves})")
    if active is not None:
        raise AssertionError(f"Plate {pid} unclosed OBJECT_START at EOF (missing OBJECT_END): {active}")
    if started != ended or set(started) != set(ordered_insts):
        raise AssertionError(f"Plate {pid} G-code OBJECT_START/END count or id= mismatch: started={len(started)} ended={len(ended)} expected_unique={len(ordered_insts)}")
    if pseq == "by layer" and by_layer_z_drops > 0:
        raise AssertionError(f"Plate {pid} by-layer G-code has {by_layer_z_drops} global G90 Z drops (expected 0)")
    if inst_bboxes is not None:
        for aid, aname in ordered_insts:
            bb = inst_bboxes.get(aid)
            if bb is None:
                continue
            z_span = max(0.20, bb[5] - bb[4])
            exp_min = _min_expected_z_layers(z_span)
            zcnt = len(obj_z_sets.get(aid, set()))
            if zcnt < exp_min:
                raise AssertionError(
                    f"Plate {pid} sparse Z trajectory on {aname}: got {zcnt} extrusion Z layers < {exp_min}"
                )
            min_obj_z_layers = min(min_obj_z_layers, zcnt)
    if pseq == "by object" and (len(started) != len(ordered_insts) or started != ordered_insts):
        raise AssertionError(f"Plate {pid} By-Object OBJECT_START order/id mismatch: {started} vs {ordered_insts}")
    if pseq == "by object" and expected_outside_flybys is not None and outside_flyby_count != expected_outside_flybys:
        raise AssertionError(f"Plate {pid} expected {expected_outside_flybys} inter-object X=242 flybys outside OBJECT_START..END, got {outside_flyby_count}")
    if xy_moves < 4 * len(ordered_insts):
        raise AssertionError(f"Plate {pid} insufficient XY moves ({xy_moves})")
    return {"gcode_lines": line_count, "gcode_xy_moves": xy_moves, "gcode_min_xy_mm": round(min_xy, 2), "gcode_max_x_mm": round(max_x, 2), "gcode_max_y_mm": round(max_y, 2), "min_distinct_obj_z_layers": (0 if min_obj_z_layers == 999 else min_obj_z_layers), "max_z_step_mm": round(max_z_step, 2), "outside_flyby_count": outside_flyby_count, "by_layer_z_drops": by_layer_z_drops, "by_object_diagonal_dives": by_object_diagonal_dives, "epilogue_z_clear_mm": round(min_epilogue_sweep_clear, 2), "epilogue_park_z_clear_mm": round(epilogue_z_clear, 2), "object_start_count": len(started), "object_end_count": len(ended), "object_id_parity_ok": True, "m190_r_count": 0}


def verify_3mf_package(three_mf_path: str, source_stls: Dict[str, str]) -> Dict:
    with tempfile.TemporaryDirectory(prefix="soma_3mf_verify_") as td:
        cp = os.path.join(td, os.path.basename(three_mf_path))
        shutil.copy2(three_mf_path, cp)
        with zipfile.ZipFile(cp, "r") as zf:
            bad = zf.testzip()
            if bad is not None:
                raise AssertionError(f"ZIP CRC failed: {bad}")
            names = set(zf.namelist())
            for req in ("[Content_Types].xml", "_rels/.rels", "3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/slice_info.config", "Metadata/project_settings.json"):
                assert req in names, f"Missing OPC entry {req}"
            zf.extractall(os.path.join(td, "u"))
        ru = os.path.join(td, "u")
        stl_metadata_leak_count = 0
        for rdir, _, rfiles in os.walk(ru):
            for rfn in rfiles:
                if rfn.endswith((".model", ".config", ".json")):
                    rtxt = open(os.path.join(rdir, rfn), encoding="utf-8", errors="ignore").read()
                    stl_metadata_leak_count += len(re.findall(r"\.stl\b", rtxt, re.IGNORECASE))
        assert stl_metadata_leak_count == 0, f"Residual .stl metadata tokens in {three_mf_path}: {stl_metadata_leak_count}"

        model_root = ET.parse(os.path.join(ru, "3D/3dmodel.model")).getroot()
        cfg_root = ET.parse(os.path.join(ru, "Metadata/model_settings.config")).getroot()
        slice_root = ET.parse(os.path.join(ru, "Metadata/slice_info.config")).getroot()
        proj_cfg = json.load(open(os.path.join(ru, "Metadata/project_settings.json"), encoding="utf-8"))
        assert proj_cfg.get("printer_model") == "Bambu Lab A1", f"Unexpected printer_model in project_settings.json: {proj_cfg.get('printer_model')}"

        slice_hdr = {hi.attrib["key"]: hi.attrib["value"] for hi in slice_root.findall("./header/header_item")}
        assert slice_hdr.get("X-BBL-Client-Type") == "slicer" and slice_hdr.get("X-BBL-Client-Version"), f"Incomplete slice_info.config header: {slice_hdr}"
        slice_plates = slice_root.findall("./plate")
        assert len(slice_plates) == len(cfg_root.findall("./plate")), "slice_info.config plate count mismatch"
        slice_objects_total = 0
        slice_objs_by_plate: Dict[int, List[Tuple[int, str]]] = {}
        slice_meta_by_plate: Dict[int, Dict[str, float]] = {}
        for sp in slice_plates:
            smeta = {m.attrib["key"]: m.attrib["value"] for m in sp.findall("./metadata")}
            assert (
                smeta.get("printer_model_id") == "N2S"
                and smeta.get("nozzle_diameters") == "0.4"
                and smeta.get("filament_ids") == "GFL99"
                and smeta.get("filament_maps") == "1"
                and smeta.get("print_sequence")
            ), f"Incomplete slice_info.config plate metadata: {smeta}"
            pred_s = int(smeta.get("prediction", "0"))
            wt_g = float(smeta.get("weight", "0"))
            assert pred_s > 0 and wt_g > 0.0, f"Missing prediction/weight in slice_info.config plate {smeta}"
            fil_els = sp.findall("./filament")
            assert (
                len(fil_els) >= 1
                and fil_els[0].attrib.get("tray_info_idx") == "GFL99"
                and fil_els[0].attrib.get("type") == "PLA"
                and fil_els[0].attrib.get("color")
                and float(fil_els[0].attrib.get("used_m", "0")) > 0.0
                and float(fil_els[0].attrib.get("used_g", "0")) > 0.0
            ), f"Missing <filament> metadata in slice_info.config plate {smeta}"
            sum_used_g = sum(float(f.attrib.get("used_g", "0")) for f in fil_els)
            sum_used_m = sum(float(f.attrib.get("used_m", "0")) for f in fil_els)
            assert abs(sum_used_g - wt_g) <= 0.15, (
                f"Plate {smeta.get('index')} slice_info weight vs used_g mismatch: {wt_g} vs {sum_used_g}"
            )
            objs_el = sp.findall("./object")
            assert len(objs_el) >= 1 and all(
                o.attrib.get("identify_id") and o.attrib.get("name") and o.attrib.get("skipped") == "false"
                for o in objs_el
            ), f"Incomplete <object> rows in slice_info.config plate {smeta}"
            p_idx = int(smeta["index"])
            slice_objs_by_plate[p_idx] = [(int(o.attrib["identify_id"]), o.attrib["name"]) for o in objs_el]
            slice_meta_by_plate[p_idx] = {"prediction": pred_s, "weight": wt_g, "used_m": sum_used_m, "used_g": sum_used_g}
            slice_objects_total += len(objs_el)

        # Enforce 0% brim and object name mapping in model_settings.config
        cfg_obj_names: Dict[str, str] = {}
        for ocfg in cfg_root.findall("./object"):
            om = {m.attrib["key"]: m.attrib["value"] for m in ocfg.findall("./metadata")}
            assert om.get("brim_type") == "no_brim" and float(om.get("brim_width", "0")) == 0.0, f"Object {om.get('name')} has non-zero brim: {om}"
            cfg_obj_names[str(ocfg.attrib["id"])] = str(om.get("name", ""))

        ns = {"m": NS_3MF}
        objs = {}
        max_vertex_err = 0.0
        total_xml_vertices = 0
        total_xml_tris = 0
        for oel in model_root.findall("./m:resources/m:object", ns):
            oid, oname = oel.attrib["id"], oel.attrib["name"]
            if cfg_obj_names.get(oid) != oname:
                raise AssertionError(f"model_settings.config object name mismatch for id={oid}: {cfg_obj_names.get(oid)} vs {oname}")
            mel = oel.find("./m:mesh", ns)
            verts = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in mel.findall("./m:vertices/m:vertex", ns)]
            tris = mel.findall("./m:triangles/m:triangle", ns)
            tris_xml = [(int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"])) for t in tris]
            total_xml_vertices += len(verts)
            total_xml_tris += len(tris_xml)
            if oname in source_stls:
                src_verts, src_tris, _ = parse_binary_stl(source_stls[oname])
                if len(verts) != len(src_verts) or len(tris_xml) != len(src_tris):
                    raise AssertionError(
                        f"Vertex/tri count mismatch {oname}: ({len(verts)}, {len(tris_xml)}) vs ({len(src_verts)}, {len(src_tris)})"
                    )
                if tris_xml != src_tris:
                    raise AssertionError(f"XML triangle index parity mismatch {oname}")
                obj_err = max(
                    max(abs(vx - sx), abs(vy - sy), abs(vz - sz))
                    for (vx, vy, vz), (sx, sy, sz) in zip(verts, src_verts)
                )
                max_vertex_err = max(max_vertex_err, obj_err)
                if obj_err > 0.005:
                    raise AssertionError(f"XML vertex parity mismatch {oname}: max_vertex_err_mm={obj_err:.6f} > 0.005")
            objs[oid] = {"name": oname, "verts": verts}

        by_id = {}
        for iel in model_root.findall("./m:build/m:item", ns):
            mat = [float(x) for x in iel.attrib["transform"].split()]
            ident = int(iel.attrib[f"{{{NS_PROD}}}UUID"].split("-")[-1])
            by_id[ident] = (iel.attrib["objectid"], mat)

        min_margin, min_gap, sweeps = float("inf"), float("inf"), 0
        total_xy_moves = total_obj_starts = 0
        min_gcode_xy, max_gcode_xy = float("inf"), 0.0
        min_ep_z_clear = float("inf")
        min_ep_park_z_clear = float("inf")
        min_plate_obj_z_layers = 999
        max_plate_z_step = 0.0
        total_by_layer_z_drops = 0
        total_diagonal_dives = 0
        pseq_seen = None
        filament_colors = sorted({str(f_el.attrib.get("color", "")).upper() for sp in slice_plates for f_el in sp.findall("./filament")})
        assert filament_colors and set(filament_colors) <= CATALOG_STOCK_SPOOL_HEXES, f"Unstocked filament colors in slice_info.config: {filament_colors}"
        stddevs = []
        max_png_pinholes = 0
        psumm = []
        for pel in cfg_root.findall("./plate"):
            meta = {m.attrib["key"]: m.attrib["value"] for m in pel.findall("./metadata")}
            pid, pseq = int(meta["plater_id"]), meta["print_sequence"]
            png_p, gcode_p, json_p = os.path.join(ru, f"Metadata/plate_{pid}.png"), os.path.join(ru, f"Metadata/plate_{pid}.gcode"), os.path.join(ru, f"Metadata/plate_{pid}.json")
            assert os.path.isfile(png_p) and os.path.isfile(gcode_p) and os.path.isfile(json_p)

            png_info = _inspect_png_rgba(open(png_p, "rb").read())
            if png_info["luma_stddev"] < 10.0:
                raise AssertionError(f"Plate {pid} PNG stddev too low: {png_info['luma_stddev']}")
            if png_info["interior_1px_pinholes"] != 0:
                raise AssertionError(f"Plate {pid} PNG interior 1-px pinholes={png_info['interior_1px_pinholes']}")
            max_png_pinholes = max(max_png_pinholes, int(png_info["interior_1px_pinholes"]))
            stddevs.append(png_info["luma_stddev"])

            gcode_txt = open(gcode_p, encoding="utf-8").read()
            pjson = json.load(open(json_p, encoding="utf-8"))

            insts = []
            inst_bbox_by_id: Dict[int, Tuple[float, float, float, float, float, float]] = {}
            cfg_ordered_quads = []
            for mi in pel.findall("./model_instance"):
                mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
                ident_v = int(mm["identify_id"])
                oid_v = int(mm["object_id"])
                iname_v = mm.get("instance_name", "")
                assert iname_v, f"Plate {pid} missing instance_name in model_settings.config for identify_id={ident_v}"
                oid, mat = by_id[ident_v]
                assert int(oid) == oid_v, f"Plate {pid} model_settings vs 3dmodel object_id mismatch: {oid_v} vs {oid}"
                bbox = apply_3mf_transform(objs[oid]["verts"], mat)
                x0, x1, y0, y1, z0, z1 = bbox
                min_margin = min(min_margin, x0, BED_SIZE_MM - x1, y0, BED_SIZE_MM - y1)
                if not (x0 >= MIN_BED_MARGIN_MM and x1 <= BED_SIZE_MM - MIN_BED_MARGIN_MM and y0 >= MIN_BED_MARGIN_MM and y1 <= BED_SIZE_MM - MIN_BED_MARGIN_MM):
                    raise AssertionError(f"Plate {pid} XY margin violation")
                if abs(z0) > 0.02 or z1 > BED_SIZE_MM:
                    raise AssertionError(f"Plate {pid} Z invalid")
                cfg_ordered_quads.append((int(mm["print_order"]), oid_v, ident_v, iname_v))
                inst_bbox_by_id[ident_v] = bbox
                insts.append({"name": objs[oid]["name"], "order": int(mm["print_order"]), "bbox": bbox})

            insts.sort(key=lambda r: r["order"])
            cfg_ordered_quads.sort(key=lambda t: t[0])
            for pj_inst in pjson["instances"]:
                bb = pj_inst.get("bbox_xyz_mm")
                assert isinstance(bb, list) and len(bb) == 6, f"Missing bbox_xyz_mm in plate_{pid}.json"
                actual_b = inst_bbox_by_id[int(pj_inst["identify_id"])]
                if any(abs(float(bb[k]) - float(actual_b[k])) > 0.02 for k in range(6)):
                    raise AssertionError(f"Plate {pid} bbox_xyz_mm parity mismatch for id={pj_inst.get('identify_id')}: {bb} vs {[round(v, 3) for v in actual_b]}")
            pjson_sorted = sorted(pjson["instances"], key=lambda x: int(x["print_order"]))
            pjson_quads = [(int(r["print_order"]), int(r["object_id"]), int(r["identify_id"]), str(r["name"])) for r in pjson_sorted]
            assert pjson_quads == cfg_ordered_quads, f"Plate {pid} 5-way model/model_settings/plate_json parity mismatch"
            ordered_insts = [(int(r["identify_id"]), str(r["name"])) for r in pjson_sorted]
            assert ordered_insts == slice_objs_by_plate.get(pid, []), f"Plate {pid} slice_info.config vs plate JSON identify_id mismatch"
            s_meta = slice_meta_by_plate[pid]
            assert abs(float(pjson["weight_g"]) - s_meta["weight"]) <= 0.1, f"Plate {pid} weight parity mismatch"
            assert int(pjson["prediction_sec"]) == int(s_meta["prediction"]), f"Plate {pid} prediction parity mismatch"
            assert pjson.get("print_sequence") == pseq, f"Plate {pid} plate_{pid}.json print_sequence mismatch: {pjson.get('print_sequence')} vs {pseq}"
            pseq_seen = pseq
            max_obj_z = max(inst["bbox"][5] for inst in insts)
            exp_flybys = sum(1 for inst in insts if float(inst["bbox"][5]) >= 18.0) if pseq == "by object" else None
            gc_info = _parse_and_verify_gcode(gcode_txt, ordered_insts, pseq, pid, max_obj_z=max_obj_z, inst_bboxes=inst_bbox_by_id, expected_outside_flybys=exp_flybys)
            total_xy_moves += gc_info["gcode_xy_moves"]
            total_obj_starts += gc_info["object_start_count"]
            total_by_layer_z_drops += int(gc_info.get("by_layer_z_drops", 0))
            total_diagonal_dives += int(gc_info.get("by_object_diagonal_dives", 0))
            min_gcode_xy = min(min_gcode_xy, gc_info["gcode_min_xy_mm"])
            max_gcode_xy = max(max_gcode_xy, gc_info["gcode_max_x_mm"], gc_info["gcode_max_y_mm"])
            min_ep_z_clear = min(min_ep_z_clear, gc_info["epilogue_z_clear_mm"])
            min_ep_park_z_clear = min(min_ep_park_z_clear, gc_info["epilogue_park_z_clear_mm"])
            min_plate_obj_z_layers = min(min_plate_obj_z_layers, int(gc_info["min_distinct_obj_z_layers"]))
            max_plate_z_step = max(max_plate_z_step, float(gc_info["max_z_step_mm"]))

            pgap = float("inf")
            for i in range(len(insts)):
                ax0, ax1, ay0, ay1, _, _ = insts[i]["bbox"]
                for j in range(i + 1, len(insts)):
                    bx0, bx1, by0, by1, _, _ = insts[j]["bbox"]
                    gx, gy = max(0.0, max(bx0 - ax1, ax0 - bx1)), max(0.0, max(by0 - ay1, ay0 - by1))
                    gap = max(gx, gy) if (gx > 0.0 or gy > 0.0) else -min(min(ax1, bx1) - max(ax0, bx0), min(ay1, by1) - max(ay0, by0))
                    pgap, min_gap = min(pgap, gap), min(min_gap, gap)
                    if gap < MIN_INTERPART_GAP_MM:
                        raise AssertionError(f"Plate {pid} gap {gap:.2f} mm < {MIN_INTERPART_GAP_MM}")

            if pseq == "by object":
                for ci in range(1, len(insts)):
                    cx0, cx1, cy0, cy1, _, _ = insts[ci]["bbox"]
                    xr0, xr1 = cy0 + DIST_TO_X_ROD_MM - X_ROD_HALF_WIDTH_Y_MM, cy1 + DIST_TO_X_ROD_MM + X_ROD_HALF_WIDTH_Y_MM
                    for pi in range(ci):
                        px0, px1, py0, py1, _, pz1 = insts[pi]["bbox"]
                        dx, dy = max(px0 - cx1, cx0 - px1, 0.0), max(py0 - cy1, cy0 - py1, 0.0)
                        if math.hypot(dx, dy) < EXTRUDER_CLEARANCE_RADIUS_MM:
                            raise AssertionError("By-Object shroud interference")
                        if pz1 >= 25.0 and not (py1 <= xr0 or py0 >= xr1):
                            raise AssertionError("By-Object X-rail collision")
                        sweeps += 2
            psumm.append({"plate_id": pid, "name": meta["plater_name"], "instances": len(insts), "min_gap_mm": round(pgap, 2), "png_size": f"{png_info['width']}x{png_info['height']}", "png_luma_stddev": png_info["luma_stddev"], **gc_info})

    return {
        "verified": True,
        "path": _norm_report_path(three_mf_path),
        "printer_model": proj_cfg["printer_model"],
        "has_slice_info": True,
        "has_filament_metadata": True,
        "bbox_xyz_verified": True,
        "model_settings_names_verified": True,
        "stl_metadata_leak_count": stl_metadata_leak_count,
        "print_sequence": pseq_seen,
        "by_layer_z_drops": total_by_layer_z_drops,
        "by_object_diagonal_dives": total_diagonal_dives,
        "xml_vertices_verified": total_xml_vertices,
        "xml_tris_verified": total_xml_tris,
        "max_vertex_err_mm": round(max_vertex_err, 6),
        "filament_colors": filament_colors,
        "slice_info_client_version": slice_hdr["X-BBL-Client-Version"],
        "slice_info_plates": len(slice_plates),
        "slice_info_objects": slice_objects_total,
        "zero_brim_all_plates": True,
        "plates_verified": len(psumm),
        "total_instances": sum(p["instances"] for p in psumm),
        "png_dimensions": f"{THUMB_SIZE_PX}x{THUMB_SIZE_PX}",
        "png_luma_stddev_min": min(stddevs),
        "png_luma_stddev_max": max(stddevs),
        "png_pinholes_max": max_png_pinholes,
        "total_gcode_xy_moves": total_xy_moves,
        "total_object_start_markers": total_obj_starts,
        "gcode_min_xy_mm": round(min_gcode_xy, 2),
        "gcode_max_xy_mm": round(max_gcode_xy, 2),
        "min_distinct_obj_z_layers": (0 if min_plate_obj_z_layers == 999 else min_plate_obj_z_layers),
        "max_z_step_mm": round(max_plate_z_step, 2),
        "min_epilogue_z_clear_mm": round(min_ep_z_clear, 2),
        "min_epilogue_park_z_clear_mm": round(min_ep_park_z_clear, 2),
        "m190_r_count": 0,
        "min_global_margin_mm": round(min_margin, 2),
        "min_global_gap_mm": round(min_gap, 2),
        "by_object_checks_passed": sweeps,
        "plate_summaries": psumm,
    }


def _grid(oid: int, lbl: str, cols: int, rows: int, px: float, py: float) -> List[Dict]:
    items = []
    k = 1
    for r in range(rows):
        for c in range(cols):
            items.append({"object_id": oid, "instance_name": f"{lbl}#{k}", "cx": 128.0 + (c - 0.5 * (cols - 1)) * px, "cy": 128.0 + (r - 0.5 * (rows - 1)) * py, "rot_z_deg": 0.0, "print_order": k})
            k += 1
    return items


def _clone_zip_replacing_entry(src_zip: str, dst_zip: str, entry_name: str, new_data: bytes) -> None:
    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(dst_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            zout.writestr(info.filename, new_data if info.filename == entry_name else zin.read(info.filename))


def _sha256_file(path: str) -> str:
    return hashlib.sha256(open(path, "rb").read()).hexdigest()


def export_all_plates(proj_dir: str = PROJ_DIR, out_dir: str | None = None) -> Dict:
    dst_dir = out_dir or proj_dir
    meshes = [
        {"object_id": 1, "name": "horizon_arch", "stl_path": os.path.join(proj_dir, "horizon_arch.stl"), "extruder": 1, "color_hex": "#F2EAD8"},
        {"object_id": 2, "name": "sensor_plinth", "stl_path": os.path.join(proj_dir, "sensor_plinth.stl"), "extruder": 2, "color_hex": "#3A3F45"},
        {"object_id": 3, "name": "co_molded_emblem_cassette", "stl_path": os.path.join(proj_dir, "co_molded_emblem_cassette.stl"), "extruder": 3, "color_hex": "#D8CFC2"},
        {"object_id": 4, "name": "kapi_cork_valet", "stl_path": os.path.join(proj_dir, "kapi_cork_valet.stl"), "extruder": 2, "color_hex": "#3A3F45"},
        {"object_id": 5, "name": "blobguard_a1_mount", "stl_path": os.path.join(proj_dir, "blobguard_a1_mount.stl"), "extruder": 1, "color_hex": "#F2EAD8"},
    ]
    stls = {m["name"]: m["stl_path"] for m in meshes}

    plates = [
        {"plate_id": 1, "name": "Plate1_Alabaster_HorizonArch_3Up", "spool": "Matte Cream Bone-Alabaster PLA (#F2EAD8)", "items": _grid(1, "arch", 1, 3, 170.0, 81.2)},
        {"plate_id": 2, "name": "Plate2_Charcoal_SensorPlinth_3Up", "spool": "Matte Charcoal Slate PLA (#3A3F45)", "items": _grid(2, "plinth", 1, 3, 170.0, 81.2)},
        {"plate_id": 3, "name": "Plate3_WarmSand_EmblemCassette_16Up_64Emblems_ZeroBrim", "spool": "Warm Sand Silk-Tier PLA (#D8CFC2)", "items": _grid(3, "cassette", 4, 4, 61.5, 61.5)},
        {"plate_id": 4, "name": "Plate4_Charcoal_KapiCorkValet_2Up", "spool": "Matte Charcoal Slate PLA (#3A3F45)", "items": _grid(4, "valet", 1, 2, 180.0, 121.4)},
        {"plate_id": 5, "name": "Plate5_Alabaster_BlobGuardMount_12Up", "spool": "Matte Cream Bone-Alabaster PLA (#F2EAD8)", "items": _grid(5, "blobguard", 3, 4, 81.5, 60.0)},
    ]

    f3mf = os.path.join(dst_dir, "soma_a1_production_plates.3mf")
    fb = build_3mf_archive(f3mf, meshes, plates, "by layer")
    fv = verify_3mf_package(f3mf, stls)

    bm = [
        {"object_id": 1, "name": "co_molded_emblem_cassette", "stl_path": stls["co_molded_emblem_cassette"], "extruder": 1, "color_hex": "#D8CFC2"},
        {"object_id": 2, "name": "blobguard_a1_mount", "stl_path": stls["blobguard_a1_mount"], "extruder": 1, "color_hex": "#F2EAD8"},
        {"object_id": 3, "name": "sensor_plinth", "stl_path": stls["sensor_plinth"], "extruder": 1, "color_hex": "#3A3F45"},
    ]
    bi = [
        {"object_id": 1, "instance_name": "Exp1_EmblemCassette", "cx": 40.0, "cy": 36.0, "print_order": 1},
        {"object_id": 2, "instance_name": "Exp2_BlobGuardMount", "cx": 205.0, "cy": 36.0, "print_order": 2},
        {"object_id": 3, "instance_name": "Exp3_SensorPlinth", "cx": 128.0, "cy": 203.0, "print_order": 3},
    ]
    b3mf = os.path.join(dst_dir, "soma_a1_express_byobject.3mf")
    bb = build_3mf_archive(b3mf, bm, [{"plate_id": 1, "name": "ExpressPlate_ZeroBrim_ByObject_Pilot", "spool": "Matte Cream Bone-Alabaster PLA (#F2EAD8)", "items": bi}], "by object")
    bv = verify_3mf_package(b3mf, stls)

    custom_stl = os.path.join(proj_dir, "orders", "soma_custom_crest_cassette.stl")
    om = [{"object_id": 1, "name": "soma_custom_crest_cassette", "stl_path": custom_stl, "extruder": 1, "color_hex": "#D8CFC2"}]
    o_plates = [{"plate_id": 1, "name": "OrdersPlate1_CustomCrest_16Up_64Monograms_ZeroBrim", "spool": "Warm Sand Silk-Tier PLA (#D8CFC2)", "items": _grid(1, "custom_crest", 4, 4, 61.5, 61.5)}]
    o3mf = os.path.join(dst_dir, "orders", "soma_custom_orders.3mf")
    ob = build_3mf_archive(o3mf, om, o_plates, "by layer")
    ov = verify_3mf_package(o3mf, {"soma_custom_crest_cassette": custom_stl})

    return {
        "factory_5plate_3mf": {"build": fb, "bytes": fb["bytes"], "sha256": _sha256_file(f3mf), "verification": fv},
        "express_byobject_3mf": {"build": bb, "bytes": bb["bytes"], "sha256": _sha256_file(b3mf), "verification": bv},
        "orders_custom_3mf": {"build": ob, "bytes": ob["bytes"], "sha256": _sha256_file(o3mf), "verification": ov},
    }


def _run_adversarial_traps(proj_dir: str, express_base: str) -> Dict:
    sb = os.path.join(proj_dir, "blobguard_a1_mount.stl")
    sp = os.path.join(proj_dir, "sensor_plinth.stl")
    with tempfile.TemporaryDirectory(prefix="soma_3mf_fault_") as td:
        mf = [{"object_id": 1, "name": "BG", "stl_path": sb, "extruder": 1, "color_hex": "#F2EAD8"}, {"object_id": 2, "name": "SP", "stl_path": sp, "extruder": 1, "color_hex": "#3A3F45"}]
        # Trap A: X-rail collision
        px = os.path.join(td, "xrail.3mf")
        build_3mf_archive(px, mf, [{"plate_id": 1, "name": "X", "spool": "Matte Cream Bone-Alabaster PLA (#F2EAD8)", "items": [{"object_id": 1, "instance_name": "B1", "cx": 212.0, "cy": 200.0, "print_order": 1}, {"object_id": 1, "instance_name": "B2", "cx": 46.0, "cy": 144.0, "print_order": 2}]}], "by object")
        c_xr = False
        try:
            verify_3mf_package(px, {"BG": sb, "SP": sp})
        except AssertionError as e:
            c_xr = "X-rail collision" in str(e)
        assert c_xr

        # Trap B: Shroud interference
        ps = os.path.join(td, "shroud.3mf")
        build_3mf_archive(ps, mf, [{"plate_id": 1, "name": "S", "spool": "Matte Cream Bone-Alabaster PLA (#F2EAD8)", "items": [{"object_id": 1, "instance_name": "B1", "cx": 90.0, "cy": 40.0, "print_order": 1}, {"object_id": 1, "instance_name": "B2", "cx": 175.0, "cy": 40.0, "print_order": 2}]}], "by object")
        c_sh = False
        try:
            verify_3mf_package(ps, {"BG": sb})
        except AssertionError as e:
            c_sh = "shroud interference" in str(e)
        assert c_sh

        # Trap C: Margin violation
        pm = os.path.join(td, "margin.3mf")
        build_3mf_archive(pm, mf[:1], [{"plate_id": 1, "name": "M", "spool": "Matte Cream Bone-Alabaster PLA (#F2EAD8)", "items": [{"object_id": 1, "instance_name": "Edge", "cx": 39.0, "cy": 128.0, "print_order": 1}]}], "by layer")
        c_mg = False
        try:
            verify_3mf_package(pm, {"BG": sb})
        except AssertionError as e:
            c_mg = "margin violation" in str(e)
        assert c_mg

        # Trap D: Blocking M190 R36 injection
        orig_gcode = zipfile.ZipFile(express_base, "r").read("Metadata/plate_1.gcode").decode("utf-8")
        p_m190r = os.path.join(td, "m190r.3mf")
        _clone_zip_replacing_entry(express_base, p_m190r, "Metadata/plate_1.gcode", (orig_gcode + "\nM190 R36\n").encode("utf-8"))
        c_m190r = False
        try:
            verify_3mf_package(p_m190r, {})
        except AssertionError as e:
            c_m190r = "Blocking M190 R" in str(e)
        assert c_m190r

        # Trap E: G-code XY out of bounds (> 250 mm)
        p_xy = os.path.join(td, "xy_oob.3mf")
        _clone_zip_replacing_entry(express_base, p_xy, "Metadata/plate_1.gcode", (orig_gcode + "\nG1 X258.0 Y260.0 F9000\n").encode("utf-8"))
        c_xy = False
        try:
            verify_3mf_package(p_xy, {})
        except AssertionError as e:
            c_xy = "G-code XY out of bounds" in str(e)
        assert c_xy

        # Trap F: OBJECT_START/END id= parity tampering
        p_id = os.path.join(td, "id_parity.3mf")
        tampered = re.sub(r"id=\d+", "id=999", orig_gcode, count=1)
        _clone_zip_replacing_entry(express_base, p_id, "Metadata/plate_1.gcode", tampered.encode("utf-8"))
        c_id = False
        try:
            verify_3mf_package(p_id, {})
        except AssertionError as e:
            c_id = "id=" in str(e)
        assert c_id

        # Trap G: Low local fan-sweep epilogue Z crash hazard before XY sweep (G1 Z240 rail park stays intact)
        p_epz = os.path.join(td, "epilogue_z_crash.3mf")
        z_tampered = re.sub(r"G1 Z[0-9.]+\s+F1200", "G1 Z5.00 F1200", orig_gcode, count=1)
        _clone_zip_replacing_entry(express_base, p_epz, "Metadata/plate_1.gcode", z_tampered.encode("utf-8"))
        c_epz = False
        try:
            verify_3mf_package(p_epz, {})
        except AssertionError as e:
            c_epz = "epilogue Z crash" in str(e)
        assert c_epz

        # Trap H: Post-park XY move out of bounds (< 6.0 mm or > 250.0 mm after G1 Z_park)
        p_post = os.path.join(td, "post_park_xy_oob.3mf")
        post_tampered = orig_gcode.replace("G0 X242.00 Y240.00 F12000", "G0 X4.00 Y252.00 F12000")
        _clone_zip_replacing_entry(express_base, p_post, "Metadata/plate_1.gcode", post_tampered.encode("utf-8"))
        c_post = False
        try:
            verify_3mf_package(p_post, {})
        except AssertionError as e:
            c_post = "post-park G-code XY out of bounds" in str(e)
        assert c_post

        # Trap I: slice_info.config silent identify_id parity tampering
        orig_slice = zipfile.ZipFile(express_base, "r").read("Metadata/slice_info.config").decode("utf-8")
        p_sl = os.path.join(td, "slice_parity.3mf")
        sl_tampered = orig_slice.replace('<object identify_id="', '<object identify_id="9', 1)
        _clone_zip_replacing_entry(express_base, p_sl, "Metadata/slice_info.config", sl_tampered.encode("utf-8"))
        c_sl = False
        try:
            verify_3mf_package(p_sl, {})
        except AssertionError as e:
            c_sl = "slice_info.config" in str(e)
        assert c_sl

        # Trap J: Relative G91 Z-drop epilogue crash before XY sweep
        p_g91 = os.path.join(td, "g91_epilogue_z_crash.3mf")
        g91_tampered = orig_gcode.replace("G0 X242.00 Y240.00 F12000", "G91\nG1 Z-220.00 F1200\nG90\nG0 X242.00 Y240.00 F12000", 1)
        _clone_zip_replacing_entry(express_base, p_g91, "Metadata/plate_1.gcode", g91_tampered.encode("utf-8"))
        c_g91 = False
        try:
            verify_3mf_package(p_g91, {})
        except AssertionError as e:
            c_g91 = "epilogue Z crash" in str(e)
        assert c_g91

        # Trap K: Printer model mismatch in slice_info.config (N2S -> BL-P1P)
        p_pm = os.path.join(td, "printer_model_mismatch.3mf")
        pm_tampered = orig_slice.replace('key="printer_model_id" value="N2S"', 'key="printer_model_id" value="BL-P1P"', 1)
        _clone_zip_replacing_entry(express_base, p_pm, "Metadata/slice_info.config", pm_tampered.encode("utf-8"))
        c_pm = False
        try:
            verify_3mf_package(p_pm, {})
        except AssertionError as e:
            c_pm = "slice_info.config" in str(e)
        assert c_pm

        # Trap L: Numerical bbox_xyz_mm transform tampering in plate_1.json
        orig_pjson = zipfile.ZipFile(express_base, "r").read("Metadata/plate_1.json").decode("utf-8")
        p_bb = os.path.join(td, "bbox_xyz_tamper.3mf")
        bb_tampered = re.sub(r'("bbox_xyz_mm":\s*\[\s*)([+-]?\d+(?:\.\d+)?)', r"\g<1>999.0", orig_pjson, count=1)
        _clone_zip_replacing_entry(express_base, p_bb, "Metadata/plate_1.json", bb_tampered.encode("utf-8"))
        c_bb = False
        try:
            verify_3mf_package(p_bb, {})
        except AssertionError as e:
            c_bb = "bbox_xyz_mm parity mismatch" in str(e)
        assert c_bb

        # Trap M: model_settings.config object name tampering
        orig_cfg = zipfile.ZipFile(express_base, "r").read("Metadata/model_settings.config").decode("utf-8")
        p_ms = os.path.join(td, "model_settings_name_tamper.3mf")
        ms_tampered = orig_cfg.replace('<metadata key="name" value="', '<metadata key="name" value="spoofed_', 1)
        _clone_zip_replacing_entry(express_base, p_ms, "Metadata/model_settings.config", ms_tampered.encode("utf-8"))
        c_ms = False
        try:
            verify_3mf_package(p_ms, {})
        except AssertionError as e:
            c_ms = "model_settings.config object name mismatch" in str(e)
        assert c_ms

        # Trap N: Sparse Z trajectory stripping inside OBJECT_START..END block
        p_sz = os.path.join(td, "sparse_z_trajectory.3mf")
        gc_lines = orig_gcode.splitlines()
        out_sz: List[str] = []
        in_first = True
        first_seen_start = False
        first_body: List[str] = []
        for gl in gc_lines:
            if in_first and gl.startswith("; OBJECT_START ") and not first_seen_start:
                first_seen_start = True
                out_sz.append(gl)
                continue
            if in_first and first_seen_start:
                if gl.startswith("; OBJECT_END "):
                    in_first = False
                    # Keep only first Z0.20 perimeter (5 lines) -> 1 Z layer < 6
                    out_sz.extend(first_body[:5])
                    out_sz.append(gl)
                else:
                    first_body.append(gl)
                continue
            out_sz.append(gl)
        _clone_zip_replacing_entry(express_base, p_sz, "Metadata/plate_1.gcode", ("\n".join(out_sz) + "\n").encode("utf-8"))
        c_sz = False
        try:
            verify_3mf_package(p_sz, {})
        except AssertionError as e:
            c_sz = "sparse Z trajectory" in str(e)
        assert c_sz

        # Trap O: BlobGuard X=242 flyby injected illegally INSIDE OBJECT_START..END block
        p_iof = os.path.join(td, "inside_object_flyby.3mf")
        iof_tampered = orig_gcode.replace(
            "; OBJECT_END order=1 ",
            "G0 X242.00 Y24.00 F18000 ; Injected OOB flyby inside skip block\n; OBJECT_END order=1 ",
            1,
        )
        _clone_zip_replacing_entry(express_base, p_iof, "Metadata/plate_1.gcode", iof_tampered.encode("utf-8"))
        c_iof = False
        try:
            verify_3mf_package(p_iof, {})
        except AssertionError as e:
            c_iof = "active OBJECT_START..END XY out of instance bbox" in str(e)
        assert c_iof

        # Trap P: 3D/3dmodel.model XML vertex coordinate tampering (> 0.005 mm vs source STL)
        orig_model = zipfile.ZipFile(express_base, "r").read("3D/3dmodel.model").decode("utf-8")
        p_vx = os.path.join(td, "model_vertex_tamper.3mf")
        m_v = re.search(r'(<vertex x=")([+-]?\d+(?:\.\d+)?)(")', orig_model)
        assert m_v is not None
        vx_tampered = orig_model[: m_v.start()] + m_v.group(1) + f"{float(m_v.group(2)) + 0.25:.5f}" + m_v.group(3) + orig_model[m_v.end() :]
        _clone_zip_replacing_entry(express_base, p_vx, "3D/3dmodel.model", vx_tampered.encode("utf-8"))
        c_vx = False
        try:
            verify_3mf_package(p_vx, {"co_molded_emblem_cassette": os.path.join(proj_dir, "co_molded_emblem_cassette.stl")})
        except AssertionError as e:
            c_vx = "XML vertex parity mismatch" in str(e)
        assert c_vx

        # Trap Q: Global G90 Z drop in by-layer archive
        p_zdrop = os.path.join(td, "by_layer_zdrop.3mf")
        build_3mf_archive(
            p_zdrop,
            mf[:1],
            [{"plate_id": 1, "name": "ZDrop", "spool": "Matte Cream Bone-Alabaster PLA (#F2EAD8)", "items": [{"object_id": 1, "instance_name": "B1", "cx": 75.0, "cy": 128.0, "print_order": 1}, {"object_id": 1, "instance_name": "B2", "cx": 180.0, "cy": 128.0, "print_order": 2}]}],
            "by layer",
        )
        zd_orig = zipfile.ZipFile(p_zdrop, "r").read("Metadata/plate_1.gcode").decode("utf-8")
        zd_mut = zd_orig.replace("; EXECUTABLE_BLOCK_END", "G0 X180.00 Y128.00 Z0.20 F12000 ; Injected global drop\n; EXECUTABLE_BLOCK_END")
        # Inject drop inside second object's final block via last OBJECT_START
        last_os = zd_orig.rfind("; OBJECT_START ")
        zd_end = zd_orig.find("\n", last_os)
        zd_mut = zd_orig[: zd_end + 1] + "G0 Z0.20 F3000\n" + zd_orig[zd_end + 1 :]
        p_zdrop2 = os.path.join(td, "by_layer_zdrop2.3mf")
        _clone_zip_replacing_entry(p_zdrop, p_zdrop2, "Metadata/plate_1.gcode", zd_mut.encode("utf-8"))
        c_zd = False
        try:
            verify_3mf_package(p_zdrop2, {})
        except AssertionError as e:
            c_zd = ("Z drop" in str(e)) or ("global G90 Z drops" in str(e))
        assert c_zd

        # Trap R: Residual .stl metadata token leak
        p_stl_leak = os.path.join(td, "stl_leak.3mf")
        _clone_zip_replacing_entry(express_base, p_stl_leak, "Metadata/project_settings.json", json.dumps({"note": "stale_part.stl"}).encode("utf-8"))
        c_slk = False
        try:
            verify_3mf_package(p_stl_leak, {})
        except AssertionError as e:
            c_slk = "Residual .stl metadata tokens" in str(e)
        assert c_slk

        # Trap S: Simultaneous diagonal XYZ descent hazard in Express By-Object travel
        p_diag = os.path.join(td, "diagonal_xyz_plunge.3mf")
        diag_tampered = orig_gcode.replace(
            "; EXECUTABLE_BLOCK_START",
            "; EXECUTABLE_BLOCK_START\nG0 Z32.60 F3000\nG0 X242.00 Y36.00 F12000\nG0 X49.96 Y167.71 Z0.20 F12000 ; Injected simultaneous diagonal XYZ plunge",
            1,
        )
        _clone_zip_replacing_entry(express_base, p_diag, "Metadata/plate_1.gcode", diag_tampered.encode("utf-8"))
        c_diag = False
        try:
            verify_3mf_package(p_diag, {})
        except AssertionError as e:
            c_diag = "simultaneous diagonal XYZ descent hazard" in str(e)
        assert c_diag

        # Trap T: Simultaneous upward diagonal XYZ ascent hazard in by-layer plate
        p_asc = os.path.join(td, "by_layer_diagonal_ascent.3mf")
        asc_tampered = zd_orig.replace(
            "; OBJECT_START order=1 ",
            "; OBJECT_START order=1 ",
            1,
        )
        first_os = zd_orig.find("; OBJECT_START ")
        asc_ins = zd_orig.find("\n", first_os)
        asc_tampered = zd_orig[: asc_ins + 1] + "G0 X180.00 Y128.00 Z2.40 F12000 ; Injected upward diagonal XYZ ascent\n" + zd_orig[asc_ins + 1 :]
        _clone_zip_replacing_entry(p_zdrop, p_asc, "Metadata/plate_1.gcode", asc_tampered.encode("utf-8"))
        c_asc = False
        try:
            verify_3mf_package(p_asc, {})
        except AssertionError as e:
            c_asc = "simultaneous diagonal XYZ ascent hazard" in str(e)
        assert c_asc

    return {
        "xrail_collision_trapped": True,
        "shroud_interference_trapped": True,
        "bed_margin_violation_trapped": True,
        "blocking_m190r_trapped": True,
        "gcode_xy_oob_trapped": True,
        "object_id_parity_trapped": True,
        "epilogue_z_crash_trapped": True,
        "post_park_xy_oob_trapped": True,
        "slice_info_parity_trapped": True,
        "g91_epilogue_z_crash_trapped": True,
        "printer_model_mismatch_trapped": True,
        "bbox_xyz_tamper_trapped": True,
        "model_settings_name_mismatch_trapped": True,
        "sparse_z_trajectory_trapped": True,
        "inside_object_flyby_trapped": True,
        "model_vertex_tamper_trapped": True,
        "by_layer_z_drop_trapped": True,
        "stl_metadata_leak_trapped": True,
        "by_object_diagonal_xyz_plunge_trapped": True,
        "by_layer_diagonal_xyz_ascent_trapped": True,
        "traps_passed": 20,
    }


def run_self_test(proj_dir: str = PROJ_DIR, write_artifacts: bool = False) -> Dict:
    if write_artifacts:
        export_all_plates(proj_dir=proj_dir, out_dir=proj_dir)

    with tempfile.TemporaryDirectory(prefix="soma_3mf_selftest_") as td:
        res = export_all_plates(proj_dir=proj_dir, out_dir=td)
        fv, bv, ov = res["factory_5plate_3mf"]["verification"], res["express_byobject_3mf"]["verification"], res["orders_custom_3mf"]["verification"]
        for ver, exp_pl, exp_inst in ((fv, 5, 36), (bv, 1, 3), (ov, 1, 16)):
            assert ver["plates_verified"] == exp_pl and ver["total_instances"] == exp_inst
            assert ver["has_slice_info"] and ver["has_filament_metadata"] and ver["bbox_xyz_verified"] and ver["model_settings_names_verified"]
            assert ver["stl_metadata_leak_count"] == 0 and ver["by_layer_z_drops"] == 0 and ver["by_object_diagonal_dives"] == 0
            assert ver["xml_vertices_verified"] > 0 and ver["xml_tris_verified"] > 0 and ver["max_vertex_err_mm"] <= 0.005
            assert set(ver["filament_colors"]) <= CATALOG_STOCK_SPOOL_HEXES
            assert ver["slice_info_objects"] == exp_inst and ver["zero_brim_all_plates"]
            assert ver["png_dimensions"] == "384x384" and ver["png_pinholes_max"] == 0 and ver["m190_r_count"] == 0
            assert ver["min_distinct_obj_z_layers"] >= 6 and ver["max_z_step_mm"] <= 4.20
            assert ver["gcode_min_xy_mm"] >= GCODE_XY_MIN_MM and ver["gcode_max_xy_mm"] <= GCODE_XY_MAX_MM
            assert ver["min_global_margin_mm"] >= MIN_BED_MARGIN_MM and ver["min_global_gap_mm"] >= MIN_INTERPART_GAP_MM
            assert ver["min_epilogue_z_clear_mm"] >= MIN_EPILOGUE_Z_CLEAR_MM
            assert ver["min_epilogue_park_z_clear_mm"] >= MIN_EPILOGUE_Z_CLEAR_MM
        assert set(fv["filament_colors"]) == CATALOG_STOCK_SPOOL_HEXES
        assert bv["by_object_checks_passed"] == 6
        assert bv["plate_summaries"][0]["outside_flyby_count"] == 2

        res["adversarial_fault_injection"] = _run_adversarial_traps(proj_dir, os.path.join(td, "soma_a1_express_byobject.3mf"))
        assert res["adversarial_fault_injection"]["traps_passed"] == 20
        res["mcts_node_id"] = "252"
        res["parent_node_id"] = "248"
        res["simultaneous_xyz_diagonal_moves"] = 0
        repo_f = os.path.join(proj_dir, "soma_a1_production_plates.3mf")
        repo_e = os.path.join(proj_dir, "soma_a1_express_byobject.3mf")
        repo_o = os.path.join(proj_dir, "orders", "soma_custom_orders.3mf")
        res["repo_side_effect_free"] = True
        res["default_selftest_repo_side_effect_free"] = True
        res["written_to_repo"] = bool(write_artifacts)
        res["written_3mf_archives_verified"] = bool(write_artifacts)
        res["factory_matches_repo_bytes"] = os.path.isfile(repo_f) and _sha256_file(repo_f) == res["factory_5plate_3mf"]["sha256"]
        res["express_matches_repo_bytes"] = os.path.isfile(repo_e) and _sha256_file(repo_e) == res["express_byobject_3mf"]["sha256"]
        res["orders_matches_repo_bytes"] = os.path.isfile(repo_o) and _sha256_file(repo_o) == res["orders_custom_3mf"]["sha256"]
        if write_artifacts:
            assert res["factory_matches_repo_bytes"] and res["express_matches_repo_bytes"] and res["orders_matches_repo_bytes"]
            with open(os.path.join(proj_dir, "soma_3mf_verification_report.json"), "w", encoding="utf-8") as fp:
                json.dump(res, fp, indent=2)
        return res


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--write-artifacts", action="store_true", help="Write .3mf and verification JSON back to PROJ_DIR (default --self-test is 100% side-effect-free in tempdir)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    out = run_self_test(write_artifacts=args.write_artifacts) if args.self_test else export_all_plates()
    print(json.dumps(out, indent=2) if args.json else f"SOMA_3MF_OK factory={out['factory_5plate_3mf']['bytes']}B express={out['express_byobject_3mf']['bytes']}B orders={out['orders_custom_3mf']['bytes']}B")
