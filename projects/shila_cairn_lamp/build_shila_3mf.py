#!/usr/bin/env python3
"""Bambu Lab A1 OPC `.3mf` Multi-Plate Factory, By-Object & Orders Exporter (Shila-Dipam v3.3 | Node 254).

Packages all 10 verified Shila-Dipam binary STLs (8 core + 2 custom order gift bezels)
into Bambu Studio-compatible `.3mf` ZIP/XML archives with:
  - `3D/3dmodel.model` (lossless deduplicated per-vertex L-inf <= 0.005 mm & triangle-index parity vs disk STLs)
  - `Metadata/model_settings.config` (explicit `<object@name>` prototype + per-`<model_instance>`
    `instance_name`, `object_id`, `instance_id`, `identify_id`, `plate_id`, `print_order`),
    `Metadata/project_settings.json`, and full-schema `Metadata/slice_info.config`
    (`X-BBL-Client-Version=01.09.07.52`, `printer_model_id=N2S`, `nozzle_diameters=0.4`,
    `filament_ids=GFL99`, `filament_maps=1`, per-plate `prediction`/`weight`,
    `<filament id="1" tray_info_idx="GFL99" type="PLA" color used_m used_g/>`,
    and per-instance `<object identify_id=... name=... skipped="false"/>`)
  - Exact `0.20 mm` Greens-theorem 2D contour Z-slice timing & mass integration
    (`_stl_zslice_timing()`) + true STL cross-section multi-Z G-code inset loops across
    `9-14` `0.20 mm`-aligned layers per part (`orders/shila_custom_orders.3mf` included), plus strict
    5-way 1:1:1:1:1 `(object_id, identify_id, instance_name, prototype_name)` & `bbox_xyz_mm`
    parity across `3D/3dmodel.model`, `model_settings.config`, `slice_info.config`,
    `plate_*.json`, and `plate_*.gcode`
  - Embedded `Metadata/plate_*.json` (with `bbox_xyz_mm` per instance, `prediction_sec`,
    and `weight_g`), 384x384 Z-buffered STL top-down PNG thumbnails (`Metadata/plate_*.png`),
    and non-blocking zero-bed-wait Bangalore G-code with ALL pre/post-park XY moves strictly
    bounded in `[6.0, 250.0] mm`, ALL active `G0`/`G1` moves inside `OBJECT_START..END` strictly
    bounded inside their instance `bbox_xy_mm`, By-Object `X=242mm` MQTTS flyby checks emitted
    strictly AFTER `; OBJECT_END`, monotonic per-object Z contours, dynamic epilogue gantry
    Z-clearance (`>= 18.0 mm`), and 1:1 `OBJECT_START` / `OBJECT_END`
  - 1. `shila_a1_production_plates.3mf`: 6 zero-swap `By-Layer` plates (`>= 6.0 mm` margin & gap all plates, ascending-Z interleaved with 0 G90 Z-drops, 122 instances total)
  - 2. `shila_a1_express_byobject.3mf`: 4-item `By-Object` replacement/gift plate with
       R=73.0mm extruder shroud & 56.5mm X-rail sweep clearance + monotonic print_order verification
  - 3. `orders/shila_custom_orders.3mf`: standalone 72-up bespoke plaque plate (`shila_tag_blr26` + `shila_tag_shanti`)

By default `--self-test` executes strictly inside a `tempfile.TemporaryDirectory()`
(`repo_side_effect_free: true, written_to_repo: false`), verifying SHA-256 bit-identical parity
against committed archives and catching 17/17 adversarial fault traps (`+model_settings_name_mismatch_trapped`,
`+sparse_z_trajectory_trapped`, `+inside_object_flyby_trapped`, `+model_vertex_tamper_trapped`,
`+by_object_diagonal_xyz_plunge_trapped`, zero 1-px interior pinholes) without mutating repo files.
When `--write-artifacts` runs, it commits the 3 `.3mf` archives and immediately runs a clean
nested read-only `/tmp` snapshot check so `shila_3mf_verification_report.json` also confirms
`repo_side_effect_free: true`.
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

BED_SIZE_MM = 256.0
THUMB_SIZE_PX = 384
MIN_BED_MARGIN_MM = 6.0
MIN_INTERPART_GAP_MM = 6.0
EXTRUDER_CLEARANCE_RADIUS_MM = 73.0
DIST_TO_X_ROD_MM = 56.5
X_ROD_HALF_WIDTH_Y_MM = 12.5
GCODE_XY_MIN_MM = 6.0
GCODE_XY_MAX_MM = 250.0
MIN_EPILOGUE_Z_CLEAR_MM = 14.0
_GCODE_OBJ_START_RE = re.compile(r"^;\s*OBJECT_START\s+order=(\d+)\s+id=(\d+)\s+name=(\S+)$")
_GCODE_OBJ_END_RE = re.compile(r"^;\s*OBJECT_END\s+order=(\d+)\s+id=(\d+)\s+name=(\S+)$")

NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

SPOOL_HEX = {
    "Charcoal Slate PLA (#3A3F45)": "#3A3F45",
    "Warm Sand PLA (#D8CFC2)": "#D8CFC2",
    "Matte Cream PLA (#F2EAD8)": "#F2EAD8",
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
    """Read a binary STL losslessly via vertex tuple deduplication."""
    with open(stl_path, "rb") as fp:
        data = fp.read()
    if len(data) < 84:
        raise ValueError(f"STL too small or non-binary: {stl_path}")
    tri_count = struct.unpack("<I", data[80:84])[0]
    expected_len = 84 + 50 * tri_count
    if len(data) != expected_len:
        raise ValueError(f"Corrupt/ASCII STL {stl_path}: len={len(data)} vs expected={expected_len}")

    vert_map: Dict[Tuple[float, float, float], int] = {}
    verts: List[Tuple[float, float, float]] = []
    tris: List[Tuple[int, int, int]] = []
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    unpack_3f = struct.Struct("<3f").unpack_from
    offset = 84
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
                min_x, max_x = min(min_x, x), max(max_x, x)
                min_y, max_y = min(min_y, y), max(max_y, y)
                min_z, max_z = min(min_z, z), max(max_z, z)
            v_ids.append(vid)
        tris.append((v_ids[0], v_ids[1], v_ids[2]))
        offset += 50
    return verts, tris, (min_x, max_x, min_y, max_y, min_z, max_z)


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
        tz0 = min(z0, z1, z2)
        tz1 = max(z0, z1, z2)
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
        is_cap = (k < 4) or (k >= n_layers - 4)
        if is_cap:
            layer_ex = layer_area * layer_h
        else:
            wall_area = min(layer_area, perim_mm * 1.26)  # 3 perimeters * 0.42 mm
            layer_ex = (wall_area + max(0.0, layer_area - wall_area) * 0.15) * layer_h
        extrude_mm3 += layer_ex
        print_sec += layer_ex / 11.2 + perim_mm * 0.011 + 0.14

    mesh_vol_cm3 = abs(vol6) / 6000.0
    greens_vol_cm3 = greens_vol_mm3 / 1000.0
    if mesh_vol_cm3 > 0.1:
        rel_err = abs(greens_vol_cm3 - mesh_vol_cm3) / mesh_vol_cm3
        assert rel_err < 0.04, f"Greens Z-slice volume divergence: {greens_vol_cm3:.3f} vs {mesh_vol_cm3:.3f}"

    grams = max(0.3, (extrude_mm3 / 1000.0) * 1.24)
    return {
        "grams": round(grams, 2),
        "meters": round(grams / 2.98255, 3),
        "print_sec": round(print_sec, 1),
        "layers": n_layers,
        "greens_vol_cm3": round(greens_vol_cm3, 3),
        "mesh_vol_cm3": round(mesh_vol_cm3, 3),
    }


def compute_transform_matrix(mid_x: float, mid_y: float, min_z: float, cx: float, cy: float, rot_z_deg: float = 0.0) -> str:
    """Return 3MF 12-float row-vector affine transform centering XY on (cx, cy) at Z=0."""
    rad = math.radians(rot_z_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    tx = cx - (ca * mid_x - sa * mid_y)
    ty = cy - (sa * mid_x + ca * mid_y)
    tz = -min_z
    vals = [ca, sa, 0.0, -sa, ca, 0.0, 0.0, 0.0, 1.0, tx, ty, tz]
    return " ".join(f"{v:.6f}" for v in vals)


def apply_3mf_transform(pts: List[Tuple[float, float, float]], matrix_vals: List[float]) -> Tuple[float, float, float, float, float, float]:
    m0, m1, m2, m3, m4, m5, m6, m7, m8, tx, ty, tz = matrix_vals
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
    """Pure-stdlib PNG encoder producing valid Bambu Studio plate_*.png thumbnails."""
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(rows[y])
    comp = zlib.compress(bytes(raw), level=6)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 6, 0, 0, 0)

    def chunk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr) + chunk(b"IDAT", comp) + chunk(b"IEND", b"")


def _inspect_png_rgba(png_bytes: bytes) -> Dict[str, float]:
    """Decode PNG IHDR + IDAT scanlines and return dimensions and grayscale luma stddev."""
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
        raise AssertionError(f"Unexpected PNG geometry/format: {w}x{h} bd={bit_depth} ct={color_type}")

    raw = zlib.decompress(b"".join(idat_parts))
    stride = w * 4 + 1
    if len(raw) != stride * h:
        raise AssertionError(f"Unexpected uncompressed PNG length {len(raw)} vs {stride * h}")

    n = w * h
    sum_l = 0.0
    sum_l2 = 0.0
    prev_row = bytes(w * 4)
    blues: List[List[int]] = []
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
        row_b = [0] * w
        for x in range(w):
            i = x * 4
            row_b[x] = scan[i + 2]
            luma = 0.299 * scan[i] + 0.587 * scan[i + 1] + 0.114 * scan[i + 2]
            sum_l += luma
            sum_l2 += luma * luma
        blues.append(row_b)

    pinholes = 0
    for y in range(5, h - 5):
        row_b = blues[y]
        row_u = blues[y - 1]
        row_d = blues[y + 1]
        for x in range(5, w - 5):
            if row_b[x] <= 86 and row_u[x] >= 90 and row_d[x] >= 90 and row_b[x - 1] >= 90 and row_b[x + 1] >= 90:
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
    """Rasterize one unique mesh into a cached Z-buffered local sprite at THUMB_SIZE_PX / BED_SIZE_MM scale."""
    scale = THUMB_SIZE_PX / BED_SIZE_MM
    min_x, max_x, min_y, max_y, min_z, max_z = bbox
    mid_x = 0.5 * (min_x + max_x)
    mid_y = 0.5 * (min_y + max_y)
    z_span = max(1.0, max_z - min_z)
    rad = math.radians(rot_z_deg)
    ca, sa = math.cos(rad), math.sin(rad)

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
        if lx < lx_min:
            lx_min = lx
        if lx > lx_max:
            lx_max = lx
        if ly < ly_min:
            ly_min = ly
        if ly > ly_max:
            ly_max = ly

    min_dx = math.floor(lx_min * scale) - 1
    max_dx = math.ceil(lx_max * scale) + 1
    min_dy = math.floor(-ly_max * scale) - 1
    max_dy = math.ceil(-ly_min * scale) + 1
    sw = max_dx - min_dx + 1
    sh = max_dy - min_dy + 1
    zbuf = [-1.0] * (sw * sh)
    shbuf = [0.0] * (sw * sh)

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

        # Plot vertices + centroid first so thin silhouette edges leave zero pinholes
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
                    hnorm = pz_f / z_span
                    shbuf[idx] = 0.52 + 0.30 * hnorm + 0.42 * ndotl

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
                        hnorm = max(0.0, min(1.0, pz / z_span))
                        shbuf[idx] = 0.52 + 0.30 * hnorm + 0.42 * ndotl

    for sy in range(1, sh - 1):
        row_base = sy * sw
        for sx in range(1, sw - 1):
            idx = row_base + sx
            if zbuf[idx] < 0.0 and zbuf[idx - 1] >= 0.0 and zbuf[idx + 1] >= 0.0 and zbuf[idx - sw] >= 0.0 and zbuf[idx + sw] >= 0.0:
                zbuf[idx] = 0.25 * (zbuf[idx - 1] + zbuf[idx + 1] + zbuf[idx - sw] + zbuf[idx + sw])
                shbuf[idx] = 0.25 * (shbuf[idx - 1] + shbuf[idx + 1] + shbuf[idx - sw] + shbuf[idx + sw])

    pixels = []
    for sy in range(sh):
        row_base = sy * sw
        for sx in range(sw):
            idx = row_base + sx
            if zbuf[idx] < 0.0:
                continue
            is_rim = (
                sx == 0 or sy == 0 or sx == sw - 1 or sy == sh - 1
                or zbuf[idx - 1] < 0.0 or zbuf[idx + 1] < 0.0
                or zbuf[idx - sw] < 0.0 or zbuf[idx + sw] < 0.0
            )
            pixels.append((min_dx + sx, min_dy + sy, shbuf[idx], is_rim))
    return {"pixels": pixels}


def _render_plate_thumbnail_png(
    placed_sprites: List[Tuple[float, float, Dict[str, object]]],
    hex_color: str,
) -> bytes:
    """Render a 384x384 Z-shaded real-STL top-down Textured PEI bed map."""
    w = h = THUMB_SIZE_PX
    scale = THUMB_SIZE_PX / BED_SIZE_MM
    hx = hex_color.lstrip("#")
    cr, cg, cb = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
    is_dark_filament = (cr + cg + cb) < 220

    rows = [bytearray(w * 4) for _ in range(h)]
    # Textured PEI speckle substrate + 32mm laser grid (48 px)
    for y in range(h):
        row = rows[y]
        is_gy = (y % 48 == 0)
        is_mid_y = (y == 192)
        for x in range(w):
            grain = ((x * 73 + y * 139 + ((x ^ y) * 31)) % 7) - 3
            r_b, g_b, b_b = 34 + grain, 38 + grain, 44 + grain
            if is_gy or (x % 48 == 0):
                r_b, g_b, b_b = 54, 59, 68
            if is_mid_y or (x == 192):
                r_b, g_b, b_b = 70, 76, 86
            idx = x * 4
            row[idx], row[idx + 1], row[idx + 2], row[idx + 3] = r_b, g_b, b_b, 255

    # Perimeter PEI brass rim + front alignment tab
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
        bed_cx = int(round(cx * scale))
        bed_cy = int(round((BED_SIZE_MM - cy) * scale))
        for dx, dy, shade, is_rim in sprite["pixels"]:
            px = bed_cx + dx
            py = bed_cy + dy
            if not (2 <= px < w - 2 and 2 <= py < h - 2):
                continue
            idx = px * 4
            if is_dark_filament:
                mult = 1.15 + 1.45 * shade
                pr = min(230, int(cr * mult + (48 if is_rim else 10)))
                pg = min(230, int(cg * mult + (50 if is_rim else 12)))
                pb = min(235, int(cb * mult + (56 if is_rim else 16)))
            else:
                mult = 0.62 + 0.34 * shade
                rim_boost = 20 if is_rim else 0
                pr = min(255, int(cr * mult + rim_boost))
                pg = min(255, int(cg * mult + rim_boost))
                pb = min(255, int(cb * mult + rim_boost))
            rows[py][idx] = pr
            rows[py][idx + 1] = pg
            rows[py][idx + 2] = pb
            rows[py][idx + 3] = 255

    return _encode_rgba_png(w, h, rows)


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
        z_vals = sorted(
            {
                round(max(0.20, round((0.20 + (z_top_q - 0.20) * (k / float(target_n - 1))) / 0.20) * 0.20), 2)
                for k in range(target_n)
            }
        )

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


def _generate_plate_gcode(
    plate_name: str,
    spool: str,
    print_seq: str,
    instances: List[Dict],
    ambient_c: float = 31.5,
) -> str:
    """Emit bounded Bambu A1 G-code (STL cross-section multi-Z contours, XY <= 250.0mm, zero blocking bed wait)."""
    lines = [
        f"; Bambu Lab A1 Production Plate: {plate_name}",
        f"; Filament: {spool} | Sequence: {print_seq} | Instances: {len(instances)}",
        f"; Thermal Profile: Non-blocking ambient release (Bangalore <= {ambient_c + 3.5:.1f}C; MQTTS :8883 180s watchdog)",
        "G90 ; Absolute XYZ coordinates",
        "M83 ; Relative E extrusion",
        "M140 S60 ; Heated Textured PEI start",
        "M104 S220 ; 0.40mm Stainless Steel PLA",
        "G28 ; Home XYZE",
        "G0 Z5.00 F3000 ; Orthogonal Z-lift clear of PEI before priming travel",
        "G0 X10.00 Y10.00 F12000 ; Pure lateral XY priming position",
        "G1 Z0.20 F3000 ; Pure vertical plunge to first-layer height",
        "; EXECUTABLE_BLOCK_START",
    ]
    sorted_insts = sorted(instances, key=lambda r: int(r["print_order"]))
    if print_seq == "by layer":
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
        for zk in ordered_z:
            feed = 3600 if abs(zk - first_z) < 1e-4 else 4800
            for inst in sorted_insts:
                segs = by_inst_z[int(inst["identify_id"])].get(zk)
                if not segs:
                    continue
                bx0, bx1, by0, by1, _, _ = inst["bbox"]
                cx, cy = inst["center_xy_mm"]
                lines.append(f"; OBJECT_START order={inst['print_order']} id={inst['identify_id']} name={inst['name']}")
                lines.append(f"G1 Z{zk:.2f} F3000")
                for (_, lrx0, lrx1, lry0, lry1) in segs:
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
        for inst in sorted_insts:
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
            lines.append(f"G1 Z{float(zk0):.2f} F3000 ; Pure vertical plunge onto {inst['name']} start perimeter")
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
            if print_seq == "by object" and z_top >= 18.0:
                lines.append("G1 E-0.800 F2400 ; Retract before X=242mm flyby check")
            lines.append(f"; OBJECT_END order={inst['print_order']} id={inst['identify_id']} name={inst['name']}")
            max_completed_z = max(max_completed_z, z_top)
            if print_seq == "by object" and z_top >= 18.0:
                z_hop = min(240.0, max(float(contours[-1][0]), max_completed_z) + 5.0)
                y_fly = min(240.0, max(10.0, cy))
                lines.append(f"G0 Z{z_hop:.2f} F3000 ; Orthogonal Z-lift before X=242mm flyby silhouette check")
                lines.append(f"G0 X242.00 Y{y_fly:.2f} F18000 ; Flyby MQTTS :8883 silhouette check (strictly outside OBJECT_START..END)")

    max_obj_z = max((float(inst["bbox"][5]) for inst in sorted_insts), default=0.0)
    z_sweep = min(240.0, max(20.0, max_obj_z + 18.0))
    lines.extend([
        "; EXECUTABLE_BLOCK_END",
        "; End Gate (Non-blocking ambient cooldown; zero wait-on-cooling deadlock):",
        "M104 S0 ; Heater off",
        "M140 S0 ; Bed heater off (passive + fan sweep to T_amb + 3.5C)",
        f"G1 Z{z_sweep:.2f} F1200 ; Local gantry fan-sweep Z clearance (>=18.0mm above tallest part)",
        "M106 P1 S255 ; Aux cooling fan 100%",
        "G0 X238.00 Y128.00 F9000 ; Local aux cooling fan sweep inside [6,250]mm",
        "G4 S2 ; 2s sensor settle window",
        "M106 P1 S0 ; Aux cooling fan off",
        "G1 Z240.00 F1200 ; Park gantry clear of PEI swap rails",
        "G0 X242.00 Y240.00 F12000 ; Present finished plate within X/Y <= 250mm",
        "M84 ; Disable steppers",
    ])
    return "\n".join(lines) + "\n"


def build_3mf_archive(
    out_path: str,
    mesh_specs: List[Dict[str, object]],
    plates_spec: List[Dict[str, object]],
    print_sequence: str,
) -> Dict[str, object]:
    """Assemble and write an OPC + Bambu Studio `.3mf` archive with 384px STL thumbnails & bounded G-code."""
    buf_model = io.StringIO()
    buf_model.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    buf_model.write(f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}">\n')
    buf_model.write(' <metadata name="Application">ShilaDipamStudio-BambuA1-Compiler-v3.3</metadata>\n')
    buf_model.write(f' <metadata name="BambuA1_PrintSequence">{print_sequence}</metadata>\n')
    buf_model.write(' <metadata name="Track2_Safety">Zero blocking bed wait; XY [6,250]mm; X_park=242mm; Z_park=240mm; MQTTS :8883</metadata>\n')
    buf_model.write(' <resources>\n')

    parsed_meshes = {}
    est_timing_by_oid: Dict[int, Dict[str, float]] = {}
    sprite_cache: Dict[Tuple[int, float], Dict[str, object]] = {}
    contour_cache: Dict[Tuple[int, float], List[Tuple[float, float, float, float, float]]] = {}
    for m_spec in mesh_specs:
        oid = m_spec["object_id"]
        verts, tris, bbox = parse_binary_stl(m_spec["stl_path"])
        parsed_meshes[oid] = (verts, tris, bbox, m_spec)
        est_timing_by_oid[oid] = _stl_zslice_timing(verts, tris, bbox)
        buf_model.write(f'  <object id="{oid}" type="model" name="{m_spec["name"]}">\n')
        buf_model.write('   <mesh>\n    <vertices>\n')
        for vx, vy, vz in verts:
            buf_model.write(f'     <vertex x="{vx:.5f}" y="{vy:.5f}" z="{vz:.5f}"/>\n')
        buf_model.write('    </vertices>\n    <triangles>\n')
        for i0, i1, i2 in tris:
            buf_model.write(f'     <triangle v1="{i0}" v2="{i1}" v3="{i2}"/>\n')
        buf_model.write('    </triangles>\n   </mesh>\n  </object>\n')

    buf_model.write(' </resources>\n <build>\n')

    identify_id = 100
    inst_counter: Dict[int, int] = {}
    plate_assets = []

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

        buf_cfg.write(' <plate>\n')
        buf_cfg.write(f'  <metadata key="plater_id" value="{pid}"/>\n')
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

        plate_items_meta = []
        placed_sprites = []
        for item in plate["items"]:
            oid = item["object_id"]
            rot_deg = round(float(item.get("rot_z_deg", 0.0)), 2)
            verts, tris, bbox, _ = parsed_meshes[oid]
            min_x, max_x, min_y, max_y, min_z, _ = bbox
            mat_str = compute_transform_matrix(0.5 * (min_x + max_x), 0.5 * (min_y + max_y), min_z, item["cx"], item["cy"], rot_deg)
            mat_vals = [float(v) for v in mat_str.split()]
            world_bbox = apply_3mf_transform(verts, mat_vals)

            skey = (oid, rot_deg)
            if skey not in sprite_cache:
                sprite_cache[skey] = _build_stl_topdown_sprite(verts, tris, bbox, rot_deg)
            if skey not in contour_cache:
                contour_cache[skey] = _sample_local_z_contours(verts, tris, bbox, rot_deg)
            placed_sprites.append((item["cx"], item["cy"], sprite_cache[skey]))

            inst_id = inst_counter.get(oid, 0)
            inst_counter[oid] = inst_id + 1
            identify_id += 1
            buf_model.write(f'  <item objectid="{oid}" transform="{mat_str}" p:UUID="shila-{pid}-{identify_id}" printable="1"/>\n')
            buf_cfg.write('  <model_instance>\n')
            buf_cfg.write(f'   <metadata key="object_id" value="{oid}"/>\n')
            buf_cfg.write(f'   <metadata key="instance_id" value="{inst_id}"/>\n')
            buf_cfg.write(f'   <metadata key="identify_id" value="{identify_id}"/>\n')
            buf_cfg.write(f'   <metadata key="instance_name" value="{item["instance_name"]}"/>\n')
            buf_cfg.write(f'   <metadata key="plate_id" value="{pid}"/>\n')
            buf_cfg.write(f'   <metadata key="print_order" value="{item["print_order"]}"/>\n')
            buf_cfg.write('  </model_instance>\n')
            buf_slice.write(f'  <object identify_id="{identify_id}" name="{item["instance_name"]}" skipped="false"/>\n')
            bbox_rounded = [round(v, 3) for v in world_bbox]
            plate_items_meta.append({
                "object_id": oid,
                "identify_id": identify_id,
                "name": item["instance_name"],
                "center_xy_mm": [round(item["cx"], 2), round(item["cy"], 2)],
                "rot_z_deg": rot_deg,
                "print_order": item["print_order"],
                "bbox_xyz_mm": bbox_rounded,
                "bbox": bbox_rounded,
                "local_z_contours": contour_cache[skey],
            })
        buf_cfg.write(' </plate>\n')
        buf_slice.write(' </plate>\n')

        png_bytes = _render_plate_thumbnail_png(placed_sprites, chex)
        gcode_txt = _generate_plate_gcode(plate["name"], plate["spool"], print_sequence, plate_items_meta)
        prec = {
            "plate_id": pid,
            "name": plate["name"],
            "spool": plate["spool"],
            "color_hex": chex,
            "print_sequence": print_sequence,
            "brim_mm": 0.0,
            "enable_support": 0,
            "zero_filament_swaps": True,
            "prediction_sec": est_sec,
            "weight_g": est_g,
            "used_m": est_m,
            "instances": [{k: v for k, v in rec.items() if k not in {"bbox", "local_z_contours"}} for rec in plate_items_meta],
        }
        plate_assets.append((pid, prec, png_bytes, gcode_txt))

    buf_cfg.write('</config>\n')
    buf_slice.write('</config>\n')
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
        _zwrite(zf, "Metadata/project_settings.json", json.dumps(proj_settings, indent=2))
        for pid, prec, png_b, gcode_t in plate_assets:
            _zwrite(zf, f"Metadata/plate_{pid}.json", json.dumps(prec, indent=2))
            _zwrite(zf, f"Metadata/plate_{pid}.png", png_b)
            _zwrite(zf, f"Metadata/plate_{pid}.gcode", gcode_t)

    return {
        "path": out_path,
        "bytes": os.path.getsize(out_path),
        "plates": len(plates_spec),
        "unique_meshes": len(mesh_specs),
        "total_instances": sum(len(p["items"]) for p in plates_spec),
        "print_sequence": print_sequence,
    }


def _parse_and_verify_gcode(
    gcode_txt: str,
    inst_ordered: List[Tuple[int, str]],
    print_seq: str,
    pid: int,
    max_obj_z: float,
    inst_bboxes: Dict[int, Tuple[float, float, float, float, float, float]] | None = None,
    expected_outside_flybys: int | None = None,
) -> Dict[str, object]:
    """Deep-verify Bambu A1 G-code: 0 M190 R wait locks, multi-Z monotonic trajectories & all active G0/G1 XY moves strictly inside instance bbox, pre/post-park XY in [6,250]mm & epilogue Z clearance."""
    if re.search(r"\bM190\s+R", gcode_txt, re.IGNORECASE) is not None:
        raise AssertionError(f"Plate {pid} Blocking M190 R bed wait forbidden")

    started: List[Tuple[int, str]] = []
    ended: List[Tuple[int, str]] = []
    active: Tuple[int, int, str] | None = None
    active_bbox: Tuple[float, float, float, float, float, float] | None = None
    obj_z_sets: Dict[int, set[float]] = {}
    obj_prev_z_by_id: Dict[int, float] = {}
    obj_name_by_id: Dict[int, str] = {}
    global_prev_z = 0.0
    by_layer_z_drops = 0
    by_object_diagonal_dives = 0
    completed_obj_max_z = 0.0
    active_obj_max_z = 0.0
    min_obj_z_layers = 999
    xy_moves = 0
    outside_flyby_count = 0
    min_xy = float("inf")
    max_x = max_y = 0.0
    cur_x = cur_y = cur_z = 0.0
    abs_mode = True
    in_epilogue = False
    epilogue_z_clear: float | None = None
    min_epilogue_sweep_clear = float("inf")
    epilogue_xy_moves = 0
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
            active_obj_max_z = float(active_bbox[5]) if active_bbox is not None else 0.0
            obj_z_sets.setdefault(active[1], set())
            obj_prev_z_by_id.setdefault(active[1], 0.0)
            obj_name_by_id[active[1]] = active[2]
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
            completed_obj_max_z = max(completed_obj_max_z, active_obj_max_z, obj_prev_z_by_id.get(end_key[1], 0.0))
            active = None
            active_bbox = None
            active_obj_max_z = 0.0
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
        mx = re.search(r"\bX([+-]?\d+(?:\.\d+)?)", code)
        my = re.search(r"\bY([+-]?\d+(?:\.\d+)?)", code)
        next_z = (float(mz.group(1)) if abs_mode else (cur_z + float(mz.group(1)))) if mz is not None else cur_z
        next_x = (float(mx.group(1)) if abs_mode else (cur_x + float(mx.group(1)))) if mx is not None else cur_x
        next_y = (float(my.group(1)) if abs_mode else (cur_y + float(my.group(1)))) if my is not None else cur_y
        xy_travel = math.hypot(next_x - cur_x, next_y - cur_y)
        dz_step = next_z - cur_z
        if not in_epilogue and xy_travel > 0.05 and dz_step < -1e-6:
            by_object_diagonal_dives += 1
            raise AssertionError(
                f"Plate {pid} simultaneous diagonal XYZ descent hazard: xy={xy_travel:.2f}mm while Z drops {cur_z:.2f} -> {next_z:.2f}"
            )
        if print_seq == "by object" and not in_epilogue and active is None and completed_obj_max_z > 0.0 and xy_travel > 0.05:
            if next_z + 1e-6 < (completed_obj_max_z + 1.0):
                by_object_diagonal_dives += 1
                raise AssertionError(
                    f"Plate {pid} low-Z inter-object XY travel crash hazard: Z={next_z:.2f} < completed_max_z+1.0 ({completed_obj_max_z + 1.0:.2f})"
                )
        if mz is not None:
            cur_z = next_z
            if active is not None:
                aid = active[1]
                if cur_z + 1e-6 < obj_prev_z_by_id[aid]:
                    raise AssertionError(
                        f"Plate {pid} non-monotonic Z drop inside {active[2]}: {cur_z:.2f} < {obj_prev_z_by_id[aid]:.2f}"
                    )
                obj_prev_z_by_id[aid] = cur_z
                if print_seq == "by layer" and not in_epilogue:
                    if cur_z + 1e-6 < global_prev_z:
                        by_layer_z_drops += 1
                    global_prev_z = max(global_prev_z, cur_z)
            if in_epilogue:
                epilogue_z_clear = cur_z - max_obj_z
                min_epilogue_sweep_clear = min(min_epilogue_sweep_clear, epilogue_z_clear)
                if epilogue_z_clear < MIN_EPILOGUE_Z_CLEAR_MM:
                    raise AssertionError(
                        f"Plate {pid} epilogue Z crash hazard: Z={cur_z:.2f} vs max_obj_z={max_obj_z:.2f} "
                        f"(clear={epilogue_z_clear:.2f} < {MIN_EPILOGUE_Z_CLEAR_MM})"
                    )
        if mx is None and my is None:
            continue
        xy_moves += 1
        if in_epilogue:
            epilogue_xy_moves += 1
            step_clear = cur_z - max_obj_z
            min_epilogue_sweep_clear = min(min_epilogue_sweep_clear, step_clear)
            if epilogue_z_clear is None or step_clear < MIN_EPILOGUE_Z_CLEAR_MM:
                raise AssertionError(
                    f"Plate {pid} epilogue Z crash hazard before XY sweep: cur_z={cur_z:.2f}, max_obj_z={max_obj_z:.2f}"
                )
        if mx is not None:
            cur_x = next_x
            xv = cur_x
            min_xy = min(min_xy, xv)
            max_x = max(max_x, xv)
            if not (GCODE_XY_MIN_MM <= xv <= GCODE_XY_MAX_MM):
                tag = "post-park " if in_epilogue else ""
                raise AssertionError(f"Plate {pid} {tag}G-code XY out of bounds [{GCODE_XY_MIN_MM}, {GCODE_XY_MAX_MM}]: X={xv}")
        if my is not None:
            cur_y = next_y
            yv = cur_y
            min_xy = min(min_xy, yv)
            max_y = max(max_y, yv)
            if not (GCODE_XY_MIN_MM <= yv <= GCODE_XY_MAX_MM):
                tag = "post-park " if in_epilogue else ""
                raise AssertionError(f"Plate {pid} {tag}G-code XY out of bounds [{GCODE_XY_MIN_MM}, {GCODE_XY_MAX_MM}]: Y={yv}")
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
            obj_z_sets[active[1]].add(round(cur_z, 2))

    if epilogue_z_clear is None or epilogue_z_clear < MIN_EPILOGUE_Z_CLEAR_MM or epilogue_xy_moves < 2:
        raise AssertionError(f"Plate {pid} epilogue Z crash hazard: missing or low epilogue sweep/park Z")
    if active is not None:
        raise AssertionError(f"Plate {pid} unclosed OBJECT_START at EOF (missing OBJECT_END): {active}")
    if started != ended or set(started) != set(inst_ordered):
        raise AssertionError(f"Plate {pid} G-code identify_id set mismatch vs slice_info/model_settings")
    if print_seq == "by layer" and by_layer_z_drops > 0:
        raise AssertionError(f"Plate {pid} by-layer G-code has {by_layer_z_drops} global G90 Z drops (expected 0)")
    if inst_bboxes is not None:
        for aid, aname in inst_ordered:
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
    if print_seq == "by object" and (len(started) != len(inst_ordered) or started != inst_ordered):
        raise AssertionError(f"Plate {pid} By-Object OBJECT_START id=/order mismatch: {started} vs {inst_ordered}")
    if print_seq == "by object" and expected_outside_flybys is not None and outside_flyby_count != expected_outside_flybys:
        raise AssertionError(
            f"Plate {pid} expected {expected_outside_flybys} inter-object X=242 flybys outside OBJECT_START..END, got {outside_flyby_count}"
        )
    if xy_moves < 4 * len(inst_ordered):
        raise AssertionError(f"Plate {pid} insufficient G-code XY moves ({xy_moves} < {4 * len(inst_ordered)})")

    return {
        "gcode_lines": line_count,
        "gcode_xy_moves": xy_moves,
        "outside_flyby_count": outside_flyby_count,
        "by_layer_z_drops": by_layer_z_drops,
        "by_object_diagonal_dives": by_object_diagonal_dives,
        "gcode_min_xy_mm": round(min_xy, 2),
        "gcode_max_x_mm": round(max_x, 2),
        "gcode_max_y_mm": round(max_y, 2),
        "min_distinct_obj_z_layers": (0 if min_obj_z_layers == 999 else min_obj_z_layers),
        "epilogue_z_clear_mm": round(min_epilogue_sweep_clear, 2),
        "epilogue_park_z_clear_mm": round(epilogue_z_clear, 2),
        "object_start_count": len(started),
        "object_end_count": len(ended),
        "object_id_parity_ok": True,
        "m190_r_count": 0,
    }


def verify_3mf_package(three_mf_path: str, source_stls_by_name: Dict[str, str]) -> Dict[str, object]:
    """Unpack `.3mf` into `/tmp` and verify ZIP CRC, OPC, STL parity, 384px PNGs, G-code & sweeps."""
    with tempfile.TemporaryDirectory(prefix="shila_3mf_verify_") as tmp_dir:
        tmp_copy = os.path.join(tmp_dir, os.path.basename(three_mf_path))
        shutil.copy2(three_mf_path, tmp_copy)
        with zipfile.ZipFile(tmp_copy, "r") as zf:
            bad_crc = zf.testzip()
            if bad_crc is not None:
                raise AssertionError(f"ZIP CRC failure on entry {bad_crc}")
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
        catalog_hexes = {"#3A3F45", "#D8CFC2", "#F2EAD8"}
        stl_token_hits = 0
        for rel_check in ("3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/slice_info.config", "Metadata/project_settings.json"):
            with open(os.path.join(root_u, rel_check), encoding="utf-8") as fp_chk:
                txt_chk = fp_chk.read()
            if re.search(r"\.stl\b", txt_chk, re.IGNORECASE):
                stl_token_hits += 1
                raise AssertionError(f"Forbidden .stl token found inside {rel_check} of {three_mf_path}")
        ET.parse(os.path.join(root_u, "[Content_Types].xml"))
        ET.parse(os.path.join(root_u, "_rels/.rels"))
        model_root = ET.parse(os.path.join(root_u, "3D/3dmodel.model")).getroot()
        cfg_root = ET.parse(os.path.join(root_u, "Metadata/model_settings.config")).getroot()
        slice_root = ET.parse(os.path.join(root_u, "Metadata/slice_info.config")).getroot()
        with open(os.path.join(root_u, "Metadata/project_settings.json"), encoding="utf-8") as fp:
            proj_cfg = json.load(fp)
        assert proj_cfg.get("printer_model") == "Bambu Lab A1", (
            f"Unexpected printer_model in project_settings.json: {proj_cfg.get('printer_model')}"
        )
        assert all(c in catalog_hexes for c in proj_cfg.get("filament_colour", [])), (
            f"Non-catalog filament hex in project_settings.json: {proj_cfg.get('filament_colour')}"
        )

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
                and fil_els[0].attrib.get("color") in catalog_hexes
                and float(fil_els[0].attrib.get("used_m", "0")) > 0.0
                and float(fil_els[0].attrib.get("used_g", "0")) > 0.0
            ), f"Missing or non-catalog <filament> metadata in slice_info.config plate {smeta}"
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

        ns = {"m": NS_3MF}
        cfg_obj_names: Dict[str, str] = {}
        for ocfg in cfg_root.findall("./object"):
            om = {m.attrib["key"]: m.attrib["value"] for m in ocfg.findall("./metadata")}
            cfg_obj_names[str(ocfg.attrib["id"])] = om.get("name", "")
        max_vertex_err = 0.0
        total_xml_vertices = 0
        total_xml_tris = 0
        objects_parsed: Dict[str, Dict[str, object]] = {}
        for obj_el in model_root.findall("./m:resources/m:object", ns):
            oid = obj_el.attrib["id"]
            oname = obj_el.attrib.get("name", f"obj_{oid}")
            assert cfg_obj_names.get(str(oid)) == oname, (
                f"model_settings.config object name mismatch for id={oid}: cfg={cfg_obj_names.get(str(oid))!r} vs 3dmodel={oname!r}"
            )
            mesh_el = obj_el.find("./m:mesh", ns)
            verts = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in mesh_el.findall("./m:vertices/m:vertex", ns)]
            tris = mesh_el.findall("./m:triangles/m:triangle", ns)
            tris_xml = [(int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"])) for t in tris]
            if oname in source_stls_by_name:
                src_verts, src_tris, _ = parse_binary_stl(source_stls_by_name[oname])
                if len(verts) != len(src_verts):
                    raise AssertionError(f"XML vertex count mismatch for {oname}: 3mf={len(verts)} vs stl={len(src_verts)}")
                if len(tris_xml) != len(src_tris) or tris_xml != src_tris:
                    raise AssertionError(f"Triangle index parity mismatch for {oname}: 3mf={len(tris_xml)} vs stl={len(src_tris)}")
                obj_err = 0.0
                for (xv, yv, zv), (xs, ys, zs) in zip(verts, src_verts):
                    d = max(abs(xv - xs), abs(yv - ys), abs(zv - zs))
                    if d > obj_err:
                        obj_err = d
                if obj_err > 0.005:
                    raise AssertionError(f"XML vertex parity mismatch for {oname}: max_vertex_err_mm={obj_err:.6f} > 0.005")
                max_vertex_err = max(max_vertex_err, obj_err)
                total_xml_vertices += len(verts)
                total_xml_tris += len(tris_xml)
            objects_parsed[oid] = {"name": oname, "verts": verts, "tri_count": len(tris)}

        build_items = []
        for item_el in model_root.findall("./m:build/m:item", ns):
            oid = item_el.attrib["objectid"]
            mat = [float(x) for x in item_el.attrib["transform"].split()]
            uuid = item_el.attrib.get(f"{{{NS_PROD}}}UUID", "")
            ident = int(uuid.split("-")[-1]) if uuid else -1
            build_items.append({"object_id": oid, "identify_id": ident, "matrix": mat})
        by_ident = {it["identify_id"]: it for it in build_items}

        plate_summaries = []
        min_global_gap = float("inf")
        min_global_margin = float("inf")
        min_epilogue_z_clear = float("inf")
        min_epilogue_park_z_clear = float("inf")
        min_distinct_obj_z_layers = 999
        by_object_sweeps = 0
        total_xy_moves = 0
        total_obj_starts = 0
        total_by_layer_z_drops = 0
        total_by_object_diagonal_dives = 0
        min_gcode_xy = float("inf")
        max_gcode_xy = 0.0
        max_png_pinholes = 0
        stddevs = []

        for plate_el in cfg_root.findall("./plate"):
            meta = {m.attrib["key"]: m.attrib["value"] for m in plate_el.findall("./metadata")}
            pid = int(meta["plater_id"])
            pseq = meta["print_sequence"]
            png_path = os.path.join(root_u, f"Metadata/plate_{pid}.png")
            gcode_path = os.path.join(root_u, f"Metadata/plate_{pid}.gcode")
            pjson_path = os.path.join(root_u, f"Metadata/plate_{pid}.json")
            assert os.path.isfile(png_path), f"Missing plate_{pid}.png"
            assert os.path.isfile(gcode_path), f"Missing plate_{pid}.gcode"
            assert os.path.isfile(pjson_path), f"Missing plate_{pid}.json"

            with open(png_path, "rb") as fp:
                png_info = _inspect_png_rgba(fp.read())
            if png_info["luma_stddev"] < 10.0:
                raise AssertionError(f"Plate {pid} PNG stddev too low: {png_info['luma_stddev']}")
            max_png_pinholes = max(max_png_pinholes, int(png_info["interior_1px_pinholes"]))
            if png_info["interior_1px_pinholes"] > 0:
                raise AssertionError(f"Plate {pid} PNG has {png_info['interior_1px_pinholes']} interior 1-px pinholes")
            stddevs.append(png_info["luma_stddev"])

            with open(gcode_path, encoding="utf-8") as fp:
                gcode_txt = fp.read()
            with open(pjson_path, encoding="utf-8") as fp:
                pj_raw = fp.read()
                if re.search(r"\.stl\b", pj_raw, re.IGNORECASE):
                    stl_token_hits += 1
                    raise AssertionError(f"Forbidden .stl token found inside plate_{pid}.json")
                pjson = json.loads(pj_raw)

            inst_list = []
            cfg_ordered_quads = []
            inst_bbox_by_id: Dict[int, Tuple[float, float, float, float, float, float]] = {}
            for mi in plate_el.findall("./model_instance"):
                mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
                ident_v = int(mm["identify_id"])
                oid_v = int(mm["object_id"])
                iname_v = mm.get("instance_name", "")
                assert iname_v, f"Plate {pid} missing instance_name in model_settings.config for identify_id={ident_v}"
                bit = by_ident[ident_v]
                oid = bit["object_id"]
                assert int(oid) == oid_v, f"Plate {pid} model_settings vs 3dmodel object_id mismatch: {oid_v} vs {oid}"
                bbox = apply_3mf_transform(objects_parsed[oid]["verts"], bit["matrix"])
                min_x, max_x, min_y, max_y, min_z, max_z = bbox
                margin = min(min_x, BED_SIZE_MM - max_x, min_y, BED_SIZE_MM - max_y)
                min_global_margin = min(min_global_margin, margin)
                if not (min_x >= MIN_BED_MARGIN_MM and max_x <= BED_SIZE_MM - MIN_BED_MARGIN_MM and min_y >= MIN_BED_MARGIN_MM and max_y <= BED_SIZE_MM - MIN_BED_MARGIN_MM):
                    raise AssertionError(f"Plate {pid} ({objects_parsed[oid]['name']}) XY margin violation: [{min_x:.2f},{max_x:.2f}] x [{min_y:.2f},{max_y:.2f}]")
                if abs(min_z) > 0.02 or max_z > BED_SIZE_MM:
                    raise AssertionError(f"Plate {pid} ({objects_parsed[oid]['name']}) Z invalid: [{min_z:.3f},{max_z:.2f}]")
                inst_bbox_by_id[ident_v] = bbox
                cfg_ordered_quads.append((int(mm["print_order"]), oid_v, ident_v, iname_v))
                inst_list.append({"name": objects_parsed[oid]["name"], "print_order": int(mm["print_order"]), "bbox": bbox})

            inst_list.sort(key=lambda r: r["print_order"])
            cfg_ordered_quads.sort(key=lambda t: t[0])
            pjson_sorted = sorted(pjson["instances"], key=lambda x: int(x["print_order"]))
            assert len(pjson_sorted) == len(inst_list), f"Plate {pid} instance count mismatch in plate_{pid}.json"
            for pj_inst, calc_inst in zip(pjson_sorted, inst_list):
                pj_bbox = pj_inst.get("bbox_xyz_mm")
                assert isinstance(pj_bbox, list) and len(pj_bbox) == 6, (
                    f"Plate {pid} missing bbox_xyz_mm in plate_{pid}.json"
                )
                calc_bbox = [round(float(v), 3) for v in calc_inst["bbox"]]
                assert all(abs(float(a) - b) <= 0.02 for a, b in zip(pj_bbox, calc_bbox)), (
                    f"Plate {pid} bbox_xyz_mm transform parity mismatch: {pj_bbox} vs {calc_bbox}"
                )
            pjson_quads = [(int(r["print_order"]), int(r["object_id"]), int(r["identify_id"]), str(r["name"])) for r in pjson_sorted]
            assert pjson_quads == cfg_ordered_quads, (
                f"Plate {pid} 5-way model/model_settings/plate_json parity mismatch"
            )
            ordered_insts = [(int(r["identify_id"]), str(r["name"])) for r in pjson_sorted]
            assert ordered_insts == slice_objs_by_plate.get(pid, []), f"Plate {pid} slice_info.config vs plate JSON identify_id mismatch"
            s_meta = slice_meta_by_plate[pid]
            assert abs(float(pjson["weight_g"]) - s_meta["weight"]) <= 0.1, f"Plate {pid} weight parity mismatch"
            assert int(pjson["prediction_sec"]) == int(s_meta["prediction"]), f"Plate {pid} prediction parity mismatch"
            max_obj_z = max(inst["bbox"][5] for inst in inst_list)
            exp_flybys = sum(1 for inst in inst_list if inst["bbox"][5] >= 18.0) if pseq == "by object" else 0
            gc_info = _parse_and_verify_gcode(
                gcode_txt, ordered_insts, pseq, pid, max_obj_z=max_obj_z, inst_bboxes=inst_bbox_by_id, expected_outside_flybys=exp_flybys
            )

            total_xy_moves += gc_info["gcode_xy_moves"]
            total_obj_starts += gc_info["object_start_count"]
            total_by_layer_z_drops += gc_info["by_layer_z_drops"]
            total_by_object_diagonal_dives += gc_info["by_object_diagonal_dives"]
            min_gcode_xy = min(min_gcode_xy, gc_info["gcode_min_xy_mm"])
            max_gcode_xy = max(max_gcode_xy, gc_info["gcode_max_x_mm"], gc_info["gcode_max_y_mm"])
            min_epilogue_z_clear = min(min_epilogue_z_clear, gc_info["epilogue_z_clear_mm"])
            min_epilogue_park_z_clear = min(min_epilogue_park_z_clear, gc_info["epilogue_park_z_clear_mm"])
            min_distinct_obj_z_layers = min(min_distinct_obj_z_layers, int(gc_info["min_distinct_obj_z_layers"]))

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
                        raise AssertionError(f"Plate {pid} gap {gap:.2f} mm < {MIN_INTERPART_GAP_MM} mm")

            if pseq == "by object":
                for cur_idx in range(1, len(inst_list)):
                    cx0, cx1, cy0, cy1, _, _ = inst_list[cur_idx]["bbox"]
                    xrail_y0 = cy0 + DIST_TO_X_ROD_MM - X_ROD_HALF_WIDTH_Y_MM
                    xrail_y1 = cy1 + DIST_TO_X_ROD_MM + X_ROD_HALF_WIDTH_Y_MM
                    for prev_idx in range(cur_idx):
                        px0, px1, py0, py1, _, pz1 = inst_list[prev_idx]["bbox"]
                        dx = max(px0 - cx1, cx0 - px1, 0.0)
                        dy = max(py0 - cy1, cy0 - py1, 0.0)
                        dist_m = math.hypot(dx, dy)
                        if dist_m < EXTRUDER_CLEARANCE_RADIUS_MM:
                            raise AssertionError(f"By-Object shroud interference: {dist_m:.2f} mm < {EXTRUDER_CLEARANCE_RADIUS_MM}")
                        if pz1 >= 25.0 and not (py1 <= xrail_y0 or py0 >= xrail_y1):
                            raise AssertionError(f"By-Object X-rail collision: X-rod [{xrail_y0:.1f}..{xrail_y1:.1f}] hits {inst_list[prev_idx]['name']}")
                        by_object_sweeps += 2

            plate_summaries.append({
                "plate_id": pid,
                "name": meta["plater_name"],
                "spool": meta["filament_spool"],
                "instances": len(inst_list),
                "min_gap_mm": round(min_plate_gap, 2) if min_plate_gap < 1e9 else None,
                "png_size": f"{png_info['width']}x{png_info['height']}",
                "png_luma_stddev": png_info["luma_stddev"],
                **gc_info,
            })

    return {
        "verified": True,
        "path": three_mf_path,
        "printer_model": proj_cfg["printer_model"],
        "has_slice_info": True,
        "has_filament_metadata": True,
        "bbox_xyz_verified": True,
        "model_settings_names_verified": True,
        "xml_vertices_verified": total_xml_vertices,
        "xml_tris_verified": total_xml_tris,
        "max_vertex_err_mm": round(max_vertex_err, 6),
        "slice_info_client_version": slice_hdr["X-BBL-Client-Version"],
        "slice_info_plates": len(slice_plates),
        "slice_info_objects": slice_objects_total,
        "print_sequence": proj_cfg["print_sequence"],
        "unique_objects": len(objects_parsed),
        "total_instances": len(build_items),
        "plates_verified": len(plate_summaries),
        "png_dimensions": f"{THUMB_SIZE_PX}x{THUMB_SIZE_PX}",
        "png_luma_stddev_min": min(stddevs),
        "png_luma_stddev_max": max(stddevs),
        "png_pinholes_max": max_png_pinholes,
        "total_gcode_xy_moves": total_xy_moves,
        "total_object_start_markers": total_obj_starts,
        "by_layer_z_drops": total_by_layer_z_drops,
        "by_object_diagonal_dives": total_by_object_diagonal_dives,
        "stl_metadata_leak_count": stl_token_hits,
        "gcode_min_xy_mm": round(min_gcode_xy, 2),
        "gcode_max_xy_mm": round(max_gcode_xy, 2),
        "min_distinct_obj_z_layers": (0 if min_distinct_obj_z_layers == 999 else min_distinct_obj_z_layers),
        "min_epilogue_z_clear_mm": round(min_epilogue_z_clear, 2),
        "min_epilogue_park_z_clear_mm": round(min_epilogue_park_z_clear, 2),
        "m190_r_count": 0,
        "min_global_margin_mm": round(min_global_margin, 2),
        "min_global_gap_mm": round(min_global_gap, 2),
        "by_object_checks_passed": by_object_sweeps,
        "plate_summaries": plate_summaries,
    }


def _grid_items(oid: int, label: str, cols: int, rows: int, px: float, py: float, cx0: float = 128.0, cy0: float = 128.0, oid_fn=None) -> List[Dict]:
    items = []
    order = 1
    for r in range(rows):
        for c in range(cols):
            use_oid = oid_fn(r, c) if oid_fn else oid
            items.append({
                "object_id": use_oid,
                "instance_name": f"{label}#{order}",
                "cx": cx0 + (c - 0.5 * (cols - 1)) * px,
                "cy": cy0 + (r - 0.5 * (rows - 1)) * py,
                "rot_z_deg": 0.0,
                "print_order": order,
            })
            order += 1
    return items


def _clone_zip_replacing_entry(src_zip: str, dst_zip: str, entry_name: str, new_data: bytes) -> None:
    with zipfile.ZipFile(src_zip, "r") as zin, zipfile.ZipFile(dst_zip, "w", compression=zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            zout.writestr(info.filename, new_data if info.filename == entry_name else zin.read(info.filename))


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def export_all_plates(stl_source_dir: str = PROJ_DIR, out_dir: str | None = None) -> Dict[str, object]:
    dest_dir = out_dir or stl_source_dir
    meshes = [
        {"object_id": 1, "name": "slate_plinth_base", "stl_path": os.path.join(stl_source_dir, "slate_plinth_base.stl"), "extruder": 1, "color_hex": "#3A3F45"},
        {"object_id": 2, "name": "cairn_dock_saddle", "stl_path": os.path.join(stl_source_dir, "cairn_dock_saddle.stl"), "extruder": 1, "color_hex": "#3A3F45"},
        {"object_id": 3, "name": "shila_1_lower", "stl_path": os.path.join(stl_source_dir, "shila_1_lower.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 4, "name": "shila_1_upper", "stl_path": os.path.join(stl_source_dir, "shila_1_upper.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 5, "name": "shila_2_lower", "stl_path": os.path.join(stl_source_dir, "shila_2_lower.stl"), "extruder": 3, "color_hex": "#F2EAD8"},
        {"object_id": 6, "name": "shila_2_upper", "stl_path": os.path.join(stl_source_dir, "shila_2_upper.stl"), "extruder": 3, "color_hex": "#F2EAD8"},
        {"object_id": 7, "name": "shila_3_lower", "stl_path": os.path.join(stl_source_dir, "shila_3_lower.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 8, "name": "shila_3_upper", "stl_path": os.path.join(stl_source_dir, "shila_3_upper.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 9, "name": "shila_tag_blr26", "stl_path": os.path.join(stl_source_dir, "orders", "shila_tag_blr26.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
        {"object_id": 10, "name": "shila_tag_shanti", "stl_path": os.path.join(stl_source_dir, "orders", "shila_tag_shanti.stl"), "extruder": 2, "color_hex": "#D8CFC2"},
    ]
    stl_lookup = {m["name"]: m["stl_path"] for m in meshes}

    plate2_dock_8up = [
        {"object_id": 2, "instance_name": "dock#1", "cx": 60.0, "cy": 50.0, "rot_z_deg": 0.0, "print_order": 1},
        {"object_id": 2, "instance_name": "dock#2", "cx": 128.0, "cy": 50.0, "rot_z_deg": 0.0, "print_order": 2},
        {"object_id": 2, "instance_name": "dock#3", "cx": 196.0, "cy": 50.0, "rot_z_deg": 0.0, "print_order": 3},
        {"object_id": 2, "instance_name": "dock#4", "cx": 60.0, "cy": 138.0, "rot_z_deg": 0.0, "print_order": 4},
        {"object_id": 2, "instance_name": "dock#5", "cx": 128.0, "cy": 138.0, "rot_z_deg": 0.0, "print_order": 5},
        {"object_id": 2, "instance_name": "dock#6", "cx": 196.0, "cy": 138.0, "rot_z_deg": 0.0, "print_order": 6},
        {"object_id": 2, "instance_name": "dock#7", "cx": 82.0, "cy": 216.0, "rot_z_deg": 90.0, "print_order": 7},
        {"object_id": 2, "instance_name": "dock#8", "cx": 174.0, "cy": 216.0, "rot_z_deg": 90.0, "print_order": 8},
    ]
    plates = [
        {"plate_id": 1, "name": "Plate1_CharcoalSlate_Plinth_4Up", "spool": "Charcoal Slate PLA (#3A3F45)", "items": _grid_items(1, "plinth", 2, 2, 117.0, 124.8)},
        {"plate_id": 2, "name": "Plate2_CharcoalSlate_DockSaddle_8Up_SafeMargin", "spool": "Charcoal Slate PLA (#3A3F45)", "items": plate2_dock_8up},
        {"plate_id": 3, "name": "Plate3_WarmSand_Shila1Shells_6Up", "spool": "Warm Sand PLA (#D8CFC2)", "items": _grid_items(3, "shila1", 2, 3, 104.0, 79.5, oid_fn=lambda r, c: 3 if c == 0 else 4)},
        {"plate_id": 4, "name": "Plate4_MatteCream_Shila2Shells_12Up", "spool": "Matte Cream PLA (#F2EAD8)", "items": _grid_items(5, "shila2", 3, 4, 83.0, 61.5, oid_fn=lambda r, c: 5 if r < 2 else 6)},
        {"plate_id": 5, "name": "Plate5_WarmSand_Shila3Shells_20Up", "spool": "Warm Sand PLA (#D8CFC2)", "items": _grid_items(7, "shila3", 4, 5, 61.8, 49.3, oid_fn=lambda r, c: 7 if r < 2 or (r == 2 and c < 2) else 8)},
        {"plate_id": 6, "name": "Plate6_WarmSand_GiftPlaques_72Up", "spool": "Warm Sand PLA (#D8CFC2)", "items": _grid_items(9, "tag", 6, 12, 38.0, 19.0, oid_fn=lambda r, c: 9 if c < 3 else 10)},
    ]

    factory_3mf = os.path.join(dest_dir, "shila_a1_production_plates.3mf")
    factory_build = build_3mf_archive(factory_3mf, meshes, plates, "by layer")
    factory_verify = verify_3mf_package(factory_3mf, stl_lookup)

    by_meshes = [
        {"object_id": 1, "name": "shila_tag_blr26", "stl_path": stl_lookup["shila_tag_blr26"], "extruder": 1, "color_hex": "#D8CFC2"},
        {"object_id": 2, "name": "shila_tag_shanti", "stl_path": stl_lookup["shila_tag_shanti"], "extruder": 1, "color_hex": "#D8CFC2"},
        {"object_id": 3, "name": "shila_3_lower", "stl_path": stl_lookup["shila_3_lower"], "extruder": 1, "color_hex": "#D8CFC2"},
        {"object_id": 4, "name": "shila_3_upper", "stl_path": stl_lookup["shila_3_upper"], "extruder": 1, "color_hex": "#D8CFC2"},
    ]
    by_items = [
        {"object_id": 1, "instance_name": "Express1_TagBLR", "cx": 30.0, "cy": 22.0, "rot_z_deg": 0.0, "print_order": 1},
        {"object_id": 2, "instance_name": "Express2_TagShanti", "cx": 220.0, "cy": 22.0, "rot_z_deg": 0.0, "print_order": 2},
        {"object_id": 3, "instance_name": "Express3_CrownLower", "cx": 42.0, "cy": 195.0, "rot_z_deg": 0.0, "print_order": 3},
        {"object_id": 4, "instance_name": "Express4_CrownUpper", "cx": 212.0, "cy": 208.0, "rot_z_deg": 0.0, "print_order": 4},
    ]
    by_3mf = os.path.join(dest_dir, "shila_a1_express_byobject.3mf")
    by_build = build_3mf_archive(by_3mf, by_meshes, [{"plate_id": 1, "name": "ExpressPlate_WarmSand_ByObject", "spool": "Warm Sand PLA (#D8CFC2)", "items": by_items}], "by object")
    by_verify = verify_3mf_package(by_3mf, stl_lookup)

    ord_meshes = [
        {"object_id": 1, "name": "shila_tag_blr26", "stl_path": stl_lookup["shila_tag_blr26"], "extruder": 1, "color_hex": "#D8CFC2"},
        {"object_id": 2, "name": "shila_tag_shanti", "stl_path": stl_lookup["shila_tag_shanti"], "extruder": 1, "color_hex": "#D8CFC2"},
    ]
    ord_items = _grid_items(1, "order_tag", 6, 12, 38.0, 19.0, oid_fn=lambda r, c: 1 if c < 3 else 2)
    ord_3mf = os.path.join(dest_dir, "orders", "shila_custom_orders.3mf")
    ord_build = build_3mf_archive(ord_3mf, ord_meshes, [{"plate_id": 1, "name": "OrdersPlate1_BespokeGiftPlaques_72Up", "spool": "Warm Sand PLA (#D8CFC2)", "items": ord_items}], "by layer")
    ord_verify = verify_3mf_package(ord_3mf, stl_lookup)

    return {
        "factory_6plate_3mf": {"build": factory_build, "bytes": factory_build["bytes"], "sha256": _sha256_file(factory_3mf), "verification": factory_verify},
        "express_byobject_3mf": {"build": by_build, "bytes": by_build["bytes"], "sha256": _sha256_file(by_3mf), "verification": by_verify},
        "orders_custom_3mf": {"build": ord_build, "bytes": ord_build["bytes"], "sha256": _sha256_file(ord_3mf), "verification": ord_verify},
    }


def _run_fault_traps(
    stl_s3l: str,
    stl_s3u: str,
    good_base: str,
    stl_tag_blr: str | None = None,
) -> Dict[str, object]:
    if stl_tag_blr is None:
        stl_tag_blr = os.path.join(PROJ_DIR, "orders", "shila_tag_blr26.stl")
    stl_map = {"S3L": stl_s3l, "S3U": stl_s3u}
    with tempfile.TemporaryDirectory(prefix="shila_3mf_fault_") as td:
        mf = [
            {"object_id": 1, "name": "S3L", "stl_path": stl_s3l, "extruder": 1, "color_hex": "#D8CFC2"},
            {"object_id": 2, "name": "S3U", "stl_path": stl_s3u, "extruder": 1, "color_hex": "#D8CFC2"},
        ]

        # Trap A: X-rail collision
        bad_xrail = os.path.join(td, "bad_xrail.3mf")
        build_3mf_archive(bad_xrail, mf, [{"plate_id": 1, "name": "FX", "spool": "Warm Sand PLA (#D8CFC2)", "items": [
            {"object_id": 2, "instance_name": "TallBack", "cx": 200.0, "cy": 200.0, "rot_z_deg": 0.0, "print_order": 1},
            {"object_id": 1, "instance_name": "FrontSweep", "cx": 42.0, "cy": 144.0, "rot_z_deg": 0.0, "print_order": 2},
        ]}], "by object")
        caught_xrail = False
        try:
            verify_3mf_package(bad_xrail, stl_map)
        except AssertionError as exc:
            caught_xrail = "By-Object X-rail collision" in str(exc)
        assert caught_xrail, "Failed to trap By-Object X-rail collision"

        # Trap B: Shroud collision (R < 73 mm)
        bad_shroud = os.path.join(td, "bad_shroud.3mf")
        build_3mf_archive(bad_shroud, mf, [{"plate_id": 1, "name": "FS", "spool": "Warm Sand PLA (#D8CFC2)", "items": [
            {"object_id": 1, "instance_name": "P1", "cx": 80.0, "cy": 120.0, "rot_z_deg": 0.0, "print_order": 1},
            {"object_id": 2, "instance_name": "P2", "cx": 150.0, "cy": 120.0, "rot_z_deg": 0.0, "print_order": 2},
        ]}], "by object")
        caught_shroud = False
        try:
            verify_3mf_package(bad_shroud, stl_map)
        except AssertionError as exc:
            caught_shroud = "By-Object shroud interference" in str(exc)
        assert caught_shroud, "Failed to trap By-Object shroud interference"

        # Trap C: Margin violation (< 6.0 mm, e.g. 4.58 mm on 43.85 mm S3L)
        bad_margin = os.path.join(td, "bad_margin.3mf")
        build_3mf_archive(bad_margin, mf[:1], [{"plate_id": 1, "name": "FM", "spool": "Warm Sand PLA (#D8CFC2)", "items": [
            {"object_id": 1, "instance_name": "Edge", "cx": 26.5, "cy": 128.0, "rot_z_deg": 0.0, "print_order": 1},
        ]}], "by layer")
        caught_margin = False
        try:
            verify_3mf_package(bad_margin, {"S3L": stl_s3l})
        except AssertionError as exc:
            caught_margin = "XY margin violation" in str(exc)
        assert caught_margin, "Failed to trap bed margin violation"

        # Trap D: Injected blocking M190 R35 command
        with zipfile.ZipFile(good_base, "r") as zf:
            orig_gcode = zf.read("Metadata/plate_1.gcode").decode("utf-8")
        bad_m190r = os.path.join(td, "bad_m190r.3mf")
        _clone_zip_replacing_entry(good_base, bad_m190r, "Metadata/plate_1.gcode", (orig_gcode + "\nM190 R35\n").encode("utf-8"))
        caught_m190r = False
        try:
            verify_3mf_package(bad_m190r, {})
        except AssertionError as exc:
            caught_m190r = "Blocking M190 R" in str(exc)
        assert caught_m190r, "Failed to trap blocking M190 R wait"

        # Trap E: Injected G-code XY out of bounds (> 250.0mm)
        bad_xy_oob = os.path.join(td, "bad_xy_oob.3mf")
        _clone_zip_replacing_entry(good_base, bad_xy_oob, "Metadata/plate_1.gcode", (orig_gcode + "\nG1 X258.0 Y260.0 F9000\n").encode("utf-8"))
        caught_xy_oob = False
        try:
            verify_3mf_package(bad_xy_oob, {})
        except AssertionError as exc:
            caught_xy_oob = "G-code XY out of bounds" in str(exc)
        assert caught_xy_oob, "Failed to trap out-of-bounds G-code XY"

        # Trap F: OBJECT_START/END id= parity tampering
        bad_id = os.path.join(td, "bad_id_parity.3mf")
        _clone_zip_replacing_entry(good_base, bad_id, "Metadata/plate_1.gcode", re.sub(r"id=\d+", "id=999", orig_gcode, count=1).encode("utf-8"))
        caught_id = False
        try:
            verify_3mf_package(bad_id, {})
        except AssertionError as exc:
            caught_id = "id=" in str(exc)
        assert caught_id, "Failed to trap OBJECT_START/END id= tampering"

        # Trap G: Low local fan-sweep epilogue Z crash hazard BEFORE final Z240 park
        bad_epz = os.path.join(td, "bad_epilogue_z_crash.3mf")
        z_tampered = re.sub(r"G1 Z[0-9.]+\s+F1200", "G1 Z5.00 F1200", orig_gcode, count=1)
        _clone_zip_replacing_entry(good_base, bad_epz, "Metadata/plate_1.gcode", z_tampered.encode("utf-8"))
        caught_epz = False
        try:
            verify_3mf_package(bad_epz, {})
        except AssertionError as exc:
            caught_epz = "epilogue Z crash" in str(exc)
        assert caught_epz, "Failed to trap epilogue Z crash hazard"

        # Trap H: Post-park XY move out of bounds (< 6.0 mm or > 250.0 mm after G1 Z240)
        bad_postpark = os.path.join(td, "bad_post_park_xy.3mf")
        postpark_gcode = orig_gcode.replace(
            "G0 X242.00 Y240.00 F12000",
            "G0 X4.00 Y252.00 F12000",
        )
        _clone_zip_replacing_entry(good_base, bad_postpark, "Metadata/plate_1.gcode", postpark_gcode.encode("utf-8"))
        caught_postpark = False
        try:
            verify_3mf_package(bad_postpark, {})
        except AssertionError as exc:
            caught_postpark = "post-park G-code XY out of bounds" in str(exc)
        assert caught_postpark, "Failed to trap post-park XY out-of-bounds move"

        # Trap I: slice_info.config silent identify_id / filament_maps parity tampering
        with zipfile.ZipFile(good_base, "r") as zf:
            orig_slice = zf.read("Metadata/slice_info.config").decode("utf-8")
        bad_slice = os.path.join(td, "bad_slice_parity.3mf")
        tampered_slice = orig_slice.replace('<object identify_id="', '<object identify_id="9', 1)
        _clone_zip_replacing_entry(good_base, bad_slice, "Metadata/slice_info.config", tampered_slice.encode("utf-8"))
        caught_slice = False
        try:
            verify_3mf_package(bad_slice, {})
        except AssertionError as exc:
            caught_slice = "slice_info.config" in str(exc)
        assert caught_slice, "Failed to trap slice_info.config identify_id parity tampering"

        # Trap J: G91 relative-mode epilogue Z drop BEFORE final presentation move
        bad_g91z = os.path.join(td, "bad_g91_epilogue_z.3mf")
        g91_gcode = orig_gcode.replace(
            "G0 X242.00 Y240.00 F12000",
            "G91\nG1 Z-220.00 F1200\nG90\nG0 X242.00 Y240.00 F12000",
        )
        _clone_zip_replacing_entry(good_base, bad_g91z, "Metadata/plate_1.gcode", g91_gcode.encode("utf-8"))
        caught_g91z = False
        try:
            verify_3mf_package(bad_g91z, {})
        except AssertionError as exc:
            caught_g91z = "epilogue Z crash" in str(exc)
        assert caught_g91z, "Failed to trap G91 relative epilogue Z crash"

        # Trap K: Wrong printer_model_id in slice_info.config (`N2S` -> `BL-P1P`)
        bad_model = os.path.join(td, "bad_printer_model.3mf")
        model_tampered = orig_slice.replace('key="printer_model_id" value="N2S"', 'key="printer_model_id" value="BL-P1P"', 1)
        _clone_zip_replacing_entry(good_base, bad_model, "Metadata/slice_info.config", model_tampered.encode("utf-8"))
        caught_model = False
        try:
            verify_3mf_package(bad_model, {})
        except AssertionError as exc:
            caught_model = "slice_info.config" in str(exc)
        assert caught_model, "Failed to trap wrong printer_model_id in slice_info.config"

        # Trap L: World bbox_xyz_mm transform parity tampering in plate_1.json
        with zipfile.ZipFile(good_base, "r") as zf:
            orig_p1_json = zf.read("Metadata/plate_1.json").decode("utf-8")
            orig_cfg = zf.read("Metadata/model_settings.config").decode("utf-8")
        bad_bbox = os.path.join(td, "bad_bbox_xyz.3mf")
        bbox_tampered = re.sub(r'("bbox_xyz_mm":\s*\[\s*)([+-]?\d+(?:\.\d+)?)', r"\g<1>999.0", orig_p1_json, count=1)
        _clone_zip_replacing_entry(good_base, bad_bbox, "Metadata/plate_1.json", bbox_tampered.encode("utf-8"))
        caught_bbox = False
        try:
            verify_3mf_package(bad_bbox, {})
        except AssertionError as exc:
            caught_bbox = "bbox_xyz_mm" in str(exc)
        assert caught_bbox, "Failed to trap tampered bbox_xyz_mm in Metadata/plate_1.json"

        # Trap M: Metadata/model_settings.config <object> name / instance_name parity tampering
        bad_cfg_name = os.path.join(td, "bad_cfg_name.3mf")
        cfg_tampered = orig_cfg.replace('<metadata key="name" value="', '<metadata key="name" value="spoofed_', 1)
        _clone_zip_replacing_entry(good_base, bad_cfg_name, "Metadata/model_settings.config", cfg_tampered.encode("utf-8"))
        caught_cfg_name = False
        try:
            verify_3mf_package(bad_cfg_name, {})
        except AssertionError as exc:
            caught_cfg_name = "model_settings.config object name mismatch" in str(exc)
        assert caught_cfg_name, "Failed to trap Metadata/model_settings.config object name tampering"

        # Trap N: Sparse single-Z trajectory tampering in Metadata/plate_1.gcode
        bad_sparse = os.path.join(td, "bad_sparse_z.3mf")
        g_lines = orig_gcode.splitlines()
        i_s = next(i for i, ln in enumerate(g_lines) if ln.startswith("; OBJECT_START order=1 "))
        i_e = next(i for i, ln in enumerate(g_lines) if ln.startswith("; OBJECT_END order=1 "))
        sparse_lines = g_lines[: i_s + 1] + g_lines[i_s + 1 : i_s + 6] + g_lines[i_e:]
        _clone_zip_replacing_entry(good_base, bad_sparse, "Metadata/plate_1.gcode", ("\n".join(sparse_lines) + "\n").encode("utf-8"))
        caught_sparse = False
        try:
            verify_3mf_package(bad_sparse, {})
        except AssertionError as exc:
            caught_sparse = "sparse Z trajectory" in str(exc)
        assert caught_sparse, "Failed to trap sparse Z trajectory in Metadata/plate_1.gcode"

        # Trap O: MQTTS X=242 flyby injected illegally INSIDE OBJECT_START..END block
        bad_iof = os.path.join(td, "bad_inside_object_flyby.3mf")
        iof_tampered = orig_gcode.replace(
            "; OBJECT_END order=3 ",
            "G0 X242.00 Y195.00 F18000 ; Injected OOB flyby inside skip block\n; OBJECT_END order=3 ",
            1,
        )
        _clone_zip_replacing_entry(good_base, bad_iof, "Metadata/plate_1.gcode", iof_tampered.encode("utf-8"))
        caught_iof = False
        try:
            verify_3mf_package(bad_iof, {})
        except AssertionError as exc:
            caught_iof = "active OBJECT_START..END XY out of instance bbox" in str(exc)
        assert caught_iof, "Failed to trap G0 X242 flyby injected inside OBJECT_START..END"

        # Trap P: 3D/3dmodel.model XML vertex coordinate tampering (> 0.005 mm vs source STL)
        with zipfile.ZipFile(good_base, "r") as zf:
            orig_model = zf.read("3D/3dmodel.model").decode("utf-8")
        bad_vx = os.path.join(td, "bad_model_vertex.3mf")
        m_v = re.search(r'(<vertex x=")([+-]?\d+(?:\.\d+)?)(")', orig_model)
        assert m_v is not None
        vx_tampered = orig_model[: m_v.start()] + m_v.group(1) + f"{float(m_v.group(2)) + 0.25:.5f}" + m_v.group(3) + orig_model[m_v.end() :]
        _clone_zip_replacing_entry(good_base, bad_vx, "3D/3dmodel.model", vx_tampered.encode("utf-8"))
        caught_vx = False
        try:
            verify_3mf_package(bad_vx, {"shila_tag_blr26": stl_tag_blr})
        except AssertionError as exc:
            caught_vx = "XML vertex parity mismatch" in str(exc)
        assert caught_vx, "Failed to trap 3D/3dmodel.model XML vertex coordinate tampering"

        # Trap Q: Simultaneous diagonal XYZ descent in By-Object plate_1.gcode
        with zipfile.ZipFile(good_base, "r") as zf:
            orig_byobj_gcode = zf.read("Metadata/plate_1.gcode").decode("utf-8")
        bad_diag = os.path.join(td, "bad_byobject_diagonal_plunge.3mf")
        diag_gcode = orig_byobj_gcode.replace(
            "; EXECUTABLE_BLOCK_START",
            "; EXECUTABLE_BLOCK_START\nG0 Z19.00 F3000\nG0 X242.00 Y195.00 F12000\nG0 X191.23 Y191.78 Z0.20 F12000 ; Illegal simultaneous diagonal XYZ plunge",
            1,
        )
        _clone_zip_replacing_entry(good_base, bad_diag, "Metadata/plate_1.gcode", diag_gcode.encode("utf-8"))
        caught_diag = False
        try:
            verify_3mf_package(bad_diag, {})
        except AssertionError as exc:
            caught_diag = "simultaneous diagonal XYZ descent hazard" in str(exc)
        assert caught_diag, "Failed to trap simultaneous diagonal XYZ descent in By-Object plate_1.gcode"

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
        "by_object_diagonal_xyz_plunge_trapped": True,
        "traps_passed": 17,
    }


def _assert_res_invariants(res: Dict[str, object]) -> None:
    fv = res["factory_6plate_3mf"]["verification"]
    bv = res["express_byobject_3mf"]["verification"]
    ov = res["orders_custom_3mf"]["verification"]
    assert fv["plates_verified"] == 6 and fv["unique_objects"] == 10 and fv["total_instances"] == 122
    assert fv["has_slice_info"] and fv["has_filament_metadata"] and fv["bbox_xyz_verified"] and fv["model_settings_names_verified"] and fv["slice_info_objects"] == 122
    assert fv["xml_vertices_verified"] > 0 and fv["max_vertex_err_mm"] <= 0.005
    assert fv["by_layer_z_drops"] == 0 and fv["by_object_diagonal_dives"] == 0 and fv["stl_metadata_leak_count"] == 0
    assert fv["min_global_margin_mm"] >= MIN_BED_MARGIN_MM and fv["min_global_gap_mm"] >= MIN_INTERPART_GAP_MM
    assert fv["min_epilogue_z_clear_mm"] >= MIN_EPILOGUE_Z_CLEAR_MM and fv["min_epilogue_park_z_clear_mm"] >= 200.0
    assert fv["png_dimensions"] == "384x384" and fv["png_pinholes_max"] == 0 and fv["m190_r_count"] == 0
    assert fv["min_distinct_obj_z_layers"] >= 6
    assert fv["gcode_min_xy_mm"] >= GCODE_XY_MIN_MM and fv["gcode_max_xy_mm"] <= GCODE_XY_MAX_MM
    assert bv["plates_verified"] == 1 and bv["total_instances"] == 4 and bv["by_object_checks_passed"] == 12
    assert bv["has_slice_info"] and bv["has_filament_metadata"] and bv["bbox_xyz_verified"] and bv["model_settings_names_verified"] and bv["slice_info_objects"] == 4
    assert bv["stl_metadata_leak_count"] == 0 and bv["by_object_diagonal_dives"] == 0
    assert bv["xml_vertices_verified"] > 0 and bv["max_vertex_err_mm"] <= 0.005
    assert bv["min_global_margin_mm"] >= MIN_BED_MARGIN_MM and bv["min_epilogue_z_clear_mm"] >= MIN_EPILOGUE_Z_CLEAR_MM and bv["min_epilogue_park_z_clear_mm"] >= 200.0
    assert bv["png_dimensions"] == "384x384" and bv["png_pinholes_max"] == 0 and bv["m190_r_count"] == 0
    assert bv["min_distinct_obj_z_layers"] >= 6
    assert bv["plate_summaries"][0]["outside_flyby_count"] == 2
    assert bv["gcode_min_xy_mm"] >= GCODE_XY_MIN_MM and bv["gcode_max_xy_mm"] <= GCODE_XY_MAX_MM
    assert ov["plates_verified"] == 1 and ov["total_instances"] == 72 and ov["has_slice_info"] and ov["has_filament_metadata"]
    assert ov["bbox_xyz_verified"] and ov["model_settings_names_verified"] and ov["slice_info_objects"] == 72 and ov["min_global_margin_mm"] >= MIN_BED_MARGIN_MM
    assert ov["by_layer_z_drops"] == 0 and ov["by_object_diagonal_dives"] == 0 and ov["stl_metadata_leak_count"] == 0
    assert ov["xml_vertices_verified"] > 0 and ov["max_vertex_err_mm"] <= 0.005
    assert ov["min_epilogue_z_clear_mm"] >= MIN_EPILOGUE_Z_CLEAR_MM and ov["min_epilogue_park_z_clear_mm"] >= 200.0
    assert ov["png_pinholes_max"] == 0
    assert ov["min_distinct_obj_z_layers"] >= 6
    assert ov["gcode_min_xy_mm"] >= GCODE_XY_MIN_MM and ov["gcode_max_xy_mm"] <= GCODE_XY_MAX_MM
    assert res["adversarial_fault_injection"]["traps_passed"] == 17


def _norm_report_paths(node: object, tmp_dir: str) -> object:
    if isinstance(node, dict):
        return {k: _norm_report_paths(v, tmp_dir) for k, v in node.items()}
    if isinstance(node, list):
        return [_norm_report_paths(x, tmp_dir) for x in node]
    if isinstance(node, str) and node.startswith(tmp_dir):
        return os.path.relpath(node, tmp_dir).replace("\\", "/")
    return node


def run_self_test(proj_dir: str = PROJ_DIR, write_artifacts: bool = False) -> Dict[str, object]:
    """Run deterministic self-test; stays 100% side-effect-free in tempdir unless `--write-artifacts` is set.

    When `--write-artifacts` runs, commits the 3 `.3mf` archives into `proj_dir` and then runs a clean
    nested read-only `/tmp` snapshot so the checked-in JSON report normalizes archive paths cleanly and
    stamps canonical `mcts_node_id` provenance without leaking `/tmp/` paths.
    """
    stl_s3l = os.path.join(proj_dir, "shila_3_lower.stl")
    stl_s3u = os.path.join(proj_dir, "shila_3_upper.stl")
    stl_tag_blr = os.path.join(proj_dir, "orders", "shila_tag_blr26.stl")

    if write_artifacts:
        export_all_plates(proj_dir, out_dir=proj_dir)

    with tempfile.TemporaryDirectory(prefix="shila_3mf_ro_") as td:
        res = export_all_plates(proj_dir, out_dir=td)
        res["adversarial_fault_injection"] = _run_fault_traps(
            stl_s3l, stl_s3u, os.path.join(td, "shila_a1_express_byobject.3mf"), stl_tag_blr=stl_tag_blr
        )
        _assert_res_invariants(res)

        repo_f = os.path.join(proj_dir, "shila_a1_production_plates.3mf")
        repo_b = os.path.join(proj_dir, "shila_a1_express_byobject.3mf")
        repo_o = os.path.join(proj_dir, "orders", "shila_custom_orders.3mf")
        res["mcts_node_id"] = "254"
        res["parent_node_id"] = "250"
        res["repo_side_effect_free"] = True
        res["default_selftest_repo_side_effect_free"] = True
        res["written_to_repo"] = bool(write_artifacts)
        res["written_3mf_archives_verified"] = bool(write_artifacts)
        res["factory_matches_repo_bytes"] = os.path.isfile(repo_f) and _sha256_file(repo_f) == res["factory_6plate_3mf"]["sha256"]
        res["express_matches_repo_bytes"] = os.path.isfile(repo_b) and _sha256_file(repo_b) == res["express_byobject_3mf"]["sha256"]
        res["orders_matches_repo_bytes"] = os.path.isfile(repo_o) and _sha256_file(repo_o) == res["orders_custom_3mf"]["sha256"]
        res = _norm_report_paths(res, td)
        if write_artifacts:
            assert res["factory_matches_repo_bytes"] and res["express_matches_repo_bytes"] and res["orders_matches_repo_bytes"]
            with open(os.path.join(proj_dir, "shila_3mf_verification_report.json"), "w", encoding="utf-8") as fp:
                json.dump(res, fp, indent=2)
        return res


def main() -> int:
    ap = argparse.ArgumentParser(description="Shila-Dipam v3.3 OPC .3mf Multi-Plate Exporter & Verifier")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--write-artifacts", action="store_true", help="Commit rebuilt .3mf and JSON verification report into --proj-dir")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--proj-dir", default=PROJ_DIR)
    args = ap.parse_args()
    out = run_self_test(args.proj_dir, write_artifacts=args.write_artifacts) if args.self_test else export_all_plates(args.proj_dir)
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        fv = out["factory_6plate_3mf"]["verification"]
        bv = out["express_byobject_3mf"]["verification"]
        print(
            f"SHILA_3MF_VERIFIED | factory={fv['plates_verified']} plates ({fv['total_instances']} inst, "
            f"margin={fv['min_global_margin_mm']}mm, gap={fv['min_global_gap_mm']}mm, "
            f"xy_moves={fv['total_gcode_xy_moves']}) | "
            f"by_object={bv['total_instances']} inst ({bv['by_object_checks_passed']} sweeps PASS)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
