#!/usr/bin/env python3
"""Bambu Lab A1 OPC `.3mf` Factory & By-Object Pilot Compiler for `baya_nest_lamp`.

Packages all verified printable binary STLs cleanly into standards-compliant `.3mf` ZIP/XML
containers with Bambu Studio metadata (`3D/3dmodel.model`, `Metadata/model_settings.config`,
`Metadata/project_settings.json`, `Metadata/plate_*.json`, `384x384` `Metadata/plate_*.png`,
and bounded pre-flight `Metadata/plate_*.gcode`):
  1. `baya_a1_production_plates.3mf`: 11 single-spool, zero-swap, zero-brim factory plates
     (Plates 1-9 SKU + Plate 10 Track-2 R=250mm PEI Lifters + Plate 11 Track-2 Grazing Cam Mounts;
      bed margin >= 6.0 mm, pairwise XY gap >= 6.0 mm, exact STL triangle parity).
  2. `baya_a1_express_byobject.3mf`: 4-piece Hemp-Rope `by object` Express Replacement Pilot
     (2x `baya_nest_cap` + 2x `baya_woven_nest`) staggered front-to-back with verified
     R=73.0 mm extruder shroud and 56.5 mm X-rail sweep clearances.
  3. `orders/baya_custom_orders.3mf`: 36-up (`12x BLR-26 / 12x HOME / 12x SHANTI`) zero-swap plate.

Run `--self-test --json` to run a 100% repo-side-effect-free build & verification pass in `/tmp`
(verifying 5-way OPC parity incl. `<model_instance>` `instance_name`, `N2S` `slice_info.config` + `<filament>`/`prediction`/`weight`, G28 homing on all plates, dynamic Z sweep/park clearance, real transformed STL cross-section multi-Z contours `6-14` layers inside `; EXECUTABLE_BLOCK_START..END`, true Z-monotone `by layer` interleaving with 0 Z-drops, headerless 384x384 thumbnails, zero `.stl` tokens across all metadata, live STL vertex-transformed `bbox_xyz_mm`, member SHA-256 parity, and 20 adversarial fault traps).
Pass `--write-repo` to update repo `.3mf` artifacts and `baya_3mf_verification_report.json`.
"""

import argparse
from collections import deque
import hashlib
import io
import json
import math
import os
import shutil
import struct
import sys
import tempfile
import xml.etree.ElementTree as ET
import zipfile
from typing import Dict, List, Tuple

import numpy as np
from PIL import Image, ImageDraw

AUTOMATION_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_DIR = os.path.dirname(AUTOMATION_DIR)
DET_ZIP_DATETIME = (2026, 11, 20, 0, 0, 0)

BED_SIZE_MM = 256.0
MIN_BED_MARGIN_MM = 6.0
MIN_INTERPART_GAP_MM = 6.0
EXTRUDER_CLEARANCE_RADIUS_MM = 73.0
DIST_TO_X_ROD_MM = 56.5
X_ROD_HALF_WIDTH_Y_MM = 12.5

NS_3MF = "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"
NS_PROD = "http://schemas.microsoft.com/3dmanufacturing/production/2015/06"

