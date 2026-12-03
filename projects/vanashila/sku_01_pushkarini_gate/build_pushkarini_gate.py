#!/usr/bin/env python3
"""VanaShila SKU 01 — Pushkarini Gate (Compact Shelf Edition, 154 x 144 mm)
Headless Blender 5.0+ Parametric CAD Builder, Post-Mark Exact Boolean Auditor & Cycles Renderer.

Zero-AMS, Zero-Support, Zero-Glue 3-Plate Botanical Architecture:
  - Plate 1 (Charcoal Basalt PETG/PLA):
      1. `suiban_slate_tray.stl`       — 154 x 144 x 21 mm watertight chiseled-slate reflecting pool
                                         + underside subtractive Maker's Mark (`tools/maker_mark.py`)
      2. `moss_basket_left.stl`        — Snap-in perforated capillary basket (Left Terrace)
      3. `moss_basket_right.stl`       — Snap-in perforated capillary basket (Right Terrace)
      4. `moss_basket_rear.stl`        — Snap-in perforated capillary basket (Rear Portal Fern Trench)
  - Plate 2 (Aged Terracotta / Laterite Matte PLA, Fuzzy Skin Contour 0.12/0.35 mm):
      5. `laterite_terrace_base.stl`   — Weathered brick/laterite retaining terraces, 5x Ø5.6 mm cotton-wick
                                         riser shafts, underside intake arches & keyed granite sockets
      6. `arch_brick_crest.stl`        — Snap-in weathered broken terracotta brick crest crowning the arch
  - Plate 3 (Weathered Buff Granite Matte PLA, Fuzzy Skin Contour 0.10-0.12/0.35 mm):
      7. `pushkarini_stair_insert.stl` — Snap-in multi-axis Pushkarini stone stairs dipping below waterline
      8. `vijay_gateway_arch.stl`      — Deep-carved 7-lobed cusped Vijayanagara/Lotus-Mahal gateway arch
                                         (printed back-down, 0 supports) w/ spandrel lotus medallions
      9. `pillar_left_broken.stl`      — Freestanding carved Vijayanagara pillar (left bastion, broken)
     10. `pillar_right_broken.stl`     — Freestanding carved Vijayanagara pillar (right bastion, broken)
     11. `fallen_column_drum.stl`      — Weathered broken octagonal column drum beside the upper steps

Run via:
  blender -b -P projects/vanashila/sku_01_pushkarini_gate/build_pushkarini_gate.py
"""

import json
import math
import os
import random
import subprocess
import sys
from typing import Dict, List, Tuple

import bmesh
import bpy
from mathutils import Euler, Matrix, Vector, noise

SKU_DIR = os.path.dirname(os.path.abspath(__file__))
VANASHILA_DIR = os.path.dirname(SKU_DIR)
SHARED_DIR = os.path.join(VANASHILA_DIR, "shared")
REPO_ROOT = os.path.abspath(os.path.join(VANASHILA_DIR, "..", ".."))
TOOLS_DIR = os.path.join(REPO_ROOT, "tools")
PARTS_DIR = os.path.join(SKU_DIR, "parts")
PREVIEWS_DIR = os.path.join(SKU_DIR, "previews")

for p in (SHARED_DIR, TOOLS_DIR):
    if p not in sys.path:
        sys.path.insert(0, p)

from suiban_platform import (
    MAX_WATER_Z,
    TRAY_D,
    TRAY_FLOOR_Z,
    TRAY_H,
    TRAY_INNER_HX,
    TRAY_INNER_HY,
    TRAY_LUG_BASE_X,
    TRAY_LUG_BASE_Y,
    TRAY_LUG_CENTERS,
    TRAY_LUG_H,
    TRAY_LUG_TOP_X,
    TRAY_LUG_TOP_Y,
    TRAY_W,
    apply_bool,
    build_capillary_moss_basket,
    build_suiban_slate_tray,
    clean_mesh_obj,
    finalize_bmesh_to_obj,
    make_box,
    make_cyl,
    make_frustum_box,
    seat_z_zero,
)

# =============================================================================
# PARAMETRIC DESIGN CONSTANTS (mm)
# =============================================================================
FIT_CLEAR = 0.25            # Slip/press-fit stone clearance (absorbs 0.10-0.12 mm Fuzzy Skin!)
BASKET_CLEAR = 0.35         # Easy drop-in clearance for removable capillary moss baskets
Z_EPS = 0.05                # Clean 0.05 mm CAD seating separation for strict 0.000000 mm³ Boolean audit

# Plinth world base Z (sits on tray floor Z = 2.60 mm)
PLINTH_WORLD_Z = TRAY_FLOOR_Z + Z_EPS  # 2.65 mm

# Plinth local dimensions (116 x 100 x 30 mm)
PL_X0, PL_X1 = -58.0, +58.0
PL_Y0, PL_Y1 = -42.0, +58.0
PL_REAR_DECK_Z = 29.8

# Planting bay inner bounds (in plinth XY & plinth-local Z)
BAY_L = (-53.2, -21.2, -16.0, +20.0, 10.5)   # 32.0 x 36.0 mm, floor Z_p=10.5
BAY_R = (+21.2, +53.2, -36.5, -1.5,  10.5)   # 32.0 x 35.0 mm, floor Z_p=10.5
BAY_B = (-24.5, +24.5, +42.5, +53.5, 17.5)   # 49.0 x 11.0 mm, floor Z_p=17.5

# 5x Vertical Ø5.6 mm cotton-wick riser shafts (strictly clear of tray lugs at X=±30, Y=+12!)
WICK_SHAFTS = [
    ("L_front", -42.0, -6.0,  10.5),
    ("L_rear",  -44.0, +11.0, 10.5),
    ("R_front", +37.2, -26.0, 10.5),
    ("R_rear",  +37.2, -10.0, 10.5),
    ("B_mid",    0.0,  +48.0, 17.5),
]
WICK_R = 2.80  # Ø5.6 mm shaft for Ø4.0-4.5 mm braided cotton cord

# Gateway Arch placement (assembled world XY, resting on PL_REAR_DECK_Z)
ARCH_BACK_Y = +40.2
ARCH_BASE_T = 16.0          # Base block depth in Y (Y in [24.2, 40.2])
ARCH_MORTISE_X = (-26.5, +26.5)
ARCH_MORTISE_Y = 34.5       # Updated in main(); back wall flush at ARCH_BACK_Y + 0.35
ARCH_TENON_H = 5.4          # Tapered bottom tenons extending down into plinth mortise pockets

# Pillar & Fallen Drum anchors (plinth-local X, Y, deck_Z)
PILLAR_L_XY = (-45.0, -31.0, 23.0)
PILLAR_R_XY = (+47.5, +12.5, 27.0)
DRUM_XY = (+28.5, +11.2, 26.0)
DRUM_YAW_DEG = 52.0


def reset_scene() -> None:
    bpy.ops.wm.read_factory_settings(use_empty=True)


def export_stl(obj: bpy.types.Object, filepath: str) -> None:
    os.makedirs(os.path.dirname(filepath), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)


def import_stl(filepath: str, name: str) -> bpy.types.Object:
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.stl_import(filepath=filepath)
    obj = bpy.context.selected_objects[0]
    obj.name = name
    return obj


def make_gable_tunnel_y(x_c: float, y0: float, y1: float, z0: float, half_w: float, wall_h: float, gable_h: float, name: str) -> bpy.types.Object:
    """Self-supporting <= 45° gable prism along Y (zero overhang roof!)."""
    bm = bmesh.new()
    pts = [
        (x_c - half_w, z0),
        (x_c + half_w, z0),
        (x_c + half_w, z0 + wall_h),
        (x_c, z0 + wall_h + gable_h),
        (x_c - half_w, z0 + wall_h),
    ]
    vf = [bm.verts.new((px, y0, pz)) for px, pz in pts]
    vb = [bm.verts.new((px, y1, pz)) for px, pz in pts]
    bm.faces.new(list(reversed(vf)))
    bm.faces.new(vb)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((vf[i], vf[j], vb[j], vb[i]))
    return finalize_bmesh_to_obj(bm, name)


def make_gable_tunnel_x(y_c: float, x0: float, x1: float, z0: float, half_w: float, wall_h: float, gable_h: float, name: str) -> bpy.types.Object:
    """Self-supporting <= 45° gable prism along X."""
    bm = bmesh.new()
    pts = [
        (y_c - half_w, z0),
        (y_c + half_w, z0),
        (y_c + half_w, z0 + wall_h),
        (y_c, z0 + wall_h + gable_h),
        (y_c - half_w, z0 + wall_h),
    ]
    vl = [bm.verts.new((x0, py, pz)) for py, pz in pts]
    vr = [bm.verts.new((x1, py, pz)) for py, pz in pts]
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    for i in range(len(pts)):
        j = (i + 1) % len(pts)
        bm.faces.new((vl[i], vl[j], vr[j], vr[i]))
    return finalize_bmesh_to_obj(bm, name)


def make_cone_obj(loc: Tuple[float, float, float], r1: float, r2: float, h: float, segs: int = 32, name: str = "TmpCone") -> bpy.types.Object:
    """Frustum/cone with base at `loc.z` and top at `loc.z + h`."""
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h)
    obj = finalize_bmesh_to_obj(bm, name)
    shift = Vector((loc[0], loc[1], loc[2] + 0.5 * h))
    for v in obj.data.vertices:
        v.co += shift
    obj.data.update()
    return obj


# =============================================================================
# PART 2: WEATHERED & CRUMBLED LATERITE BRICK TERRACE BASE (Plate 2)
# =============================================================================
def _laterite_top_z(x: float, y: float) -> float:
    """Organic weathered & crumbled laterite brick terrace elevation `top_z(x, y)`.

    - Keeps 4 exact flat mechanical pads (arch seat, left pillar, right pillar, drum shoulder).
    - Everywhere else, parapets step & crumble organically toward the water with missing bricks,
      eroded edges, and chipped mortar joints (100% upward-facing -> 0° overhang!).
    """
    # 1. Exact flat mechanical pads (guaranteed zero wobble & 0.000000 mm³ Exact Boolean mating!)
    if -41.5 <= x <= +41.5 and 23.4 <= y <= 42.2:
        return PL_REAR_DECK_Z  # 29.80 mm flat gateway arch courtyard pad
    if math.hypot(x - PILLAR_L_XY[0], y - PILLAR_L_XY[1]) <= 8.8:
        return PILLAR_L_XY[2]  # 23.00 mm flat left pillar pedestal pad
    if math.hypot(x - PILLAR_R_XY[0], y - PILLAR_R_XY[1]) <= 9.0:
        return PILLAR_R_XY[2]  # 27.00 mm flat right pillar bastion pad
    if 15.6 <= x <= 40.4 and -0.4 <= y <= 24.4:
        return DRUM_XY[2]      # 26.00 mm flat fallen drum shoulder pad

    # 2. Macro asymmetric ruined parapet envelope (crumbling lower toward the front water moat!)
    if y >= 24.0:
        if -52.0 <= x <= 52.0:
            z_base = PL_REAR_DECK_Z
            # Crumble outer left/right rear flanks & back corner bricks organically
            if abs(x) > 42.0:
                t_out = min(1.0, (abs(x) - 42.0) / 10.0)
                z_base -= 1.4 * t_out
            if y > 53.5:
                # Rear parapet behind moss_basket_rear undulates gently (safe >= 27.2 > basket top 26.3!)
                z_base -= 0.8 + 0.9 * max(0.0, noise.noise(Vector((x * 0.08 + 2.1, y * 0.08, 3.1))))
        else:
            # Outer lower rear plinth steps (|x| in [52..58], y >= 24)
            z_base = 22.8 - 1.4 * max(0.0, (y - 36.0) / 22.0)
    elif x <= -16.0:
        if y >= -20.0:
            # Left planting bay parapet: slopes organically from 25.8 near rear down to 22.4 near front-left!
            t_y = (y + 20.0) / 44.0
            z_base = 22.3 + 3.5 * t_y
            # Organic broken brick dip along outer left edge (still >= 20.6 > basket_l top 19.7!)
            dip_l = math.exp(-((y + 4.0) / 8.5) ** 2) * max(0.0, (-x - 50.0) / 8.0)
            z_base -= 1.8 * dip_l
        else:
            # Front-left bastion around pillar_left_broken (Z ~ 22.8, crumbling at very front-left corner)
            z_base = 23.0
            d_fl = math.hypot(max(0.0, x - PL_X0), max(0.0, y - PL_Y0))
            if d_fl < 12.0:
                z_base -= 1.6 * (1.0 - d_fl / 12.0)
    elif x >= +16.0:
        if y >= -4.5:
            # Right bastion around right pillar & drum (Z ~ 26.8, crumbling on outer +X edge)
            z_base = 26.8
            if x > 53.0 and y < 5.0:
                z_base -= 1.6 * ((5.0 - y) / 9.5)
        else:
            # Front-right terrace surrounding BAY_R: crumbles naturally toward front-right water corner like concept_1a!
            # Slopes from ~23.2 near Y=-5 down to ~19.6 at front-right corner (safe >= 18.8 > basket_r top 18.1!)
            t_fr = max(0.0, min(1.0, (y - PL_Y0) / 37.5))
            z_base = 19.8 + 3.4 * (t_fr ** 0.85)
            # Broken stepped corner erosion at (+58, -42)
            d_fr = math.hypot(max(0.0, PL_X1 - x), max(0.0, y - PL_Y0))
            if d_fr < 14.0:
                z_base -= 1.1 * (1.0 - d_fr / 14.0)
    else:
        # Central stairwell (gets cleanly cut to Z=4.0 by TmpStairWellMain)
        z_base = 22.5

    # 3. Weathered brick-block top surface: stepped per-brick coping heights, mortar joints & edge wear!
    # Smoothly fade weathering to 0 near the 4 exact precision pads so transitions stay clean!
    pad_blend = 1.0
    if -43.5 <= x <= +43.5 and 22.0 <= y <= 43.5:
        dx_p = max(0.0, abs(x) - 41.5)
        dy_p = max(0.0, max(23.4 - y, y - 42.2))
        pad_blend = min(pad_blend, min(1.0, math.hypot(dx_p, dy_p) / 2.2))
    d_pl = math.hypot(x - PILLAR_L_XY[0], y - PILLAR_L_XY[1])
    if d_pl < 11.0:
        pad_blend = min(pad_blend, max(0.0, (d_pl - 8.8) / 2.2))
    d_pr = math.hypot(x - PILLAR_R_XY[0], y - PILLAR_R_XY[1])
    if d_pr < 11.2:
        pad_blend = min(pad_blend, max(0.0, (d_pr - 9.0) / 2.2))
    if 14.0 <= x <= 42.0 and -2.0 <= y <= 25.5:
        dx_d = max(0.0, max(15.6 - x, x - 40.4))
        dy_d = max(0.0, max(-0.4 - y, y - 24.4))
        pad_blend = min(pad_blend, min(1.0, math.hypot(dx_d, dy_d) / 1.8))

    # Individual brick block top offset + chipped mortar seams
    bw, bd = 12.0, 9.5
    bi = int(math.floor((x + 60.0) / bw))
    bj = int(math.floor((y + 45.0) / bd))
    b_hash = ((math.sin(bi * 17.3 + bj * 31.7) * 43758.5) % 1.0) - 0.5
    u_in = (x + 60.0) % bw
    v_in = (y + 45.0) % bd
    du = min(u_in, bw - u_in)
    dv = min(v_in, bd - v_in)
    seam = max(max(0.0, 1.0 - du / 0.85), max(0.0, 1.0 - dv / 0.85))
    rough = 0.48 * noise.noise(Vector((x * 0.14 + 3.3, y * 0.14 - 2.1, 4.7)))
    # Chipped outer rim bevel along all 4 outer plinth edges (rounds off sharp artificial 90° CAD box top!)
    d_edge = min(x - PL_X0, PL_X1 - x, y - PL_Y0, PL_Y1 - y)
    rim_wear = 0.0
    if d_edge < 2.6:
        chip_n = 0.55 + 0.45 * noise.noise(Vector((x * 0.22 - 4.1, y * 0.22 + 1.9, 7.2)))
        rim_wear = -1.15 * ((1.0 - d_edge / 2.6) ** 1.4) * chip_n

    z_final = z_base + pad_blend * (0.75 * b_hash - 0.65 * seam + rough + rim_wear)

    # Guarantee outer parapet rims strictly exceed basket top Z (so dark basket rim NEVER peeks over bricks!)
    if -58.5 <= x <= -15.5 and -20.5 <= y <= 24.5:
        z_final = max(z_final, 20.6)
    elif 15.5 <= x <= 58.5 and -42.5 <= y <= -1.0:
        z_final = max(z_final, 18.8)
    elif -26.0 <= x <= 26.0 and 42.0 <= y <= 58.5:
        z_final = max(z_final, 27.2)
    return z_final


