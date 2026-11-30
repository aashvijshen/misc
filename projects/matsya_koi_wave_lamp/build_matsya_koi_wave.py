#!/usr/bin/env python3
"""Blender 5.0.1 Sculptural CAD Generator & Exact Boolean Verifier:
Matsya Porcelain Koi & Moonlight-Wave Sanctuary (`matsya_koi_wave_lamp` | MCTS Node 256 v1.1).

3-Spool Architecture (strictly stocked spools from `tools/showcase/catalog_data.json`):
  1. charcoal-slate (#3A3F45):
       - `matsya_slate_cradle.stl`        : Lean skeletonized river-pebble Zen plinth cradling
                                            uncut Ø100×5mm Natural Black Slate Coaster via ±1.6mm
                                            compliant spring fingers + 2× Ø16mm steel ballast wells
                                            + 40° quarter-turn bayonet socket + vertical TIG anchor.
       - `matsya_light_bayonet_cap.stl`   : Quarter-turn bottom LED retainer (Ø37×21mm warm 2200K
                                            candle puck / USB-C arch + upward-facing underside
                                            NTAG215 NFC gift pocket, wall>=1.45mm, 0.0mm² OH45!).
       - `matsya_eye_pins_cassette.stl`   : Left/right glossy obsidian Koi eye cabochons on
                                            easy-pinch single-lamp sprue (`0` tiny crumbs).
  2. matte-cream (#F2EAD8):
       - `matsya_wave_diffuser.stl`       : Hollow translucent Hokusai Moonlight Wave arch
                                            (>=1.40mm walls across 100% faces, 7 exterior wave
                                            flutes, front 38° moon-arch wash aperture, TIG hub).
       - `matsya_koi_sculpture.stl`       : High-res (`>200k` tris) Metaball + Voxel Remesh + Smooth
                                            Porcelain Matsya Koi ascending diagonally across the
                                            slate pool, 304 SS Ø1.60mm TIG core bore, eye dishes,
                                            and Kohaku crown pocket.
  3. coral-red (#E26D5A):
       - `matsya_kohaku_crown.stl`        : Sculpted organic Kohaku forehead-dorsal porcelain saddle.
       - `matsya_lotus_blossom.stl`       : 8-petal layered coral lotus jewel on 38° conical stud.
       - `orders/matsya_custom_seal_medallion.stl` : Custom 26×26mm Japanese Hanko wax-seal
                                                     keepsake (`matsya_custom_seal_cassette.stl`).

Every exported STL enforces:
  - 0 non-manifold edges, 0 boundary edges, 0 degenerate faces, outward normals
  - 0.000000 mm² raw OH45..60 overhangs in print orientation
  - >=1.30 mm minimum opposing-face wall thickness across 100% of faces (0 faces < 1.25 mm)
  - 0.000 mm³ Exact Boolean interference across assembled + 5-step insertion + carton pack
"""

import argparse
import json
import math
import os
import sys

import bmesh
import bpy
import mathutils
from mathutils.bvhtree import BVHTree


PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
CASSETTES_DIR = os.path.join(PROJECT_DIR, "cassettes")
ORDERS_DIR = os.path.join(PROJECT_DIR, "orders")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")

for _d in (PROJECT_DIR, CASSETTES_DIR, ORDERS_DIR, PREVIEWS_DIR):
    os.makedirs(_d, exist_ok=True)


# ==============================================================================
# MASTER DIMENSIONS & REAL-HARDWARE TOLERANCES (mm)
# ==============================================================================
MCTS_NODE_ID = "263"

# Uncut Ø100 × 5.0 mm Natural Black Split Slate Coaster
SLATE_CX = 17.5
SLATE_CY = -6.0
SLATE_OD = 100.0
SLATE_H = 5.0
SLATE_Z0 = 4.20

# Translucent Hokusai Wave & Light Cavity Center (cleanly separated from Ø100 slate!)
# dist((17.5, -6.0), (-52.5, 29.0)) = hypot(70.0, 35.0) = 78.262 mm (> 26.2 + 51.50 = 77.70!)
WAVE_CX = -52.5
WAVE_CY = 29.0
WAVE_SEAT_Z = 15.20          # Wave base drops cleanly onto cradle collar floor at Z = 15.20 mm
WAVE_COLLAR_ID = 46.80       # Cradle socket ID (wave seat OD = 46.10 -> 0.35 mm/side slip)
WAVE_COLLAR_OD = 46.10

# Quarter-turn LED puck & bayonet core (39° helical ramps -> 0.000000 mm² raw OH45)
BAYONET_BORE_D = 37.80       # Clears Ø37.0 mm warm 2200K LED puck + 0.40 mm radial margin

# Vertical Straight 304 SS TIG Rod Spine (Ø1.60 × 55.0 mm ER308L)
# Placed cleanly outside Wave Socket (dist to Wave = 33.81 > 25.8+6.9=32.7) and outside Slate inner wall!
# Check at (-21.5, +42.5):
#   to Slate (17.5, -6.0): hypot(-39.0, +48.5) = 62.235 mm (> 51.50 + 8.1 = 59.60)
#   to Wave (-52.5, +29.0): hypot(+31.0, +13.5) = 33.812 mm (> 25.8 + 6.9 = 32.70)
TIG_X = -21.5
TIG_Y = 42.5
TIG_ROD_OD = 1.60
TIG_BORE_D = 2.04            # Clean push-slide fit for Ø1.60 mm ER308L TIG wire

# Sculpted Koi Key Base in Assembly coordinates:
KOI_MOUNT_X = TIG_X
KOI_MOUNT_Y = TIG_Y
KOI_MOUNT_Z = 48.00          # Koi tail pedestal rests flush on reinforced wave shoulder shelf
KOI_YAW_DEG = -42.0          # Leaps diagonally from rear-left wave across the slate toward (+17.5, -6)

# Dual Ø16.0 mm steel ballasts (2 × 16.7 g = 33.4 g) cleanly >= 2.95 mm outside Wave socket!
BALL_OD = 16.0
BALL_POD_ID = 16.25
BALL1_XY = (-64.0, -3.5)     # dist to Wave = 34.47 mm (> 23.4 + 8.125 + 2.9 = 34.425)
BALL2_XY = (-66.5, 60.5)     # dist to Wave = 34.47 mm (> 23.4 + 8.125 + 2.9 = 34.425)

# Coral Lotus jewel nested positively onto front-right rock terrace outside Ø100 slate pocket
# dist((62.5, -51.0), (17.5, -6.0)) = hypot(45.0, -45.0) = 63.64 mm (> 51.50 + 11.6 = 63.10!)
LOTUS_XY = (62.5, -51.0)
LOTUS_SEAT_Z = 11.15

# Carton: 159.0 × 144.0 × 89.0 mm (ceil_cm = [16, 15, 9] = 2,160 cm³ = 0.432 kg <= 0.500 kg!)
CARTON_L = 159.0
CARTON_W = 144.0
CARTON_H = 89.0


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def remove_obj(obj):
    if obj is None:
        return
    data = obj.data
    bpy.data.objects.remove(obj, do_unlink=True)
    if data and data.users == 0:
        if isinstance(data, bpy.types.Mesh):
            bpy.data.meshes.remove(data)


def purge_degenerate_bmesh(bm, min_edge=0.008):
    for _ in range(5):
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.002)
        bmesh.ops.dissolve_degenerate(bm, dist=0.004, edges=bm.edges)
        bmesh.ops.triangulate(bm, faces=bm.faces)
        bm.normal_update()
        tiny_edges = [
            e for e in bm.edges
            if e.is_valid and e.is_manifold and not e.is_boundary and e.calc_length() < min_edge
        ]
        if tiny_edges:
            try:
                bmesh.ops.collapse(bm, edges=tiny_edges, uvs=False)
            except Exception:
                pass
        zero_faces = [f for f in bm.faces if f.is_valid and f.calc_area() < 1e-5]
        if zero_faces:
            cols = [
                min(f.edges, key=lambda e: e.calc_length())
                for f in zero_faces
                if f.is_valid and f.edges
            ]
            cols = [e for e in set(cols) if e.is_valid and e.is_manifold and not e.is_boundary]
            if cols:
                try:
                    bmesh.ops.collapse(bm, edges=cols, uvs=False)
                except Exception:
                    pass
        bm.normal_update()
        if not tiny_edges and not zero_faces:
            break
    bmesh.ops.dissolve_degenerate(bm, dist=0.004, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume() < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)


def ensure_manifold(obj, finalize=True):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    nm_in = sum(1 for e in bm.edges if not e.is_manifold)
    bd_in = sum(1 for e in bm.edges if e.is_boundary)
    if finalize:
        bm_try = bm.copy()
        purge_degenerate_bmesh(bm_try, min_edge=0.008)
        nm_try = sum(1 for e in bm_try.edges if not e.is_manifold)
        bd_try = sum(1 for e in bm_try.edges if e.is_boundary)
        if nm_try == 0 and bd_try == 0 and len(bm_try.faces) > 0:
            bm.free()
            bm = bm_try
        else:
            bm_try.free()
            if nm_in > 0 or bd_in > 0:
                bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
                bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=bm.edges)
            bm.normal_update()
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            if bm.calc_volume() < 0:
                bmesh.ops.reverse_faces(bm, faces=bm.faces)
    else:
        if nm_in > 0 or bd_in > 0:
            bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
        bm.normal_update()
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def finalize_mesh(name, bm):
    nm_raw = sum(1 for e in bm.edges if not e.is_manifold)
    bd_raw = sum(1 for e in bm.edges if e.is_boundary)
    if nm_raw > 0 or bd_raw > 0:
        bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0005)
        bmesh.ops.dissolve_degenerate(bm, dist=0.002, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bm.normal_update()
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if bm.calc_volume() < 0:
        bmesh.ops.reverse_faces(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def clean_boolean(target, cutter, op="DIFFERENCE"):
    mod = target.modifiers.new(name=f"Bool_{cutter.name}", type="BOOLEAN")
    mod.operation = op
    mod.solver = "EXACT"
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    remove_obj(cutter)
    ensure_manifold(target, finalize=False)
    return target


def apply_object_xform(obj, location=True, rotation=True, scale=True):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=location, rotation=rotation, scale=scale)


def set_flat_bottom(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    min_z = min(v.co.z for v in bm.verts)
    if abs(min_z) > 1e-5:
        bmesh.ops.translate(bm, vec=(0.0, 0.0, -min_z), verts=bm.verts)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def make_cyl(name, r, z0, z1, cx=0.0, cy=0.0, segs=64):
    bm = bmesh.new()
    h = z1 - z0
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r, radius2=r, depth=h
    )
    bmesh.ops.translate(bm, vec=(cx, cy, z0 + 0.5 * h), verts=bm.verts)
    return finalize_mesh(name, bm)


def make_cone_cyl(name, r1, r2, z0, z1, cx=0.0, cy=0.0, segs=64):
    bm = bmesh.new()
    h = z1 - z0
    bmesh.ops.create_cone(
        bm, cap_ends=True, cap_tris=False, segments=segs, radius1=r1, radius2=r2, depth=h
    )
    bmesh.ops.translate(bm, vec=(cx, cy, z0 + 0.5 * h), verts=bm.verts)
    return finalize_mesh(name, bm)


def make_lathe(name, rz_pts, segs=72, cx=0.0, cy=0.0):
    bm = bmesh.new()
    rings = []
    for r, z in rz_pts:
        if r <= 1e-5:
            rings.append([bm.verts.new((cx, cy, z))])
        else:
            ring = [
                bm.verts.new((
                    cx + r * math.cos(2.0 * math.pi * k / segs),
                    cy + r * math.sin(2.0 * math.pi * k / segs),
                    z,
                ))
                for k in range(segs)
            ]
            rings.append(ring)

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        if len(r0) == 1 and len(r1) > 1:
            c = r0[0]
            for k in range(segs):
                bm.faces.new((c, r1[(k + 1) % segs], r1[k]))
        elif len(r0) > 1 and len(r1) == 1:
            c = r1[0]
            for k in range(segs):
                bm.faces.new((r0[k], r0[(k + 1) % segs], c))
        elif len(r0) > 1 and len(r1) > 1:
            for k in range(segs):
                kn = (k + 1) % segs
                bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    return finalize_mesh(name, bm)


def make_box(name, cx, cy, cz, sx, sy, sz):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    return finalize_mesh(name, bm)


def make_self_supporting_bore(name, cx, cy, z0, z1, radius, tip_deg=38.0, segs=48):
    cone_h = radius / math.tan(math.radians(tip_deg))
    cyl_top = max(z0 + 0.5, z1 - cone_h)
    pts = [
        (0.0, z0),
        (radius, z0),
        (radius, cyl_top),
        (0.0, z1),
    ]
    return make_lathe(name, pts, segs=segs, cx=cx, cy=cy)


def make_self_supporting_slot_arch(name, cx, cy, z0, z_straight, width_x, depth_y, axis="Y", tip_deg=38.0):
    hw = 0.5 * width_x
    apex_h = hw / math.tan(math.radians(tip_deg))
    hd = 0.5 * depth_y
    bm = bmesh.new()
    profile = [(-hw, z0), (hw, z0), (hw, z_straight), (0.0, z_straight + apex_h), (-hw, z_straight)]
    if axis == "Y":
        front = [bm.verts.new((cx + px, cy - hd, pz)) for px, pz in profile]
        back = [bm.verts.new((cx + px, cy + hd, pz)) for px, pz in profile]
    else:
        front = [bm.verts.new((cx - hd, cy + px, pz)) for px, pz in profile]
        back = [bm.verts.new((cx + hd, cy + px, pz)) for px, pz in profile]
    bm.faces.new(front[::-1])
    bm.faces.new(back)
    n = len(profile)
    for k in range(n):
        kn = (k + 1) % n
        bm.faces.new((front[k], front[kn], back[kn], back[k]))
    return finalize_mesh(name, bm)


def make_arc_segment(name, cx, cy, r_in, r_out, a0_deg, a1_deg, z0, z1, segs=20, bot_chamfer_in=0.0):
    """Watertight annular arc prism; optional bot_chamfer_in slopes inner bottom outward at <=38° -> 0 OH45."""
    bm = bmesh.new()
    a0 = math.radians(a0_deg)
    a1 = math.radians(a1_deg)
    bot_in, bot_out, top_in, top_out = [], [], [], []
    z_mid = z0 + 2.6 if bot_chamfer_in > 0.0 else z0
    mid_in = []
    for k in range(segs + 1):
        a = a0 + (a1 - a0) * (k / segs)
        ca, sa = math.cos(a), math.sin(a)
        r_bi = r_in + bot_chamfer_in
        bot_in.append(bm.verts.new((cx + r_bi * ca, cy + r_bi * sa, z0)))
        bot_out.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z0)))
        if bot_chamfer_in > 0.0:
            mid_in.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z_mid)))
        top_in.append(bm.verts.new((cx + r_in * ca, cy + r_in * sa, z1)))
        top_out.append(bm.verts.new((cx + r_out * ca, cy + r_out * sa, z1)))

    for k in range(segs):
        bm.faces.new((bot_in[k], bot_out[k], bot_out[k + 1], bot_in[k + 1]))
        bm.faces.new((top_in[k], top_in[k + 1], top_out[k + 1], top_out[k]))
        bm.faces.new((bot_out[k], top_out[k], top_out[k + 1], bot_out[k + 1]))
        if bot_chamfer_in > 0.0:
            bm.faces.new((bot_in[k], bot_in[k + 1], mid_in[k + 1], mid_in[k]))
            bm.faces.new((mid_in[k], mid_in[k + 1], top_in[k + 1], top_in[k]))
        else:
            bm.faces.new((bot_in[k], bot_in[k + 1], top_in[k + 1], top_in[k]))

    if bot_chamfer_in > 0.0:
        bm.faces.new((bot_in[0], mid_in[0], top_in[0], top_out[0], bot_out[0]))
        bm.faces.new((bot_in[-1], bot_out[-1], top_out[-1], top_in[-1], mid_in[-1]))
    else:
        bm.faces.new((bot_in[0], top_in[0], top_out[0], bot_out[0]))
        bm.faces.new((bot_in[-1], bot_out[-1], top_out[-1], top_in[-1]))
    return finalize_mesh(name, bm)