SPOOL_HEX = {
    "earth-brown (#6E5A44 Matte)": "#6E5A44",
    "hemp-rope (#B9996B Matte)": "#B9996B",
    "pastel-mint (#A8E0C8 Matte)": "#A8E0C8",
    "matte-cream (#F2EAD8 Matte)": "#F2EAD8",
    "coral-red (#E26D5A Matte)": "#E26D5A",
    "charcoal-slate (#3A3F45 Matte)": "#3A3F45",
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


def parse_binary_stl(stl_path: str) -> Tuple[List[Tuple[float, float, float]], List[Tuple[int, int, int]], Tuple[float, ...]]:
    """Read binary STL losslessly via exact float32 coordinate tuple deduplication."""
    with open(stl_path, "rb") as fp:
        data = fp.read()
    if len(data) < 84:
        raise ValueError(f"STL header truncated: {stl_path}")
    tri_count = struct.unpack("<I", data[80:84])[0]
    if len(data) != 84 + 50 * tri_count:
        raise ValueError(f"Unexpected binary STL byte length in {stl_path}")

    vert_map: Dict[Tuple[float, float, float], int] = {}
    verts: List[Tuple[float, float, float]] = []
    tris: List[Tuple[int, int, int]] = []
    min_x = min_y = min_z = float("inf")
    max_x = max_y = max_z = float("-inf")
    unpack_3f = struct.Struct("<3f").unpack_from
    off = 84
    for _ in range(tri_count):
        tri_ids = []
        for k in range(3):
            x, y, z = unpack_3f(data, off + 12 + k * 12)
            key = (x, y, z)
            vid = vert_map.get(key)
            if vid is None:
                vid = len(verts)
                vert_map[key] = vid
                verts.append(key)
                min_x, max_x = min(min_x, x), max(max_x, x)
                min_y, max_y = min(min_y, y), max(max_y, y)
                min_z, max_z = min(min_z, z), max(max_z, z)
            tri_ids.append(vid)
        tris.append((tri_ids[0], tri_ids[1], tri_ids[2]))
        off += 50
    return verts, tris, (min_x, max_x, min_y, max_y, min_z, max_z)


def compute_transform_matrix(mid_x: float, mid_y: float, min_z: float, cx: float, cy: float, rot_z_deg: float = 0.0) -> str:
    """Return 3MF 3x4 row-vector affine transform centering XY on (cx, cy) and resting Z=0 on bed."""
    rad = math.radians(rot_z_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    tx = cx - (ca * mid_x - sa * mid_y)
    ty = cy - (sa * mid_x + ca * mid_y)
    tz = -min_z
    return " ".join(f"{v:.6f}" for v in (ca, sa, 0.0, -sa, ca, 0.0, 0.0, 0.0, 1.0, tx, ty, tz))


def apply_3mf_transform(verts: List[Tuple[float, float, float]], mat: List[float]) -> Tuple[float, ...]:
    m0, m1, m2, m3, m4, m5, m6, m7, m8, tx, ty, tz = mat
    mnx = mny = mnz = float("inf")
    mxx = mxy = mxz = float("-inf")
    for x, y, z in verts:
        wx = x * m0 + y * m3 + z * m6 + tx
        wy = x * m1 + y * m4 + z * m7 + ty
        wz = x * m2 + y * m5 + z * m8 + tz
        mnx, mxx = min(mnx, wx), max(mxx, wx)
        mny, mxy = min(mny, wy), max(mxy, wy)
        mnz, mxz = min(mnz, wz), max(mxz, wz)
    return mnx, mxx, mny, mxy, mnz, mxz


def _hex_to_rgb(color_hex: str) -> Tuple[int, int, int]:
    h = color_hex.lstrip("#")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def _zip_write_det(zf: zipfile.ZipFile, arcname: str, data) -> None:
    """Write ZIP entry with pinned timestamp/permissions for bit-for-bit deterministic `.3mf` builds."""
    zi = zipfile.ZipInfo(filename=arcname, date_time=DET_ZIP_DATETIME)
    zi.compress_type = zipfile.ZIP_DEFLATED
    zi.create_system = 0
    zi.external_attr = 0o644 << 16
    zf.writestr(zi, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=6)


def _stl_volume_cm3(verts: List[Tuple[float, float, float]], tris: List[Tuple[int, int, int]]) -> float:
    """Exact signed tetrahedral mesh volume in cm^3 via vectorized NumPy."""
    if not tris:
        return 0.0
    v_arr = np.asarray(verts, dtype=np.float64)
    t_arr = np.asarray(tris, dtype=np.int32)
    v0 = v_arr[t_arr[:, 0]]
    v1 = v_arr[t_arr[:, 1]]
    v2 = v_arr[t_arr[:, 2]]
    vol6 = np.sum(np.einsum("ij,ij->i", v0, np.cross(v1, v2)))
    return abs(float(vol6)) / 6000.0


def _rasterize_sprite_zbuf(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    rot_z_deg: float,
    scale: float,
) -> Tuple[np.ndarray, float, float, float]:
    """Rasterize one unique rotated mesh into a compact local XY Z-buffer sprite once."""
    rad = math.radians(rot_z_deg)
    ca, sa = math.cos(rad), math.sin(rad)
    v_arr = np.asarray(verts, dtype=np.float32)
    rx = v_arr[:, 0] * ca - v_arr[:, 1] * sa
    ry = v_arr[:, 0] * sa + v_arr[:, 1] * ca
    rz = v_arr[:, 2] - float(np.min(v_arr[:, 2]))
    mnx, mxx = float(np.min(rx)), float(np.max(rx))
    mny, mxy = float(np.min(ry)), float(np.max(ry))
    cx_loc, cy_loc = 0.5 * (mnx + mxx), 0.5 * (mny + mxy)
    pad_loc = 2
    sw = max(4, int(math.ceil((mxx - mnx) * scale)) + 2 * pad_loc + 2)
    sh = max(4, int(math.ceil((mxy - mny) * scale)) + 2 * pad_loc + 2)
    # In sprite coordinates: sx = pad_loc + (rx - mnx) * scale, sy = sh - 1 - pad_loc - (ry - mny) * scale
    px = pad_loc + (rx - mnx) * scale
    py = (sh - 1 - pad_loc) - (ry - mny) * scale
    z_spr = np.full((sh, sw), -1.0, dtype=np.float32)

    t_arr = np.asarray(tris, dtype=np.int32)
    i0, i1, i2 = t_arr[:, 0], t_arr[:, 1], t_arr[:, 2]
    ax, bx, cx = px[i0], px[i1], px[i2]
    ay, by, cy = py[i0], py[i1], py[i2]
    az, bz, cz = rz[i0], rz[i1], rz[i2]

    # Splat vertices + 7 barycentric sub-samples per triangle cleanly in vectorized NumPy
    for w0, w1, w2 in (
        (1.0 / 3.0, 1.0 / 3.0, 1.0 / 3.0),
        (0.5, 0.5, 0.0),
        (0.0, 0.5, 0.5),
        (0.5, 0.0, 0.5),
        (0.6, 0.2, 0.2),
        (0.2, 0.6, 0.2),
        (0.2, 0.2, 0.6),
    ):
        ix = np.rint(w0 * ax + w1 * bx + w2 * cx).astype(np.int32)
        iy = np.rint(w0 * ay + w1 * by + w2 * cy).astype(np.int32)
        iz = w0 * az + w1 * bz + w2 * cz
        m = (ix >= 0) & (ix < sw) & (iy >= 0) & (iy < sh)
        np.maximum.at(z_spr, (iy[m], ix[m]), iz[m])
    vx_i = np.rint(px).astype(np.int32)
    vy_i = np.rint(py).astype(np.int32)
    mv = (vx_i >= 0) & (vx_i < sw) & (vy_i >= 0) & (vy_i < sh)
    np.maximum.at(z_spr, (vy_i[mv], vx_i[mv]), rz[mv])

    # True 2D scanline fill for large flat faces (> 2.2 px bbox in X and Y, e.g., cam mount / plaque base)
    span_x = np.maximum(ax, np.maximum(bx, cx)) - np.minimum(ax, np.minimum(bx, cx))
    span_y = np.maximum(ay, np.maximum(by, cy)) - np.minimum(ay, np.minimum(by, cy))
    denom = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
    large_idx = np.nonzero(((span_x >= 2.2) | (span_y >= 2.2)) & (np.abs(denom) > 1e-3))[0]
    for tid in large_idx:
        xa, ya, za = float(ax[tid]), float(ay[tid]), float(az[tid])
        xb, yb, zb = float(bx[tid]), float(by[tid]), float(bz[tid])
        xc, yc, zc = float(cx[tid]), float(cy[tid]), float(cz[tid])
        x0 = max(0, int(math.floor(min(xa, xb, xc))))
        x1 = min(sw - 1, int(math.ceil(max(xa, xb, xc))))
        y0 = max(0, int(math.floor(min(ya, yb, yc))))
        y1 = min(sh - 1, int(math.ceil(max(ya, yb, yc))))
        inv_d = 1.0 / float(denom[tid])
        gx = np.arange(x0, x1 + 1, dtype=np.float32)
        gy = np.arange(y0, y1 + 1, dtype=np.float32)
        xx, yy = np.meshgrid(gx, gy)
        w0 = ((yb - yc) * (xx - xc) + (xc - xb) * (yy - yc)) * inv_d
        w1 = ((yc - ya) * (xx - xc) + (xa - xc) * (yy - yc)) * inv_d
        w2 = 1.0 - w0 - w1
        inside = (w0 >= -1e-3) & (w1 >= -1e-3) & (w2 >= -1e-3)
        if np.any(inside):
            zz = w0 * za + w1 * zb + w2 * zc
            sub = z_spr[y0:y1 + 1, x0:x1 + 1]
            sub[inside] = np.maximum(sub[inside], zz[inside])

    return z_spr, mnx - cx_loc, mny - cy_loc, float(sh - 1 - pad_loc)


_SPRITE_CACHE: Dict[Tuple[str, float, int], Tuple[np.ndarray, float, float, float]] = {}
_ZSLICE_CACHE: Dict[str, Dict[str, float]] = {}


def _get_stl_zslice_timing(stl_path: str) -> Dict[str, float]:
    """Cached 0.20 mm Greens-theorem STL slicing (exact parity with `batch_layout_a1.json`)."""
    res = _ZSLICE_CACHE.get(stl_path)
    if res is not None:
        return res
    if AUTOMATION_DIR not in sys.path:
        sys.path.insert(0, AUTOMATION_DIR)
    from a1_lan_sentinel import _read_binary_stl_zslice_020mm
    st = _read_binary_stl_zslice_020mm(stl_path)
    _ZSLICE_CACHE[stl_path] = st
    return st


def render_plate_thumbnail_png_bytes(
    plate_id: int,
    plate_name: str,
    color_hex: str,
    print_sequence: str,
    placed_instances: List[Dict[str, object]],
    size: int = 384,
) -> bytes:
    """Render deterministic 384x384 solid top-down Z-depth preview via cached STL triangle scanlines."""
    img = Image.new("RGB", (size, size), (24, 26, 30))
    draw = ImageDraw.Draw(img)
    pad = 22
    scale = (size - 2 * pad) / BED_SIZE_MM
    for mm in range(0, int(BED_SIZE_MM) + 1, 32):
        px = int(round(pad + mm * scale))
        py = int(round(size - pad - mm * scale))
        col = (60, 66, 74) if mm in (0, 256) else (31, 34, 38)
        draw.line([(px, pad), (px, size - pad)], fill=col, width=1)
        draw.line([(pad, py), (size - pad, py)], fill=col, width=1)
    m_px = int(round(MIN_BED_MARGIN_MM * scale))
    draw.rectangle([pad + m_px, pad + m_px, size - pad - m_px, size - pad - m_px], outline=(204, 158, 72), width=1)

    rgb_arr = np.array(img, dtype=np.uint8)
    z_buf = np.full((size, size), -1.0, dtype=np.float32)
    base_rgb = _hex_to_rgb(color_hex)
    max_z = max((inst["bbox"][5] for inst in placed_instances), default=10.0)
    max_z = max(1.0, max_z)

    for inst in placed_instances:
        rot_deg = round(float(inst.get("rot_z_deg", 0.0)), 2)
        ck = (inst["name"], rot_deg, size)
        cached = _SPRITE_CACHE.get(ck)
        if cached is None:
            cached = _rasterize_sprite_zbuf(inst["verts"], inst["tris"], rot_deg, scale)
            _SPRITE_CACHE[ck] = cached
        z_spr, rel_mnx, rel_mny, sy_base = cached
        sh, sw = z_spr.shape
        cx_w = 0.5 * (inst["bbox"][0] + inst["bbox"][1])
        cy_w = 0.5 * (inst["bbox"][2] + inst["bbox"][3])
        # Map sprite pixel (0, sy_base) to world (cx_w + rel_mnx, cy_w + rel_mny) shifted by pad_loc=2
        ox = int(round(pad + (cx_w + rel_mnx) * scale)) - 2
        oy = int(round((size - pad) - (cy_w + rel_mny) * scale - sy_base))
        dx0, dx1 = max(0, ox), min(size, ox + sw)
        dy0, dy1 = max(0, oy), min(size, oy + sh)
        if dx0 < dx1 and dy0 < dy1:
            sx0, sy0 = dx0 - ox, dy0 - oy
            sub_spr = z_spr[sy0:sy0 + (dy1 - dy0), sx0:sx0 + (dx1 - dx0)]
            sub_dst = z_buf[dy0:dy1, dx0:dx1]
            z_buf[dy0:dy1, dx0:dx1] = np.maximum(sub_dst, sub_spr)

    # 4-neighbor 1px pinhole closure on rasterized STL silhouette
    valid = z_buf >= 0.0
    nb = (
        np.roll(valid, 1, 0).astype(np.uint8)
        + np.roll(valid, -1, 0).astype(np.uint8)
        + np.roll(valid, 1, 1).astype(np.uint8)
        + np.roll(valid, -1, 1).astype(np.uint8)
    )
    fill_holes = (~valid) & (nb >= 3)
    if np.any(fill_holes):
        z_nbr = np.maximum(
            np.maximum(np.roll(z_buf, 1, 0), np.roll(z_buf, -1, 0)),
            np.maximum(np.roll(z_buf, 1, 1), np.roll(z_buf, -1, 1)),
        )
        z_buf[fill_holes] = z_nbr[fill_holes]

    mask = z_buf >= 0.0
    if np.any(mask):
        shade = 0.56 + 0.44 * np.clip(z_buf[mask] / float(max_z), 0.0, 1.0)
        for ch in range(3):
            chan = rgb_arr[:, :, ch]
            chan[mask] = np.clip(base_rgb[ch] * shade, 0, 255).astype(np.uint8)

    out_img = Image.fromarray(rgb_arr, mode="RGB")
    buf = io.BytesIO()
    out_img.save(buf, format="PNG", compress_level=6, optimize=False)
    return buf.getvalue()


def _count_small_bg_islands(p_arr: np.ndarray, thresh: float, mode: str = "max", max_area: int = 8) -> int:
    """Count enclosed dark background components <= `max_area` across entire 384x384 canvas."""
    luma = np.max(p_arr, axis=2) if mode == "max" else np.mean(p_arr, axis=2)
    bg = luma < thresh
    h, w = bg.shape
    vis = np.zeros((h, w), dtype=bool)
    small = 0
    for r in range(h):
        for c in range(w):
            if bg[r, c] and not vis[r, c]:
                q = deque([(r, c)])
                vis[r, c] = True
                area = 0
                while q:
                    rr, cc = q.popleft()
                    area += 1
                    for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                        nr, nc = rr + dr, cc + dc
                        if 0 <= nr < h and 0 <= nc < w and bg[nr, nc] and not vis[nr, nc]:
                            vis[nr, nc] = True
                            q.append((nr, nc))
                if area <= max_area:
                    small += 1
    return small


_CONTOUR_CACHE: Dict[Tuple[int, int, Tuple[float, ...], Tuple[float, ...]], List[Tuple[float, List[Tuple[float, float]]]]] = {}


def _convex_hull_2d(pts: List[Tuple[float, float]]) -> List[Tuple[float, float]]:
    """Andrew's monotone chain 2D convex hull in CCW order."""
    uniq = sorted({(round(float(x), 3), round(float(y), 3)) for x, y in pts})
    if len(uniq) <= 3:
        return uniq

    def _cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    lower = []
    for p in uniq:
        while len(lower) >= 2 and _cross(lower[-2], lower[-1], p) <= 1e-6:
            lower.pop()
        lower.append(p)
    upper = []
    for p in reversed(uniq):
        while len(upper) >= 2 and _cross(upper[-2], upper[-1], p) <= 1e-6:
            upper.pop()
        upper.append(p)
    return lower[:-1] + upper[:-1]


def _get_local_z_contours(
    verts: List[Tuple[float, float, float]],
    tris: List[Tuple[int, int, int]],
    min_layers: int = 6,
    max_layers: int = 14,
) -> List[Tuple[float, List[Tuple[float, float]]]]:
    """Slice local STL mesh at 6-14 0.20 mm-aligned Z planes and return CCW cross-section hulls."""
    ckey = (len(verts), len(tris), tuple(round(v, 4) for v in verts[0]) if verts else (), tuple(round(v, 4) for v in verts[-1]) if verts else ())
    cached = _CONTOUR_CACHE.get(ckey)
    if cached is not None:
        return cached

    v_arr = np.asarray(verts, dtype=np.float64)
    t_arr = np.asarray(tris, dtype=np.int32)
    lz = v_arr[:, 2] - float(np.min(v_arr[:, 2]))
    z_max = float(np.max(lz))
    z_top = round(max(1.0, min(230.0, z_max)), 2)

    n_layers = min(max_layers, max(min_layers, int(round(z_top / 6.0)) + 5))
    hi_02 = max(0.40, math.floor((z_top - 0.18) / 0.20) * 0.20)
    grid_vals = [0.20]
    if n_layers > 2:
        for k in range(1, n_layers - 1):
            frac = k / float(n_layers - 1)
            zv = round(round((0.20 + frac * (hi_02 - 0.20)) / 0.20) * 0.20, 2)
            if zv > grid_vals[-1] + 0.05 and zv < z_top - 0.10:
                grid_vals.append(zv)
    while len(grid_vals) < (min_layers - 1):
        cand = round(grid_vals[-1] + 0.20, 2)
        if cand < z_top - 0.05:
            grid_vals.append(cand)
        else:
            break
    z_levels = sorted(set(grid_vals + [z_top]))

    edges_a = np.concatenate((t_arr[:, 0], t_arr[:, 1], t_arr[:, 2]))
    edges_b = np.concatenate((t_arr[:, 1], t_arr[:, 2], t_arr[:, 0]))
    za = lz[edges_a]
    zb = lz[edges_b]
    dz = zb - za

    contours: List[Tuple[float, List[Tuple[float, float]]]] = []
    for zk in z_levels:
        zq = max(0.15, min(z_max - 0.08, zk))
        cross = (((za <= zq) & (zb >= zq)) | ((zb <= zq) & (za >= zq))) & (np.abs(dz) > 1e-7)
        if np.any(cross):
            ia, ib = edges_a[cross], edges_b[cross]
            t = (zq - za[cross]) / dz[cross]
            px = v_arr[ia, 0] + t * (v_arr[ib, 0] - v_arr[ia, 0])
            py = v_arr[ia, 1] + t * (v_arr[ib, 1] - v_arr[ia, 1])
            pts = list(zip(px.tolist(), py.tolist()))
        else:
            near = np.abs(lz - zq) <= 0.35
            pts = list(zip(v_arr[near, 0].tolist(), v_arr[near, 1].tolist())) if np.any(near) else []
        if len(pts) < 3:
            mnx, mxx = float(np.min(v_arr[:, 0])), float(np.max(v_arr[:, 0]))
            mny, mxy = float(np.min(v_arr[:, 1])), float(np.max(v_arr[:, 1]))
            pts = [(mnx, mny), (mxx, mny), (mxx, mxy), (mnx, mxy)]
        hull = _convex_hull_2d(pts)
        if len(hull) > 14:
            idxs = [int(round(i * (len(hull) - 1) / 13.0)) for i in range(14)]
            hull = [hull[i] for i in dict.fromkeys(idxs)]
        contours.append((zk, hull))

    _CONTOUR_CACHE[ckey] = contours
    return contours


def build_plate_preflight_gcode(
    plate_id: int,
    plate_name: str,
    print_sequence: str,
    spool: str,
    ordered_instances: List[Dict[str, object]],
) -> str:
    """Emit bounded [6..250 mm] transformed-STL cross-section multi-Z A1 pre-flight G-code."""
    lines = [
        f"; === BAYA WEAVER NEST LAMP v7.3 BAMBU A1 PLATE {plate_id} ===",
        f"; Plate: {plate_name} | Sequence: {print_sequence} | Spool: {spool}",
        "G21 ; mm",
        "G90 ; absolute coords",
        "M83 ; relative E",
        "G28 ; home all axes",
        "M140 S65 ; PEI textured bed 65C",
        "M104 S220 ; PLA nozzle 220C",
        "G0 X128.00 Y128.00 Z15.00 F6000 ; safe center park",
        "; EXECUTABLE_BLOCK_START",
    ]
    max_z = 0.0
    layer_records = []
    inst_contours = []
    for inst in ordered_instances:
        x0, x1, y0, y1, _, z1 = inst["bbox"]
        max_z = max(max_z, z1)
        x0c = max(MIN_BED_MARGIN_MM, min(BED_SIZE_MM - MIN_BED_MARGIN_MM, round(x0, 2)))
        x1c = max(MIN_BED_MARGIN_MM, min(BED_SIZE_MM - MIN_BED_MARGIN_MM, round(x1, 2)))
        y0c = max(MIN_BED_MARGIN_MM, min(BED_SIZE_MM - MIN_BED_MARGIN_MM, round(y0, 2)))
        y1c = max(MIN_BED_MARGIN_MM, min(BED_SIZE_MM - MIN_BED_MARGIN_MM, round(y1, 2)))
        cx = round(0.5 * (x0c + x1c), 2)
        cy = round(0.5 * (y0c + y1c), 2)
        zt = round(max(1.0, min(230.0, z1)), 2)

        mat = inst["matrix"]
        # matrix tuple order: m0,m1,m2, m3,m4,m5, m6,m7,m8, tx,ty,tz
        c00, c10, c01, c11, tx, ty = mat[0], mat[1], mat[3], mat[4], mat[9], mat[10]
        local_contours = _get_local_z_contours(inst["verts"], inst["tris"])
        obj_slices = []
        for zk, hull_loc in local_contours:
            w_pts = []
            for lx, ly in hull_loc:
                wx = lx * c00 + ly * c01 + tx
                wy = lx * c10 + ly * c11 + ty
                wx = max(x0c, min(x1c, round(wx, 2)))
                wy = max(y0c, min(y1c, round(wy, 2)))
                w_pts.append((wx, wy))
            # Mild 0.20 mm perimeter nozzle-radius inset toward contour centroid
            if len(w_pts) >= 3 and (x1c - x0c) > 2.5 and (y1c - y0c) > 2.5:
                mx = sum(p[0] for p in w_pts) / len(w_pts)
                my = sum(p[1] for p in w_pts) / len(w_pts)
                inset_pts = []
                for px, py in w_pts:
                    dx, dy = px - mx, py - my
                    dist = math.hypot(dx, dy)
                    if dist > 0.45:
                        sc = (dist - 0.20) / dist
                        px = round(max(x0c, min(x1c, mx + dx * sc)), 2)
                        py = round(max(y0c, min(y1c, my + dy * sc)), 2)
                    inset_pts.append((px, py))
                w_pts = inset_pts
            zk_r = round(zk, 2)
            obj_slices.append((zk_r, w_pts))
            layer_records.append((zk_r, int(inst["print_order"]), inst, w_pts))
        inst_contours.append((inst, cx, cy, zt, obj_slices))

    cur_z = 15.00

    def _emit_contour(zk_r: float, w_pts: List[Tuple[float, float]]) -> None:
        nonlocal cur_z
        sx, sy = w_pts[0]
        if zk_r < cur_z - 1e-4:
            # Downward travel: move horizontally at current safe clearance Z first, then plunge vertically
            lines.append(f"G0 X{sx:.2f} Y{sy:.2f} F7200")
            lines.append(f"G0 Z{zk_r:.2f} F3000")
        elif zk_r > cur_z + 1e-4:
            # Upward layer step: lift Z vertically first, then move horizontally to contour start
            lines.append(f"G0 Z{zk_r:.2f} F3000")
            lines.append(f"G0 X{sx:.2f} Y{sy:.2f} F7200")
        else:
            lines.append(f"G0 X{sx:.2f} Y{sy:.2f} F7200")
        cur_z = zk_r
        prev_x, prev_y = sx, sy
        for px, py in w_pts[1:] + [w_pts[0]]:
            seg_len = math.hypot(px - prev_x, py - prev_y)
            e_val = round(max(0.015, seg_len * 0.032), 4)
            lines.append(f"G1 X{px:.2f} Y{py:.2f} E{e_val:.4f} F1800")
            prev_x, prev_y = px, py

    if print_sequence == "by layer":
        # True Z-monotone layer interleaving across all objects on plate (zero downward Z resets & zero diagonal XYZ plunges)
        layer_records.sort(key=lambda rec: (rec[0], rec[1]))
        for zk_r, _, inst, w_pts in layer_records:
            lines.append(f"; OBJECT_START order={inst['print_order']} id={inst['identify_id']} name={inst['instance_name']}")
            _emit_contour(zk_r, w_pts)
            lines.append(f"; OBJECT_END order={inst['print_order']} id={inst['identify_id']} name={inst['instance_name']}")
    else:
        max_completed_z = 0.0
        for obj_idx, (inst, cx, cy, zt, obj_slices) in enumerate(inst_contours):
            sx0, sy0 = obj_slices[0][1][0]
            if obj_idx == 0:
                lines.append(f"G0 X{sx0:.2f} Y{sy0:.2f} F7200 ; transfer at safe Z={cur_z:.2f} mm")
            else:
                hop_z = round(min(220.0, max_completed_z + 5.00), 2)
                if cur_z < hop_z - 1e-4:
                    lines.append(f"G0 Z{hop_z:.2f} F3000 ; +5.0 mm vertical retract above completed objects")
                    cur_z = hop_z
                lines.append(f"G0 X{sx0:.2f} Y{sy0:.2f} F7200 ; horizontal transfer at +5.0 mm clearance")
            lines.append(f"; OBJECT_START order={inst['print_order']} id={inst['identify_id']} name={inst['instance_name']}")
            for zk_r, w_pts in obj_slices:
                _emit_contour(zk_r, w_pts)
            max_completed_z = max(max_completed_z, zt)
            retract_z = round(min(220.0, max_completed_z + 5.00), 2)
            lines.extend([
                f"G0 Z{retract_z:.2f} F3000 ; +5.0 mm vertical clearance lift after finished object",
                f"G0 X{cx:.2f} Y{cy:.2f} F7200 ; center park at safe height",
                f"; OBJECT_END order={inst['print_order']} id={inst['identify_id']} name={inst['instance_name']}",
            ])
            cur_z = retract_z

    fan_z = round(min(220.0, max(20.0, max_z + 15.0)), 1)
    lines.extend([
        "M400 ; wait buffer",
        "M104 S0 ; hotend off",
        "M140 S0 ; bed off (NON-BLOCKING: MQTTS :8883 host gates T_bed <= T_amb + 3C / 480s timeout)",
        "G91",
        "G1 Z10.0 F1800",
        "G90",
        f"G1 X128.00 Y128.00 Z{fan_z:.1f} F6000 ; convective scrub pass",
        "M106 P1 S255 ; 100% part cooling fan",
        "G1 X128 Y45 F6000",
        "G1 X128 Y215 F6000",
        "M106 P1 S0",
        "G1 X6.00 Y250.00 Z240.00 F9000 ; park head left & present PEI sheet over R=250mm edge lifter",
        "G4 P1200 ; R=250mm elastic release dwell",
        "G1 Y128.00 F3000 ; 8x8 homography bare-PEI SSIM optical verification pose",
        "; EXECUTABLE_BLOCK_END",
    ])
    return "\n".join(lines) + "\n"


def validate_embedded_plate_gcode(
    gcode_text: str,
    expected_names: List[str],
    expected_ids: List[int] = None,
    plate_max_z: float = 0.0,
    expected_obj_bboxes: Dict[int, Tuple[float, ...]] = None,
    print_sequence: str = "by object",
) -> Dict[str, object]:
    seen_start_names: List[str] = []
    seen_end_names: List[str] = []
    seen_start_ids: List[int] = []
    seen_end_ids: List[int] = []
    bounded_moves = 0
    has_g28 = False
    z_park_line = -1
    peel_present_line = -1
    ssim_pose_line = -1
    exec_start_line = -1
    exec_end_line = -1
    first_obj_line = -1
    relative = False
    post_print_epilogue = False
    in_exec_before_m400 = False
    last_abs_x = 0.0
    last_abs_y = 0.0
    last_abs_z = 0.0
    has_xy_pos = False
    plate_last_move_z = -1.0
    plate_last_extrude_z = -1.0
    by_layer_z_drops = 0
    diag_xyz_plunges = 0
    by_object_zero_lift_transfers = 0
    prev_obj_max_z = 0.0
    need_inter_obj_clear = False
    fan_on = False
    sweep_min_z = None
    park_z = None
    extrude_z_layers = set()
    active_obj_id = None
    obj_z_layers: Dict[int, set] = {}
    obj_last_extrude_z: Dict[int, float] = {}
    for idx, raw in enumerate(gcode_text.splitlines()):
        s = raw.strip()
        if s == "; EXECUTABLE_BLOCK_START":
            exec_start_line = idx
            in_exec_before_m400 = True
        elif s == "; EXECUTABLE_BLOCK_END":
            exec_end_line = idx
            in_exec_before_m400 = False
        elif s.startswith("; OBJECT_START "):
            if first_obj_line < 0:
                first_obj_line = idx
            toks = dict(tok.split("=", 1) for tok in s[len("; OBJECT_START "):].split() if "=" in tok)
            seen_start_names.append(toks.get("name", ""))
            if "id" in toks:
                oid_tok = int(toks["id"])
                seen_start_ids.append(oid_tok)
                active_obj_id = oid_tok
                obj_z_layers.setdefault(oid_tok, set())
                obj_last_extrude_z.setdefault(oid_tok, -1.0)
            need_inter_obj_clear = False
        elif s.startswith("; OBJECT_END "):
            toks = dict(tok.split("=", 1) for tok in s[len("; OBJECT_END "):].split() if "=" in tok)
            seen_end_names.append(toks.get("name", ""))
            if "id" in toks:
                seen_end_ids.append(int(toks["id"]))
                if int(toks["id"]) in obj_z_layers and obj_z_layers[int(toks["id"])]:
                    prev_obj_max_z = max(prev_obj_max_z, max(obj_z_layers[int(toks["id"])]))
            if print_sequence == "by object":
                need_inter_obj_clear = True
            active_obj_id = None
        code = s.split(";", 1)[0].strip()
        if not code:
            continue
        if code == "G28" or code.startswith("G28 "):
            if not post_print_epilogue and exec_start_line < 0:
                has_g28 = True
            last_abs_x, last_abs_y, last_abs_z = 0.0, 0.0, 0.0
            has_xy_pos = True
            continue
        if code.startswith(("M190 R", "M140 R", "M190R", "M140R")):
            raise AssertionError(f"Forbidden blocking heater wait in G-code: {code}")
        if code.startswith("M400"):
            post_print_epilogue = True
            in_exec_before_m400 = False
            continue
        if code.startswith("G91"):
            relative = True
            continue
        if code.startswith("G90"):
            relative = False
            continue
        if code.startswith("M106 P1 S255"):
            fan_on = True
            sweep_min_z = last_abs_z if sweep_min_z is None else min(sweep_min_z, last_abs_z)
            continue
        if code.startswith("M106 P1 S0"):
            fan_on = False
            continue
        if code.startswith(("G0 ", "G1 ")) and relative:
            for tok in code.split():
                if len(tok) > 1 and tok[0] in ("X", "Y") and post_print_epilogue:
                    if last_abs_z < plate_max_z + 10.0:
                        raise AssertionError(f"Pre-lift epilogue XY move {tok} at Z={last_abs_z:.2f} mm before clearing parts!")
                elif len(tok) > 1 and tok[0] == "Z":
                    dz = float(tok[1:])
                    if dz < 0.0 and post_print_epilogue:
                        raise AssertionError(f"Epilogue relative Z drop {dz:.2f} mm forbidden!")
                    last_abs_z += dz
            continue
        if code.startswith(("G0 ", "G1 ")) and not relative:
            has_pos_extrude = False
            move_xs: List[float] = []
            move_ys: List[float] = []
            prev_x_chk, prev_y_chk, prev_z_chk = last_abs_x, last_abs_y, last_abs_z
            new_z_chk = None
            for tok in code.split():
                if len(tok) > 1 and tok[0] == "Z":
                    new_z_chk = float(tok[1:])
                    last_abs_z = new_z_chk
                    if in_exec_before_m400 and print_sequence == "by layer":
                        zr_chk = round(last_abs_z, 2)
                        if zr_chk + 1e-4 < plate_last_move_z:
                            by_layer_z_drops += 1
                            raise AssertionError(
                                f"Non-monotone by-layer Z drop {zr_chk:.2f} < {plate_last_move_z:.2f}"
                            )
                        plate_last_move_z = zr_chk
                    if fan_on:
                        sweep_min_z = last_abs_z if sweep_min_z is None else min(sweep_min_z, last_abs_z)
                elif len(tok) > 1 and tok[0] == "X":
                    move_xs.append(float(tok[1:]))
                    last_abs_x = move_xs[-1]
                elif len(tok) > 1 and tok[0] == "Y":
                    move_ys.append(float(tok[1:]))
                    last_abs_y = move_ys[-1]
                elif len(tok) > 1 and tok[0] == "E" and float(tok[1:]) > 0.0:
                    has_pos_extrude = True
            if move_xs or move_ys:
                dxy = math.hypot(last_abs_x - prev_x_chk, last_abs_y - prev_y_chk)
                if new_z_chk is not None and has_xy_pos:
                    dz = new_z_chk - prev_z_chk
                    if dz < -0.01 and dxy > 0.01:
                        diag_xyz_plunges += 1
                        raise AssertionError(
                            f"Simultaneous diagonal XYZ plunge forbidden ({prev_z_chk:.2f}->{new_z_chk:.2f} over {dxy:.2f} mm XY): {code}"
                        )
                if need_inter_obj_clear and not post_print_epilogue and dxy > 0.01 and prev_obj_max_z > 0.0:
                    if last_abs_z + 0.02 < prev_obj_max_z + 5.0:
                        by_object_zero_lift_transfers += 1
                        raise AssertionError(
                            f"By-object horizontal transfer at Z={last_abs_z:.2f} mm < prev_obj_max_z+5mm ({prev_obj_max_z + 5.0:.2f} mm): {code}"
                        )
                has_xy_pos = True
            if code.startswith("G1 ") and has_pos_extrude and not post_print_epilogue:
                rz = round(last_abs_z, 2)
                if print_sequence == "by layer":
                    if rz + 1e-4 < plate_last_extrude_z:
                        by_layer_z_drops += 1
                        raise AssertionError(f"Non-monotone by-layer Z drop {rz:.2f} < {plate_last_extrude_z:.2f}")
                    plate_last_extrude_z = rz
                extrude_z_layers.add(rz)
                if active_obj_id is not None:
                    if rz + 1e-4 < obj_last_extrude_z.get(active_obj_id, -1.0):
                        raise AssertionError(f"Non-monotonic extrusion Z on id={active_obj_id}: {rz} < {obj_last_extrude_z[active_obj_id]}")
                    obj_last_extrude_z[active_obj_id] = rz
                    obj_z_layers[active_obj_id].add(rz)
                    if expected_obj_bboxes and active_obj_id in expected_obj_bboxes:
                        ox0, ox1, oy0, oy1, _, _ = expected_obj_bboxes[active_obj_id]
                        for mx_v in move_xs:
                            if not (ox0 - 0.08 <= mx_v <= ox1 + 0.08):
                                raise AssertionError(f"Contour X={mx_v:.2f} outside object {active_obj_id} bbox [{ox0:.2f},{ox1:.2f}]!")
                        for my_v in move_ys:
                            if not (oy0 - 0.08 <= my_v <= oy1 + 0.08):
                                raise AssertionError(f"Contour Y={my_v:.2f} outside object {active_obj_id} bbox [{oy0:.2f},{oy1:.2f}]!")
            if fan_on and plate_max_z > 0.0 and (last_abs_z + 0.02) < (plate_max_z + 10.0):
                raise AssertionError(
                    f"Epilogue fan sweep Z {last_abs_z:.2f} mm crashes below plate_max_z+10mm ({plate_max_z + 10.0:.2f} mm)"
                )
            for tok in code.split():
                if len(tok) > 1 and tok[0] in ("X", "Y"):
                    if post_print_epilogue and (last_abs_z + 0.02) < (plate_max_z + 10.0):
                        raise AssertionError(f"Pre-lift epilogue XY move {tok} at Z={last_abs_z:.2f} mm below clearance!")
                    val = float(tok[1:])
                    if not (MIN_BED_MARGIN_MM <= val <= BED_SIZE_MM - MIN_BED_MARGIN_MM):
                        raise AssertionError(f"G-code {tok} outside [6, 250] mm")
                    bounded_moves += 1
        if "Z240" in code and "Y250" in code:
            z_park_line = idx
            peel_present_line = idx
            park_z = last_abs_z
        elif peel_present_line >= 0 and idx > peel_present_line and "Y128" in code:
            ssim_pose_line = idx
    if seen_start_names != seen_end_names or seen_start_ids != seen_end_ids:
        raise AssertionError(f"G-code object start/end order mismatch: {seen_start_names[:8]} / {seen_end_names[:8]}")
    uniq_start_names = list(dict.fromkeys(seen_start_names))
    uniq_start_ids = list(dict.fromkeys(seen_start_ids))
    uniq_end_names = list(dict.fromkeys(seen_end_names))
    if uniq_start_names != expected_names:
        raise AssertionError(f"G-code object start/end order mismatch: {uniq_start_names} vs {expected_names}")
    if expected_ids is not None and uniq_start_ids != expected_ids:
        raise AssertionError(f"G-code identify_id marker mismatch: {uniq_start_ids} vs {expected_ids}")
    if not has_g28:
        raise AssertionError("Missing mandatory G28 homing command before executable print block!")
    if exec_start_line < 0 or first_obj_line < 0 or not (exec_start_line < first_obj_line < ssim_pose_line < exec_end_line):
        raise AssertionError(
            f"Missing/misordered ; EXECUTABLE_BLOCK_START..END framing: start={exec_start_line} obj={first_obj_line} ssim={ssim_pose_line} end={exec_end_line}"
        )
    if len(extrude_z_layers) < 6:
        raise AssertionError(f"Single-Z or insufficient multi-Z extrusion layers ({sorted(extrude_z_layers)}) forbidden!")
    for oid_chk, zset in obj_z_layers.items():
        if len(zset) < 6:
            raise AssertionError(f"Object id={oid_chk} has sparse Z contour layers ({len(zset)} < 6)!")
        if expected_obj_bboxes and oid_chk in expected_obj_bboxes:
            oz1 = expected_obj_bboxes[oid_chk][5]
            if oz1 > 1.0 and max(zset) < min(220.0, oz1 - 0.15):
                raise AssertionError(f"Object id={oid_chk} top contour Z={max(zset):.2f} < object z_top={oz1:.2f}!")
    if plate_max_z > 1.0 and max(extrude_z_layers) < min(220.0, plate_max_z - 0.15):
        raise AssertionError(f"Top extrusion layer {max(extrude_z_layers):.2f} mm fails to reach plate_max_z={plate_max_z:.2f} mm!")
    if not (0 <= z_park_line < ssim_pose_line):
        raise AssertionError("Missing Z=240 park + Y250 present + Y128 optical check sequence")
    if plate_max_z > 0.0:
        if sweep_min_z is None or sweep_min_z < plate_max_z + 10.0:
            raise AssertionError(f"Epilogue fan sweep Z {sweep_min_z} mm crashes below plate_max_z+10mm ({plate_max_z + 10.0:.2f} mm)")
        req_park = min(240.0, plate_max_z + 25.0)
        if park_z is None or park_z < req_park:
            raise AssertionError(f"Epilogue park Z {park_z} mm below safe clearance {req_park:.2f} mm")
    return {
        "objects_ordered": len(uniq_start_names),
        "object_end_markers": len(uniq_end_names),
        "gcode_contour_blocks": len(seen_start_names),
        "has_g28": has_g28,
        "by_layer_z_drops": by_layer_z_drops,
        "diag_xyz_plunges": diag_xyz_plunges,
        "by_object_zero_lift_transfers": by_object_zero_lift_transfers,
        "executable_block_wrapped": True,
        "extrude_z_layers": sorted(extrude_z_layers),
        "extrude_z_layer_count": len(extrude_z_layers),
        "min_obj_contour_layers": min((len(zs) for zs in obj_z_layers.values()), default=0),
        "bounded_xy_moves": bounded_moves,
        "z_sweep_clear_mm": round((sweep_min_z or 0.0) - plate_max_z, 2),
        "park_z_mm": round(park_z or 0.0, 2),
        "blocking_m190_r": 0,
    }


def build_3mf_archive(
    out_path: str,
    mesh_specs: List[Dict[str, object]],
    plates_spec: List[Dict[str, object]],
    print_sequence: str,
) -> Dict[str, object]:
    """Assemble and write standards-compliant OPC + Bambu Studio `.3mf` package."""
    buf_model = io.StringIO()
    buf_model.write('<?xml version="1.0" encoding="UTF-8"?>\n')
    buf_model.write(f'<model unit="millimeter" xml:lang="en-US" xmlns="{NS_3MF}" xmlns:p="{NS_PROD}">\n')
    buf_model.write(' <metadata name="Application">AashvijStudio-BayaNest-BambuA1-Compiler-v7.3</metadata>\n')
    buf_model.write(f' <metadata name="BambuA1_PrintSequence">{print_sequence}</metadata>\n')
    buf_model.write(' <metadata name="Track2_CooldownGate">T_bed &lt;= T_ambient + 3.0C; Watchdog=480s MQTTS :8883; R=250mm Elastic PEI</metadata>\n')
    buf_model.write(' <resources>\n')

    parsed_meshes = {}
    for ms in mesh_specs:
        oid = ms["object_id"]
        verts, tris, bbox = parse_binary_stl(ms["stl_path"])
        zst = _get_stl_zslice_timing(ms["stl_path"])
        parsed_meshes[oid] = (verts, tris, bbox, ms, zst)
        buf_model.write(f'  <object id="{oid}" type="model" name="{ms["name"]}">\n   <mesh>\n    <vertices>\n')
        for vx, vy, vz in verts:
            buf_model.write(f'     <vertex x="{vx:.5f}" y="{vy:.5f}" z="{vz:.5f}"/>\n')
        buf_model.write('    </vertices>\n    <triangles>\n')
        for i0, i1, i2 in tris:
            buf_model.write(f'     <triangle v1="{i0}" v2="{i1}" v3="{i2}"/>\n')
        buf_model.write('    </triangles>\n   </mesh>\n  </object>\n')
    buf_model.write(' </resources>\n <build>\n')

    buf_cfg = io.StringIO()
    buf_cfg.write('<?xml version="1.0" encoding="UTF-8"?>\n<config>\n')
    buf_slice = io.StringIO()
    buf_slice.write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<config>\n <header>\n'
        '  <header_item key="X-BBL-Client-Type" value="slicer"/>\n'
        '  <header_item key="X-BBL-Client-Version" value="01.10.01.50"/>\n </header>\n'
    )
    for ms in mesh_specs:
        buf_cfg.write(
            f' <object id="{ms["object_id"]}">\n'
            f'  <metadata key="name" value="{ms["name"]}"/>\n'
            f'  <metadata key="extruder" value="{ms["extruder"]}"/>\n'
            f'  <metadata key="brim_type" value="no_brim"/>\n'
            f'  <metadata key="enable_support" value="0"/>\n </object>\n'
        )

    identify_id = 100
    inst_counts: Dict[int, int] = {}
    plate_records = []
    plate_assets: List[Tuple[int, bytes, str]] = []

    for plate in plates_spec:
        pid = plate["plate_id"]
        buf_cfg.write(
            f' <plate>\n'
            f'  <metadata key="plater_id" value="{pid}"/>\n'
            f'  <metadata key="plater_name" value="{plate["name"]}"/>\n'
            f'  <metadata key="print_sequence" value="{print_sequence}"/>\n'
            f'  <metadata key="filament_spool" value="{plate["spool"]}"/>\n'
            f'  <metadata key="thumbnail_file" value="Metadata/plate_{pid}.png"/>\n'
            f'  <metadata key="gcode_file" value="Metadata/plate_{pid}.gcode"/>\n'
        )
        buf_slice.write(
            f' <plate>\n'
            f'  <metadata key="index" value="{pid}"/>\n'
            f'  <metadata key="printer_model_id" value="N2S"/>\n'
            f'  <metadata key="nozzle_diameters" value="0.4"/>\n'
            f'  <metadata key="filament_maps" value="1"/>\n'
            f'  <metadata key="print_sequence" value="{print_sequence}"/>\n'
        )
        items_meta = []
        render_insts = []
        for item in plate["items"]:
            oid = item["object_id"]
            verts, tris, (mnx, mxx, mny, mxy, mnz, _), ms, zst = parsed_meshes[oid]
            mat_str = compute_transform_matrix(0.5 * (mnx + mxx), 0.5 * (mny + mxy), mnz, item["cx"], item["cy"], item.get("rot_z_deg", 0.0))
            mat_vals = [float(v) for v in mat_str.split()]
            wb = apply_3mf_transform(verts, mat_vals)
            inst_id = inst_counts.get(oid, 0)
            inst_counts[oid] = inst_id + 1
            identify_id += 1
            buf_model.write(f'  <item objectid="{oid}" transform="{mat_str}" p:UUID="baya-{pid}-{identify_id}" printable="1"/>\n')
            buf_cfg.write(
                f'  <model_instance>\n'
                f'   <metadata key="object_id" value="{oid}"/>\n'
                f'   <metadata key="instance_id" value="{inst_id}"/>\n'
                f'   <metadata key="identify_id" value="{identify_id}"/>\n'
                f'   <metadata key="plate_id" value="{pid}"/>\n'
                f'   <metadata key="print_order" value="{item["print_order"]}"/>\n'
                f'   <metadata key="instance_name" value="{item["instance_name"]}"/>\n  </model_instance>\n'
            )
            buf_slice.write(f'  <object identify_id="{identify_id}" name="{item["instance_name"]}" skipped="false"/>\n')
            items_meta.append({
                "object_id": oid,
                "identify_id": identify_id,
                "name": item["instance_name"],
                "mesh_name": ms["name"],
                "center_xy_mm": [round(item["cx"], 2), round(item["cy"], 2)],
                "bbox_xy_mm": [round(wb[0], 2), round(wb[1], 2), round(wb[2], 2), round(wb[3], 2)],
                "bbox_xyz_mm": [round(wb[0], 2), round(wb[1], 2), round(wb[2], 2), round(wb[3], 2), round(wb[4], 2), round(wb[5], 2)],
                "rot_z_deg": item.get("rot_z_deg", 0.0),
                "print_order": item["print_order"],
            })
            render_insts.append({
                "identify_id": identify_id,
                "name": ms["name"],
                "instance_name": item["instance_name"],
                "print_order": item["print_order"],
                "rot_z_deg": item.get("rot_z_deg", 0.0),
                "verts": verts,
                "tris": tris,
                "matrix": mat_vals,
                "bbox": wb,
                "pla_g": float(zst["greens_sliced_g"]),
                "extrude_m": float(zst["extrude_path_m"]),
                "z_layers": int(zst["z_layers_020mm"]),
            })

        color_hex = SPOOL_HEX.get(plate["spool"], "#808080")
        est_weight_g = round(max(0.2, sum(r["pla_g"] for r in render_insts)), 1)
        est_pred_s = int(round((sum(r["extrude_m"] for r in render_insts) * 1000.0 / 95.0) + max(r["z_layers"] for r in render_insts) * 4.2 + 180.0))
        used_m = round(est_weight_g / 2.9825, 2)
        buf_cfg.write(' </plate>\n')
        buf_slice.write(
            f'  <metadata key="prediction" value="{est_pred_s}"/>\n'
            f'  <metadata key="weight" value="{est_weight_g}"/>\n'
            f'  <filament id="1" tray_info_idx="GFL99" type="PLA" color="{color_hex}" used_m="{used_m}" used_g="{est_weight_g}"/>\n </plate>\n'
        )
        ordered = sorted(render_insts, key=lambda r: r["print_order"])
        thumb = render_plate_thumbnail_png_bytes(pid, plate["name"], color_hex, print_sequence, ordered)
        gcode = build_plate_preflight_gcode(pid, plate["name"], print_sequence, plate["spool"], ordered)
        plate_assets.append((pid, thumb, gcode))
        plate_records.append((pid, {
            "plate_id": pid,
            "name": plate["name"],
            "spool": plate["spool"],
            "color_hex": color_hex,
            "print_sequence": print_sequence,
            "brim_mm": 0.0,
            "enable_support": 0,
            "zero_filament_swaps": True,
            "zero_abrasive_wood_fill": True,
            "thumbnail_file": f"Metadata/plate_{pid}.png",
            "gcode_file": f"Metadata/plate_{pid}.gcode",
            "instances": items_meta,
        }))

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
        "track2_heatwave_park_and_cooldown": {
            "park_z_mm": 240.0,
            "bed_release_rule": "T_bed <= T_ambient + 3.0 C",
            "watchdog_timeout_s": 480,
            "transport": "TLSv1.2+ MQTTS :8883",
            "pei_lifter_radius_mm": 250.0,
        },
    }

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with zipfile.ZipFile(out_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        _zip_write_det(zf, "[Content_Types].xml", CONTENT_TYPES_XML)
        _zip_write_det(zf, "_rels/.rels", ROOT_RELS_XML)
        _zip_write_det(zf, "3D/3dmodel.model", buf_model.getvalue())
        _zip_write_det(zf, "Metadata/model_settings.config", buf_cfg.getvalue())
        _zip_write_det(zf, "Metadata/slice_info.config", buf_slice.getvalue())
        _zip_write_det(zf, "Metadata/project_settings.json", json.dumps(proj_settings, indent=2))
        for pid, prec in plate_records:
            _zip_write_det(zf, f"Metadata/plate_{pid}.json", json.dumps(prec, indent=2))
        for pid, png_b, gc_t in plate_assets:
            _zip_write_det(zf, f"Metadata/plate_{pid}.png", png_b)
            _zip_write_det(zf, f"Metadata/plate_{pid}.gcode", gc_t)

    with open(out_path, "rb") as sfp:
        pkg_sha256 = hashlib.sha256(sfp.read()).hexdigest()

    return {
        "path": out_path,
        "bytes": os.path.getsize(out_path),
        "sha256": pkg_sha256,
        "plates": len(plates_spec),
        "unique_meshes": len(mesh_specs),
        "total_instances": sum(len(p["items"]) for p in plates_spec),
        "print_sequence": print_sequence,
        "embedded_thumbnails": len(plate_assets),
        "embedded_gcodes": len(plate_assets),
    }


def verify_3mf_package(three_mf_path: str, source_stls_by_name: Dict[str, str]) -> Dict[str, object]:
    """Unpack `.3mf` into isolated `/tmp` and validate ZIP CRCs, XML, STL parity, thumbnails, G-code & A1 bounds."""
    plate_png_stats: Dict[str, Dict[str, object]] = {}
    plate_gcode_texts: Dict[str, str] = {}
    plate_json_metas: Dict[str, Dict[str, object]] = {}
    with tempfile.TemporaryDirectory(prefix="baya_3mf_verify_") as td:
        tmp_zip = os.path.join(td, os.path.basename(three_mf_path))
        shutil.copy2(three_mf_path, tmp_zip)
        with zipfile.ZipFile(tmp_zip, "r") as zf:
            if zf.testzip() is not None:
                raise AssertionError(f"ZIP CRC error in {three_mf_path}")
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
                    raise AssertionError(f"Missing required OPC entry {req}")
            zf.extractall(os.path.join(td, "u"))

        u = os.path.join(td, "u")
        for member in sorted(names):
            if ".stl" in member.lower():
                raise AssertionError(f"Stale .stl suffix in archive member name {member}")
            if not member.lower().endswith(".png"):
                with open(os.path.join(u, member), encoding="utf-8") as chk_fp:
                    if ".stl" in chk_fp.read().lower():
                        raise AssertionError(f"Stale .stl suffix in {member}!")
        ET.parse(os.path.join(u, "[Content_Types].xml"))
        ET.parse(os.path.join(u, "_rels/.rels"))
        model_root = ET.parse(os.path.join(u, "3D/3dmodel.model")).getroot()
        cfg_root = ET.parse(os.path.join(u, "Metadata/model_settings.config")).getroot()
        slice_root = ET.parse(os.path.join(u, "Metadata/slice_info.config")).getroot()
        slice_plates = slice_root.findall("./plate")
        slice_plate_count = len(slice_plates)
        slice_ident_ids = {int(obj.attrib["identify_id"]) for obj in slice_root.findall("./plate/object")}
        slice_by_plate: Dict[int, List[Tuple[int, str]]] = {}
        slice_pseqs: Dict[int, str] = {}
        slice_model_ids = set()
        slice_filaments_count = 0
        for sp in slice_plates:
            smeta = {m.attrib["key"]: m.attrib["value"] for m in sp.findall("./metadata")}
            pidx = int(smeta["index"])
            slice_pseqs[pidx] = smeta.get("print_sequence", "")
            if smeta.get("printer_model_id") != "N2S":
                raise AssertionError(f"Metadata/slice_info.config expected printer_model_id=N2S, got {smeta.get('printer_model_id')}")
            if smeta.get("filament_maps") != "1":
                raise AssertionError(f"Metadata/slice_info.config expected filament_maps='1', got {smeta.get('filament_maps')}")
            if int(smeta.get("prediction", 0)) <= 0 or float(smeta.get("weight", 0.0)) <= 0.0:
                raise AssertionError(f"Metadata/slice_info.config missing positive prediction/weight: {smeta}")
            slice_model_ids.add(smeta["printer_model_id"])
            fils = sp.findall("./filament")
            if not fils or any(
                f.attrib.get("type") != "PLA"
                or f.attrib.get("tray_info_idx") != "GFL99"
                or not f.attrib.get("color", "").startswith("#")
                or float(f.attrib.get("used_m", 0.0)) <= 0.0
                or abs(float(f.attrib.get("used_g", 0.0)) - float(smeta["weight"])) > 0.1
                for f in fils
            ):
                raise AssertionError("Metadata/slice_info.config missing valid <filament tray_info_idx='GFL99' type='PLA' color='#...' used_m used_g> tag")
            slice_filaments_count += len(fils)
            slice_by_plate[pidx] = [
                (int(o.attrib["identify_id"]), o.attrib.get("name", ""))
                for o in sp.findall("./object")
                if o.attrib.get("skipped", "false") == "false"
            ]
        with open(os.path.join(u, "Metadata/project_settings.json"), encoding="utf-8") as fp:
            proj_cfg = json.load(fp)

        for plate_el in cfg_root.findall("./plate"):
            meta = {m.attrib["key"]: m.attrib["value"] for m in plate_el.findall("./metadata")}
            pid = meta["plater_id"]
            t_abs = os.path.join(u, meta.get("thumbnail_file", f"Metadata/plate_{pid}.png"))
            g_abs = os.path.join(u, meta.get("gcode_file", f"Metadata/plate_{pid}.gcode"))
            j_abs = os.path.join(u, f"Metadata/plate_{pid}.json")
            if not (os.path.isfile(t_abs) and os.path.isfile(g_abs) and os.path.isfile(j_abs)):
                raise AssertionError(f"Missing unpacked thumbnail/gcode/json for plate {pid}")
            with Image.open(t_abs) as pim:
                p_arr = np.asarray(pim, dtype=np.float32)
                std = float(np.std(p_arr))
                if pim.size != (384, 384) or std <= 8.0:
                    raise AssertionError(f"Bad plate thumbnail {pid}: size={pim.size} std={std:.2f}")
                top_strip_max = int(np.max(p_arr[0:18, :, :]))
                if top_strip_max > 40:
                    raise AssertionError(
                        f"Thumbnail plate {pid} contains baked header banner (top18 max={top_strip_max})!"
                    )
                luma = np.max(p_arr, axis=2)
                fg = luma >= 50.0
                fg4 = (
                    np.roll(fg, 1, 0) & np.roll(fg, -1, 0) & np.roll(fg, 1, 1) & np.roll(fg, -1, 1)
                )
                pinholes = int(np.sum((luma <= 30.0) & fg4))
                small_t40 = _count_small_bg_islands(p_arr, thresh=40.0, mode="mean", max_area=8)
                small_t50 = _count_small_bg_islands(p_arr, thresh=50.0, mode="max", max_area=8)
                if pinholes > 0 or small_t40 > 0 or small_t50 > 0:
                    raise AssertionError(
                        f"Thumbnail plate {pid} contains pinholes={pinholes} / small_islands(t40={small_t40}, t50={small_t50})!"
                    )
                plate_png_stats[pid] = {
                    "size": list(pim.size),
                    "stddev": round(std, 2),
                    "headerless": True,
                    "top18_max": top_strip_max,
                    "interior_pinholes": pinholes,
                    "small_islands_le8px_t40": small_t40,
                    "small_islands_le8px_t50": small_t50,
                }
            with open(g_abs, encoding="utf-8") as gfp:
                plate_gcode_texts[pid] = gfp.read()
            with open(j_abs, encoding="utf-8") as jfp:
                plate_json_metas[pid] = json.load(jfp)

    ns = {"m": NS_3MF}
    objects_parsed = {}
    for obj_el in model_root.findall("./m:resources/m:object", ns):
        oid = obj_el.attrib["id"]
        oname = obj_el.attrib.get("name", f"obj_{oid}")
        mesh_el = obj_el.find("./m:mesh", ns)
        verts = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in mesh_el.findall("./m:vertices/m:vertex", ns)]
        tris = mesh_el.findall("./m:triangles/m:triangle", ns)
        src_path = source_stls_by_name.get(oname) or source_stls_by_name.get(f"{oname}.stl")
        if src_path:
            _, src_tris, _ = parse_binary_stl(src_path)
            if len(tris) != len(src_tris):
                raise AssertionError(f"Triangle count mismatch for {oname}: 3mf={len(tris)} vs stl={len(src_tris)}")
        objects_parsed[oid] = {"name": oname, "verts": verts, "tri_count": len(tris)}

    cfg_obj_names = {}
    for cfg_obj in cfg_root.findall("./object"):
        cm = {m.attrib["key"]: m.attrib["value"] for m in cfg_obj.findall("./metadata")}
        cfg_obj_names[int(cfg_obj.attrib["id"])] = cm.get("name", "")
    if sorted((int(oid), v["name"]) for oid, v in objects_parsed.items()) != sorted(cfg_obj_names.items()):
        raise AssertionError("5-way object_id/mesh_name mismatch between 3dmodel.model and model_settings.config!")

    by_ident = {}
    for item_el in model_root.findall("./m:build/m:item", ns):
        oid = item_el.attrib["objectid"]
        mat = [float(x) for x in item_el.attrib["transform"].split()]
        assert len(mat) == 12
        ident = int(item_el.attrib.get(f"{{{NS_PROD}}}UUID", "").split("-")[-1])
        by_ident[ident] = {"object_id": oid, "matrix": mat}

    plate_summaries = []
    min_global_gap = float("inf")
    min_global_margin = float("inf")
    by_object_sweeps_checked = 0

    for plate_el in cfg_root.findall("./plate"):
        meta = {m.attrib["key"]: m.attrib["value"] for m in plate_el.findall("./metadata")}
        pid = int(meta["plater_id"])
        pseq = meta["print_sequence"]
        inst_list = []
        for mi in plate_el.findall("./model_instance"):
            mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
            if int(mm.get("plate_id", -1)) != pid:
                raise AssertionError(f"5-way object_id plate_id mismatch in model_settings.config: {mm}")
            bit = by_ident[int(mm["identify_id"])]
            oid = bit["object_id"]
            if oid != mm["object_id"]:
                raise AssertionError(f"5-way object_id mismatch between 3dmodel.model ({oid}) and model_settings.config ({mm['object_id']})")
            bbox = apply_3mf_transform(objects_parsed[oid]["verts"], bit["matrix"])
            mnx, mxx, mny, mxy, mnz, mxz = bbox
            min_global_margin = min(min_global_margin, min(mnx, BED_SIZE_MM - mxx, mny, BED_SIZE_MM - mxy))
            if not (mnx >= MIN_BED_MARGIN_MM and mxx <= BED_SIZE_MM - MIN_BED_MARGIN_MM and mny >= MIN_BED_MARGIN_MM and mxy <= BED_SIZE_MM - MIN_BED_MARGIN_MM):
                raise AssertionError(f"Plate {pid} ({objects_parsed[oid]['name']}) XY out of safe bounds: [{mnx:.2f},{mxx:.2f}]x[{mny:.2f},{mxy:.2f}]")
            if abs(mnz) > 0.02 or mxz > BED_SIZE_MM:
                raise AssertionError(f"Plate {pid} ({objects_parsed[oid]['name']}) Z invalid: [{mnz:.3f},{mxz:.2f}]")
            inst_list.append({
                "object_id": int(oid),
                "name": objects_parsed[oid]["name"],
                "instance_name": mm.get("instance_name", ""),
                "identify_id": int(mm["identify_id"]),
                "print_order": int(mm["print_order"]),
                "bbox": bbox,
            })

        inst_list.sort(key=lambda r: r["print_order"])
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
                    raise AssertionError(f"Plate {pid} tight gap {gap:.2f} mm < {MIN_INTERPART_GAP_MM} mm")

        if pseq == "by object":
            for cur in range(1, len(inst_list)):
                cx0, cx1, cy0, cy1, _, _ = inst_list[cur]["bbox"]
                xr_y0 = cy0 + DIST_TO_X_ROD_MM - X_ROD_HALF_WIDTH_Y_MM
                xr_y1 = cy1 + DIST_TO_X_ROD_MM + X_ROD_HALF_WIDTH_Y_MM
                for prev in range(cur):
                    px0, px1, py0, py1, _, pz1 = inst_list[prev]["bbox"]
                    dist_mk = math.hypot(max(px0 - cx1, cx0 - px1, 0.0), max(py0 - cy1, cy0 - py1, 0.0))
                    if dist_mk < EXTRUDER_CLEARANCE_RADIUS_MM:
                        raise AssertionError(f"By-Object shroud interference: {dist_mk:.2f} mm < {EXTRUDER_CLEARANCE_RADIUS_MM}")
                    if pz1 >= 25.0 and not (py1 <= xr_y0 or py0 >= xr_y1):
                        raise AssertionError(f"By-Object X-rail collision: [{xr_y0:.1f}..{xr_y1:.1f}] vs [{py0:.1f}..{py1:.1f}]")
                    by_object_sweeps_checked += 2

        pjson_insts = {int(r["identify_id"]): r for r in plate_json_metas[str(pid)]["instances"]}
        for r in inst_list:
            pj = pjson_insts[r["identify_id"]]
            if not r["instance_name"] or r["instance_name"] != pj.get("name"):
                raise AssertionError(
                    f"Plate {pid} 5-way model_settings/plate_json instance_name mismatch: "
                    f"cfg={r['instance_name']!r} vs json={pj.get('name')!r}"
                )
            if int(pj.get("object_id", -1)) != r["object_id"] or pj.get("mesh_name") != r["name"]:
                raise AssertionError(
                    f"Plate {pid} 5-way object_id/mesh_name mismatch: json=({pj.get('object_id')},{pj.get('mesh_name')}) "
                    f"vs model=({r['object_id']},{r['name']})"
                )
            if len(pj.get("bbox_xy_mm", [])) != 4 or len(pj.get("bbox_xyz_mm", [])) != 6:
                raise AssertionError(f"Plate {pid} instance {r['identify_id']} missing bbox_xy_mm/bbox_xyz_mm")
            x0j, x1j, y0j, y1j, z0j, z1j = pj["bbox_xyz_mm"]
            if not (MIN_BED_MARGIN_MM <= x0j <= x1j <= BED_SIZE_MM - MIN_BED_MARGIN_MM and MIN_BED_MARGIN_MM <= y0j <= y1j <= BED_SIZE_MM - MIN_BED_MARGIN_MM and -0.05 <= z0j <= z1j <= BED_SIZE_MM):
                raise AssertionError(f"Plate {pid} bbox_xyz_mm out of bounds: {pj['bbox_xyz_mm']}")
            if any(abs(float(pj["bbox_xyz_mm"][k]) - float(r["bbox"][k])) > 0.05 for k in range(6)):
                raise AssertionError(f"Plate {pid} live transformed bbox_xyz_mm mismatch vs 3dmodel mesh: {pj['bbox_xyz_mm']} != {r['bbox']}")
            if any(abs(float(pj["bbox_xy_mm"][k]) - float(pj["bbox_xyz_mm"][k])) > 0.01 for k in range(4)):
                raise AssertionError(f"Plate {pid} bbox_xy_mm != bbox_xyz_mm[:4]: {pj['bbox_xy_mm']}")
        # 5-way 1:1:1:1:1 parity across 3dmodel.model, model_settings.config, slice_info.config, plate_*.json, and plate_*.gcode
        expected_pairs = sorted((r["identify_id"], pjson_insts[r["identify_id"]]["name"]) for r in inst_list)
        if sorted(slice_by_plate.get(pid, [])) != expected_pairs:
            raise AssertionError(f"Plate {pid} 1:1:1:1 slice_info/plate_json identify_id+name mismatch!")

        if slice_pseqs.get(pid) != pseq or pseq != proj_cfg["print_sequence"]:
            raise AssertionError(
                f"Plate {pid} print_sequence mismatch: cfg={pseq!r} slice={slice_pseqs.get(pid)!r} proj={proj_cfg['print_sequence']!r}"
            )
        plate_max_z = max((r["bbox"][5] for r in inst_list), default=0.0)
        gc_chk = validate_embedded_plate_gcode(
            plate_gcode_texts[str(pid)],
            [pjson_insts[r["identify_id"]]["name"] for r in inst_list],
            expected_ids=[r["identify_id"] for r in inst_list],
            plate_max_z=plate_max_z,
            expected_obj_bboxes={r["identify_id"]: r["bbox"] for r in inst_list},
            print_sequence=pseq,
        )
        plate_summaries.append({
            "plate_id": pid,
            "name": meta["plater_name"],
            "spool": meta["filament_spool"],
            "instances": len(inst_list),
            "plate_max_z_mm": round(plate_max_z, 2),
            "min_gap_mm": round(min_plate_gap, 2) if min_plate_gap < 1e9 else None,
            "thumbnail_png": plate_png_stats[str(pid)],
            "gcode_check": gc_chk,
        })

    if slice_plate_count != len(plate_summaries) or slice_ident_ids != set(by_ident.keys()):
        raise AssertionError(
            f"Metadata/slice_info.config mismatch: plates={slice_plate_count}/{len(plate_summaries)}, ids={len(slice_ident_ids)}/{len(by_ident)}"
        )

    return {
        "verified": True,
        "zip_crc_ok": True,
        "zero_stl_metadata_tokens": True,
        "slice_info_verified": True,
        "five_way_id_parity_verified": True,
        "plate_thumbnails_headerless": all(v.get("headerless") for v in plate_png_stats.values()),
        "plate_thumbnails_zero_pinholes": all(v.get("interior_pinholes", 0) == 0 for v in plate_png_stats.values()),
        "plate_thumbnails_zero_small_islands": all(
            v.get("small_islands_le8px_t40", 0) == 0 and v.get("small_islands_le8px_t50", 0) == 0
            for v in plate_png_stats.values()
        ),
        "max_by_layer_z_drops": max((p["gcode_check"]["by_layer_z_drops"] for p in plate_summaries), default=0),
        "max_diag_xyz_plunges": max((p["gcode_check"]["diag_xyz_plunges"] for p in plate_summaries), default=0),
        "max_zero_lift_transfers": max((p["gcode_check"]["by_object_zero_lift_transfers"] for p in plate_summaries), default=0),
        "all_plates_g28_seen": all(p["gcode_check"].get("has_g28") for p in plate_summaries),
        "executable_block_all_plates": all(p["gcode_check"].get("executable_block_wrapped") for p in plate_summaries),
        "min_extrude_z_layers": min(p["gcode_check"].get("extrude_z_layer_count", 0) for p in plate_summaries),
        "slice_printer_model_ids": sorted(slice_model_ids),
        "slice_filaments_verified": slice_filaments_count,
        "bbox_xyz_verified": True,
        "min_epilogue_z_clear_mm": round(min(p["gcode_check"]["z_sweep_clear_mm"] for p in plate_summaries), 2),
        "path": three_mf_path,
        "printer_model": proj_cfg["printer_model"],
        "print_sequence": proj_cfg["print_sequence"],
        "unique_objects": len(objects_parsed),
        "total_instances": len(by_ident),
        "total_object_start_end_markers": sum(p["gcode_check"]["object_end_markers"] for p in plate_summaries),
        "plates_verified": len(plate_summaries),
        "embedded_thumbnails_verified": len(plate_png_stats),
        "embedded_gcodes_verified": len(plate_gcode_texts),
        "min_global_margin_mm": round(min_global_margin, 2),
        "min_global_gap_mm": round(min_global_gap, 2),
        "by_object_checks_passed": by_object_sweeps_checked,
        "plate_summaries": plate_summaries,
    }