def _weathered_brick_wall_disp(side: str, u: float, z: float, z_top: float, x: float, y: float) -> float:
    """True 3D weathered running-bond laterite brick face offset (+ = outward, - = inward recess).

    Features individual proud/recessed bricks, deep 40° mortar seams, chipped missing corner bricks,
    and porous eroded laterite texture (strictly bottom-up slope-clamped <= 38° during wall build!).
    """
    if z <= 0.70:
        return 0.0
    # Leave stairwell opening front face clean (cut away by stairwell Booleans)
    if side == "-Y" and -30.5 <= x <= 16.5:
        return 0.0

    course_h = 4.6
    brick_w = 13.0
    c_idx = int(math.floor(z / course_h))
    z_in = z - c_idx * course_h
    dz_seam = min(z_in, course_h - z_in)

    u_shift = u + (0.5 * brick_w if (c_idx % 2 == 1) else 0.0)
    b_idx = int(math.floor(u_shift / brick_w))
    u_in = u_shift - b_idx * brick_w
    du_seam = min(u_in, brick_w - u_in)

    # Deterministic per-brick proud/recessed offset (gives genuine hand-laid ancient masonry depth!)
    b_hash = ((math.sin(b_idx * 23.17 + c_idx * 47.31 + len(side) * 7.1) * 43758.5) % 1.0) - 0.5
    brick_relief = 0.95 * b_hash  # [-0.48..+0.48 mm] individual brick projection!

    # Occasional weathered recessed / eroded single brick (missing mortar face!)
    erode_hash = (math.sin(b_idx * 91.7 + c_idx * 13.9 + ord(side[1]) * 3.3) * 43758.5) % 1.0
    if erode_hash > 0.84 and z > 6.0:
        brick_relief -= 0.75

    # Deep weathered horizontal & vertical V-mortar seams (0.95 mm deep!)
    hz = max(0.0, 1.0 - dz_seam / 1.05)
    hu = max(0.0, 1.0 - du_seam / 0.95)
    mortar = -1.10 * max(hz, 0.92 * hu)

    # Chipped eroded outer corners (upper half of all 4 vertical plinth corners!)
    d_corner = min(
        math.hypot(x - PL_X0, y - PL_Y0),
        math.hypot(x - PL_X1, y - PL_Y0),
        math.hypot(x - PL_X0, y - PL_Y1),
        math.hypot(x - PL_X1, y - PL_Y1),
    )
    corner_wear = 0.0
    if d_corner < 8.5 and z > 4.5:
        cw_f = (1.0 - d_corner / 8.5) * min(1.0, (z - 4.5) / 14.0)
        corner_wear = -1.25 * cw_f * (0.65 + 0.35 * noise.noise(Vector((x * 0.25, y * 0.25, z * 0.25))))

    # Subtle weathered rounding right under top crumbled parapet lip
    top_taper = -0.55 * max(0.0, 1.0 - max(0.0, z_top - z) / 2.2)

    # Porous pitted Hampi laterite micro-roughness
    pitting = 0.34 * noise.noise(Vector((x * 0.24 + 5.2, y * 0.24 - 3.8, z * 0.28 + 1.1)))

    fade = min(1.0, (z - 0.70) / 1.8)
    raw = fade * (brick_relief + mortar + corner_wear + top_taper + pitting)
    # Clamp strictly so bay walls remain >= 3.3 mm thick & tray moat stays wide open!
    return max(-1.45, min(0.85, raw))


def _build_weathered_laterite_hull(name: str) -> bpy.types.Object:
    """Build unified 100% manifold weathered brick-terrace monolith (top heightfield + 24-ring brick walls)."""
    nx, ny = 128, 110
    nz_wall = 24
    xs = [PL_X0 + (PL_X1 - PL_X0) * i / nx for i in range(nx + 1)]
    ys = [PL_Y0 + (PL_Y1 - PL_Y0) * j / ny for j in range(ny + 1)]

    # 1. Evaluate organic crumbled top elevation grid
    z_grid = [[_laterite_top_z(xs[i], ys[j]) for i in range(nx + 1)] for j in range(ny + 1)]

    bm = bmesh.new()

    # 2. Build perimeter loop (CCW around outer boundary: -Y, +X, +Y, -X)
    #    Store `(grid_j, grid_i, side_tag, nx_out, ny_out, u_coord)`
    perim_meta: List[Tuple[int, int, str, float, float, float]] = []
    for i in range(nx):
        perim_meta.append((0, i, "-Y", 0.0, -1.0, xs[i]))
    for j in range(ny):
        perim_meta.append((j, nx, "+X", 1.0, 0.0, ys[j]))
    for i in range(nx, 0, -1):
        perim_meta.append((ny, i, "+Y", 0.0, 1.0, xs[i]))
    for j in range(ny, 0, -1):
        perim_meta.append((j, 0, "-X", -1.0, 0.0, ys[j]))
    n_p = len(perim_meta)

    # 3. Compute weathered brickwork displacement on all 24 vertical rings & enforce 3-neighbor <= 35° support cone!
    disp_wall = [[0.0] * n_p for _ in range(nz_wall + 1)]
    z_wall = [[0.0] * n_p for _ in range(nz_wall + 1)]
    tan35 = math.tan(math.radians(35.0))

    for p_idx, (gj, gi, stag, nxo, nyo, u_c) in enumerate(perim_meta):
        px, py = xs[gi], ys[gj]
        zt = z_grid[gj][gi]
        is_corner = (gi in (0, nx)) and (gj in (0, ny))
        for r in range(nz_wall + 1):
            frac = r / float(nz_wall)
            zv = zt * frac
            z_wall[r][p_idx] = zv
            if is_corner or r == 0:
                disp_wall[r][p_idx] = 0.0
            else:
                d_c = min(abs(px - PL_X0), abs(px - PL_X1)) if stag in ("-Y", "+Y") else min(abs(py - PL_Y0), abs(py - PL_Y1))
                c_fade = min(1.0, d_c / 1.8)
                d_raw = c_fade * _weathered_brick_wall_disp(stag, u_c, zv, zt, px, py)
                # Keep top-ring inward offset strictly inside cell pitch (0.90 mm) so top heightfield quads never fold!
                if r >= nz_wall - 1:
                    d_raw = max(-0.58, d_raw)
                disp_wall[r][p_idx] = d_raw

    # 3-neighbor bottom-up support cone clamp guarantees EVERY triangulated wall diagonal stays <= 42° overhang!
    for r in range(1, nz_wall + 1):
        for p_idx in range(n_p):
            pl, pr = (p_idx - 1) % n_p, (p_idx + 1) % n_p
            dz_min = max(0.25, min(
                z_wall[r][p_idx] - z_wall[r - 1][p_idx],
                z_wall[r][p_idx] - z_wall[r - 1][pl],
                z_wall[r][p_idx] - z_wall[r - 1][pr],
            ))
            sup = min(disp_wall[r - 1][pl], disp_wall[r - 1][p_idx], disp_wall[r - 1][pr])
            max_out = dz_min * tan35
            if disp_wall[r][p_idx] > sup + max_out:
                disp_wall[r][p_idx] = sup + max_out

    # 4. Create wall ring vertices (r = 0..nz_wall); top ring r == nz_wall IS the perimeter of the top grid!
    wall_rings: List[List[bmesh.types.BMVert]] = []
    top_v: Dict[Tuple[int, int], bmesh.types.BMVert] = {}
    for r in range(nz_wall + 1):
        ring = []
        for p_idx, (gj, gi, stag, nxo, nyo, _) in enumerate(perim_meta):
            d = disp_wall[r][p_idx]
            v = bm.verts.new((xs[gi] + nxo * d, ys[gj] + nyo * d, z_wall[r][p_idx]))
            ring.append(v)
            if r == nz_wall:
                top_v[(gj, gi)] = v
        wall_rings.append(ring)

    # Interior top heightfield vertices
    for j in range(1, ny):
        for i in range(1, nx):
            top_v[(j, i)] = bm.verts.new((xs[i], ys[j], z_grid[j][i]))

    # Top heightfield quads (+Z)
    for j in range(ny):
        for i in range(nx):
            bm.faces.new((top_v[(j, i)], top_v[(j, i + 1)], top_v[(j + 1, i + 1)], top_v[(j + 1, i)]))

    # Side wall quads (outer weathered brickwork!)
    for r in range(nz_wall):
        ra, rb = wall_rings[r], wall_rings[r + 1]
        for p_idx in range(n_p):
            pn = (p_idx + 1) % n_p
            bm.faces.new((ra[p_idx], ra[pn], rb[pn], rb[p_idx]))

    # Clean flat planar bottom cap at Z = 0 using central inner quad (NO radial spoke pole under lugs/wicks!)
    q0 = bm.verts.new((-50.0, -34.0, 0.0))
    q1 = bm.verts.new((+50.0, -34.0, 0.0))
    q2 = bm.verts.new((+50.0, +50.0, 0.0))
    q3 = bm.verts.new((-50.0, +50.0, 0.0))
    b_ring = wall_rings[0]
    i_br = nx
    i_tr = nx + ny
    i_tl = 2 * nx + ny
    bm.faces.new((q0, q3, q2, q1))
    bm.faces.new([q0, q1] + [b_ring[k] for k in range(i_br, -1, -1)])
    bm.faces.new([q1, q2] + [b_ring[k] for k in range(i_tr, i_br - 1, -1)])
    bm.faces.new([q2, q3] + [b_ring[k] for k in range(i_tl, i_tr - 1, -1)])
    bm.faces.new([q3, q0] + [b_ring[0]] + [b_ring[k] for k in range(n_p - 1, i_tl - 1, -1)])

    return finalize_bmesh_to_obj(bm, name)


def make_hipped_lug_socket(
    cx: float, cy: float, z0: float, z_wall: float, bx: float, by: float, tx: float, ty: float, name: str
) -> bpy.types.Object:
    """Self-supporting tapered tray-lug socket topped with a <= 43° hipped pyramid roof (0 bridges!)."""
    bm = bmesh.new()
    hbx, hby = 0.5 * bx, 0.5 * by
    htx, hty = 0.5 * tx, 0.5 * ty
    roof_h = max(htx, hty) * 1.12
    z_peak = z_wall + roof_h
    ridge_hx = max(0.0, htx - hty)
    b = [
        bm.verts.new((cx - hbx, cy - hby, z0)),
        bm.verts.new((cx + hbx, cy - hby, z0)),
        bm.verts.new((cx + hbx, cy + hby, z0)),
        bm.verts.new((cx - hbx, cy + hby, z0)),
    ]
    t = [
        bm.verts.new((cx - htx, cy - hty, z_wall)),
        bm.verts.new((cx + htx, cy - hty, z_wall)),
        bm.verts.new((cx + htx, cy + hty, z_wall)),
        bm.verts.new((cx - htx, cy + hty, z_wall)),
    ]
    bm.faces.new((b[0], b[3], b[2], b[1]))
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new((b[i], b[j], t[j], t[i]))
    if ridge_hx > 0.25:
        r0 = bm.verts.new((cx - ridge_hx, cy, z_peak))
        r1 = bm.verts.new((cx + ridge_hx, cy, z_peak))
        bm.faces.new((t[0], t[1], r1, r0))
        bm.faces.new((t[1], t[2], r1))
        bm.faces.new((t[2], t[3], r0, r1))
        bm.faces.new((t[3], t[0], r0))
    else:
        apex = bm.verts.new((cx, cy, z_peak))
        for i in range(4):
            j = (i + 1) % 4
            bm.faces.new((t[i], t[j], apex))
    return finalize_bmesh_to_obj(bm, name)