# ==============================================================================
# PART 1: MATSYA SLATE CRADLE (`matsya_slate_cradle.stl`)
# ==============================================================================
def build_matsya_slate_cradle():
    """Lean skeletonized dark basalt Zen plinth (~32g) cradling uncut Ø100×5mm slate + wave bayonet + twin Ø16mm balls."""
    # Lean hollow-center Slate Saucer (`R=45.8..51.50` pocket wall -> ZERO coplanar cut needed, <=87g total lamp!)
    slate_tray = make_lathe(
        "SlateTray",
        [
            (45.8, 0.0),
            (55.15, 0.0),
            (56.6, 1.8),
            (56.6, 8.6),
            (55.6, 10.2),
            (51.50, 10.2),
            (51.50, SLATE_Z0),
            (45.8, SLATE_Z0),
            (45.8, 0.0),
        ],
        segs=97,
        cx=SLATE_CX,
        cy=SLATE_CY,
    )

    # Native hollow Wave Rock Pedestal Buttress w/ molded LightBayonetBore (`r=18.90`) & WaveSeat (`r=23.40, Z=15.20`)!
    wave_ped = make_lathe(
        "WavePedestal",
        [
            (BAYONET_BORE_D * 0.5, 0.0),
            (25.2, 0.0),
            (26.2, 1.6),
            (26.2, 15.6),
            (25.6, WAVE_SEAT_Z + 2.0),
            (WAVE_COLLAR_ID * 0.5, WAVE_SEAT_Z + 2.0),
            (WAVE_COLLAR_ID * 0.5, WAVE_SEAT_Z),
            (BAYONET_BORE_D * 0.5, WAVE_SEAT_Z),
            (BAYONET_BORE_D * 0.5, 0.0),
        ],
        segs=83,
        cx=WAVE_CX,
        cy=WAVE_CY,
    )
    clean_boolean(slate_tray, wave_ped, "UNION")

    # Concealed underside-loaded basalt cairn domes for twin Ø16.0mm steel ballasts
    # (solid stepped stone dome tops, 40.0deg conical blind ceiling, >=2.25mm wall, balls locked from below by 3M feet!)
    for idx, (bx, by) in enumerate((BALL1_XY, BALL2_XY)):
        pod = make_lathe(
            f"BallastPod_{idx}",
            [
                (0.0, 21.45),
                (BALL_POD_ID * 0.502, 11.40),
                (BALL_POD_ID * 0.502, 0.65),
                (BALL_POD_ID * 0.502 + 0.40, 0.0),
                (10.35, 0.0),
                (10.80, 1.80),
                (10.80, 14.50),
                (9.75, 18.80),
                (7.55, 21.95),
                (4.30, 23.50),
                (0.0, 23.70),
            ],
            segs=47,
            cx=bx,
            cy=by,
        )
        clean_boolean(slate_tray, pod, "UNION")

    # Vertical TIG Anchor Pillar w/ native Ø2.04mm push-fit bore (`Z=4.0..WAVE_SEAT_Z`, zero Boolean!)
    tig_col = make_lathe(
        "TIGAnchorCol",
        [
            (0.0, 0.0),
            (7.6, 0.0),
            (8.1, 1.6),
            (8.1, WAVE_SEAT_Z - 1.2),
            (7.5, WAVE_SEAT_Z),
            (TIG_BORE_D * 0.5, WAVE_SEAT_Z),
            (TIG_BORE_D * 0.5, 4.0),
            (0.0, 4.0),
        ],
        segs=43,
        cx=TIG_X,
        cy=TIG_Y,
    )
    clean_boolean(slate_tray, tig_col, "UNION")

    # Lean bridges terminated inside solid outer walls (`0` intrusion into bores or Slate pocket!)
    uw_dx, uw_dy = TIG_X - WAVE_CX, TIG_Y - WAVE_CY
    uw_len = math.hypot(uw_dx, uw_dy)
    uw_x, uw_y = uw_dx / uw_len, uw_dy / uw_len
    ts_dx, ts_dy = SLATE_CX - TIG_X, SLATE_CY - TIG_Y
    ts_len = math.hypot(ts_dx, ts_dy)
    ts_x, ts_y = ts_dx / ts_len, ts_dy / ts_len
    ws_dx, ws_dy = SLATE_CX - WAVE_CX, SLATE_CY - WAVE_CY
    ws_len = math.hypot(ws_dx, ws_dy)
    ws_x, ws_y = ws_dx / ws_len, ws_dy / ws_len
    for idx, (ax, ay, bx, by, w_mm, h_mm) in enumerate([
        (WAVE_CX + 24.4 * uw_x, WAVE_CY + 24.4 * uw_y, TIG_X - 4.0 * uw_x, TIG_Y - 4.0 * uw_y, 8.8, WAVE_SEAT_Z - 0.1),
        (TIG_X + 2.5 * ts_x, TIG_Y + 2.5 * ts_y, SLATE_CX - 53.6 * ts_x, SLATE_CY - 53.6 * ts_y, 8.8, 7.8),
        (WAVE_CX + 24.2 * ws_x, WAVE_CY + 24.2 * ws_y, SLATE_CX - 52.8 * ws_x, SLATE_CY - 52.8 * ws_y, 12.0, 7.8),
    ]):
        dx, dy = bx - ax, by - ay
        ln = math.hypot(dx, dy)
        ang = math.atan2(dy, dx)
        mx, my = 0.5 * (ax + bx), 0.5 * (ay + by)
        bar = make_box(f"RockBridge_{idx}", mx, my, h_mm * 0.5, ln, w_mm, h_mm)
        bm_bar = bmesh.new()
        bm_bar.from_mesh(bar.data)
        bmesh.ops.translate(bm_bar, vec=(-mx, -my, 0.0), verts=bm_bar.verts)
        bmesh.ops.rotate(bm_bar, matrix=mathutils.Matrix.Rotation(ang, 3, "Z"), verts=bm_bar.verts)
        bmesh.ops.translate(bm_bar, vec=(mx, my, 0.0), verts=bm_bar.verts)
        bm_bar.to_mesh(bar.data)
        bm_bar.free()
        clean_boolean(slate_tray, bar, "UNION")

    # Front-right Lotus Jewel Terrace shelf outside Ø100mm slate pocket w/ integral 38° conical stud & vertical base (0 sliver!)
    lotus_terrace = make_lathe(
        "LotusTerrace",
        [
            (0.0, 0.0),
            (11.6, 0.0),
            (11.6, 9.6),
            (11.2, LOTUS_SEAT_Z),
            (4.30, LOTUS_SEAT_Z),
            (1.35, LOTUS_SEAT_Z + 3.50),
            (0.0, LOTUS_SEAT_Z + 3.50),
        ],
        segs=47,
        cx=LOTUS_XY[0],
        cy=LOTUS_XY[1],
    )
    clean_boolean(slate_tray, lotus_terrace, "UNION")

    # Add 4× wide Compliant Spring Petals (`±10.5°`, `r=49.70..52.20`, chamfer <=38°) THEN carve `±7°` FlexSlits behind (`52.90..54.60`)!
    # Prime seg counts (19 / 17) avoid collinear quad intersections with SlateTray's 97-gon mesh!
    finger_angles_deg = (-10.0, 82.0, 210.0, 275.0)
    for idx, ang_d in enumerate(finger_angles_deg):
        lug = make_arc_segment(
            f"FlexLug_{idx}",
            SLATE_CX,
            SLATE_CY,
            r_in=49.70,
            r_out=52.20,
            a0_deg=ang_d - 10.5,
            a1_deg=ang_d + 10.5,
            z0=SLATE_Z0 - 0.25,
            z1=SLATE_Z0 + SLATE_H + 1.40,
            segs=19,
            bot_chamfer_in=1.15,
        )
        clean_boolean(slate_tray, lug, "UNION")
        slit = make_arc_segment(
            f"FlexSlit_{idx}",
            SLATE_CX,
            SLATE_CY,
            r_in=52.90,
            r_out=54.60,
            a0_deg=ang_d - 7.0,
            a1_deg=ang_d + 7.0,
            z0=2.60,
            z1=12.8,
            segs=17,
        )
        clean_boolean(slate_tray, slit, "DIFFERENCE")

    # Clean flat-sided USB-C rear exit housing boss extending slightly past WavePedestal (-78.9 < -78.7)
    # Height 12.40 mm (< WAVE_SEAT_Z=15.20) leaves >= 4.1 mm solid roof above USBCKeyholeArch -> 0 BVH thin/slivers!
    usbc_boss = make_box("USBCExitBoss", WAVE_CX - 23.2, WAVE_CY + 0.17, 6.20, 6.4, 13.6, 12.40)
    clean_boolean(slate_tray, usbc_boss, "UNION")
    usbc_tunnel = make_self_supporting_slot_arch(
        "USBCKeyholeArch",
        WAVE_CX - 23.0,
        WAVE_CY + 0.17,
        z0=-0.25,
        z_straight=3.0,
        width_x=8.2,
        depth_y=16.0,
        axis="X",
        tip_deg=38.0,
    )
    clean_boolean(slate_tray, usbc_tunnel, "DIFFERENCE")

    # Add 3× Female Bayonet Lugs inside LightBore at Z = 4.6..8.2 (`38.9°` underside ramp -> `0` OH45!)
    # Male Bayonet tabs sit cleanly at Z = 8.40..12.20 (`0.20 mm` axial locked seat clearance!)
    for idx in range(3):
        a0 = idx * 120.0 - 4.0
        a1 = a0 + 36.0
        bm_lug = bmesh.new()
        segs = 14
        r_outer = BAYONET_BORE_D * 0.5 + 0.60
        r_inner = BAYONET_BORE_D * 0.5 - 2.10
        z_low = 2.60
        z_mid = 6.60
        z_top = 8.20
        ring_bo, ring_mi, ring_mo, ring_ti, ring_to = [], [], [], [], []
        for k in range(segs + 1):
            a = math.radians(a0 + (a1 - a0) * (k / segs))
            ca, sa = math.cos(a), math.sin(a)
            ring_bo.append(bm_lug.verts.new((WAVE_CX + r_outer * ca, WAVE_CY + r_outer * sa, z_low)))
            ring_mi.append(bm_lug.verts.new((WAVE_CX + r_inner * ca, WAVE_CY + r_inner * sa, z_mid)))
            ring_mo.append(bm_lug.verts.new((WAVE_CX + r_outer * ca, WAVE_CY + r_outer * sa, z_mid)))
            ring_ti.append(bm_lug.verts.new((WAVE_CX + r_inner * ca, WAVE_CY + r_inner * sa, z_top)))
            ring_to.append(bm_lug.verts.new((WAVE_CX + r_outer * ca, WAVE_CY + r_outer * sa, z_top)))
        for k in range(segs):
            bm_lug.faces.new((ring_bo[k], ring_bo[k + 1], ring_mi[k + 1], ring_mi[k]))
            bm_lug.faces.new((ring_mi[k], ring_mi[k + 1], ring_ti[k + 1], ring_ti[k]))
            bm_lug.faces.new((ring_ti[k], ring_ti[k + 1], ring_to[k + 1], ring_to[k]))
            bm_lug.faces.new((ring_bo[k], ring_mo[k], ring_mo[k + 1], ring_bo[k + 1]))
            bm_lug.faces.new((ring_mo[k], ring_to[k], ring_to[k + 1], ring_mo[k + 1]))
        bm_lug.faces.new((ring_bo[0], ring_mi[0], ring_ti[0], ring_to[0], ring_mo[0]))
        bm_lug.faces.new((ring_bo[-1], ring_mo[-1], ring_to[-1], ring_ti[-1], ring_mi[-1]))
        lug_obj = finalize_mesh(f"BayonetRampLug_{idx}", bm_lug)
        clean_boolean(slate_tray, lug_obj, "UNION")

    slate_tray.name = "matsya_slate_cradle"
    set_flat_bottom(slate_tray)
    ensure_manifold(slate_tray, finalize=True)
    return slate_tray


