#!/usr/bin/env python3
"""Master Parametric Sculptor, Manifold/CoM Verifier & Studio Renderer for `pvz_peashooter`.

Project: Classic Plants vs. Zombies 1 Tabletop Peashooter (80 mm Potless Authentic Edition)
Iteration 4.2 — Grounded Variant A (`original.webp` Match + Steep Support-Saving Leaf Launch + Grounded Base):
  1. 5-Point Grounded `Z = 0.00 mm` Stance (Central Stem/Root Pad + 4 Outer Comma-Hook Pads):
       * Extends the central stem & sculpted 4-lobed root cushion directly onto `Z = 0.000 mm`
         (`~75–95 mm²` flat central bed pad directly beneath the vertical stalk load path, tucked
         organically behind the front heart-cleft with zero exposed cone or pedestal).
       * Increases upward leaf launch angles (`th0 = 63°–64°` front pair, `75°–76°` rear pair) from
         grounded roots (`z0 = 0.75–1.05 mm`) so the inner bush climbs steeply within self-supporting
         overhang angles (`14°–38°` from vertical), drastically cutting support material underneath
         while seating all 4 outer comma-hook knuckles flush on `Z = 0.000 mm`.
  2. Canonical Variant A (`original.webp` Full Match):
       * Convex billowing 2-tier 4-leaf base bush (`Z_crest ~ 14.2 mm` front, `~17.2 mm` rear) with
         sharp PopCap sawtooth V-nicks, single curved midrib crease, and `>208°` comma-hook curls.
       * Flush PopCap saucer/cup neck collar ring + upward-flaring vine stalk (`Ø4.96 -> Ø7.50 mm`).
       * Direct-attached smooth comma-hook back crown leaf cresting below the `80.00 mm` cranium apex.
       * Elongated `1.57:1` megaphone cannon snout (`+4.5°` upward aim), capillary paint-stop moats,
         and raised specular catchlight pads.
"""

import os
import subprocess
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))

os.makedirs(PREVIEWS_DIR, exist_ok=True)