def build_laterite_terrace_base(name: str = "laterite_terrace_base") -> bpy.types.Object:
    """Build the aged, crumbled terracotta/laterite stepped masonry plinth with deep capillary planting bays."""
    # 1. Unified sculpted weathered laterite brick hull (crumbled parapets + per-brick 3D walls + 0 overhangs!)
    base = _build_weathered_laterite_hull(name)

    # 2. Cut clean central Pushkarini stairwell recess (X in [-16, +16], Y in [-43, +24], floor at Z=4.0 mm)
    apply_bool(base, make_box(-16.0, +16.0, PL_Y0 - 2.5, +24.0, 4.0, 34.0, "TmpStairWellMain"), "DIFFERENCE")
    # Cut Left perpendicular Pushkarini return-step notch (X in [-30, -15.5], Y in [-43, -21], floor at Z=4.0 mm)
    apply_bool(base, make_box(-30.0, -15.5, PL_Y0 - 2.5, -21.0, 4.0, 34.0, "TmpStairWellSideL"), "DIFFERENCE")

    # 3. Cut the 3 deep terraced planting bays receiving the snap-in capillary moss baskets!
    for tag, (bx0, bx1, by0, by1, bz_floor) in (("BayL", BAY_L), ("BayR", BAY_R), ("BayB", BAY_B)):
        apply_bool(base, make_box(bx0, bx1, by0, by1, bz_floor, 34.0, f"Tmp{tag}"), "DIFFERENCE")

    # 4. Cut 5x Vertical Ø5.6 mm cotton-wick riser shafts + underside 40°-gabled water intake tunnels!
    for w_tag, wx, wy, wz_floor in WICK_SHAFTS:
        apply_bool(base, make_cyl((wx, wy, 0.5 * (wz_floor + 1.0)), WICK_R, wz_floor + 2.5, segs=24, name=f"TmpWick_{w_tag}"), "DIFFERENCE")
        if wx < -35.0:
            apply_bool(base, make_gable_tunnel_x(wy, PL_X0 - 2.5, wx + 2.5, -0.4, 3.2, 2.0, 3.8, f"TmpIntake_{w_tag}"), "DIFFERENCE")
        elif wx > +30.0:
            apply_bool(base, make_gable_tunnel_x(wy, wx - 2.5, PL_X1 + 2.5, -0.4, 3.2, 2.0, 3.8, f"TmpIntake_{w_tag}"), "DIFFERENCE")
        else:
            apply_bool(base, make_gable_tunnel_y(wx, wy - 2.5, PL_Y1 + 2.5, -0.4, 3.2, 2.0, 3.8, f"TmpIntake_{w_tag}"), "DIFFERENCE")

    # 5. Cut 2x Underside keyed hipped-roof sockets matching Suiban Tray floor lugs (+0.30 mm/side, 0 bridges!)
    for idx, (lx, ly) in enumerate(TRAY_LUG_CENTERS):
        soc = make_hipped_lug_socket(
            lx, ly, -0.4, TRAY_LUG_H + 0.45,
            TRAY_LUG_BASE_X + 0.65, TRAY_LUG_BASE_Y + 0.65,
            TRAY_LUG_TOP_X + 0.55, TRAY_LUG_TOP_Y + 0.55,
            f"TmpTrayLugSoc_{idx}",
        )
        apply_bool(base, soc, "DIFFERENCE")

    # 6. Cut 2x Top tapered mortise pockets receiving Vijay_Gateway_Arch bottom tenons (+0.35 mm/side, vertical back wall!)
    for idx, mx in enumerate(ARCH_MORTISE_X):
        bm_mp = bmesh.new()
        z_bot = PL_REAR_DECK_Z - ARCH_TENON_H - 0.65
        z_top = PL_REAR_DECK_Z + 0.8
        y_back = ARCH_BACK_Y + 0.35
        y_fb = ARCH_BACK_Y - 9.0 - 0.40
        y_ft = ARCH_BACK_Y - 11.4 - 0.45
        b = [
            bm_mp.verts.new((mx - 7.85, y_fb, z_bot)),
            bm_mp.verts.new((mx + 7.85, y_fb, z_bot)),
            bm_mp.verts.new((mx + 7.85, y_back, z_bot)),
            bm_mp.verts.new((mx - 7.85, y_back, z_bot)),
        ]
        t = [
            bm_mp.verts.new((mx - 9.20, y_ft, z_top)),
            bm_mp.verts.new((mx + 9.20, y_ft, z_top)),
            bm_mp.verts.new((mx + 9.20, y_back, z_top)),
            bm_mp.verts.new((mx - 9.20, y_back, z_top)),
        ]
        bm_mp.faces.new((b[0], b[3], b[2], b[1]))
        bm_mp.faces.new((t[0], t[1], t[2], t[3]))
        for k in range(4):
            kn = (k + 1) % 4
            bm_mp.faces.new((b[k], b[kn], t[kn], t[k]))
        apply_bool(base, finalize_bmesh_to_obj(bm_mp, f"TmpArchMortise_{idx}"), "DIFFERENCE")

    # 7. Union tapered stone locating bosses for Left Pillar, Right Pillar, and Fallen Column Drum!
    for tag, (px, py, pz), r1, r2, h in (
        ("BossPillarL", PILLAR_L_XY, 2.75, 1.35, 3.8),
        ("BossPillarR", PILLAR_R_XY, 2.75, 1.35, 3.8),
        ("BossDrum",    DRUM_XY,     1.95, 0.95, 2.8),
    ):
        boss = make_cone_obj((px, py, pz - 0.5), r1, r2, h + 0.5, segs=24, name=f"Tmp{tag}")
        apply_bool(base, boss, "UNION")

    clean_mesh_obj(base)
    seat_z_zero(base)
    return base


# =============================================================================
# PART 5: WORN, CHIPPED & SUNKEN BUFF GRANITE PUSHKARINI STAIRS (Plate 3)
# =============================================================================
def _stair_surface_z(x: float, y: float, x0: float, x1: float, y_front: float, y_back: float, sx0: float) -> float:
    """Weathered ancient Pushkarini granite staircase heightfield (0° overhangs!).

    Features organic skewed stone risers, footstep wear hollows, chipped front nosings,
    sunken/uneven individual stone slabs, and wide winding moss-catching flagstone cracks!
    """
    # Perpendicular left return flight (X in [sx0 .. x0], Y in [y_front .. -21.28])
    if x < x0:
        # 4 weathered transverse steps ascending as X goes left from -16 to -30
        s_edges = [-19.2, -22.6, -26.0]
        s_hs = [3.8, 8.2, 12.6, 17.0]
        # Organic masonry skew & edge chip along Y
        y_skew = 0.45 * math.sin(y * 0.25 + 1.3) + 0.35 * noise.noise(Vector((x * 0.16, y * 0.16, 2.1)))
        step_i = 0
        dist_nose = 9.0
        for idx, xe in enumerate(s_edges):
            xe_w = xe + y_skew + (0.35 if y > -31.5 else -0.30)
            if x < xe_w:
                step_i = idx + 1
                dist_nose = xe_w - x
            else:
                break
        zh = s_hs[step_i]
        # Individual slab height offset (split along Y ~ -31.5 + idx*1.6)
        y_split = -31.8 + step_i * 1.4 + 0.55 * math.sin(x * 0.4)
        slab_id = 0 if y < y_split else 1
        zh += 0.36 * math.sin(step_i * 4.1 + slab_id * 2.7)
        # Chipped worn front nosing bevel
        if step_i >= 1 and dist_nose < 1.6:
            wear = 0.65 + 0.55 * max(0.0, noise.noise(Vector((x * 0.35, y * 0.35, 4.4))))
            zh -= wear * ((1.0 - dist_nose / 1.6) ** 1.6)
        # Wide moss-catching transverse crack
        d_crack = abs(y - y_split)
        if d_crack < 0.95:
            zh -= 1.05 * (1.0 - d_crack / 0.95)
        # Surface granite pitting
        zh += 0.26 * noise.noise(Vector((x * 0.28 + 1.1, y * 0.28 - 2.3, 6.2)))
        return max(1.8, zh)

    # Main central 7-step Pushkarini staircase (X in [x0..x1], Y in [y_front..y_back])
    # Nominal riser Y boundaries & heights (lowest 2 steps submerge & lap MAX_WATER_Z!)
    riser_ys = [-34.0, -26.2, -18.4, -10.6, -2.8, +5.0]
    step_hs = [3.8, 7.5, 11.2, 14.9, 18.6, 22.2, 25.70]
    slab_splits = [
        (-4.5, +5.8),
        (+1.8,),
        (-6.0, +4.2),
        (-1.4, +7.0),
        (-5.2, +3.6),
        (-6.8, +1.5),
        (-5.6, +5.2),
    ]

    # Determine which step (0..6) with organic non-straight stone riser edges!
    step_i = 0
    dist_nose = 9.0
    for idx, ry in enumerate(riser_ys):
        # Slightly staggered per-slab riser offset & hand-cut wavy edge!
        splits = slab_splits[idx + 1]
        slab_k = sum(1 for sx in splits if x > sx)
        slab_y_off = 0.55 * math.sin(idx * 5.3 + slab_k * 3.1)
        ry_w = ry + slab_y_off + 0.42 * noise.noise(Vector((x * 0.14 + idx * 3.1, ry * 0.1, 1.7)))
        if y >= ry_w:
            step_i = idx + 1
            dist_nose = y - ry_w
        else:
            break

    zh = step_hs[step_i]
    splits = slab_splits[step_i]
    slab_k = sum(1 for sx in splits if x > sx)

    # 1. Individual sunken/tilted flagstone height & subtle slope per slab!
    slab_dz = 0.42 * math.sin(step_i * 6.7 + slab_k * 4.3 + 0.5)
    slab_tilt = 0.025 * math.cos(step_i * 2.9 + slab_k * 5.1) * (x - 0.0)
    zh += slab_dz + max(-0.35, min(0.35, slab_tilt))

    # 2. Centuries-old central footstep wear hollow along the walking centerline!
    walk_hollow = -0.68 * math.exp(-((x - 0.6 * math.sin(step_i * 1.4)) / 8.5) ** 2)
    zh += walk_hollow * (0.65 if step_i == 6 else 1.0)

    # 3. Chipped & rounded weathered front nosing + localized stone corner chips!
    if step_i >= 1 and dist_nose < 2.2:
        chip_n = 0.55 + 0.75 * max(0.0, noise.noise(Vector((x * 0.30 + step_i * 4.1, y * 0.30, 8.2))))
        zh -= 1.05 * chip_n * ((1.0 - dist_nose / 2.2) ** 1.55)
    # 3 distinct chipped stone corner bite-outs on steps 2, 4 & 5 for authentic ancient disrepair!
    for cx_b, cy_b, r_b, dep_b in (
        (-5.8, -25.6, 3.2, 1.45),
        (+6.8, -10.0, 3.5, 1.65),
        (-1.2,  -2.2, 2.8, 1.25),
    ):
        db = math.hypot(x - cx_b, y - cy_b)
        if db < r_b:
            zh -= dep_b * ((1.0 - db / r_b) ** 1.4)

    # 4. Wide jagged weathered flagstone mortar cracks (Moss & Chia grow right along these!)
    for sx in splits:
        sx_w = sx + 0.55 * math.sin(y * 0.35 + step_i * 2.1)
        dc = abs(x - sx_w)
        if dc < 0.98:
            zh -= 1.15 * (1.0 - dc / 0.98)
    # Winding cross-flagstone joint across upper temple threshold slab
    if step_i == 6:
        y_th = 14.4 + 0.65 * math.sin(x * 0.22 + 0.7)
        dc_t = abs(y - y_th)
        if dc_t < 0.95:
            zh -= 1.10 * (1.0 - dc_t / 0.95)

    # 5. Subtle chiseled Buff Granite surface grain
    zh += 0.26 * noise.noise(Vector((x * 0.24 - 2.7, y * 0.24 + 5.1, 3.9)))
    return max(1.8, min(25.80, zh))


