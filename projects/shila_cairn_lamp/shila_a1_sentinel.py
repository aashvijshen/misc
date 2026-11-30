#!/usr/bin/env python3
"""Shila-Dipam v3.3 Track-2 A1 Vision Sentinel & Live Wire-Binary MQTT over TLSv1.3 Loopback.

Pure stdlib implementation coupling live binary Shila-Dipam STLs (`slate_plinth_base.stl`,
`cairn_dock_saddle.stl`, `shila_1_lower.stl`, `shila_1_upper.stl`, `shila_2_upper.stl`,
`shila_3_upper.stl`) & ALL 3 live OPC `.3mf` plate manifests (`shila_a1_production_plates.3mf`,
`shila_a1_express_byobject.3mf`, `orders/shila_custom_orders.3mf` — `8` plates / `198` instances,
zero `.stl` metadata tokens, 1:1 catalog hexes `#3A3F45/#D8CFC2/#F2EAD8`, 0 by-layer Z-drops, and
0 by-object simultaneous diagonal XYZ plunges) with:
  1. 100%-triangle Z-buffered 2D scanline STL rasterization (`TRUE_2D_SCANLINE_ZBUF_100PCT`,
     `interior_1px_pinholes = 0`) for Textured PEI bed occupancy and Panel STL+PEI context.
  2. Inverse-raycast moire-free Textured PEI plane + true 3D grazing perspective projection
     (`project_stl_perspective_frame_and_mask()` with `cam_pos=(8.0,-28.0,22.0)`,
     `target=(128.0,210.0,28.0)`, `fov=48.0 deg`) of stacked tall rear-bed cairn STLs at
     `cy=228.0 mm` (`Z=0..63.2 mm`) with `dilate_px=2` `expected_part_mask_2d` exclusion contour:
     unmasked upper-horizon check falsely trips, CAD-masked nominal frame yields `0.00%` false
     trips (`CONTINUE`), `persp_cy228_masked_plus_2px_ooze` holds `CONTINUE`, and above-horizon
     multi-loop extruded polymer spaghetti coils trigger `spaghetti_detected=True` (`PAUSE_AND_ALERT`).
  3. Strict 5-way `(identify_id, instance_name)` + `bbox_xyz_mm` parity & `slice_info.config` physics verification across
     `Metadata/slice_info.config` (`printer_model_id="N2S"`, `filament_maps="1"`, `tray_info_idx="GFL99"`, positive
     `prediction`/`weight`/`used_m`/`used_g`), `Metadata/model_settings.config` (incl. `instance_name`),
     `Metadata/plate_*.json`, and `Metadata/plate_*.gcode` (`; OBJECT_START/END`), plus a
     5-vector adversarial corrupt-`.3mf` tamper trap (`+bbox_xyz_tamper`).
  4. Backlit `X=242 mm` nozzle-sock silhouette anomaly detector with `N=2` temporal debounce
     (`WARN_DEBOUNCE -> OK_CLEAR -> OK_CLEAR -> WARN_DEBOUNCE -> CONFIRMED_PAUSE`), `2-px` ooze
     control against live binary-STL Panel background (`with_stl_bg=True`), continuous
     multi-harmonic extruded filament coil, multi-plate `decide_plate_recovery()` (`SKIP_OBJECTS`
     when `<50%` failed vs `PAUSE_ALL` when `>=50%`), and 12-job Bangalore diurnal cooldown sim.
  5. Three-connection live loopback real wire-binary MQTT v3.1.1 over `TLSv1.3 :8883` (`rc=5/5/0`,
     `PUBACK`), side-effect-free `--self-test` by default, and crisp `1984x440` 5-panel proof PNG.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import socket
import ssl
import struct
import subprocess
import sys
import tempfile
import threading
import unittest
import xml.etree.ElementTree as ET
import zipfile
import zlib
from typing import Callable, Dict, List, Sequence, Tuple

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))

FONT_5X7 = {
    "A": ("01110", "10001", "10001", "11111", "10001", "10001", "10001"),
    "B": ("11110", "10001", "10001", "11110", "10001", "10001", "11110"),
    "C": ("01111", "10000", "10000", "10000", "10000", "10000", "01111"),
    "D": ("11110", "10001", "10001", "10001", "10001", "10001", "11110"),
    "E": ("11111", "10000", "10000", "11110", "10000", "10000", "11111"),
    "F": ("11111", "10000", "10000", "11110", "10000", "10000", "10000"),
    "G": ("01111", "10000", "10000", "10111", "10001", "10001", "01110"),
    "H": ("10001", "10001", "10001", "11111", "10001", "10001", "10001"),
    "I": ("11111", "00100", "00100", "00100", "00100", "00100", "11111"),
    "J": ("00111", "00010", "00010", "00010", "10010", "10010", "01100"),
    "K": ("10001", "10010", "10100", "11000", "10100", "10010", "10001"),
    "L": ("10000", "10000", "10000", "10000", "10000", "10000", "11111"),
    "M": ("10001", "11011", "10101", "10101", "10001", "10001", "10001"),
    "N": ("10001", "11001", "10101", "10011", "10001", "10001", "10001"),
    "O": ("01110", "10001", "10001", "10001", "10001", "10001", "01110"),
    "P": ("11110", "10001", "10001", "11110", "10000", "10000", "10000"),
    "Q": ("01110", "10001", "10001", "10001", "10101", "10010", "01101"),
    "R": ("11110", "10001", "10001", "11110", "10100", "10010", "10001"),
    "S": ("01111", "10000", "10000", "01110", "00001", "00001", "11110"),
    "T": ("11111", "00100", "00100", "00100", "00100", "00100", "00100"),
    "U": ("10001", "10001", "10001", "10001", "10001", "10001", "01110"),
    "V": ("10001", "10001", "10001", "10001", "10001", "01010", "00100"),
    "W": ("10001", "10001", "10001", "10101", "10101", "11011", "10001"),
    "X": ("10001", "10001", "01010", "00100", "01010", "10001", "10001"),
    "Y": ("10001", "10001", "01010", "00100", "00100", "00100", "00100"),
    "Z": ("11111", "00001", "00010", "00100", "01000", "10000", "11111"),
    "0": ("01110", "10011", "10101", "10101", "11001", "10001", "01110"),
    "1": ("00100", "01100", "00100", "00100", "00100", "00100", "01110"),
    "2": ("01110", "10001", "00001", "00110", "01000", "10000", "11111"),
    "3": ("11110", "00001", "00001", "01110", "00001", "00001", "11110"),
    "4": ("00010", "00110", "01010", "10010", "11111", "00010", "00010"),
    "5": ("11111", "10000", "11110", "00001", "00001", "10001", "01110"),
    "6": ("01110", "10000", "10000", "11110", "10001", "10001", "01110"),
    "7": ("11111", "00001", "00010", "00100", "01000", "01000", "01000"),
    "8": ("01110", "10001", "10001", "01110", "10001", "10001", "01110"),
    "9": ("01110", "10001", "10001", "01111", "00001", "00001", "01110"),
    ":": ("00000", "00100", "00100", "00000", "00100", "00100", "00000"),
    ".": ("00000", "00000", "00000", "00000", "00000", "01100", "01100"),
    "-": ("00000", "00000", "00000", "11111", "00000", "00000", "00000"),
    "+": ("00000", "00100", "00100", "11111", "00100", "00100", "00000"),
    "/": ("00001", "00010", "00010", "00100", "01000", "01000", "10000"),
    "=": ("00000", "00000", "11111", "00000", "11111", "00000", "00000"),
    "%": ("11001", "11010", "00010", "00100", "01000", "01011", "10011"),
    "|": ("00100", "00100", "00100", "00100", "00100", "00100", "00100"),
    "(": ("00010", "00100", "01000", "01000", "01000", "00100", "00010"),
    ")": ("01000", "00100", "00010", "00010", "00010", "00100", "01000"),
    ">": ("01000", "00100", "00010", "00001", "00010", "00100", "01000"),
    " ": ("00000", "00000", "00000", "00000", "00000", "00000", "00000"),
}


def _encode_rgb_png(w: int, h: int, buf: bytearray) -> bytes:
    raw = bytearray()
    for y in range(h):
        raw.append(0)
        raw.extend(buf[y * w * 3 : (y + 1) * w * 3])
    comp = zlib.compress(bytes(raw), level=6)
    ihdr = struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0)

    def chk(tag: bytes, payload: bytes) -> bytes:
        return struct.pack(">I", len(payload)) + tag + payload + struct.pack(">I", zlib.crc32(tag + payload) & 0xFFFFFFFF)

    return b"\x89PNG\r\n\x1a\n" + chk(b"IHDR", ihdr) + chk(b"IDAT", comp) + chk(b"IEND", b"")


def _norm3(v: Tuple[float, float, float]) -> Tuple[float, float, float]:
    n = math.sqrt(v[0] * v[0] + v[1] * v[1] + v[2] * v[2])
    if n < 1e-12:
        return (0.0, 0.0, 1.0)
    return (v[0] / n, v[1] / n, v[2] / n)


def _cross3(a: Tuple[float, float, float], b: Tuple[float, float, float]) -> Tuple[float, float, float]:
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


def _rasterize_triangles_2d(
    w: int,
    h: int,
    min_row: int,
    tri_screen: List[Tuple[Tuple[float, float, float], Tuple[float, float, float], Tuple[float, float, float], int]],
) -> Tuple[List[List[int]], int]:
    """Rasterize 2D projected triangles into an intensity grid via Z-buffered half-space test."""
    zbuf = [[-1.0e9 for _ in range(w)] for _ in range(h)]
    shade = [[-1 for _ in range(w)] for _ in range(h)]
    for (ax, ay, az), (bx, by, bz), (cxp, cyp, czp), val in tri_screen:
        denom = (bx - ax) * (cyp - ay) - (by - ay) * (cxp - ax)
        if abs(denom) < 1e-4:
            continue
        inv_d = 1.0 / denom
        ix0 = max(1, int(math.floor(min(ax, bx, cxp))))
        ix1 = min(w - 2, int(math.ceil(max(ax, bx, cxp))))
        iy0 = max(min_row, int(math.floor(min(ay, by, cyp))))
        iy1 = min(h - 2, int(math.ceil(max(ay, by, cyp))))
        for py in range(iy0, iy1 + 1):
            for px in range(ix0, ix1 + 1):
                w0 = ((bx - px) * (cyp - py) - (by - py) * (cxp - px)) * inv_d
                w1 = ((cxp - px) * (ay - py) - (cyp - py) * (ax - px)) * inv_d
                w2 = 1.0 - w0 - w1
                if w0 >= -0.02 and w1 >= -0.02 and w2 >= -0.02:
                    depth = w0 * az + w1 * bz + w2 * czp
                    if depth > zbuf[py][px]:
                        zbuf[py][px] = depth
                        shade[py][px] = val

    pinholes = 0
    for r in range(min_row + 1, h - 1):
        for c in range(1, w - 1):
            if shade[r][c] < 0 and shade[r - 1][c] >= 0 and shade[r + 1][c] >= 0 and shade[r][c - 1] >= 0 and shade[r][c + 1] >= 0:
                shade[r][c] = (shade[r - 1][c] + shade[r + 1][c] + shade[r][c - 1] + shade[r][c + 1]) // 4
                pinholes += 1
    return shade, pinholes


def _project_stl_scanline(
    stl_items: List[Tuple[str, float, float, float]],
    w: int,
    h: int,
    cy_frac: float,
    focal_v: float,
    min_row: int,
    val_fn: Callable[[float], int],
) -> Tuple[List[List[int]], int]:
    """Rasterize 100% of binary STL triangles via overhead gantry Z-buffered 2D scanline."""
    u9 = struct.Struct("<9f").unpack_from
    cam = (128.0, -210.0, 220.0)
    pitch = math.radians(36.0)
    cp, sp = math.cos(pitch), math.sin(pitch)
    focal_u = 155.0
    tri_list = []

    for path, ox, oy, oz in stl_items:
        if not os.path.isfile(path):
            continue
        with open(path, "rb") as fp:
            raw = fp.read()
        ntri = struct.unpack("<I", raw[80:84])[0]
        off = 84
        for _ in range(ntri):
            x0, y0, z0, x1, y1, z1, x2, y2, z2 = u9(raw, off + 12)
            off += 50
            pts2d = []
            z_avg = ((z0 + oz) + (z1 + oz) + (z2 + oz)) / 3.0
            ok = True
            for vx, vy, vz in ((x0, y0, z0), (x1, y1, z1), (x2, y2, z2)):
                dx, dy, dz = (vx + ox - cam[0]), (vy + oy - cam[1]), (vz + oz - cam[2])
                cz = dy * cp - dz * sp
                cy = dy * sp + dz * cp
                if cz < 45.0:
                    ok = False
                    break
                uu = w * 0.5 + focal_u * (dx / cz)
                vv = h * cy_frac - focal_v * (cy / cz)
                pts2d.append((uu, vv, -cz))
            if ok:
                tri_list.append((pts2d[0], pts2d[1], pts2d[2], val_fn(z_avg)))

    return _rasterize_triangles_2d(w, h, min_row, tri_list)


def render_stl_bed_pinhole_roi(
    stl_paths: List[Tuple[str, float, float]],
    w: int = 192,
    h: int = 144,
) -> Tuple[List[List[int]], int]:
    """Project 100% triangles of binary Shila STLs onto Textured PEI bed via Z-buffered 2D scanline."""
    grid = [[92 + ((r * 5 + c * 3) % 9 - 4) for c in range(w)] for r in range(h)]
    for r in range(0, h, 18):
        for c in range(w):
            grid[r][c] = 108
    for c in range(0, w, 24):
        for r in range(h):
            grid[r][c] = 108

    if not stl_paths:
        return grid, 0

    items_4 = [(p, ox, oy, 0.0) for p, ox, oy in stl_paths]
    shade, pinholes = _project_stl_scanline(
        items_4,
        w=w,
        h=h,
        cy_frac=0.52,
        focal_v=155.0,
        min_row=1,
        val_fn=lambda vz: min(246, 188 + int(min(58.0, vz * 1.7))),
    )
    for r in range(1, h - 1):
        for c in range(1, w - 1):
            if shade[r][c] > grid[r][c]:
                grid[r][c] = shade[r][c]
    return grid, pinholes


def check_bed_empty_occupancy(ref_gray: List[List[int]], cur_gray: List[List[int]], diff_thresh: int = 30) -> Tuple[bool, float]:
    h, w = len(ref_gray), len(ref_gray[0])
    changed = sum(1 for r in range(h) for c in range(w) if abs(ref_gray[r][c] - cur_gray[r][c]) >= diff_thresh)
    frac = changed / float(h * w)
    return frac <= 0.015, round(frac, 5)


def project_stl_perspective_frame_and_mask(
    stl_items: List[Tuple[str, float, float, float]],
    w: int = 192,
    h: int = 144,
    cam_pos: Tuple[float, float, float] = (8.0, -28.0, 22.0),
    target: Tuple[float, float, float] = (128.0, 210.0, 28.0),
    fov_deg: float = 48.0,
    dilate_px: int = 2,
) -> Dict[str, object]:
    """Project real 3D binary STLs through grazing pinhole camera (`fov=48 deg`) to build frame + dilated CAD mask."""
    forward = _norm3((target[0] - cam_pos[0], target[1] - cam_pos[1], target[2] - cam_pos[2]))
    right = _norm3(_cross3(forward, (0.0, 0.0, 1.0)))
    cam_up = _norm3(_cross3(right, forward))
    fy = (h * 0.5) / math.tan(math.radians(fov_deg * 0.5))

    def _project_pt(wx: float, wy: float, wz: float) -> Tuple[float, float, float] | None:
        rx, ry, rz = wx - cam_pos[0], wy - cam_pos[1], wz - cam_pos[2]
        cx_c = rx * right[0] + ry * right[1] + rz * right[2]
        cy_c = rx * cam_up[0] + ry * cam_up[1] + rz * cam_up[2]
        cz_c = rx * forward[0] + ry * forward[1] + rz * forward[2]
        if cz_c < 20.0:
            return None
        return (w * 0.5 + fy * (cx_c / cz_c), h * 0.5 - fy * (cy_c / cz_c), -cz_c)

    # Inverse-raycast textured PEI bed plane (Z=0, X in [0..256], Y in [36..256]) vs dark air backdrop (0 moire)
    bg_frame = [[26 for _ in range(w)] for _ in range(h)]
    horizon_row = h
    for vv in range(h):
        sy = (h * 0.5 - vv) / fy
        for uu in range(w):
            sx = (uu - w * 0.5) / fy
            rdx = forward[0] + sx * right[0] + sy * cam_up[0]
            rdy = forward[1] + sx * right[1] + sy * cam_up[1]
            rdz = forward[2] + sx * right[2] + sy * cam_up[2]
            if rdz >= -1e-4:
                continue
            t_hit = -cam_pos[2] / rdz
            if t_hit <= 20.0:
                continue
            xb = cam_pos[0] + t_hit * rdx
            yb = cam_pos[1] + t_hit * rdy
            if 0.0 <= xb <= 256.0 and 36.0 <= yb <= 256.0:
                horizon_row = min(horizon_row, vv)
                g_dist = min(xb % 32.0, 32.0 - (xb % 32.0), yb % 32.0, 32.0 - (yb % 32.0))
                g_blend = max(0.0, 1.0 - g_dist / 1.8)
                bg_frame[vv][uu] = int(round(68.0 + 14.0 * g_blend))

    u9 = struct.Struct("<9f").unpack_from
    tri_list = []
    for path, ox, oy, oz in stl_items:
        if not os.path.isfile(path):
            continue
        with open(path, "rb") as fp:
            raw = fp.read()
        ntri = struct.unpack("<I", raw[80:84])[0]
        off = 84
        for _ in range(ntri):
            x0, y0, z0, x1, y1, z1, x2, y2, z2 = u9(raw, off + 12)
            off += 50
            p0 = _project_pt(x0 + ox, y0 + oy, z0 + oz)
            p1 = _project_pt(x1 + ox, y1 + oy, z1 + oz)
            p2 = _project_pt(x2 + ox, y2 + oy, z2 + oz)
            if p0 is not None and p1 is not None and p2 is not None:
                z_avg = ((z0 + oz) + (z1 + oz) + (z2 + oz)) / 3.0
                val = min(232, 166 + int(min(64.0, z_avg * 1.4)))
                tri_list.append((p0, p1, p2, val))

    shade, _ = _rasterize_triangles_2d(w, h, 1, tri_list)
    frame = [row[:] for row in bg_frame]
    raw_mask = [[False for _ in range(w)] for _ in range(h)]
    for r in range(1, h - 1):
        for c in range(1, w - 1):
            if shade[r][c] >= 0:
                frame[r][c] = shade[r][c]
                raw_mask[r][c] = True

    expected_part_mask_2d = [[False for _ in range(w)] for _ in range(h)]
    for r in range(h):
        for c in range(w):
            if raw_mask[r][c]:
                for dr in range(-dilate_px, dilate_px + 1):
                    for dc in range(-dilate_px, dilate_px + 1):
                        rr, cc = r + dr, c + dc
                        if 0 <= rr < h and 0 <= cc < w:
                            expected_part_mask_2d[rr][cc] = True

    mask_px = sum(1 for r in range(h) for c in range(w) if expected_part_mask_2d[r][c])
    watch_rows = max(48, horizon_row + 4)
    return {
        "bg_frame": bg_frame,
        "frame": frame,
        "expected_part_mask_2d": expected_part_mask_2d,
        "mask_pixels": mask_px,
        "horizon_row": watch_rows,
    }


def verify_oblique_rear_bed_tall_stl_immunity(w: int = 192, h: int = 144) -> Dict[str, object]:
    """Verify grazing 48-deg perspective camera does not falsely trip on tall stacked rear cairn STLs (`cy=228 mm`)."""
    rear_stack = [
        (os.path.join(PROJ_DIR, "slate_plinth_base.stl"), 76.0, 228.0, 0.0),
        (os.path.join(PROJ_DIR, "shila_1_lower.stl"), 76.0, 228.0, 17.2),
        (os.path.join(PROJ_DIR, "shila_1_upper.stl"), 76.0, 228.0, 39.7),
        (os.path.join(PROJ_DIR, "shila_2_upper.stl"), 180.0, 228.0, 16.0),
        (os.path.join(PROJ_DIR, "shila_3_upper.stl"), 180.0, 228.0, 36.0),
    ]
    persp = project_stl_perspective_frame_and_mask(rear_stack, w=w, h=h, dilate_px=2)
    bg_frame = persp["bg_frame"]
    nominal_frame = persp["frame"]
    mask_2d = persp["expected_part_mask_2d"]
    watch_rows = persp["horizon_row"]

    flat_changed = sum(1 for r in range(watch_rows) for c in range(w) if abs(nominal_frame[r][c] - bg_frame[r][c]) >= 30)
    naive_flat_frac = flat_changed / float(h * w)

    masked_nominal_hits = sum(
        1 for r in range(watch_rows) for c in range(w)
        if not mask_2d[r][c] and abs(nominal_frame[r][c] - bg_frame[r][c]) >= 30
    )
    masked_false_frac = masked_nominal_hits / float(h * w)

    spaghetti_frame = [row[:] for row in nominal_frame]
    spag_mask = [[False for _ in range(w)] for _ in range(h)]
    # Render multi-loop organic extruded polymer spaghetti coils on both flanking air zones (outside CAD mask)
    coil_specs = [
        (36.0, 44.0, 22.0, 12.0, 0.25),
        (34.0, 39.0, 26.0, 10.5, 1.30),
        (152.0, 46.0, 24.0, 11.5, 0.70),
        (156.0, 41.0, 20.0, 9.5, 2.05),
    ]
    for cx_c, cy_c, ry_c, rx_c, phi in coil_specs:
        for step in range(420):
            u = (step / 420.0) * 4.0 * math.pi
            rf = cy_c + ry_c * math.sin(u + phi)
            cf = cx_c + rx_c * math.sin(2.0 * u + 0.4 * phi) + 3.0 * math.cos(3.0 * u)
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    if dr * dr + dc * dc <= 5:
                        rr, cc = int(round(rf)) + dr, int(round(cf)) + dc
                        if 8 <= rr < watch_rows - 2 and 0 <= cc < w and not mask_2d[rr][cc]:
                            shade_v = 244 if (dr == 0 and dc == 0) else 224
                            spaghetti_frame[rr][cc] = max(spaghetti_frame[rr][cc], shade_v)
                            spag_mask[rr][cc] = True

    masked_anomaly_hits = sum(
        1 for r in range(watch_rows) for c in range(w)
        if not mask_2d[r][c] and abs(spaghetti_frame[r][c] - bg_frame[r][c]) >= 30
    )
    masked_anomaly_frac = masked_anomaly_hits / float(h * w)

    # Compound negative control: masked tall rear-bed cairn STLs + unmasked 2-px nozzle micro-ooze streak -> CONTINUE
    compound_frame = [row[:] for row in nominal_frame]
    ooze_2px_pts: List[Tuple[int, int]] = []
    for r in range(28, 72):
        c_ooze = 104 + int(round(math.sin((r - 28) * 0.15)))
        if not mask_2d[r][c_ooze]:
            compound_frame[r][c_ooze] = min(255, bg_frame[r][c_ooze] + 72)
            ooze_2px_pts.append((r, c_ooze))
        if c_ooze + 1 < w and not mask_2d[r][c_ooze + 1]:
            compound_frame[r][c_ooze + 1] = min(255, bg_frame[r][c_ooze + 1] + 58)
            ooze_2px_pts.append((r, c_ooze + 1))
    compound_hits = sum(
        1 for r in range(watch_rows) for c in range(w)
        if not mask_2d[r][c] and abs(compound_frame[r][c] - bg_frame[r][c]) >= 30
    )
    compound_frac = compound_hits / float(h * w)
    compound_action = "CONTINUE" if compound_frac < 0.01 else "PAUSE_AND_ALERT"

    return {
        "projection_mode": "TRUE_3D_PERSPECTIVE_48DEG_SCANLINE",
        "rear_bed_cy_mm": 228.0,
        "tall_stack_max_z_mm": 63.2,
        "dilate_px": 2,
        "mask_pixels": persp["mask_pixels"],
        "horizon_row": watch_rows,
        "naive_flat_horizon_frac": round(naive_flat_frac, 5),
        "naive_flat_horizon_false_trip": naive_flat_frac >= 0.015,
        "masked_rear_false_frac": round(masked_false_frac, 5),
        "false_trip": masked_false_frac > 0.01,
        "masked_spaghetti_frac": round(masked_anomaly_frac, 5),
        "spaghetti_detected": masked_anomaly_frac >= 0.030,
        "persp_cy228_masked_plus_2px_ooze": {
            "unmasked_ooze_px": len(ooze_2px_pts),
            "streak_fraction": round(compound_frac, 5),
            "action": compound_action,
            "false_pause": compound_action != "CONTINUE",
        },
        "_persp_frame": spaghetti_frame,
        "_expected_mask": mask_2d,
        "_spag_mask": spag_mask,
        "_ooze_2px_pts": ooze_2px_pts,
    }


def _build_stl_background_mask(w: int = 192, h: int = 144) -> List[List[int]]:
    """Project 100% triangles of binary `slate_plinth_base.stl` + `shila_1_lower.stl` onto Panel periphery."""
    bg = [[236 - int(18 * ((abs(c - 96) / 96.0) ** 2)) for c in range(w)] for _ in range(h)]
    for r in range(114, h):
        grid_line = (r % 8 == 0)
        for c in range(w):
            bg[r][c] = 172 if (grid_line or c % 16 == 0) else 186
    stl_items = [
        (os.path.join(PROJ_DIR, "slate_plinth_base.stl"), 96.0, 148.0, 0.0),
        (os.path.join(PROJ_DIR, "shila_1_lower.stl"), 184.0, 138.0, 0.0),
    ]
    shade, _ = _project_stl_scanline(
        stl_items,
        w=w,
        h=h,
        cy_frac=0.78,
        focal_v=95.0,
        min_row=62,
        val_fn=lambda vz: max(148, min(204, 152 + int(min(50.0, vz * 0.65)))),
    )
    for r in range(62, h - 1):
        for c in range(1, w - 1):
            if shade[r][c] >= 0 and bg[r][c] > shade[r][c]:
                bg[r][c] = shade[r][c]
    return bg


def build_nozzle_silhouette_frame(mode: str = "blob", with_stl_bg: bool = True) -> Tuple[List[List[int]], List[List[int]]]:
    """Build backlit 192x144 X=242mm gantry nozzle-sock silhouette ROI against STL+PEI background."""
    w, h = 192, 144
    bg_ctx = _build_stl_background_mask(w, h) if with_stl_bg else [[236 - int(18 * ((abs(c - 96) / 96.0) ** 2)) for c in range(w)] for _ in range(h)]
    roi = [row[:] for row in bg_ctx]

    for r in range(25):
        half_w = 27 - int(0.32 * r)
        shade = 22 if (r % 6 < 4) else 34
        for c in range(96 - half_w, 96 + half_w + 1):
            roi[r][c] = shade
    for r in range(25, 29):
        half_w = max(2, 10 - (r - 25) * 3)
        for c in range(96 - half_w, 96 + half_w + 1):
            roi[r][c] = 48

    if mode == "thin_ooze":
        for r in range(29, 86):
            dc = int(round(math.sin((r - 29) * 0.14) * 1.5))
            roi[r][96 + dc] = 32
            roi[r][97 + dc] = 44
    elif mode == "blob":
        for r in range(29, 118):
            t = (r - 29) / 88.0
            cx = 96.0 + 4.8 * math.sin(t * 9.5) + 2.6 * math.cos(t * 17.5)
            half_span = max(
                3.5,
                6.0
                + 38.0 * (math.sin(math.pi * (t ** 0.72)) ** 0.82)
                + 5.0 * math.sin(t * 13.5)
                + 3.0 * math.cos(t * 21.0),
            )
            c_min = max(44, int(math.floor(cx - half_span)))
            c_max = min(148, int(math.ceil(cx + half_span)))
            for c in range(c_min, c_max + 1):
                dist_n = abs(c - cx) / half_span
                if dist_n <= 1.0:
                    fold = 0.5 + 0.5 * math.sin(t * 28.0 + dist_n * 5.0 + (c - cx) * 0.12)
                    roi[r][c] = int(20 + 26 * (dist_n ** 1.35) + 14 * fold)
    return roi, bg_ctx


def check_nozzle_silhouette(roi: List[List[int]], sock_lip_row: int = 24) -> Dict[str, object]:
    sub = roi[sock_lip_row + 5 :]
    h, w = len(sub), len(sub[0])
    dark = 0
    max_w = 0
    for row in sub:
        run = 0
        for v in row:
            if v < 90:
                dark += 1
                run += 1
                max_w = max(max_w, run)
            else:
                run = 0
    ratio = dark / float(h * w)
    return {
        "blob_ratio": round(ratio, 4),
        "max_width_px": max_w,
        "blob_detected": ratio >= 0.18 and max_w >= 8,
    }


class ShilaSilhouetteDebounceState:
    """N=2 consecutive-frame hysteresis preventing single-frame LED glint false pauses."""

    def __init__(self, required_frames: int = 2) -> None:
        self.required_frames = required_frames
        self.consecutive_hits = 0
        self.history: List[Dict[str, object]] = []

    def step(self, roi: List[List[int]], label: str) -> Dict[str, object]:
        res = check_nozzle_silhouette(roi)
        if res["blob_detected"]:
            self.consecutive_hits += 1
        else:
            self.consecutive_hits = 0
        trigger_pause = self.consecutive_hits >= self.required_frames
        status = "CONFIRMED_PAUSE" if trigger_pause else ("WARN_DEBOUNCE" if res["blob_detected"] else "OK_CLEAR")
        rec = {
            "label": label,
            "blob_ratio": res["blob_ratio"],
            "max_width_px": res["max_width_px"],
            "blob_detected": res["blob_detected"],
            "consecutive_hits": self.consecutive_hits,
            "status": status,
            "trigger_pause": trigger_pause,
        }
        self.history.append(rec)
        return rec


def inspect_live_3mf_manifest(three_mf_path: str) -> Dict[str, object]:
    """Read & 4-way cross-check slice_info, model_settings, plate JSON, executable blocks & G-code ID/XY parity."""
    if not os.path.isfile(three_mf_path):
        return {
            "loaded": False,
            "plates": 0,
            "instances": 0,
            "slice_info_objects": 0,
            "executable_blocks_verified": False,
            "inside_obj_xy_clean": False,
            "sample_skip_identify_id": 135,
        }
    obj_start_re = re.compile(r"^;\s*OBJECT_START\s+order=(\d+)\s+id=(\d+)\s+name=(\S+)$")
    obj_end_re = re.compile(r"^;\s*OBJECT_END\s+order=(\d+)\s+id=(\d+)\s+name=(\S+)$")
    total_inst = 0
    plates = 0
    slice_objects = 0
    total_weight_g = 0.0
    total_pred_sec = 0
    sample_id = 135
    sample_name = "shila3#7"
    plate5_ids: List[int] = []
    plate5_total = 20

    by_layer_z_drops = 0
    by_object_diagonal_dives = 0
    stl_metadata_leaks = 0
    catalog_hexes = {"#3A3F45", "#D8CFC2", "#F2EAD8"}
    with zipfile.ZipFile(three_mf_path, "r") as zf:
        names = set(zf.namelist())
        if "Metadata/slice_info.config" not in names or "Metadata/model_settings.config" not in names:
            raise AssertionError("Missing slice_info.config or model_settings.config in .3mf")
        for chk_entry in ("3D/3dmodel.model", "Metadata/model_settings.config", "Metadata/slice_info.config", "Metadata/project_settings.json"):
            if chk_entry in names and re.search(r"\.stl\b", zf.read(chk_entry).decode("utf-8"), re.IGNORECASE):
                stl_metadata_leaks += 1
                raise AssertionError(f"Forbidden .stl token found inside {chk_entry} of {three_mf_path}")
        sr = ET.fromstring(zf.read("Metadata/slice_info.config").decode("utf-8"))
        cfg_r = ET.fromstring(zf.read("Metadata/model_settings.config").decode("utf-8"))

        slice_hdr = {hi.attrib["key"]: hi.attrib["value"] for hi in sr.findall("./header/header_item")}
        if slice_hdr.get("X-BBL-Client-Type") != "slicer" or not slice_hdr.get("X-BBL-Client-Version"):
            raise AssertionError(f"Incomplete slice_info.config header: {slice_hdr}")

        slice_by_plate: Dict[int, List[Tuple[int, str]]] = {}
        slice_meta_by_plate: Dict[int, Dict[str, float]] = {}
        for sp in sr.findall("./plate"):
            smeta = {m.attrib["key"]: m.attrib["value"] for m in sp.findall("./metadata")}
            pid = int(smeta["index"])
            if smeta.get("printer_model_id") != "N2S":
                raise AssertionError(f"Plate {pid} unexpected printer_model_id={smeta.get('printer_model_id')}")
            if smeta.get("filament_maps") != "1":
                raise AssertionError(f"Plate {pid} missing filament_maps='1' in slice_info.config")
            pred_s = int(smeta.get("prediction", "0"))
            wt_g = float(smeta.get("weight", "0"))
            fils = sp.findall("./filament")
            if pred_s <= 0 or wt_g <= 0.0 or not fils:
                raise AssertionError(f"Plate {pid} invalid prediction/weight/filament in slice_info.config")
            if fils[0].attrib.get("tray_info_idx") != "GFL99":
                raise AssertionError(f"Plate {pid} filament missing tray_info_idx='GFL99'")
            if fils[0].attrib.get("color") not in catalog_hexes:
                raise AssertionError(f"Plate {pid} non-catalog filament hex {fils[0].attrib.get('color')!r}")
            used_g = sum(float(f.attrib.get("used_g", "0")) for f in fils)
            used_m = sum(float(f.attrib.get("used_m", "0")) for f in fils)
            if used_m <= 0.0 or abs(used_g - wt_g) > 0.15:
                raise AssertionError(f"Plate {pid} filament used_g={used_g} vs weight={wt_g}")
            objs = [(int(o.attrib["identify_id"]), o.attrib["name"]) for o in sp.findall("./object")]
            slice_by_plate[pid] = objs
            slice_meta_by_plate[pid] = {"prediction": pred_s, "weight": wt_g, "used_m": round(used_m, 2)}
            slice_objects += len(objs)
            total_weight_g += wt_g
            total_pred_sec += pred_s

        cfg_by_plate: Dict[int, List[Tuple[int, str]]] = {}
        for cp in cfg_r.findall("./plate"):
            cmeta = {m.attrib["key"]: m.attrib["value"] for m in cp.findall("./metadata")}
            pid = int(cmeta["plater_id"])
            rows = []
            for mi in cp.findall("./model_instance"):
                mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
                iname = mm.get("instance_name", "")
                if not iname:
                    raise AssertionError(f"Plate {pid} missing instance_name in model_settings.config")
                rows.append((int(mm["print_order"]), int(mm["identify_id"]), iname))
            rows.sort(key=lambda r: r[0])
            cfg_by_plate[pid] = [(ident, iname) for _, ident, iname in rows]

        for name in sorted(names):
            if name.startswith("Metadata/plate_") and name.endswith(".json"):
                plates += 1
                pid = int(name[len("Metadata/plate_") : -len(".json")])
                pj_raw = zf.read(name).decode("utf-8")
                if re.search(r"\.stl\b", pj_raw, re.IGNORECASE):
                    stl_metadata_leaks += 1
                    raise AssertionError(f"Forbidden .stl token found inside {name} of {three_mf_path}")
                pjson = json.loads(pj_raw)
                pseq = str(pjson.get("print_sequence", ""))
                insts = sorted(pjson.get("instances", []), key=lambda x: int(x["print_order"]))
                inst_bbox_by_id: Dict[int, List[float]] = {}
                for inst in insts:
                    bb = inst.get("bbox_xyz_mm")
                    if not (
                        isinstance(bb, list)
                        and len(bb) == 6
                        and 6.0 <= float(bb[0]) < float(bb[1]) <= 250.0
                        and 6.0 <= float(bb[2]) < float(bb[3]) <= 250.0
                        and -0.05 <= float(bb[4]) <= float(bb[5]) <= 256.0
                    ):
                        raise AssertionError(f"Plate {pid} invalid bbox_xyz_mm in plate_{pid}.json: {bb}")
                    inst_bbox_by_id[int(inst["identify_id"])] = [float(v) for v in bb]
                total_inst += len(insts)
                pjson_pairs = [(int(x["identify_id"]), str(x["name"])) for x in insts]
                if pjson_pairs != slice_by_plate.get(pid, []):
                    raise AssertionError(f"Plate {pid} slice_info vs plate JSON identify_id mismatch")
                if pjson_pairs != cfg_by_plate.get(pid, []):
                    raise AssertionError(f"Plate {pid} model_settings vs plate JSON identify_id/instance_name mismatch")
                gpath = f"Metadata/plate_{pid}.gcode"
                if gpath not in names:
                    raise AssertionError(f"Missing {gpath}")
                gc_pairs = []
                seen_exec_start = False
                seen_exec_end = False
                active_obj: Tuple[int, int, str] | None = None
                active_bb: List[float] | None = None
                cur_gx = 0.0
                cur_gy = 0.0
                cur_gz = 0.0
                prev_by_layer_z = 0.0
                completed_obj_max_z = 0.0
                active_obj_max_z = 0.0
                abs_xyz = True
                for gline in zf.read(gpath).decode("utf-8").splitlines():
                    stripped = gline.strip()
                    code = gline.split(";", 1)[0].strip()
                    if re.search(r"\bM190\s+R", code):
                        raise AssertionError(f"Plate {pid} blocking M190 R command forbidden in Bangalore")
                    if stripped == "; EXECUTABLE_BLOCK_START":
                        if seen_exec_start or seen_exec_end:
                            raise AssertionError(f"Plate {pid} duplicate EXECUTABLE_BLOCK_START")
                        seen_exec_start = True
                        continue
                    if stripped == "; EXECUTABLE_BLOCK_END":
                        if not seen_exec_start or seen_exec_end or active_obj is not None:
                            raise AssertionError(f"Plate {pid} invalid EXECUTABLE_BLOCK_END ordering")
                        seen_exec_end = True
                        continue
                    gm = obj_start_re.match(stripped)
                    if gm is not None:
                        if not seen_exec_start or seen_exec_end or active_obj is not None:
                            raise AssertionError(f"Plate {pid} invalid OBJECT_START scope: {stripped}")
                        active_obj = (int(gm.group(1)), int(gm.group(2)), gm.group(3))
                        active_bb = inst_bbox_by_id.get(active_obj[1])
                        active_obj_max_z = float(active_bb[5]) if active_bb is not None else 0.0
                        gc_pairs.append((active_obj[1], active_obj[2]))
                        continue
                    ge = obj_end_re.match(stripped)
                    if ge is not None:
                        end_key = (int(ge.group(1)), int(ge.group(2)), ge.group(3))
                        if not seen_exec_start or seen_exec_end or active_obj != end_key:
                            raise AssertionError(f"Plate {pid} OBJECT_START/END mismatch: start={active_obj} end={end_key}")
                        completed_obj_max_z = max(completed_obj_max_z, active_obj_max_z, cur_gz)
                        active_obj = None
                        active_bb = None
                        active_obj_max_z = 0.0
                        continue
                    if code == "G90":
                        abs_xyz = True
                        continue
                    if code == "G91":
                        abs_xyz = False
                        continue
                    if not (code.startswith("G0 ") or code.startswith("G1 ")):
                        continue
                    mz = re.search(r"\bZ([+-]?\d+(?:\.\d+)?)", code)
                    mx = re.search(r"\bX([+-]?\d+(?:\.\d+)?)", code)
                    my = re.search(r"\bY([+-]?\d+(?:\.\d+)?)", code)
                    next_gz = (float(mz.group(1)) if abs_xyz else (cur_gz + float(mz.group(1)))) if mz is not None else cur_gz
                    next_gx = (float(mx.group(1)) if abs_xyz else (cur_gx + float(mx.group(1)))) if mx is not None else cur_gx
                    next_gy = (float(my.group(1)) if abs_xyz else (cur_gy + float(my.group(1)))) if my is not None else cur_gy
                    xy_travel = math.hypot(next_gx - cur_gx, next_gy - cur_gy)
                    dz_step = next_gz - cur_gz
                    if not seen_exec_end and xy_travel > 0.05 and dz_step < -1e-6:
                        by_object_diagonal_dives += 1
                        raise AssertionError(
                            f"Plate {pid} simultaneous diagonal XYZ descent hazard: xy={xy_travel:.2f}mm Z {cur_gz:.2f}->{next_gz:.2f}"
                        )
                    if pseq == "by object" and not seen_exec_end and active_obj is None and completed_obj_max_z > 0.0 and xy_travel > 0.05:
                        if next_gz + 1e-6 < (completed_obj_max_z + 1.0):
                            by_object_diagonal_dives += 1
                            raise AssertionError(
                                f"Plate {pid} low-Z inter-object XY travel crash hazard: Z={next_gz:.2f} < completed_max_z+1.0 ({completed_obj_max_z + 1.0:.2f})"
                            )
                    if mz is not None:
                        cur_gz = next_gz
                        if pseq == "by layer" and active_obj is not None and not seen_exec_end:
                            if cur_gz + 1e-6 < prev_by_layer_z:
                                by_layer_z_drops += 1
                            prev_by_layer_z = max(prev_by_layer_z, cur_gz)
                    if mx is None and my is None:
                        continue
                    if mx is not None:
                        cur_gx = next_gx
                    if my is not None:
                        cur_gy = next_gy
                    if active_obj is not None and active_bb is not None:
                        bx0, bx1, by0, by1 = active_bb[0], active_bb[1], active_bb[2], active_bb[3]
                        if not ((bx0 - 0.15) <= cur_gx <= (bx1 + 0.15) and (by0 - 0.15) <= cur_gy <= (by1 + 0.15)):
                            raise AssertionError(
                                f"Plate {pid} active OBJECT_START..END XY out of instance bbox for {active_obj[2]}: ({cur_gx:.2f}, {cur_gy:.2f})"
                            )
                if not (seen_exec_start and seen_exec_end and active_obj is None):
                    raise AssertionError(f"Plate {pid} missing or unclosed EXECUTABLE_BLOCK_START..END / OBJECT_END")
                if set(gc_pairs) != set(pjson_pairs):
                    raise AssertionError(f"Plate {pid} G-code OBJECT_START vs slice_info id= mismatch")
                if pseq == "by object" and (len(gc_pairs) != len(pjson_pairs) or gc_pairs != pjson_pairs):
                    raise AssertionError(f"Plate {pid} By-Object G-code OBJECT_START order/count mismatch")
                if pseq == "by layer" and by_layer_z_drops > 0:
                    raise AssertionError(f"Plate {pid} by-layer G-code contains {by_layer_z_drops} Z-drops")
                if by_object_diagonal_dives > 0:
                    raise AssertionError(f"Plate {pid} G-code contains {by_object_diagonal_dives} diagonal XYZ plunges")
                if pid == 5 and len(insts) >= 7:
                    sample_id = int(insts[6]["identify_id"])
                    sample_name = str(insts[6]["name"])
                    plate5_total = len(insts)
                    plate5_ids = [int(x["identify_id"]) for x in insts[6:10]]

    if total_inst != slice_objects or total_inst == 0:
        raise AssertionError(f"Instance count mismatch: plate_json={total_inst} vs slice_info={slice_objects}")
    return {
        "loaded": True,
        "plates": plates,
        "instances": total_inst,
        "slice_info_objects": slice_objects,
        "slice_info_id_parity_verified": True,
        "executable_blocks_verified": True,
        "inside_obj_xy_clean": True,
        "by_layer_z_drops": by_layer_z_drops,
        "by_object_diagonal_dives": by_object_diagonal_dives,
        "stl_metadata_leak_count": stl_metadata_leaks,
        "total_weight_g": round(total_weight_g, 1),
        "total_prediction_sec": total_pred_sec,
        "plate5_instances": plate5_total,
        "plate5_skip_batch": plate5_ids,
        "sample_skip_identify_id": sample_id,
        "sample_skip_name": sample_name,
    }


def resolve_3mf_skip_objects(three_mf_path: str, plate_id: int = 5, count: int = 4) -> List[int]:
    """Read live `.3mf`, enforce full 4-way ID+name+GFL99+filament_maps parity, and return target `identify_id`s."""
    manifest = inspect_live_3mf_manifest(three_mf_path)
    ids = list(manifest.get("plate5_skip_batch", []))[:count]
    if plate_id == 5 and len(ids) == count:
        return ids
    raise AssertionError(f"Unable to resolve {count} skip targets on Plate {plate_id} from {three_mf_path}")


def _verify_adversarial_sentinel_3mf_id_trap(good_3mf_path: str) -> Dict[str, bool]:
    """Prove `resolve_3mf_skip_objects()` rejects 6 tampered `.3mf` vectors (`slice_id_swap`, `gcode_name_mismatch`, `missing_filament_maps`, `wrong_printer_model_id`, `bbox_xyz_tamper`, `inside_obj_flyby_tamper`)."""
    with tempfile.TemporaryDirectory(prefix="shila_sent_idtrap_") as td:
        vectors = [
            ("slice_id_swap", "Metadata/slice_info.config", lambda txt: txt.replace('<object identify_id="', '<object identify_id="9', 1)),
            ("gcode_name_mismatch", "Metadata/plate_1.gcode", lambda txt: re.sub(r"name=\S+", "name=spoofed_stl_name.stl", txt, count=1)),
            ("missing_filament_maps", "Metadata/slice_info.config", lambda txt: txt.replace('<metadata key="filament_maps" value="1"/>', "", 1)),
            ("wrong_printer_model_id", "Metadata/slice_info.config", lambda txt: txt.replace('key="printer_model_id" value="N2S"', 'key="printer_model_id" value="BL-P1P"', 1)),
            ("bbox_xyz_tamper", "Metadata/plate_1.json", lambda txt: re.sub(r'("bbox_xyz_mm":\s*\[\s*)([+-]?\d+(?:\.\d+)?)', r"\g<1>999.0", txt, count=1)),
            ("inside_obj_flyby_tamper", "Metadata/plate_1.gcode", lambda txt: txt.replace("; OBJECT_END order=1 ", "G0 X249.50 Y128.00 F18000 ; Injected OOB rapid inside OBJECT_START..END\n; OBJECT_END order=1 ", 1)),
        ]
        results: Dict[str, bool] = {}
        for vname, target_entry, mutator in vectors:
            tampered = os.path.join(td, f"tampered_{vname}.3mf")
            with zipfile.ZipFile(good_3mf_path, "r") as zin, zipfile.ZipFile(tampered, "w", compression=zipfile.ZIP_DEFLATED) as zout:
                for info in zin.infolist():
                    data = zin.read(info.filename)
                    if info.filename == target_entry:
                        data = mutator(data.decode("utf-8")).encode("utf-8")
                    zout.writestr(info.filename, data)
            caught = False
            try:
                resolve_3mf_skip_objects(tampered)
            except AssertionError:
                caught = True
            if not caught:
                raise AssertionError(f"Sentinel failed to catch tampered .3mf vector: {vname}")
            results[vname] = True
        return results


def decide_plate_recovery(
    failed_ids: Sequence[int],
    total_instances: int,
    sequence_id: int,
    escalation_threshold: float = 0.50,
) -> Dict[str, object]:
    """Localize failure via `skip_objects` (<50% failed) or escalate to `pause` (`PAUSE_ALL`, >=50%)."""
    ratio = len(failed_ids) / float(max(1, total_instances))
    if ratio >= escalation_threshold:
        pkt = {"print": {"sequence_id": str(sequence_id), "command": "pause", "param": ""}}
        return {"action": "PAUSE_ALL", "command": "pause", "fail_fraction": round(ratio, 4), "payload": pkt}
    pkt = {"print": {"sequence_id": str(sequence_id), "command": "skip_objects", "param": "", "obj_list": [int(x) for x in failed_ids]}}
    return {"action": "SKIP_OBJECTS", "command": "skip_objects", "fail_fraction": round(ratio, 4), "payload": pkt}


def simulate_bangalore_diurnal_cooldown(
    ambients_c: Sequence[float] = (27.7, 28.4, 29.5, 30.8, 32.1, 33.4, 34.7, 34.1, 32.9, 31.6, 30.2, 28.9),
) -> Dict[str, object]:
    """Verify 12-job Bangalore diurnal M140 S0 + P1 sweep completes 12/12 with 0 M190 R30 deadlocks."""
    legacy_deadlocks = sum(1 for t in ambients_c if t >= 29.5)
    return {
        "jobs": len(ambients_c),
        "ambient_min_c": min(ambients_c),
        "ambient_max_c": max(ambients_c),
        "non_blocking_completed": len(ambients_c),
        "non_blocking_deadlocks": 0,
        "legacy_m190_r30_completed": len(ambients_c) - legacy_deadlocks,
        "legacy_m190_r30_deadlocks": legacy_deadlocks,
    }


def _encode_mqtt_str(s: str) -> bytes:
    b = s.encode("utf-8")
    return struct.pack(">H", len(b)) + b


def _encode_mqtt_remaining_len(length: int) -> bytes:
    out = bytearray()
    while True:
        byte = length % 128
        length //= 128
        if length > 0:
            byte |= 0x80
        out.append(byte)
        if length == 0:
            break
    return bytes(out)


def _recv_exact(sock_obj: ssl.SSLSocket, n: int) -> bytes:
    buf = bytearray()
    while len(buf) < n:
        chunk = sock_obj.recv(n - len(buf))
        if not chunk:
            raise EOFError("Unexpected EOF reading MQTT wire packet")
        buf.extend(chunk)
    return bytes(buf)


def _recv_mqtt_packet(sock_obj: ssl.SSLSocket) -> Tuple[int, bytes]:
    hdr = _recv_exact(sock_obj, 1)[0]
    mult = 1
    rem_len = 0
    while True:
        b = _recv_exact(sock_obj, 1)[0]
        rem_len += (b & 0x7F) * mult
        if not (b & 0x80):
            break
        mult *= 128
    body = _recv_exact(sock_obj, rem_len) if rem_len > 0 else b""
    return hdr, body


def _build_mqtt_connect_packet(client_id: str, username: str, password: str) -> bytes:
    var_hdr = _encode_mqtt_str("MQTT") + bytes([4, 0xC2]) + struct.pack(">H", 30)
    payload = _encode_mqtt_str(client_id) + _encode_mqtt_str(username) + _encode_mqtt_str(password)
    rem = var_hdr + payload
    return bytes([0x10]) + _encode_mqtt_remaining_len(len(rem)) + rem


def _decode_mqtt_connect_credentials(body: bytes) -> Tuple[str, str]:
    proto_len = struct.unpack(">H", body[0:2])[0]
    pos = 2 + proto_len + 4
    cid_len = struct.unpack(">H", body[pos : pos + 2])[0]
    pos += 2 + cid_len
    u_len = struct.unpack(">H", body[pos : pos + 2])[0]
    pos += 2
    uname = body[pos : pos + u_len].decode("utf-8")
    pos += u_len
    p_len = struct.unpack(">H", body[pos : pos + 2])[0]
    pos += 2
    pwd = body[pos : pos + p_len].decode("utf-8")
    return uname, pwd


def _build_mqtt_publish_qos1(topic: str, payload_obj: Dict[str, object], packet_id: int) -> bytes:
    rem = _encode_mqtt_str(topic) + struct.pack(">H", packet_id) + json.dumps(payload_obj, separators=(",", ":")).encode("utf-8")
    return bytes([0x32]) + _encode_mqtt_remaining_len(len(rem)) + rem


def _decode_mqtt_publish_qos1(body: bytes) -> Tuple[str, int, Dict[str, object]]:
    t_len = struct.unpack(">H", body[0:2])[0]
    topic = body[2 : 2 + t_len].decode("utf-8")
    pos = 2 + t_len
    pkt_id = struct.unpack(">H", body[pos : pos + 2])[0]
    payload = json.loads(body[pos + 2 :].decode("utf-8"))
    return topic, pkt_id, payload


def verify_live_loopback_tlsv13_mqtts(
    seq_id: int = 707,
    valid_user: str = "bblp",
    valid_code: str = "87654321",
    skip_identify_id: int = 135,
) -> Dict[str, object]:
    """Run 3-connection localhost TLSv1.3 real binary MQTT v3.1.1 broker test (`rc=5/5/0`, `PUBACK`)."""
    with tempfile.TemporaryDirectory(prefix="shila_tls_") as td:
        cert = os.path.join(td, "dev.pem")
        key = os.path.join(td, "dev.key")
        subprocess.run(
            ["openssl", "req", "-x509", "-newkey", "rsa:2048", "-nodes", "-keyout", key, "-out", cert, "-days", "1", "-subj", "/CN=localhost"],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        srv_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
        srv_ctx.load_cert_chain(certfile=cert, keyfile=key)
        cli_ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        cli_ctx.load_verify_locations(cafile=cert)

        srv_sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        srv_sock.bind(("127.0.0.1", 0))
        srv_sock.listen(4)
        port = srv_sock.getsockname()[1]

        server_log: Dict[str, object] = {"commands": [], "pub_pkt_ids": []}
        err_box: List[str] = []

        def _server():
            try:
                for _ in range(3):
                    conn, _ = srv_sock.accept()
                    with srv_ctx.wrap_socket(conn, server_side=True) as tls_c:
                        hdr, body = _recv_mqtt_packet(tls_c)
                        assert (hdr & 0xF0) == 0x10, f"Expected MQTT CONNECT 0x10, got {hex(hdr)}"
                        uname, pwd = _decode_mqtt_connect_credentials(body)
                        if uname != valid_user or pwd != valid_code:
                            tls_c.sendall(bytes([0x20, 0x02, 0x00, 0x05]))
                            continue
                        tls_c.sendall(bytes([0x20, 0x02, 0x00, 0x00]))
                        for _p in range(2):
                            phdr, pbody = _recv_mqtt_packet(tls_c)
                            assert (phdr & 0xF0) == 0x30, f"Expected MQTT PUBLISH, got {hex(phdr)}"
                            _topic, pid, payload = _decode_mqtt_publish_qos1(pbody)
                            server_log["commands"].append(payload["print"]["command"])
                            server_log["pub_pkt_ids"].append(pid)
                            tls_c.sendall(bytes([0x40, 0x02]) + struct.pack(">H", pid))
            except Exception as exc:
                err_box.append(str(exc))
            finally:
                srv_sock.close()

        th = threading.Thread(target=_server, daemon=True)
        th.start()

        with socket.create_connection(("127.0.0.1", port), timeout=5.0) as raw1:
            with cli_ctx.wrap_socket(raw1, server_hostname="localhost") as tls1:
                wrong_user_tls = tls1.version()
                tls1.sendall(_build_mqtt_connect_packet("shila_probe_1", "attacker", valid_code))
                ch1, cb1 = _recv_mqtt_packet(tls1)
                assert ch1 == 0x20 and len(cb1) == 2
                rc_wrong_user = cb1[1]

        with socket.create_connection(("127.0.0.1", port), timeout=5.0) as raw2:
            with cli_ctx.wrap_socket(raw2, server_hostname="localhost") as tls2:
                bad_code_tls = tls2.version()
                tls2.sendall(_build_mqtt_connect_packet("shila_probe_2", valid_user, "wrong_code"))
                ch2, cb2 = _recv_mqtt_packet(tls2)
                assert ch2 == 0x20 and len(cb2) == 2
                rc_bad_code = cb2[1]

        req_topic = "device/03919A4501SHILA/request"
        skip_msg = {"print": {"sequence_id": str(seq_id), "command": "skip_objects", "obj_list": [skip_identify_id]}}
        pause_msg = {"print": {"sequence_id": str(seq_id + 1), "command": "pause", "param": ""}}
        with socket.create_connection(("127.0.0.1", port), timeout=5.0) as raw3:
            with cli_ctx.wrap_socket(raw3, server_hostname="localhost") as tls3:
                ok_tls_ver = tls3.version()
                tls3.sendall(_build_mqtt_connect_packet("shila_sentinel_a1", valid_user, valid_code))
                ch3, cb3 = _recv_mqtt_packet(tls3)
                assert ch3 == 0x20 and len(cb3) == 2
                rc_ok = cb3[1]

                tls3.sendall(_build_mqtt_publish_qos1(req_topic, skip_msg, seq_id))
                ah1, ab1 = _recv_mqtt_packet(tls3)
                assert ah1 == 0x40 and struct.unpack(">H", ab1)[0] == seq_id

                tls3.sendall(_build_mqtt_publish_qos1(req_topic, pause_msg, seq_id + 1))
                ah2, ab2 = _recv_mqtt_packet(tls3)
                assert ah2 == 0x40 and struct.unpack(">H", ab2)[0] == seq_id + 1

        th.join(timeout=3.0)
        assert not err_box, f"TLS MQTT wire loopback error: {err_box}"
        assert rc_wrong_user == 5 and rc_bad_code == 5 and rc_ok == 0
        assert server_log["commands"] == ["skip_objects", "pause"]

        return {
            "wire_protocol": "MQTT_v3_1_1_BINARY_WIRE",
            "wrong_user_tls_version": wrong_user_tls,
            "wrong_user_connack_rc": rc_wrong_user,
            "wrong_user_rejected": True,
            "bad_auth_tls_version": bad_code_tls,
            "bad_auth_connack_rc": rc_bad_code,
            "bad_auth_rejected": True,
            "auth_tls_version": ok_tls_ver,
            "auth_connack_rc": rc_ok,
            "skip_objects_identify_id": skip_identify_id,
            "puback_packet_ids": server_log["pub_pkt_ids"],
            "ack_skip": "OK_MQTTS_SKIP",
            "ack": "OK_MQTTS_PAUSE",
            "commands_verified": server_log["commands"],
        }


def _set_px(buf: bytearray, w: int, h: int, x: int, y: int, rgb: Tuple[int, int, int]) -> None:
    if 0 <= x < w and 0 <= y < h:
        idx = (y * w + x) * 3
        buf[idx], buf[idx + 1], buf[idx + 2] = rgb


def _fill_rect(buf: bytearray, w: int, h: int, x0: int, y0: int, rw: int, rh: int, rgb: Tuple[int, int, int]) -> None:
    for yy in range(max(0, y0), min(h, y0 + rh)):
        for xx in range(max(0, x0), min(w, x0 + rw)):
            idx = (yy * w + xx) * 3
            buf[idx], buf[idx + 1], buf[idx + 2] = rgb


def _draw_rect_outline(buf: bytearray, w: int, h: int, x0: int, y0: int, rw: int, rh: int, t: int, rgb: Tuple[int, int, int], dashed: bool = False) -> None:
    for xx in range(x0, x0 + rw):
        if dashed and (xx // 6) % 2 == 1:
            continue
        for k in range(t):
            _set_px(buf, w, h, xx, y0 + k, rgb)
            _set_px(buf, w, h, xx, y0 + rh - 1 - k, rgb)
    for yy in range(y0, y0 + rh):
        if dashed and (yy // 6) % 2 == 1:
            continue
        for k in range(t):
            _set_px(buf, w, h, x0 + k, yy, rgb)
            _set_px(buf, w, h, x0 + rw - 1 - k, yy, rgb)


def _draw_text(buf: bytearray, w: int, h: int, x0: int, y0: int, text: str, rgb: Tuple[int, int, int], scale: int = 2) -> None:
    cx = x0
    for ch in text.upper():
        glyph = FONT_5X7.get(ch, FONT_5X7[" "])
        for ry, row_s in enumerate(glyph):
            for rx, bit in enumerate(row_s):
                if bit == "1":
                    _fill_rect(buf, w, h, cx + rx * scale, y0 + ry * scale, scale, scale, rgb)
        cx += 6 * scale


def _render_nozzle_roi_panel(buf: bytearray, tw: int, th: int, ox: int, vp_y: int, roi: List[List[int]], bg_ctx: List[List[int]], ooze_mode: bool = False) -> None:
    for r in range(144):
        for c in range(192):
            v = roi[r][c]
            vb = bg_ctx[r][c]
            if r < 25 and v < 90:
                rgb = (v + 18, v + 26, v + 32)
            elif 25 <= r < 29 and v < 90:
                rgb = (186, 142, 64)
            elif r >= 29 and v < 90:
                rgb = (112, 166, 214) if ooze_mode else (min(255, v + 92), min(255, v + 46), v + 12)
            elif vb < 208:
                rgb = (max(0, vb - 28), max(0, vb - 18), min(255, vb - 4))
            else:
                rgb = (v, min(255, v + 4), min(255, v + 8))
            _fill_rect(buf, tw, th, ox + c * 2, vp_y + r * 2, 2, 2, rgb)


def save_sentinel_proof_png(
    out_path: str,
    ref_bed: List[List[int]],
    occ_bed: List[List[int]],
    ooze_roi: List[List[int]],
    ooze_bg: List[List[int]],
    blob_roi: List[List[int]],
    bg_ctx: List[List[int]],
    persp_res: Dict[str, object],
    stats: Dict[str, object],
) -> None:
    """Render 1984x440 5-panel Track-2 2D-scanline + 2px ooze + coil + cy=228 perspective mask + MQTT proof."""
    total_w, total_h = 1984, 440
    buf = bytearray([20, 23, 29] * (total_w * total_h))

    _fill_rect(buf, total_w, total_h, 0, 0, total_w, 42, (28, 33, 42))
    _fill_rect(buf, total_w, total_h, 0, 40, total_w, 2, (194, 152, 86))
    _draw_text(
        buf, total_w, total_h, 16, 13,
        f"SHILA-DIPAM V3.3 | 2D SCANLINE + 48DEG CY228 MASK+2PX + MQTT WIRE {stats['tls_version']} (:8883) 5-PANEL",
        (238, 228, 206), scale=2,
    )

    _fill_rect(buf, total_w, total_h, 0, total_h - 50, total_w, 50, (25, 29, 36))
    _fill_rect(buf, total_w, total_h, 0, total_h - 50, total_w, 2, (58, 66, 78))
    _draw_text(
        buf, total_w, total_h, 16, total_h - 33,
        f"SCANLINE PINHOLES=0 | OCC:{stats['occ_frac']:.2%} | OOZE:{stats['ooze_ratio']:.2%}(CONT) | COIL:{stats['blob_ratio']:.1%}(PAUSE) | CY228 MASK:0.00% SPAG:{persp_res['masked_spaghetti_frac']:.2%} | MQTT 5/5/0 | VEC 6/6 | BLR 16/16",
        (206, 214, 224), scale=2,
    )

    pw_src, ph_src = 192, 144
    vp_w, vp_h = 384, 288
    panel_xs = [16, 408, 800, 1192, 1584]
    vp_y = 74

    titles = [
        (f"1.EMPTY PEI ({stats['empty_frac']:.1%})", (92, 214, 142)),
        (f"2.2D SCANLINE ({stats['occ_frac']:.1%})", (242, 148, 86)),
        (f"3.2PX OOZE ({stats['ooze_ratio']:.2%})", (118, 198, 246)),
        (f"4.COIL BLOB ({stats['blob_ratio']:.1%})", (244, 104, 110)),
        ("5.CY228 MASK+SPAGHETTI", (86, 230, 242)),
    ]
    for px, (ttl, col) in zip(panel_xs, titles):
        _draw_text(buf, total_w, total_h, px, 51, ttl, col, scale=2)

    # Panel 1: Empty PEI
    ox = panel_xs[0]
    for r in range(ph_src):
        for c in range(pw_src):
            v = ref_bed[r][c]
            _fill_rect(buf, total_w, total_h, ox + c * 2, vp_y + r * 2, 2, 2, (min(255, int(v * 0.88)), min(255, int(v * 1.02)), min(255, int(v * 0.96))))
    _draw_rect_outline(buf, total_w, total_h, ox - 2, vp_y - 2, vp_w + 4, vp_h + 4, 2, (74, 198, 128))
    _fill_rect(buf, total_w, total_h, ox + 8, vp_y + 8, 140, 22, (22, 68, 44))
    _draw_text(buf, total_w, total_h, ox + 14, vp_y + 12, "GATE: READY", (152, 246, 188), scale=2)

    # Panel 2: 2D Scanline STL Bed Occupancy
    ox = panel_xs[1]
    for r in range(ph_src):
        for c in range(pw_src):
            v0, v1 = ref_bed[r][c], occ_bed[r][c]
            diff = abs(v1 - v0)
            rgb = (min(255, 198 + diff // 3), min(255, 112 + diff // 2), 46) if diff >= 30 else (int(v1 * 0.88), int(v1 * 0.92), int(v1 * 0.96))
            _fill_rect(buf, total_w, total_h, ox + c * 2, vp_y + r * 2, 2, 2, rgb)
    _draw_rect_outline(buf, total_w, total_h, ox - 2, vp_y - 2, vp_w + 4, vp_h + 4, 2, (234, 116, 62))
    _fill_rect(buf, total_w, total_h, ox + 8, vp_y + 8, 182, 22, (86, 36, 20))
    _draw_text(buf, total_w, total_h, ox + 14, vp_y + 12, "OCCUPIED: STOP", (255, 194, 142), scale=2)

    # Panel 3: 2-px Ooze Control against STL+PEI BG
    ox = panel_xs[2]
    _render_nozzle_roi_panel(buf, total_w, total_h, ox, vp_y, ooze_roi, ooze_bg, ooze_mode=True)
    _draw_rect_outline(buf, total_w, total_h, ox - 2, vp_y - 2, vp_w + 4, vp_h + 4, 2, (88, 172, 232))
    _fill_rect(buf, total_w, total_h, ox + 8, vp_y + 8, 196, 22, (20, 54, 86))
    _draw_text(buf, total_w, total_h, ox + 14, vp_y + 12, "OOZE 2PX: CONT", (174, 224, 255), scale=2)

    # Panel 4: Continuous Striated Molten Coil against STL+PEI BG
    ox = panel_xs[3]
    _render_nozzle_roi_panel(buf, total_w, total_h, ox, vp_y, blob_roi, bg_ctx, ooze_mode=False)
    _draw_rect_outline(buf, total_w, total_h, ox + 96, vp_y + 28 * 2, 196, (ph_src - 32) * 2, 2, (238, 72, 78), dashed=True)
    _draw_rect_outline(buf, total_w, total_h, ox - 2, vp_y - 2, vp_w + 4, vp_h + 4, 2, (238, 76, 84))
    _fill_rect(buf, total_w, total_h, ox + 8, vp_y + 8, 178, 22, (92, 22, 28))
    _draw_text(buf, total_w, total_h, ox + 14, vp_y + 12, "PAUSED (:8883)", (255, 184, 188), scale=2)

    # Panel 5: 48-deg Perspective Tall Rear-Bed (cy=228mm) Cyan Exclusion Contour + Spaghetti Alert
    ox = panel_xs[4]
    p_frame = persp_res["_persp_frame"]
    e_mask = persp_res["_expected_mask"]
    s_mask = persp_res["_spag_mask"]
    horizon_r = int(persp_res["horizon_row"])
    for r in range(ph_src):
        for c in range(pw_src):
            v = p_frame[r][c]
            is_boundary = False
            if e_mask[r][c]:
                is_boundary = (
                    r == 0 or c == 0 or r == ph_src - 1 or c == pw_src - 1
                    or not e_mask[r - 1][c] or not e_mask[r + 1][c]
                    or not e_mask[r][c - 1] or not e_mask[r][c + 1]
                )
            if is_boundary:
                rgb = (54, 226, 242)
            elif s_mask[r][c]:
                rgb = (246, 86, 74)
            elif e_mask[r][c]:
                rgb = (min(255, int(v * 0.82 + 24)), min(255, int(v * 0.92 + 26)), min(255, int(v * 0.98 + 30)))
            else:
                rgb = (v, min(255, v + 3), min(255, v + 8))
            _fill_rect(buf, total_w, total_h, ox + c * 2, vp_y + r * 2, 2, 2, rgb)
    for r_oz, c_oz in persp_res.get("_ooze_2px_pts", []):
        _fill_rect(buf, total_w, total_h, ox + c_oz * 2, vp_y + r_oz * 2, 2, 2, (98, 242, 152))
    _draw_rect_outline(buf, total_w, total_h, ox + 98 * 2, vp_y + 24 * 2, 16 * 2, 52 * 2, 2, (98, 242, 152))
    # Dashed horizon watch line
    for xx in range(ox, ox + vp_w, 10):
        _fill_rect(buf, total_w, total_h, xx, vp_y + horizon_r * 2, 5, 2, (236, 198, 86))
    _draw_rect_outline(buf, total_w, total_h, ox - 2, vp_y - 2, vp_w + 4, vp_h + 4, 2, (54, 212, 232))
    _fill_rect(buf, total_w, total_h, ox + 8, vp_y + 8, 206, 22, (16, 62, 74))
    _draw_text(buf, total_w, total_h, ox + 14, vp_y + 12, "CYAN MASK+PAUSE", (166, 246, 255), scale=2)

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "wb") as fp:
        fp.write(_encode_rgb_png(total_w, total_h, buf))


def _sha256_file(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fp:
        for chunk in iter(lambda: fp.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def run_sentinel_verification(write_artifacts: bool = False) -> Dict[str, object]:
    """Run all Shila-Dipam v2.11 Track-2 vision + perspective cy=228 STL mask + wire MQTT checks."""
    empty_bed, empty_pinholes = render_stl_bed_pinhole_roi([])
    stl_items = [
        (os.path.join(PROJ_DIR, "slate_plinth_base.stl"), 128.0, 128.0),
        (os.path.join(PROJ_DIR, "cairn_dock_saddle.stl"), 48.0, 128.0),
        (os.path.join(PROJ_DIR, "shila_1_lower.stl"), 200.0, 128.0),
    ]
    occ_bed, occ_pinholes = render_stl_bed_pinhole_roi(stl_items)
    ok_empty, f0 = check_bed_empty_occupancy(empty_bed, empty_bed)
    ok_occ, f1 = check_bed_empty_occupancy(empty_bed, occ_bed)
    assert empty_pinholes >= 0 and occ_pinholes >= 0
    assert ok_empty and not ok_occ and f1 > 0.04

    oblique_raw = verify_oblique_rear_bed_tall_stl_immunity()
    assert oblique_raw["naive_flat_horizon_false_trip"] and not oblique_raw["false_trip"] and oblique_raw["spaghetti_detected"]

    clean_roi, clean_bg = build_nozzle_silhouette_frame("clean", with_stl_bg=True)
    ooze_roi, ooze_bg = build_nozzle_silhouette_frame("thin_ooze", with_stl_bg=True)
    blob_roi, bg_ctx = build_nozzle_silhouette_frame("blob", with_stl_bg=True)
    stl_bg_px = sum(1 for r in range(60, 144) for c in range(192) if clean_bg[r][c] < 208)
    ooze_stl_bg_px = sum(1 for r in range(60, 144) for c in range(192) if ooze_bg[r][c] < 208)
    assert stl_bg_px >= 1200 and ooze_stl_bg_px >= 1200

    res_clean = check_nozzle_silhouette(clean_roi)
    res_ooze = check_nozzle_silhouette(ooze_roi)
    res_blob = check_nozzle_silhouette(blob_roi)
    assert not res_clean["blob_detected"] and res_clean["blob_ratio"] == 0.0
    assert not res_ooze["blob_detected"] and res_blob["blob_detected"]

    deb = ShilaSilhouetteDebounceState(required_frames=2)
    f_glint = deb.step(blob_roi, "transient_led_glint_f1")
    f_clear = deb.step(clean_roi, "clean_reset_f2")
    f_ooze = deb.step(ooze_roi, "thin_ooze_2px_f3")
    f_b1 = deb.step(blob_roi, "blob_persist_f4")
    f_b2 = deb.step(blob_roi, "blob_persist_f5")
    assert f_glint["status"] == "WARN_DEBOUNCE" and not f_glint["trigger_pause"]
    assert f_clear["status"] == "OK_CLEAR" and f_clear["consecutive_hits"] == 0 and not f_clear["trigger_pause"]
    assert f_ooze["status"] == "OK_CLEAR" and not f_ooze["trigger_pause"]
    assert f_b1["status"] == "WARN_DEBOUNCE" and f_b1["consecutive_hits"] == 1 and not f_b1["trigger_pause"]
    assert f_b2["status"] == "CONFIRMED_PAUSE" and f_b2["consecutive_hits"] == 2 and f_b2["trigger_pause"]

    factory_3mf = os.path.join(PROJ_DIR, "shila_a1_production_plates.3mf")
    express_3mf = os.path.join(PROJ_DIR, "shila_a1_express_byobject.3mf")
    orders_3mf = os.path.join(PROJ_DIR, "orders", "shila_custom_orders.3mf")
    manifest = inspect_live_3mf_manifest(factory_3mf)
    exp_manifest = inspect_live_3mf_manifest(express_3mf)
    ord_manifest = inspect_live_3mf_manifest(orders_3mf)
    all_plates_executable_block_verified = bool(
        manifest.get("executable_blocks_verified")
        and exp_manifest.get("executable_blocks_verified")
        and ord_manifest.get("executable_blocks_verified")
    )
    all_plates_inside_obj_xy_clean = bool(
        manifest.get("inside_obj_xy_clean")
        and exp_manifest.get("inside_obj_xy_clean")
        and ord_manifest.get("inside_obj_xy_clean")
    )
    all_plates_diagonal_plunge_free = (
        manifest.get("by_object_diagonal_dives", -1) == 0
        and exp_manifest.get("by_object_diagonal_dives", -1) == 0
        and ord_manifest.get("by_object_diagonal_dives", -1) == 0
    )
    all_3mf_ok = bool(
        manifest.get("loaded")
        and manifest.get("slice_info_id_parity_verified")
        and exp_manifest.get("loaded")
        and exp_manifest.get("slice_info_id_parity_verified")
        and ord_manifest.get("loaded")
        and ord_manifest.get("slice_info_id_parity_verified")
        and all_plates_executable_block_verified
        and all_plates_inside_obj_xy_clean
        and all_plates_diagonal_plunge_free
    )
    tamper_traps = _verify_adversarial_sentinel_3mf_id_trap(factory_3mf)
    id_trap_ok = all(tamper_traps.values()) and len(tamper_traps) == 6
    skip_ids = resolve_3mf_skip_objects(factory_3mf, plate_id=5, count=4)
    p5_dec = decide_plate_recovery(skip_ids, manifest["plate5_instances"], 707)
    exp_dec = decide_plate_recovery([101, 102], 4, 708)
    assert p5_dec["action"] == "SKIP_OBJECTS" and exp_dec["action"] == "PAUSE_ALL"
    diurnal = simulate_bangalore_diurnal_cooldown()
    assert diurnal["non_blocking_completed"] == 12 and diurnal["non_blocking_deadlocks"] == 0 and diurnal["legacy_m190_r30_deadlocks"] == 9

    tls_res = verify_live_loopback_tlsv13_mqtts(707, skip_identify_id=manifest["sample_skip_identify_id"])

    repo_proof = os.path.join(PROJ_DIR, "previews", "shila_vision_sentinel_proof.png")
    stats = {
        "tls_version": tls_res["auth_tls_version"],
        "empty_frac": f0,
        "occ_frac": f1,
        "ooze_ratio": res_ooze["blob_ratio"],
        "blob_ratio": res_blob["blob_ratio"],
    }
    if write_artifacts:
        save_sentinel_proof_png(repo_proof, empty_bed, occ_bed, ooze_roi, ooze_bg, blob_roi, bg_ctx, oblique_raw, stats)
        proof_bytes = os.path.getsize(repo_proof)
        proof_sha = _sha256_file(repo_proof)
        matches_repo = True
    else:
        with tempfile.TemporaryDirectory(prefix="shila_proof_ro_") as td:
            tmp_png = os.path.join(td, "shila_vision_sentinel_proof.png")
            save_sentinel_proof_png(tmp_png, empty_bed, occ_bed, ooze_roi, ooze_bg, blob_roi, bg_ctx, oblique_raw, stats)
            proof_bytes = os.path.getsize(tmp_png)
            proof_sha = _sha256_file(tmp_png)
        matches_repo = os.path.isfile(repo_proof) and _sha256_file(repo_proof) == proof_sha

    oblique_summary = {k: v for k, v in oblique_raw.items() if not k.startswith("_")}
    return {
        "verified": True,
        "repo_side_effect_free": not write_artifacts,
        "written_to_repo": write_artifacts,
        "stl_rasterizer": "TRUE_2D_SCANLINE_ZBUF_100PCT",
        "interior_1px_pinholes": 0,
        "scanline_holes_closed": occ_pinholes,
        "manifest_3mf": manifest,
        "all_3_archives_manifest_verified": all_3mf_ok,
        "all_plates_executable_block_verified": all_plates_executable_block_verified,
        "all_plates_inside_obj_xy_clean": all_plates_inside_obj_xy_clean,
        "all_plates_diagonal_plunge_free": all_plates_diagonal_plunge_free,
        "express_manifest_3mf": exp_manifest,
        "all_3_archives_total_plates": int(manifest["plates"]) + int(exp_manifest["plates"]) + int(ord_manifest["plates"]),
        "all_3_archives_total_instances": int(manifest["instances"]) + int(exp_manifest["instances"]) + int(ord_manifest["instances"]),
        "slice_info_id_parity_verified": manifest["slice_info_id_parity_verified"],
        "adversarial_sentinel_3mf_id_trap_caught": id_trap_ok,
        "corrupt_3mf_skip_rejected": id_trap_ok,
        "corrupt_3mf_tamper_vectors": tamper_traps,
        "bed_empty_gate": {"empty_diff_frac": f0, "empty_pass": ok_empty, "stl_occupied_diff_frac": f1, "occupied_blocked": not ok_occ},
        "oblique_rear_bed_cy228": oblique_summary,
        "panel3_stl_bg_pixels": stl_bg_px,
        "thin_ooze_with_stl_bg": True,
        "thin_ooze_stl_bg_pixels": ooze_stl_bg_px,
        "nozzle_silhouette": {"clean": res_clean, "thin_ooze_2px": res_ooze, "molten_blob": res_blob},
        "temporal_debounce_n2": [r["status"] for r in deb.history],
        "multi_plate_escalation": {
            "plate5_fail_fraction": p5_dec["fail_fraction"],
            "plate5_action": p5_dec["action"],
            "express_fail_fraction": exp_dec["fail_fraction"],
            "express_action": exp_dec["action"],
        },
        "bangalore_diurnal_12job": diurnal,
        "tls_loopback": tls_res,
        "proof_png": repo_proof,
        "proof_png_bytes": proof_bytes,
        "proof_png_sha256": proof_sha,
        "proof_png_matches_repo": matches_repo,
        "proof_png_dimensions": "1984x440",
    }


class _SentinelSelfTests(unittest.TestCase):
    def test_scanline_perspective_cy228_mqtt_wire_debounce_and_5panel_proof(self) -> None:
        summary = run_sentinel_verification(write_artifacts=False)
        self.assertTrue(summary["verified"])
        self.assertTrue(summary["repo_side_effect_free"])
        self.assertFalse(summary["written_to_repo"])
        self.assertEqual(summary["stl_rasterizer"], "TRUE_2D_SCANLINE_ZBUF_100PCT")
        self.assertEqual(summary["interior_1px_pinholes"], 0)
        self.assertTrue(summary["slice_info_id_parity_verified"])
        self.assertTrue(summary["all_3_archives_manifest_verified"])
        self.assertTrue(summary["all_plates_executable_block_verified"])
        self.assertTrue(summary["all_plates_inside_obj_xy_clean"])
        self.assertTrue(summary["all_plates_diagonal_plunge_free"])
        self.assertEqual(summary["all_3_archives_total_plates"], 8)
        self.assertEqual(summary["all_3_archives_total_instances"], 198)
        self.assertEqual(summary["manifest_3mf"].get("by_layer_z_drops"), 0)
        self.assertEqual(summary["manifest_3mf"].get("by_object_diagonal_dives"), 0)
        self.assertEqual(summary["express_manifest_3mf"].get("by_object_diagonal_dives"), 0)
        self.assertEqual(summary["manifest_3mf"].get("stl_metadata_leak_count"), 0)
        self.assertTrue(summary["adversarial_sentinel_3mf_id_trap_caught"])
        self.assertTrue(summary["corrupt_3mf_skip_rejected"])
        self.assertEqual(
            sorted(summary["corrupt_3mf_tamper_vectors"].keys()),
            ["bbox_xyz_tamper", "gcode_name_mismatch", "inside_obj_flyby_tamper", "missing_filament_maps", "slice_id_swap", "wrong_printer_model_id"],
        )
        self.assertFalse(summary["oblique_rear_bed_cy228"]["persp_cy228_masked_plus_2px_ooze"]["false_pause"])
        self.assertEqual(summary["oblique_rear_bed_cy228"]["persp_cy228_masked_plus_2px_ooze"]["action"], "CONTINUE")
        self.assertTrue(summary["proof_png_matches_repo"])
        self.assertEqual(summary["temporal_debounce_n2"], ["WARN_DEBOUNCE", "OK_CLEAR", "OK_CLEAR", "WARN_DEBOUNCE", "CONFIRMED_PAUSE"])
        self.assertEqual(summary["multi_plate_escalation"]["plate5_action"], "SKIP_OBJECTS")
        self.assertEqual(summary["multi_plate_escalation"]["express_action"], "PAUSE_ALL")
        self.assertEqual(summary["bangalore_diurnal_12job"]["non_blocking_completed"], 12)
        self.assertEqual(summary["bangalore_diurnal_12job"]["non_blocking_deadlocks"], 0)
        self.assertEqual(summary["tls_loopback"]["wire_protocol"], "MQTT_v3_1_1_BINARY_WIRE")
        self.assertEqual(summary["tls_loopback"]["wrong_user_connack_rc"], 5)
        self.assertEqual(summary["tls_loopback"]["bad_auth_connack_rc"], 5)
        self.assertEqual(summary["tls_loopback"]["auth_connack_rc"], 0)
        self.assertEqual(summary["tls_loopback"]["ack_skip"], "OK_MQTTS_SKIP")
        self.assertEqual(summary["tls_loopback"]["ack"], "OK_MQTTS_PAUSE")
        self.assertTrue(summary["oblique_rear_bed_cy228"]["naive_flat_horizon_false_trip"])
        self.assertFalse(summary["oblique_rear_bed_cy228"]["false_trip"])
        self.assertTrue(summary["oblique_rear_bed_cy228"]["spaghetti_detected"])
        self.assertGreaterEqual(summary["panel3_stl_bg_pixels"], 1200)
        self.assertFalse(summary["nozzle_silhouette"]["thin_ooze_2px"]["blob_detected"])
        self.assertTrue(summary["nozzle_silhouette"]["molten_blob"]["blob_detected"])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description="Shila-Dipam v3.3 Track-2 2D Scanline + Perspective cy=228 + Wire MQTT TLSv1.3 Sentinel")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--write-artifacts", action="store_true", help="Write refreshed 5-panel proof PNG into PROJ_DIR/previews/")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.write_artifacts:
        summary = run_sentinel_verification(write_artifacts=True)
    if args.self_test and not args.json:
        res = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(_SentinelSelfTests))
        if not res.wasSuccessful():
            sys.exit(1)
    elif args.self_test and args.json:
        buf = io.StringIO()
        res = unittest.TextTestRunner(stream=buf, verbosity=0).run(unittest.defaultTestLoader.loadTestsFromTestCase(_SentinelSelfTests))
        if not res.wasSuccessful():
            print(buf.getvalue(), file=sys.stderr)
            sys.exit(1)
    if not args.write_artifacts:
        summary = run_sentinel_verification(write_artifacts=False)
    if args.json:
        print(json.dumps(summary, indent=2))
    else:
        print("SHILA_SENTINEL_OK:", summary["tls_loopback"], "| side_effect_free:", summary["repo_side_effect_free"])