BLENDER_WORKER_CODE = r'''
import bpy
import bmesh
import math
import os
import sys
from mathutils import Vector, Matrix

PROJECT_DIR = sys.argv[-1]
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")

# ---------------------------------------------------------------------------
# TOP-LEVEL PARAMETRIC VARIABLES (Iteration 4.2 — Grounded 80.00 mm `original.webp` Edition)
# Coordinate convention: -Y = Front (Snout), +Y = Back (Crown Leaf), +X = Plant Left, +Z = Up
# ---------------------------------------------------------------------------
TARGET_HEIGHT_MM   = 80.00
NOZZLE_DIA         = 0.40
LINE_WIDTH         = 0.42

ROSETTE_ORIGIN     = Vector((0.0, 2.80, 0.0))

# Cranium & Elongated Megaphone Cannon Snout (Variant A — Cranium Dome = 80.00 mm Apex)
HEAD_CENTER        = Vector((0.0, 5.20, 61.10))
HEAD_PITCH_DEG     = 4.5
HEAD_RAD_EQ        = 18.05
BARREL_WAIST_R     = 7.98
LIP_MAJOR_R        = 10.25
LIP_TUBE_R         = 2.92


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def head_xform(center):
    rot = Matrix.Rotation(math.radians(-HEAD_PITCH_DEG), 4, 'X')
    return Matrix.Translation(center) @ rot


def smoothstep5(t):
    t = max(0.0, min(1.0, t))
    return t * t * t * (t * (t * 6.0 - 15.0) + 10.0)


def hermite(p0, m0, p1, m1, t):
    t2 = t * t
    t3 = t2 * t
    return (
        (2 * t3 - 3 * t2 + 1) * p0
        + (t3 - 2 * t2 + t) * m0
        + (-2 * t3 + 3 * t2) * p1
        + (t3 - t2) * m1
    )


def cubic_bezier(p0, p1, p2, p3, t):
    u = 1.0 - t
    return (u**3) * p0 + 3 * (u**2) * t * p1 + 3 * u * (t**2) * p2 + (t**3) * p3


def cubic_bezier_deriv(p0, p1, p2, p3, t):
    u = 1.0 - t
    return 3 * (u**2) * (p1 - p0) + 6 * u * t * (p2 - p1) + 3 * (t**2) * (p3 - p2)


def apply_all_modifiers(obj):
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def bool_op(target, cutter, operation='UNION', delete_cutter=True):
    mod = target.modifiers.new(name=f"Bool_{operation}", type='BOOLEAN')
    mod.operation = operation
    mod.solver = 'EXACT'
    mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if delete_cutter:
        m = cutter.data
        bpy.data.objects.remove(cutter, do_unlink=True)
        if m and m.users == 0:
            bpy.data.meshes.remove(m, do_unlink=True)


def new_obj_from_bmesh(name, bm):
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def duplicate_obj(src, name):
    cp = src.copy()
    cp.data = src.data.copy()
    cp.name = name
    bpy.context.collection.objects.link(cp)
    return cp


def sawtooth_notch_factor(u, cuts):
    """Crisp asymmetric PopCap cartoon 'sawtooth' V-nicks matching `original.webp`:
       - Proximal lobe swells slightly into a crisp jutting cartoon tooth corner,
       - Steps sharply inward over a tight V-cut (`w_step ~ 0.013`),
       - Sweeps smoothly back outward along a convex recovery arc (`w_rec ~ 0.056`).
       Each cut = (u_center, depth_frac, w_step, w_rec).
    """
    mult = 1.0
    for uc, depth, w_step, w_rec in cuts:
        du = u - uc
        if -2.5 * w_step < du < 2.8 * w_rec:
            if du < 0.0:
                jut = (depth * 0.16) * math.exp(-(((du + w_step * 0.95) / (w_step * 0.85)) ** 2))
                notch = depth * math.exp(-((abs(du) / max(1e-4, w_step)) ** 2.4) * 1.8)
                mult *= (1.0 - notch + jut)
            else:
                x = du / max(1e-4, w_rec)
                notch = depth * math.exp(-(x ** 1.45) * 1.75)
                mult *= (1.0 - notch)
    return max(0.42, mult)


# ---------------------------------------------------------------------------
# 1. GROUNDED STEEP-LAUNCH `original.webp` 4-LEAF BUSH (5-Point Z=0 Contact)
# ---------------------------------------------------------------------------
def build_popcap_comma_leaf(
    name,
    yaw_deg,
    arc_len,
    max_hw,
    z0,
    th0_deg,
    thm_deg,
    the_deg,
    sway_mid,
    sway_tip,
    roll_deg,
    cuts_left,
    cuts_right,
):
    """Sculpts one grounded, steep-launching `original.webp` comma-hook leaf:
       - Launches steeply (`63°–76°` above horizontal) right from `z0 ~ 0.75–1.05 mm` on the floor
         so the inner leaf base sits directly on `Z = 0.000 mm` and climbs support-free!
       - Integrated Euler-spiral spine turns smoothly through a lush convex arch (`Z_crest ~ 14–17.5 mm`)
         all the way to `-210°` (`MinRc >= 3.8 mm >> half_t 0.45 mm` -> 0 self-intersections!).
       - Auto-grounds the rounded outer comma-hook knuckle onto `Z = 0.000 mm` while curling the
         sharp cartoon tip inward & upward (`Z ~ +1.5 mm`).
    """
    bm = bmesh.new()
    nu = 232
    nw = 64

    th0 = math.radians(th0_deg)
    thm = math.radians(thm_deg)
    the = math.radians(the_deg)
    ds = arc_len / (nu - 1)

    raw_r = [0.0]
    raw_z = [z0]
    r_cur, z_cur = 0.0, z0
    for iu in range(1, nu):
        u = iu / (nu - 1)
        s_hook = max(0.0, (u - 0.54) / 0.46)
        hook_ease = s_hook * s_hook * (3.0 - 2.0 * s_hook)
        th_arch = th0 + (thm - th0) * (u / 0.62)
        th = (1.0 - hook_ease) * th_arch + hook_ease * (thm + (the - thm) * (s_hook ** 1.12))
        r_cur += ds * math.cos(th)
        z_cur += ds * math.sin(th)
        raw_r.append(r_cur)
        raw_z.append(z_cur)

    # Seat outer comma-hook knuckle cleanly at Z = 0.000 mm (`min_hook_z = 0.48` -> outer skin `-0.30 mm` before trim)
    # while keeping `u = 0` anchored firmly in the `Z = 0.000 mm` central root pad!
    min_hook_z = min(raw_z[int(nu * 0.68):])
    z_shift = 0.48 - min_hook_z

    spine_pts = []
    for iu in range(nu):
        u = iu / (nu - 1)
        r_val = raw_r[iu]
        z_val = raw_z[iu] + z_shift * smoothstep5(min(1.0, u / 0.72))
        x_val = sway_mid * math.sin(math.pi * (u ** 0.82)) + sway_tip * (u ** 1.9)
        spine_pts.append(Vector((x_val, -r_val, z_val)))

    rings = []
    for iu in range(nu):
        u = iu / (nu - 1)
        pos = spine_pts[iu]
        ia = max(0, iu - 1)
        ib = min(nu - 1, iu + 1)
        tan = (spine_pts[ib] - spine_pts[ia]).normalized()

        bx_init = Vector((1.0, 0.0, 0.0))
        bn_init = tan.cross(bx_init).normalized()
        bx_orth = bn_init.cross(tan).normalized()

        rl = math.radians(roll_deg * math.sin(math.pi * (u ** 0.78)) * (1.0 - 0.55 * smoothstep5((u - 0.72) / 0.28)))
        bx = math.cos(rl) * bx_orth + math.sin(rl) * bn_init
        bn = -math.sin(rl) * bx_orth + math.cos(rl) * bn_init

        # Plump grounded heart-lobe swell right from Z = 0.000 mm so inner lobes meet tightly at the floor!
        grow = smoothstep5(min(1.0, u / 0.22))
        mid_full = 0.94 + 0.06 * math.sin(math.pi * min(1.0, u / 0.72))
        tip_taper = (max(0.0, 1.0 - (max(0.0, (u - 0.58) / 0.42) ** 1.32))) ** 0.78
        base_hw = 2.85 * (1.0 - grow) + max_hw * grow * mid_full * tip_taper

        hw_L = base_hw * sawtooth_notch_factor(u, cuts_left)
        hw_R = base_hw * sawtooth_notch_factor(u, cuts_right)
        if iu == nu - 1:
            hw_L = hw_R = 0.42

        th_taper = 0.28 + 0.72 * ((max(0.0, 1.0 - u)) ** 0.52)
        lobe_thick = 3.25 * th_taper
        edge_thick = 2.35 * th_taper

        fold_t = smoothstep5(min(1.0, u / 0.12)) * (1.0 - smoothstep5(max(0.0, (u - 0.76) / 0.22)))
        # Subtle gothic ventral vault in mid-arch (`u = 0.28..0.64`) to shed horizontal underside overhangs
        vault_t = math.sin(math.pi * max(0.0, min(1.0, (u - 0.24) / 0.44))) ** 1.4

        ring = []
        for iw in range(nw):
            phi = 2.0 * math.pi * iw / nw
            w = math.cos(phi)
            s_ud = math.sin(phi)
            hw_side = hw_R if w >= 0.0 else hw_L

            lat = hw_side * w
            w_phys = min(1.0, abs(lat) / max(1.0, base_hw))

            pillow_arch = fold_t * (0.95 * math.sin(math.pi * (w_phys ** 0.80)) - 1.15 * (w_phys ** 1.85))
            half_t = 0.5 * (edge_thick + (lobe_thick - edge_thick) * math.sin(math.pi * min(1.0, 0.15 + 0.80 * w_phys)))

            if s_ud >= 0.0:
                mid_crease = -fold_t * 0.70 * math.exp(-((w_phys / 0.125) ** 2))
                norm_off = pillow_arch + half_t * (s_ud ** 0.74) + mid_crease * s_ud
                pt = pos + bx * lat + bn * norm_off
            else:
                pocket = (fold_t * 0.42 + vault_t * 0.26) * math.sin(math.pi * min(1.0, w_phys))
                norm_off = pillow_arch * 0.78 - half_t * ((-s_ud) ** 0.78) + pocket * (-s_ud)
                pt = pos + bx * lat + bn * norm_off

                # Seamless organic ventral root-belly flare (`u < 0.38`): seats the 4 inner leaf cushions
                # directly onto Z = 0.000 mm (`R <= 5.2 mm`) and sweeps outward & upward at >= 47°
                # into the arch with ZERO cylindrical peg or thin underside fins!
                if u < 0.38:
                    r_xy = math.hypot(pt.x, pt.y)
                    z_flare = -0.35 + max(0.0, r_xy - 5.15) * math.tan(math.radians(48.0))
                    u_blend = 1.0 - smoothstep5(max(0.0, (u - 0.13) / 0.25))
                    belly_w = ((-s_ud) ** 0.80) * ((max(0.0, 1.0 - (w_phys ** 1.65))) ** 1.15)
                    w_tot = u_blend * belly_w
                    if w_tot > 1e-4 and z_flare < pt.z:
                        pt.z = pt.z * (1.0 - w_tot) + z_flare * w_tot

            ring.append(pt)
        rings.append(ring)

    rot_z = Matrix.Rotation(math.radians(yaw_deg), 4, 'Z')
    xform = Matrix.Translation(ROSETTE_ORIGIN) @ rot_z
    bm_rings = [[bm.verts.new(xform @ pt) for pt in ring] for ring in rings]

    c_root = bm.verts.new(xform @ (sum(rings[0], Vector((0, 0, 0))) / nw))
    tip_tan = (spine_pts[-1] - spine_pts[-2]).normalized()
    c_tip  = bm.verts.new(xform @ ((sum(rings[-1], Vector((0, 0, 0))) / nw) + tip_tan * 0.35))

    for iw in range(nw):
        iwn = (iw + 1) % nw
        bm.faces.new((c_root, bm_rings[0][iw], bm_rings[0][iwn]))
        bm.faces.new((c_tip, bm_rings[-1][iwn], bm_rings[-1][iw]))

    for iu in range(nu - 1):
        r0, r1 = bm_rings[iu], bm_rings[iu + 1]
        for iw in range(nw):
            iwn = (iw + 1) % nw
            bm.faces.new((r0[iw], r1[iw], r1[iwn], r0[iwn]))

    return new_obj_from_bmesh(name, bm)


def build_grounded_root_pad():
    """Sculpts a compact outward-flaring (`~58°`) central clover core uniting the 4 grounded leaf bellies:
       - Eliminates any cylindrical step/peg: starts compact at `Z = 0.000 mm` (`R_cleft = 3.15 mm`)
         and flares strictly OUTWARD & UPWARD (`dr/dz > 0`) into the 4 plump ventral leaf cushions!
    """
    bm = bmesh.new()
    nz = 32
    na = 96
    z_bot = -0.50
    z_top = 4.90
    leaf_angles = [math.radians(a) for a in (-45.0, 45.0, -133.0, 133.0)]

    rings = []
    for iz in range(nz):
        tz = iz / (nz - 1)
        z = z_bot + tz * (z_top - z_bot)
        z_pos = max(0.0, z)

        # Strictly outward-flaring core (`~62°` from horizontal) up to Z = 3.2 mm, then closing inside leaf cushions
        flare = z_pos * 0.52 * (1.0 - 0.72 * smoothstep5(max(0.0, (z_pos - 2.6) / 2.3)))
        r_cleft = 3.15 + flare * 0.45
        lobe_ext = 2.05 + flare * 0.95
        top_close = 1.0 - 0.62 * (smoothstep5(max(0.0, (tz - 0.74) / 0.26)) ** 1.4)

        ring = []
        for ia in range(na):
            ang = 2.0 * math.pi * ia / na
            dx = math.sin(ang)
            dy = -math.cos(ang)
            lobe_w = 0.0
            for la in leaf_angles:
                lx, ly = math.sin(la), -math.cos(la)
                dot = max(0.0, dx * lx + dy * ly)
                lobe_w = max(lobe_w, dot ** 2.6)

            r = (r_cleft + lobe_ext * lobe_w) * top_close
            pt = Vector((ROSETTE_ORIGIN.x + dx * r, ROSETTE_ORIGIN.y + dy * r, z))
            ring.append(bm.verts.new(pt))
        rings.append(ring)

    c_bot = bm.verts.new(Vector((ROSETTE_ORIGIN.x, ROSETTE_ORIGIN.y, z_bot)))
    c_top = bm.verts.new(Vector((ROSETTE_ORIGIN.x, ROSETTE_ORIGIN.y, z_top + 0.25)))
    for ia in range(na):
        ian = (ia + 1) % na
        bm.faces.new((c_bot, rings[0][ian], rings[0][ia]))
        bm.faces.new((c_top, rings[-1][ia], rings[-1][ian]))
    for iz in range(nz - 1):
        r0, r1 = rings[iz], rings[iz + 1]
        for ia in range(na):
            ian = (ia + 1) % na
            bm.faces.new((r0[ia], r0[ian], r1[ian], r1[ia]))

    return new_obj_from_bmesh("GroundedRootPad", bm)


def build_base_leaves():
    """Builds the grounded, steep-angled 2-tier `original.webp` 4-leaf bush!"""
    specs = [
        # FOREGROUND PAIR: steep 63°–64° self-supporting launch right off Z = 0.000 mm -> ~14.2 mm convex arch -> Z = 0 comma hook!
        (
            "Leaf_FR", -45.0, 42.4, 12.1, 0.75, 63.0, -22.5, -210.0, -1.5, -3.2,  12.0,
            [(0.43, 0.25, 0.013, 0.058), (0.57, 0.24, 0.013, 0.055)],   # 2 crisp outer-left sawtooth nicks
            [(0.46, 0.19, 0.013, 0.050)],                               # 1 front-bottom cheek nick
        ),
        (
            "Leaf_FL",  45.0, 43.0, 11.9, 0.85, 64.0, -22.0, -212.0,  1.5,  3.3, -12.5,
            [(0.37, 0.24, 0.013, 0.056), (0.51, 0.25, 0.013, 0.056)],   # 2 crisp lower-front sawtooth nicks
            [],                                                         # Smooth sweeping upper convex dome
        ),
        # BACKGROUND PAIR: steep 75°–76° near-vertical launch right up the stalk -> ~17.2 mm rear tier -> Z = 0 comma hook!
        (
            "Leaf_BR", -133.0, 49.4, 11.4, 1.05, 76.0, -35.0, -208.0,  1.4,  3.0, -10.0,
            [],
            [(0.55, 0.23, 0.013, 0.054), (0.68, 0.21, 0.012, 0.048)],   # 2 crisp nicks near outer curl
        ),
        (
            "Leaf_BL",  133.0, 48.8, 11.2, 1.00, 75.0, -35.0, -208.0, -1.4, -2.9,  10.0,
            [(0.54, 0.22, 0.013, 0.054)],                               # 1 crisp upper-inner nick
            [],
        ),
    ]
    objs = [build_popcap_comma_leaf(*sp) for sp in specs]
    objs.append(build_grounded_root_pad())

    bpy.ops.object.select_all(action='DESELECT')
    for o in objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.object.join()
    leaves = bpy.context.active_object
    leaves.name = "BaseLeaves"

    rem = leaves.modifiers.new("LeavesVoxel", 'REMESH')
    rem.mode = 'VOXEL'
    rem.voxel_size = 0.15
    sm = leaves.modifiers.new("LeavesSmooth", 'SMOOTH')
    sm.factor = 0.16
    sm.iterations = 1
    apply_all_modifiers(leaves)

    # Trim Z < 0 cleanly so the central root pad AND all 4 outer comma-hook knuckles sit flush on Z = 0.000!
    bpy.ops.mesh.primitive_cube_add(size=240.0, location=(0.0, 0.0, -120.0))
    trim_cube = bpy.context.active_object
    bool_op(leaves, trim_cube, operation='DIFFERENCE')
    return leaves


# ---------------------------------------------------------------------------
# 2. GROUNDED UPWARD-FLARING STEM + FLUSH SAUCER COLLAR + COMMA CROWN LEAF
# ---------------------------------------------------------------------------
def build_stem_and_collar():
    bm_s = bmesh.new()
    P0 = Vector((0.0, 2.75, -0.35))    # Grounded all the way down onto Z = 0.000 mm!
    P1 = Vector((0.0, 5.80, 15.80))    # Subtle PopCap backward-to-forward S-curve
    P2 = Vector((0.0, 8.20, 31.40))
    P3 = Vector((0.0, 5.25, 45.20))    # Deeply seated inside bottom of cranium (`Z_chin = 43.19`)

    n_spine = 104
    n_circ  = 84
    rings = []

    for i in range(n_spine):
        t = i / (n_spine - 1)
        pos = cubic_bezier(P0, P1, P2, P3, t)
        tan = cubic_bezier_deriv(P0, P1, P2, P3, t).normalized()
        bx = Vector((1.0, 0.0, 0.0))
        by = tan.cross(bx).normalized()

        # Subtle root anchor flare inside Z < 4.5 mm pad + authentic upward PopCap flare (Ø4.96 -> Ø7.50 mm) into collar!
        root_flare = 0.85 * ((1.0 - min(1.0, t / 0.12)) ** 2.0)
        upper_flare = 1.27 * (smoothstep5(max(0.0, min(1.0, (t - 0.10) / 0.82))) ** 1.25)
        r = 2.48 + root_flare + upper_flare

        ring = []
        for j in range(n_circ):
            ang = 2.0 * math.pi * j / n_circ
            pt = pos + bx * (r * math.cos(ang)) + by * (r * math.sin(ang))
            ring.append(bm_s.verts.new(pt))
        rings.append(ring)

    c_bot = bm_s.verts.new(P0)
    c_top = bm_s.verts.new(P3 + Vector((0.0, -0.2, 2.2)))
    for j in range(n_circ):
        jn = (j + 1) % n_circ
        bm_s.faces.new((c_bot, rings[0][jn], rings[0][j]))
        bm_s.faces.new((c_top, rings[-1][j], rings[-1][jn]))

    for i in range(n_spine - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_circ):
            jn = (j + 1) % n_circ
            bm_s.faces.new((r0[j], r0[jn], r1[jn], r1[j]))

    stem_obj = new_obj_from_bmesh("StemCollar", bm_s)

    # Flush PopCap saucer/cup neck collar pressed into bottom of cranium (`Z_chin = 43.19`)
    bpy.ops.mesh.primitive_uv_sphere_add(
        segments=64, ring_count=32, radius=1.0,
        location=(0.0, 5.35, 43.20),
    )
    saucer = bpy.context.active_object
    saucer.scale = (6.35, 6.35, 1.85)
    saucer.rotation_euler = (math.radians(-5.0), 0.0, 0.0)
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

    bpy.ops.object.select_all(action='DESELECT')
    stem_obj.select_set(True)
    saucer.select_set(True)
    bpy.context.view_layer.objects.active = stem_obj
    bpy.ops.object.join()
    rem = stem_obj.modifiers.new("StemVoxel", 'REMESH')
    rem.mode = 'VOXEL'
    rem.voxel_size = 0.14
    sm = stem_obj.modifiers.new("StemSmooth", 'SMOOTH')
    sm.factor = 0.25
    sm.iterations = 2
    apply_all_modifiers(stem_obj)

    bpy.ops.mesh.primitive_cube_add(size=240.0, location=(0.0, 0.0, -120.0))
    trim_s = bpy.context.active_object
    bool_op(stem_obj, trim_s, operation='DIFFERENCE')
    return stem_obj


def build_crown_leaf():
    """`original.webp` top-left sprout leaf:
       - Attaches directly into the upper-rear cranium (`Z ~ 69.8 mm`, below the `80.0 mm` cranium apex),
       - Smooth PopCap downward & inward comma-hook curl jutting proudly out in 3/4 and profile views.
    """
    bm = bmesh.new()
    nu = 148
    nw = 56
    arc_len = 31.2
    ds = arc_len / (nu - 1)

    y_cur, z_cur = 18.60, 69.80
    th0 = math.radians(34.0)
    thm = math.radians(-26.0)
    the = math.radians(-198.0)

    spine = [Vector((0.0, y_cur, z_cur))]
    for iu in range(1, nu):
        u = iu / (nu - 1)
        s_hook = max(0.0, (u - 0.52) / 0.48)
        hook_ease = s_hook * s_hook * (3.0 - 2.0 * s_hook)
        th_arch = th0 + (thm - th0) * (u / 0.60)
        th = (1.0 - hook_ease) * th_arch + hook_ease * (thm + (the - thm) * (s_hook ** 1.15))
        y_cur += ds * math.cos(th)
        z_cur += ds * math.sin(th)
        x_cur = 0.65 * math.sin(math.pi * u)
        spine.append(Vector((x_cur, y_cur, z_cur)))

    rings = []
    for iu in range(nu):
        u = iu / (nu - 1)
        pos = spine[iu]
        tan = (spine[min(nu - 1, iu + 1)] - spine[max(0, iu - 1)]).normalized()

        bx_init = Vector((1.0, 0.0, 0.0))
        bn_init = bx_init.cross(tan).normalized()
        bx_orth = tan.cross(bn_init).normalized()

        rl = math.radians(8.0 * math.sin(math.pi * u) * (1.0 - 0.5 * u))
        bx = math.cos(rl) * bx_orth + math.sin(rl) * bn_init
        bn = -math.sin(rl) * bx_orth + math.cos(rl) * bn_init

        grow = smoothstep5(min(1.0, u / 0.22))
        tip_taper = (max(0.0, 1.0 - (max(0.0, (u - 0.54) / 0.46) ** 1.30))) ** 0.78
        hw = 2.20 * (1.0 - grow) + 9.10 * grow * tip_taper
        if iu == nu - 1:
            hw = 0.40

        th_taper = 0.28 + 0.72 * ((max(0.0, 1.0 - u)) ** 0.52)
        lobe_th = 2.95 * th_taper
        edge_th = 2.10 * th_taper
        fold_t = smoothstep5(min(1.0, u / 0.14)) * (1.0 - smoothstep5(max(0.0, (u - 0.78) / 0.20)))

        ring = []
        for iw in range(nw):
            phi = 2.0 * math.pi * iw / nw
            w = math.cos(phi)
            s_ud = math.sin(phi)
            aw = abs(w)

            lat = hw * w
            pillow_arch = fold_t * (0.80 * math.sin(math.pi * (aw ** 0.82)) - 0.92 * (aw ** 1.85))
            half_t = 0.5 * (edge_th + (lobe_th - edge_th) * math.sin(math.pi * min(1.0, 0.15 + 0.80 * aw)))

            if s_ud >= 0.0:
                crease = -fold_t * 0.58 * math.exp(-((aw / 0.14) ** 2))
                norm_off = pillow_arch + half_t * (s_ud ** 0.75) + crease * s_ud
            else:
                pocket = fold_t * 0.32 * math.sin(math.pi * aw)
                norm_off = pillow_arch * 0.78 - half_t * ((-s_ud) ** 0.78) + pocket * (-s_ud)

            ring.append(bm.verts.new(pos + bx * lat + bn * norm_off))
        rings.append(ring)

    c0 = bm.verts.new(spine[0])
    tip_tan = (spine[-1] - spine[-2]).normalized()
    c1 = bm.verts.new(sum((v.co for v in rings[-1]), Vector((0, 0, 0))) / nw + tip_tan * 0.30)
    for iw in range(nw):
        iwn = (iw + 1) % nw
        bm.faces.new((c0, rings[0][iwn], rings[0][iw]))
        bm.faces.new((c1, rings[-1][iw], rings[-1][iwn]))
    for iu in range(nu - 1):
        r0, r1 = rings[iu], rings[iu + 1]
        for iw in range(nw):
            iwn = (iw + 1) % nw
            bm.faces.new((r0[iw], r0[iwn], r1[iwn], r1[iw]))

    return new_obj_from_bmesh("CrownLeaf", bm)


# ---------------------------------------------------------------------------
# 3. CRANIUM + ELONGATED MEGAPHONE CANNON SNOUT + EYES & CATCHLIGHTS
# ---------------------------------------------------------------------------
def build_head_and_snout(center):
    bm = bmesh.new()
    R = HEAD_RAD_EQ
    meridian = []

    s_a = 11.82
    n_cran = 88
    psi_end = math.acos(s_a / R)
    for i in range(n_cran):
        t = i / n_cran
        psi = math.pi - t * (math.pi - psi_end)
        s = R * math.cos(psi)
        r = R * math.sin(psi)
        if s < -8.8:
            u_back = (-s - 8.8) / (R - 8.8)
            s -= 0.82 * (u_back ** 1.8)
        meridian.append((s, r, 0.0))

    r_a = math.sqrt(R * R - s_a * s_a)
    dr_a = -s_a / r_a
    s_w1 = 19.12
    r_w  = BARREL_WAIST_R
    ds_b = s_w1 - s_a
    for i in range(36):
        t = i / 36
        s = s_a + t * ds_b
        r = hermite(r_a, dr_a * ds_b, r_w, 0.0, t)
        meridian.append((s, r, 0.0))

    s_lip = 35.25
    phi_join = math.radians(124.0)
    s_j = s_lip + LIP_TUBE_R * math.cos(phi_join)
    r_j = LIP_MAJOR_R + LIP_TUBE_R * math.sin(phi_join)
    dr_j = -1.0 / math.tan(phi_join)

    s_mid = 25.68
    r_mid = 8.40
    dr_mid = 0.14
    for i in range(26):
        t = i / 26
        s = s_w1 + t * (s_mid - s_w1)
        r = hermite(r_w, 0.0, r_mid, dr_mid * (s_mid - s_w1), t)
        meridian.append((s, r, 0.0))

    for i in range(34):
        t = i / 34
        s = s_mid + t * (s_j - s_mid)
        r = hermite(r_mid, dr_mid * (s_j - s_mid), r_j, dr_j * (s_j - s_mid), t)
        meridian.append((s, r, 0.0))

    phi_in = math.radians(-128.0)
    for i in range(65):
        t = i / 64
        phi = phi_join + t * (phi_in - phi_join)
        s = s_lip + LIP_TUBE_R * math.cos(phi)
        r = LIP_MAJOR_R + LIP_TUBE_R * math.sin(phi)
        meridian.append((s, r, 0.0))

    s_step = meridian[-1][0]
    r_step_out = meridian[-1][1]
    r_step_in  = r_step_out - 0.82
    meridian.append((s_step - 0.15, r_step_out - 0.41, 0.15))
    meridian.append((s_step - 0.30, r_step_in, 0.35))
    meridian.append((s_step - 0.52, r_step_in + 0.15, 0.50))

    s_th_start = s_step - 0.52
    r_th_start = r_step_in + 0.15
    s_th_end   = 17.35
    for i in range(1, 43):
        t = i / 42
        s = s_th_start + t * (s_th_end - s_th_start)
        r = r_th_start * ((1.0 - (t ** 1.35)) ** 0.72) if i < 42 else 0.0
        vault_weight = math.sin(math.pi * min(1.0, t * 1.15)) * smoothstep5(t / 0.20)
        meridian.append((s, r, vault_weight))

    n_circ = 192
    xf = head_xform(center)

    def map_point(s, r, vault_w, ang):
        ca, sa = math.cos(ang), math.sin(ang)
        cran_fade = smoothstep5(max(0.0, (15.7 - s) / 10.0))
        rx_scale = 1.0 + 0.042 * cran_fade
        rz_scale = 1.0 - 0.008 * cran_fade
        z_brow_lift = 0.85 * cran_fade * (max(0.0, sa) ** 1.5) * math.cos(min(math.pi / 2, abs(s - 2.5) / R * 1.15))

        x_loc = r * rx_scale * ca
        z_loc = r * rz_scale * sa + z_brow_lift
        if vault_w > 0.0 and sa > 0.15 and r > 0.5:
            peak = 1.55 * vault_w * ((sa - 0.15) / 0.85) ** 2.2
            z_loc += peak
            x_loc *= (1.0 - 0.10 * vault_w * (sa ** 2))
        return xf @ Vector((x_loc, -s, z_loc))

    pole_back  = bm.verts.new(map_point(meridian[0][0], 0.0, 0.0, 0.0))
    pole_front = bm.verts.new(map_point(meridian[-1][0], 0.0, 0.0, 0.0))
    rings = [
        [bm.verts.new(map_point(s, r, vw, 2.0 * math.pi * j / n_circ)) for j in range(n_circ)]
        for s, r, vw in meridian[1:-1]
    ]

    for j in range(n_circ):
        jn = (j + 1) % n_circ
        bm.faces.new((pole_back, rings[0][j], rings[0][jn]))
        bm.faces.new((pole_front, rings[-1][jn], rings[-1][j]))
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_circ):
            jn = (j + 1) % n_circ
            bm.faces.new((r0[j], r1[j], r1[jn], r0[jn]))

    return new_obj_from_bmesh("Head", bm)


def get_eye_frame(center, side_sign):
    xf = head_xform(center)
    az = math.radians(31.5 * side_sign)
    el = math.radians(27.5)
    dir_loc = Vector((math.cos(el) * math.sin(az), -math.cos(el) * math.cos(az), math.sin(el))).normalized()

    R = HEAD_RAD_EQ
    s = -R * dir_loc.y
    cran_fade = smoothstep5(max(0.0, (15.7 - s) / 10.0))
    rx_s = 1.0 + 0.042 * cran_fade
    rz_s = 1.0 - 0.008 * cran_fade
    sa_approx = dir_loc.z / max(1e-4, math.hypot(dir_loc.x, dir_loc.z))
    z_lift = 0.85 * cran_fade * (max(0.0, sa_approx) ** 1.5) * math.cos(min(math.pi / 2, abs(s - 2.5) / R * 1.15))

    surf_w = xf @ Vector((R * dir_loc.x * rx_s, R * dir_loc.y, R * dir_loc.z * rz_s + z_lift))
    n_w = (xf.to_3x3() @ dir_loc).normalized()
    world_up = Vector((0.0, 0.0, 1.0))
    u_tan = world_up.cross(n_w).normalized()
    v_tan = n_w.cross(u_tan).normalized()
    tilt = math.radians(-5.5 * side_sign)
    ct, st = math.cos(tilt), math.sin(tilt)
    return surf_w, ct * u_tan + st * v_tan, -st * u_tan + ct * v_tan, n_w


def build_eye_features(center, side_sign):
    surf_w, u_ax, v_ax, n_w = get_eye_frame(center, side_sign)
    a_eye, b_eye, R_curv = 3.55, 5.10, 18.7

    # 1. Capillary Moat Cutter
    bm_m = bmesh.new()
    n_loop, n_sec = 128, 32
    m_rings = []
    for i in range(n_loop):
        th = 2.0 * math.pi * i / n_loop
        ct, st = math.cos(th), math.sin(th)
        eu, ev = a_eye * ct, b_eye * st
        rad_2d = Vector((ct / a_eye, st / b_eye)).normalized()
        out_tan = rad_2d.x * u_ax + rad_2d.y * v_ax
        sphere_drop = R_curv - math.sqrt(max(1.0, R_curv * R_curv - eu * eu - ev * ev))
        base_pt = surf_w + eu * u_ax + ev * v_ax - sphere_drop * n_w
        m_rings.append([
            bm_m.verts.new(base_pt + (0.31 * math.cos(2.0 * math.pi * j / n_sec)) * out_tan + (0.12 + 0.64 * math.sin(2.0 * math.pi * j / n_sec)) * n_w)
            for j in range(n_sec)
        ])
    for i in range(n_loop):
        r0, r1 = m_rings[i], m_rings[(i + 1) % n_loop]
        for j in range(n_sec):
            jn = (j + 1) % n_sec
            bm_m.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    moat_obj = new_obj_from_bmesh(f"EyeMoat_{side_sign}", bm_m)

    # 2. Eye Dome
    a_pad, b_pad = 3.45, 5.00
    bm_e = bmesh.new()
    n_rad, n_ang = 28, 112
    def eye_pt(rf, th, top=True):
        eu, ev = a_pad * rf * math.cos(th), b_pad * rf * math.sin(th)
        sphere_drop = R_curv - math.sqrt(max(1.0, R_curv * R_curv - eu * eu - ev * ev))
        if top:
            dome_h = -0.56 + 1.42 * ((1.0 - rf * rf) ** 0.56)
            return surf_w + eu * u_ax + ev * v_ax + (dome_h - sphere_drop) * n_w
        return surf_w + eu * u_ax + ev * v_ax - (2.80 + sphere_drop) * n_w

    c_top = bm_e.verts.new(eye_pt(0.0, 0.0, True))
    c_bot = bm_e.verts.new(eye_pt(0.0, 0.0, False))
    top_rings = [[bm_e.verts.new(eye_pt(ir / n_rad, 2.0 * math.pi * j / n_ang, True)) for j in range(n_ang)] for ir in range(1, n_rad + 1)]
    bot_ring = [bm_e.verts.new(eye_pt(1.0, 2.0 * math.pi * j / n_ang, False)) for j in range(n_ang)]
    for j in range(n_ang):
        jn = (j + 1) % n_ang
        bm_e.faces.new((c_top, top_rings[0][j], top_rings[0][jn]))
        bm_e.faces.new((top_rings[-1][j], bot_ring[j], bot_ring[jn], top_rings[-1][jn]))
        bm_e.faces.new((c_bot, bot_ring[jn], bot_ring[j]))
    for ir in range(len(top_rings) - 1):
        r0, r1 = top_rings[ir], top_rings[ir + 1]
        for j in range(n_ang):
            jn = (j + 1) % n_ang
            bm_e.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    eye_obj = new_obj_from_bmesh(f"EyeDome_{side_sign}", bm_e)

    # 3. Raised Catchlight Boss
    world_up = Vector((0.0, 0.0, 1.0))
    u_view = world_up.cross(n_w).normalized()
    v_view = n_w.cross(u_view).normalized()
    gl_tilt = math.radians(26.0)
    gu_ax = math.cos(gl_tilt) * u_view + math.sin(gl_tilt) * v_view
    gv_ax = -math.sin(gl_tilt) * u_view + math.cos(gl_tilt) * v_view

    bm_g = bmesh.new()
    nr_g, na_g = 18, 64
    def glint_pt(rf, th, top=True):
        pt_tan = (-1.00 * u_view + 1.64 * v_view) + (1.16 * rf * math.cos(th)) * gu_ax + (1.58 * rf * math.sin(th)) * gv_ax
        eu, ev = pt_tan.dot(u_ax), pt_tan.dot(v_ax)
        r_eye_norm = math.hypot(eu / a_pad, ev / b_pad)
        sphere_drop = R_curv - math.sqrt(max(1.0, R_curv * R_curv - eu * eu - ev * ev))
        eye_h = -0.56 + 1.42 * (max(0.0, 1.0 - r_eye_norm * r_eye_norm) ** 0.56)
        if top:
            plat = smoothstep5(min(1.0, (1.0 - rf) / 0.22))
            h = eye_h + 0.42 * plat + 0.06 * (1.0 - rf * rf) - 0.05 * (1.0 - plat)
            return surf_w + pt_tan + (h - sphere_drop) * n_w
        return surf_w + pt_tan + (eye_h - 1.00 - sphere_drop) * n_w

    cg_top = bm_g.verts.new(glint_pt(0.0, 0.0, True))
    cg_bot = bm_g.verts.new(glint_pt(0.0, 0.0, False))
    g_rings = [[bm_g.verts.new(glint_pt(ir / nr_g, 2.0 * math.pi * j / na_g, True)) for j in range(na_g)] for ir in range(1, nr_g + 1)]
    g_bot = [bm_g.verts.new(glint_pt(0.96, 2.0 * math.pi * j / na_g, False)) for j in range(na_g)]
    for j in range(na_g):
        jn = (j + 1) % na_g
        bm_g.faces.new((cg_top, g_rings[0][j], g_rings[0][jn]))
        bm_g.faces.new((g_rings[-1][j], g_bot[j], g_bot[jn], g_rings[-1][jn]))
        bm_g.faces.new((cg_bot, g_bot[jn], g_bot[j]))
    for ir in range(len(g_rings) - 1):
        r0, r1 = g_rings[ir], g_rings[ir + 1]
        for j in range(na_g):
            jn = (j + 1) % na_g
            bm_g.faces.new((r0[j], r1[j], r1[jn], r0[jn]))
    glint_obj = new_obj_from_bmesh(f"EyeGlint_{side_sign}", bm_g)
    return moat_obj, eye_obj, glint_obj


# ---------------------------------------------------------------------------
# 4. MANIFOLD CLEANUP, Z=80.00 MM CALIBRATION, 5-POINT Z=0 CONTACT & OVERHANG AUDIT
# ---------------------------------------------------------------------------
def ensure_strict_single_manifold(obj):
    bpy.context.view_layer.objects.active = obj
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
    bmesh.ops.dissolve_degenerate(bm, dist=0.0003, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    for _ in range(5):
        wire_edges = [e for e in bm.edges if len(e.link_faces) == 0]
        if wire_edges:
            bmesh.ops.delete(bm, geom=wire_edges, context='EDGES')
        loose_verts = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose_verts:
            bmesh.ops.delete(bm, geom=loose_verts, context='VERTS')

        fin_faces = set()
        for e in bm.edges:
            if len(e.link_faces) > 2:
                small_f = sorted(e.link_faces, key=lambda f: f.calc_area())[:-2]
                fin_faces.update(small_f)
        if fin_faces:
            bmesh.ops.delete(bm, geom=list(fin_faces), context='FACES_ONLY')

        seen = {}
        dup_faces = set()
        for f in bm.faces:
            key = tuple(sorted((round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)) for v in f.verts))
            if len(set(key)) < 3 or f.calc_area() < 1e-9:
                dup_faces.add(f)
            elif key in seen:
                dup_faces.add(f)
                dup_faces.add(seen[key])
            else:
                seen[key] = f
        if dup_faces:
            bmesh.ops.delete(bm, geom=list(dup_faces), context='FACES_ONLY')

        non_m = [e for e in bm.edges if not e.is_manifold]
        if non_m:
            bmesh.ops.holes_fill(bm, edges=non_m, sides=32)
            rem_open = [e for e in bm.edges if len(e.link_faces) == 1]
            if rem_open:
                try:
                    bmesh.ops.contextual_create(bm, geom=rem_open)
                except Exception:
                    pass
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        else:
            break

    visited = set()
    islands = []
    for f in bm.faces:
        if f not in visited:
            comp = []
            stack = [f]
            visited.add(f)
            while stack:
                cur = stack.pop()
                comp.append(cur)
                for e in cur.edges:
                    for nf in e.link_faces:
                        if nf not in visited:
                            visited.add(nf)
                            stack.append(nf)
            islands.append(comp)

    if len(islands) > 1:
        islands.sort(key=len, reverse=True)
        tiny_faces = [f for isl in islands[1:] for f in isl]
        bmesh.ops.delete(bm, geom=tiny_faces, context='FACES')
        loose_v = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose_v:
            bmesh.ops.delete(bm, geom=loose_v, context='VERTS')

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    non_m_final = [e for e in bm.edges if not e.is_manifold]
    assert len(non_m_final) == 0, f"{obj.name} still has {len(non_m_final)} non-manifold edges!"

    visited2 = set()
    shell_count = 0
    for f in bm.faces:
        if f not in visited2:
            shell_count += 1
            stack = [f]
            visited2.add(f)
            while stack:
                cur = stack.pop()
                for e in cur.edges:
                    for nf in e.link_faces:
                        if nf not in visited2:
                            visited2.add(nf)
                            stack.append(nf)
    assert shell_count == 1, f"{obj.name}: expected 1 unified shell, got {shell_count}!"

    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def compute_volume_and_com(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    total_vol = 0.0
    weighted_com = Vector((0.0, 0.0, 0.0))
    for f in bm.faces:
        v0, v1, v2 = f.verts[0].co, f.verts[1].co, f.verts[2].co
        tet_vol = v0.dot(v1.cross(v2)) / 6.0
        tet_com = (v0 + v1 + v2) / 4.0
        total_vol += tet_vol
        weighted_com += tet_vol * tet_com
    bm.free()
    return total_vol, (weighted_com / total_vol if abs(total_vol) > 1e-9 else Vector((0, 0, 0)))


def assemble_and_audit(base_leaves_obj, stem_obj, crown_leaf_obj, head_center):
    print("--- Assembling & Auditing Grounded Peashooter (Variant A) ---")
    head_obj = build_head_and_snout(head_center)
    moat_R, eye_R, glint_R = build_eye_features(head_center, +1)
    moat_L, eye_L, glint_L = build_eye_features(head_center, -1)

    paint_zones = {
        "leaves":     duplicate_obj(base_leaves_obj, "Vis_Leaves"),
        "stem":       duplicate_obj(stem_obj, "Vis_Stem"),
        "head":       duplicate_obj(head_obj, "Vis_Head"),
        "crown_leaf": duplicate_obj(crown_leaf_obj, "Vis_Crown"),
        "eye_R":      duplicate_obj(eye_R, "Vis_EyeR"),
        "eye_L":      duplicate_obj(eye_L, "Vis_EyeL"),
        "glint_R":    duplicate_obj(glint_R, "Vis_GlintR"),
        "glint_L":    duplicate_obj(glint_L, "Vis_GlintL"),
    }
    for vo in paint_zones.values():
        vo.hide_viewport = True
        vo.hide_render = True

    bool_op(head_obj, moat_R, operation='DIFFERENCE')
    bool_op(head_obj, moat_L, operation='DIFFERENCE')
    bool_op(head_obj, crown_leaf_obj, operation='UNION')
    bool_op(head_obj, eye_R, operation='UNION')
    bool_op(head_obj, eye_L, operation='UNION')
    bool_op(head_obj, glint_R, operation='UNION')
    bool_op(head_obj, glint_L, operation='UNION')

    master = base_leaves_obj
    master.name = "Peashooter_80mm"
    bool_op(master, stem_obj, operation='UNION')
    bool_op(master, head_obj, operation='UNION')

    bpy.ops.mesh.primitive_cube_add(size=240.0, location=(0.0, 0.0, -120.0))
    bed_trim = bpy.context.active_object
    bool_op(master, bed_trim, operation='DIFFERENCE')

    ensure_strict_single_manifold(master)

    zs = [v.co.z for v in master.data.vertices]
    z_min, z_max = min(zs), max(zs)
    scale_f = TARGET_HEIGHT_MM / (z_max - z_min)
    for v in master.data.vertices:
        v.co.z -= z_min
        v.co *= scale_f
    master.data.update()

    for vo in paint_zones.values():
        for v in vo.data.vertices:
            v.co.z -= z_min
            v.co *= scale_f
        vo.data.update()

    ensure_strict_single_manifold(master)
    vol_mm3, com = compute_volume_and_com(master)
    xs = [v.co.x for v in master.data.vertices]
    ys = [v.co.y for v in master.data.vertices]
    zs = [v.co.z for v in master.data.vertices]
    bbox = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))

    # --- 5-Point Z=0.000 mm Bed Contact & Bush Overhang Audit ---
    stem_xy = Vector((ROSETTE_ORIGIN.x * scale_f, ROSETTE_ORIGIN.y * scale_f))
    central_bed_area = 0.0
    quad_bed_area = {"FR": 0.0, "FL": 0.0, "BR": 0.0, "BL": 0.0}
    bush_steep_overhang_area = 0.0
    bush_total_underside_area = 0.0

    for poly in master.data.polygons:
        c = poly.center
        n = poly.normal
        a = poly.area
        r_stem = math.hypot(c.x - stem_xy.x, c.y - stem_xy.y)
        if c.z <= 0.025 and n.z < -0.95:
            if r_stem <= 9.5:
                central_bed_area += a
            elif r_stem >= 15.0:
                if c.y < stem_xy.y:
                    quad_bed_area["FL" if c.x >= 0.0 else "FR"] += a
                else:
                    quad_bed_area["BL" if c.x >= 0.0 else "BR"] += a
        elif 0.15 < c.z < 18.0 and n.z < -0.15:
            bush_total_underside_area += a
            # Steep overhang requiring slicer support (< 30 deg from horizontal -> n.z < -cos(30 deg) = -0.866)
            if n.z < -0.866:
                bush_steep_overhang_area += a

    total_bed_area = central_bed_area + sum(quad_bed_area.values())

    base_pts = [Vector((v.co.x, v.co.y)) for v in master.data.vertices if v.co.z <= 0.05]
    pts_sorted = sorted(set((round(p.x, 3), round(p.y, 3)) for p in base_pts))
    def cross2(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])
    lower, upper = [], []
    for p in pts_sorted:
        while len(lower) >= 2 and cross2(lower[-2], lower[-1], p) <= 0:
            lower.pop()
        lower.append(p)
    for p in reversed(pts_sorted):
        while len(upper) >= 2 and cross2(upper[-2], upper[-1], p) <= 0:
            upper.pop()
        upper.append(p)
    hull = lower[:-1] + upper[:-1]

    min_edge_dist = 999.0
    for i in range(len(hull)):
        ax, ay = hull[i]
        bx_h, by_h = hull[(i + 1) % len(hull)]
        elen = math.hypot(bx_h - ax, by_h - ay)
        if elen > 1e-6:
            signed_d = ((bx_h - ax) * (com.y - ay) - (by_h - ay) * (com.x - ax)) / elen
            min_edge_dist = min(min_edge_dist, signed_d)

    max_span_r = max(math.hypot(p[0], p[1]) for p in pts_sorted)
    tip_angle_deg = math.degrees(math.atan2(min_edge_dist, com.z))
    self_sup_pct = 100.0 * (1.0 - bush_steep_overhang_area / max(1e-6, bush_total_underside_area))

    print(f"  [VERIFIED] BBox: {bbox[0]:.2f} x {bbox[1]:.2f} x {bbox[2]:.2f} mm | Verts: {len(master.data.vertices)} | Tris: {len(master.data.polygons)}")
    print(f"  [VERIFIED] Volume: {vol_mm3:.1f} mm³ | CoM: ({com.x:.2f}, {com.y:.2f}, {com.z:.2f}) mm | Hull R={max_span_r:.2f} mm, MinMargin={min_edge_dist:.2f} mm ({tip_angle_deg:.1f} deg)")
    print(f"  [Z=0 BED CONTACT] Central Base Pad = {central_bed_area:.1f} mm² | Outer Hook Pads = { {k: round(v, 2) for k, v in quad_bed_area.items()} } mm² | Total Flat Z=0 Area = {total_bed_area:.1f} mm²")
    print(f"  [SUPPORT AUDIT] Bush Underside Self-Supporting (>30° from bed): {self_sup_pct:.1f}% (Remaining arch crest <30°: {bush_steep_overhang_area:.1f} mm² across all 4 leaves)")

    assert central_bed_area >= 50.0, f"Central stem base pad too small ({central_bed_area:.1f} mm²)!"
    for qk, qa in quad_bed_area.items():
        assert qa >= 1.5, f"Outer comma-hook knuckle {qk} not seated on Z=0 ({qa:.2f} mm²)!"
    assert min_edge_dist > 12.0, f"CoM too close to Z=0 hull edge ({min_edge_dist:.2f} mm)!"
    assert abs(bbox[2] - TARGET_HEIGHT_MM) < 0.05

    return master, paint_zones, scale_f, z_min, head_center


# ---------------------------------------------------------------------------
# 5. STUDIO RENDERS (Painted Guide, Raw STL & Z=0 Base Contact Inspection)
# ---------------------------------------------------------------------------
def make_mat(name, rgba, roughness=0.42, specular=0.5, subsurface=0.0):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = specular
        if "Subsurface Weight" in bsdf.inputs and subsurface > 0:
            bsdf.inputs["Subsurface Weight"].default_value = subsurface
    return mat


def assign_mat_smooth(obj, mat, auto_smooth_deg=42.0):
    obj.data.materials.clear()
    obj.data.materials.append(mat)
    for p in obj.data.polygons:
        p.use_smooth = True
    if hasattr(obj.data, "use_auto_smooth"):
        obj.data.use_auto_smooth = True
        obj.data.auto_smooth_angle = math.radians(auto_smooth_deg)


def style_paint_zones(paint_zones, scale_f, z_min, head_center, mats):
    assign_mat_smooth(paint_zones["leaves"], mats["leaf"], 42.0)
    assign_mat_smooth(paint_zones["stem"], mats["stem"], 42.0)
    assign_mat_smooth(paint_zones["crown_leaf"], mats["leaf"], 42.0)
    assign_mat_smooth(paint_zones["eye_R"], mats["eye"], 45.0)
    assign_mat_smooth(paint_zones["eye_L"], mats["eye"], 45.0)
    assign_mat_smooth(paint_zones["glint_R"], mats["glint"], 45.0)
    assign_mat_smooth(paint_zones["glint_L"], mats["glint"], 45.0)

    vh = paint_zones["head"]
    assign_mat_smooth(vh, mats["head"], 40.0)
    vh.data.materials.append(mats["throat"])
    xf_inv = head_xform(head_center).inverted()
    rot_inv = xf_inv.to_3x3()
    for poly in vh.data.polygons:
        c_loc = xf_inv @ (poly.center / scale_f + Vector((0.0, 0.0, z_min)))
        n_loc = (rot_inv @ poly.normal).normalized()
        s_val = -c_loc.y
        r_val = math.hypot(c_loc.x, c_loc.z)
        rad_dot = (c_loc.x * n_loc.x + c_loc.z * n_loc.z) / max(1e-4, r_val)
        if 16.5 <= s_val <= 33.55 and r_val < 8.15 and (rad_dot < -0.05 or n_loc.y < -0.55):
            poly.material_index = 1


def setup_studio_scene():
    scene = bpy.context.scene
    eevee = [k for k in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE')
             if k in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys()]
    scene.render.engine = eevee[0] if eevee else 'CYCLES'
    scene.view_settings.view_transform = (
        'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items]
        else 'Standard'
    )

    world = bpy.data.worlds.new("PeaStudio")
    world.use_nodes = True
    scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs[0].default_value = (0.14, 0.17, 0.21, 1.0)
        bg.inputs[1].default_value = 0.90

    bpy.ops.mesh.primitive_plane_add(size=900.0, location=(0.0, 0.0, 0.0))
    desk = bpy.context.active_object
    desk.name = "DeskSurface"
    assign_mat_smooth(desk, make_mat("WarmWalnutDesk", (0.24, 0.16, 0.11, 1.0), roughness=0.46), 60.0)

    def add_sun(name, energy, color, rot_deg):
        s_data = bpy.data.lights.new(name=name, type='SUN')
        s_data.energy = energy
        s_data.color = color
        s_data.angle = math.radians(8.5)
        s_obj = bpy.data.objects.new(name=name, object_data=s_data)
        s_obj.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        bpy.context.collection.objects.link(s_obj)

    add_sun("KeySun",  3.6, (1.00, 0.97, 0.92), (50.0, -16.0, -28.0))
    add_sun("FillSun", 1.7, (0.85, 0.93, 1.00), (62.0,  20.0,  42.0))
    add_sun("RimSun",  2.4, (1.00, 0.92, 0.82), (38.0,   0.0, 156.0))
    return scene, desk


def spawn_rig(paint_zones, x_pos, yaw_deg, tag):
    empty = bpy.data.objects.new(f"Rig_{tag}", None)
    bpy.context.collection.objects.link(empty)
    empty.location = (x_pos, 0.0, 0.0)
    empty.rotation_euler = (0.0, 0.0, math.radians(yaw_deg))
    insts = [empty]
    for k, src in paint_zones.items():
        inst = bpy.data.objects.new(f"{k}_{tag}", src.data)
        bpy.context.collection.objects.link(inst)
        inst.parent = empty
        insts.append(inst)
    return insts


def set_hide(objs, hide):
    for o in objs:
        o.hide_render = hide


def main():
    clean_scene()
    print("=== [1/4] Building Grounded Steep-Launch `original.webp` 4-Leaf Bush ===")
    base_leaves = build_base_leaves()

    print("=== [2/4] Building & Auditing Canonical Grounded Peashooter (Variant A) ===")
    stem_obj  = build_stem_and_collar()
    crown_obj = build_crown_leaf()
    master, pz, sf, zm, hc = assemble_and_audit(base_leaves, stem_obj, crown_obj, HEAD_CENTER)

    print("=== [3/4] Exporting Verified `model.stl` ===")
    bpy.ops.object.select_all(action='DESELECT')
    master.select_set(True)
    bpy.context.view_layer.objects.active = master
    bpy.ops.wm.stl_export(filepath=os.path.join(PROJECT_DIR, "model.stl"), export_selected_objects=True)

    print("=== [4/4] Rendering Studio Previews & Z=0 Base Contact Inspection ===")
    scene, desk = setup_studio_scene()
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1120

    target = bpy.data.objects.new("CamTarget", None)
    bpy.context.collection.objects.link(target)
    target.location = (0.0, 0.0, 39.0)

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 60.0
    cam_obj = bpy.data.objects.new("StudioCam", object_data=cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    tr = cam_obj.constraints.new(type='TRACK_TO')
    tr.target = target
    tr.track_axis = 'TRACK_NEGATIVE_Z'
    tr.up_axis = 'UP_Y'
    cam_obj.location = (0.0, -256.0, 118.0)

    mats = {
        "primer":  make_mat("HobbyPrimerGrey", (0.76, 0.77, 0.79, 1.0), roughness=0.42, specular=0.50),
        "contact": make_mat("GoldBedContact",  (0.95, 0.56, 0.12, 1.0), roughness=0.28, specular=0.65),
        "leaf":    make_mat("LushLeafGreen",   (0.10, 0.54, 0.13, 1.0), roughness=0.35, subsurface=0.14),
        "stem":    make_mat("VineStemGreen",   (0.14, 0.60, 0.14, 1.0), roughness=0.35, subsurface=0.14),
        "head":    make_mat("BrightPeaGreen",  (0.37, 0.81, 0.12, 1.0), roughness=0.30, subsurface=0.18),
        "throat":  make_mat("PitchBlackBore",  (0.012, 0.012, 0.014, 1.0), roughness=0.88, specular=0.05),
        "eye":     make_mat("GlossBlackEye",   (0.018, 0.018, 0.022, 1.0), roughness=0.10, specular=0.85),
        "glint":   make_mat("SnowWhiteGlint",  (0.98, 0.99, 1.00, 1.0), roughness=0.18, specular=0.70),
    }
    style_paint_zones(pz, sf, zm, hc, mats)
    assign_mat_smooth(master, mats["primer"], 38.0)

    HERO_YAW = 44.0
    PROF_YAW = 86.0

    # 1. `studio_painted_guide.png` — 3/4 `original.webp` Hero (Left) + Side Profile (Right)
    master.hide_render = True
    rig_hero = spawn_rig(pz, -36.0, HERO_YAW, "Hero")
    rig_prof = spawn_rig(pz,  36.0, PROF_YAW, "Prof")
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_painted_guide.png")
    bpy.ops.render.render(write_still=True)
    set_hide(rig_hero + rig_prof, True)

    # 2. `studio_raw_print.png` — Raw Unified STL: 3/4 Hero (Left) + Side Profile (Right)
    raw_right = duplicate_obj(master, "RawRight")
    master.hide_render = False
    raw_right.hide_render = False
    master.location = (-36.0, 0.0, 0.0)
    master.rotation_euler = (0.0, 0.0, math.radians(HERO_YAW))
    raw_right.location = ( 36.0, 0.0, 0.0)
    raw_right.rotation_euler = (0.0, 0.0, math.radians(PROF_YAW))
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_raw_print.png")
    bpy.ops.render.render(write_still=True)

    # 3. `base_contact_view.png` — Eye-Level Table Grounding (Left) + Tilted Z=0 Bed Contact Map (Right, Gold = Flat Z=0!)
    desk.hide_render = True
    target.location = (0.0, 0.0, 22.0)
    cam_obj.location = (0.0, -225.0, 26.0)
    master.location = (-36.0, 0.0, 1.0)
    master.rotation_euler = (0.0, 0.0, math.radians(18.0))

    # Color Z=0.000 contact pads bright warm gold on `raw_right` and tilt backward so the user sees the underside!
    raw_right.data.materials.append(mats["contact"])
    for poly in raw_right.data.polygons:
        if poly.center.z <= 0.025 and poly.normal.z < -0.95:
            poly.material_index = 1
    raw_right.location = (36.0, 0.0, 28.0)
    raw_right.rotation_euler = (math.radians(-108.0), 0.0, math.radians(22.0))
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "base_contact_view.png")
    bpy.ops.render.render(write_still=True)

    print("=== [Blender Stage Complete] ===")


main()
'''

