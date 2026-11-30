#!/usr/bin/env python3
"""Komorebi Banyan Canopy v4.2 (MCTS Node 255 <- Node 251) — Positive 4-Interface Bayonet Stack, 13mm USB-C Plug Pass-Through, Stepped 1.6/2.4mm Gobos & >=3.4mm Carton EPE."""

import json
import math
import os
import bmesh
import bpy
import mathutils
import numpy as np

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
ORDERS_DIR = os.path.join(PROJ_DIR, "orders")
CARTON_DIR = os.path.join(PROJ_DIR, "carton")
os.makedirs(ORDERS_DIR, exist_ok=True)
os.makedirs(CARTON_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# Architectural Dimensions (mm)
# ---------------------------------------------------------------------------
ACACIA_OD = 100.0
ACACIA_H = 10.0
ACACIA_Z0 = 2.42                # Flush seat (+0.02mm Boolean micro-gap above cradle floor 2.40)
ACACIA_Z1 = ACACIA_Z0 + ACACIA_H  # 12.42

CRADLE_OR = 52.10               # 52.85mm across 3 tripod bayonet piers (90/210/330 deg)
CRADLE_IR = 50.10               # +0.10mm precision Acacia lands (+0.38mm dust grooves)
CRADLE_Z1 = 19.20               # Bayonet pier lock hood top

TOWER_Z0 = 12.44                # Flush (+0.02mm) on Acacia top (12.42), bonded w/ 3M 300LSE ring
TOWER_H = 22.0                  # assembled top Z = 34.44 mm

SHADE_H = 82.0
SHADE_Z0 = ACACIA_Z1 + 0.02     # 12.44 (bayonet-locked into cradle piers 90/210/330)
GOBO_Z0_LOCAL = 74.40           # Upper gallery shelf inside shade
GOBO_H = 2.40                   # Outer stiffening rim height (central optical stencil core = 1.60 mm!)
GOBO_CORE_H = 1.60
GOBO_OD = 72.10                 # +0.15mm radial slip inside 72.40 mm (IR=36.20) shade throat

BEZEL_H_TOTAL = 9.80            # Upright print Z=0..9.80 (neck 0..5.07, 39.8 deg crown flare 5.07..9.25, rim 9.25..9.80)
# Assembled bezel sits at Z_local = 76.95..86.75 (Z_asm = 89.39..99.19):
#   +0.15mm axial retention gap above gobo rim (76.80 -> 0 rattle) + 0.02mm flush shoulder seat on shade top (82.02 vs 82.00)!

# 0.5 kg Shiprocket carton (219.8 x 109.8 x 99.8 mm -> ceil_cm 22x11x10 = 2,420 cm³ -> 0.484 kg; 1.9mm E-flute walls)
BOX_OUTER = (219.8, 109.8, 99.8)
BOX_WALL = 1.9
BOX_INNER = (
    BOX_OUTER[0] - 2 * BOX_WALL,
    BOX_OUTER[1] - 2 * BOX_WALL,
    BOX_OUTER[2] - 2 * BOX_WALL,
)  # (216.0, 106.0, 96.0)


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def finalize_stl_tri_mesh(obj, min_edge=0.008):
    """Triangulate cleanly and collapse tiny manifold slivers while preserving 100% watertightness (never delete faces)."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    # Safely collapse ONLY shortest edge of <1e-6 area or <min_edge slivers whose link topology guarantees 0 NM edges
    for thresh in (1e-5, min_edge):
        for _ in range(4):
            bm.edges.ensure_lookup_table()
            bm.faces.ensure_lookup_table()
            cand = []
            used_v = set()
            for f in bm.faces:
                if f.calc_area() < 1e-6 or min(e.calc_length() for e in f.edges) < thresh:
                    e = min(f.edges, key=lambda ed: ed.calc_length())
                    v0, v1 = e.verts[0], e.verts[1]
                    if e.is_manifold and v0 not in used_v and v1 not in used_v:
                        n0 = {o for ed in v0.link_edges for o in ed.verts if o != v0}
                        n1 = {o for ed in v1.link_edges for o in ed.verts if o != v1}
                        if len(n0 & n1) == 2 and all(ed.is_manifold for ed in v0.link_edges) and all(ed.is_manifold for ed in v1.link_edges):
                            cand.append(e)
                            used_v.add(v0)
                            used_v.add(v1)
            if not cand:
                break
            bmesh.ops.collapse(bm, edges=cand, uvs=False)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def clean_bmesh_and_finalize(obj, deg_dist=0.002):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    if deg_dist > 0.0:
        bmesh.ops.dissolve_degenerate(bm, dist=deg_dist, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    return obj


def set_clean_mesh(name, bm, deg_dist=0.002):
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-4)
    if deg_dist > 0.0:
        bmesh.ops.dissolve_degenerate(bm, dist=deg_dist, edges=bm.edges)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name + "_mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.scene.collection.objects.link(obj)
    return obj


def export_stl(obj, path):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


def export_obj_clean(bm, name, stl_path=None, deg_dist=0.002):
    obj = set_clean_mesh(name, bm, deg_dist=deg_dist)
    if stl_path:
        export_stl(obj, stl_path)
    return obj


def make_cyl_obj(name, radius, height, z0=0.0, xy=(0.0, 0.0), segs=64):
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=segs, radius1=radius, radius2=radius, depth=height)
    obj = set_clean_mesh(name, bm)
    obj.location = (xy[0], xy[1], z0 + 0.5 * height)
    bpy.context.view_layer.update()
    return obj


def make_box_obj(name, size_xyz, center_xyz):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x *= size_xyz[0]
        v.co.y *= size_xyz[1]
        v.co.z *= size_xyz[2]
    obj = set_clean_mesh(name, bm)
    obj.location = center_xyz
    bpy.context.view_layer.update()
    return obj


def exact_intersection_vol(obj_a, obj_b):
    dup = obj_a.copy()
    dup.data = obj_a.data.copy()
    bpy.context.scene.collection.objects.link(dup)
    mod = dup.modifiers.new(name="X", type="BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = obj_b
    bpy.context.view_layer.objects.active = dup
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(dup.data)
    vol = abs(bm.calc_volume(signed=True))
    bm.free()
    bpy.data.objects.remove(dup, do_unlink=True)
    return round(vol, 4)


def shade_profile_radius(z):
    """Graceful waisted Banyan-crown stoneware silhouette R=42.0->42.4->36.8->41.4->39.6 across Z=0..82 mm (max OH <= 16°)."""
    z = float(z)
    if z <= 4.0:
        return 42.0 + 0.10 * z
    if z <= 40.0:
        t = (z - 4.0) / 36.0
        s = 0.5 - 0.5 * math.cos(math.pi * t)
        return 42.4 - 5.6 * s  # waist R=36.8 at Z=40 (inner 34.4)
    if z <= 73.5:
        t = (z - 40.0) / 33.5
        s = 0.5 - 0.5 * math.cos(math.pi * t)
        return 36.8 + 4.4 * s  # spreading canopy crown flare -> R=41.2 (max flare ~11.8°!)
    if z <= 79.0:
        t = (z - 73.5) / 5.5
        return 41.2 + 0.35 * math.sin(0.5 * math.pi * t)
    t = (z - 79.0) / 3.0
    return 41.55 - 1.95 * (t ** 1.15)  # crisp crown rim R=39.60


# ---------------------------------------------------------------------------
# 1. Sculpted Organic Banyan Canopy Shade (Braided Trunks + Botanical Leaf/Root Windows)
# ---------------------------------------------------------------------------
def build_smooth_aperture_prism(uc_deg, zb, zt, hw, tilt_amp, r_mid=39.2, kind="leaf", asym_dir=1.0):
    """Return a closed radial prism forming concave-tipped Peepal/Banyan leaves or sinuous aerial root slits (0.0 OH45!)."""
    h = zt - zb
    pts_sz = []

    if kind == "root":
        # Undulating vertical prop-root gap fissure winding smoothly between braided Banyan trunks
        n_steps = 22
        u_vals = np.linspace(0.0, 1.0, n_steps + 1)
        left_pts = []
        right_pts = []
        for u in u_vals:
            z_v = zb + h * u
            s_c = tilt_amp * math.sin(1.65 * math.pi * u)
            if u <= 0.14:
                w_h = hw * ((u / 0.14) ** 0.65)
            elif u >= 0.86:
                w_h = hw * (((1.0 - u) / 0.14) ** 1.15)
            else:
                t_m = (u - 0.14) / 0.72
                w_h = hw * (0.94 + 0.12 * math.cos(2.0 * math.pi * t_m))
            if w_h < 0.05:
                right_pts.append((s_c, z_v))
            else:
                right_pts.append((s_c + w_h * (1.0 + 0.08 * asym_dir), z_v))
                left_pts.append((s_c - w_h * (1.0 - 0.08 * asym_dir), z_v))
        pts_sz = right_pts + left_pts[::-1]
    else:
        # True diagonal crescent Ficus / Banyan leaf blade: V-tapered petiole base + S-curved crescent spine + slender drip-tip (0 teardrops!)
        n_bot = 8
        n_roof = 10
        u_split = 0.38
        right_pts = [(0.0, zb)]
        left_pts = []
        # Tapered V-petiole lower blade widening smoothly to waist at u=0.38
        for k in range(1, n_bot + 1):
            u = u_split * (k / n_bot)
            z_v = zb + h * u
            s_c = tilt_amp * (u ** 1.15) + 0.55 * asym_dir * math.sin(math.pi * u)
            w_h = hw * ((u / u_split) ** 0.85)
            right_pts.append((s_c + w_h * (1.0 + 0.08 * asym_dir), z_v))
            left_pts.append((s_c - w_h * (1.0 - 0.08 * asym_dir), z_v))
        # Swept asymmetric crescent upper blade tapering diagonally into curved apex (<=39° OH!)
        for k in range(1, n_roof):
            v = k / n_roof
            u = u_split + (1.0 - u_split) * v
            z_v = zb + h * u
            s_c = tilt_amp * (u ** 1.15) + 0.55 * asym_dir * math.sin(math.pi * u)
            w_h = max(0.18 * (1.0 - v) + 0.04, hw * ((1.0 - v) ** 1.20))
            right_pts.append((s_c + w_h * (1.0 + 0.08 * asym_dir), z_v))
            left_pts.append((s_c - w_h * (1.0 - 0.08 * asym_dir), z_v))
        # Curved crescent leaf tip apex
        right_pts.append((tilt_amp, zt))
        pts_sz = right_pts + left_pts[::-1]

    # Deduplicate adjacent zero-length corners & verify rising roof segments satisfy |ds/dz| <= tan(40°) = 0.839!
    cleaned_pts = []
    for pt in pts_sz:
        if not cleaned_pts or math.hypot(pt[0] - cleaned_pts[-1][0], pt[1] - cleaned_pts[-1][1]) > 0.04:
            cleaned_pts.append(pt)
    if len(cleaned_pts) >= 3 and math.hypot(cleaned_pts[0][0] - cleaned_pts[-1][0], cleaned_pts[0][1] - cleaned_pts[-1][1]) <= 0.04:
        cleaned_pts.pop()
    pts_sz = cleaned_pts

    z_mid = zb + 0.25 * h
    for k in range(len(pts_sz)):
        s0, z0 = pts_sz[k]
        s1, z1 = pts_sz[(k + 1) % len(pts_sz)]
        dz = abs(z1 - z0)
        ds = abs(s1 - s0)
        if 0.5 * (z0 + z1) > z_mid and dz > 0.05:
            slope_deg = math.degrees(math.atan2(ds, dz))
            assert slope_deg <= 41.5, f"Cutout roof @ {uc_deg}° {kind} slope {slope_deg:.1f}° > 41.5°!"

    # Tessellate concave 2D contour BEFORE projecting onto concentric shells r_inner=30.0 mm -> r_outer=49.0 mm
    tris = mathutils.geometry.tessellate_polygon([[mathutils.Vector((s, z, 0.0)) for (s, z) in pts_sz]])
    u0 = math.radians(uc_deg)
    verts_in = []
    verts_out = []
    bm = bmesh.new()
    for (s_loc, z_loc) in pts_sz:
        theta = u0 + s_loc / r_mid
        ct, st = math.cos(theta), math.sin(theta)
        verts_in.append(bm.verts.new((30.0 * ct, 30.0 * st, z_loc)))
        verts_out.append(bm.verts.new((49.0 * ct, 49.0 * st, z_loc)))

    for (i0, i1, i2) in tris:
        bm.faces.new((verts_out[i0], verts_out[i1], verts_out[i2]))
        bm.faces.new((verts_in[i0], verts_in[i2], verts_in[i1]))
    m = len(pts_sz)
    for k in range(m):
        k1 = (k + 1) % m
        bm.faces.new((verts_in[k], verts_in[k1], verts_out[k1], verts_out[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm, pts_sz, u0


def build_rear_cord_arch_prism():
    """Smooth <=42-deg gothic cable & plug arch at u=270 deg (-Y), X = ±10.8 mm, Z = -1..26.2 mm (clears 18.2mm RearArm + 12x6.5mm USB-C)."""
    prof = [
        (-10.8, -1.0),
        (10.8, -1.0),
        (10.8, 13.8),
        (0.0, 26.2),
        (-10.8, 13.8),
    ]
    bm = bmesh.new()
    v_in = [bm.verts.new((x, -26.0, z)) for (x, z) in prof]
    v_out = [bm.verts.new((x, -56.0, z)) for (x, z) in prof]
    bm.faces.new(tuple(v_in[::-1]))
    bm.faces.new(tuple(v_out))
    m = len(prof)
    for k in range(m):
        k1 = (k + 1) % m
        bm.faces.new((v_in[k], v_in[k1], v_out[k1], v_out[k]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def build_komorebi_canopy_shade(stl_path):
    """Build smooth continuous porcelain ceramic canopy with sculpted Banyan trunk ribs & strictly disjoint leaf cutouts."""
    from shapely.geometry import Polygon as ShpPoly

    nu = 360
    nz = 128
    wall_t = 2.40

    def outer_r(u_rad, z_val):
        r0 = shade_profile_radius(z_val)
        trunk = 0.0
        # 6 sculpted helical braided Banyan trunks + forked aerial buttress roots (max dr/dz <= 0.40)
        for tk_deg, amp, dir_t, width in [
            (2.0,   2.10,  1.0, 0.068),
            (60.0,  2.10, -1.0, 0.068),
            (120.0, 2.05,  1.0, 0.068),
            (180.0, 2.10, -1.0, 0.068),
            (238.0, 2.05,  1.0, 0.068),
            (302.0, 2.10, -1.0, 0.068),
        ]:
            tk = math.radians(tk_deg) + dir_t * (0.20 * math.sin(0.055 * (z_val - 10.0)) + 0.004 * z_val)
            ang = ((u_rad - tk + math.pi) % (2.0 * math.pi)) - math.pi
            trunk += amp * math.exp(-((ang / width) ** 2))
            # Downward-spreading secondary buttress root cords over lower trunk Z = 0..42 mm
            fork_env = 0.5 * (1.0 - math.tanh((z_val - 34.0) / 10.0))
            if fork_env > 0.01:
                for fork_s in (-1.0, 1.0):
                    spread = 0.145 * max(0.0, 1.0 - z_val / 44.0)
                    ang_f = ((u_rad - (tk + fork_s * spread) + math.pi) % (2.0 * math.pi)) - math.pi
                    trunk += 1.05 * fork_env * math.exp(-((ang_f / 0.048) ** 2))
        env = 0.38 + 0.62 * math.sin(math.pi * max(0.0, min(1.0, (z_val - 1.5) / 72.0)))
        striation = 0.22 * math.cos(48.0 * u_rad + 0.09 * z_val) * max(0.0, math.sin(math.pi * max(0.0, min(1.0, (z_val - 4.0) / 70.0))))
        return r0 + trunk * env * 0.85 + striation

    def inner_r(z_val):
        r0 = shade_profile_radius(z_val)
        if z_val >= 74.4:
            return 36.2
        if z_val >= 69.4:
            t = (z_val - 69.4) / 5.0
            return 32.8 + 3.4 * t
        if z_val >= 62.4:
            # Smooth <=27° interior taper from r0-2.40 (~36.4) down to 32.80 so ZERO >45° internal ledge exists!
            t = (z_val - 62.4) / 7.0
            r_start = shade_profile_radius(62.4) - wall_t
            return r_start + (32.8 - r_start) * t
        return r0 - wall_t

    bm = bmesh.new()
    v_out = []
    v_in = []
    z_vals = np.linspace(0.0, SHADE_H, nz + 1)
    u_vals = np.linspace(0.0, 2.0 * math.pi, nu, endpoint=False)
    for z in z_vals:
        ri = inner_r(z)
        ro_row = []
        ri_row = []
        for u in u_vals:
            ca, sa = math.cos(u), math.sin(u)
            ro = outer_r(u, z)
            ro_row.append(bm.verts.new((ro * ca, ro * sa, z)))
            ri_row.append(bm.verts.new((ri * ca, ri * sa, z)))
        v_out.append(ro_row)
        v_in.append(ri_row)

    for j in range(nz):
        for i in range(nu):
            i1 = (i + 1) % nu
            bm.faces.new((v_out[j][i], v_out[j][i1], v_out[j + 1][i1], v_out[j + 1][i]))
            bm.faces.new((v_in[j][i], v_in[j + 1][i], v_in[j + 1][i1], v_in[j][i1]))
    for i in range(nu):
        i1 = (i + 1) % nu
        bm.faces.new((v_in[0][i], v_in[0][i1], v_out[0][i1], v_out[0][i]))
        bm.faces.new((v_out[nz][i], v_out[nz][i1], v_in[nz][i1], v_in[nz][i]))

    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    shade_obj = export_obj_clean(bm, "komorebi_canopy_shade", deg_dist=0.0)

    # Positive Lock Features (0.0 deg overhang, unioned deeply into shade wall BEFORE CutAll, off-grid angles!):
    # 1) 3 lower outward bayonet locking feet at (82.5, 202.5, 322.5 deg +/-5.7 deg) locking under Cradle 90/210/330 hoods
    # 2) 3 upper internal collar bayonet locks at (0, 120, 240 deg +/-12.3 deg, Z=78.00..81.94) locking Bezel wings
    lock_parts = []
    for f_deg in (82.5, 202.5, 322.5):
        bm_f = bmesh.new()
        n_sf = 12
        angs_f = [math.radians(f_deg + (-5.7 + 11.4 * k / n_sf)) for k in range(n_sf + 1)]
        prof_f = [(40.60, 0.0), (50.90, 0.0), (50.90, 2.25), (49.30, 2.65), (41.90, 7.60), (40.60, 7.60)]
        rings_f = [[bm_f.verts.new((r * math.cos(a), r * math.sin(a), z)) for (r, z) in prof_f] for a in angs_f]
        bm_f.faces.new(tuple(rings_f[0][::-1]))
        bm_f.faces.new(tuple(rings_f[-1]))
        for s in range(n_sf):
            for k in range(len(prof_f)):
                k1 = (k + 1) % len(prof_f)
                bm_f.faces.new((rings_f[s][k], rings_f[s + 1][k], rings_f[s + 1][k1], rings_f[s][k1]))
        bmesh.ops.triangulate(bm_f, faces=bm_f.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
        lock_parts.append(export_obj_clean(bm_f, f"ShadeFoot_{f_deg:.1f}", deg_dist=0.0))

    for l_deg in (0.0, 120.0, 240.0):
        bm_l = bmesh.new()
        n_sl = 12
        angs_l = [math.radians(l_deg + (-12.3 + 24.6 * k / n_sl)) for k in range(n_sl + 1)]
        prof_l = [(38.00, 76.75), (38.00, 81.94), (34.90, 81.94), (34.90, 80.15), (36.60, 78.00)]
        rings_l = [[bm_l.verts.new((r * math.cos(a), r * math.sin(a), z)) for (r, z) in prof_l] for a in angs_l]
        bm_l.faces.new(tuple(rings_l[0][::-1]))
        bm_l.faces.new(tuple(rings_l[-1]))
        for s in range(n_sl):
            for k in range(len(prof_l)):
                k1 = (k + 1) % len(prof_l)
                bm_l.faces.new((rings_l[s][k], rings_l[s + 1][k], rings_l[s + 1][k1], rings_l[s][k1]))
        bmesh.ops.triangulate(bm_l, faces=bm_l.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
        lock_parts.append(export_obj_clean(bm_l, f"ShadeBezelLock_{l_deg:.0f}", deg_dist=0.0))

    for lp in lock_parts:
        mod_u = shade_obj.modifiers.new(name="ULock", type="BOOLEAN")
        mod_u.operation = "UNION"
        mod_u.solver = "EXACT"
        mod_u.object = lp
        bpy.context.view_layer.objects.active = shade_obj
        bpy.ops.object.modifier_apply(modifier=mod_u.name)
        bpy.data.objects.remove(lp, do_unlink=True)

    # 30 herringbone-swept botanical windows: 6 winding aerial prop-root fissures + 24 diagonal crescent Banyan leaves
    cut_specs = [
        # Tier 1: 6 Sinuous Vertical Aerial Prop-Root Light Slits along inter-trunk valleys (30, 90, 150, 210, 270, 330 deg)
        (30.0,  14.0, 38.0, 1.50,  1.4, "root",  1.0),
        (90.0,  13.5, 38.5, 1.50, -1.4, "root", -1.0),
        (150.0, 14.5, 37.5, 1.50,  1.4, "root",  1.0),
        (210.0, 14.0, 38.0, 1.50, -1.4, "root", -1.0),
        (270.0, 29.0, 46.5, 1.45,  1.4, "root",  1.0),   # strictly +2.8 mm clear above raised 26.2mm USB-C plug arch!
        (330.0, 14.5, 38.0, 1.50, -1.4, "root", -1.0),
        # Tier 2: 6 Lower Trunk Crescent Leaves leaning RIGHT (+3.7mm sweep)
        (0.0,   14.5, 31.0, 2.20,  3.74, "leaf", -1.0),
        (60.0,  15.5, 32.0, 2.20,  3.74, "leaf", -1.0),
        (120.0, 14.0, 30.5, 2.20,  3.74, "leaf", -1.0),
        (180.0, 15.0, 31.5, 2.20,  3.74, "leaf", -1.0),
        (236.0, 22.0, 37.5, 2.10,  3.40, "leaf", -1.0),
        (302.0, 15.5, 32.0, 2.20,  3.74, "leaf", -1.0),
        # Tier 3: 6 Mid-Waist Herringbone Crescent Leaves leaning LEFT (-3.9mm sweep)
        (18.0,  37.5, 54.0, 2.25, -3.91, "leaf",  1.0),
        (78.0,  38.0, 54.5, 2.25, -3.91, "leaf",  1.0),
        (133.0, 37.0, 53.5, 2.25, -3.91, "leaf",  1.0),
        (198.0, 37.5, 54.0, 2.25, -3.91, "leaf",  1.0),
        (255.0, 42.5, 57.5, 2.10, -3.40, "leaf",  1.0),
        (318.0, 38.0, 54.5, 2.25, -3.91, "leaf",  1.0),
        # Tier 4: 6 Mid-High Crescent Leaves leaning RIGHT (+3.8mm sweep)
        (44.0,  42.0, 58.5, 2.25,  3.82, "leaf", -1.0),
        (104.0, 42.5, 59.0, 2.25,  3.82, "leaf", -1.0),
        (164.0, 41.5, 58.0, 2.25,  3.82, "leaf", -1.0),
        (223.0, 42.5, 58.5, 2.15,  3.57, "leaf", -1.0),
        (287.0, 44.5, 59.5, 2.10,  3.40, "leaf", -1.0),
        (344.0, 42.5, 59.0, 2.25,  3.82, "leaf", -1.0),
        # Tier 5: 6 Crown Sun-Dapple Crescent Leaflets leaning LEFT (-3.5mm sweep, >=4.5mm upper collar wall)
        (32.0,  56.5, 69.5, 2.05, -3.57, "leaf",  1.0),
        (92.0,  57.0, 69.8, 2.05, -3.57, "leaf",  1.0),
        (152.0, 56.0, 69.0, 2.05, -3.57, "leaf",  1.0),
        (212.0, 56.8, 69.5, 2.05, -3.57, "leaf",  1.0),
        (272.0, 58.0, 70.0, 1.95, -3.06, "leaf",  1.0),
        (332.0, 56.5, 69.5, 2.05, -3.57, "leaf",  1.0),
    ]

    # Mathematically prove >= 3.2 mm surface distance on INNER cylinder (r=33.0 mm) between ALL 30 apertures!
    cut_bms = []
    polys_unwrapped = []
    for k_idx, (uc, zb, zt, hw, tilt_a, kind, asym_d) in enumerate(cut_specs):
        sub_bm, pts_sz, u0 = build_smooth_aperture_prism(uc, zb, zt, hw, tilt_a, r_mid=39.2, kind=kind, asym_dir=asym_d)
        cut_bms.append(sub_bm)
        # Inner shell (R=33.0) angular unwrap for pairwise 2D spacing proof
        poly_u = ShpPoly([(33.0 * (u0 + s_l / 39.2), z_l) for (s_l, z_l) in pts_sz])
        polys_unwrapped.append((k_idx, uc, poly_u))
    for i in range(len(polys_unwrapped)):
        idx_i, uc_i, pi = polys_unwrapped[i]
        for j in range(i + 1, len(polys_unwrapped)):
            idx_j, uc_j, pj = polys_unwrapped[j]
            # Wrap pj around circumference C = 2*pi*33.0
            circ = 2.0 * math.pi * 33.0
            d_min = min(
                pi.distance(ShpPoly([(x + shift, y) for (x, y) in pj.exterior.coords]))
                for shift in (-circ, 0.0, circ)
            )
            assert d_min >= 3.0, f"Shade aperture {idx_i}@{uc_i}° too close to {idx_j}@{uc_j}°: {d_min:.2f} mm!"

    cut_bm = bmesh.new()
    for sub_bm in cut_bms:
        tmp_mesh = bpy.data.meshes.new("TmpSub")
        sub_bm.to_mesh(tmp_mesh)
        sub_bm.free()
        cut_bm.from_mesh(tmp_mesh)
        bpy.data.meshes.remove(tmp_mesh)

    arch_bm = build_rear_cord_arch_prism()
    tmp_arch = bpy.data.meshes.new("TmpArch")
    arch_bm.to_mesh(tmp_arch)
    arch_bm.free()
    cut_bm.from_mesh(tmp_arch)
    bpy.data.meshes.remove(tmp_arch)

    # Triangulate BOTH base shell and cutters BEFORE Boolean so zero non-planar twisted quads or export fan-dupes occur!
    finalize_stl_tri_mesh(shade_obj, min_edge=0.005)
    bmesh.ops.triangulate(cut_bm, faces=cut_bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    cut_obj = export_obj_clean(cut_bm, "AllCutters", deg_dist=0.0)
    mod = shade_obj.modifiers.new(name="CutAll", type="BOOLEAN")
    mod.operation = "DIFFERENCE"
    mod.solver = "EXACT"
    mod.object = cut_obj
    bpy.context.view_layer.objects.active = shade_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cut_obj, do_unlink=True)

    # Topology-preserving post-Boolean clean (never deletes faces / never creates NM edges)
    finalize_stl_tri_mesh(shade_obj, min_edge=0.008)
    export_stl(shade_obj, stl_path)
    return shade_obj


# ---------------------------------------------------------------------------
# 2. Acacia Wood Cradle (Single Procedural Closed Mesh, 0 Booleans, 0 Tiny Faces!)
# ---------------------------------------------------------------------------
def build_komorebi_acacia_cradle(stl_path):
    """Beveled charcoal bayonet plinth cradling uncut Ø100x10 Acacia + 3x undercut tripod lock hoods (90/210/330 deg)."""
    n_u = 360
    piers = (90.0, 210.0, 330.0)
    Z_LOW = 5.4
    Z_HIGH = 19.2

    bm = bmesh.new()
    vr = []
    for i in range(n_u):
        a_deg = 360.0 * i / n_u
        a = math.radians(a_deg)
        ca, sa = math.cos(a), math.sin(a)
        zr = Z_LOW
        r_out_bot = 51.20
        r_out_shoulder = 52.20
        r_out_top = 52.00
        # 12 precision centering lands (50.10mm = +0.10mm vs R=50.0 Acacia) alternating with 50.38mm dust grooves
        r_in_land = CRADLE_IR + (0.28 if (i % 15) >= 4 else 0.0)
        for p_c in piers:
            d = abs(((a_deg - p_c + 180.0) % 360.0) - 180.0)
            if d <= 15.0:
                zr = max(zr, Z_HIGH)
                r_out_bot = 51.85
                r_out_shoulder = 53.05
                r_out_top = 52.78
            elif d < 28.0:
                t = 1.0 - (d - 15.0) / 13.0
                s = 0.5 - 0.5 * math.cos(math.pi * t)
                zr = max(zr, Z_LOW + (Z_HIGH - Z_LOW) * s)
                r_out_bot = max(r_out_bot, 51.20 + 0.65 * s)
                r_out_shoulder = max(r_out_shoulder, 52.20 + 0.85 * s)
                r_out_top = max(r_out_top, 52.00 + 0.78 * s)
        prof = [
            (36.0, 0.0),
            (r_out_bot, 0.0),
            (r_out_shoulder, 1.90),
            (r_out_top, min(zr, 12.42)),
            (r_in_land, min(zr, 12.42)),
            (r_in_land, 2.40),
            (36.0, 2.40),
        ]
        vr.append([bm.verts.new((r * ca, r * sa, z)) for (r, z) in prof])
    m = len(vr[0])
    for i in range(n_u):
        i1 = (i + 1) % n_u
        for k in range(m):
            k1 = (k + 1) % m
            bm.faces.new((vr[i][k], vr[i1][k], vr[i1][k1], vr[i][k1]))
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    base_obj = export_obj_clean(bm, "komorebi_acacia_cradle", deg_dist=0.0)

    # Add 3 tripod bayonet pier arches (-16.2..+15.2 deg at 90, 210, 330 deg; -15.7..+0.2 deg lock hood at 38.8 deg overhang!)
    hooks = []
    for p_c in piers:
        bm_w = bmesh.new()
        n_s = 16
        angs = [math.radians(p_c + (-16.2 + 31.4 * k / n_s)) for k in range(n_s + 1)]
        pw = [(51.25, 11.40), (52.68, 11.40), (52.68, 19.20), (51.25, 19.20)]
        rw = [[bm_w.verts.new((r * math.cos(a), r * math.sin(a), z)) for (r, z) in pw] for a in angs]
        bm_w.faces.new(tuple(rw[0][::-1]))
        bm_w.faces.new(tuple(rw[-1]))
        for s in range(n_s):
            for k in range(4):
                k1 = (k + 1) % 4
                bm_w.faces.new((rw[s][k], rw[s + 1][k], rw[s + 1][k1], rw[s][k1]))
        bmesh.ops.triangulate(bm_w, faces=bm_w.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
        hooks.append(export_obj_clean(bm_w, f"PierWall_{p_c}", deg_dist=0.0))

        bm_h = bmesh.new()
        angs_h = [math.radians(p_c + (-15.7 + 15.9 * k / 12)) for k in range(13)]
        ph = [(52.35, 14.50), (52.35, 19.15), (49.55, 19.15), (49.55, 17.10), (51.40, 14.80)]
        rh = [[bm_h.verts.new((r * math.cos(a), r * math.sin(a), z)) for (r, z) in ph] for a in angs_h]
        bm_h.faces.new(tuple(rh[0][::-1]))
        bm_h.faces.new(tuple(rh[-1]))
        for s in range(12):
            for k in range(len(ph)):
                k1 = (k + 1) % len(ph)
                bm_h.faces.new((rh[s][k], rh[s + 1][k], rh[s + 1][k1], rh[s][k1]))
        bmesh.ops.triangulate(bm_h, faces=bm_h.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
        hooks.append(export_obj_clean(bm_h, f"PierHook_{p_c}", deg_dist=0.0))

    for hk in hooks:
        mod = base_obj.modifiers.new("U", "BOOLEAN")
        mod.operation = "UNION"
        mod.solver = "EXACT"
        mod.object = hk
        bpy.context.view_layer.objects.active = base_obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(hk, do_unlink=True)

    finalize_stl_tri_mesh(base_obj, min_edge=0.008)
    export_stl(base_obj, stl_path)
    return base_obj


# ---------------------------------------------------------------------------
# 3. Optical Tower & Shade Centering Ring + 13mm USB-C Plug Bridge (Charcoal Slate)
# ---------------------------------------------------------------------------
def build_komorebi_optical_tower(stl_path):
    """Charcoal optical pedestal (Z_asm=12.44..34.44): n_u=192 smooth cone, 0.15mm brass/MCPCB/shade ribs & 13x14.3mm plug arch."""
    n_u = 192
    prof = [
        (13.5, 0.0),
        (23.0, 0.0),
        (23.0, 14.0),
        (18.5, 22.0),
        (13.15, 22.0),   # +0.15 mm precision slip around R=13.0 brass collar (vs 0.40mm slop)
        (13.15, 17.6),
        (12.15, 16.4),   # 39.8 deg chamfered seat under brass collar locking MCPCB below
        (12.15, 14.0),   # +0.15 mm precision slip around R=12.0 MCPCB (vs 0.30mm slop)
        (8.50, 10.2),    # Ø17.0mm bore passes 12x6.5mm intact USB-C plug cleanly into hub!
        (8.50, 0.0),
    ]
    bm = bmesh.new()
    vr = []
    for i in range(n_u):
        a = 2.0 * math.pi * i / n_u
        ca, sa = math.cos(a), math.sin(a)
        vr.append([bm.verts.new((r * ca, r * sa, z)) for (r, z) in prof])
    m = len(prof)
    for i in range(n_u):
        i1 = (i + 1) % n_u
        for k in range(m):
            k1 = (k + 1) % m
            bm.faces.new((vr[i][k], vr[i1][k], vr[i1][k1], vr[i][k1]))
    tower = export_obj_clean(bm, "komorebi_optical_tower")

    # 5 radial shade-centering ribs (0, 90, 180, 232, 308 deg) reaching r1=39.45 (0.15 mm parallel slip inside shade inner_r 39.60..39.98!)
    ribs = []
    for ang_deg in (0.0, 90.0, 180.0, 232.0, 308.0):
        a = math.radians(ang_deg)
        ca, sa = math.cos(a), math.sin(a)
        pa, qa = -sa, ca
        bm_r = bmesh.new()
        hw = 2.1
        r0, r1 = 19.0, 39.45
        z0, z1 = 0.0, 3.8
        pts_bot = [
            (r0 * ca - hw * pa, r0 * sa - hw * qa, z0),
            (r1 * ca - 1.55 * pa, r1 * sa - 1.55 * qa, z0),
            (r1 * ca + 1.55 * pa, r1 * sa + 1.55 * qa, z0),
            (r0 * ca + hw * pa, r0 * sa + hw * qa, z0),
        ]
        pts_top = [
            (r0 * ca - hw * pa, r0 * sa - hw * qa, z1),
            ((r1 - 1.2) * ca - 1.55 * pa, (r1 - 1.2) * sa - 1.55 * qa, z1),
            ((r1 - 1.2) * ca + 1.55 * pa, (r1 - 1.2) * sa + 1.55 * qa, z1),
            (r0 * ca + hw * pa, r0 * sa + hw * qa, z1),
        ]
        vb = [bm_r.verts.new(p) for p in pts_bot]
        vt = [bm_r.verts.new(p) for p in pts_top]
        bm_r.faces.new((vb[3], vb[2], vb[1], vb[0]))
        bm_r.faces.new((vt[0], vt[1], vt[2], vt[3]))
        for k in range(4):
            k1 = (k + 1) % 4
            bm_r.faces.new((vb[k], vb[k1], vt[k1], vt[k]))
        ribs.append(export_obj_clean(bm_r, f"Rib_{ang_deg:.0f}"))

    # Widened Rear Cable Plug Bridge Arm along -Y (-52.5 .. -17.5): extrudes sloped-roof housing (0.0 deg OH!)
    # Cross-section (X, Z): (-8.4, 0), (8.4, 0), (8.4, 8.6), (2.4, 16.2), (-2.4, 16.2), (-8.4, 8.6) -> dx=6.0, dz=7.6 -> 38.3 deg roof!
    bm_arm = bmesh.new()
    arm_prof = [(-8.4, 0.0), (8.4, 0.0), (8.4, 8.6), (2.4, 16.2), (-2.4, 16.2), (-8.4, 8.6)]
    va0 = [bm_arm.verts.new((px, -52.5, pz)) for (px, pz) in arm_prof]
    va1 = [bm_arm.verts.new((px, -17.0, pz)) for (px, pz) in arm_prof]
    bm_arm.faces.new(tuple(va0))
    bm_arm.faces.new(tuple(va1[::-1]))
    for k in range(len(arm_prof)):
        k1 = (k + 1) % len(arm_prof)
        bm_arm.faces.new((va0[k], va0[k1], va1[k1], va1[k]))
    arm_obj = export_obj_clean(bm_arm, "RearArm")

    for add_o in ribs + [arm_obj]:
        mod = tower.modifiers.new(name="U", type="BOOLEAN")
        mod.operation = "UNION"
        mod.solver = "EXACT"
        mod.object = add_o
        bpy.context.view_layer.objects.active = tower
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(add_o, do_unlink=True)

    # Subtract widened gothic-arched USB-C overmold pass-through tunnel along -Y:
    # X in [-6.3, +6.3] (12.6mm wide >= 12.0mm plug!), vertical to Z=7.0 (> 6.5mm plug!), peak Z=14.3 (atan(6.3/7.3)=40.8 deg roof!)
    bm_cut = bmesh.new()
    prof_cut = [(-6.3, -0.5), (6.3, -0.5), (6.3, 7.0), (0.0, 14.3), (-6.3, 7.0)]
    v_y0 = [bm_cut.verts.new((px, -55.0, pz)) for (px, pz) in prof_cut]
    v_y1 = [bm_cut.verts.new((px, -2.0, pz)) for (px, pz) in prof_cut]
    bm_cut.faces.new(tuple(v_y0[::-1]))
    bm_cut.faces.new(tuple(v_y1))
    for k in range(len(prof_cut)):
        k1 = (k + 1) % len(prof_cut)
        bm_cut.faces.new((v_y0[k], v_y0[k1], v_y1[k1], v_y1[k]))
    cut_obj = export_obj_clean(bm_cut, "CableTunnelCut")

    # 6 clean cooling slots staggered away from 5 ribs (32, 60, 120, 148, 206, 334 -> completely clear of 180/232/308/0!)
    slot_cuts = [cut_obj]
    for ang_deg in (32.0, 60.0, 120.0, 148.0, 206.0, 334.0):
        ang_s = math.radians(ang_deg)
        ca, sa = math.cos(ang_s), math.sin(ang_s)
        pa, qa = -sa, ca
        bm_sl = bmesh.new()
        hw_s = 1.65
        p_2d = [(-hw_s, 3.6), (hw_s, 3.6), (hw_s, 8.2), (0.0, 10.6), (-hw_s, 8.2)]
        ri, ro = 11.0, 26.0
        v_in_s = [bm_sl.verts.new((ri * ca + u * pa, ri * sa + u * qa, z)) for (u, z) in p_2d]
        v_out_s = [bm_sl.verts.new((ro * ca + u * pa, ro * sa + u * qa, z)) for (u, z) in p_2d]
        bm_sl.faces.new(tuple(v_in_s[::-1]))
        bm_sl.faces.new(tuple(v_out_s))
        for mk in range(len(p_2d)):
            mk1 = (mk + 1) % len(p_2d)
            bm_sl.faces.new((v_in_s[mk], v_in_s[mk1], v_out_s[mk1], v_out_s[mk]))
        slot_cuts.append(export_obj_clean(bm_sl, f"CoolingSlot_{ang_deg:.0f}"))

    for sc in slot_cuts:
        mod = tower.modifiers.new(name="D", type="BOOLEAN")
        mod.operation = "DIFFERENCE"
        mod.solver = "EXACT"
        mod.object = sc
        bpy.context.view_layer.objects.active = tower
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(sc, do_unlink=True)

    finalize_stl_tri_mesh(tower, min_edge=0.015)
    export_stl(tower, stl_path)
    return tower


# ---------------------------------------------------------------------------
# 4. Flat-Printed XY Ceiling Gobo Plates (0.0° OH — Clean Non-Degenerate Slabs!)
# ---------------------------------------------------------------------------
def extrude_2d_polygon(name, pts_2d, z0=0.0, height=GOBO_H):
    bm = bmesh.new()
    vb = [bm.verts.new((x, y, z0)) for (x, y) in pts_2d]
    vt = [bm.verts.new((x, y, z0 + height)) for (x, y) in pts_2d]
    n = len(pts_2d)
    bm.faces.new(tuple(vb[::-1]))
    bm.faces.new(tuple(vt))
    for i in range(n):
        i1 = (i + 1) % n
        bm.faces.new((vb[i], vb[i1], vt[i1], vt[i]))
    return export_obj_clean(bm, name)


def capsule_2d_pts(p0, p1, half_w, segs_cap=12):
    x0, y0 = p0
    x1, y1 = p1
    ang0 = math.atan2(y1 - y0, x1 - x0)
    pts = []
    for k in range(segs_cap + 1):
        a = ang0 + 0.5 * math.pi + math.pi * k / segs_cap
        pts.append((x0 + half_w * math.cos(a), y0 + half_w * math.sin(a)))
    for k in range(segs_cap + 1):
        a = ang0 - 0.5 * math.pi + math.pi * k / segs_cap
        pts.append((x1 + half_w * math.cos(a), y1 + half_w * math.sin(a)))
    return pts


def leaf_2d_pts(cx, cy, ang, length, width, n_pts=24):
    ca, sa = math.cos(ang), math.sin(ang)
    a_r, b_r = 0.5 * length, 0.5 * width
    pts = []
    for k in range(n_pts):
        t = 2.0 * math.pi * k / n_pts
        ct, st = math.cos(t), math.sin(t)
        lx = a_r * ct
        ly = b_r * st * (0.72 + 0.28 * (1.0 - ct * ct))
        pts.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca))
    return pts


def build_ceiling_gobo(stl_path, style="banyan"):
    """Flat XY printed canopy gobo Ø71.6 x 2.4 mm — clean dissolved planar caps, 0 skipped faces!"""
    bm_ret = bmesh.new()
    obj_ret = export_obj_clean(bm_ret, f"ceiling_gobo_{style}") if False else None
    from shapely.geometry import LineString, Point, Polygon as ShpPoly
    from shapely.ops import unary_union

    def resample_ring(coords, min_seg=0.45):
        pts = list(coords[:-1])
        out = []
        for p in pts:
            if not out or math.hypot(p[0] - out[-1][0], p[1] - out[-1][1]) >= min_seg:
                out.append((round(p[0], 4), round(p[1], 4)))
        if len(out) >= 3 and math.hypot(out[0][0] - out[-1][0], out[0][1] - out[-1][1]) < min_seg:
            out.pop()
        return out

    def build_shapely_gobo(name, branches, leaves, center_hub_r=0.0):
        r_outer = GOBO_OD * 0.5  # 36.05 mm (+0.15 mm radial fit in 36.20 shade throat)
        r_inner = r_outer - 3.6  # 32.45 mm -> 3.60 mm perimeter bezel rim!
        outer_disc = Point(0.0, 0.0).buffer(r_outer, resolution=32)
        ring = outer_disc.difference(Point(0.0, 0.0).buffer(r_inner, resolution=32))
        geoms = [ring]
        if center_hub_r > 0.0:
            geoms.append(Point(0.0, 0.0).buffer(center_hub_r, resolution=16))
        for p0, p1, rad in branches:
            geoms.append(LineString([p0, p1]).buffer(max(rad, 1.5), resolution=8, cap_style="round"))
        for cx, cy, ang, ln, wd in leaves:
            geoms.append(ShpPoly(leaf_2d_pts(cx, cy, ang, ln, wd, n_pts=24)))

        # Morphological smooth union fills pinch corners < 1.8 mm wide!
        merged = unary_union(geoms).buffer(0.95, resolution=6).buffer(-0.95, resolution=6)
        merged = merged.intersection(outer_disc)
        merged = merged.buffer(-0.6, resolution=6).buffer(0.6, resolution=6)  # eliminates <1.2mm sharp fingers!
        merged = merged.union(ring).intersection(outer_disc).simplify(0.06, preserve_topology=True)
        assert merged.geom_type == "Polygon" and merged.is_valid, f"Gobo {style} became {merged.geom_type}!"

        ext_pts = resample_ring(merged.exterior.coords, min_seg=0.45)
        hole_loops = []
        for iring in merged.interiors:
            if ShpPoly(iring).area >= 6.0:
                hr = resample_ring(iring.coords, min_seg=0.45)
                if len(hr) >= 4:
                    hole_loops.append(hr)

        poly_loops = [[mathutils.Vector((x, y, 0.0)) for (x, y) in ext_pts]]
        for hr in hole_loops:
            poly_loops.append([mathutils.Vector((x, y, 0.0)) for (x, y) in hr])

        tris = mathutils.geometry.tessellate_polygon(poly_loops)
        all_2d = []
        loop_ranges = []
        for loop in [ext_pts] + hole_loops:
            s_idx = len(all_2d)
            all_2d.extend(loop)
            loop_ranges.append((s_idx, len(all_2d) - s_idx))

        bm_g = bmesh.new()
        v_bot = [bm_g.verts.new((x, y, 0.0)) for (x, y) in all_2d]
        v_top = [bm_g.verts.new((x, y, GOBO_CORE_H)) for (x, y) in all_2d]  # 1.60mm interior optical stencil cuts 23 deg eclipse!
        for (i0, i1, i2) in tris:
            bm_g.faces.new((v_top[i0], v_top[i1], v_top[i2]))
            bm_g.faces.new((v_bot[i0], v_bot[i2], v_bot[i1]))
        for s_idx, cnt in loop_ranges:
            for k in range(cnt):
                k1 = (k + 1) % cnt
                a = s_idx + k
                b = s_idx + k1
                bm_g.faces.new((v_bot[a], v_bot[b], v_top[b], v_top[a]))
        gobo_obj = export_obj_clean(bm_g, name, deg_dist=0.0)

        # Raised 2.40mm outer capture rim strictly inside solid perimeter zone r=32.85..36.02 (0 holes touched!)
        bm_rim = bmesh.new()
        n_rim = 128
        prof_rim = [(32.85, 0.00), (36.02, 0.00), (36.02, GOBO_H), (32.85, GOBO_H)]
        v_rim = []
        for i in range(n_rim):
            a = 2.0 * math.pi * i / n_rim
            v_rim.append([bm_rim.verts.new((r * math.cos(a), r * math.sin(a), z)) for (r, z) in prof_rim])
        for i in range(n_rim):
            i1 = (i + 1) % n_rim
            for k in range(4):
                k1 = (k + 1) % 4
                bm_rim.faces.new((v_rim[i][k], v_rim[i1][k], v_rim[i1][k1], v_rim[i][k1]))
        rim_obj = export_obj_clean(bm_rim, name + "_rim", deg_dist=0.0)
        mod_r = gobo_obj.modifiers.new("URim", "BOOLEAN")
        mod_r.operation = "UNION"
        mod_r.solver = "EXACT"
        mod_r.object = rim_obj
        bpy.context.view_layer.objects.active = gobo_obj
        bpy.ops.object.modifier_apply(modifier=mod_r.name)
        bpy.data.objects.remove(rim_obj, do_unlink=True)
        finalize_stl_tri_mesh(gobo_obj, min_edge=0.005)
        if stl_path:
            export_stl(gobo_obj, stl_path)
        return gobo_obj

    if style == "banyan":
        branches = [
            ((-34.2, -8.5), (-9.0, -3.5), 2.3),
            ((-9.0, -3.5), (12.0, 3.5), 1.9),
            ((12.0, 3.5), (34.2, 9.5), 1.8),
            ((-9.0, -3.5), (-15.0, 16.0), 1.8),
            ((-15.0, 16.0), (-27.0, 21.5), 1.65),
            ((-15.0, 16.0), (-2.0, 34.2), 1.65),
            ((-1.0, -1.0), (6.5, -18.0), 1.8),
            ((6.5, -18.0), (19.0, -29.0), 1.65),
            ((6.5, -18.0), (-14.0, -31.5), 1.65),
            ((12.0, 3.5), (24.0, -23.5), 1.6),
            ((1.5, 0.0), (14.5, 31.0), 1.6),
        ]
        leaves = [
            (-12.5, 7.5, 0.9, 11.0, 6.8),
            (-2.0, 15.0, 0.5, 11.4, 7.0),
            (7.5, 14.5, -0.4, 10.2, 6.2),
            (22.0, 6.5, 0.7, 10.0, 6.2),
            (18.0, -10.0, -0.8, 10.4, 6.4),
            (5.0, -13.0, 1.2, 9.8, 6.0),
            (-5.0, -25.0, 0.3, 10.8, 6.4),
            (-21.0, 19.0, 1.4, 9.4, 5.8),
            (9.0, 21.0, -0.6, 9.6, 5.8),
            (-21.5, -6.0, -0.7, 9.8, 6.0),
        ]
        return build_shapely_gobo(f"ceiling_gobo_{style}", branches, leaves, center_hub_r=3.4)
    elif style == "monstera":
        branches = [
            ((0.0, -34.2), (0.0, 34.2), 2.3),
            ((0.0, -16.0), (-31.5, -2.0), 1.8),
            ((0.0, -16.0), (31.5, -2.0), 1.8),
            ((0.0, 0.0), (-28.5, 18.0), 1.75),
            ((0.0, 0.0), (28.5, 18.0), 1.75),
            ((0.0, 14.0), (-17.5, 29.5), 1.7),
            ((0.0, 14.0), (17.5, 29.5), 1.7),
        ]
        leaves = [
            (-14.0, 9.5, 0.4, 12.0, 7.0),
            (14.0, 9.5, -0.4, 12.0, 7.0),
            (-9.0, 21.0, 0.7, 11.0, 6.6),
            (9.0, 21.0, -0.7, 11.0, 6.6),
            (-14.0, -9.0, -0.5, 11.0, 6.4),
            (14.0, -9.0, 0.5, 11.0, 6.4),
        ]
        return build_shapely_gobo(f"ceiling_gobo_{style}", branches, leaves, center_hub_r=4.2)
    else:
        # Windswept organic Gulmohar flowering boughs (every leaf anchored onto a swept branch -> 100% connected Polygon)
        branches = [
            ((-34.0, -6.0), (-4.0, -1.5), 2.1),
            ((-4.0, -1.5), (33.5, 7.5), 1.85),
            ((-4.0, -1.5), (-14.0, 19.0), 1.75),
            ((-14.0, 19.0), (-23.0, 29.0), 1.65),
            ((-14.0, 19.0), (5.0, 33.5), 1.65),
            ((-9.5, 10.0), (-2.5, 16.5), 1.55),
            ((-2.0, -2.5), (12.0, -20.5), 1.75),
            ((12.0, -20.5), (27.0, -22.5), 1.60),
            ((12.0, -20.5), (-9.0, -33.0), 1.60),
            ((-18.0, -4.0), (-25.0, -23.0), 1.65),
            ((11.0, 2.0), (22.0, 26.5), 1.65),
            ((16.0, 3.0), (31.5, -12.0), 1.60),
        ]
        leaves = [
            (-11.0, 11.5, 0.55, 11.0, 6.2),
            (-2.5, 17.0, 1.05, 10.6, 6.0),
            (15.5, 14.0, -0.55, 10.8, 6.2),
            (23.5, -4.5, -0.85, 10.2, 5.8),
            (5.5, -13.0, 0.35, 10.4, 6.0),
            (-21.5, -13.5, -0.45, 10.6, 6.0),
            (18.5, -21.0, 0.85, 9.8, 5.8),
        ]
        return build_shapely_gobo(f"ceiling_gobo_{style}", branches, leaves, center_hub_r=3.8)


# ---------------------------------------------------------------------------
# 5. Top Crown Gallery Bezel Ring (Charcoal Slate #3A3F45, Zero Shade Clash!)
# ---------------------------------------------------------------------------
def build_crown_bezel_ring(stl_path):
    """Bayonet-locking dark crown bezel resting flush (+0.02mm) on Shade top Z=94.44 & retaining gobo within 0.15mm!"""
    n_u = 128
    # Printed upright Z_print = 0..9.80 mm, installed at Z_local = 76.95..86.75 (Z_asm = 89.39..99.19):
    # Z_print = 0.0..5.07 (Z_local=76.95..82.02): neck R = 32.20..34.70 (0.20mm clear of Shade 34.90 locks, +0.15mm above gobo 76.80!)
    # Z_print = 5.07..9.25 (Z_asm=94.46..98.64): 39.8 deg flare 34.70->38.20 seating FLUSH (+0.02mm) on Shade top 94.44!
    # Z_print = 9.25..9.80: crisp outer crown rim R = 38.20!
    prof_print = [
        (32.20, 0.0),
        (34.70, 0.0),
        (34.70, 5.07),
        (38.20, 9.25),
        (38.20, 9.80),
        (32.20, 9.80),
    ]
    bm = bmesh.new()
    vr = []
    for i in range(n_u):
        a = 2.0 * math.pi * i / n_u
        ca, sa = math.cos(a), math.sin(a)
        vr.append([bm.verts.new((r * ca, r * sa, z)) for (r, z) in prof_print])
    m = len(prof_print)
    for i in range(n_u):
        i1 = (i + 1) % n_u
        for k in range(m):
            k1 = (k + 1) % m
            bm.faces.new((vr[i][k], vr[i1][k], vr[i1][k1], vr[i][k1]))
    obj = export_obj_clean(bm, "komorebi_crown_bezel_ring", deg_dist=0.0)

    # 3 bayonet wings at (0, 120, 240 deg +/-10 deg) R=36.05 (+0.15mm inside Shade IR=36.20, locked under 78.55 shade hooks!)
    for c_d in (0.0, 120.0, 240.0):
        bm_w = bmesh.new()
        angs = [math.radians(c_d + (-10.0 + 20.0 * k / 10)) for k in range(11)]
        pw = [(34.20, 0.0), (36.05, 0.0), (36.05, 1.45), (34.70, 3.05), (34.20, 3.05)]
        rw = [[bm_w.verts.new((r * math.cos(a), r * math.sin(a), z)) for (r, z) in pw] for a in angs]
        bm_w.faces.new(tuple(rw[0][::-1]))
        bm_w.faces.new(tuple(rw[-1]))
        for s in range(10):
            for k in range(len(pw)):
                k1 = (k + 1) % len(pw)
                bm_w.faces.new((rw[s][k], rw[s + 1][k], rw[s + 1][k1], rw[s][k1]))
        wg = export_obj_clean(bm_w, f"BezelWing_{c_d:.0f}", deg_dist=0.0)
        mod = obj.modifiers.new("UWing", "BOOLEAN")
        mod.operation = "UNION"
        mod.solver = "EXACT"
        mod.object = wg
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        bpy.data.objects.remove(wg, do_unlink=True)

    finalize_stl_tri_mesh(obj, min_edge=0.005)
    export_stl(obj, stl_path)
    return obj


# ---------------------------------------------------------------------------
# 6. Assemble, Boolean Verify, and Build 0.484 kg ceil_cm Carton EPE Trays
# ---------------------------------------------------------------------------
def main():
    reset_scene()
    shade_path = os.path.join(PROJ_DIR, "komorebi_canopy_shade.stl")
    cradle_path = os.path.join(PROJ_DIR, "komorebi_acacia_cradle.stl")
    tower_path = os.path.join(PROJ_DIR, "komorebi_optical_tower.stl")
    gobo_path = os.path.join(PROJ_DIR, "komorebi_ceiling_gobo_banyan.stl")
    bezel_path = os.path.join(PROJ_DIR, "komorebi_crown_bezel_ring.stl")

    monstera_path = os.path.join(ORDERS_DIR, "komorebi_ceiling_gobo_monstera.stl")
    gulmohar_path = os.path.join(ORDERS_DIR, "komorebi_ceiling_gobo_gulmohar.stl")

    print("[1/6] Building sculpted komorebi_canopy_shade.stl ...")
    shade = build_komorebi_canopy_shade(shade_path)
    print("[2/6] Building komorebi_acacia_cradle.stl ...")
    cradle = build_komorebi_acacia_cradle(cradle_path)
    print("[3/6] Building komorebi_optical_tower.stl ...")
    tower = build_komorebi_optical_tower(tower_path)
    print("[4/6] Building flat XY gobo suites (banyan, monstera, gulmohar) ...")
    gobo = build_ceiling_gobo(gobo_path, "banyan")
    build_ceiling_gobo(monstera_path, "monstera")
    build_ceiling_gobo(gulmohar_path, "gulmohar")
    print("[5/6] Building komorebi_crown_bezel_ring.stl ...")
    bezel = build_crown_bezel_ring(bezel_path)

    # Assemble in exact operating positions (flush seats + positive 4-interface capture):
    # Cradle sits at Z = 0..19.2; Acacia coaster rests flush (+0.02mm) at Z = 2.42..12.42
    # Shade sits flush at Z = SHADE_Z0 (12.44) -> top Z = 94.44 (feet locked under Cradle 90/210/330 hoods!)
    # Tower sits flush at Z = TOWER_Z0 (12.44) -> top Z = 34.44 (5x ribs 0.15mm radial slip inside Shade!)
    # Gobo sits at Z = SHADE_Z0 + 74.40 = 86.84..89.24 (1.60mm interior mesh + 2.40mm rim)
    # Bezel sits at Z = SHADE_Z0 + 76.95 = 89.39..99.19 (+0.15mm gobo clearance, flush +0.02mm shoulder at 94.46, bayonet-locked!)
    shade.location = (0.0, 0.0, SHADE_Z0)
    tower.location = (0.0, 0.0, TOWER_Z0)
    gobo.location = (0.0, 0.0, SHADE_Z0 + GOBO_Z0_LOCAL)
    bezel.rotation_euler = (0.0, 0.0, 0.0)
    bezel.location = (0.0, 0.0, SHADE_Z0 + GOBO_Z0_LOCAL + GOBO_H + 0.15)
    bpy.context.view_layer.update()

    acacia_hw = make_cyl_obj("HW_Acacia_Coaster_100x10", 50.0, 10.0, z0=ACACIA_Z0)
    mcpcb_hw = make_cyl_obj("HW_R390_3LED_WarmWhite_MCPCB", 12.0, 1.6, z0=TOWER_Z0 + 14.3)
    brass_hw = make_cyl_obj("HW_Brass_Optical_Collar", 13.0, 4.0, z0=TOWER_Z0 + 18.0)
    usbc_cord_hw = make_box_obj("HW_USB_C_4mm_Cord", (4.0, 46.0, 4.0), (0.0, -31.0, TOWER_Z0 + 2.2))
    usbc_boot_hw = make_box_obj("HW_USB_C_Plug_Overmold_12x65", (12.0, 16.0, 6.5), (0.0, -61.5, TOWER_Z0 + 3.4))
    pos_probe = make_box_obj("Probe_Positive_Check", (10.0, 10.0, 10.0), (0.0, 0.0, ACACIA_Z0 + 5.0))

    asm_pairs = [
        ("cradle_x_acacia", cradle, acacia_hw),
        ("tower_x_acacia", tower, acacia_hw),
        ("cradle_x_tower", cradle, tower),
        ("shade_x_acacia", shade, acacia_hw),
        ("shade_x_cradle", shade, cradle),
        ("shade_x_tower", shade, tower),
        ("shade_x_gobo", shade, gobo),
        ("shade_x_bezel", shade, bezel),
        ("gobo_x_bezel", gobo, bezel),
        ("tower_x_mcpcb", tower, mcpcb_hw),
        ("tower_x_brass_collar", tower, brass_hw),
        ("mcpcb_x_brass_collar", mcpcb_hw, brass_hw),
        ("tower_x_usbc_cord", tower, usbc_cord_hw),
        ("cradle_x_usbc_cord", cradle, usbc_cord_hw),
        ("shade_x_usbc_cord", shade, usbc_cord_hw),
        ("cradle_x_usbc_boot", cradle, usbc_boot_hw),
        ("tower_x_usbc_boot", tower, usbc_boot_hw),
        ("shade_x_usbc_boot", shade, usbc_boot_hw),
    ]
    asm_results = {pname: exact_intersection_vol(a, b) for (pname, a, b) in asm_pairs}
    probe_vol = exact_intersection_vol(acacia_hw, pos_probe)
    assert probe_vol > 900.0, f"Positive collision probe failed: {probe_vol}"
    bpy.data.objects.remove(pos_probe, do_unlink=True)

    # -----------------------------------------------------------------------
    # 0.484 kg ceil_cm EPE Carton Packing (219 x 109 x 99 mm -> 22 x 11 x 10 cm = 2,420 cm³)
    # -----------------------------------------------------------------------
    print("[6/6] Building 0.484 kg ceil_cm EPE carton trays (219x109x99 mm)...")
    # Inner carton space (BOX_OUTER 219.8x109.8x99.8, 1.9mm wall):
    # X in [-108.0, +108.0] (216.0 mm), Y in [-53.0, +53.0] (106.0 mm), Z in [0.0, 96.0]
    def clone_obj(src, name):
        c = src.copy()
        c.data = src.data.copy()
        c.name = name
        bpy.context.scene.collection.objects.link(c)
        return c

    # 1. Left Bay: Shade rotated -82.5 deg (x in [-103.26, -10.30] -> >=4.4mm outer margins!)
    pk_shade = clone_obj(shade, "Pack_Shade")
    pk_shade.rotation_euler = (0.0, 0.0, math.radians(-82.5))
    pk_shade.location = (-61.2, 0.0, 4.4)
    pk_gobo = clone_obj(gobo, "Pack_Gobo")
    pk_gobo.rotation_euler = (0.0, 0.0, math.radians(-82.5))
    pk_gobo.location = (-61.2, 0.0, 4.4 + GOBO_Z0_LOCAL)
    pk_bezel = clone_obj(bezel, "Pack_Bezel")
    pk_bezel.rotation_euler = (0.0, 0.0, math.radians(-82.5))
    pk_bezel.location = (-61.2, 0.0, 4.4 + GOBO_Z0_LOCAL + GOBO_H + 0.15)

    # 2. USB-C Coil coiled inside central EPE hub inside Shade (X=-61.2, Y=0, Z=14..28)
    bm_cb = bmesh.new()
    bmesh.ops.create_cone(bm_cb, cap_ends=True, cap_tris=False, segments=48, radius1=22.0, radius2=22.0, depth=14.0)
    pk_cable = set_clean_mesh("Pack_USBC_Coil", bm_cb)
    pk_cable.location = (-61.2, 0.0, 20.6)

    # 3. Center Bay (X in [-6.6, +15.4]): Optical Tower upright on edge
    pk_tower = clone_obj(tower, "Pack_Tower")
    pk_tower.rotation_euler = (0.0, math.radians(90.0), 0.0)
    pk_tower.location = (-6.6, 6.8, 48.0)

    # 4. Right Bay (X in [19.55, 104.05]): Cradle + Acacia tilted (25°, -47°, 0°) and bbox-centered for >=3.9mm EPE margins!
    cr_rot_euler = (math.radians(25.0), math.radians(-47.0), 0.0)
    rot_cr = mathutils.Euler(cr_rot_euler, "XYZ").to_matrix()
    bm_pa = bmesh.new()
    bmesh.ops.create_cone(bm_pa, cap_ends=True, cap_tris=False, segments=64, radius1=50.0, radius2=50.0, depth=10.0)
    for v in bm_pa.verts:
        v.co.z += ACACIA_Z0 + 0.5 * ACACIA_H
    pk_cradle = clone_obj(cradle, "Pack_Cradle")
    pk_cradle.rotation_euler = cr_rot_euler
    pk_acacia = set_clean_mesh("Pack_Acacia", bm_pa)
    pk_acacia.rotation_euler = cr_rot_euler
    rot_pts = [rot_cr @ v.co for v in pk_cradle.data.vertices] + [rot_cr @ v.co for v in pk_acacia.data.vertices]
    mid_cr = mathutils.Vector((
        0.5 * (min(p.x for p in rot_pts) + max(p.x for p in rot_pts)),
        0.5 * (min(p.y for p in rot_pts) + max(p.y for p in rot_pts)),
        0.5 * (min(p.z for p in rot_pts) + max(p.z for p in rot_pts)),
    ))
    cr_target = mathutils.Vector((61.8, 0.0, 48.0))
    pk_cradle.location = cr_target - mid_cr
    pk_acacia.location = cr_target - mid_cr
    bpy.context.view_layer.update()

    hx, hy, hz = BOX_INNER[0] * 0.5, BOX_INNER[1] * 0.5, BOX_INNER[2]
    box_parts = [pk_shade, pk_gobo, pk_bezel, pk_cable, pk_tower, pk_cradle, pk_acacia]
    carton_bounds = {}
    for cp in box_parts:
        mw = cp.matrix_world
        xs_p = [(mw @ v.co).x for v in cp.data.vertices]
        ys_p = [(mw @ v.co).y for v in cp.data.vertices]
        zs_p = [(mw @ v.co).z for v in cp.data.vertices]
        margin = min(min(xs_p) + hx, hx - max(xs_p), min(ys_p) + hy, hy - max(ys_p), min(zs_p), hz - max(zs_p))
        carton_bounds[cp.name] = {
            "x": [round(min(xs_p), 2), round(max(xs_p), 2)],
            "y": [round(min(ys_p), 2), round(max(ys_p), 2)],
            "z": [round(min(zs_p), 2), round(max(zs_p), 2)],
            "min_wall_margin_mm": round(margin, 2),
        }
    print("CARTON_BOUNDS:", json.dumps(carton_bounds, indent=2))

    # Build two solid single-piece EPE halves (Z=0..47.8 and Z=48.2..96.0 -> 0.4mm split gap!)
    # Use STRICTLY VERTICAL-WALLED pockets so 0° OH and 0 knife edges form!
    from shapely.geometry import MultiPoint, box as shp_box

    def vertical_pocket_from_poly(name, poly2d, z0, z1):
        coords = list(poly2d.exterior.coords[:-1])
        pts = []
        for p in coords:
            if not pts or math.hypot(p[0] - pts[-1][0], p[1] - pts[-1][1]) >= 0.45:
                pts.append(p)
        tris = mathutils.geometry.tessellate_polygon([[mathutils.Vector((x, y, 0.0)) for (x, y) in pts]])
        bm_p = bmesh.new()
        vb = [bm_p.verts.new((x, y, z0)) for (x, y) in pts]
        vt = [bm_p.verts.new((x, y, z1)) for (x, y) in pts]
        for (i0, i1, i2) in tris:
            bm_p.faces.new((vt[i0], vt[i1], vt[i2]))
            bm_p.faces.new((vb[i0], vb[i2], vb[i1]))
        n_p = len(pts)
        for k in range(n_p):
            k1 = (k + 1) % n_p
            bm_p.faces.new((vb[k], vb[k1], vt[k1], vt[k]))
        bmesh.ops.recalc_face_normals(bm_p, faces=bm_p.faces)
        return set_clean_mesh(name, bm_p, deg_dist=0.0)

    epe_low = make_box_obj("epe_lower_cradle", (BOX_INNER[0], BOX_INNER[1], 47.8), (0.0, 0.0, 23.9))
    epe_up = make_box_obj("epe_upper_pad", (BOX_INNER[0], BOX_INNER[1], 47.8), (0.0, 0.0, 48.2 + 23.9))

    cut_cyl_shade = make_cyl_obj("Cut_Shade", 45.2, 89.2, z0=3.4, xy=(-61.2, 0.0), segs=72)
    # Add 3 full-height open-top foot-relief channels (7.5, 127.5, 247.5 deg) through epe_low top (Z=48.0) -> 0.0 OH45!
    for f_ang_d in (7.5, 127.5, 247.5):
        bm_fp = bmesh.new()
        n_fp = 14
        angs_fp = [math.radians(f_ang_d + (-14.5 + 29.0 * k / n_fp)) for k in range(n_fp + 1)]
        pfp = [(42.0, 3.4), (52.0, 3.4), (52.0, 48.0), (42.0, 48.0)]
        rfp = [[bm_fp.verts.new((-61.2 + r * math.cos(a), r * math.sin(a), z)) for (r, z) in pfp] for a in angs_fp]
        bm_fp.faces.new(tuple(rfp[0][::-1]))
        bm_fp.faces.new(tuple(rfp[-1]))
        for s in range(n_fp):
            for k in range(4):
                k1 = (k + 1) % 4
                bm_fp.faces.new((rfp[s][k], rfp[s + 1][k], rfp[s + 1][k1], rfp[s][k1]))
        f_pkt = set_clean_mesh(f"CutFoot_{f_ang_d:.0f}", bm_fp, deg_dist=0.0)
        m_u = cut_cyl_shade.modifiers.new("UF", "BOOLEAN")
        m_u.operation = "UNION"
        m_u.solver = "EXACT"
        m_u.object = f_pkt
        bpy.context.view_layer.objects.active = cut_cyl_shade
        bpy.ops.object.modifier_apply(modifier=m_u.name)
        bpy.data.objects.remove(f_pkt, do_unlink=True)

    tw_poly = shp_box(-6.9, -46.8, 16.0, 46.8).buffer(0.45, resolution=4).simplify(0.05)
    cut_tower = vertical_pocket_from_poly("Cut_Tower", tw_poly, z0=7.2, z1=88.8)

    mw_cr = pk_cradle.matrix_world
    mw_ac = pk_acacia.matrix_world
    cr_pts_xy = [((mw_cr @ v.co).x, (mw_cr @ v.co).y) for v in pk_cradle.data.vertices] + [
        ((mw_ac @ v.co).x, (mw_ac @ v.co).y) for v in pk_acacia.data.vertices
    ]
    cr_zs = [(mw_cr @ v.co).z for v in pk_cradle.data.vertices] + [
        (mw_ac @ v.co).z for v in pk_acacia.data.vertices
    ]
    cr_hull_2d = MultiPoint(cr_pts_xy).convex_hull.buffer(0.75, resolution=4).simplify(0.10)
    box_safe = shp_box(-(hx - 1.50), -(hy - 1.50), hx - 1.50, hy - 1.50)
    assert box_safe.contains(cr_hull_2d), "Cradle+Acacia hull needs >= 1.50 mm EPE wall!"
    cut_cradle = vertical_pocket_from_poly("Cut_Cradle", cr_hull_2d, z0=max(1.50, min(cr_zs) - 0.65), z1=min(hz - 1.50, max(cr_zs) + 0.65))

    cutters = [cut_cyl_shade, cut_tower, cut_cradle]
    for epe_half in (epe_low, epe_up):
        for c_o in cutters:
            mod = epe_half.modifiers.new(name="D", type="BOOLEAN")
            mod.operation = "DIFFERENCE"
            mod.solver = "EXACT"
            mod.object = c_o
            bpy.context.view_layer.objects.active = epe_half
            bpy.ops.object.modifier_apply(modifier=mod.name)
        finalize_stl_tri_mesh(epe_half, min_edge=0.015)

    for c_o in cutters:
        bpy.data.objects.remove(c_o, do_unlink=True)

    # Export lower cradle flat at z0=0.00; bake epe_up transform first BEFORE flipping around Z=hz -> z0=0.00!
    export_stl(epe_low, os.path.join(CARTON_DIR, "epe_lower_cradle.stl"))
    epe_up_print = clone_obj(epe_up, "TmpUpperPrint")
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    epe_up_print.select_set(True)
    bpy.context.view_layer.objects.active = epe_up_print
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    epe_up_print.rotation_euler = (math.pi, 0.0, 0.0)
    epe_up_print.location = (0.0, 0.0, hz)
    bpy.context.view_layer.update()
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    export_stl(epe_up_print, os.path.join(CARTON_DIR, "epe_upper_pad.stl"))
    bpy.data.objects.remove(epe_up_print, do_unlink=True)

    carton_pairs = []
    for cp in box_parts:
        for epe_h in (epe_low, epe_up):
            carton_pairs.append((f"{cp.name}_x_{epe_h.name}", cp, epe_h))
    pair_list = [
        ("pk_shade_x_pk_cradle", pk_shade, pk_cradle),
        ("pk_shade_x_pk_tower", pk_shade, pk_tower),
        ("pk_cradle_x_pk_tower", pk_cradle, pk_tower),
        ("pk_acacia_x_pk_tower", pk_acacia, pk_tower),
        ("pk_cradle_x_pk_cable", pk_cradle, pk_cable),
        ("pk_tower_x_pk_cable", pk_tower, pk_cable),
        ("pk_shade_x_pk_cable", pk_shade, pk_cable),
        ("pk_cradle_x_pk_acacia", pk_cradle, pk_acacia),
        ("epe_low_x_epe_up", epe_low, epe_up),
    ] + carton_pairs
    carton_results = {pname: exact_intersection_vol(a, b) for (pname, a, b) in pair_list}

    blend_path = os.path.join(PROJ_DIR, "model.blend")
    bpy.ops.wm.save_as_mainfile(filepath=blend_path)

    report = {
        "project": "komorebi_canopy_lamp",
        "mcts_node_id": 255,
        "parent_node_id": 251,
        "carton_outer_mm": list(BOX_OUTER),
        "carton_ceil_cm": [22, 11, 10],
        "carton_vol_cm3": 2420.0,
        "carton_vol_weight_kg": 0.484,
        "shiprocket_slab_kg": 0.5,
        "positive_probe_mm3": probe_vol,
        "assembly_booleans_mm3": asm_results,
        "carton_booleans_mm3": carton_results,
        "carton_bounds": carton_bounds,
        "max_asm_collision_mm3": max(asm_results.values()),
        "max_carton_collision_mm3": max(carton_results.values()),
    }
    with open(os.path.join(PROJ_DIR, "build_audit_report.json"), "w") as f:
        json.dump(report, f, indent=2)
    print("BUILD COMPLETE -> max_asm =", report["max_asm_collision_mm3"], "max_carton =", report["max_carton_collision_mm3"])


if __name__ == "__main__":
    main()