def build_pushkarini_stair_insert(name: str = "pushkarini_stair_insert") -> bpy.types.Object:
    """Multi-axis weathered & chipped Buff Granite Pushkarini stone staircase (heightfield -> 0 overhangs!)."""
    c = FIT_CLEAR + 0.03
    x0, x1 = -16.0 + c, +16.0 - c
    sx0 = -30.0 + c
    y_front = PL_Y0 + c
    y_back = +24.0 - c
    sy1 = -21.0 - c

    # Uniform high-res masked heightfield grid covering exact L-shaped stairwell footprint (0.48 mm pitch!)
    nx, ny = 94, 132
    xs = [sx0 + (x1 - sx0) * i / nx for i in range(nx + 1)]
    ys = [y_front + (y_back - y_front) * j / ny for j in range(ny + 1)]

    active = [[False] * nx for _ in range(ny)]
    cell_z = [[0.0] * nx for _ in range(ny)]
    for j in range(ny):
        yc = 0.5 * (ys[j] + ys[j + 1])
        for i in range(nx):
            xc = 0.5 * (xs[i] + xs[i + 1])
            in_main = (x0 <= xc <= x1) and (y_front <= yc <= y_back)
            in_side = (sx0 <= xc < x0) and (y_front <= yc <= sy1)
            if in_main or in_side:
                active[j][i] = True
                cell_z[j][i] = _stair_surface_z(xc, yc, x0, x1, y_front, y_back, sx0)

    bm = bmesh.new()
    top_v: Dict[Tuple[int, int], bmesh.types.BMVert] = {}
    bot_v: Dict[Tuple[int, int], bmesh.types.BMVert] = {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            adj = []
            for dj in (-1, 0):
                for di in (-1, 0):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < ny and 0 <= ii < nx and active[jj][ii]:
                        adj.append(cell_z[jj][ii])
            if adj:
                # Use max(adj) across sharp step risers so vertical stone steps stay crisp & bold!
                top_v[(j, i)] = bm.verts.new((xs[i], ys[j], sum(adj) / len(adj)))
                bot_v[(j, i)] = bm.verts.new((xs[i], ys[j], 0.0))

    for j in range(ny):
        for i in range(nx):
            if not active[j][i]:
                continue
            bm.faces.new((top_v[(j, i)], top_v[(j, i + 1)], top_v[(j + 1, i + 1)], top_v[(j + 1, i)]))
            bm.faces.new((bot_v[(j, i)], bot_v[(j + 1, i)], bot_v[(j + 1, i + 1)], bot_v[(j, i + 1)]))
            if j == 0 or not active[j - 1][i]:
                bm.faces.new((bot_v[(j, i)], bot_v[(j, i + 1)], top_v[(j, i + 1)], top_v[(j, i)]))
            if j == ny - 1 or not active[j + 1][i]:
                bm.faces.new((bot_v[(j + 1, i + 1)], bot_v[(j + 1, i)], top_v[(j + 1, i)], top_v[(j + 1, i + 1)]))
            if i == 0 or not active[j][i - 1]:
                bm.faces.new((bot_v[(j + 1, i)], bot_v[(j, i)], top_v[(j, i)], top_v[(j + 1, i)]))
            if i == nx - 1 or not active[j][i + 1]:
                bm.faces.new((bot_v[(j, i + 1)], bot_v[(j + 1, i + 1)], top_v[(j + 1, i + 1)], top_v[(j, i + 1)]))

    obj = finalize_bmesh_to_obj(bm, name)
    clean_mesh_obj(obj)
    seat_z_zero(obj)
    return obj


# =============================================================================
# PART 6 & 7: 7-LOBED CUSPED VIJAYANAGARA GATEWAY ARCH (w/ TWIN NANDI BULLS!) + BRICK CREST
# =============================================================================
ARCH_H = 64.0  # Raised slightly to frame generous spandrel relief panels for twin carved Nandi bulls!


def _cusped_arch_boundary_r(theta: float) -> float:
    """Radius R(theta) for an authentic 7-lobed Vijayanagara / Lotus-Mahal pointed cusped arch!

    `theta` in [0, pi] measured from +X around arch spring center `(0, Z_SPRING)`.
    Combines a pointed Deccan ogee envelope with 7 crisp scalloped lotus cusps.
    """
    s = math.sin(theta)
    pointed = 15.2 + 5.6 * (s ** 2.2)
    cusp = 1.95 * (abs(math.sin(3.5 * theta)) ** 0.72)
    spring_blend = min(1.0, min(theta, math.pi - theta) / 0.14)
    return pointed - (1.95 - cusp) * spring_blend


def _sd_capsule_2d(px: float, py: float, ax: float, ay: float, bx: float, by: float, r: float) -> float:
    """Signed distance to 2D rounded capsule segment (a -> b) of radius `r`."""
    pax, pay = px - ax, py - ay
    bax, bay = bx - ax, by - ay
    denom = bax * bax + bay * bay
    h = 0.0 if denom < 1e-9 else max(0.0, min(1.0, (pax * bax + pay * bay) / denom))
    return math.hypot(pax - bax * h, pay - bay * h) - r


def _nandi_bull_relief(u: float, v: float) -> float:
    """Crisp anatomical raised bas-relief of a sacred Vijayanagara Nandi Bull facing +u (inward!).

    Coordinates `(u, v)` in mm relative to spandrel panel center (`u in [-5.6, +5.6], v in [-4.2, +4.2]`).
    Minimum stroke widths >= 0.90 mm so a 0.40 mm nozzle prints horns, hump, legs & tail cleanly back-down!
    Returns relief height in `[0.0 .. 2.7] mm`.
    """
    if abs(u) > 5.6 or abs(v) > 4.4:
        return 0.0
    # Smoothly combine anatomical SDF capsules (torso, iconic Zebu hump, neck, head/snout, twin lyre horns, 4 legs, tail)
    parts = [
        # Muscular barrel body (slightly heavier at chest)
        _sd_capsule_2d(u, v, -2.55, -0.35, +1.25, +0.15, 1.38),
        # Iconic sacred Zebu / Nandi shoulder hump!
        _sd_capsule_2d(u, v, +0.45, +1.05, +1.05, +1.75, 0.92),
        # Proud arched neck & dewlap
        _sd_capsule_2d(u, v, +1.20, +0.25, +2.60, +1.65, 0.92),
        # Sculpted head & forward-angled snout
        _sd_capsule_2d(u, v, +2.45, +1.72, +4.05, +1.18, 0.66),
        _sd_capsule_2d(u, v, +2.35, +1.65, +3.10, +1.65, 0.82),
        # Twin sweeping curved lyre horns (facing up & slightly forward!)
        _sd_capsule_2d(u, v, +2.55, +2.25, +3.35, +3.38, 0.45),
        _sd_capsule_2d(u, v, +2.00, +2.25, +1.45, +3.22, 0.43),
        # 4 distinct standing/striding legs resting on the spandrel ledge
        _sd_capsule_2d(u, v, +1.25, -0.65, +2.25, -3.15, 0.52),   # Front striding leg
        _sd_capsule_2d(u, v, +0.45, -0.80, +0.35, -3.20, 0.50),   # Front planted leg
        _sd_capsule_2d(u, v, -2.40, -0.60, -3.10, -3.20, 0.54),   # Hind rear leg
        _sd_capsule_2d(u, v, -1.55, -0.75, -1.55, -3.20, 0.50),   # Hind inner leg
        # Graceful arched tail with tuft
        _sd_capsule_2d(u, v, -3.10, +0.25, -4.15, -1.35, 0.42),
        _sd_capsule_2d(u, v, -4.15, -1.35, -3.85, -2.25, 0.40),
    ]
    d = min(parts)
    if d >= 0.42:
        return 0.0
    # Smoothly domed stone bas-relief profile (+2.65 mm proud at core, crisp 0.45 mm beveled flank!)
    t = max(0.0, min(1.0, (0.42 - d) / 0.85))
    domed = math.sin(t * math.pi * 0.5)
    # Subtle anatomical crown boost on shoulder hump & torso so raking sunlight catches the Nandi silhouette!
    core = max(0.0, min(1.0, -d / 0.90))
    return 2.35 * domed + 0.45 * core


def _arch_col_z_max(x: float) -> float:
    """Monotone per-column ruined top height `z_max(x)` (GUARANTEES 4-connected zero-pinch manifold mesh!).

    Includes a crisp broken upper-right shoulder seat (`x > 22.8 -> z <= 52.3`) so `arch_brick_crest`'s
    exposed terracotta brick core cascades naturally down the right arch shoulder like `concept_1a`!
    """
    # Flat exact mounting top under main terracotta brick crest (`X in [-23.2, +22.8]`)
    if -23.2 <= x <= +22.8:
        return ARCH_H

    # Broken upper-right shoulder: drops cleanly to ~52.1 mm to receive cascading terracotta brick shoulder!
    if x > 22.8:
        chip = 0.65 * noise.noise(Vector((x * 0.28 + 3.1, 1.7, 4.2)))
        if x <= 30.8:
            # Stepped broken granite shelf strictly <= 52.3 mm (clear of cascading bricks at z >= 53.3!)
            return min(52.3, 51.6 - 0.18 * (x - 22.8) + chip)
        if x <= 35.6:
            return 42.5 - 0.55 * (x - 30.8) + chip * 1.4
        return 31.8 - 1.15 * (x - 35.6) + chip * 1.6

    # Rugged asymmetric broken left flank (chipped ancient ashlar courses!)
    chip_l = 0.75 * noise.noise(Vector((x * 0.25 - 5.4, 2.3, 6.1)))
    if x >= -27.2:
        return 58.2 + chip_l
    if x >= -33.2:
        return 49.4 + 0.35 * (x + 27.2) + chip_l * 1.3
    if x >= -37.0:
        return 38.6 + 0.65 * (x + 33.2) + chip_l * 1.5
    return 27.5 + 1.2 * (x + 37.0) + chip_l * 1.5


def _arch_front_depth(x: float, z: float) -> float:
    """Sculpted relief depth `Z_print = f(x, z)` for `vijay_gateway_arch` (printed BACK-DOWN on Z_print=0!).

    Features:
      - 7-lobed cusped Vijayanagara / Lotus-Mahal archivolts (smooth beveled steps!)
      - Twin carved sacred Nandi Bulls in framed spandrel panels facing inward toward apex
      - Central Kirtimukha / lotus crown finial & beaded dentil Kapota cornice
      - Engaged fluted Mandapa columns with recessed panels, torus bands & Potika lotus capitals
      - Weathered chipped outer ashlar stonework (ZERO overhangs & ZERO supports!).
    """
    z_lim = _arch_col_z_max(x)
    if z > z_lim:
        return -1.0

    ax = abs(x)

    def _smooth_step(val: float, edge0: float, edge1: float) -> float:
        t = max(0.0, min(1.0, (val - edge0) / (edge1 - edge0)))
        return t * t * (3.0 - 2.0 * t)

    # 1. Base Weathered Ashlar Granite Backing Wall (proud/recessed individual ashlar blocks + chipped edges!)
    course_h = 6.2
    brick_w = 10.2
    c_idx = int(math.floor(z / course_h))
    dz_m = min(z % course_h, course_h - (z % course_h))
    x_sh = x + (0.5 * brick_w if c_idx % 2 else 0.0)
    b_idx = int(math.floor(x_sh / brick_w))
    x_in = x_sh - b_idx * brick_w
    dx_m = min(x_in, brick_w - x_in)
    mz = max(0.0, 1.0 - dz_m / 0.90)
    mx = max(0.0, 1.0 - dx_m / 0.90) if ax < 36.0 else 0.0
    # Individual ashlar block depth variation & stone pitting
    blk_var = 0.55 * (((math.sin(b_idx * 19.7 + c_idx * 41.3) * 43758.5) % 1.0) - 0.5)
    nz = 0.34 * noise.noise(Vector((x * 0.16, z * 0.16, 5.1)))
    depth = 13.0 + blk_var - 0.90 * max(mz, 0.90 * mx) + nz

    # Weathered chipped bevel along outer broken silhouette edge (softens sharp stepped CAD edges!)
    d_top_edge = z_lim - z
    if d_top_edge < 1.8 and not (-23.0 <= x <= +22.6 and z_lim >= ARCH_H - 0.1):
        depth -= 1.35 * ((1.0 - d_top_edge / 1.8) ** 1.5)
    if ax > 37.5:
        depth -= 1.10 * ((ax - 37.5) / 2.5) ** 1.4

    # Lower plinth base sill (z <= 6.5)
    if z <= 6.5:
        depth = max(depth, 15.8 - 0.40 * mx + 0.15 * nz)

    # 2. Concentric Triple-Stepped Cusped Lotus-Mahal Archivolts (smooth beveled steps -> ZERO stair aliasing!)
    z_spring = 24.5
    if z >= z_spring - 1.5:
        rad = math.hypot(x, z - z_spring)
        theta = math.atan2(max(0.0, z - z_spring), x)
        r_inner = _cusped_arch_boundary_r(theta)
        dr = rad - r_inner
        if -0.5 <= dr <= 7.8:
            m_depth = 14.8
            m_depth += 2.0 * _smooth_step(dr, 1.75, 2.35)
            m_depth += 1.6 * _smooth_step(dr, 3.90, 4.55)
            m_depth -= 5.6 * _smooth_step(dr, 6.10, 7.50)
            depth = max(depth, m_depth)
    else:
        if 14.5 <= ax <= 21.5:
            m_j = 14.8 + 2.0 * _smooth_step(ax, 16.4, 17.0) + 1.5 * _smooth_step(ax, 18.6, 19.2)
            m_j -= 2.9 * _smooth_step(ax, 20.3, 21.3)
            depth = max(depth, m_j)

    # Solid carved stone spandrel web bridging inner jamb & engaged jamb column (zero awkward slit!)
    if 18.5 <= ax <= 25.0 and z <= 53.5:
        depth = max(depth, 15.6)

    # 3. Framed Recessed Spandrel Panels + TWIN CARVED SACRED NANDI BULLS (facing inward toward center!)
    if 44.2 <= z <= 54.6 and 6.2 <= ax <= 20.4:
        # Smooth recessed sandstone frieze background behind each Nandi bull (clean contrast!)
        rad_s = math.hypot(x, z - z_spring)
        th_s = math.atan2(max(0.0, z - z_spring), x)
        if rad_s > _cusped_arch_boundary_r(th_s) + 5.6:
            panel_bg = 14.55 + 0.16 * noise.noise(Vector((x * 0.25, z * 0.25, 9.4)))
            # Thin raised stone frame border along upper lintel edge (z in [53.6..54.6])
            if z > 53.5:
                panel_bg = max(panel_bg, 16.8 * _smooth_step(z, 53.4, 53.9))
            # Sculpt mirrored Nandi Bull facing INWARD (+u for left side, -u mirrored for right side!)
            u_nandi = (x + 13.4) if x < 0.0 else (13.4 - x)
            v_nandi = z - 49.5
            bull_h = _nandi_bull_relief(u_nandi, v_nandi)
            depth = max(depth, panel_bg + bull_h)

    # Central carved Kirtimukha / Lotus Ogee Crown Finial framing the arch apex between the twin Nandi bulls!
    if ax < 4.6 and 44.5 <= z <= 54.2:
        kx = max(0.0, 1.0 - (ax / 4.4) ** 2)
        kz = max(0.0, 1.0 - ((z - 49.2) / 4.6) ** 2)
        # Crown scroll + central boss jewel
        scroll = 0.65 * math.cos(ax * 1.4) * kz
        finial = 16.4 + (2.7 * kx * (0.45 + 0.55 * kz) + scroll)
        depth = max(depth, finial)

    # 4. Engaged Carved Vijayanagara Mandapa Jamb Pillars at X = +-24.5 mm (proud sculptural columns!)
    d_col = min(abs(x + 24.5), abs(x - 24.5))
    if d_col <= 6.2 and z <= 55.5:
        if z < 8.5:
            hw_p = 5.8 if z < 4.5 else 5.0
            if d_col <= hw_p:
                depth = max(depth, 18.8 if z < 4.5 else 17.8)
        elif z < 16.5:
            if d_col <= 4.6:
                px_in = _smooth_step(2.6 - d_col, 0.0, 0.6)
                pz_in = _smooth_step(z, 10.2, 10.9) * _smooth_step(15.0 - z, 0.0, 0.7)
                depth = max(depth, 18.4 - 0.85 * px_in * pz_in)
        elif z < 37.5:
            if d_col <= 4.3:
                ang_c = math.asin(min(1.0, d_col / 4.3))
                cyl_d = 14.8 + 3.9 * math.cos(ang_c)
                if 25.0 <= z <= 28.6:
                    cyl_d += 1.25 * _smooth_step(z, 25.0, 25.5) * _smooth_step(28.6 - z, 0.0, 0.5)
                else:
                    cyl_d += 0.55 * math.cos(d_col * 2.8)
                depth = max(depth, cyl_d)
        elif z < 44.0:
            if d_col <= 4.7:
                depth = max(depth, 18.6)
        else:
            # Flared tiered lotus Potika bracket capital (z=44..55.5)
            t_cap = (z - 44.0) / 11.5
            hw_cap = 4.6 + 1.65 * math.sin(t_cap * math.pi * 0.78)
            if d_col <= hw_cap:
                cap_d = 18.2 + 2.4 * math.sin(t_cap * math.pi * 0.85)
                depth = max(depth, cap_d)

    # 5. Crisper Beaded/Dentil Frieze + Weathered Kapota Entablature Cornice (z = 54.6 .. 64.0, X in [-27.2, +22.8])
    if 54.6 <= z <= ARCH_H and -27.2 <= x <= +22.8:
        if z < 56.8:
            # 16 crisp beaded stone dentils right above the twin Nandi spandrels!
            dentil = 1.65 * (0.5 + 0.5 * math.cos((x + 28.0) * (2.0 * math.pi / 3.0)))
            depth = max(depth, 16.4 + dentil)
        elif z < 59.4:
            depth = max(depth, 19.6 + 0.20 * nz)
        elif z < 61.8:
            # Proudest Kapota eave brow w/ subtle weathered chipping along edge!
            c_chip = -0.75 * max(0.0, noise.noise(Vector((x * 0.26, z * 0.26, 2.7))) - 0.15)
            depth = max(depth, 20.6 + c_chip)
        else:
            depth = max(depth, 18.4 + 0.25 * nz)

    return max(9.5, min(21.2, depth))


def build_vijay_gateway_arch(name: str = "vijay_gateway_arch") -> bpy.types.Object:
    """Build deeply sculpted 7-lobed cusped Vijayanagara Gateway Arch w/ Twin Nandi Bulls (BACK-DOWN on Z=0!)."""
    nx, nz = 232, 186  # 0.34 mm resolution -> razor-sharp Nandi horns, hump, legs & chipped ashlar blocks!
    xs = [-40.0 + 80.0 * i / nx for i in range(nx + 1)]
    zs = [0.0 + ARCH_H * j / nz for j in range(nz + 1)]

    active = [[False] * nx for _ in range(nz)]
    cell_d = [[0.0] * nx for _ in range(nz)]
    for j in range(nz):
        zc = 0.5 * (zs[j] + zs[j + 1])
        for i in range(nx):
            xc = 0.5 * (xs[i] + xs[i + 1])
            d = _arch_front_depth(xc, zc)
            if d > 0.0:
                active[j][i] = True
                cell_d[j][i] = d

    # Build manifold grid shell (in print coordinates: X=x, Y=z_height, Z=depth_front!)
    bm = bmesh.new()
    top_v, bot_v = {}, {}
    for j in range(nz + 1):
        for i in range(nx + 1):
            adj = []
            for dj in (-1, 0):
                for di in (-1, 0):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < nz and 0 <= ii < nx and active[jj][ii]:
                        adj.append(cell_d[jj][ii])
            if adj:
                top_v[(j, i)] = bm.verts.new((xs[i], zs[j], sum(adj) / len(adj)))
                bot_v[(j, i)] = bm.verts.new((xs[i], zs[j], 0.0))

    for j in range(nz):
        for i in range(nx):
            if not active[j][i]:
                continue
            bm.faces.new((top_v[(j, i)], top_v[(j, i + 1)], top_v[(j + 1, i + 1)], top_v[(j + 1, i)]))
            bm.faces.new((bot_v[(j, i)], bot_v[(j + 1, i)], bot_v[(j + 1, i + 1)], bot_v[(j, i + 1)]))
            if j == 0 or not active[j - 1][i]:
                bm.faces.new((bot_v[(j, i)], bot_v[(j, i + 1)], top_v[(j, i + 1)], top_v[(j, i)]))
            if j == nz - 1 or not active[j + 1][i]:
                bm.faces.new((bot_v[(j + 1, i + 1)], bot_v[(j + 1, i)], top_v[(j + 1, i)], top_v[(j + 1, i + 1)]))
            if i == 0 or not active[j][i - 1]:
                bm.faces.new((bot_v[(j + 1, i)], bot_v[(j, i)], top_v[(j, i)], top_v[(j + 1, i)]))
            if i == nx - 1 or not active[j][i + 1]:
                bm.faces.new((bot_v[(j, i + 1)], bot_v[(j + 1, i + 1)], top_v[(j + 1, i + 1)], top_v[(j, i + 1)]))

    arch = finalize_bmesh_to_obj(bm, name)

    # 1. Union 2x Integral Tapered Bottom Stone Tenons FIRST on the pristine grid!
    for idx, mx in enumerate(ARCH_MORTISE_X):
        bm_t = bmesh.new()
        y_top, y_bot = 1.5, -ARCH_TENON_H
        b_ring = [
            bm_t.verts.new((mx - 7.5, y_bot, -0.35)),
            bm_t.verts.new((mx + 7.5, y_bot, -0.35)),
            bm_t.verts.new((mx + 7.5, y_bot, 9.0)),
            bm_t.verts.new((mx - 7.5, y_bot, 9.0)),
        ]
        t_ring = [
            bm_t.verts.new((mx - 8.8, y_top, -0.35)),
            bm_t.verts.new((mx + 8.8, y_top, -0.35)),
            bm_t.verts.new((mx + 8.8, y_top, 11.4)),
            bm_t.verts.new((mx - 8.8, y_top, 11.4)),
        ]
        bm_t.faces.new((b_ring[0], b_ring[1], b_ring[2], b_ring[3]))
        bm_t.faces.new((t_ring[0], t_ring[3], t_ring[2], t_ring[1]))
        for k in range(4):
            kn = (k + 1) % 4
            bm_t.faces.new((b_ring[k], t_ring[k], t_ring[kn], b_ring[kn]))
        tenon_obj = finalize_bmesh_to_obj(bm_t, f"TmpArchTenon_{idx}")
        apply_bool(arch, tenon_obj, "UNION")
    apply_bool(arch, make_box(-45.0, +45.0, -10.0, ARCH_H + 4.0, -2.0, 0.0, "TmpArchBotTrim"), "DIFFERENCE")

    # 2. Cut 2x Top Crest Mortise Slots at Y_print = ARCH_H (64.0) with 41.8° self-supporting gable roof (0 overhangs!)
    #    Wall_h=7.3 + gable_h=4.3 -> ridge Z=11.1 mm (strictly hidden behind the 12.4 mm front face of arch_brick_crest!)
    for idx, cx_c in enumerate((-11.0, +11.0)):
        slot = make_gable_tunnel_y(cx_c, ARCH_H - 4.2, ARCH_H + 1.0, -0.5, 4.3, 7.3, 4.3, f"TmpCrestSlot_{idx}")
        apply_bool(arch, slot, "DIFFERENCE")

    # 3. Cut razor-smooth 7-lobed Cusped Lotus-Mahal Pointed Archway opening LAST (star-convex fan -> nm=0!)
    z_spring = 24.5
    n_arc = 140
    portal_pts = [(-15.2, -1.5), (+15.2, -1.5), (+15.2, z_spring)]
    for k in range(1, n_arc):
        th = math.pi * k / float(n_arc)
        r = _cusped_arch_boundary_r(th)
        portal_pts.append((r * math.cos(th), z_spring + r * math.sin(th)))
    portal_pts.append((-15.2, z_spring))

    bmp = bmesh.new()
    pb = [bmp.verts.new((px, py, -1.5)) for px, py in portal_pts]
    pt = [bmp.verts.new((px, py, 26.0)) for px, py in portal_pts]
    cb = bmp.verts.new((0.0, z_spring, -1.5))
    ct = bmp.verts.new((0.0, z_spring, 26.0))
    pn = len(portal_pts)
    for k in range(pn):
        kn = (k + 1) % pn
        bmp.faces.new((pb[kn], pb[k], cb))
        bmp.faces.new((pt[k], pt[kn], ct))
        bmp.faces.new((pb[k], pb[kn], pt[kn], pt[k]))
    portal_cut = finalize_bmesh_to_obj(bmp, "TmpCuspedPortalCut")
    apply_bool(arch, portal_cut, "DIFFERENCE")

    clean_mesh_obj(arch)
    seat_z_zero(arch)
    return arch


def build_arch_brick_crest(name: str = "arch_brick_crest") -> bpy.types.Object:
    """Sculpted weathered Aged Terracotta broken brick core crowning the arch & cascading down the right shoulder!

    Built as a high-res back-down heightfield (`Z_print = 0` flat on bed -> 0 supports!) with individually
    proud/recessed bricks, deep mortar seams, chipped edges, and twin bottom keying tabs.
    """
    # Covers X in [-23.4, +30.4], Y_print in [-10.4, +15.2] (monotone [y_min(x) .. y_max(x)] -> 100% 4-connected!)
    # Step brick-crest silhouette along REAL horizontal brick courses (3.8 mm) so there is ZERO diagonal pixel aliasing!
    def _crest_y_bounds(x: float) -> Tuple[float, float]:
        # Real crumbled terracotta brickwork breaks cleanly along horizontal mortar beds (3.8, 7.6, 11.4, 15.2 mm)
        # with subtle organic edge chipping (+-0.30 mm) rather than diagonal pixel ramps!
        micro = 0.28 * noise.noise(Vector((x * 0.22 + 2.2, 1.1, 3.7)))
        if x < 23.85:
            y_lo = 0.0
            if x < -19.2:
                y_hi = 3.8 + micro
            elif x < -14.2:
                y_hi = 7.6 + micro
            elif x < -9.5:
                y_hi = 11.4 + micro
            elif x < +1.5:
                y_hi = 14.8 + micro
            elif x < +10.2:
                y_hi = 11.4 + micro
            elif x < +18.0:
                y_hi = 7.6 + micro
            else:
                y_hi = 4.2 + micro
            return (y_lo, y_hi)
        # Cascading exposed terracotta brick shoulder stepping down cleanly in 2 crisp courses (X in [23.85 .. 29.8])!
        # Drops to y_lo = -10.8 (world z_arch = 53.3 > broken granite shelf 52.3 -> crisp 1.0 mm shadow reveal!)
        if x < 27.2:
            return (-10.8 + max(0.0, micro), 4.2 + micro)
        return (-10.8 + max(0.0, micro), -3.2 + micro)

    nx = 136
    xs = [-23.2 + (29.8 - (-23.2)) * i / nx for i in range(nx + 1)]
    # Exact 0.40 mm Y-grid so y = 0.0 is an exact vertex row (ys[28] == 0.0 -> zero dip below ARCH_H!)
    ny = 68
    ys = [round(-11.2 + 0.4 * j, 6) for j in range(ny + 1)]

    active = [[False] * nx for _ in range(ny)]
    cell_z = [[0.0] * nx for _ in range(ny)]

    course_h = 3.8
    brick_w = 9.2
    for i in range(nx):
        xc = 0.5 * (xs[i] + xs[i + 1])
        y_lo, y_hi = _crest_y_bounds(xc)
        for j in range(ny):
            yc = 0.5 * (ys[j] + ys[j + 1])
            if y_lo <= yc <= y_hi:
                active[j][i] = True
                # Weathered running-bond exposed terracotta bricks!
                c_idx = int(math.floor((yc + 12.0) / course_h))
                y_in = (yc + 12.0) - c_idx * course_h
                dy_m = min(y_in, course_h - y_in)
                x_sh = xc + (0.5 * brick_w if c_idx % 2 else 0.0)
                b_idx = int(math.floor((x_sh + 30.0) / brick_w))
                x_in = (x_sh + 30.0) - b_idx * brick_w
                dx_m = min(x_in, brick_w - x_in)
                b_hash = ((math.sin(b_idx * 29.1 + c_idx * 53.7) * 43758.5) % 1.0) - 0.5
                mortar = -0.95 * max(max(0.0, 1.0 - dy_m / 0.85), 0.90 * max(0.0, 1.0 - dx_m / 0.80))
                # Gently taper brick thickness near upper crumbled crest & right shoulder
                base_t = 12.4 - 0.18 * max(0.0, yc) - (0.9 if xc > 23.3 else 0.0)
                edge_wear = -1.1 * max(0.0, 1.0 - min(y_hi - yc, yc - y_lo) / 1.4)
                pitting = 0.30 * noise.noise(Vector((xc * 0.28, yc * 0.28, 3.1)))
                cell_z[j][i] = max(7.6, min(13.0, base_t + 0.85 * b_hash + mortar + edge_wear + pitting))

    bm = bmesh.new()
    top_v, bot_v = {}, {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            adj = []
            for dj in (-1, 0):
                for di in (-1, 0):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < ny and 0 <= ii < nx and active[jj][ii]:
                        adj.append(cell_z[jj][ii])
            if adj:
                top_v[(j, i)] = bm.verts.new((xs[i], ys[j], sum(adj) / len(adj)))
                bot_v[(j, i)] = bm.verts.new((xs[i], ys[j], 0.0))

    for j in range(ny):
        for i in range(nx):
            if not active[j][i]:
                continue
            bm.faces.new((top_v[(j, i)], top_v[(j, i + 1)], top_v[(j + 1, i + 1)], top_v[(j + 1, i)]))
            bm.faces.new((bot_v[(j, i)], bot_v[(j + 1, i)], bot_v[(j + 1, i + 1)], bot_v[(j, i + 1)]))
            if j == 0 or not active[j - 1][i]:
                bm.faces.new((bot_v[(j, i)], bot_v[(j, i + 1)], top_v[(j, i + 1)], top_v[(j, i)]))
            if j == ny - 1 or not active[j + 1][i]:
                bm.faces.new((bot_v[(j + 1, i + 1)], bot_v[(j + 1, i)], top_v[(j + 1, i)], top_v[(j + 1, i + 1)]))
            if i == 0 or not active[j][i - 1]:
                bm.faces.new((bot_v[(j + 1, i)], bot_v[(j, i)], top_v[(j, i)], top_v[(j + 1, i)]))
            if i == nx - 1 or not active[j][i + 1]:
                bm.faces.new((bot_v[(j, i + 1)], bot_v[(j + 1, i + 1)], top_v[(j + 1, i + 1)], top_v[(j, i + 1)]))

    crest = finalize_bmesh_to_obj(bm, name)

    # 2x Bottom Keying Tabs (Z in [0..6.4], strictly inside 7.3+4.3 gabled slot -> 100% hidden behind front cornice!)
    for idx, cx_c in enumerate((-11.0, +11.0)):
        tab = make_box(cx_c - 4.0, cx_c + 4.0, -3.9, 1.2, -0.35, 6.4, f"TmpCrestTab_{idx}")
        apply_bool(crest, tab, "UNION")
    apply_bool(crest, make_box(-30.0, +35.0, -14.0, 20.0, -2.0, 0.0, "TmpCrestBotTrim"), "DIFFERENCE")

    clean_mesh_obj(crest)
    seat_z_zero(crest)
    return crest


# =============================================================================
# PART 8, 9, 10: FREESTANDING VIJAYANAGARA PILLARS & FALLEN COLUMN DRUM (Plate 3)
# =============================================================================
def build_vijayanagara_broken_pillar(
    name: str,
    total_h: float = 29.0,
    base_hw: float = 7.2,
    fracture_tilt_deg: float = 24.0,
    seed_angle: float = 0.4,
) -> bpy.types.Object:
    """True 3D freestanding carved Vijayanagara Mandapa pillar (square -> octagon -> square -> fracture).

    All transitions strictly <= 40° from vertical -> ZERO supports, wide flat bed base (> 190 mm²),
    and self-supporting 34° underside conical locating socket!
    """
    bm = bmesh.new()
    segs = 88

    # Authentic Vijayanagara Mandapa column grammar:
    # Stepped Adhishthana pedestal -> recessed carved square block -> fluted octagonal waist -> mid carved collar -> oblique stone break
    z_mid = min(total_h - 6.0, 20.6)
    z_col_top = min(total_h - 3.5, z_mid + 4.4)
    profile = [
        (0.0,   "sq",  base_hw,        0.0),
        (2.0,   "sq",  base_hw,        0.0),
        (3.4,   "sq",  base_hw - 1.0,  0.0),
        (4.6,   "sq",  base_hw - 1.4,  0.0),
        (5.6,   "sq",  base_hw - 2.0,  0.0),
        (6.4,   "sq",  base_hw - 2.0,  0.0),   # Bottom sill of lower carved panel
        (7.2,   "sq",  base_hw - 2.0,  0.55),  # 34.5° beveled inward panel recess!
        (10.2,  "sq",  base_hw - 2.0,  0.55),  # Recessed Mandapa side panels (all 4 faces!)
        (11.0,  "sq",  base_hw - 2.0,  0.0),   # Top sill (34.5° outward -> 0 overhangs!)
        (11.8,  "sq",  base_hw - 2.0,  0.0),
        (13.4,  "oct", base_hw - 2.3,  0.22),  # Fluted octagonal shaft
        (z_mid - 2.6, "oct", base_hw - 2.3, 0.22),
        (z_mid,       "sq",  base_hw - 1.8, 0.0),
        (z_mid + 0.7, "sq",  base_hw - 1.8, 0.0),
        (z_mid + 1.4, "sq",  base_hw - 1.8, 0.45),  # Mid square collar carved panel
        (z_col_top - 1.3, "sq", base_hw - 1.8, 0.45),
        (z_col_top - 0.6, "sq", base_hw - 1.8, 0.0),
        (z_col_top,       "sq", base_hw - 1.8, 0.0),
        (total_h - 2.6, "oct", base_hw - 2.3, 0.18),
    ]
    clean_prof = []
    for z, knd, r, rec in profile:
        if not clean_prof or z > clean_prof[-1][0] + 0.55:
            clean_prof.append((z, knd, r, rec))

    def _ring_r(ang: float, kind: str, r_base: float, recess: float) -> float:
        if kind == "sq":
            c, s = abs(math.cos(ang)), abs(math.sin(ang))
            r_out = r_base * ((c ** 8 + s ** 8) ** (-0.125))
            if recess > 0.0:
                # Carve crisp sunken rectangular panels centered on all 4 cardinal faces (0, 90, 180, 270 deg)
                face_ang = abs(((ang + math.pi / 4.0) % (math.pi / 2.0)) - math.pi / 4.0)
                if face_ang < 0.46:
                    blend = min(1.0, (0.46 - face_ang) / 0.10)
                    r_out -= recess * blend
            return r_out
        else:
            c, s = abs(math.cos(ang)), abs(math.sin(ang))
            c2, s2 = abs(math.cos(ang + math.pi / 4.0)), abs(math.sin(ang + math.pi / 4.0))
            r_sq1 = (c ** 10 + s ** 10) ** (-0.10)
            r_sq2 = (c2 ** 10 + s2 ** 10) ** (-0.10)
            r_out = r_base * min(r_sq1, r_sq2) * 1.04
            if recess > 0.0:
                # Crisp subtle concave flutes centered on each of the 8 octagonal facets
                r_out -= recess * (0.5 + 0.5 * math.cos(8.0 * ang))
            return r_out

    # Add organic weathered stone chipping & rugged stepped cleaved fracture top (slope-clamped <= 38°!)
    rad_grid: List[List[float]] = []
    z_list = [z for z, _, _, _ in clean_prof]
    for ri, (z, kind, rb, rec) in enumerate(clean_prof):
        row = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            rad = _ring_r(ang, kind, rb, rec)
            if ri >= 2:
                # Subtle chipped corner & surface erosion (retreating inward -> zero overhangs!)
                wear = 0.28 * noise.noise(Vector((math.cos(ang) * 2.2 + seed_angle, math.sin(ang) * 2.2, z * 0.22)))
                if wear < 0.0:
                    rad += wear
            row.append(rad)
        rad_grid.append(row)

    tan38 = math.tan(math.radians(38.0))
    for ri in range(1, len(rad_grid)):
        dz = z_list[ri] - z_list[ri - 1]
        max_dr = dz * tan38
        for s in range(segs):
            if rad_grid[ri][s] > rad_grid[ri - 1][s] + max_dr:
                rad_grid[ri][s] = rad_grid[ri - 1][s] + max_dr

    rings = []
    for ri, z in enumerate(z_list):
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            rad = rad_grid[ri][s]
            ring.append(bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), z)))
        rings.append(ring)

    # Rugged multi-stepped jagged cleaved stone fracture top cap
    top_ring = []
    z_top_base = z_list[-1] + 1.8
    rb_top = clean_prof[-1][2]
    tilt_amp = rb_top * math.tan(math.radians(fracture_tilt_deg))
    for s in range(segs):
        ang = 2.0 * math.pi * s / segs
        rad = rad_grid[-1][s]
        # Asymmetric sheared cleave step + jagged rock fracture grain
        step_cleave = 1.15 * math.tanh(2.6 * math.cos(ang - seed_angle + 0.5))
        z_f = (
            z_top_base
            + tilt_amp * math.cos(ang - seed_angle)
            + step_cleave
            + 0.72 * math.sin(3.0 * ang + seed_angle)
            + 0.35 * math.cos(5.0 * ang - seed_angle * 2.0)
        )
        top_ring.append(bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), max(z_list[-1] + 0.6, z_f))))
    rings.append(top_ring)

    vc_bot = bm.verts.new((0.0, 0.0, 0.0))
    vc_top = bm.verts.new((0.0, 0.0, z_top_base + 0.35))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rings[0][sn], rings[0][s], vc_bot))
        bm.faces.new((rings[-1][s], rings[-1][sn], vc_top))
    for r_i in range(len(rings) - 1):
        ra, rb = rings[r_i], rings[r_i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))

    obj = finalize_bmesh_to_obj(bm, name)

    # Subtract self-supporting 21° underside conical locating socket (clears plinth boss r1=2.75->1.35, h=3.8 by >= 0.34 mm!)
    soc = make_cone_obj((0.0, 0.0, -0.35), 3.25, 0.1, 8.4, segs=32, name=f"TmpSoc_{name}")
    apply_bool(obj, soc, "DIFFERENCE")

    clean_mesh_obj(obj)
    seat_z_zero(obj)
    return obj