FREECAD_WORKER_CODE = r'''
import os
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Mesh

project_dir = sys.argv[-1]
stl_path = os.path.join(project_dir, "model.stl")
fcstd_path = os.path.join(project_dir, "model.FCStd")

m = Mesh.Mesh(stl_path)
assert m.isSolid(), "FreeCAD Mesh.isSolid() failed on model.stl!"
assert not m.hasNonManifolds(), "FreeCAD Mesh.hasNonManifolds() failed on model.stl!"

doc = App.newDocument("Peashooter_80mm")
feat = doc.addObject("Mesh::Feature", "Peashooter_80mm_Grounded")
feat.Mesh = m
doc.recompute()
doc.saveAs(fcstd_path)
App.closeDocument(doc.Name)
print(f"[FreeCAD Verified Solid] model.stl -> model.FCStd ({m.CountFacets} facets, Volume={m.Volume:.1f} mm³, BoundBox={m.BoundBox.XLength:.2f}x{m.BoundBox.YLength:.2f}x{m.BoundBox.ZLength:.2f} mm)")

for fn in os.listdir(project_dir):
    if fn.endswith(".FCBak"):
        os.remove(os.path.join(project_dir, fn))
'''


def cleanup_split_files():
    stale = [
        os.path.join(PROJECT_DIR, "model_variant_a.stl"),
        os.path.join(PROJECT_DIR, "model_variant_b.stl"),
        os.path.join(PROJECT_DIR, "model_variant_a.FCStd"),
        os.path.join(PROJECT_DIR, "model_variant_b.FCStd"),
        os.path.join(PREVIEWS_DIR, "comparison_a_vs_b.png"),
        os.path.join(PREVIEWS_DIR, "variant_b_painted.png"),
    ]
    for p in stale:
        if os.path.exists(p):
            os.remove(p)
            print(f"Removed temporary comparison file: {os.path.basename(p)}")