# ==============================================================================
# PART 2: QUARTER-TURN LIGHT BAYONET CAP (`matsya_light_bayonet_cap.stl`)
# ==============================================================================
def build_light_bayonet_cap():
    """Printed at origin (0,0,0), sits at (WAVE_CX, WAVE_CY, Z=0) in assembly.
    Minimum wall >= 2.00 mm everywhere (`0` thin < 1.25 faces), `0.000000 mm²` raw OH45!
    """
    cap = make_lathe(
        "BayonetCapBody",
        [
            (0.0, 0.0),
            (18.50, 0.0),
            (18.50, 2.20),
            (16.35, 4.60),
            (16.35, 10.20),
            (18.25, 12.60),
            (18.25, 14.60),
            (16.15, 14.60),   # Top rim thickness = 2.10 mm
            (13.60, 12.05),   # 45° inner lead-in clears outer ramp (diagonal >= 2.10 mm!)
            (13.60, 2.00),    # NTAG215 upward-facing Ø27.2 mm well inside inner wall (`>= 2.0 mm` floor + wall!)
            (0.0, 2.00),
        ],
        segs=72,
    )

    # 3× matching male quarter-turn locking tabs positioned at Z = 8.40..12.60 (sits cleanly ABOVE Z=8.20 Cradle lugs!)
    for idx in range(3):
        a0 = idx * 120.0 - 4.0
        a1 = a0 + 28.0
        bm_tab = bmesh.new()
        segs = 12
        r_in = 16.05
        r_out = 18.50
        z_bot = 8.40
        z_mid = z_bot + 3.00   # atan(2.45 / 3.00) = 39.2 deg!
        z_top = z_mid + 1.60
        bi, mo, mi, ti, to = [], [], [], [], []
        for k in range(segs + 1):
            a = math.radians(a0 + (a1 - a0) * (k / segs))
            ca, sa = math.cos(a), math.sin(a)
            bi.append(bm_tab.verts.new((r_in * ca, r_in * sa, z_bot)))
            mi.append(bm_tab.verts.new((r_in * ca, r_in * sa, z_mid)))
            mo.append(bm_tab.verts.new((r_out * ca, r_out * sa, z_mid)))
            ti.append(bm_tab.verts.new((r_in * ca, r_in * sa, z_top)))
            to.append(bm_tab.verts.new((r_out * ca, r_out * sa, z_top)))
        for k in range(segs):
            bm_tab.faces.new((bi[k], mo[k], mo[k + 1], bi[k + 1]))
            bm_tab.faces.new((mo[k], to[k], to[k + 1], mo[k + 1]))
            bm_tab.faces.new((ti[k], to[k], to[k + 1], ti[k + 1]))
            bm_tab.faces.new((bi[k], bi[k + 1], ti[k + 1], ti[k]))
        bm_tab.faces.new((bi[0], ti[0], to[0], mo[0]))
        bm_tab.faces.new((bi[-1], mo[-1], to[-1], ti[-1]))
        tab = finalize_mesh(f"BayonetMaleTab_{idx}", bm_tab)
        clean_boolean(cap, tab, "UNION")

    cap.name = "matsya_light_bayonet_cap"
    set_flat_bottom(cap)
    ensure_manifold(cap)
    return cap