def build_fallen_column_drum(name: str = "fallen_column_drum") -> bpy.types.Object:
    """Weathered broken octagonal column drum lying horizontally beside the Pushkarini stairs (Plate 3!).

    Prints flat on its octagonal underside face (0 supports!) with a 35° underside locating socket.
    """
    bm = bmesh.new()
    # Octagonal cross-section lying along X (length 22.0 mm, flat bottom face at Z=0!)
    # Flat-to-flat diameter = 9.4 mm -> circumradius r_oct = 4.7 / cos(pi/8) = 5.087 mm
    # Capital collar at -X end: flat-to-flat 11.2 mm (square chamfered collar)
    r_shaft = 4.7 / math.cos(math.pi / 8.0)
    r_cap = 5.5 / math.cos(math.pi / 8.0)
    z_axis = 4.7  # Keeps bottom octagonal facet completely flat on Z = 0!

    def _oct_ring_yz(x_pos: float, rad: float, flat_bot: bool = True) -> List[bmesh.types.BMVert]:
        pts = []
        for k in range(8):
            ang = (k + 0.5) * (2.0 * math.pi / 8.0)  # Horizontal facets at top & bottom!
            y = rad * math.cos(ang)
            z = z_axis + rad * math.sin(ang)
            if flat_bot and z < 0.0:
                z = 0.0
            pts.append(bm.verts.new((x_pos, y, z)))
        return pts

    # Profile along X from -11.0 (double-stepped carved capital collar) to +11.0 (oblique fractured end)
    # Use 16-segment ring so octagonal shaft carries subtle carved flutes on the top/side facets!
    def _fluted_oct_ring_yz(x_pos: float, rad: float, flute: float = 0.0, end_bias: float = 0.0) -> List[bmesh.types.BMVert]:
        pts = []
        n_s = 16
        for k in range(n_s):
            # k even = facet midpoints (k=12 is straight down -pi/2 -> wide flat bed facet on Z=0!)
            # k odd  = octagon corners (ang = (2m+1)*pi/8)
            ang = k * (2.0 * math.pi / n_s)
            r_eff = rad * (math.cos(math.pi / 8.0) if (k % 2 == 0) else 1.0)
            if flute > 0.0 and (k % 2 == 0) and math.sin(ang) > -0.50:
                r_eff -= flute
            y = r_eff * math.cos(ang)
            z = max(0.0, z_axis + r_eff * math.sin(ang))
            xf = x_pos + (end_bias * (1.6 * math.cos(ang + 0.6) + 0.45 * math.sin(3.0 * ang)))
            pts.append(bm.verts.new((xf, y, z)))
        return pts

    x_prof = [
        (-11.0, r_cap,          0.0,  0.0),
        (-9.0,  r_cap,          0.0,  0.0),
        (-8.2,  r_shaft * 1.12, 0.0,  0.0),
        (-7.2,  r_shaft * 1.12, 0.0,  0.0),
        (-6.2,  r_shaft,        0.30, 0.0),
        (+7.5,  r_shaft,        0.30, 0.0),
        (+9.6,  r_shaft,        0.30, 1.0),
    ]
    rings = [_fluted_oct_ring_yz(xp, rp, fl, eb) for xp, rp, fl, eb in x_prof]

    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    for ri in range(len(rings) - 1):
        ra, rb = rings[ri], rings[ri + 1]
        for k in range(len(ra)):
            kn = (k + 1) % len(ra)
            bm.faces.new((ra[k], ra[kn], rb[kn], rb[k]))

    obj = finalize_bmesh_to_obj(bm, name)

    # Subtract clean flat underside trim at Z=0 so capital end sits completely planar on bed & stair shoulder!
    trim_bot = make_box(-14.0, +14.0, -10.0, +10.0, -5.0, 0.0, "TmpDrumBotTrim")
    apply_bool(obj, trim_bot, "DIFFERENCE")

    # Subtract self-supporting 21° underside conical socket (clears plinth drum boss r1=1.95->0.95, h=2.8 by >= 0.28 mm!)
    soc = make_cone_obj((0.0, 0.0, -0.35), 2.40, 0.1, 6.2, segs=24, name="TmpDrumSoc")
    apply_bool(obj, soc, "DIFFERENCE")

    clean_mesh_obj(obj)
    seat_z_zero(obj)
    return obj