def _grid_items(oid: int, label: str, nx: int, ny: int, usable: float = 240.0, rot_deg: float = 0.0, start_order: int = 1) -> List[Dict[str, object]]:
    items = []
    order = start_order
    sx, sy = usable / nx, usable / ny
    for ix in range(nx):
        for iy in range(ny):
            items.append({
                "object_id": oid,
                "instance_name": f"{label}#{order}",
                "cx": 8.0 + (ix + 0.5) * sx,
                "cy": 8.0 + (iy + 0.5) * sy,
                "rot_z_deg": rot_deg,
                "print_order": order,
            })
            order += 1
    return items


def export_all_plates(proj_dir: str = PROJ_DIR, out_dir: str = None) -> Dict[str, object]:
    """Export and verify 11-plate Factory `.3mf` and 4-piece Hemp Express `By-Object` `.3mf`."""
    dest_dir = out_dir or proj_dir
    meshes = [
        {"object_id": 1, "name": "acacia_pebble_plinth", "stl_path": os.path.join(proj_dir, "acacia_pebble_plinth.stl"), "extruder": 1, "color_hex": "#6E5A44"},
        {"object_id": 2, "name": "baya_arch_bough", "stl_path": os.path.join(proj_dir, "baya_arch_bough.stl"), "extruder": 1, "color_hex": "#6E5A44"},
        {"object_id": 3, "name": "baya_woven_nest", "stl_path": os.path.join(proj_dir, "baya_woven_nest.stl"), "extruder": 2, "color_hex": "#B9996B"},
        {"object_id": 4, "name": "baya_nest_cap", "stl_path": os.path.join(proj_dir, "baya_nest_cap.stl"), "extruder": 2, "color_hex": "#B9996B"},
        {"object_id": 5, "name": "baya_bird_body", "stl_path": os.path.join(proj_dir, "baya_bird_body.stl"), "extruder": 3, "color_hex": "#A8E0C8"},
        {"object_id": 6, "name": "baya_bird_belly", "stl_path": os.path.join(proj_dir, "baya_bird_belly.stl"), "extruder": 4, "color_hex": "#F2EAD8"},
        {"object_id": 7, "name": "baya_beak_cassette", "stl_path": os.path.join(proj_dir, "baya_beak_cassette.stl"), "extruder": 5, "color_hex": "#E26D5A"},
        {"object_id": 8, "name": "baya_custom_plaque", "stl_path": os.path.join(proj_dir, "baya_custom_plaque.stl"), "extruder": 4, "color_hex": "#F2EAD8"},
        {"object_id": 9, "name": "baya_custom_order", "stl_path": os.path.join(proj_dir, "orders", "baya_custom_order.stl"), "extruder": 4, "color_hex": "#F2EAD8"},
        {"object_id": 10, "name": "baya_eye_cassette", "stl_path": os.path.join(proj_dir, "baya_eye_cassette.stl"), "extruder": 6, "color_hex": "#3A3F45"},
        {"object_id": 11, "name": "a1_r250_pei_lifter_v2", "stl_path": os.path.join(proj_dir, "automation", "a1_r250_pei_lifter_v2.stl"), "extruder": 6, "color_hex": "#3A3F45"},
        {"object_id": 12, "name": "a1_grazing_cam_mount", "stl_path": os.path.join(proj_dir, "automation", "a1_grazing_cam_mount.stl"), "extruder": 6, "color_hex": "#3A3F45"},
    ]
    stl_lookup = {m["name"]: m["stl_path"] for m in meshes}

    # Compact 122.35x111.25mm plinths pack 3-up with margin >= 6.18 mm AND inter-part gap = 9.90 mm >= 6.0!
    plinth_items = [
        {"object_id": 1, "instance_name": "plinth#1", "cx": 67.4, "cy": 61.8, "rot_z_deg": 0.0, "print_order": 1},
        {"object_id": 1, "instance_name": "plinth#2", "cx": 194.1, "cy": 67.4, "rot_z_deg": 90.0, "print_order": 2},
        {"object_id": 1, "instance_name": "plinth#3", "cx": 128.0, "cy": 194.1, "rot_z_deg": 0.0, "print_order": 3},
    ]

    # Plate 8 mixes 18x default BAYA plaques + 18x bespoke BLR-26 plaques (zero swaps!)
    plaque_items = []
    order = 1
    step = 240.0 / 6
    for ix in range(6):
        for iy in range(6):
            oid = 8 if ix < 3 else 9
            lbl = "BAYA" if oid == 8 else "BLR-26"
            plaque_items.append({
                "object_id": oid,
                "instance_name": f"plaque_{lbl}#{order}",
                "cx": 8.0 + (ix + 0.5) * step,
                "cy": 8.0 + (iy + 0.5) * step,
                "rot_z_deg": 0.0,
                "print_order": order,
            })
            order += 1

    plates = [
        {"plate_id": 1, "name": "Plate1_AcaciaPlinth_3Up", "spool": "earth-brown (#6E5A44 Matte)", "items": plinth_items},
        {"plate_id": 2, "name": "Plate2_BarkArchBough_2Up", "spool": "earth-brown (#6E5A44 Matte)", "items": _grid_items(2, "bough", 2, 1)},
        {"plate_id": 3, "name": "Plate3_WovenNest_9Up", "spool": "hemp-rope (#B9996B Matte)", "items": _grid_items(3, "nest", 3, 3)},
        {"plate_id": 4, "name": "Plate4_NestCap_16Up", "spool": "hemp-rope (#B9996B Matte)", "items": _grid_items(4, "cap", 4, 4)},
        {"plate_id": 5, "name": "Plate5_SongbirdBody_25Up", "spool": "pastel-mint (#A8E0C8 Matte)", "items": _grid_items(5, "bird_body", 5, 5)},
        {"plate_id": 6, "name": "Plate6_SongbirdBelly_49Up", "spool": "matte-cream (#F2EAD8 Matte)", "items": _grid_items(6, "bird_belly", 7, 7)},
        {"plate_id": 7, "name": "Plate7_BeakCassette8Up_6Trays", "spool": "coral-red (#E26D5A Matte)", "items": _grid_items(7, "beak_tray", 3, 2)},
        {"plate_id": 8, "name": "Plate8_CustomPlaques_36Up", "spool": "matte-cream (#F2EAD8 Matte)", "items": plaque_items},
        {"plate_id": 9, "name": "Plate9_BirdEyeCassette16Up_6Trays", "spool": "charcoal-slate (#3A3F45 Matte)", "items": _grid_items(10, "eye_tray", 3, 2)},
        {"plate_id": 10, "name": "Plate10_Track2_R250_Lifter_12Up", "spool": "charcoal-slate (#3A3F45 Matte)", "items": _grid_items(11, "r250_lifter", 2, 6)},
        {"plate_id": 11, "name": "Plate11_Track2_GrazingCam_12Up", "spool": "charcoal-slate (#3A3F45 Matte)", "items": _grid_items(12, "grazing_cam", 3, 4)},
    ]

    factory_3mf = os.path.join(dest_dir, "baya_a1_production_plates.3mf")
    factory_build = build_3mf_archive(factory_3mf, meshes, plates, "by layer")
    factory_verify = verify_3mf_package(factory_3mf, stl_lookup)

    # Express By-Object Hemp-Rope Pilot: 2x Cap front -> 2x WovenNest rear, staggered +Y for 56.5 mm X-rail clearance!
    by_meshes = [
        {"object_id": 1, "name": "baya_nest_cap", "stl_path": stl_lookup["baya_nest_cap"], "extruder": 1, "color_hex": "#B9996B"},
        {"object_id": 2, "name": "baya_woven_nest", "stl_path": stl_lookup["baya_woven_nest"], "extruder": 1, "color_hex": "#B9996B"},
    ]
    by_items = [
        {"object_id": 1, "instance_name": "Express1_CapFrontLeft", "cx": 42.0, "cy": 34.0, "rot_z_deg": 0.0, "print_order": 1},
        {"object_id": 1, "instance_name": "Express2_CapFrontRight", "cx": 214.0, "cy": 50.0, "rot_z_deg": 0.0, "print_order": 2},
        {"object_id": 2, "instance_name": "Express3_NestRearLeft", "cx": 44.0, "cy": 178.0, "rot_z_deg": 0.0, "print_order": 3},
        {"object_id": 2, "instance_name": "Express4_NestRearRight", "cx": 212.0, "cy": 214.0, "rot_z_deg": 0.0, "print_order": 4},
    ]
    by_plates = [{"plate_id": 1, "name": "ExpressPlate_Hemp_ByObject_Pilot", "spool": "hemp-rope (#B9996B Matte)", "items": by_items}]
    by_3mf = os.path.join(dest_dir, "baya_a1_express_byobject.3mf")
    by_build = build_3mf_archive(by_3mf, by_meshes, by_plates, "by object")
    by_verify = verify_3mf_package(by_3mf, stl_lookup)

    return {
        "factory_11plate_3mf": {"build": factory_build, "bytes": factory_build["bytes"], "verification": factory_verify},
        "express_byobject_3mf": {"build": by_build, "bytes": by_build["bytes"], "verification": by_verify},
    }