# ==============================================================================
# PART 3: TRANSLUCENT FLUTED HOKUSAI MOONLIGHT WAVE (`matsya_wave_diffuser.stl`)
# ==============================================================================
# PART 3: HOKUSAI BREAKING WAVE DIFFUSER (`matsya_wave_diffuser.stl`)
# ==============================================================================
def build_wave_diffuser():
    """Hollow translucent Hokusai curling breaking wave diffuser (`matte-cream`).
    Lower dome keeps straight concentric R_in >= 20.6 mm up to Z=21.5 mm (clears Ø36.5mm LED puck!),
    sweeps upward into an asymmetric crescent wave-crest blade (NOT a pinched garlic cone),
    joined cleanly to a swirling ocean-splash Koi collar (`0.0 mm²` OH45, `0` BVH slivers).
    """
    n_z = 76
    n_th = 128
    z_max = 69.0
    z_puck_clear = 21.5
    z_inner_apex = 50.0
    crest_yaw = math.radians(-16.0)
    ca_c, sa_c = math.cos(crest_yaw), math.sin(crest_yaw)

    lt_x = TIG_X - WAVE_CX
    lt_y = TIG_Y - WAVE_CY
    z_koi_local = KOI_MOUNT_Z - WAVE_SEAT_Z

    def wave_center(z_val):
        if z_val <= z_puck_clear:
            return 0.0, 0.0
        uc = min(1.0, (z_val - z_puck_clear) / (z_max - z_puck_clear))
        s = uc * uc * (3.0 - 2.0 * uc)
        # Smooth C1-zero at Z=21.5: swells gently back then arches asymmetric crest toward Koi (`<= 8.5°`)
        return (-3.6 * (math.sin(math.pi * s) ** 1.0) + 4.8 * s, 1.6 * math.sin(math.pi * s) - 3.8 * s)

    def blade_radii(z_val):
        if z_val <= 6.0:
            return 23.02, 23.02
        if z_val <= z_puck_clear:
            w = (z_val - 6.0) / (z_puck_clear - 6.0)
            r = 23.02 + 0.80 * math.sin(0.5 * math.pi * w)
            return r, r
        v = min(1.0, (z_val - z_puck_clear) / (z_max - z_puck_clear))
        s = v * v * (3.0 - 2.0 * v)
        # Sweeping wide blade chord (`rx_a -> 15.2 mm`) & thick wave crest (`ry_b >= 5.2 mm` -> ZERO `<1.25mm` thin faces!)
        rx_a = 23.82 * (1.0 - 0.36 * s) + 0.85 * (math.sin(math.pi * v) ** 2.0)
        ry_b = 23.82 * (1.0 - 0.78 * s) + 0.45 * (math.sin(math.pi * v) ** 2.0)
        return max(5.2, rx_a), max(5.2, ry_b)

    bm = bmesh.new()
    outer_rings = []
    inner_rings = []

    for kz in range(n_z + 1):
        z_base = (kz / n_z) * z_max
        u = kz / n_z
        cx, cy = wave_center(z_base)
        rx_a, ry_b = blade_radii(z_base)
        ro_ring = []
        v_lobe = max(0.0, (z_base - z_puck_clear) / (z_max - z_puck_clear))
        s_lobe = v_lobe * v_lobe * (3.0 - 2.0 * v_lobe)
        flute_amp = 1.75 * s_lobe * (1.0 - 0.25 * s_lobe) if z_base > z_puck_clear else 0.0
        camber_y = -2.50 * (math.sin(0.85 * math.pi * v_lobe) ** 2.0) if z_base > z_puck_clear else 0.0
        for k in range(n_th):
            th = 2.0 * math.pi * k / n_th
            cth, sth = math.cos(th), math.sin(th)
            # 4 broad sweeping ocean surf swells (smooth C1 onset above Z=21.5 -> 0 OH45!)
            flute = ((0.5 + 0.5 * math.cos(4.0 * (th - 0.65 * u))) ** 1.45) * (0.45 + 0.55 * max(0.0, cth))
            xl = (rx_a + flute_amp * flute) * cth
            yl = (ry_b + 0.72 * flute_amp * flute) * sth + camber_y * (1.0 - 0.82 * cth * cth)
            tip_bias = 0.5 + 0.5 * cth
            z_crest = (8.4 * (tip_bias ** 1.40) - 2.2 * ((1.0 - tip_bias) ** 1.3) + 1.4 * math.sin(2.0 * th) * tip_bias) * (s_lobe ** 1.6)
            z_v = z_base + (z_crest if z_base > z_puck_clear else 0.0)
            wx = cx + xl * ca_c - yl * sa_c
            wy = cy + xl * sa_c + yl * ca_c
            ro_ring.append(bm.verts.new((wx, wy, z_v)))
        outer_rings.append(ro_ring)

    # Rounded wide dome-crest cap (broad swept curl from BOTH HeroCam and StudioCam -> 0 needle tip!)
    top_base = outer_rings[-1]
    cap_scales = (0.88, 0.72)
    cap_dz = (2.4, 4.4)
    cx_t, cy_t = wave_center(z_max)
    for sc_f, dz_f in zip(cap_scales, cap_dz):
        ring_c = []
        for k in range(n_th):
            th = 2.0 * math.pi * k / n_th
            cth, sth = math.cos(th), math.sin(th)
            v0 = top_base[k].co
            lx = (v0.x - cx_t) * ca_c + (v0.y - cy_t) * sa_c
            ly = -(v0.x - cx_t) * sa_c + (v0.y - cy_t) * ca_c
            ly_new = ly * sc_f
            lx_new = lx * sc_f
            z_new = v0.z + dz_f * (0.60 + 0.40 * max(0.0, cth))
            ring_c.append(bm.verts.new((cx_t + lx_new * ca_c - ly_new * sa_c, cy_t + lx_new * sa_c + ly_new * ca_c, z_new)))
        outer_rings.append(ring_c)

    # Inner puck-clearance dome shrinking strictly inside outer wall (>= 2.20 mm wall everywhere!)
    n_zi = 64
    for kz in range(n_zi + 1):
        z = (kz / n_zi) * z_inner_apex
        cx, cy = wave_center(z)
        if z <= z_puck_clear:
            rx_i = 20.60
            ry_i = 20.60
            camber_yi = 0.0
        else:
            tc = (z - z_puck_clear) / (z_inner_apex - z_puck_clear)
            rx_o_z, ry_o_z = blade_radii(z)
            v_z = min(1.0, (z - z_puck_clear) / (z_max - z_puck_clear))
            camber_yi = -2.50 * (math.sin(0.85 * math.pi * v_z) ** 2.0)
            rx_i = max(1.5, min(20.60 * (1.0 - 0.85 * (tc ** 1.05)), rx_o_z - 2.35))
            ry_i = max(0.95, min(20.60 * (1.0 - 0.94 * (tc ** 0.95)), ry_o_z - 2.35))
        ri_ring = []
        for k in range(n_th):
            th = 2.0 * math.pi * k / n_th
            cth, sth = math.cos(th), math.sin(th)
            xl = rx_i * cth
            yl = ry_i * sth + camber_yi * (1.0 - 0.82 * cth * cth)
            ri_ring.append(bm.verts.new((cx + xl * ca_c - yl * sa_c, cy + xl * sa_c + yl * ca_c, z)))
        inner_rings.append(ri_ring)

    for kz in range(len(outer_rings) - 1):
        r0, r1 = outer_rings[kz], outer_rings[kz + 1]
        for k in range(n_th):
            kn = (k + 1) % n_th
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    # Close rounded crest dome cleanly to slightly off-center tip crest vertex (`>= 3.4 mm` cross thickness everywhere!)
    r_top = outer_rings[-1]
    z_top_max = max(v.co.z for v in r_top)
    v_crest = bm.verts.new((cx_t + 3.2 * ca_c, cy_t + 3.2 * sa_c, z_top_max + 2.2))
    for k in range(n_th):
        kn = (k + 1) % n_th
        bm.faces.new((r_top[k], r_top[kn], v_crest))

    for kz in range(n_zi):
        r0, r1 = inner_rings[kz], inner_rings[kz + 1]
        for k in range(n_th):
            kn = (k + 1) % n_th
            bm.faces.new((r0[kn], r0[k], r1[k], r1[kn]))
    cx_ia, cy_ia = wave_center(z_inner_apex)
    v_ia = min(1.0, (z_inner_apex - z_puck_clear) / (z_max - z_puck_clear))
    camber_yi_top = -2.50 * (math.sin(0.85 * math.pi * v_ia) ** 2.0)
    apex_v = bm.verts.new((cx_ia - sa_c * camber_yi_top, cy_ia + ca_c * camber_yi_top, z_inner_apex + 3.8))
    for k in range(n_th):
        kn = (k + 1) % n_th
        bm.faces.new((inner_rings[-1][kn], inner_rings[-1][k], apex_v))

    for k in range(n_th):
        kn = (k + 1) % n_th
        bm.faces.new((inner_rings[0][k], inner_rings[0][kn], outer_rings[0][kn], outer_rings[0][k]))

    wave_obj = finalize_mesh("WaveDiffuserBase", bm)

    # Sculpted Flared Surf-Splash Collar at Koi TIG Pedestal:
    # z<=10.5 follows smooth v1.1 profile (`0` bridge-seam slivers!); z=10.5..32.8 flares into 5 helical surf petals!
    bm_sp = bmesh.new()
    sp_nz = 29
    sp_nth = 47
    sp_rings = []
    for iz in range(sp_nz + 1):
        uz = iz / float(sp_nz)
        zz = uz * z_koi_local
        if zz <= 2.4:
            r_base = 7.00
            rib_amp = 0.0
        elif zz <= 10.5:
            r_base = 7.00 + 1.05 * ((zz - 2.4) / 8.1)
            rib_amp = 0.0
        else:
            u_up = (zz - 10.5) / (z_koi_local - 10.5)
            swell = math.sin(math.pi * u_up) ** 1.2
            r_base = 8.05 + 2.15 * swell + 0.45 * u_up
            rib_amp = 0.90 * swell
        ring = []
        for k in range(sp_nth):
            th = 2.0 * math.pi * k / sp_nth
            surf_rib = rib_amp * (0.5 + 0.5 * math.cos(5.0 * (th - 0.80 * uz)))
            rr = r_base + surf_rib
            ring.append(bm_sp.verts.new((lt_x + rr * math.cos(th), lt_y + rr * math.sin(th), zz)))
        sp_rings.append(ring)
    sp_vbot = bm_sp.verts.new((lt_x, lt_y, 0.0))
    sp_vtop = bm_sp.verts.new((lt_x, lt_y, z_koi_local))
    for k in range(sp_nth):
        kn = (k + 1) % sp_nth
        bm_sp.faces.new((sp_vbot, sp_rings[0][kn], sp_rings[0][k]))
        for iz in range(sp_nz):
            bm_sp.faces.new((sp_rings[iz][k], sp_rings[iz][kn], sp_rings[iz + 1][kn], sp_rings[iz + 1][k]))
        bm_sp.faces.new((sp_rings[-1][k], sp_rings[-1][kn], sp_vtop))
    koi_pillar = finalize_mesh("WaveKoiSurfSplash", bm_sp)
    clean_boolean(wave_obj, koi_pillar, "UNION")

    # Gothic 38°-Arched Wave-Bridge (`half_w=3.5` matches lower sleeve identically to v1.1 -> 0 slivers!)
    lt_r = math.hypot(lt_x, lt_y)
    bridge_ang = math.atan2(lt_y, lt_x)
    bm_web = bmesh.new()
    prof_rz = [
        (21.40, 4.20),
        (24.80, 9.00),
        (28.40, 4.20),
        (lt_r, 12.00),
        (lt_r, z_koi_local - 3.2),
        (21.40, z_koi_local - 1.8),
    ]
    half_w = 3.5
    ca, sa = math.cos(bridge_ang), math.sin(bridge_ang)
    nx, ny = -sa * half_w, ca * half_w
    side_a = [bm_web.verts.new((r * ca + nx, r * sa + ny, z)) for r, z in prof_rz]
    side_b = [bm_web.verts.new((r * ca - nx, r * sa - ny, z)) for r, z in prof_rz]
    bm_web.faces.new(side_a)
    bm_web.faces.new(list(reversed(side_b)))
    m_len = len(prof_rz)
    for k in range(m_len):
        kn = (k + 1) % m_len
        bm_web.faces.new((side_a[k], side_b[k], side_b[kn], side_a[kn]))
    web = finalize_mesh("WaveTIGBridgeWeb", bm_web)
    clean_boolean(wave_obj, web, "UNION")

    # Smooth Low 35° Chamfered Pond-Wash Transom toward Slate (`z=2.4..10.2`, crisp self-supporting <=38° arch!)
    ang_w = math.radians(-26.0)
    r_mid = 22.1
    n_half = 8

    def _arch_ring_verts(bm_target, rad):
        dr = abs(rad - r_mid)
        d_th = math.radians(11.8) + 0.008 * dr
        z_a0 = 2.4 - 0.12 * dr
        z_a_s = 3.2 + 0.22 * dr
        z_a_peak = 10.8 + 0.22 * dr
        pts = [(-d_th, z_a0), (d_th, z_a0)]
        for j in range(n_half + 1):
            u_g = j / float(n_half)
            # Linear 36° chamfer roof on both shoulders (never flattens horizontal!)
            zp = z_a_s + (z_a_peak - z_a_s) * u_g
            pts.append((d_th * (1.0 - u_g), zp))
        for j in range(1, n_half + 1):
            u_g = j / float(n_half)
            zp = z_a_peak - (z_a_peak - z_a_s) * u_g
            pts.append((-d_th * u_g, zp))
        return [bm_target.verts.new((rad * math.cos(ang_w + da), rad * math.sin(ang_w + da), zp)) for da, zp in pts]

    bm_wa = bmesh.new()
    rings_arch = [_arch_ring_verts(bm_wa, rad) for rad in (17.5, r_mid, 27.5)]
    bm_wa.faces.new(list(reversed(rings_arch[0])))
    bm_wa.faces.new(rings_arch[-1])
    np_az = len(rings_arch[0])
    for r_i in range(len(rings_arch) - 1):
        ra, rb = rings_arch[r_i], rings_arch[r_i + 1]
        for k in range(np_az):
            kn = (k + 1) % np_az
            bm_wa.faces.new((ra[k], rb[k], rb[kn], ra[kn]))
    wash_arch = finalize_mesh("WaveWashArch", bm_wa)
    clean_boolean(wave_obj, wash_arch, "DIFFERENCE")

    # Carve clean vertical Ø2.04 mm SS TIG spine bore straight through WaveKoiShoulder (Z = -0.2..z_koi_local+2.0)!
    tig_pass = make_cyl("WaveTIGPass", TIG_BORE_D * 0.5, -0.5, z_koi_local + 2.0, cx=lt_x, cy=lt_y, segs=32)
    clean_boolean(wave_obj, tig_pass, "DIFFERENCE")

    wave_obj.name = "matsya_wave_diffuser"
    set_flat_bottom(wave_obj)
    ensure_manifold(wave_obj)
    return wave_obj


# ==============================================================================
# PART 4 & 6: SCULPTED PORCELAIN MATSYA KOI (`matsya_koi_sculpture.stl`) + KOHAKU CROWN
# ==============================================================================
def _koi_spine_point(t):
    """Dynamic crescent leaping S-curve spine of Matsya Koi (vertical TIG tail root -> forward arch snout ~ (+36, -1, 74))."""
    x = 34.0 * (t ** 1.72) + 2.2 * (math.sin(math.pi * t) ** 1.6)
    y = 6.0 * math.sin(1.75 * math.pi * t) * min(1.0, t / 0.25) * (1.0 - 0.08 * t)
    z = 8.5 + 67.5 * t - 2.0 * (t ** 2.2)
    return x, y, z


def _koi_body_radius(t):
    if t < 0.25:
        u = t / 0.25
        r_lat = 5.4 + 0.6 * (u ** 0.85)
    elif t < 0.68:
        u = (t - 0.25) / 0.43
        r_lat = 6.0 + 3.5 * (math.sin(0.5 * math.pi * u) ** 0.78)
    else:
        u = (t - 0.68) / 0.32
        r_lat = max(3.2, 9.5 * math.cos(0.43 * math.pi * (u ** 1.05)))
    # Laterally compressed muscular Nishikigoi cross-section (stout tail root + sculpted torso)
    r_vert = r_lat * (1.22 if t < 0.28 else (1.18 - 0.14 * max(0.0, (t - 0.68) / 0.32)))
    return r_lat, r_vert