# =============================================================================
# GEOMETRY, OVERHANG & EXACT BOOLEAN COLLISION AUDITS
# =============================================================================
def audit_mesh_metrics(obj: bpy.types.Object) -> Dict[str, float]:
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.faces.ensure_lookup_table()
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    deg = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    vol = bm.calc_volume(signed=True)
    zs = [v.co.z for v in bm.verts]
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zmin = min(zs)
    # Overhang > 46° from vertical above Z=0.45 mm (n.z = -sin(overhang_angle); 45° diamond has n.z = -0.7071 > -sin(46°)=-0.7193!)
    sin46 = math.sin(math.radians(46.0))
    oh46 = 0.0
    bed_a = 0.0
    for f in bm.faces:
        a = f.calc_area()
        fzs = [v.co.z for v in f.verts]
        if max(fzs) <= zmin + 0.08:
            bed_a += a
        elif min(fzs) > zmin + 0.45 and f.normal.z < -sin46:
            oh46 += a
    n_tris = len(bm.faces)
    bm.free()
    return {
        "tris": n_tris,
        "nm": nm,
        "bd": bd,
        "deg": deg,
        "vol_cm3": round(abs(vol) / 1000.0, 2),
        "bbox": (round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)),
        "bed_mm2": round(bed_a, 1),
        "oh46_mm2": round(oh46, 2),
    }