def export_custom_orders_3mf(proj_dir: str = PROJ_DIR, out_dir: str = None) -> Dict[str, object]:
    """Export standalone 36-up (`12x BLR-26`, `12x HOME`, `12x SHANTI`) zero-swap `.3mf` batch plate."""
    orders_dir = os.path.join(proj_dir, "orders")
    order_specs = [
        {"object_id": 1, "name": "baya_custom_order", "label": "BLR-26", "stl_path": os.path.join(orders_dir, "baya_custom_order.stl"), "extruder": 1, "color_hex": "#F2EAD8"},
        {"object_id": 2, "name": "baya_order_home", "label": "HOME", "stl_path": os.path.join(orders_dir, "baya_order_home.stl"), "extruder": 1, "color_hex": "#F2EAD8"},
        {"object_id": 3, "name": "baya_order_shanti", "label": "SHANTI", "stl_path": os.path.join(orders_dir, "baya_order_shanti.stl"), "extruder": 1, "color_hex": "#F2EAD8"},
    ]
    missing = [s["stl_path"] for s in order_specs if not os.path.exists(s["stl_path"])]
    if missing:
        raise FileNotFoundError(f"Missing custom order STLs for 3MF batching: {missing}")

    stl_lookup = {s["name"]: s["stl_path"] for s in order_specs}
    items = []
    order = 1
    step = 240.0 / 6.0
    for ix in range(6):
        spec = order_specs[ix // 2]
        for iy in range(6):
            items.append({
                "object_id": spec["object_id"],
                "instance_name": f"order_{spec['label']}#{order}",
                "cx": 8.0 + (ix + 0.5) * step,
                "cy": 8.0 + (iy + 0.5) * step,
                "rot_z_deg": 0.0,
                "print_order": order,
            })
            order += 1

    plates = [{"plate_id": 1, "name": "CustomOrders_BLR26_HOME_SHANTI_36Up", "spool": "matte-cream (#F2EAD8 Matte)", "items": items}]
    out_3mf = os.path.join(out_dir, "baya_custom_orders.3mf") if out_dir else os.path.join(orders_dir, "baya_custom_orders.3mf")
    build_meta = build_3mf_archive(out_3mf, order_specs, plates, "by layer")
    verify_meta = verify_3mf_package(out_3mf, stl_lookup)
    return {"build": build_meta, "bytes": build_meta["bytes"], "verification": verify_meta}


def run_self_test(proj_dir: str = PROJ_DIR, write_repo: bool = False) -> Dict[str, object]:
    """Build & verify all 3 `.3mf` packages in `/tmp` (repo-side-effect-free unless `write_repo=True`) + 22 fault traps."""
    repo_archive_sha256_match = None
    repo_member_sha256_match = None
    repo_3mf_mtime_gte_stl = None
    repo_archive_sha256s: Dict[str, str] = {}
    with tempfile.TemporaryDirectory(prefix="baya_3mf_selftest_") as td_build:
        target_dir = None if write_repo else td_build
        res = export_all_plates(proj_dir, out_dir=target_dir)
        co = export_custom_orders_3mf(proj_dir, out_dir=target_dir)
        res["custom_orders_36up_3mf"] = co
        fv = res["factory_11plate_3mf"]["verification"]
        bv = res["express_byobject_3mf"]["verification"]
        cv = co["verification"]
        for _ver in (fv, bv, cv):
            assert _ver["five_way_id_parity_verified"] and _ver["plate_thumbnails_zero_pinholes"]
            assert _ver["zero_stl_metadata_tokens"] and _ver["plate_thumbnails_headerless"]
            assert _ver["max_by_layer_z_drops"] == 0 and _ver["all_plates_g28_seen"]
        assert fv["plates_verified"] == 11 and fv["unique_objects"] == 12 and fv["slice_printer_model_ids"] == ["N2S"]
        assert fv["total_instances"] == 176 and fv["min_global_margin_mm"] >= 6.0 and fv["min_global_gap_mm"] >= 6.0
        assert fv["embedded_thumbnails_verified"] == 11 and fv["embedded_gcodes_verified"] == 11
        assert fv["slice_filaments_verified"] == 11
        assert bv["plates_verified"] == 1 and bv["total_instances"] == 4 and bv["by_object_checks_passed"] == 12
        assert bv["min_global_margin_mm"] >= 6.0 and bv["embedded_thumbnails_verified"] == 1 and bv["embedded_gcodes_verified"] == 1 and bv["slice_printer_model_ids"] == ["N2S"]
        assert cv["plates_verified"] == 1 and cv["unique_objects"] == 3 and cv["total_instances"] == 36
        assert cv["min_global_margin_mm"] >= 6.0 and cv["min_global_gap_mm"] >= 6.0 and cv["slice_printer_model_ids"] == ["N2S"]
        assert cv["embedded_thumbnails_verified"] == 1 and cv["embedded_gcodes_verified"] == 1

        if not write_repo:
            stl_lookup = {
                name: os.path.join(proj_dir, *subpath)
                for name, subpath in [
                    ("acacia_pebble_plinth", ("acacia_pebble_plinth.stl",)),
                    ("baya_arch_bough", ("baya_arch_bough.stl",)),
                    ("baya_woven_nest", ("baya_woven_nest.stl",)),
                    ("baya_nest_cap", ("baya_nest_cap.stl",)),
                    ("baya_bird_body", ("baya_bird_body.stl",)),
                    ("baya_bird_belly", ("baya_bird_belly.stl",)),
                    ("baya_beak_cassette", ("baya_beak_cassette.stl",)),
                    ("baya_custom_plaque", ("baya_custom_plaque.stl",)),
                    ("baya_custom_order", ("orders", "baya_custom_order.stl")),
                    ("baya_order_home", ("orders", "baya_order_home.stl")),
                    ("baya_order_shanti", ("orders", "baya_order_shanti.stl")),
                    ("baya_eye_cassette", ("baya_eye_cassette.stl",)),
                    ("a1_r250_pei_lifter_v2", ("automation", "a1_r250_pei_lifter_v2.stl")),
                    ("a1_grazing_cam_mount", ("automation", "a1_grazing_cam_mount.stl")),
                ]
            }
            max_stl_mtime_ns = max(os.stat(p).st_mtime_ns for p in stl_lookup.values() if os.path.exists(p))
            sha_matches = []
            member_matches = []
            mtime_checks = []
            for repo_rel, expected_entry in [
                ("baya_a1_production_plates.3mf", res["factory_11plate_3mf"]),
                ("baya_a1_express_byobject.3mf", res["express_byobject_3mf"]),
                (os.path.join("orders", "baya_custom_orders.3mf"), co),
            ]:
                rp = os.path.join(proj_dir, repo_rel)
                if os.path.exists(rp):
                    rv = verify_3mf_package(rp, stl_lookup)
                    expected_ver = expected_entry["verification"]
                    assert rv["plates_verified"] == expected_ver["plates_verified"]
                    assert rv["total_instances"] == expected_ver["total_instances"]
                    assert rv["slice_printer_model_ids"] == ["N2S"]
                    with open(rp, "rb") as rfp:
                        rsha = hashlib.sha256(rfp.read()).hexdigest()
                    repo_archive_sha256s[repo_rel] = rsha
                    sha_matches.append(rsha == expected_entry["build"]["sha256"])
                    tp = expected_entry["build"]["path"]
                    with zipfile.ZipFile(rp, "r") as z_repo, zipfile.ZipFile(tp, "r") as z_tmp:
                        r_map = {n: hashlib.sha256(z_repo.read(n)).hexdigest() for n in sorted(z_repo.namelist())}
                        t_map = {n: hashlib.sha256(z_tmp.read(n)).hexdigest() for n in sorted(z_tmp.namelist())}
                    member_matches.append(r_map == t_map)
                    mtime_checks.append(os.stat(rp).st_mtime_ns >= max_stl_mtime_ns)
            repo_archive_sha256_match = bool(sha_matches) and all(sha_matches)
            repo_member_sha256_match = bool(member_matches) and all(member_matches)
            repo_3mf_mtime_gte_stl = bool(mtime_checks) and all(mtime_checks)

    stl_cap = os.path.join(proj_dir, "baya_nest_cap.stl")
    stl_nest = os.path.join(proj_dir, "baya_woven_nest.stl")
    with tempfile.TemporaryDirectory(prefix="baya_3mf_fault_") as td:
        m_fault = [
            {"object_id": 1, "name": "Cap", "stl_path": stl_cap, "extruder": 1, "color_hex": "#B9996B"},
            {"object_id": 2, "name": "Nest", "stl_path": stl_nest, "extruder": 1, "color_hex": "#B9996B"},
        ]

        # Trap A: By-Object reverse order (print rear first, then front -> X-rail sweeps rear tall part)
        bad_seq = os.path.join(td, "fault_xrail.3mf")
        items_seq = [
            {"object_id": 2, "instance_name": "NestRear", "cx": 212.0, "cy": 165.0, "rot_z_deg": 0.0, "print_order": 1},
            {"object_id": 1, "instance_name": "CapFront", "cx": 42.0, "cy": 108.0, "rot_z_deg": 0.0, "print_order": 2},
        ]
        build_3mf_archive(bad_seq, m_fault, [{"plate_id": 1, "name": "FaultXRail", "spool": "hemp-rope (#B9996B Matte)", "items": items_seq}], "by object")
        caught_xrail = False
        try:
            verify_3mf_package(bad_seq, {"Cap": stl_cap, "Nest": stl_nest})
        except AssertionError as exc:
            caught_xrail = "By-Object X-rail collision" in str(exc)
        assert caught_xrail, "Adversarial By-Object X-rail trap failed!"

        # Trap B: Shroud R=73mm interference
        bad_shroud = os.path.join(td, "fault_shroud.3mf")
        items_shroud = [
            {"object_id": 1, "instance_name": "Cap1", "cx": 120.0, "cy": 135.0, "rot_z_deg": 0.0, "print_order": 1},
            {"object_id": 2, "instance_name": "Nest2", "cx": 45.0, "cy": 115.0, "rot_z_deg": 0.0, "print_order": 2},
        ]
        build_3mf_archive(bad_shroud, m_fault, [{"plate_id": 1, "name": "FaultShroud", "spool": "hemp-rope (#B9996B Matte)", "items": items_shroud}], "by object")
        caught_shroud = False
        try:
            verify_3mf_package(bad_shroud, {"Cap": stl_cap, "Nest": stl_nest})
        except AssertionError as exc:
            caught_shroud = "By-Object shroud interference" in str(exc)
        assert caught_shroud, "Adversarial By-Object shroud trap failed!"

        # Trap C: <6.0 mm Bambu A1 bed-edge keepout violation (4.40 mm fails [6..250])
        bad_margin = os.path.join(td, "fault_margin.3mf")
        items_margin = [{"object_id": 1, "instance_name": "CapEdge", "cx": 31.0, "cy": 128.0, "rot_z_deg": 0.0, "print_order": 1}]
        build_3mf_archive(bad_margin, m_fault[:1], [{"plate_id": 1, "name": "FaultMargin", "spool": "hemp-rope (#B9996B Matte)", "items": items_margin}], "by layer")
        caught_margin = False
        try:
            verify_3mf_package(bad_margin, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_margin = "out of safe bounds" in str(exc)
        assert caught_margin, "Adversarial bed-margin trap failed!"

        # Trap D: Blocking heater wait (`M190 R30`) inside embedded .3mf G-code
        bad_m190r = os.path.join(td, "fault_m190r.3mf")
        items_ok = [{"object_id": 1, "instance_name": "CapOK", "cx": 128.0, "cy": 128.0, "rot_z_deg": 0.0, "print_order": 1}]
        build_3mf_archive(bad_m190r, m_fault[:1], [{"plate_id": 1, "name": "FaultM190R", "spool": "hemp-rope (#B9996B Matte)", "items": items_ok}], "by layer")
        bad_m190r_mut = os.path.join(td, "fault_m190r_mut.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_m190r_mut, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(b"M140 S0", b"M190 R30")
                zout.writestr(item, raw)
        caught_m190r = False
        try:
            verify_3mf_package(bad_m190r_mut, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_m190r = "Forbidden blocking heater wait" in str(exc)
        assert caught_m190r, "Adversarial M190 R blocking wait trap failed!"

        # Trap E: Pre-park out-of-bounds `[6..250 mm]` G-code XY move inside .3mf (4.50 mm < 6.0)
        bad_oob = os.path.join(td, "fault_xy_oob.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_oob, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(b"G0 X128.00 Y128.00 Z15.00", b"G0 X4.50 Y128.00 Z15.00")
                zout.writestr(item, raw)
        caught_oob = False
        try:
            verify_3mf_package(bad_oob, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_oob = "outside [6, 250] mm" in str(exc)
        assert caught_oob, "Adversarial G-code XY OOB trap failed!"

        # Trap F: Post-park out-of-bounds `[6..250 mm]` G-code XY move (regression for z_park_line < 0 bypass!)
        bad_post_oob = os.path.join(td, "fault_post_park_xy_oob.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_post_oob, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(b"G1 Y128.00 F3000", b"G1 X255.00 Y128.00 F3000")
                zout.writestr(item, raw)
        caught_post_oob = False
        try:
            verify_3mf_package(bad_post_oob, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_post_oob = "outside [6, 250] mm" in str(exc)
        assert caught_post_oob, "Adversarial post-park G-code XY OOB trap failed!"

        # Trap G: Missing `; OBJECT_END` marker in embedded G-code
        bad_marker = os.path.join(td, "fault_obj_marker.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_marker, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(b"; OBJECT_END order=1 id=101 name=CapOK", b"; REMOVED_END")
                zout.writestr(item, raw)
        caught_marker = False
        try:
            verify_3mf_package(bad_marker, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_marker = "order mismatch" in str(exc) or "identify_id marker mismatch" in str(exc)
        assert caught_marker, "Adversarial OBJECT_END marker parity trap failed!"

        # Trap H: Epilogue fan-sweep Z crash below tall Nest max_z (85.49 mm)
        bad_tall = os.path.join(td, "fault_epilogue_base.3mf")
        build_3mf_archive(
            bad_tall,
            m_fault[1:2],
            [{"plate_id": 1, "name": "FaultEpilogueZ", "spool": "hemp-rope (#B9996B Matte)", "items": [{"object_id": 2, "instance_name": "NestTall", "cx": 128.0, "cy": 128.0, "rot_z_deg": 0.0, "print_order": 1}]}],
            "by layer",
        )
        bad_epilogue = os.path.join(td, "fault_epilogue_crash.3mf")
        with zipfile.ZipFile(bad_tall, "r") as zin, zipfile.ZipFile(bad_epilogue, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(b"M106 P1 S255 ; 100% part cooling fan", b"M106 P1 S255 ; 100% part cooling fan\nG1 Z15.0 F1800")
                zout.writestr(item, raw)
        caught_epilogue = False
        try:
            verify_3mf_package(bad_epilogue, {"Nest": stl_nest})
        except AssertionError as exc:
            caught_epilogue = "Epilogue fan sweep Z" in str(exc)
        assert caught_epilogue, "Adversarial epilogue Z-crash trap failed!"

        # Trap I: 1:1:1:1 `Metadata/slice_info.config` `<object identify_id/name>` parity corruption
        bad_slice = os.path.join(td, "fault_slice_parity.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_slice, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/slice_info.config":
                    raw = raw.replace(b'name="CapOK"', b'name="CorruptName"')
                zout.writestr(item, raw)
        caught_slice = False
        try:
            verify_3mf_package(bad_slice, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_slice = "slice_info" in str(exc)
        assert caught_slice, "Adversarial slice_info parity trap failed!"

        # Trap J: Pre-lift epilogue XY travel inside G91 block before Z clears tall Nest (85.49 + 10 mm)
        bad_pre_lift = os.path.join(td, "fault_pre_lift_xy.3mf")
        with zipfile.ZipFile(bad_tall, "r") as zin, zipfile.ZipFile(bad_pre_lift, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(b"G91\nG1 Z10.0 F1800", b"G91\nG1 X15.00 Y15.00 F6000\nG1 Z10.0 F1800")
                zout.writestr(item, raw)
        caught_pre_lift = False
        try:
            verify_3mf_package(bad_pre_lift, {"Nest": stl_nest})
        except AssertionError as exc:
            caught_pre_lift = "Pre-lift epilogue XY" in str(exc)
        assert caught_pre_lift, "Adversarial pre-lift epilogue XY trap failed!"

        # Trap K: 5-way `object_id` parity corruption in `Metadata/plate_1.json` (even with matching identify_id & name)
        bad_oid = os.path.join(td, "fault_object_id_parity.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_oid, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.json":
                    pj_mod = json.loads(raw.decode("utf-8"))
                    pj_mod["instances"][0]["object_id"] = 99
                    raw = json.dumps(pj_mod, indent=2).encode("utf-8")
                zout.writestr(item, raw)
        caught_oid = False
        try:
            verify_3mf_package(bad_oid, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_oid = "5-way object_id" in str(exc)
        assert caught_oid, "Adversarial 5-way object_id parity trap failed!"

        # Trap L: `printer_model_id` / `filament_maps` downgrade (`N2S` -> `N1`) in `Metadata/slice_info.config`
        bad_n1 = os.path.join(td, "fault_slice_model_id.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_n1, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/slice_info.config":
                    raw = raw.replace(b'value="N2S"', b'value="N1"')
                zout.writestr(item, raw)
        caught_n1 = False
        try:
            verify_3mf_package(bad_n1, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_n1 = "printer_model_id=N2S" in str(exc)
        assert caught_n1, "Adversarial slice_info N2S/filament_maps trap failed!"

        # Trap M: Live `3dmodel.model` STL vertex-transformed `bbox_xyz_mm` drift inside valid `[6..250]` bounds
        bad_bbox = os.path.join(td, "fault_bbox_xyz_drift.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_bbox, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.json":
                    pj_mod = json.loads(raw.decode("utf-8"))
                    pj_mod["instances"][0]["bbox_xyz_mm"][0] += 1.5
                    raw = json.dumps(pj_mod, indent=2).encode("utf-8")
                zout.writestr(item, raw)
        caught_bbox = False
        try:
            verify_3mf_package(bad_bbox, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_bbox = "live transformed bbox_xyz_mm mismatch" in str(exc)
        assert caught_bbox, "Adversarial live 3dmodel world-bbox tamper trap failed!"

        # Trap N: Single-Z stub extrusion G-code inside `; EXECUTABLE_BLOCK_START..M400`
        bad_stub_z = os.path.join(td, "fault_stub_single_z.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_stub_z, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    pre_ex, rest_ex = raw.split(b"; EXECUTABLE_BLOCK_START\n", 1)
                    _, post_m400 = rest_ex.split(b"\nM400", 1)
                    stub_block = (
                        b"; EXECUTABLE_BLOCK_START\n"
                        b"; OBJECT_START order=1 id=101 name=CapOK\n"
                        b"G0 X102.00 Y102.00 F7200\n"
                        b"G0 Z0.20 F3000\n"
                        b"G1 X154.00 Y102.00 E0.350 F1800\n"
                        b"G1 X154.00 Y154.00 E0.350 F1800\n"
                        b"G1 X102.00 Y154.00 E0.350 F1800\n"
                        b"G1 X102.00 Y102.00 E0.350 F1800\n"
                        b"; OBJECT_END order=1 id=101 name=CapOK\n"
                        b"M400"
                    )
                    raw = pre_ex + stub_block + post_m400
                zout.writestr(item, raw)
        caught_stub_z = False
        try:
            verify_3mf_package(bad_stub_z, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_stub_z = "Single-Z" in str(exc) or "sparse Z contour" in str(exc) or "Top extrusion layer" in str(exc)
        assert caught_stub_z, "Adversarial single-Z stub G-code trap failed!"

        # Trap O: Missing `; EXECUTABLE_BLOCK_START..END` framing
        bad_exec = os.path.join(td, "fault_exec_block.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_exec, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(b"; EXECUTABLE_BLOCK_START", b"; REMOVED_EXEC_START")
                zout.writestr(item, raw)
        caught_exec = False
        try:
            verify_3mf_package(bad_exec, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_exec = "EXECUTABLE_BLOCK_START..END" in str(exc)
        assert caught_exec, "Adversarial EXECUTABLE_BLOCK_START..END trap failed!"

        # Trap P: 5-way `Metadata/model_settings.config` `<model_instance>` `instance_name` tamper
        bad_cfg_name = os.path.join(td, "fault_cfg_instance_name.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_cfg_name, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/model_settings.config":
                    raw = raw.replace(b'key="instance_name" value="CapOK"', b'key="instance_name" value="CorruptCfgName"')
                zout.writestr(item, raw)
        caught_cfg_name = False
        try:
            verify_3mf_package(bad_cfg_name, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_cfg_name = "5-way model_settings/plate_json instance_name mismatch" in str(exc)
        assert caught_cfg_name, "Adversarial model_settings instance_name parity trap failed!"

        # Trap Q: Cross-section extrusion XY point outside object bbox (even while inside [6..250] bed keepout)
        bad_contour_xy = os.path.join(td, "fault_contour_bbox_escape.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_contour_xy, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    pre_obj, rest_obj = raw.split(b"; OBJECT_START order=1 id=101 name=CapOK\n", 1)
                    first_ln, tail_ln = rest_obj.split(b"\n", 1)
                    raw = pre_obj + b"; OBJECT_START order=1 id=101 name=CapOK\n" + first_ln + b"\nG1 X220.00 Y220.00 E0.1000 F1800\n" + tail_ln
                zout.writestr(item, raw)
        caught_contour_xy = False
        try:
            verify_3mf_package(bad_contour_xy, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_contour_xy = "outside object" in str(exc)
        assert caught_contour_xy, "Adversarial cross-section contour bbox-escape trap failed!"

        # Trap R: Stale `.stl` suffix leak inside `Metadata/model_settings.config`
        bad_stl_meta = os.path.join(td, "fault_stl_suffix_meta.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_stl_meta, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/model_settings.config":
                    raw = raw.replace(b'value="Cap"', b'value="Cap.stl"')
                zout.writestr(item, raw)
        caught_stl_meta = False
        try:
            verify_3mf_package(bad_stl_meta, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_stl_meta = "Stale .stl suffix" in str(exc)
        assert caught_stl_meta, "Adversarial .stl metadata leak trap failed!"

        # Trap S: Downward G90 Z-drop reset inside a `by layer` multi-object G-code plate
        bad_bylayer_drop = os.path.join(td, "fault_bylayer_zdrop.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_bylayer_drop, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(
                        b"M400 ; wait buffer",
                        b"G0 X128.00 Y128.00 Z0.20 F7200\nG1 X132.00 Y128.00 E0.1000 F1800\nM400 ; wait buffer",
                    )
                zout.writestr(item, raw)
        caught_bylayer_drop = False
        try:
            verify_3mf_package(bad_bylayer_drop, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_bylayer_drop = "Non-monotone by-layer Z drop" in str(exc)
        assert caught_bylayer_drop, "Adversarial by-layer Z-drop reset trap failed!"

        # Trap T: Missing G28 homing command before executable print block
        bad_no_g28 = os.path.join(td, "fault_missing_g28.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_no_g28, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(b"G28 ; home all axes\n", b"")
                zout.writestr(item, raw)
        caught_missing_g28 = False
        try:
            verify_3mf_package(bad_no_g28, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_missing_g28 = "Missing mandatory G28" in str(exc)
        assert caught_missing_g28, "Adversarial missing G28 homing trap failed!"

        # Trap U: Simultaneous diagonal XYZ plunge (`G0 X.. Y.. Z0.20`) inside executable print block
        bad_diag_xyz = os.path.join(td, "fault_diag_xyz.3mf")
        with zipfile.ZipFile(bad_m190r, "r") as zin, zipfile.ZipFile(bad_diag_xyz, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(
                        b"G0 X128.00 Y128.00 Z15.00 F6000 ; safe center park\n; EXECUTABLE_BLOCK_START\n",
                        b"G0 X128.00 Y128.00 Z15.00 F6000 ; safe center park\n; EXECUTABLE_BLOCK_START\nG0 X140.00 Y140.00 Z0.20 F7200\n",
                    )
                zout.writestr(item, raw)
        caught_diag_xyz = False
        try:
            verify_3mf_package(bad_diag_xyz, {"Cap": stl_cap})
        except AssertionError as exc:
            caught_diag_xyz = "Simultaneous diagonal XYZ plunge" in str(exc)
        assert caught_diag_xyz, "Adversarial simultaneous diagonal XYZ plunge trap failed!"

        # Trap V: By-Object zero-Z-lift horizontal transfer across completed tall part
        bad_zero_lift = os.path.join(td, "fault_byobject_zero_lift.3mf")
        items_zero_lift = [
            {"object_id": 1, "instance_name": "CapFrontOK", "cx": 42.0, "cy": 72.0, "rot_z_deg": 0.0, "print_order": 1},
            {"object_id": 2, "instance_name": "NestRearOK", "cx": 212.0, "cy": 165.0, "rot_z_deg": 0.0, "print_order": 2},
        ]
        build_3mf_archive(bad_zero_lift, m_fault, [{"plate_id": 1, "name": "FaultZeroLift", "spool": "hemp-rope (#B9996B Matte)", "items": items_zero_lift}], "by object")
        bad_zero_lift_mut = os.path.join(td, "fault_byobject_zero_lift_mut.3mf")
        with zipfile.ZipFile(bad_zero_lift, "r") as zin, zipfile.ZipFile(bad_zero_lift_mut, "w") as zout:
            for item in zin.infolist():
                raw = zin.read(item.filename)
                if item.filename == "Metadata/plate_1.gcode":
                    raw = raw.replace(b" ; +5.0 mm vertical clearance lift after finished object", b"")
                    raw = raw.replace(b"G0 Z35.00 F3000", b"G0 Z30.00 F3000")
                zout.writestr(item, raw)
        caught_zero_lift = False
        try:
            verify_3mf_package(bad_zero_lift_mut, {"Cap": stl_cap, "Nest": stl_nest})
        except AssertionError as exc:
            caught_zero_lift = "By-object horizontal transfer at Z=" in str(exc)
        assert caught_zero_lift, "Adversarial by-object zero-lift transfer trap failed!"

    res["repo_side_effect_free"] = not write_repo
    res["default_selftest_repo_side_effect_free"] = True
    res["repo_archive_sha256_match"] = repo_archive_sha256_match
    res["repo_member_sha256_match"] = repo_member_sha256_match
    res["repo_3mf_mtime_gte_stl"] = repo_3mf_mtime_gte_stl
    res["repo_archive_sha256s"] = repo_archive_sha256s
    res["adversarial_fault_injection"] = {
        "xrail_collision_trapped": True,
        "shroud_interference_trapped": True,
        "bed_margin_violation_trapped": True,
        "blocking_m190r_trapped": True,
        "gcode_xy_oob_trapped": True,
        "post_park_xy_oob_trapped": True,
        "object_marker_parity_trapped": True,
        "epilogue_z_crash_trapped": True,
        "slice_info_parity_trapped": True,
        "pre_lift_epilogue_xy_trapped": True,
        "object_id_parity_trapped": True,
        "slice_printer_model_trapped": True,
        "bbox_xyz_tamper_trapped": True,
        "stub_single_z_gcode_trapped": True,
        "exec_block_marker_trapped": True,
        "model_settings_name_mismatch_trapped": True,
        "contour_bbox_escape_trapped": True,
        "stl_suffix_metadata_trapped": True,
        "bylayer_zdrop_trapped": True,
        "missing_g28_trapped": True,
        "diag_xyz_plunge_trapped": True,
        "by_object_zero_lift_trapped": True,
    }
    if write_repo:
        ro_snapshot = run_self_test(proj_dir, write_repo=False)
        # Canonicalize ephemeral /tmp build paths inside the persisted JSON report (0 `/tmp/` strings!)
        canonical_map = {
            "factory_11plate_3mf": os.path.join(proj_dir, "baya_a1_production_plates.3mf"),
            "express_byobject_3mf": os.path.join(proj_dir, "baya_a1_express_byobject.3mf"),
            "custom_orders_36up_3mf": os.path.join(proj_dir, "orders", "baya_custom_orders.3mf"),
        }
        for k_arch, c_path in canonical_map.items():
            if k_arch in ro_snapshot and isinstance(ro_snapshot[k_arch], dict):
                if "build" in ro_snapshot[k_arch] and isinstance(ro_snapshot[k_arch]["build"], dict):
                    ro_snapshot[k_arch]["build"]["path"] = c_path
                if "verification" in ro_snapshot[k_arch] and isinstance(ro_snapshot[k_arch]["verification"], dict):
                    ro_snapshot[k_arch]["verification"]["path"] = c_path
        ro_snapshot["mcts_node_id"] = "245"
        ro_snapshot["written_3mf_archives_verified"] = True
        with open(os.path.join(proj_dir, "baya_3mf_verification_report.json"), "w", encoding="utf-8") as fp:
            json.dump(ro_snapshot, fp, indent=2)
    return res


def main() -> int:
    ap = argparse.ArgumentParser(description="Baya Nest Lamp OPC .3mf Multi-Plate & By-Object Exporter")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--write-repo", action="store_true", help="Write generated .3mf files & report into project dir")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--proj-dir", default=PROJ_DIR)
    args = ap.parse_args()
    out = run_self_test(args.proj_dir, write_repo=args.write_repo) if args.self_test else export_all_plates(args.proj_dir)
    if args.json:
        print(json.dumps(out, indent=2))
    else:
        fv = out["factory_11plate_3mf"]["verification"]
        bv = out["express_byobject_3mf"]["verification"]
        print(
            f"BAYA_3MF_VERIFIED | factory={fv['plates_verified']} plates ({fv['total_instances']} instances, "
            f"margin>={fv['min_global_margin_mm']}mm, gap>={fv['min_global_gap_mm']}mm) | "
            f"by_object={bv['total_instances']} items ({bv['by_object_checks_passed']} checks PASS)"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