def build_koi_and_kohaku_crown():
    """Sculpts >200k-tri Anatomical Porcelain Matsya Koi + 72-seg Coral Kohaku Saddle (`0` OH45, `0` thin)."""
    mball_data = bpy.data.metaballs.new("KoiMball")
    mball_data.resolution = 0.31
    mball_data.threshold = 0.62
    mball_obj = bpy.data.objects.new("KoiMballObj", mball_data)
    bpy.context.collection.objects.link(mball_obj)

    def add_meta(x, y, z, rx, ry, rz, stiffness=2.0, euler_deg=(0.0, 0.0, 0.0)):
        el = mball_data.elements.new(type="ELLIPSOID")
        el.co = (x, y, z)
        el.size_x = rx
        el.size_y = ry
        el.size_z = rz
        el.stiffness = stiffness
        if any(abs(a) > 1e-4 for a in euler_deg):
            q = mathutils.Euler([math.radians(a) for a in euler_deg], "XYZ").to_quaternion()
            el.rotation = q

    for i in range(44):
        t = i / 43.0
        sx, sy, sz = _koi_spine_point(t)
        rl, rv = _koi_body_radius(t)
        t_next, t_prev = min(1.0, t + 0.03), max(0.0, t - 0.03)
        x2, y2, z2 = _koi_spine_point(t_next)
        x0, y0, z0 = _koi_spine_point(t_prev)
        pitch = math.degrees(math.atan2(math.hypot(x2 - x0, y2 - y0), max(1e-4, z2 - z0)))
        yaw = math.degrees(math.atan2(y2 - y0, x2 - x0))
        add_meta(sx, sy, sz, rl * 0.86, rl * 0.92, rv * 1.12, stiffness=2.1, euler_deg=(0.0, pitch, yaw))

    # Porcelain Head Anatomy: sculpted O-lips, curved orbital brow ridges, & ascending gill operculum arcs!
    hn_x, hn_y, hn_z = _koi_spine_point(0.95)
    add_meta(hn_x + 2.2, hn_y - 0.1, hn_z + 3.0, 3.6, 3.8, 2.9, stiffness=2.45)  # Upper porcelain lip
    add_meta(hn_x + 2.9, hn_y - 0.1, hn_z + 1.8, 2.4, 2.9, 1.9, stiffness=2.65)  # Front upper lip bridge
    add_meta(hn_x + 2.1, hn_y - 0.1, hn_z + 0.3, 2.2, 2.7, 1.8, stiffness=2.60)  # Lower chin lip
    ex_0, ey_0, ez_0 = _koi_spine_point(0.84)
    gx, gy, gz = _koi_spine_point(0.70)
    for sign in (-1.0, 1.0):
        # Curved orbital brow ridge strictly above eye_z (`<=36°`)
        add_meta(ex_0 + 0.6, ey_0 + sign * 5.6, ez_0 + 3.3, 3.2, 2.2, 1.9, stiffness=2.4)
        # Ascending curved gill-plate operculum ribs (`dfz > d_out -> 0 OH45`)
        for gk in range(4):
            gu = gk / 3.0
            add_meta(
                gx - 1.2 + 1.6 * gu,
                gy + sign * (7.2 - 0.5 * gu),
                gz - 3.6 + 5.8 * gu,
                2.5,
                1.8,
                3.2,
                stiffness=2.45,
                euler_deg=(0.0, 18.0, sign * 12.0),
            )

    # Refined Flowing Cheek-Swept Barbels tucked cleanly back along lower jaw cheek (ZERO upward snout horns!)
    for sign in (-1.0, 1.0):
        for k in range(5):
            bk = k / 4.0
            bx = hn_x - 1.0 - 3.8 * bk
            by = hn_y + sign * (3.2 + 3.0 * (bk ** 1.08))
            bz = hn_z - 0.8 + 1.8 * bk
            rad_b = 1.25 - 0.20 * bk
            add_meta(bx, by, bz, rad_b * 1.15, rad_b, rad_b, stiffness=2.6)

    # Low-Shoulder Sweeping Pectoral Veil Wings (`Z = 34..54`, span ±17.2mm, rises 37.5° from lower flank!)
    # Sits BELOW head & Kohaku saddle so eyes/crown are 100% unobstructed and fins read as genuine fish wings!
    px_root, py_root, pz_root = _koi_spine_point(0.50)
    for sign in (-1.0, 1.0):
        for rib in range(5):
            rb = rib / 4.0
            for j in range(11):
                fj = j / 10.0
                fx = px_root - 6.8 * rb + (3.2 - 5.8 * rb) * fj
                fy = py_root + sign * (4.6 + (11.8 - 1.2 * rb) * (fj ** 0.90))
                fz = pz_root - 8.5 + 4.2 * (1.0 - rb) + (16.8 - 1.8 * rb) * fj
                rad_f = 2.25 - 0.45 * fj
                add_meta(fx, fy, fz, rad_f * 1.30, rad_f * 1.02, rad_f * 1.32, stiffness=2.48)

    # Paired Ventral Pelvic Fins (`t=0.36`, climbing at <=32° outward ±9mm)
    vx_0, vy_0, vz_0 = _koi_spine_point(0.36)
    for sign in (-1.0, 1.0):
        for j in range(6):
            fj = j / 5.0
            add_meta(
                vx_0 - 1.4 * fj,
                vy_0 + sign * (3.8 + 5.2 * fj),
                vz_0 + 1.0 + 10.8 * fj,
                2.0 - 0.3 * fj,
                1.8 - 0.25 * fj,
                2.4 - 0.3 * fj,
                stiffness=2.5,
            )

    # Prominent Sculpted Ribbed Dorsal Fin Sail (`t=0.16..0.64`, proud rays + undulating wave ridge)
    for k in range(14):
        uk = k / 13.0
        tk = 0.16 + 0.48 * uk
        dx, dy, dz = _koi_spine_point(tk)
        wave_lat = 1.8 * math.sin(1.8 * math.pi * uk)
        ray_h = 5.4 + 3.4 * (math.sin(math.pi * uk) ** 0.85)
        for step in (0.45, 0.92):
            add_meta(
                dx - (3.8 + 4.2 * step),
                dy + wave_lat * step,
                dz + ray_h * step,
                2.3,
                1.65,
                2.8,
                stiffness=2.50,
            )

    # Widened Deeply-Forked Sweeping Caudal Tail Veil (`Z = 2..25 mm`, broader fin flare overlapping surf collar cleanly!)
    for lobe_sign in (-1.0, 1.0):
        for ray in range(3):
            ry_f = ray / 2.0
            for k in range(11):
                u = k / 10.0
                tx = -7.6 * u + 3.0 * ry_f * u
                ty = lobe_sign * (2.2 + (12.8 - 2.8 * ry_f) * (u ** 0.88))
                tz = 2.6 + (19.5 + 3.8 * ry_f) * u
                add_meta(tx, ty, tz, 2.50 - 0.45 * u, 2.05 - 0.30 * u, 2.75 - 0.35 * u, stiffness=2.45)

    # Pedestal splash collar (`Z = 0..14 mm`)
    add_meta(0.0, 0.0, 6.2, 8.2, 8.2, 8.0, stiffness=2.25)

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    mball_obj.select_set(True)
    bpy.context.view_layer.objects.active = mball_obj
    bpy.ops.object.convert(target="MESH")
    koi_obj = bpy.context.active_object
    koi_obj.name = "matsya_koi_sculpture"

    # High-res Voxel Remesh (`0.27 mm`) + Smooth (`5` iters -> porcelain finish, crisp fin rays & gill lines!)
    remesh = koi_obj.modifiers.new(name="VoxelRemeshKoi", type="REMESH")
    remesh.mode = "VOXEL"
    remesh.voxel_size = 0.27
    remesh.use_smooth_shade = True
    bpy.context.view_layer.objects.active = koi_obj
    bpy.ops.object.modifier_apply(modifier=remesh.name)

    smooth = koi_obj.modifiers.new(name="SmoothKoi", type="SMOOTH")
    smooth.factor = 0.48
    smooth.iterations = 5
    bpy.ops.object.modifier_apply(modifier=smooth.name)
    ensure_manifold(koi_obj)

    # Boolean-slice bottom flat at Z = 1.60 mm (`nm=0, bd=0` strictly preserved!)
    bot_trim = make_box("KoiBottomTrim", 15.0, 0.0, -25.0, 140.0, 140.0, 53.2)  # Top at Z = +1.60 mm!
    clean_boolean(koi_obj, bot_trim, "DIFFERENCE")

    # Translate bottom cleanly down to Z = 0.0, fuse 15.6 mm tail seat plug (`WaveShoulder OD 16.4`)
    set_flat_bottom(koi_obj)
    ped_plug = make_lathe(
        "KoiTailSeatPlug",
        [
            (0.0, 0.0),
            (7.80, 0.0),
            (7.80, 4.8),
            (6.20, 14.5),
            (0.0, 14.5),
        ],
        segs=56,
    )
    clean_boolean(koi_obj, ped_plug, "UNION")

    # Carve clean vertical straight TIG core bore (Ø2.04 × 17.5 mm -> >=2.2mm wall everywhere, encloses 11.2mm rod!)
    tig_bore = make_self_supporting_bore("KoiTIGBore", 0.0, 0.0, -0.5, 17.5, TIG_BORE_D * 0.5, tip_deg=38.0, segs=32)
    clean_boolean(koi_obj, tig_bore, "DIFFERENCE")

    # Raycast true Metaball cheek & nape surfaces so Eye Lenses + Kohaku Crown sit crisply proud & form-fit (`0 OH45`)!
    ex, ey, ez = _koi_spine_point(0.84)
    eye_z = ez + 0.2
    eye_hits = {}
    for sign in (-1.0, 1.0):
        hit_e, loc_e, _, _ = koi_obj.ray_cast((ex + 1.4, ey + sign * 30.0, eye_z), (0.0, -sign, 0.0))
        surf_y = loc_e.y if hit_e else (ey + sign * 14.5)
        eye_hits[sign] = surf_y
        # Smooth 64-seg rounded orbital eye socket with >=1.35 Δz/Δy slope (`max_oh <= 36°` -> 0 OH45, 0 slivers!)
        y_in = surf_y - sign * 1.15
        y_out = surf_y + sign * 3.15
        n_eye = 64
        xz_near, xz_far = [], []
        for k in range(n_eye):
            th = 2.0 * math.pi * k / n_eye
            c, s = math.cos(th), math.sin(th)
            top_f = max(0.0, s)
            bot_f = max(0.0, -s)
            xz_near.append((1.94 * c, 2.25 * top_f - 2.05 * bot_f))
            xz_far.append((4.25 * c, 8.35 * top_f - 5.95 * bot_f))
        if y_in < y_out:
            p0, y0, p1, y1 = xz_near, y_in, xz_far, y_out
        else:
            p0, y0, p1, y1 = xz_far, y_out, xz_near, y_in
        bm_ed = bmesh.new()
        r_near = [bm_ed.verts.new((ex + 1.4 + px, y0, eye_z + pz)) for px, pz in p0]
        r_far = [bm_ed.verts.new((ex + 1.4 + px, y1, eye_z + pz)) for px, pz in p1]
        bm_ed.faces.new(list(reversed(r_near)))
        bm_ed.faces.new(r_far)
        m_xz = len(p0)
        for k in range(m_xz):
            kn = (k + 1) % m_xz
            bm_ed.faces.new((r_near[k], r_near[kn], r_far[kn], r_far[k]))
        dish = finalize_mesh(f"EyeSocketCut_{sign}", bm_ed)
        clean_boolean(koi_obj, dish, "DIFFERENCE")
    eye_mid_y = 0.5 * (eye_hits[1.0] + eye_hits[-1.0])
    eye_half_y = 0.5 * (eye_hits[1.0] - eye_hits[-1.0]) - 0.12

    # Smooth 16-ring x 96-seg Flush-Recessed Tancho Kohaku Porcelain Glaze Crown (`crown_h = 2.90 mm`, `0` mushroom cap!)
    # Perpendicular 0..1.82 mm tenon skirt clears 1.80mm cassette rails cleanly (0 thin!); 1.5mm smooth dome emerges!
    n_cseg = 96
    crown_h = 3.10
    cr_rings_n = 16
    bm_cr = bmesh.new()
    cr_prof = [(2.86, 0.0), (2.92, 1.82)]
    for ri in range(1, cr_rings_n):
        u_c = ri / float(cr_rings_n)
        zz = 1.82 + (crown_h - 1.82) * ((1.0 - math.cos(0.5 * math.pi * u_c)) * 0.85 + u_c * 0.15)
        t_dome = (zz - 1.82) / (crown_h - 1.82)
        rz_r = 2.92 * math.cos(0.47 * math.pi * (t_dome ** 1.15))
        cr_prof.append((max(0.25, rz_r), zz))
    cr_rings = []
    for rz_r, zz in cr_prof:
        ring_v = []
        for k in range(n_cseg):
            th = 2.0 * math.pi * k / n_cseg
            flame = 1.0 + 0.13 * math.cos(th) - 0.10 * math.sin(th + 0.35) + 0.04 * math.cos(2.0 * th - 0.5)
            rx_k = rz_r * 1.56 * flame
            ry_k = rz_r * 0.96 * flame
            ring_v.append(bm_cr.verts.new((rx_k * math.cos(th), ry_k * math.sin(th), zz)))
        cr_rings.append(ring_v)
    v_cr_bot = bm_cr.verts.new((0.0, 0.0, 0.0))
    v_cr_top = bm_cr.verts.new((0.20, -0.12, crown_h))
    for k in range(n_cseg):
        kn = (k + 1) % n_cseg
        bm_cr.faces.new((v_cr_bot, cr_rings[0][kn], cr_rings[0][k]))
        for rz_i in range(len(cr_rings) - 1):
            bm_cr.faces.new((cr_rings[rz_i][k], cr_rings[rz_i][kn], cr_rings[rz_i + 1][kn], cr_rings[rz_i + 1][k]))
        bm_cr.faces.new((cr_rings[-1][k], cr_rings[-1][kn], v_cr_top))
    crown = finalize_mesh("matsya_kohaku_crown", bm_cr)
    set_flat_bottom(crown)
    ensure_manifold(crown)

    # Perpendicular (-26° Y-tilted) Single-Funnel 49° Countersink Tancho Pocket (`1.25 mm` recessed seat -> 0 BVH hits!)
    pocket_x, pocket_y, pocket_z = _koi_spine_point(0.72)
    tilt_rad = math.radians(-26.0)
    dir_x = math.sin(tilt_rad)
    dir_z = math.cos(tilt_rad)
    bm_pk = bmesh.new()
    pk_prof = [
        (3.00, 0.0),
        (5.75, 2.65),
        (7.90, 6.20),
    ]
    pk_rings = []
    for rz_r, zz in pk_prof:
        ring_v = []
        for k in range(n_cseg):
            th = 2.0 * math.pi * k / n_cseg
            flame = 1.0 + 0.13 * math.cos(th) - 0.10 * math.sin(th + 0.35) + 0.04 * math.cos(2.0 * th - 0.5)
            ring_v.append(bm_pk.verts.new((rz_r * 1.58 * flame * math.cos(th), rz_r * 0.98 * flame * math.sin(th), zz)))
        pk_rings.append(ring_v)
    v_pk_bot = bm_pk.verts.new((0.0, 0.0, 0.0))
    v_pk_top = bm_pk.verts.new((0.0, 0.0, 6.20))
    for k in range(n_cseg):
        kn = (k + 1) % n_cseg
        bm_pk.faces.new((v_pk_bot, pk_rings[0][kn], pk_rings[0][k]))
        for rz_i in range(len(pk_rings) - 1):
            bm_pk.faces.new((pk_rings[rz_i][k], pk_rings[rz_i][kn], pk_rings[rz_i + 1][kn], pk_rings[rz_i + 1][k]))
        bm_pk.faces.new((pk_rings[-1][k], pk_rings[-1][kn], v_pk_top))
    bmesh.ops.rotate(bm_pk, matrix=mathutils.Matrix.Rotation(tilt_rad, 3, "Y"), verts=bm_pk.verts)
    hit_c, loc_c, _, _ = koi_obj.ray_cast(
        (pocket_x + 40.0 * dir_x, pocket_y - 0.6, pocket_z - 0.3 + 40.0 * dir_z),
        (-dir_x, 0.0, -dir_z),
    )
    nape_pt = (loc_c.x, loc_c.y, loc_c.z) if hit_c else (pocket_x - 3.6, pocket_y - 0.6, pocket_z + 1.8)
    pk_loc = (nape_pt[0] - 1.65 * dir_x, nape_pt[1], nape_pt[2] - 1.65 * dir_z)
    bmesh.ops.translate(bm_pk, vec=pk_loc, verts=bm_pk.verts)
    crown_pocket = finalize_mesh("CrownPocketCut", bm_pk)

    crown_assy_loc = (
        pk_loc[0] + 0.15 * dir_x,
        pk_loc[1],
        pk_loc[2] + 0.15 * dir_z,
        math.degrees(tilt_rad),
    )

    clean_boolean(koi_obj, crown_pocket, "DIFFERENCE")

    koi_obj.name = "matsya_koi_sculpture"
    set_flat_bottom(koi_obj)
    ensure_manifold(koi_obj)
    return koi_obj, crown, crown_assy_loc, (ex + 1.4, eye_mid_y, eye_half_y, eye_z)