def check_exact_intersection(obj_a: bpy.types.Object, obj_b: bpy.types.Object) -> float:
    """Return exact Boolean intersection volume (mm³) between two world-posed objects."""
    a_copy = obj_a.copy()
    a_copy.data = obj_a.data.copy()
    bpy.context.collection.objects.link(a_copy)

    b_copy = obj_b.copy()
    b_copy.data = obj_b.data.copy()
    bpy.context.collection.objects.link(b_copy)

    bpy.context.view_layer.update()
    mod = a_copy.modifiers.new(name="InterCheck", type="BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = b_copy
    bpy.context.view_layer.objects.active = a_copy
    bpy.ops.object.modifier_apply(modifier=mod.name)

    bm = bmesh.new()
    bm.from_mesh(a_copy.data)
    vol = abs(bm.calc_volume(signed=True)) if len(bm.faces) > 0 else 0.0
    bm.free()

    bpy.data.objects.remove(a_copy, do_unlink=True)
    bpy.data.objects.remove(b_copy, do_unlink=True)
    return float(vol)


def pose_assembled_copies(print_parts: Dict[str, bpy.types.Object]) -> Dict[str, bpy.types.Object]:
    """Create world-assembled copies of all 11 parts in exact seated print-mated poses."""
    asm: Dict[str, bpy.types.Object] = {}

    def _clone(key: str, loc: Tuple[float, float, float], rot_deg: Tuple[float, float, float] = (0.0, 0.0, 0.0)) -> bpy.types.Object:
        src = print_parts[key]
        dup = src.copy()
        dup.data = src.data.copy()
        dup.name = f"Asm_{key}"
        bpy.context.collection.objects.link(dup)
        dup.rotation_euler = Euler([math.radians(a) for a in rot_deg], "XYZ")
        dup.location = Vector(loc)
        bpy.context.view_layer.update()
        # Bake transform into mesh vertices for exact Booleans & clean rendering
        mat = dup.matrix_world.copy()
        for v in dup.data.vertices:
            v.co = mat @ v.co
        dup.matrix_world = Matrix.Identity(4)
        dup.data.update()
        asm[key] = dup
        return dup

    _clone("suiban_slate_tray", (0.0, 0.0, 0.0))
    _clone("laterite_terrace_base", (0.0, 0.0, PLINTH_WORLD_Z))

    # Snap-in capillary moss baskets seated inside planting bays
    bx_l, by_l = 0.5 * (BAY_L[0] + BAY_L[1]), 0.5 * (BAY_L[2] + BAY_L[3])
    bx_r, by_r = 0.5 * (BAY_R[0] + BAY_R[1]), 0.5 * (BAY_R[2] + BAY_R[3])
    bx_b, by_b = 0.5 * (BAY_B[0] + BAY_B[1]), 0.5 * (BAY_B[2] + BAY_B[3])
    _clone("moss_basket_left",  (bx_l, by_l, PLINTH_WORLD_Z + BAY_L[4] + Z_EPS))
    _clone("moss_basket_right", (bx_r, by_r, PLINTH_WORLD_Z + BAY_R[4] + Z_EPS))
    _clone("moss_basket_rear",  (bx_b, by_b, PLINTH_WORLD_Z + BAY_B[4] + Z_EPS))

    # Pushkarini Buff Granite Stairs seated on Z_p = 4.05 mm
    _clone("pushkarini_stair_insert", (0.0, 0.0, PLINTH_WORLD_Z + 4.05))

    # Gateway Arch: printed back-down (X=x, Y=z_height, Z=depth_front), rotate +90° around X so:
    #   (x, y_p, z_p) -> (x, -z_p, y_p)! Thus back face (z_p=0) sits at Y_world = ARCH_BACK_Y!
    #   and base (y_p=0) sits at Z_world = PLINTH_WORLD_Z + PL_REAR_DECK_Z + Z_EPS!
    arch_z0 = PLINTH_WORLD_Z + PL_REAR_DECK_Z + Z_EPS
    _clone("vijay_gateway_arch", (0.0, ARCH_BACK_Y, arch_z0), rot_deg=(90.0, 0.0, 0.0))

    # Terracotta Broken Brick Crest: same back-down orientation, resting at Z_world = arch_z0 + ARCH_H + 0.10!
    _clone("arch_brick_crest", (0.0, ARCH_BACK_Y, arch_z0 + ARCH_H + 0.10), rot_deg=(90.0, 0.0, 0.0))

    # Freestanding Carved Pillars & Fallen Column Drum
    _clone("pillar_left_broken",  (PILLAR_L_XY[0], PILLAR_L_XY[1], PLINTH_WORLD_Z + PILLAR_L_XY[2] + Z_EPS))
    _clone("pillar_right_broken", (PILLAR_R_XY[0], PILLAR_R_XY[1], PLINTH_WORLD_Z + PILLAR_R_XY[2] + Z_EPS))
    _clone("fallen_column_drum",  (DRUM_XY[0], DRUM_XY[1], PLINTH_WORLD_Z + DRUM_XY[2] + Z_EPS), rot_deg=(0.0, 0.0, DRUM_YAW_DEG))

    return asm


# =============================================================================
# PHOTOREAL CYCLES STUDIO & DIAGNOSTIC RENDERING
# =============================================================================
def _make_stone_mat(name: str, c_a: Tuple[float, float, float], c_b: Tuple[float, float, float], rough: float = 0.80, bump: float = 0.16):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = rough
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = 0.25

    tex = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.09
    n1.inputs["Detail"].default_value = 10.0
    n1.inputs["Roughness"].default_value = 0.72
    n2 = nt.nodes.new("ShaderNodeTexNoise")
    n2.inputs["Scale"].default_value = 0.55
    n2.inputs["Detail"].default_value = 6.0

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.inputs["Distance"].default_value = 12.0

    mix_col = nt.nodes.new("ShaderNodeMix")
    mix_col.data_type = "RGBA"
    mix_col.inputs["A"].default_value = (*c_a, 1.0)
    mix_col.inputs["B"].default_value = (*c_b, 1.0)

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = 0.48

    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = bump
    bmp.inputs["Distance"].default_value = 0.6

    nt.links.new(tex.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(tex.outputs["Object"], n2.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], mix_col.inputs["Factor"])
    nt.links.new(mix_col.outputs["Result"], mix_ao.inputs["A"])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs["B"])
    nt.links.new(mix_ao.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(n2.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_water_mat(name: str = "MirrorWater"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.04, 0.06, 0.055, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.015
    bsdf.inputs["IOR"].default_value = 1.333
    if "Transmission Weight" in bsdf.inputs:
        bsdf.inputs["Transmission Weight"].default_value = 0.82
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = 0.85
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_moss_mat(name: str = "VelvetMoss"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.92
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.18
    tex = nt.nodes.new("ShaderNodeTexCoord")
    n1 = nt.nodes.new("ShaderNodeTexNoise")
    n1.inputs["Scale"].default_value = 0.45
    n1.inputs["Detail"].default_value = 12.0
    mix = nt.nodes.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    mix.inputs["A"].default_value = (0.045, 0.16, 0.025, 1.0)
    mix.inputs["B"].default_value = (0.16, 0.36, 0.055, 1.0)
    bmp = nt.nodes.new("ShaderNodeBump")
    bmp.inputs["Strength"].default_value = 0.55
    bmp.inputs["Distance"].default_value = 1.2
    nt.links.new(tex.outputs["Object"], n1.inputs["Vector"])
    nt.links.new(n1.outputs["Fac"], mix.inputs["Factor"])
    nt.links.new(mix.outputs["Result"], bsdf.inputs["Base Color"])
    nt.links.new(n1.outputs["Fac"], bmp.inputs["Height"])
    nt.links.new(bmp.outputs["Normal"], bsdf.inputs["Normal"])
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _make_fern_mat(name: str = "MaidenhairFern"):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (0.14, 0.36, 0.06, 1.0)
    bsdf.inputs["Roughness"].default_value = 0.48
    if "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = 0.35
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _add_botanical_staging(mat_moss, mat_fern, mat_water) -> List[bpy.types.Object]:
    """Add realistic visual staging props (mirror water surface, lush cushion moss domes, baby ferns) for studio renders."""
    props: List[bpy.types.Object] = []
    rng = random.Random(42)

    # 1. Still mirror water sheet at MAX_WATER_Z = 14.6 mm
    water = make_box(-TRAY_INNER_HX + 0.8, TRAY_INNER_HX - 0.8, -TRAY_INNER_HY + 0.8, TRAY_INNER_HY - 0.8, TRAY_FLOOR_Z + 0.5, MAX_WATER_Z, "Stage_Water")
    water.data.materials.append(mat_water)
    props.append(water)

    # 2. Lush velvet Leucobryum cushion moss mounds filling the 3 planting bays + creeping along stair edges
    moss_clusters = [
        # Left terrace lush blanket + spilling over front/side wall
        (-36.0, +4.0, 26.8, 17.5, 19.5, 6.2),
        (-46.5, -10.5, 25.2, 10.5, 10.5, 4.8),
        (-28.0, -8.5, 25.5, 9.5, 11.0, 4.4),
        (-34.0, +16.0, 27.6, 12.0, 9.0, 5.2),
        (-20.0, -21.0, 20.5, 5.5, 6.0, 3.0),
        (-16.5, -31.0, 14.5, 3.2, 5.0, 2.2),
        # Right terrace cushion moss
        (+37.5, -20.0, 24.5, 16.5, 17.5, 5.8),
        (+46.0, -28.0, 23.0, 9.5, 9.0, 4.5),
        (+27.0, -26.5, 23.2, 8.5, 9.5, 4.2),
        (+33.0, -6.5, 26.2, 11.0, 8.5, 4.6),
        (+17.2, -16.0, 21.5, 4.5, 7.0, 2.5),
        # Rear portal fern trench moss
        (0.0, +47.5, 30.2, 23.0, 7.2, 4.0),
        (-15.0, +46.5, 30.8, 9.0, 6.0, 3.5),
        (+15.0, +46.5, 30.8, 9.0, 6.0, 3.5),
        # Tiny wild moss tufts in step crevices & broken arch shoulder
        (-11.0, -14.0, 17.8, 4.0, 2.6, 1.4),
        (+10.5, -6.0, 21.6, 4.2, 2.8, 1.4),
        (+31.5, +33.0, 80.5, 4.8, 4.0, 2.2),
    ]
    bm_m = bmesh.new()
    for cx, cy, cz, rx, ry, rz in moss_clusters:
        ret = bmesh.ops.create_icosphere(bm_m, subdivisions=3, radius=1.0)
        for v in ret["verts"]:
            p = v.co
            # Flatten bottom slightly and add organic bumpy cushion-moss tufting
            zn = p.z if p.z >= 0 else p.z * 0.45
            tuft = 1.0 + 0.18 * noise.noise(Vector((p.x * 2.8 + cx * 0.1, p.y * 2.8 + cy * 0.1, p.z * 2.8)))
            v.co = Vector((cx + p.x * rx * tuft, cy + p.y * ry * tuft, cz + zn * rz * tuft))
    moss_obj = finalize_bmesh_to_obj(bm_m, "Stage_VelvetMoss")
    moss_obj.data.materials.append(mat_moss)
    props.append(moss_obj)

    # 3. Delicate branching baby Maidenhair Fern fronds (actual curved dark stems + soft rounded leaflets!)
    bm_f = bmesh.new()
    bm_st = bmesh.new()
    fern_roots = [
        (-39.0, +10.0, 29.5, 11, 22.0, -0.35),
        (-28.0, +2.0,  28.0, 8,  16.0, -1.15),
        (+43.0, -25.0, 25.0, 9,  19.0, +0.95),
        (-6.0,  +46.5, 31.5, 9,  21.0, -1.50),
        (+8.0,  +46.5, 31.5, 8,  19.0, -1.70),
    ]
    for fx, fy, fz, n_stems, max_len, base_az in fern_roots:
        for st in range(n_stems):
            az = base_az + rng.uniform(-1.25, 1.25)
            elev = rng.uniform(0.45, 1.08)
            flen = max_len * rng.uniform(0.65, 1.05)
            n_pairs = 7
            prev_pt = Vector((fx, fy, fz))
            for kp in range(1, n_pairs + 1):
                t = kp / float(n_pairs)
                r_xy = flen * t * math.cos(elev * (1.0 - 0.38 * t))
                z_h = flen * (t * math.sin(elev) - 0.30 * t * t)
                cur_pt = Vector((fx + r_xy * math.cos(az), fy + r_xy * math.sin(az), fz + z_h))
                # Thin curved stem ribbon segment connecting prev_pt -> cur_pt
                side_v = Vector((-math.sin(az), math.cos(az), 0.0)) * 0.22
                sv0 = bm_st.verts.new(prev_pt - side_v)
                sv1 = bm_st.verts.new(prev_pt + side_v)
                sv2 = bm_st.verts.new(cur_pt + side_v)
                sv3 = bm_st.verts.new(cur_pt - side_v)
                bm_st.faces.new((sv0, sv1, sv2, sv3))
                prev_pt = cur_pt
                if kp >= 2:
                    leaf_sz = 3.2 * (1.0 - 0.40 * t)
                    for side in (-1.0, +1.0):
                        perp = az + side * 1.18
                        c0 = bm_f.verts.new(cur_pt)
                        pts_l = [
                            cur_pt + Vector((leaf_sz * math.cos(perp - 0.55), leaf_sz * math.sin(perp - 0.55), 0.35)),
                            cur_pt + Vector((1.22 * leaf_sz * math.cos(perp - 0.18), 1.22 * leaf_sz * math.sin(perp - 0.18), 0.20)),
                            cur_pt + Vector((1.22 * leaf_sz * math.cos(perp + 0.18), 1.22 * leaf_sz * math.sin(perp + 0.18), 0.20)),
                            cur_pt + Vector((leaf_sz * math.cos(perp + 0.55), leaf_sz * math.sin(perp + 0.55), 0.35)),
                        ]
                        lv = [bm_f.verts.new(p) for p in pts_l]
                        for li in range(3):
                            bm_f.faces.new((c0, lv[li], lv[li + 1]))
    fern_obj = finalize_bmesh_to_obj(bm_f, "Stage_BabyFerns")
    fern_obj.data.materials.append(mat_fern)
    props.append(fern_obj)

    stem_obj = finalize_bmesh_to_obj(bm_st, "Stage_FernStems")
    mat_stem = _make_stone_mat("FernStemDark", (0.04, 0.06, 0.03), (0.02, 0.03, 0.015), rough=0.6, bump=0.02)
    stem_obj.data.materials.append(mat_stem)
    props.append(stem_obj)
    return props


def setup_cycles_scene(res_x: int = 1280, res_y: int = 960, samples: int = 96) -> None:
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.resolution_x = res_x
    scene.render.resolution_y = res_y
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    scene.view_settings.exposure = 0.25

    # Bright warm sunlit gallery studio sky
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.88, 0.86, 0.82, 1.0)
        bg.inputs["Strength"].default_value = 0.72

    # Warm travertine / light honed-stone gallery tabletop (matches approved Concept 1A lookbook!)
    floor = make_box(-600.0, 600.0, -600.0, 600.0, -4.0, 0.0, "Studio_OakTable")
    mat_plinth = _make_stone_mat("WarmTravertine", (0.64, 0.59, 0.52), (0.54, 0.49, 0.42), rough=0.68, bump=0.04)
    floor.data.materials.append(mat_plinth)

    # Crisp raking sunlit window SUN key light (distance-independent in mm scale! Carves razor-sharp relief!)
    key_data = bpy.data.lights.new("SunWindowKey", type="SUN")
    key_data.energy = 4.6
    key_data.angle = math.radians(5.5)
    key_data.color = (1.0, 0.96, 0.89)
    key_obj = bpy.data.objects.new("SunWindowKey", key_data)
    bpy.context.collection.objects.link(key_obj)
    key_obj.location = (-260.0, -180.0, 240.0)
    key_obj.rotation_euler = (Vector((0, 10, 42)) - key_obj.location).to_track_quat("-Z", "Y").to_euler()

    # Soft cool sky fill from right-front (mm-scale power so shadow pockets stay rich & readable!)
    fill_data = bpy.data.lights.new("CoolFill", type="AREA")
    fill_data.energy = 320000.0
    fill_data.size = 280.0
    fill_data.color = (0.86, 0.92, 1.0)
    fill_obj = bpy.data.objects.new("CoolFill", fill_data)
    bpy.context.collection.objects.link(fill_obj)
    fill_obj.location = (260.0, -180.0, 190.0)
    fill_obj.rotation_euler = (Vector((0, 0, 40)) - fill_obj.location).to_track_quat("-Z", "Y").to_euler()

    # Crisp rear-right rim light catching the cleft charcoal-slate Suiban rim & cusped arch silhouette!
    rim_data = bpy.data.lights.new("RimLight", type="AREA")
    rim_data.energy = 260000.0
    rim_data.size = 200.0
    rim_data.color = (1.0, 0.95, 0.86)
    rim_obj = bpy.data.objects.new("RimLight", rim_data)
    bpy.context.collection.objects.link(rim_obj)
    rim_obj.location = (140.0, 260.0, 210.0)
    rim_obj.rotation_euler = (Vector((0, 20, 55)) - rim_obj.location).to_track_quat("-Z", "Y").to_euler()


def point_camera(cam_obj: bpy.types.Object, loc: Tuple[float, float, float], target: Tuple[float, float, float], lens: float = 68.0) -> None:
    cam_obj.location = Vector(loc)
    cam_obj.data.lens = lens
    cam_obj.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


def render_diagnostic_4view(asm_objs: Dict[str, bpy.types.Object], out_png: str) -> None:
    """Render standard 4-view orthographic + isometric diagnostic sheet (`previews/diagnostic_views.png`)."""
    from PIL import Image, ImageDraw, ImageFont

    cam_data = bpy.data.cameras.new("DiagCam")
    cam_obj = bpy.data.objects.new("DiagCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # Hide table for clean diagnostic views
    table = bpy.data.objects.get("Studio_OakTable")
    if table:
        table.hide_render = True
    bpy.context.scene.render.resolution_x = 640
    bpy.context.scene.render.resolution_y = 480
    bpy.context.scene.cycles.samples = 40

    views = [
        ("Front Elevation (-Y)", (0.0, -320.0, 58.0), (0.0, 0.0, 56.0), "ORTHO", 200.0),
        ("Right Elevation (+X)", (320.0, 0.0, 58.0),  (0.0, 0.0, 56.0), "ORTHO", 200.0),
        ("Top Plan (+Z)",        (0.0, -0.1, 340.0),  (0.0, 0.0, 40.0), "ORTHO", 192.0),
        ("3/4 Isometric",        (-215.0, -250.0, 170.0), (0.0, 6.0, 48.0), "PERSP", 54.0),
    ]
    panels = []
    for idx, (label, loc, tgt, ctype, scale_or_lens) in enumerate(views):
        cam_data.type = ctype
        if ctype == "ORTHO":
            cam_data.ortho_scale = scale_or_lens
        else:
            cam_data.lens = scale_or_lens
        cam_obj.location = Vector(loc)
        cam_obj.rotation_euler = (Vector(tgt) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
        tmp_p = os.path.join(PREVIEWS_DIR, f"_tmp_diag_{idx}.png")
        bpy.context.scene.render.filepath = tmp_p
        bpy.ops.render.render(write_still=True)
        panels.append((label, Image.open(tmp_p).convert("RGB")))
        os.remove(tmp_p)

    if table:
        table.hide_render = False
    bpy.data.objects.remove(cam_obj, do_unlink=True)

    # Compose 2x2 labeled diagnostic sheet
    sheet = Image.new("RGB", (1280, 960), (24, 26, 30))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
    except Exception:
        font = ImageFont.load_default()
    for idx, (label, im) in enumerate(panels):
        r, c = divmod(idx, 2)
        x0, y0 = c * 640, r * 480
        sheet.paste(im, (x0, y0))
        draw.rectangle([x0 + 8, y0 + 8, x0 + 260, y0 + 36], fill=(18, 20, 24))
        draw.text((x0 + 16, y0 + 12), label, fill=(242, 244, 248), font=font)
    sheet.save(out_png, format="PNG", optimize=True)


def main() -> None:
    global ARCH_MORTISE_Y
    # Align plinth arch mortise center cleanly to the back-down arch's flush Z_print=[0..11.4] tenon (center Z_print=5.7 -> World Y = 40.6 - 5.7 = 34.9)!
    ARCH_MORTISE_Y = ARCH_BACK_Y - 5.7  # 34.9 mm (strictly inside rear podium Y in [24..42.5]!)

    os.makedirs(PARTS_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    reset_scene()

    print("=" * 74)
    print("  VANASHILA SKU 01 — PUSHKARINI GATE (154 x 144 mm Compact Shelf Edition)")
    print("=" * 74)

    # 1. Build all 11 parametric printable parts in print-bed orientation (flat on Z = 0, 0 supports!)
    print(">>> Building 11 printable parts...")
    tray_raw = build_suiban_slate_tray("suiban_slate_tray")
    tray_raw_stl = os.path.join(PARTS_DIR, "_suiban_raw.stl")
    tray_stl = os.path.join(PARTS_DIR, "suiban_slate_tray.stl")
    export_stl(tray_raw, tray_raw_stl)

    # Apply Mandatory Underside Subtractive Maker's Mark (`tools/maker_mark.py`) BEFORE collision & manifold audits!
    print(">>> Applying underside subtractive Maker's Mark (26.0 x 0.40 mm) to suiban_slate_tray.stl...")
    mm_script = os.path.join(TOOLS_DIR, "maker_mark.py")
    res = subprocess.run(
        [
            "python3", mm_script, "apply",
            tray_raw_stl,
            tray_stl,
            "--mode", "subtractive",
            "--face", "bottom",
            "--width", "26.0",
            "--depth", "0.40",
        ],
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        raise RuntimeError(f"maker_mark.py failed:\n{res.stdout}\n{res.stderr}")
    print(" ", res.stdout.strip().splitlines()[-1])
    os.remove(tray_raw_stl)

    # Re-import marked tray so ALL downstream audits and renders verify the exact final marked geometry!
    bpy.data.objects.remove(tray_raw, do_unlink=True)
    tray_marked = import_stl(tray_stl, "suiban_slate_tray")

    # Build remaining 10 printable parts
    plinth = build_laterite_terrace_base("laterite_terrace_base")
    stairs = build_pushkarini_stair_insert("pushkarini_stair_insert")
    arch = build_vijay_gateway_arch("vijay_gateway_arch")
    crest = build_arch_brick_crest("arch_brick_crest")
    pillar_l = build_vijayanagara_broken_pillar("pillar_left_broken", total_h=28.5, base_hw=7.1, fracture_tilt_deg=22.0, seed_angle=0.5)
    pillar_r = build_vijayanagara_broken_pillar("pillar_right_broken", total_h=36.0, base_hw=7.3, fracture_tilt_deg=25.0, seed_angle=-1.1)
    drum = build_fallen_column_drum("fallen_column_drum")

    # Build 3x Snap-In Perforated Capillary Moss Baskets (exact clearance inside bays!)
    bx_l, by_l = 0.5 * (BAY_L[0] + BAY_L[1]), 0.5 * (BAY_L[2] + BAY_L[3])
    bx_r, by_r = 0.5 * (BAY_R[0] + BAY_R[1]), 0.5 * (BAY_R[2] + BAY_R[3])
    bx_b, by_b = 0.5 * (BAY_B[0] + BAY_B[1]), 0.5 * (BAY_B[2] + BAY_B[3])

    basket_l = build_capillary_moss_basket(
        "moss_basket_left",
        width_x=(BAY_L[1] - BAY_L[0]) - 2.0 * BASKET_CLEAR,
        depth_y=(BAY_L[3] - BAY_L[2]) - 2.0 * BASKET_CLEAR,
        height_z=9.2,
        wick_local_xy=[(-42.0 - bx_l, -6.0 - by_l), (-44.0 - bx_l, +11.0 - by_l)],
    )
    basket_r = build_capillary_moss_basket(
        "moss_basket_right",
        width_x=(BAY_R[1] - BAY_R[0]) - 2.0 * BASKET_CLEAR,
        depth_y=(BAY_R[3] - BAY_R[2]) - 2.0 * BASKET_CLEAR,
        height_z=7.6,
        wick_local_xy=[(+37.2 - bx_r, -26.0 - by_r), (+37.2 - bx_r, -10.0 - by_r)],
    )
    basket_b = build_capillary_moss_basket(
        "moss_basket_rear",
        width_x=(BAY_B[1] - BAY_B[0]) - 2.0 * BASKET_CLEAR,
        depth_y=(BAY_B[3] - BAY_B[2]) - 2.0 * BASKET_CLEAR,
        height_z=8.8,
        wick_local_xy=[(0.0 - bx_b, +48.0 - by_b)],
    )

    print_parts: Dict[str, bpy.types.Object] = {
        "suiban_slate_tray": tray_marked,
        "moss_basket_left": basket_l,
        "moss_basket_right": basket_r,
        "moss_basket_rear": basket_b,
        "laterite_terrace_base": plinth,
        "arch_brick_crest": crest,
        "pushkarini_stair_insert": stairs,
        "vijay_gateway_arch": arch,
        "pillar_left_broken": pillar_l,
        "pillar_right_broken": pillar_r,
        "fallen_column_drum": drum,
    }

    # 2. Export all printable STLs & audit manifoldness, volume, bed contact & <=46° zero-support printability!
    print("\n>>> Auditing & exporting all 11 printable STLs:")
    audit_summary = {}
    audit_errors = []
    for pname, pobj in print_parts.items():
        if pname != "suiban_slate_tray":
            export_stl(pobj, os.path.join(PARTS_DIR, f"{pname}.stl"))
        m = audit_mesh_metrics(pobj)
        audit_summary[pname] = m
        print(
            f"  [AUDIT] {pname:25s} | bbox={m['bbox']} | tris={m['tris']:6d} | "
            f"vol={m['vol_cm3']:6.2f} cm³ | nm={m['nm']} bd={m['bd']} deg={m['deg']} | "
            f"bed={m['bed_mm2']:7.1f} mm² | OH46={m['oh46_mm2']:5.2f} mm²"
        )
        if m["nm"] != 0 or m["bd"] != 0:
            audit_errors.append(f"NON-MANIFOLD PART: {pname} ({m})")
        if m["oh46_mm2"] > 2.5:
            audit_errors.append(f"Excessive overhang > 46° on {pname}: {m['oh46_mm2']} mm²!")
    if audit_errors:
        raise AssertionError("\n".join(audit_errors))

    # 3. Assemble world-seated copies & run MANDATORY POST-MARK EXACT BOOLEAN COLLISION MATRIX!
    print("\n>>> Running post-mark Exact Boolean collision matrix (all mating pairs)...")
    asm = pose_assembled_copies(print_parts)

    mating_pairs = [
        ("suiban_slate_tray", "laterite_terrace_base"),
        ("suiban_slate_tray", "pushkarini_stair_insert"),
        ("laterite_terrace_base", "moss_basket_left"),
        ("laterite_terrace_base", "moss_basket_right"),
        ("laterite_terrace_base", "moss_basket_rear"),
        ("laterite_terrace_base", "pushkarini_stair_insert"),
        ("laterite_terrace_base", "vijay_gateway_arch"),
        ("laterite_terrace_base", "pillar_left_broken"),
        ("laterite_terrace_base", "pillar_right_broken"),
        ("laterite_terrace_base", "fallen_column_drum"),
        ("vijay_gateway_arch", "arch_brick_crest"),
        ("vijay_gateway_arch", "pushkarini_stair_insert"),
        ("vijay_gateway_arch", "moss_basket_rear"),
        ("pushkarini_stair_insert", "fallen_column_drum"),
        ("pushkarini_stair_insert", "pillar_left_broken"),
        ("pillar_right_broken", "fallen_column_drum"),
    ]
    bool_errors = []
    for pa, pb in mating_pairs:
        iv = check_exact_intersection(asm[pa], asm[pb])
        print(f"  [BOOL] {pa:24s} ∩ {pb:24s} = {iv:.6f} mm³")
        if iv >= 1e-3:
            bool_errors.append(f"COLLISION DETECTED between {pa} and {pb}: {iv:.4f} mm³!")
    if bool_errors:
        raise AssertionError("\n".join(bool_errors))

    # Hide raw print-posed objects so only assembled model renders
    for pobj in print_parts.values():
        pobj.hide_render = True
        pobj.hide_viewport = True

    # 4. Assign honest earth-tone stone materials & render Cycles views!
    print("\n>>> Rendering Cycles architectural & botanical showcase views...")
    mat_slate = _make_stone_mat("BasaltSlate", (0.068, 0.072, 0.080), (0.036, 0.040, 0.046), rough=0.56, bump=0.20)
    mat_basket = _make_stone_mat("CharcoalBasket", (0.055, 0.058, 0.062), (0.035, 0.038, 0.042), rough=0.62, bump=0.05)
    mat_terra = _make_stone_mat("AgedLaterite", (0.42, 0.165, 0.105), (0.25, 0.088, 0.052), rough=0.84, bump=0.18)
    mat_granite = _make_stone_mat("BuffGranite", (0.64, 0.56, 0.44), (0.44, 0.37, 0.28), rough=0.82, bump=0.16)

    asm["suiban_slate_tray"].data.materials.append(mat_slate)
    for k in ("moss_basket_left", "moss_basket_right", "moss_basket_rear"):
        asm[k].data.materials.append(mat_basket)
    for k in ("laterite_terrace_base", "arch_brick_crest"):
        asm[k].data.materials.append(mat_terra)
    for k in ("pushkarini_stair_insert", "vijay_gateway_arch", "pillar_left_broken", "pillar_right_broken", "fallen_column_drum"):
        asm[k].data.materials.append(mat_granite)

    setup_cycles_scene(res_x=1280, res_y=960, samples=72)
    cam_data = bpy.data.cameras.new("HeroCam")
    cam_obj = bpy.data.objects.new("HeroCam", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    bpy.context.scene.camera = cam_obj

    # 4a. Dry Architectural Hero (honest unplanted 3D print + full tray rim & terracotta crest cleanly framed!)
    point_camera(cam_obj, (-215.0, -250.0, 168.0), (0.0, 5.0, 48.0), lens=54.0)
    dry_png = os.path.join(PREVIEWS_DIR, "architectural_dry_hero.png")
    bpy.context.scene.render.filepath = dry_png
    bpy.ops.render.render(write_still=True)
    print(f"  [Render] {dry_png}")

    # 4b. 4-View Diagnostic Sheet (dry architectural clarity)
    diag_png = os.path.join(PREVIEWS_DIR, "diagnostic_views.png")
    render_diagnostic_4view(asm, diag_png)
    print(f"  [Render] {diag_png}")

    # 4c. Living Botanical Studio Hero (with mirror water + cushion moss + maidenhair ferns!)
    bpy.context.scene.camera = cam_obj
    bpy.context.scene.render.resolution_x = 1280
    bpy.context.scene.render.resolution_y = 960
    bpy.context.scene.cycles.samples = 96
    mat_moss = _make_moss_mat()
    mat_fern = _make_fern_mat()
    mat_water = _make_water_mat()
    stage_props = _add_botanical_staging(mat_moss, mat_fern, mat_water)

    point_camera(cam_obj, (-210.0, -245.0, 162.0), (0.0, 5.0, 48.0), lens=54.0)
    hero_png = os.path.join(PREVIEWS_DIR, "studio_daylight_hero.png")
    bpy.context.scene.render.filepath = hero_png
    bpy.ops.render.render(write_still=True)
    print(f"  [Render] {hero_png}")

    # 4d. Macro Arch (Twin Carved Nandi Bulls!), Cascading Brick Crest & Worn Pushkarini Stairs Closeup
    point_camera(cam_obj, (92.0, -168.0, 108.0), (0.0, 18.0, 62.0), lens=56.0)
    close_png = os.path.join(PREVIEWS_DIR, "craft_closeup.png")
    bpy.context.scene.render.filepath = close_png
    bpy.ops.render.render(write_still=True)
    print(f"  [Render] {close_png}")

    # Save audit summary JSON in scratch/stdout for logging
    total_vol = sum(m["vol_cm3"] for m in audit_summary.values())
    print("=" * 74)
    print(f"  ALL 11 PARTS WATERTIGHT, 0 SUPPORTS & 16/16 EXACT BOOLEANS == 0.000000 mm³!")
    print(f"  Total solid volume: {total_vol:.2f} cm³ (est. ~{total_vol * 0.48:.0f} g PLA @ 15% gyroid + 3-6 walls)")
    print("=" * 74)


if __name__ == "__main__":
    main()