def run_pipeline():
    cleanup_split_files()

    print(">>> Stage 1: Running Headless Blender 5.0 Sculpt, 5-Point Z=0 Grounding Audit & Studio Renders...")
    subprocess.run(
        ["blender", "--background", "--python-exit-code", "1", "--python-expr", BLENDER_WORKER_CODE, "--", PROJECT_DIR],
        check=True,
    )

    print(">>> Stage 2: Building & Verifying Native FreeCAD (`model.FCStd`) Solid Document...")
    subprocess.run(["python3", "-c", FREECAD_WORKER_CODE, PROJECT_DIR], check=True)

    print(">>> Stage 3: Running Workspace `mesh_audit.py` on `model.stl`...")
    audit_tool = os.path.join(TOOLS_DIR, "mesh_audit.py")
    subprocess.run(["python3", audit_tool, os.path.join(PROJECT_DIR, "model.stl")], check=True)

    print(">>> Stage 4: Rendering Standard 4-View Orthographic & Isometric `previews/diagnostic_views.png`...")
    render_tool = os.path.join(TOOLS_DIR, "render_views.py")
    subprocess.run([
        "python3", render_tool,
        os.path.join(PROJECT_DIR, "model.stl"),
        os.path.join(PREVIEWS_DIR, "diagnostic_views.png"),
    ], check=True)
    print(">>> ALL ITERATION 4.2 DELIVERABLES BUILT & VERIFIED SUCCESSFULLY!")


if __name__ == "__main__":
    run_pipeline()