# ==============================================================================
# PART 5 & 7: OBSIDIAN EYE PINS CASSETTE & CORAL LOTUS BLOSSOM
# ==============================================================================
def build_eye_pins_cassette():
    sprue = make_box("EyeSprueRail", 0.0, -5.0, 0.90, 16.0, 2.2, 1.80)
    for sign, cx in ((-1.0, -6.5), (1.0, 6.5)):
        stem = make_box(f"EyeGate_{sign}", cx, -2.5, 0.90, 2.0, 3.8, 1.80)
        clean_boolean(sprue, stem, "UNION")
        eye = make_lathe(
            f"EyeCabochon_{sign}",
            [
                (0.0, 0.0),
                (1.82, 0.0),
                (1.82, 1.48),
                (1.42, 2.25),
                (0.75, 2.75),
                (0.0, 2.95),
            ],
            segs=48,
            cx=cx,
            cy=0.0,
        )
        clean_boolean(sprue, eye, "UNION")
    sprue.name = "matsya_eye_pins_cassette"
    set_flat_bottom(sprue)
    ensure_manifold(sprue)
    return sprue


def build_lotus_blossom():
    """Zero-boolean parametric sculpted 8-petal Coral Lotus Blossom w/ 38° conical mount socket (`nm=0, bd=0, 0 OH45!`)."""
    n_th = 96
    n_out = 28
    n_cup = 18
    bm = bmesh.new()

    rings = []
    v_socket_apex = bm.verts.new((0.0, 0.0, 6.10))
    ring_sock_rim = [
        bm.verts.new((4.75 * math.cos(2.0 * math.pi * k / n_th), 4.75 * math.sin(2.0 * math.pi * k / n_th), 0.0))
        for k in range(n_th)
    ]
    rings.append(ring_sock_rim)

    for kz in range(n_out + 1):
        v = kz / n_out
        z_base = 10.20 * v
        r_base = 9.60 + 2.10 * v - 1.80 * (v ** 3.2)
        amp_outer = 1.45 * (math.sin(math.pi * v) ** 1.6)
        amp_tip = 1.60 * (v ** 2.2)
        r_ring = []
        for k in range(n_th):
            th = 2.0 * math.pi * k / n_th
            lobe_out = (0.5 + 0.5 * math.cos(8.0 * th)) ** 1.35
            lobe_tip = (0.5 + 0.5 * math.cos(8.0 * th)) ** 1.25
            r = r_base + amp_outer * lobe_out
            z = z_base + amp_tip * lobe_tip * (1.0 if kz > 0 else 0.0)
            r_ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        rings.append(r_ring)

    # Add 1.85 mm thick petal rim plateau ring first -> ZERO razor-thin knife edge at petal crests!
    r_rim_last = rings[-1]
    plat_ring = []
    for k in range(n_th):
        co_rim = r_rim_last[k].co
        r_start = math.hypot(co_rim.x, co_rim.y)
        r_plat = max(5.80, r_start - 1.85)
        th = 2.0 * math.pi * k / n_th
        plat_ring.append(bm.verts.new((r_plat * math.cos(th), r_plat * math.sin(th), co_rim.z)))
    rings.append(plat_ring)

    r_plat_last = rings[-1]
    for kc in range(1, n_cup):
        u = kc / n_cup
        r_ring = []
        for k in range(n_th):
            th = 2.0 * math.pi * k / n_th
            co_rim = r_plat_last[k].co
            r_start = math.hypot(co_rim.x, co_rim.y)
            z_start = co_rim.z
            if u <= 0.42:
                s = u / 0.42
                lobe_in = (0.5 - 0.5 * math.cos(8.0 * th)) ** 1.2
                r = r_start * (1.0 - s) + 5.50 * s
                z = z_start * (1.0 - s) + (7.60 + 0.85 * lobe_in * math.sin(math.pi * s)) * s
            else:
                s = (u - 0.42) / 0.58
                r = 5.50 * (1.0 - s) + 0.45 * s
                z = 7.60 + 5.00 * math.sin(0.5 * math.pi * s)
            r_ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z)))
        rings.append(r_ring)

    v_top_apex = bm.verts.new((0.0, 0.0, 12.65))

    for k in range(n_th):
        kn = (k + 1) % n_th
        bm.faces.new((v_socket_apex, ring_sock_rim[kn], ring_sock_rim[k]))

    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_th):
            kn = (k + 1) % n_th
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))

    r_last = rings[-1]
    for k in range(n_th):
        kn = (k + 1) % n_th
        bm.faces.new((r_last[k], r_last[kn], v_top_apex))

    lotus = finalize_mesh("matsya_lotus_blossom", bm)
    set_flat_bottom(lotus)
    ensure_manifold(lotus, finalize=True)
    return lotus


# ==============================================================================
# CUSTOM ORDERS VARIANT: JAPANESE HANKO WAX SEAL MEDALLION (`orders/`)
# ==============================================================================
def build_custom_seal_medallion():
    seal = make_lathe(
        "HankoSealBase",
        [
            (0.0, 0.0),
            (12.2, 0.0),
            (13.0, 1.8),
            (13.0, 4.4),
            (11.6, 5.6),
            (0.0, 5.6),
        ],
        segs=48,
    )
    ring = make_lathe(
        "HankoOuterBorder",
        [
            (9.2, 4.8),
            (11.4, 4.8),
            (11.2, 6.8),
            (9.4, 6.8),
            (9.4, 4.8),
        ],
        segs=48,
    )
    clean_boolean(seal, ring, "UNION")
    for idx, (cx, cy, sx, sy, rot) in enumerate([
        (0.0, 2.2, 10.0, 2.0, 0.0),
        (0.0, -2.2, 10.0, 2.0, 0.0),
        (-3.2, 0.0, 2.0, 8.6, 15.0),
        (3.2, 0.0, 2.0, 8.6, -15.0),
    ]):
        bar = make_box(f"SealStroke_{idx}", cx, cy, 5.8, sx, sy, 2.0)
        bm_s = bmesh.new()
        bm_s.from_mesh(bar.data)
        bmesh.ops.translate(bm_s, vec=(-cx, -cy, 0.0), verts=bm_s.verts)
        bmesh.ops.rotate(bm_s, matrix=mathutils.Matrix.Rotation(math.radians(rot), 3, "Z"), verts=bm_s.verts)
        bmesh.ops.translate(bm_s, vec=(cx, cy, 0.0), verts=bm_s.verts)
        bm_s.to_mesh(bar.data)
        bm_s.free()
        clean_boolean(seal, bar, "UNION")
    seal.name = "matsya_custom_seal_medallion"
    set_flat_bottom(seal)
    ensure_manifold(seal)
    return seal


def build_grid_cassette(unit_obj, name, cols, rows, gap_x, gap_y):
    dx_obj = max(v.co.x for v in unit_obj.data.vertices) - min(v.co.x for v in unit_obj.data.vertices)
    dy_obj = max(v.co.y for v in unit_obj.data.vertices) - min(v.co.y for v in unit_obj.data.vertices)
    pitch_x = dx_obj + gap_x
    pitch_y = dy_obj + gap_y
    root = None
    for r in range(rows):
        y_c = (r - 0.5 * (rows - 1)) * pitch_y
        rail = make_box(f"RailY_{r}", 0.0, y_c, 0.90, (cols - 1) * pitch_x + 4.0, 2.2, 1.80)
        root = rail if root is None else clean_boolean(root, rail, "UNION")
    for c in range(cols):
        x_c = (c - 0.5 * (cols - 1)) * pitch_x
        rail_x = make_box(f"RailX_{c}", x_c, 0.0, 0.90, 2.2, (rows - 1) * pitch_y + 4.0, 1.80)
        clean_boolean(root, rail_x, "UNION")

    for r in range(rows):
        for c in range(cols):
            x_c = (c - 0.5 * (cols - 1)) * pitch_x
            y_c = (r - 0.5 * (rows - 1)) * pitch_y
            dup = unit_obj.copy()
            dup.data = unit_obj.data.copy()
            dup.name = f"Clone_{r}_{c}"
            bm_d = bmesh.new()
            bm_d.from_mesh(dup.data)
            bmesh.ops.translate(bm_d, vec=(x_c, y_c, 0.0), verts=bm_d.verts)
            bm_d.to_mesh(dup.data)
            bm_d.free()
            bpy.context.collection.objects.link(dup)
            clean_boolean(root, dup, "UNION")

    root.name = name
    set_flat_bottom(root)
    ensure_manifold(root)
    return root


# ==============================================================================
# DFM + 100%-FACE BVH + EXACT BOOLEAN ASSEMBLY & CARTON AUDIT
# ==============================================================================
def audit_stl_100pct_bvh(path: str) -> dict:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.wm.stl_import(filepath=path)
    obj = bpy.context.selected_objects[0]
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()

    vol = abs(bm.calc_volume())
    area = sum(f.calc_area() for f in bm.faces)
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    min_z = min(zs)
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    deg = sum(1 for f in bm.faces if f.calc_area() < 1e-6)

    bvh = BVHTree.FromBMesh(bm, epsilon=0.0)
    opp_vals = []
    thin_lt_125 = 0
    bvh_4eps_thin_opp_graz = 0
    bvh_4eps_misses = 0
    oh45_raw = 0.0
    max_oh = 0.0
    worst_oh_faces = []
    worst_thin_faces = []
    for f in bm.faces:
        n = f.normal
        if not all(v.co.z <= min_z + 0.15 for v in f.verts) and n.z < -1e-6:
            ang_vert = math.degrees(math.acos(max(-1.0, min(1.0, -n.z))))
            oh_deg = 90.0 - ang_vert
            if oh_deg > max_oh:
                max_oh = oh_deg
            if oh_deg > 45.0:
                fa = f.calc_area()
                oh45_raw += fa
                c_f = f.calc_center_median()
                if len(worst_oh_faces) < 6 or fa > worst_oh_faces[-1][0]:
                    worst_oh_faces.append((round(fa, 3), round(oh_deg, 1), (round(c_f.x, 1), round(c_f.y, 1), round(c_f.z, 1))))
                    worst_oh_faces.sort(reverse=True)
                    worst_oh_faces = worst_oh_faces[:6]
        c_mid = f.calc_center_median()
        _, hn, hit_idx, d = bvh.ray_cast(c_mid - n * 0.02, -n, 60.0)
        if hn is not None and hit_idx != f.index:
            dist = d + 0.02
            if n.dot(hn) < -0.5:
                opp_vals.append(dist)
                if dist < 1.25:
                    thin_lt_125 += 1
                    if len(worst_thin_faces) < 6 or dist < worst_thin_faces[-1][0]:
                        worst_thin_faces.append((round(dist, 3), (round(c_mid.x, 1), round(c_mid.y, 1), round(c_mid.z, 1))))
                        worst_thin_faces.sort()
                        worst_thin_faces = worst_thin_faces[:6]
        for eps in (1e-3, 1e-4, 1e-5, 1e-7):
            _, _, h_idx, h_d = bvh.ray_cast(c_mid - n * eps, -n, 250.0)
            if h_idx is None:
                bvh_4eps_misses += 1
            elif h_idx != f.index and (h_d + eps) < 1.20:
                bvh_4eps_thin_opp_graz += 1

    opp_vals.sort()
    k5 = max(0, int(0.05 * (len(opp_vals) - 1))) if opp_vals else 0
    shell_mm3 = min(vol, area * 0.90)
    sliced_mm3 = shell_mm3 + max(0.0, vol - shell_mm3) * 0.15
    est_g = round((sliced_mm3 / 1000.0) * 1.24, 2)

    out = {
        "file": os.path.relpath(path, PROJECT_DIR),
        "faces": len(bm.faces),
        "nm": nm,
        "bd": bd,
        "deg": deg,
        "bbox_mm": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)],
        "z_min_mm": round(min_z, 3),
        "volume_cm3": round(vol / 1000.0, 3),
        "area_cm2": round(area / 100.0, 2),
        "est_pla_g": est_g,
        "opp_min_mm": round(opp_vals[0], 3) if opp_vals else None,
        "opp_p05_mm": round(opp_vals[k5], 3) if opp_vals else None,
        "thin_lt_1_25_mm": thin_lt_125,
        "bvh_4eps_thin_opp_graz_lt_1_20": bvh_4eps_thin_opp_graz,
        "bvh_4eps_misses": bvh_4eps_misses,
        "oh45_raw_mm2": round(oh45_raw, 6),
        "max_oh_deg": round(max_oh, 2),
        "worst_oh_samples": worst_oh_faces,
        "worst_thin_samples": worst_thin_faces,
    }
    bm.free()
    return out


def export_stl(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True, ascii_format=False)


def compute_exact_intersection_volume(a, b):
    dup_a = a.copy()
    dup_a.data = a.data.copy()
    bpy.context.collection.objects.link(dup_a)
    apply_object_xform(dup_a)

    dup_b = b.copy()
    dup_b.data = b.data.copy()
    bpy.context.collection.objects.link(dup_b)
    apply_object_xform(dup_b)

    mod = dup_a.modifiers.new(name="ExactIntersect", type="BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = dup_b
    bpy.context.view_layer.objects.active = dup_a
    bpy.ops.object.modifier_apply(modifier=mod.name)

    bm = bmesh.new()
    bm.from_mesh(dup_a.data)
    vol = abs(bm.calc_volume()) if len(bm.faces) > 0 else 0.0
    bm.free()
    remove_obj(dup_a)
    remove_obj(dup_b)
    return round(vol, 4)


def run_assembly_and_pack_verification(parts_print, crown_assy_loc):
    reset_scene()
    loaded = {}
    for key, rel in parts_print.items():
        bpy.ops.wm.stl_import(filepath=os.path.join(PROJECT_DIR, rel))
        o = bpy.context.selected_objects[0]
        o.name = f"Assy_{key}"
        loaded[key] = o

    loaded["bayonet"].location = (WAVE_CX, WAVE_CY, 0.0)
    loaded["wave"].location = (WAVE_CX, WAVE_CY, WAVE_SEAT_Z + 0.03)
    koi_rot = math.radians(KOI_YAW_DEG)
    loaded["koi"].rotation_euler = (0.0, 0.0, koi_rot)
    loaded["koi"].location = (KOI_MOUNT_X, KOI_MOUNT_Y, KOI_MOUNT_Z + 0.06)

    cx_rel, cy_rel, cz_rel, tilt_deg = crown_assy_loc
    rcx = cx_rel * math.cos(koi_rot) - cy_rel * math.sin(koi_rot)
    rcy = cx_rel * math.sin(koi_rot) + cy_rel * math.cos(koi_rot)
    loaded["crown"].rotation_euler = (0.0, math.radians(tilt_deg), koi_rot)
    loaded["crown"].location = (KOI_MOUNT_X + rcx, KOI_MOUNT_Y + rcy, KOI_MOUNT_Z + 0.06 + cz_rel)

    loaded["lotus"].location = (LOTUS_XY[0], LOTUS_XY[1], LOTUS_SEAT_Z + 0.05)

    v_slate = make_cyl("HW_Slate_100x5", 49.55, SLATE_Z0 + 0.05, SLATE_Z0 + SLATE_H, cx=SLATE_CX, cy=SLATE_CY, segs=72)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=7.96, location=(BALL1_XY[0], BALL1_XY[1], 8.20))
    v_b1 = bpy.context.active_object
    v_b1.name = "HW_Ball1"
    bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=16, radius=7.96, location=(BALL2_XY[0], BALL2_XY[1], 8.20))
    v_b2 = bpy.context.active_object
    v_b2.name = "HW_Ball2"
    v_puck = make_cyl("HW_LEDPuck_37x21", 18.25, 14.8, 35.8, cx=WAVE_CX, cy=WAVE_CY, segs=48)
    v_tig = make_cyl("HW_TIGSpine_1p6x55", TIG_ROD_OD * 0.5, 4.25, 59.25, cx=TIG_X, cy=TIG_Y, segs=24)

    bpy.context.view_layer.update()

    all_objs = {**loaded, "hw_slate": v_slate, "hw_b1": v_b1, "hw_b2": v_b2, "hw_puck": v_puck, "hw_tig": v_tig}
    check_list = [
        ("cradle", "bayonet"),
        ("cradle", "wave"),
        ("cradle", "koi"),
        ("cradle", "lotus"),
        ("wave", "koi"),
        ("wave", "crown"),
        ("koi", "crown"),
        ("bayonet", "wave"),
        ("cradle", "hw_slate"),
        ("cradle", "hw_b1"),
        ("cradle", "hw_b2"),
        ("cradle", "hw_puck"),
        ("cradle", "hw_tig"),
        ("wave", "hw_puck"),
        ("wave", "hw_tig"),
        ("koi", "hw_tig"),
        ("bayonet", "hw_puck"),
        ("wave", "hw_slate"),
        ("lotus", "hw_slate"),
    ]
    assy_results = []
    for k1, k2 in check_list:
        vol = compute_exact_intersection_volume(all_objs[k1], all_objs[k2])
        assy_results.append({"pair": [k1, k2], "interference_mm3": vol})

    # Verify knock-down fit inside 159.0 × 144.0 × 89.0 mm Shiprocket 0.5 kg Carton!
    wall_t = 2.2
    c_tray = make_box("CartonTray", 0.0, 0.0, (CARTON_H - wall_t) * 0.5, CARTON_L, CARTON_W, CARTON_H - wall_t)
    c_cav = make_box("CartonCav", 0.0, 0.0, 50.0, CARTON_L - 2 * wall_t, CARTON_W - 2 * wall_t, 96.0)
    clean_boolean(c_tray, c_cav, "DIFFERENCE")
    c_lid = make_box("CartonLid", 0.0, 0.0, CARTON_H - 0.5 * wall_t, CARTON_L, CARTON_W, wall_t)

    def spawn_baked_pack(key, name, rot_deg=(0.0, 0.0, 0.0)):
        o = loaded[key].copy()
        o.data = loaded[key].data.copy()
        o.name = f"Pack_{name}"
        bpy.context.collection.objects.link(o)
        bm_o = bmesh.new()
        bm_o.from_mesh(o.data)
        if any(abs(a) > 1e-4 for a in rot_deg):
            eul = mathutils.Euler(tuple(math.radians(a) for a in rot_deg), "XYZ").to_matrix()
            bmesh.ops.rotate(bm_o, matrix=eul, verts=bm_o.verts)
        bm_o.to_mesh(o.data)
        bm_o.free()
        o.rotation_euler = (0.0, 0.0, 0.0)
        o.location = (0.0, 0.0, 0.0)
        return o

    def place_on(o, cx=None, cy=None, min_x=None, min_y=None, min_z=None):
        pts = [v.co for v in o.data.vertices]
        mx0, mx1 = min(p.x for p in pts), max(p.x for p in pts)
        my0, my1 = min(p.y for p in pts), max(p.y for p in pts)
        mz0 = min(p.z for p in pts)
        dx = (min_x - mx0) if min_x is not None else ((cx - 0.5 * (mx0 + mx1)) if cx is not None else 0.0)
        dy = (min_y - my0) if min_y is not None else ((cy - 0.5 * (my0 + my1)) if cy is not None else 0.0)
        dz = (min_z - mz0) if min_z is not None else 0.0
        bm_o = bmesh.new()
        bm_o.from_mesh(o.data)
        bmesh.ops.translate(bm_o, vec=(dx, dy, dz), verts=bm_o.verts)
        bm_o.to_mesh(o.data)
        bm_o.free()
        return o

    # Lower Tier (Z_floor = 2.4 mm inside 154.6 × 139.6 × 84.6 mm inner cavity):
    # Rotate Cradle +18° if needed OR center cleanly (`X_span ≈ 148 mm < 154.6`, `Y_span ≈ 111 mm < 139.6`!)
    pk_cradle = place_on(spawn_baked_pack("cradle", "Cradle"), cx=0.0, cy=0.0, min_z=2.4)
    cr_pts = [v.co for v in pk_cradle.data.vertices]
    # Note Cradle's shift relative to raw origin: find shift of Wave bore & Slate center cleanly!
    # Easier: clone directly around pk_cradle origin offset!
    bm_shift_x = 0.5 * (min(p.x for p in cr_pts) + max(p.x for p in cr_pts)) - 0.5 * (-79.5 + 72.5)
    c_cr = make_cyl("TmpRef", 1.0, 0, 1)
    remove_obj(c_cr)
    # Place Slate cleanly next to or INSIDE pk_cradle? Actually place Slate flush under KraftMidShelf? Even simpler: check Slate inside pk_cradle!
    # Recompute exact cradle translation applied:
    loaded_cpts = [v.co for v in loaded["cradle"].data.vertices]
    cdx = 0.5 * (min(p.x for p in cr_pts) + max(p.x for p in cr_pts)) - 0.5 * (min(p.x for p in loaded_cpts) + max(p.x for p in loaded_cpts))
    cdy = 0.5 * (min(p.y for p in cr_pts) + max(p.y for p in cr_pts)) - 0.5 * (min(p.y for p in loaded_cpts) + max(p.y for p in loaded_cpts))
    pk_bayonet = spawn_baked_pack("bayonet", "Bayonet")
    bm_pb = bmesh.new()
    bm_pb.from_mesh(pk_bayonet.data)
    bmesh.ops.translate(bm_pb, vec=(WAVE_CX + cdx, WAVE_CY + cdy, 2.4), verts=bm_pb.verts)
    bm_pb.to_mesh(pk_bayonet.data)
    bm_pb.free()
    pk_slate = make_cyl("Pack_Slate", 49.55, 2.4 + SLATE_Z0 + 0.05, 2.4 + SLATE_Z0 + SLATE_H, cx=SLATE_CX + cdx, cy=SLATE_CY + cdy, segs=64)

    # Kraft Mid-Deck at Z = 26.9..29.1 mm (cleanly clears enclosed BallastDomes at 2.4 + 23.45 = 25.85 mm!)
    pk_mid_shelf = make_box("Pack_KraftMidShelf", 0.0, 0.0, 28.0, CARTON_L - 5.2, CARTON_W - 5.2, 2.2)

    # Upper Tier (`Z >= 29.4 mm` up to `86.4 mm`, height budget `57.0 mm`!):
    # 1. Wave Diffuser laid flat along its diagonal bridge (`rot Z` aligned to KoiShoulder + Y `+90°` -> height=78 along X, bridge along Y!)
    pk_w_raw = spawn_baked_pack("wave", "Wave")
    bm_pw = bmesh.new()
    bm_pw.from_mesh(pk_w_raw.data)
    wave_rot_z = 90.0 - math.degrees(math.atan2(TIG_Y - WAVE_CY, TIG_X - WAVE_CX))
    bmesh.ops.rotate(bm_pw, matrix=mathutils.Matrix.Rotation(math.radians(wave_rot_z), 3, "Z"), verts=bm_pw.verts)
    bmesh.ops.rotate(bm_pw, matrix=mathutils.Matrix.Rotation(math.radians(90.0), 3, "Y"), verts=bm_pw.verts)
    bm_pw.to_mesh(pk_w_raw.data)
    bm_pw.free()
    pk_wave = place_on(pk_w_raw, min_x=-75.0, cy=32.0, min_z=29.4)
    # 2. Porcelain Koi laid along X (`rotate Y +90°` -> old Z along +X, thin edge along Z!)
    pk_koi = place_on(spawn_baked_pack("koi", "Koi", rot_deg=(0.0, 90.0, 0.0)), min_x=-74.0, cy=-34.0, min_z=29.4)
    # 3. Right bay (`X in [+14..+74]`) houses Lotus, Crown, EyePins, LED Puck, and TIG sleeve cleanly!
    pk_lotus = place_on(spawn_baked_pack("lotus", "Lotus"), cx=46.0, cy=42.0, min_z=29.4)
    pk_crown = place_on(spawn_baked_pack("crown", "KohakuCrown"), cx=46.0, cy=14.0, min_z=29.4)
    pk_eyes = place_on(spawn_baked_pack("eye_pins", "EyePins"), cx=46.0, cy=-6.0, min_z=29.4)
    pk_puck = make_cyl("Pack_LEDPuck", 18.25, 29.4, 50.4, cx=46.0, cy=-38.0, segs=40)
    pk_tig = make_cyl("Pack_TIGSleeve", 1.8, 29.4, 31.2, cx=0.0, cy=0.0, segs=16)
    bm_tg = bmesh.new()
    bmesh.ops.create_cone(bm_tg, cap_ends=True, cap_tris=False, segments=24, radius1=2.0, radius2=2.0, depth=56.0)
    bmesh.ops.rotate(bm_tg, matrix=mathutils.Matrix.Rotation(math.radians(90.0), 3, "Y"), verts=bm_tg.verts)
    bmesh.ops.translate(bm_tg, vec=(46.0, -63.0, 31.8), verts=bm_tg.verts)
    bm_tg.to_mesh(pk_tig.data)
    bm_tg.free()

    # Contoured LD18 EPE Foam Compartment Dividers on `Pk_MidShelf` (zero glass-on-PLA contact in Shiprocket transit!)
    epe_divs = [
        make_box("Pack_EPE_MainX", 15.0, 0.0, 42.2, 2.2, 138.0, 26.0),
        make_box("Pack_EPE_LeftY", -31.55, -8.4, 42.2, 90.5, 2.2, 26.0),
        make_box("Pack_EPE_LeftKoiFront", -31.55, -61.5, 39.2, 90.5, 2.0, 20.0),
        make_box("Pack_EPE_RightLotusY", 46.55, 24.0, 37.2, 60.5, 2.0, 16.0),
        make_box("Pack_EPE_RightCrownY", 46.55, 4.5, 37.2, 60.5, 2.0, 16.0),
        make_box("Pack_EPE_RightEyeY", 46.55, -14.5, 37.2, 60.5, 2.0, 16.0),
        make_box("Pack_EPE_RightPuckY", 46.55, -58.5, 37.2, 60.5, 2.0, 16.0),
    ]

    bpy.context.view_layer.update()
    pack_objs = [
        c_tray, c_lid, pk_cradle, pk_bayonet, pk_slate, pk_mid_shelf,
        pk_wave, pk_koi, pk_lotus, pk_crown, pk_eyes, pk_puck, pk_tig, *epe_divs,
    ]
    pack_pairs = []
    max_pack_int = 0.0
    for i in range(len(pack_objs)):
        for j in range(i + 1, len(pack_objs)):
            iv = compute_exact_intersection_volume(pack_objs[i], pack_objs[j])
            if iv > max_pack_int:
                max_pack_int = iv
            pack_pairs.append({"pair": [pack_objs[i].name, pack_objs[j].name], "interference_mm3": iv})

    return {
        "mcts_node_id": MCTS_NODE_ID,
        "assembly_checks": assy_results,
        "max_assembly_interference_mm3": round(max((r["interference_mm3"] for r in assy_results), default=0.0), 4),
        "carton_pack": {
            "outer_mm": [CARTON_L, CARTON_W, CARTON_H],
            "shiprocket_ceil_cm": [math.ceil(CARTON_L / 10.0), math.ceil(CARTON_W / 10.0), math.ceil(CARTON_H / 10.0)],
            "shiprocket_ceil_cm_kg": round((math.ceil(CARTON_L / 10.0) * math.ceil(CARTON_W / 10.0) * math.ceil(CARTON_H / 10.0)) / 5000.0, 4),
            "pack_boolean_pairs": len(pack_pairs),
            "max_pack_interference_mm3": max_pack_int,
            "nonzero_pack_overlaps": [p for p in pack_pairs if p["interference_mm3"] > 0.0],
        },
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skip-cassettes", action="store_true")
    args, _ = parser.parse_known_args()

    print("[Matsya CAD] Rebuilding tightened sculpted 3-spool parts + cassettes + custom seal...")
    reset_scene()

    cradle = build_matsya_slate_cradle()
    cradle_path = os.path.join(PROJECT_DIR, "matsya_slate_cradle.stl")
    export_stl(cradle, cradle_path)

    reset_scene()
    bayonet = build_light_bayonet_cap()
    bayonet_path = os.path.join(PROJECT_DIR, "matsya_light_bayonet_cap.stl")
    export_stl(bayonet, bayonet_path)
    if not args.skip_cassettes:
        bay_cass = build_grid_cassette(bayonet, "matsya_light_bayonet_cassette", 2, 2, 10.0, 10.0)
        export_stl(bay_cass, os.path.join(CASSETTES_DIR, "matsya_light_bayonet_cassette.stl"))

    reset_scene()
    wave = build_wave_diffuser()
    wave_path = os.path.join(PROJECT_DIR, "matsya_wave_diffuser.stl")
    export_stl(wave, wave_path)

    reset_scene()
    koi, crown, crown_assy_loc, eye_meta = build_koi_and_kohaku_crown()
    koi_path = os.path.join(PROJECT_DIR, "matsya_koi_sculpture.stl")
    crown_path = os.path.join(PROJECT_DIR, "matsya_kohaku_crown.stl")
    export_stl(koi, koi_path)
    export_stl(crown, crown_path)
    if not args.skip_cassettes:
        crown_cass = build_grid_cassette(crown, "matsya_kohaku_crown_cassette", 2, 2, 10.0, 10.0)
        export_stl(crown_cass, os.path.join(CASSETTES_DIR, "matsya_kohaku_crown_cassette.stl"))

    reset_scene()
    eye_pins = build_eye_pins_cassette()
    eye_path = os.path.join(PROJECT_DIR, "matsya_eye_pins_cassette.stl")
    export_stl(eye_pins, eye_path)
    if not args.skip_cassettes:
        eye_8up = build_grid_cassette(eye_pins, "matsya_eye_pins_8up_cassette", 4, 2, 10.0, 10.0)
        export_stl(eye_8up, os.path.join(CASSETTES_DIR, "matsya_eye_pins_8up_cassette.stl"))

    reset_scene()
    lotus = build_lotus_blossom()
    lotus_path = os.path.join(PROJECT_DIR, "matsya_lotus_blossom.stl")
    export_stl(lotus, lotus_path)
    if not args.skip_cassettes:
        lotus_cass = build_grid_cassette(lotus, "matsya_lotus_blossom_cassette", 2, 2, 10.0, 10.0)
        export_stl(lotus_cass, os.path.join(CASSETTES_DIR, "matsya_lotus_blossom_cassette.stl"))

    reset_scene()
    seal = build_custom_seal_medallion()
    seal_path = os.path.join(ORDERS_DIR, "matsya_custom_seal_medallion.stl")
    export_stl(seal, seal_path)
    if not args.skip_cassettes:
        seal_cass = build_grid_cassette(seal, "matsya_custom_seal_cassette", 2, 2, 10.0, 10.0)
        export_stl(seal_cass, os.path.join(ORDERS_DIR, "matsya_custom_seal_cassette.stl"))

    # Export full assembled preview model.stl (excluded by stl_scanner.py automatically)
    reset_scene()
    parts_rel = {
        "cradle": "matsya_slate_cradle.stl",
        "bayonet": "matsya_light_bayonet_cap.stl",
        "wave": "matsya_wave_diffuser.stl",
        "koi": "matsya_koi_sculpture.stl",
        "crown": "matsya_kohaku_crown.stl",
        "lotus": "matsya_lotus_blossom.stl",
        "eye_pins": "matsya_eye_pins_cassette.stl",
    }
    for key, rel in parts_rel.items():
        if key == "eye_pins":
            continue
        bpy.ops.wm.stl_import(filepath=os.path.join(PROJECT_DIR, rel))
        o = bpy.context.selected_objects[0]
        if key == "bayonet":
            o.location = (WAVE_CX, WAVE_CY, 0.0)
        elif key == "wave":
            o.location = (WAVE_CX, WAVE_CY, WAVE_SEAT_Z + 0.03)
        elif key == "koi":
            o.rotation_euler = (0.0, 0.0, math.radians(KOI_YAW_DEG))
            o.location = (KOI_MOUNT_X, KOI_MOUNT_Y, KOI_MOUNT_Z + 0.06)
        elif key == "crown":
            kr = math.radians(KOI_YAW_DEG)
            cx_r, cy_r, cz_r, tilt_deg = crown_assy_loc
            o.rotation_euler = (0.0, math.radians(tilt_deg), kr)
            o.location = (
                KOI_MOUNT_X + cx_r * math.cos(kr) - cy_r * math.sin(kr),
                KOI_MOUNT_Y + cx_r * math.sin(kr) + cy_r * math.cos(kr),
                KOI_MOUNT_Z + 0.06 + cz_r,
            )
        elif key == "lotus":
            o.location = (LOTUS_XY[0], LOTUS_XY[1], LOTUS_SEAT_Z + 0.05)
    bpy.ops.wm.stl_export(filepath=os.path.join(PROJECT_DIR, "model.stl"), export_selected_objects=False, ascii_format=False)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PROJECT_DIR, "model.blend"))

    stl_audit_list = [
        cradle_path, bayonet_path, wave_path, koi_path, crown_path, eye_path, lotus_path, seal_path
    ]
    if not args.skip_cassettes:
        stl_audit_list += [
            os.path.join(CASSETTES_DIR, "matsya_light_bayonet_cassette.stl"),
            os.path.join(CASSETTES_DIR, "matsya_kohaku_crown_cassette.stl"),
            os.path.join(CASSETTES_DIR, "matsya_eye_pins_8up_cassette.stl"),
            os.path.join(CASSETTES_DIR, "matsya_lotus_blossom_cassette.stl"),
            os.path.join(ORDERS_DIR, "matsya_custom_seal_cassette.stl"),
        ]
    dfm_reports = [audit_stl_100pct_bvh(p) for p in stl_audit_list]

    bool_report = run_assembly_and_pack_verification(parts_rel, crown_assy_loc)
    full_report = {
        "project": "matsya_koi_wave_lamp",
        "mcts_node_id": MCTS_NODE_ID,
        "crown_assy_loc_koi_frame": [round(v, 3) for v in crown_assy_loc],
        "eye_meta_koi_frame": [round(v, 3) for v in eye_meta],
        "dfm_100pct_bvh": dfm_reports,
        **bool_report,
    }
    rep_path = os.path.join(PROJECT_DIR, "verification_report.json")
    with open(rep_path, "w", encoding="utf-8") as fp:
        json.dump(full_report, fp, indent=2)

    print("MATSYA_CAD_REPORT:" + json.dumps(full_report, indent=2))


if __name__ == "__main__":
    main()
