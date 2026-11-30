#!/usr/bin/env python3
"""1-Piece Cloud + Tightened 3-Rib Side-Angle Retention Coupon for `vipaka` v3.3.

Upgraded from physical Bambu A1 test-print feedback:
  1. **Tightened Reusable 3-Rib Tactile Pegs (`Ø3.12 mm` core + `3× 0.11 mm` axial ribs = `Ø3.34 mm` crest)**:
       * `2.30 mm` (`12` layers) longitudinal 3-rib engagement prevents steep `65°` side blooms from tipping or
         plopping out, while 3 narrow line-contacts + relief valleys give smooth, repeatable 2-finger removal!
  2. **12-Socket (`4 Angles × 3 Tightened Clearances`) Matrix** on 1-piece `plates/test_cloud.stl`:
       * Row 0 (`10°` Crown), Row 1 (`30°` Shoulder), Row 2 (`48°` Cheek), Row 3 (`65°` Steep Side Wall)
       * Col 1 (`1 pip`): `0.02 mm` Extra-Snug (`Ø3.38 mm` bore)
       * Col 2 (`2 pips`): `0.05 mm` Flagship Target Snug (`Ø3.44 mm` bore)
       * Col 3 (`3 pips`): `0.08 mm` Medium-Snug (`Ø3.50 mm` bore)
  3. **1-Piece Billowing Cloud (`plates/test_cloud.stl`)**:
       * Eliminates clamshell halves, biscuit splines, and glue!
       * Grounds the central `Ø15.2 mm` branch-collar hub flat at `Z = 0.00 mm` on the PEI bed while sculpting
         undulating outer underside billows (`Z = +2.0..+4.6 mm`) for clean `Tree (Auto)` + `On build plate only`
         + `Top Z distance = 0.24–0.26 mm` slicing!
  4. `plates/test_branch_stub.stl`, `plates/test_kitsune_sample.stl`, `plates/test_blossoms_8x.stl`, and
     combined `plates/plate_quick_fit_test.stl`.
"""

import os
import subprocess
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PLATES_DIR = os.path.join(PROJECT_DIR, "plates")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))

os.makedirs(PLATES_DIR, exist_ok=True)
os.makedirs(PREVIEWS_DIR, exist_ok=True)

BLENDER_TEST_CODE = r'''
import bpy
import bmesh
import math
import os
import random
import sys
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree

PROJECT_DIR = sys.argv[-1]
PLATES_DIR = os.path.join(PROJECT_DIR, "plates")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")

CLR_STRUCT_AXIAL = 0.14
Z_COLLAR   = 23.00
Z_EQ       = Z_COLLAR + 6.20    # Billowing outer equator height (29.20 mm)
SOCK_XY    = Vector((0.0, 3.5))
FOX_TERRACE_XY = Vector((0.0, -16.5))
Z_FOX_SEAT = 3.60
Z_BLOSSOM_FRONT_OFFSET = 2.80   # Crater-free proud neck!
R_RIB_MAX  = 1.670              # Ø3.340 mm outer crest across 3 longitudinal friction ribs!

# Shifted into the true tactile friction band after physical v3.2 coupon feedback:
CLEARANCE_COLS = [
    (0, -16.8, 1, 0.020, "ExtraSnug_0.02mm"),
    (1,   0.0, 2, 0.050, "Flagship_0.05mm"),
    (2,  16.8, 3, 0.080, "MedSnug_0.08mm"),
]

ANGLE_ROWS = [
    ("Top_10deg",       10.0),
    ("Shoulder_30deg",  30.0),
    ("Cheek_48deg",     48.0),
    ("SteepSide_65deg", 65.0),
]


def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def apply_all_modifiers(obj):
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def bool_op(target, cutter, operation='DIFFERENCE', delete_cutter=True):
    mod = target.modifiers.new(name=f"Bool_{operation}", type='BOOLEAN')
    mod.operation = operation; mod.solver = 'EXACT'; mod.object = cutter
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    if delete_cutter:
        m = cutter.data
        bpy.data.objects.remove(cutter, do_unlink=True)
        if m and m.users == 0:
            bpy.data.meshes.remove(m, do_unlink=True)


def ensure_manifold(obj, check_single_island=False):
    bpy.context.view_layer.objects.active = obj
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
    bmesh.ops.dissolve_degenerate(bm, dist=0.0004, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(5):
        wires = [e for e in bm.edges if len(e.link_faces) == 0]
        if wires: bmesh.ops.delete(bm, geom=wires, context='EDGES')
        loose = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
        seen, dups = {}, set()
        for f in bm.faces:
            key = tuple(sorted((round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)) for v in f.verts))
            if len(set(key)) < 3 or f.calc_area() < 1e-9: dups.add(f)
            elif key in seen: dups.add(f); dups.add(seen[key])
            else: seen[key] = f
        for e in bm.edges:
            if len(e.link_faces) > 2: dups.add(min(e.link_faces, key=lambda lf: lf.calc_area()))
        if dups: bmesh.ops.delete(bm, geom=list(dups), context='FACES_ONLY')
        bounds = [e for e in bm.edges if len(e.link_faces) == 1]
        if bounds:
            bmesh.ops.holes_fill(bm, edges=bounds, sides=24)
            bmesh.ops.triangulate(bm, faces=bm.faces)
        elif not any(not e.is_manifold for e in bm.edges):
            break
    if check_single_island and len(bm.verts) > 0:
        visited, islands = set(), []
        for v in bm.verts:
            if v not in visited:
                comp, stack = [], [v]; visited.add(v)
                while stack:
                    cur = stack.pop(); comp.append(cur)
                    for e in cur.link_edges:
                        nb = e.other_vert(cur)
                        if nb not in visited: visited.add(nb); stack.append(nb)
                islands.append(comp)
        if len(islands) > 1:
            keep = set(max(islands, key=len))
            bmesh.ops.delete(bm, geom=[v for v in bm.verts if v not in keep], context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    non_m = [e for e in bm.edges if not e.is_manifold]
    vol = abs(bm.calc_volume()); tris = len(bm.faces)
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    assert len(non_m) == 0, f"MANIFOLD ERROR on {obj.name}: {len(non_m)} non-manifold edges!"
    return tris, vol


def check_exact_overlap(obj_a, obj_b):
    bpy.context.view_layer.update()
    bba = [obj_a.matrix_world @ Vector(c) for c in obj_a.bound_box]
    bbb = [obj_b.matrix_world @ Vector(c) for c in obj_b.bound_box]
    if (max(v.x for v in bba) < min(v.x for v in bbb) or min(v.x for v in bba) > max(v.x for v in bbb) or
        max(v.y for v in bba) < min(v.y for v in bbb) or min(v.y for v in bba) > max(v.y for v in bbb) or
        max(v.z for v in bba) < min(v.z for v in bbb) or min(v.z for v in bba) > max(v.z for v in bbb)):
        return 0.0
    ma = obj_a.data.copy(); ma.transform(obj_a.matrix_world)
    mb = obj_b.data.copy(); mb.transform(obj_b.matrix_world)
    ta = bpy.data.objects.new("TmpA", ma); bpy.context.collection.objects.link(ta)
    tb = bpy.data.objects.new("TmpB", mb); bpy.context.collection.objects.link(tb)
    bpy.context.view_layer.update()
    mod = ta.modifiers.new("Common", 'BOOLEAN'); mod.operation = 'INTERSECT'; mod.solver = 'EXACT'; mod.object = tb
    bpy.context.view_layer.objects.active = ta; bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new(); bm.from_mesh(ta.data); bmesh.ops.triangulate(bm, faces=bm.faces)
    vol = abs(bm.calc_volume()) if len(bm.faces) > 0 else 0.0
    bm.free()
    bpy.data.objects.remove(ta, do_unlink=True); bpy.data.objects.remove(tb, do_unlink=True)
    bpy.data.meshes.remove(ma, do_unlink=True); bpy.data.meshes.remove(mb, do_unlink=True)
    return vol


def catmull_rom_chain(pts, samples_per_seg=16):
    ext = [pts[0] + (pts[0] - pts[1])] + list(pts) + [pts[-1] + (pts[-1] - pts[-2])]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        n = samples_per_seg if i < len(ext) - 3 else samples_per_seg + 1
        for k in range(n):
            if i > 1 and k == 0: continue
            t = k / float(samples_per_seg); t2 = t * t; t3 = t2 * t
            out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
    return out


def make_revolved_solid(name, rz_points, n_theta=64, xy_func=None):
    bm = bmesh.new(); rings = []
    for z, r in rz_points:
        if r <= 1e-6:
            rings.append([bm.verts.new((0.0, 0.0, z))])
        else:
            ring = []
            for i in range(n_theta):
                th = 2.0 * math.pi * i / n_theta
                x, y = xy_func(r, th, z) if xy_func else (r * math.cos(th), r * math.sin(th))
                ring.append(bm.verts.new((x, y, z)))
            rings.append(ring)
    for idx in range(len(rings) - 1):
        r1, r2 = rings[idx], rings[idx + 1]
        if len(r1) == 1 and len(r2) > 1:
            for i in range(n_theta): bm.faces.new((r1[0], r2[(i + 1) % n_theta], r2[i]))
        elif len(r1) > 1 and len(r2) == 1:
            for i in range(n_theta): bm.faces.new((r1[i], r1[(i + 1) % n_theta], r2[0]))
        elif len(r1) > 1 and len(r2) > 1:
            for i in range(n_theta): bm.faces.new((r1[i], r1[(i + 1) % n_theta], r2[(i + 1) % n_theta], r2[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh"); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(obj)
    return obj


def make_hex_tenon(name, center_xy, z_shoulder, z_seat, cyl_height, r_hex=3.85, tip_chamfer=0.75, rot_z=0.0):
    z_base = z_shoulder - 1.20
    z_top = z_seat + cyl_height
    prof = [
        (z_base,              0.0),
        (z_base,              r_hex),
        (z_top - tip_chamfer, r_hex),
        (z_top,               max(0.4, r_hex - tip_chamfer)),
        (z_top,               0.0),
    ]
    obj = make_revolved_solid(name, prof, n_theta=6)
    obj.data.transform(Matrix.Translation((center_xy.x, center_xy.y, 0.0)) @ Matrix.Rotation(rot_z, 4, 'Z'))
    return obj


def make_hex_socket_cutter(name, center_xy, z_bed, cyl_depth, r_hex, rot_z=0.0, bed_chamfer=0.50):
    prof = [
        (z_bed - 0.60,                    0.0),
        (z_bed - 0.60,                    r_hex + (bed_chamfer + 0.60) * 0.72),
        (z_bed + bed_chamfer,             r_hex),
        (z_bed + cyl_depth,               r_hex),
        (z_bed + cyl_depth + r_hex * 1.45, 0.0),
    ]
    obj = make_revolved_solid(name, prof, n_theta=6)
    obj.data.transform(Matrix.Translation((center_xy.x, center_xy.y, 0.0)) @ Matrix.Rotation(rot_z, 4, 'Z'))
    return obj


def orient_matrix_sky_aligned(pos, normal, spin=0.0):
    z_axis = normal.normalized()
    sky_proj = Vector((0.0, 0.0, 1.0)) - z_axis * z_axis.z
    if sky_proj.length > 1e-4:
        y_axis = sky_proj.normalized()
        x_axis = y_axis.cross(z_axis).normalized()
    else:
        x_axis = Vector((1.0, 0.0, 0.0))
        y_axis = z_axis.cross(x_axis).normalized()
    rot_base = Matrix((
        (x_axis.x, y_axis.x, z_axis.x, 0.0),
        (x_axis.y, y_axis.y, z_axis.y, 0.0),
        (x_axis.z, y_axis.z, z_axis.z, 0.0),
        (0.0,      0.0,      0.0,      1.0),
    ))
    return Matrix.Translation(pos) @ rot_base @ Matrix.Rotation(spin, 4, 'Z')


# ---------------------------------------------------------------------------
# 1. REUSABLE 3-RIB TACTILE FRICTION BLOSSOMS (ZERO PLOP-OUT, SMOOTH PULL!)
# ---------------------------------------------------------------------------
def build_sakura_token_variant(variant_name="somei_yoshino"):
    bm = bmesh.new(); n_th = 120
    if variant_name == "tsubomi_bud":
        r_max = 4.05
        def petal_outer_r(th):
            s = 2.0 * math.pi / 5.0; phi = ((th % s) - 0.5 * s) / (0.5 * s)
            return 2.65 + (r_max - 2.65) * (max(0.0, 1.0 - phi * phi) ** 0.55)
        def front_z_relief(r, th):
            s = 2.0 * math.pi / 5.0; phi = ((th % s) - 0.5 * s) / (0.5 * s)
            return min(0.42, 0.34 * math.exp(-(((r - 1.15) / 0.45) ** 2)) + (0.28 * (abs(phi) ** 1.6) if r > 1.2 else 0.0))
        back_steps = [(1.00, 0.44), (0.92, 0.80), (0.72, 1.06), (0.50, 1.22)]
    elif variant_name == "yaezakura_full":
        r_max = 5.65
        def petal_outer_r(th):
            s10 = 2.0 * math.pi / 10.0; idx_l = int((th % (2.0 * math.pi)) / s10); phi = ((th % s10) - 0.5 * s10) / (0.5 * s10)
            alt = 1.00 if (idx_l % 2 == 0) else 0.90
            return 2.95 + (r_max * alt - 2.95) * (max(0.0, 1.0 - phi * phi) ** 0.42) - 0.42 * math.exp(-((phi / 0.18) ** 2))
        def front_z_relief(r, th):
            s5 = 2.0 * math.pi / 5.0; phi5 = ((th - 0.31) % s5 - 0.5 * s5) / (0.5 * s5)
            return min(0.48, 0.38 * math.exp(-(((r - 2.35) / 0.55) ** 2)) * (0.4 + 0.6 * (phi5 * phi5)) + 0.34 * math.exp(-(((r - 1.25) / 0.38) ** 2)))
        back_steps = [(1.00, 0.42), (0.92, 0.78), (0.72, 1.05), (0.50, 1.22)]
    elif variant_name == "mankai_crown":
        r_max = 6.00
        def petal_outer_r(th):
            s = 2.0 * math.pi / 5.0; phi = ((th % s) - 0.5 * s) / (0.5 * s)
            return 3.10 + (r_max - 3.10) * (max(0.0, 1.0 - phi * phi) ** 0.40) + 0.24 * math.cos(10.0 * th) - 0.68 * math.exp(-((phi / 0.15) ** 2))
        def front_z_relief(r, th):
            return min(0.50, 0.40 * math.exp(-(((r - 2.10) / 0.60) ** 2)) * (0.5 + 0.5 * math.cos(10.0 * th)) + 0.36 * math.exp(-(((r - 1.20) / 0.36) ** 2)))
        back_steps = [(1.00, 0.42), (0.92, 0.78), (0.72, 1.05), (0.50, 1.22)]
    else:
        r_max = 5.30
        def petal_outer_r(th):
            s = 2.0 * math.pi / 5.0; phi = ((th % s) - 0.5 * s) / (0.5 * s)
            return 2.55 + (r_max - 2.55) * (max(0.0, 1.0 - phi * phi) ** 0.44) - 0.72 * math.exp(-((phi / 0.16) ** 2))
        def front_z_relief(r, th):
            s = 2.0 * math.pi / 5.0; phi = ((th % s) - 0.5 * s) / (0.5 * s)
            return min(0.46, 0.42 * math.exp(-(((r - 1.40) / 0.42) ** 2)) + (0.36 * (max(0.0, abs(phi) - 0.72) / 0.28) ** 1.4 if r > 1.45 else 0.0))
        back_steps = [(1.00, 0.44), (0.92, 0.80), (0.72, 1.06), (0.50, 1.22)]

    rings = [[bm.verts.new((0.0, 0.0, 0.00))]]
    for u in [0.16, 0.26, 0.38, 0.52, 0.70, 0.88, 1.00]:
        ring = []
        for it in range(n_th):
            th = 2.0 * math.pi * it / n_th; r = u * petal_outer_r(th)
            zf = 0.00 if (u >= 0.94 or u <= 0.18) else front_z_relief(r, th)
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), zf)))
        rings.append(ring)

    for u_scale, zb in back_steps:
        rings.append([bm.verts.new(((2.05 + u_scale * (petal_outer_r(2.0 * math.pi * it / n_th) - 2.05)) * math.cos(2.0 * math.pi * it / n_th),
                                    (2.05 + u_scale * (petal_outer_r(2.0 * math.pi * it / n_th) - 2.05)) * math.sin(2.0 * math.pi * it / n_th), zb)) for it in range(n_th)])

    # 3 Slicer-Resolvable Longitudinal Friction Ribs (`r_shaft=1.56 mm`, `lobe_a=0.110 mm` -> `r_crest=1.670 mm` = Ø3.340 mm,
    # spanning `z = 2.65..4.95 mm` = `2.30 mm` / `12` layers to lock 65° side blooms against tipping!)
    peg_rings_spec = [
        (1.34, 1.98, 0.000),
        (1.85, 1.56, 0.000),
        (2.25, 1.56, 0.000),
        (2.65, 1.56, 0.110),
        (4.95, 1.56, 0.110),
        (5.22, 1.53, 0.025),
        (5.60, 1.18, 0.000),
    ]
    for zp, r_base, lobe_a in peg_rings_spec:
        ring = []
        for it in range(n_th):
            th = 2.0 * math.pi * it / n_th
            rp = r_base + lobe_a * ((0.5 + 0.5 * math.cos(3.0 * th)) ** 1.6)
            ring.append(bm.verts.new((rp * math.cos(th), rp * math.sin(th), zp)))
        rings.append(ring)
    rings.append([bm.verts.new((0.0, 0.0, 5.60))])

    for idx in range(len(rings) - 1):
        r1, r2 = rings[idx], rings[idx + 1]
        if len(r1) == 1:
            for i in range(n_th): bm.faces.new((r1[0], r2[(i + 1) % n_th], r2[i]))
        elif len(r2) == 1:
            for i in range(n_th): bm.faces.new((r1[i], r1[(i + 1) % n_th], r2[0]))
        else:
            for i in range(n_th): bm.faces.new((r1[i], r1[(i + 1) % n_th], r2[(i + 1) % n_th], r2[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{variant_name}_mesh"); bm.to_mesh(mesh); bm.free()
    tok = bpy.data.objects.new(variant_name, mesh); bpy.context.collection.objects.link(tok)
    ensure_manifold(tok, check_single_island=True)
    return tok


def make_bud_calyx_crown_mesh():
    bm = bmesh.new(); n_th = 48
    steps = [(-1.90, 0.00, 0.0), (-1.90, 3.85, 0.0), (-0.25, 2.95, 0.20), (0.20, 2.50, 0.38), (0.50, 2.08, 0.28), (0.55, 0.00, 0.0)]
    rings = []
    for z_s, r_base, lobe_amp in steps:
        if r_base <= 0.0: rings.append([bm.verts.new((0.0, 0.0, z_s))])
        else:
            ring = []
            for i in range(n_th):
                th = 2.0 * math.pi * i / n_th
                r = r_base + lobe_amp * ((0.5 + 0.5 * math.cos(3.0 * th)) ** 1.4)
                ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), z_s + (0.12 * math.cos(3.0 * th) if z_s > 0.1 else 0.0))))
            rings.append(ring)
    for idx in range(len(rings) - 1):
        r1, r2 = rings[idx], rings[idx + 1]
        if len(r1) == 1:
            for i in range(n_th): bm.faces.new((r1[0], r2[(i + 1) % n_th], r2[i]))
        elif len(r2) == 1:
            for i in range(n_th): bm.faces.new((r1[i], r1[(i + 1) % n_th], r2[0]))
        else:
            for i in range(n_th): bm.faces.new((r1[i], r1[(i + 1) % n_th], r2[(i + 1) % n_th], r2[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("TestBudCalyxProto"); bm.to_mesh(m); bm.free()
    return m


def make_angle_compensated_socket_cutter_mesh(nominal_clr, cos_theta):
    """Crater-free bore cutter calibrated for the 3-rib Ø3.34mm tactile peg (`R_RIB_MAX = 1.670 mm`):
      - Tightens slightly on steep 48°..65° side walls while keeping `r_bore >= 1.685 mm` (`0.000000 mm³` CAD overlap!)
      - Adds sky-aligned (+Y_local) micro-crown so steep side bores self-bridge cleanly (`On build plate only` supports!)"""
    sin2 = max(0.0, 1.0 - cos_theta * cos_theta)
    r_bore = R_RIB_MAX + max(0.015, nominal_clr - 0.014 * sin2)
    r_mouth = max(1.98, r_bore + 0.24)
    crown_peak = 0.16 * sin2

    def bore_xy(r, th, z):
        if -3.6 <= z <= 0.85 and r < 2.4:
            up_w = max(0.0, math.sin(th)) ** 3
            return r * math.cos(th), (r + crown_peak * up_w) * math.sin(th)
        return r * math.cos(th), r * math.sin(th)

    prof = [
        (-4.25, 0.00),
        (-3.55, r_bore),
        (-0.10, r_bore),
        ( 0.25, r_mouth),
        ( 1.35, r_mouth + 0.04),  # Stays narrow to +1.35mm above foliage -> ZERO flat spot or Day-0 crater!
        ( 1.50, 4.35),
        ( 1.88, 6.35),
        ( 6.20, 7.20),
        ( 6.20, 0.00),
    ]
    obj = make_revolved_solid(f"Cutter_{nominal_clr:.3f}_{cos_theta:.2f}", prof, n_theta=72, xy_func=bore_xy)
    m = obj.data.copy()
    bpy.data.objects.remove(obj, do_unlink=True)
    return m


# ---------------------------------------------------------------------------
# 2. 1-PIECE BILLOWING CLOUD COUPON (GROUNDED Z=0 HUB + 12-SOCKET MATRIX)
# ---------------------------------------------------------------------------
def build_test_onepiece_cloud():
    rng = random.Random(77)
    puffs = []

    def add_puff(cx, cy, cz, sx, sy, sz_up, sz_dn):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0.0, 0.0, 0.0))
        sp = bpy.context.active_object
        for v in sp.data.vertices:
            x, y, z = v.co.x, v.co.y, v.co.z
            v.co = Vector((cx + x * sx, cy + y * sy, cz + z * (sz_up if z >= 0.0 else sz_dn)))
        sp.data.update(); puffs.append(sp)

    # Smooth front-sloping 3-column 1-piece billowing cloud:
    # Underside outer lobes undulate naturally at Z_COLLAR + 2.2..4.6 mm while central collar hub grounds at Z_COLLAR!
    add_puff(0.0, 2.5, Z_EQ, 26.5, 24.5, 18.2, 4.0)
    for _, x_col, _, _, _ in CLEARANCE_COLS:
        add_puff(x_col, 13.5, Z_EQ, 11.4, 14.5, 18.0, 3.8)
        add_puff(x_col, -8.5, Z_EQ, 11.4, 17.5, 14.8, 3.8)
    for k in range(18):
        th = 2.0 * math.pi * k / 18.0
        undul = 0.65 * math.sin(3.0 * th + 0.4)
        add_puff(26.2 * math.cos(th), 23.0 * math.sin(th), Z_EQ + undul,
                 rng.uniform(7.4, 9.2), rng.uniform(6.8, 8.6),
                 rng.uniform(8.8, 11.2), rng.uniform(3.2, 4.2))
    # Central lower belly bridge down toward SOCK_XY collar hub
    add_puff(SOCK_XY.x, SOCK_XY.y, Z_COLLAR + 4.2, 13.5, 12.8, 6.0, 4.8)

    bpy.ops.object.select_all(action='DESELECT')
    for sp in puffs: sp.select_set(True)
    bpy.context.view_layer.objects.active = puffs[0]; bpy.ops.object.join()
    cloud = bpy.context.active_object; cloud.name = "test_cloud"

    r1 = cloud.modifiers.new("V1", 'REMESH'); r1.mode = 'VOXEL'; r1.voxel_size = 0.36
    s1 = cloud.modifiers.new("S1", 'SMOOTH'); s1.factor = 0.42; s1.iterations = 3
    apply_all_modifiers(cloud)

    for v in cloud.data.vertices:
        tuft = 0.42 * (0.65 - abs(noise.noise(v.co * 0.24))) + 0.16 * (0.55 - abs(noise.noise(v.co * 0.52)))
        v.co += v.normal * tuft
    cloud.data.update()

    r2 = cloud.modifiers.new("V2", 'REMESH'); r2.mode = 'VOXEL'; r2.voxel_size = 0.32
    s2 = cloud.modifiers.new("S2", 'SMOOTH'); s2.factor = 0.24; s2.iterations = 1
    apply_all_modifiers(cloud)

    # Ensure outer billowing lobes stay >= Z_COLLAR + 1.70 mm (clean Tree-Support clearance!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, (Z_COLLAR + 1.70) + 30.0))
    keep_lobes = bpy.context.active_object; keep_lobes.scale = (120.0, 110.0, 60.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(cloud, keep_lobes, 'INTERSECT')

    # Union Sleek Grounded Central Collar Hub (`r = 5.45 mm` flush with wood collar, zero protruding step!)
    hub = make_revolved_solid("TestCollarHub", [
        (Z_COLLAR - 1.20, 0.00),
        (Z_COLLAR - 1.20, 5.45),
        (Z_COLLAR + 0.25, 5.45),
        (Z_COLLAR + 2.40, 8.80),
        (Z_COLLAR + 4.20, 0.00),
    ], n_theta=64)
    hub.data.transform(Matrix.Translation((SOCK_XY.x, SOCK_XY.y, 0.0)))
    bool_op(cloud, hub, 'UNION')

    # Slice flat bed seat cleanly at `Z_COLLAR`
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_COLLAR + 35.0))
    bed_trim = bpy.context.active_object; bed_trim.scale = (130.0, 120.0, 70.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(cloud, bed_trim, 'INTERSECT')

    cloud_shell = bpy.data.objects.new("TestCloudShell", cloud.data.copy())
    bpy.context.collection.objects.link(cloud_shell)

    # Self-bridging gabled blind hex socket from `Z_COLLAR` (`r_hex=4.02 mm`, depth `6.80 mm`)
    hex_sock = make_hex_socket_cutter("TestHexBlind", SOCK_XY, z_bed=Z_COLLAR, cyl_depth=6.80, r_hex=4.02, bed_chamfer=0.50)
    bool_op(cloud, hex_sock, 'DIFFERENCE')
    ensure_manifold(cloud, check_single_island=True)

    # Raycast all 12 sockets (`3 Tightened Clearance Columns x 4 Planned Angles: 10°, 30°, 48°, 65°`)!
    bm_bvh = bmesh.new(); bm_bvh.from_mesh(cloud.data); bvh = BVHTree.FromBMesh(bm_bvh)
    mounts = []
    row_ray_specs = [
        ("Top_10deg",       10.0,  14.5, Z_EQ + 28.0, Vector((0.0,  0.00, -1.00)).normalized()),
        ("Shoulder_30deg",  30.0,   2.2, Z_EQ + 28.0, Vector((0.0,  0.00, -1.00)).normalized()),
        ("Cheek_48deg",     48.0,  -9.8, Z_EQ + 28.0, Vector((0.0,  0.00, -1.00)).normalized()),
        ("SteepSide_65deg", 65.0, -36.0, Z_EQ +  6.0, Vector((0.0,  1.00, -0.10)).normalized()),
    ]
    for col_idx, x_col, pips, r_clr, _ in CLEARANCE_COLS:
        for r_label, ang_deg, y_orig, z_orig, r_dir in row_ray_specs:
            hit_loc, _, _, _ = bvh.ray_cast(Vector((x_col, y_orig, z_orig)), r_dir, 40.0)
            assert hit_loc is not None, f"Ray miss for {r_label} at col {col_idx}!"
            rad_a = math.radians(ang_deg)
            exact_n = Vector((0.0, -math.sin(rad_a), math.cos(rad_a))).normalized()
            z_floor = hit_loc.z - 4.25 * exact_n.z - 1.85 * math.sin(rad_a)
            assert z_floor > Z_COLLAR + 2.80, f"Steep bore too low on {r_label}: z_floor={z_floor:.2f}!"
            mounts.append((col_idx, r_label, ang_deg, r_clr, hit_loc.copy(), exact_n))

        # 1 / 2 / 3 tactile column pips on rear crown edge (`0.02 / 0.05 / 0.08 mm`)
        offsets = [0.0] if pips == 1 else ([-1.4, 1.4] if pips == 2 else [-2.5, 0.0, 2.5])
        for dx_p in offsets:
            lp, np_h, _, _ = bvh.ray_cast(Vector((x_col + dx_p, 24.5, Z_EQ + 24.0)), Vector((0.0, -0.40, -1.0)).normalized())
            if lp is not None and lp.z > Z_EQ + 2.0:
                bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=0.72, location=lp - np_h * 0.15)
                bool_op(cloud, bpy.context.active_object, 'UNION')
    bm_bvh.free()

    calyx_proto = make_bud_calyx_crown_mesh()
    cal_list, cut_list = [], []
    for idx_m, (_, _, _, r_clr, pos, norm) in enumerate(mounts):
        cal = bpy.data.objects.new(f"TestCalyx_{idx_m}", calyx_proto.copy())
        cal.matrix_world = orient_matrix_sky_aligned(pos, norm, spin=idx_m * 2.1)
        bpy.context.collection.objects.link(cal)
        bpy.ops.object.select_all(action='DESELECT'); cal.select_set(True); bpy.context.view_layer.objects.active = cal
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        cal_list.append(cal)

        cmesh = make_angle_compensated_socket_cutter_mesh(r_clr, norm.z)
        cobj = bpy.data.objects.new(f"TestCut_{idx_m}", cmesh)
        cobj.matrix_world = orient_matrix_sky_aligned(pos, norm, spin=0.0)
        bpy.context.collection.objects.link(cobj)
        bpy.ops.object.select_all(action='DESELECT'); cobj.select_set(True); bpy.context.view_layer.objects.active = cobj
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        cut_list.append(cobj)

    bpy.ops.object.select_all(action='DESELECT')
    for c in cal_list: c.select_set(True)
    bpy.context.view_layer.objects.active = cal_list[0]; bpy.ops.object.join()
    bool_op(cloud, bpy.context.active_object, 'UNION')

    for cobj in cut_list:
        bool_op(cloud, cobj, 'DIFFERENCE')
    bpy.data.meshes.remove(calyx_proto, do_unlink=True)

    ensure_manifold(cloud, check_single_island=True)
    return cloud, cloud_shell, mounts


# ---------------------------------------------------------------------------
# 3. CROOKED MOYOGI S-BOUGH + SPUR-FREE COLLAR + 1-PIECE HEX TENON
# ---------------------------------------------------------------------------
def build_test_branch_stub(cloud_shell):
    mball = bpy.data.metaballs.new("StubMball")
    mball.resolution = 0.36; mball.threshold = 0.60
    mb_obj = bpy.data.objects.new("StubMballObj", mball); bpy.context.collection.objects.link(mb_obj)

    def add_mb_chain(ctrl_pts, radii, samples=14):
        pts = catmull_rom_chain(ctrl_pts, samples_per_seg=samples)
        for i, p in enumerate(pts):
            t = i / float(max(1, len(pts) - 1))
            sf = t * (len(radii) - 1); idx0 = min(len(radii) - 2, int(sf)); frac = sf - idx0
            r = radii[idx0] * (1.0 - frac) + radii[idx0 + 1] * frac
            el = mball.elements.new(type='BALL'); el.co = (p.x, p.y, p.z); el.radius = r; el.stiffness = 2.2

    add_mb_chain([
        Vector(( 0.0,  2.5, -1.0)),
        Vector((-3.2,  4.2,  6.5)),
        Vector(( 2.4,  4.8, 13.5)),
        Vector(( 0.0,  3.5, 19.0)),
        Vector(( 0.0,  3.5, Z_COLLAR)),
    ], [7.6, 5.8, 5.0, 4.5, 4.35])
    add_mb_chain([Vector(( 1.2, 4.5, 12.5)), Vector((-9.5, 1.5, Z_COLLAR + 0.5))], [4.0, 3.35], samples=10)
    add_mb_chain([Vector(( 1.2, 4.5, 12.5)), Vector(( 9.5, 1.8, Z_COLLAR + 0.5))], [4.0, 3.35], samples=10)

    for bx, by, bz, sx, sy, sz in [
        ( 0.0,  1.5, 0.0, 14.2, 11.2, 4.8),
        ( 0.0,-15.5, 0.0, 13.5, 12.2, 4.8),
        (-14.5,-6.5, 0.2,  9.2,  7.8, 5.2),
        ( 13.5,-4.5, 0.0,  7.8,  6.8, 4.4),
    ]:
        el = mball.elements.new(type='ELLIPSOID')
        el.co = (bx, by, bz); el.size_x, el.size_y, el.size_z = sx, sy, sz; el.stiffness = 2.3

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); mb_obj.select_set(True); bpy.context.view_layer.objects.active = mb_obj
    bpy.ops.object.convert(target='MESH')
    stub = bpy.context.active_object; stub.name = "test_branch_stub"

    for v in stub.data.vertices:
        if v.co.z > 4.8 and v.normal.z > -0.58:
            ang = math.atan2(v.co.y - 3.8, v.co.x)
            flute = 0.36 * math.sin(ang * 6.0 + v.co.z * 0.14)
            lenticel = -0.10 * (max(0.0, math.sin(v.co.z * 1.5 + math.cos(ang * 2.0))) ** 6)
            v.co += v.normal * (flute + lenticel + 0.12 * noise.fractal(v.co * 0.11, 1.8, 2.0, 2))
    stub.data.update()

    rem = stub.modifiers.new("StubVoxel", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = 0.30
    sm = stub.modifiers.new("SmoothStub", 'SMOOTH'); sm.factor = 0.30; sm.iterations = 2
    apply_all_modifiers(stub)

    sh_inf = cloud_shell.copy(); sh_inf.data = cloud_shell.data.copy(); bpy.context.collection.objects.link(sh_inf)
    disp = sh_inf.modifiers.new("Inf", 'DISPLACE'); disp.mid_level = 0.0; disp.strength = 0.48; apply_all_modifiers(sh_inf)
    swp_list = []
    for k_dz, dz in enumerate((0.0, 2.0, 4.2, 6.8)):
        mc = sh_inf.data.copy(); mc.transform(Matrix.Translation((0.0, 0.0, dz)))
        co = bpy.data.objects.new(f"SwpStub_{k_dz}", mc); bpy.context.collection.objects.link(co); swp_list.append(co)
    mi = sh_inf.data; bpy.data.objects.remove(sh_inf, do_unlink=True); bpy.data.meshes.remove(mi, do_unlink=True)
    bpy.ops.object.select_all(action='DESELECT')
    for co in swp_list: co.select_set(True)
    bpy.context.view_layer.objects.active = swp_list[0]; bpy.ops.object.join()
    swp_c = bpy.context.active_object
    rw = swp_c.modifiers.new("SwpV", 'REMESH'); rw.mode = 'VOXEL'; rw.voxel_size = 0.34; apply_all_modifiers(swp_c)
    bool_op(stub, swp_c, 'DIFFERENCE')
    rc = stub.modifiers.new("RC", 'REMESH'); rc.mode = 'VOXEL'; rc.voxel_size = 0.28; apply_all_modifiers(stub)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=18, radius=1.0, location=(-14.5, -6.5, 5.6))
    cup = bpy.context.active_object; cup.scale = (5.8, 5.0, 2.5); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(stub, cup, 'DIFFERENCE')

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=12.2, depth=8.0, location=(FOX_TERRACE_XY.x, FOX_TERRACE_XY.y, Z_FOX_SEAT + 4.0))
    bool_op(stub, bpy.context.active_object, 'DIFFERENCE')

    fboss = make_revolved_solid("TestFoxBoss", [
        (Z_FOX_SEAT - 1.20, 0.00), (Z_FOX_SEAT - 1.20, 3.15),
        (Z_FOX_SEAT + 2.80, 3.15), (Z_FOX_SEAT + 3.45, 2.50), (Z_FOX_SEAT + 3.45, 0.00),
    ], n_theta=6)
    fboss.data.transform(Matrix.Translation((FOX_TERRACE_XY.x, FOX_TERRACE_XY.y, 0.0)))
    bool_op(stub, fboss, 'UNION')

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -4.0, 25.0))
    z0_box = bpy.context.active_object; z0_box.scale = (80.0, 80.0, 50.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(stub, z0_box, 'INTERSECT')

    z_shoulder = Z_COLLAR - CLR_STRUCT_AXIAL
    collar_riser = make_revolved_solid("TestCollarRiser", [
        (z_shoulder - 7.50, 0.00), (z_shoulder - 2.00, 4.55), (z_shoulder + 1.50, 4.55), (z_shoulder + 1.50, 0.00)
    ], n_theta=48)
    collar_riser.data.transform(Matrix.Translation((SOCK_XY.x, SOCK_XY.y, 0.0)))
    bool_op(stub, collar_riser, 'UNION')

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=5.15, depth=14.0, location=(SOCK_XY.x, SOCK_XY.y, z_shoulder + 7.0))
    bool_op(stub, bpy.context.active_object, 'DIFFERENCE')

    tenon = make_hex_tenon("TestTenon", SOCK_XY, z_shoulder=z_shoulder, z_seat=Z_COLLAR, cyl_height=6.35, r_hex=3.85, tip_chamfer=0.75)
    bool_op(stub, tenon, 'UNION')

    ensure_manifold(stub, check_single_island=True)
    return stub


# ---------------------------------------------------------------------------
# 4. FULL-SCALE NETSUKE SLEEPING KITSUNE SAMPLE (`test_kitsune_sample`)
# ---------------------------------------------------------------------------
def make_swept_tube(name, centers, profile_fn, n_theta=40, cap_start=True, cap_end=True, z_floor=None, end_dome=0.0):
    bm = bmesh.new()
    n_c = len(centers)
    rings = []
    prev_side = None
    for i, c in enumerate(centers):
        u = i / float(max(1, n_c - 1))
        if i == 0:
            tan = (centers[1] - centers[0]).normalized()
        elif i == n_c - 1:
            tan = (centers[-1] - centers[-2]).normalized()
        else:
            tan = (centers[i + 1] - centers[i - 1]).normalized()
        up_ref = Vector((0.0, 0.0, 1.0))
        if abs(tan.dot(up_ref)) > 0.92:
            up_ref = Vector((1.0, 0.0, 0.0))
        side = tan.cross(up_ref).normalized()
        if prev_side is not None and side.dot(prev_side) < 0.0:
            side = -side
        prev_side = side
        up = side.cross(tan).normalized()
        if up.z < 0:
            up = -up
            side = -side
        ring = []
        for j in range(n_theta):
            th = (2.0 * math.pi * j) / n_theta
            xs, ys = profile_fn(u, th)
            pt = c + side * xs + up * ys
            if z_floor is not None and pt.z < z_floor:
                pt.z = z_floor
            ring.append(bm.verts.new(pt))
        rings.append(ring)
    for i in range(n_c - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    if cap_start:
        t0 = (centers[1] - centers[0]).normalized()
        c0 = bm.verts.new(centers[0] - t0 * end_dome)
        for j in range(n_theta):
            bm.faces.new((c0, rings[0][(j + 1) % n_theta], rings[0][j]))
    if cap_end:
        t1 = (centers[-1] - centers[-2]).normalized()
        c1 = bm.verts.new(centers[-1] + t1 * end_dome)
        for j in range(n_theta):
            bm.faces.new((c1, rings[-1][j], rings[-1][(j + 1) % n_theta]))
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(obj)
    return obj


def build_leaf_fox_ear(name, base_pos, yaw_deg, roll_deg, pitch_deg, height=5.55, width=2.40, depth=1.60):
    bm = bmesh.new()
    n_h, n_th = 24, 36
    rings = []
    for i in range(n_h):
        u = i / float(n_h - 1)
        w_u = max(0.46, width * (math.sin(math.pi * (0.16 + 0.84 * (1.0 - u))) ** 0.70) * (1.0 - 0.78 * (u ** 1.38)))
        d_u = max(0.40, depth * (1.0 - 0.66 * (u ** 1.15)))
        z_u = u * height; y_sweep = 0.52 * (u ** 1.55); x_sweep = 0.16 * math.sin(u * math.pi)
        ring = []
        for j in range(n_th):
            th = (2.0 * math.pi * j) / n_th
            cx_t, sy_t = math.cos(th), math.sin(th)
            px = cx_t * w_u
            if sy_t >= 0.0:
                py = sy_t * d_u
            else:
                rim_blend = (cx_t * cx_t) ** 0.78
                bowl_u = math.sin(math.pi * min(1.0, max(0.0, (u - 0.12) / 0.76))) ** 1.1
                py = sy_t * d_u * (0.28 + 0.62 * rim_blend) + 0.82 * d_u * (1.0 - rim_blend) * bowl_u * (-sy_t)
            ring.append(bm.verts.new((px + x_sweep, py + y_sweep, z_u)))
        rings.append(ring)
    for i in range(n_h - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_th):
            jn = (j + 1) % n_th
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    cb = bm.verts.new((0.0, 0.0, -0.35))
    for j in range(n_th): bm.faces.new((cb, rings[0][(j + 1) % n_th], rings[0][j]))
    ct = bm.verts.new((0.0, 0.52, height + 0.28))
    for j in range(n_th): bm.faces.new((ct, rings[-1][j], rings[-1][(j + 1) % n_th]))
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(obj)
    obj.rotation_euler = (math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg))
    obj.location = base_pos
    bpy.ops.object.select_all(action='DESELECT'); obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def build_test_kitsune_plug():
    cx, cy = FOX_TERRACE_XY.x, FOX_TERRACE_XY.y
    z_plug_bot = Z_FOX_SEAT + CLR_STRUCT_AXIAL
    z0 = z_plug_bot - 0.50
    parts = []

    def add_ellip(dx, dy, dz, sx, sy, sz, rot_deg=(0.0, 0.0, 0.0), subdiv=4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1.0, location=(cx + dx, cy + dy, z0 + dz))
        ob = bpy.context.active_object; ob.scale = (sx, sy, sz); ob.rotation_euler = tuple(math.radians(a) for a in rot_deg)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); parts.append(ob)
        return ob

    parts.append(make_revolved_solid(
        "FoxBaseSkirt",
        [(z0 - 0.60, 0.00), (z0 - 0.60, 7.60), (z0 + 1.40, 8.20), (z0 + 3.00, 6.90), (z0 + 3.00, 0.00)],
        n_theta=64,
        xy_func=lambda r, th, z: (cx + r * 1.05 * math.cos(th), cy + r * 0.92 * math.sin(th)),
    ))

    body_pts = catmull_rom_chain([
        Vector((cx - 5.3, cy - 0.5, z0 + 3.6)),
        Vector((cx - 3.6, cy + 3.5, z0 + 4.9)),
        Vector((cx + 1.2, cy + 4.4, z0 + 5.25)),
        Vector((cx + 5.6, cy + 2.4, z0 + 4.4)),
        Vector((cx + 6.4, cy - 0.8, z0 + 3.2)),
    ], samples_per_seg=12)
    def body_prof(u, th):
        env = 0.72 + 0.34 * math.sin(math.pi * u)
        rx, rz = 3.85 * env, 3.35 * env
        c_t, s_t = math.cos(th), math.sin(th)
        if s_t < 0: rz *= 0.90
        return rx * c_t, rz * s_t
    parts.append(make_swept_tube("FoxCurledBody", body_pts, body_prof, n_theta=44, z_floor=z0 - 0.40))
    add_ellip(4.2, 1.4, 4.1, 3.6, 3.1, 3.2, (0, 8, -28), subdiv=4)

    tail_pts = catmull_rom_chain([
        Vector((cx + 6.1, cy + 0.7, z0 + 2.85)),
        Vector((cx + 7.9, cy - 2.1, z0 + 2.75)),
        Vector((cx + 5.1, cy - 5.8, z0 + 2.65)),
        Vector((cx + 0.5, cy - 6.7, z0 + 2.45)),
        Vector((cx - 4.0, cy - 5.9, z0 + 2.42)),
        Vector((cx - 7.1, cy - 3.7, z0 + 2.55)),
    ], samples_per_seg=14)
    def tail_prof(u, th):
        s_env = (max(0.02, u) ** 0.36) * ((max(0.0, 1.0 - 0.90 * u)) ** 0.78)
        r_env = 0.45 + 3.25 * (s_env / 0.565)
        chin_dip = 1.0 - 0.15 * math.exp(-((u - 0.58) / 0.16) ** 2)
        fur_amp = 0.085 * math.sin(math.pi * min(1.0, u * 1.04))
        flute = 1.0 + fur_amp * math.cos(6.0 * th - 3.4 * u) + 0.025 * math.cos(12.0 * th - 6.8 * u)
        rx, rz = r_env * 1.12 * flute, r_env * 0.80 * chin_dip * flute
        c_t, s_t = math.cos(th), math.sin(th)
        if s_t < 0.0:
            return rx * c_t * (1.0 - 0.24 * ((-s_t) ** 1.6)), rz * s_t * (1.0 + 0.55 * ((-s_t) ** 1.35))
        return rx * c_t, rz * s_t
    parts.append(make_swept_tube("FoxBrushTail", tail_pts, tail_prof, n_theta=48, z_floor=z0 - 0.40, end_dome=0.35))

    add_ellip(-1.5, -2.4, 4.9, 3.8, 3.3, 2.7, (8, 0, -18), subdiv=4)
    add_ellip(-3.8, -3.5, 3.55, 1.50, 2.30, 1.22, (6, 0, -24), subdiv=4)
    add_ellip( 1.2, -4.5, 3.45, 1.42, 2.20, 1.18, (6, 0,  -8), subdiv=4)

    hx, hy, hz = -1.4, -1.2, 7.85
    m_head = (
        Matrix.Translation(Vector((cx + hx, cy + hy, z0 + hz)))
        @ Matrix.Rotation(math.radians(-18.0), 4, 'Z')
        @ Matrix.Rotation(math.radians(-5.0), 4, 'Y')
        @ Matrix.Rotation(math.radians(14.0), 4, 'X')
    )
    def head_world(lx, ly, lz):
        return m_head @ Vector((lx, ly, lz))

    def add_head_ellip(lx, ly, lz, sx, sy, sz, rot_local_deg=(0.0, 0.0, 0.0), subdiv=5):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1.0, location=(0, 0, 0))
        ob = bpy.context.active_object; ob.scale = (sx, sy, sz); bpy.ops.object.transform_apply(scale=True)
        m_loc = (
            Matrix.Translation(Vector((lx, ly, lz)))
            @ Matrix.Rotation(math.radians(rot_local_deg[2]), 4, 'Z')
            @ Matrix.Rotation(math.radians(rot_local_deg[1]), 4, 'Y')
            @ Matrix.Rotation(math.radians(rot_local_deg[0]), 4, 'X')
        )
        ob.matrix_world = m_head @ m_loc
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); parts.append(ob)
        return ob

    add_head_ellip(0.0, 0.25, 0.15, 3.80, 3.70, 3.30, subdiv=5)
    add_head_ellip(-1.15, -1.35, 0.95, 1.85, 1.65, 1.25, (8, -10, 10), subdiv=4)
    add_head_ellip( 1.15, -1.35, 0.95, 1.85, 1.65, 1.25, (8,  10,-10), subdiv=4)

    for s_x in (-1.0, 1.0):
        ruff1_w = catmull_rom_chain([head_world(*p) for p in [(s_x*1.4,-1.6,-0.55),(s_x*3.1,-0.8,-0.85),(s_x*4.5,0.2,-0.95),(s_x*5.3,0.9,-0.80)]], samples_per_seg=8)
        parts.append(make_swept_tube(f"CheekRuffU_{s_x}", ruff1_w, lambda u, th: (1.55*(1.0-0.80*(u**1.25))*math.cos(th), 1.30*(1.0-0.80*(u**1.25))*math.sin(th)), n_theta=28, end_dome=0.20))
        ruff2_w = catmull_rom_chain([head_world(*p) for p in [(s_x*1.2,-2.0,-1.25),(s_x*2.8,-1.3,-1.55),(s_x*4.1,-0.3,-1.65),(s_x*4.8,0.4,-1.45)]], samples_per_seg=8)
        parts.append(make_swept_tube(f"CheekRuffL_{s_x}", ruff2_w, lambda u, th: (1.25*(1.0-0.80*(u**1.25))*math.cos(th), 1.05*(1.0-0.80*(u**1.25))*math.sin(th)), n_theta=24, end_dome=0.18))

    snout_w = catmull_rom_chain([head_world(*p) for p in [(0.0,-1.0,-0.15),(0.0,-2.6,-0.58),(0.0,-4.2,-0.95),(0.0,-5.3,-1.12)]], samples_per_seg=10)
    def snout_prof(u, th):
        rx = 2.40 * (1.0 - 0.65 * (u ** 0.92)); rz = 1.95 * (1.0 - 0.63 * (u ** 0.92))
        c_t, s_t = math.cos(th), math.sin(th)
        if s_t > 0: rx *= (1.0 - 0.16 * s_t)
        return rx * c_t, rz * s_t
    parts.append(make_swept_tube("FoxMuzzle", snout_w, snout_prof, n_theta=36, end_dome=0.25))

    chin_p0 = head_world(0.0, -3.5, -1.55); chin_p1 = head_world(0.0, -4.9, -1.45)
    add_ellip(chin_p0.x - cx, chin_p0.y - cy, (chin_p0.z - z0) - 0.65, 1.85, 1.80, 1.50, (0, 0, -18), subdiv=4)
    add_ellip(chin_p1.x - cx, chin_p1.y - cy, (chin_p1.z - z0) - 0.75, 1.20, 1.15, 1.20, (0, 0, -18), subdiv=4)
    add_head_ellip(0.0, -5.55, -0.88, 0.92, 0.76, 0.70, (-8, 0, 0), subdiv=4)

    ear_l_pos = head_world(-2.15, 0.30, 2.20); ear_r_pos = head_world(2.15, 0.30, 2.20)
    parts.append(build_leaf_fox_ear("FoxEarRight", ear_l_pos, yaw_deg=-42.0, roll_deg=-17.0, pitch_deg=6.0, height=5.55, width=2.40, depth=1.60))
    parts.append(build_leaf_fox_ear("FoxEarLeft",  ear_r_pos, yaw_deg=  6.0, roll_deg= 17.0, pitch_deg=6.0, height=5.55, width=2.40, depth=1.60))

    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
    fox = bpy.context.active_object; fox.name = "test_kitsune_sample"

    rem = fox.modifiers.new("FoxV1", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = 0.10
    sm = fox.modifiers.new("FoxS1", 'SMOOTH'); sm.factor = 0.42; sm.iterations = 5; apply_all_modifiers(fox)

    bm_ref = bmesh.new(); bm_ref.from_mesh(fox.data); bvh = BVHTree.FromBMesh(bm_ref)
    def snap_curve_to_skin(pts_world, normal_offset=0.06):
        snapped = []
        for pw in pts_world:
            loc, nrm, _, _ = bvh.find_nearest(pw)
            pt = (loc + nrm.normalized() * normal_offset) if (loc is not None and nrm is not None and nrm.length > 1e-6) else pw
            if not snapped or (pt - snapped[-1]).length > 0.08:
                snapped.append(pt)
        return snapped

    def safe_sub_cut(target, cutter):
        ensure_manifold(cutter, check_single_island=False)
        bool_op(target, cutter, 'DIFFERENCE')
        assert len(target.data.polygons) > 100, "Test Kitsune detail boolean emptied mesh!"

    for s_x in (-1.0, 1.0):
        eye_skin = snap_curve_to_skin(catmull_rom_chain([head_world(*p) for p in [
            (s_x*0.72,-3.90,0.10), (s_x*1.48,-3.70,0.62), (s_x*2.30,-3.05,0.30), (s_x*2.82,-2.45,0.48),
        ]], samples_per_seg=10), normal_offset=0.05)
        safe_sub_cut(fox, make_swept_tube(f"EyeCut_{s_x}", eye_skin, lambda u, th: (0.29*(0.35+0.65*math.sin(math.pi*u))*math.cos(th), 0.29*(0.35+0.65*math.sin(math.pi*u))*math.sin(th)), n_theta=18, end_dome=0.10))

        smile_skin = snap_curve_to_skin(catmull_rom_chain([head_world(*p) for p in [
            (0.0,-6.00,-1.35), (s_x*0.52,-5.60,-1.55), (s_x*1.15,-4.80,-1.35),
        ]], samples_per_seg=7), normal_offset=0.04)
        safe_sub_cut(fox, make_swept_tube(f"SmileCut_{s_x}", smile_skin, lambda u, th: (0.19*(1.0-0.35*u)*math.cos(th), 0.19*(1.0-0.35*u)*math.sin(th)), n_theta=14, end_dome=0.08))

        rg_skin = snap_curve_to_skin(catmull_rom_chain([head_world(*p) for p in [
            (s_x*2.1,-1.9,-1.15), (s_x*3.5,-1.0,-1.32), (s_x*4.7,0.1,-1.25),
        ]], samples_per_seg=6), normal_offset=0.06)
        safe_sub_cut(fox, make_swept_tube(f"RuffSep_{s_x}", rg_skin, lambda u, th: (0.18*math.sin(math.pi*max(0.08,min(0.92,u)))*math.cos(th), 0.18*math.sin(math.pi*max(0.08,min(0.92,u)))*math.sin(th)), n_theta=12))

    for px_c, py_c, yaw_p in [(-3.8, -3.5, -24.0), (1.2, -4.5, -8.0)]:
        yp = math.radians(yaw_p)
        for t_off in (-0.42, 0.42):
            p_a = Vector((cx + px_c + t_off*math.cos(yp) + 0.5*math.sin(yp), cy + py_c + t_off*math.sin(yp) - 0.5*math.cos(yp), z0 + 5.2))
            p_b = Vector((cx + px_c + t_off*math.cos(yp) + 2.1*math.sin(yp), cy + py_c + t_off*math.sin(yp) - 2.1*math.cos(yp), z0 + 4.0))
            toe_skin = snap_curve_to_skin(catmull_rom_chain([p_a, p_b], samples_per_seg=6), normal_offset=0.05)
            safe_sub_cut(fox, make_swept_tube(f"ToeCut_{px_c}_{t_off}", toe_skin, lambda u, th: (0.19*math.cos(th), 0.22*math.sin(th)), n_theta=12))
    bm_ref.free()

    rem2 = fox.modifiers.new("FoxV2", 'REMESH'); rem2.mode = 'VOXEL'; rem2.voxel_size = 0.105
    sm2 = fox.modifiers.new("FoxS2", 'SMOOTH'); sm2.factor = 0.12; sm2.iterations = 1; apply_all_modifiers(fox)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(cx, cy, z_plug_bot + 15.0))
    clip_b = bpy.context.active_object; clip_b.scale = (40.0, 40.0, 30.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(fox, clip_b, 'INTERSECT')
    bool_op(fox, make_hex_socket_cutter("TestFoxHex", FOX_TERRACE_XY, z_bed=z_plug_bot, cyl_depth=3.90, r_hex=3.32, bed_chamfer=0.45), 'DIFFERENCE')
    ensure_manifold(fox, check_single_island=True)
    return fox, z_plug_bot


def export_selected_stl(objs, filepath):
    bpy.ops.object.select_all(action='DESELECT')
    for o in objs: o.select_set(True)
    bpy.context.view_layer.objects.active = objs[0]
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)


def make_mat(name, rgba, roughness=0.44, subsurface=0.0):
    mat = bpy.data.materials.new(name=name); bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba; bsdf.inputs["Roughness"].default_value = roughness
    if "Subsurface Weight" in bsdf.inputs and subsurface > 0: bsdf.inputs["Subsurface Weight"].default_value = subsurface
    return mat


def assign_mat_smooth(obj, mat, angle_deg=42.0):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons: p.use_smooth = True
    mod = obj.modifiers.new(name="EdgeSplit", type='EDGE_SPLIT'); mod.use_edge_angle = True; mod.split_angle = math.radians(angle_deg)


def main():
    clean_scene()
    print("=== [1/4] Building Sakura Vipaka v3.3 1-Piece Cloud + Tightened 3-Rib (0.02/0.05/0.08mm) Coupon ===")
    tok_bud     = build_sakura_token_variant("tsubomi_bud")
    tok_classic = build_sakura_token_variant("somei_yoshino")
    tok_full    = build_sakura_token_variant("yaezakura_full")
    tok_crown   = build_sakura_token_variant("mankai_crown")
    eight_token_meshes = [
        tok_bud.data, tok_bud.data,
        tok_classic.data, tok_classic.data,
        tok_full.data, tok_full.data,
        tok_crown.data, tok_crown.data,
    ]
    twelve_test_meshes = [
        tok_bud.data, tok_classic.data, tok_full.data, tok_crown.data,
        tok_classic.data, tok_full.data, tok_classic.data, tok_crown.data,
        tok_bud.data, tok_classic.data, tok_full.data, tok_full.data,
    ]

    cloud, cloud_shell, mounts = build_test_onepiece_cloud()
    stub = build_test_branch_stub(cloud_shell)
    ms_sh = cloud_shell.data; bpy.data.objects.remove(cloud_shell, do_unlink=True); bpy.data.meshes.remove(ms_sh, do_unlink=True)
    fox_plug, z_fox_bot = build_test_kitsune_plug()

    min_d = min((mounts[i][4] - mounts[j][4]).length for i in range(len(mounts)) for j in range(i + 1, len(mounts)))
    print(f"  12 Crater-Free Tightened Sockets Placed (0.02 / 0.05 / 0.08 mm x 10°..65°). Min 3D spacing = {min_d:.2f} mm")
    assert min_d >= 9.6, f"Test sockets too close ({min_d:.2f} mm)!"

    print("=== [2/4] Verifying Zero 3D Boolean Interference Across All 12 Tightened Sockets ===")
    seated_objs = []
    for idx_m, (col_idx, r_label, ang_deg, r_clr, pos, norm) in enumerate(mounts):
        bo = bpy.data.objects.new(f"TestSeated_{idx_m}_{r_label}", twelve_test_meshes[idx_m].copy())
        bo.matrix_world = orient_matrix_sky_aligned(pos + norm * Z_BLOSSOM_FRONT_OFFSET, norm, spin=idx_m * 0.7) @ Matrix.Rotation(math.pi, 4, 'X')
        bpy.context.collection.objects.link(bo)
        seated_objs.append(bo)

    for na, oa, nb, ob in [
        ("stub", stub, "test_cloud",   cloud),
        ("stub", stub, "kitsune_plug", fox_plug),
        ("test_cloud", cloud, "kitsune_plug", fox_plug),
    ]:
        ov = check_exact_overlap(oa, ob)
        print(f"  [Exact Bool] {na:12s} <-> {nb:12s}: {ov:.6f} mm³")
        assert ov <= 1e-4, f"Collision {na}<->{nb}: {ov:.6f} mm³"

    for idx_m, bo in enumerate(seated_objs):
        ov_c = check_exact_overlap(cloud, bo)
        ov_s = check_exact_overlap(stub, bo)
        assert ov_c <= 1e-4 and ov_s <= 1e-4, f"Collision on socket {idx_m} ({mounts[idx_m][1]}): cloud={ov_c:.5f}, stub={ov_s:.5f}"
    for i in range(len(seated_objs)):
        for j in range(i + 1, len(seated_objs)):
            ov_bb = check_exact_overlap(seated_objs[i], seated_objs[j])
            assert ov_bb <= 1e-4, f"Blossom pair {i}<->{j} overlap: {ov_bb:.5f} mm³"
    print("  [PASS] All 12 tightened 3-rib sockets (0.02/0.05/0.08 mm across 10°..65°) = 0.000000 mm³ interference!")

    print("=== [3/4] Exporting Ready-to-Slice Z=0 Test STLs ===")
    mc_z0 = cloud.data.copy(); mc_z0.transform(Matrix.Translation((0.0, 0.0, -Z_COLLAR)))
    cloud_z0 = bpy.data.objects.new("TestCloudZ0", mc_z0); cloud_z0.location = (-36.0, 0.0, 0.0)
    bpy.context.collection.objects.link(cloud_z0)
    bpy.ops.object.select_all(action='DESELECT'); cloud_z0.select_set(True); bpy.context.view_layer.objects.active = cloud_z0
    bpy.ops.object.transform_apply(location=True)
    export_selected_stl([cloud_z0], os.path.join(PLATES_DIR, "test_cloud.stl"))

    stub_z0 = stub.copy(); stub_z0.data = stub.data.copy(); stub_z0.location = (32.0, 22.0, 0.0)
    bpy.context.collection.objects.link(stub_z0)
    bpy.ops.object.select_all(action='DESELECT'); stub_z0.select_set(True); bpy.context.view_layer.objects.active = stub_z0
    bpy.ops.object.transform_apply(location=True)
    export_selected_stl([stub_z0], os.path.join(PLATES_DIR, "test_branch_stub.stl"))

    fox_z0 = fox_plug.copy(); fox_z0.data = fox_plug.data.copy(); fox_z0.location = (32.0, -14.0, -z_fox_bot)
    bpy.context.collection.objects.link(fox_z0)
    bpy.ops.object.select_all(action='DESELECT'); fox_z0.select_set(True); bpy.context.view_layer.objects.active = fox_z0
    bpy.ops.object.transform_apply(location=True)
    export_selected_stl([fox_z0], os.path.join(PLATES_DIR, "test_kitsune_sample.stl"))

    blossom_plate_objs = []
    for k, m_tok in enumerate(eight_token_meshes):
        bk = bpy.data.objects.new(f"TestBlossomPlate_{k}", m_tok.copy())
        bk.location = (66.0 + (k % 2) * 16.5, 24.0 - (k // 2) * 16.5, 0.0)
        bpy.context.collection.objects.link(bk)
        bpy.ops.object.select_all(action='DESELECT'); bk.select_set(True); bpy.context.view_layer.objects.active = bk
        bpy.ops.object.transform_apply(location=True); blossom_plate_objs.append(bk)
    export_selected_stl(blossom_plate_objs, os.path.join(PLATES_DIR, "test_blossoms_8x.stl"))

    all_plate = [cloud_z0, stub_z0, fox_z0] + blossom_plate_objs
    for po in all_plate:
        z_min = min((po.matrix_world @ v.co).z for v in po.data.vertices)
        assert abs(z_min) < 1e-4, f"Object {po.name} not flat on Z=0 (z_min={z_min:.5f})!"
    for i in range(len(all_plate)):
        for j in range(i + 1, len(all_plate)):
            ov_p = check_exact_overlap(all_plate[i], all_plate[j])
            assert ov_p <= 1e-4, f"Plate Z=0 collision {all_plate[i].name}<->{all_plate[j].name}: {ov_p}"
    export_selected_stl(all_plate, os.path.join(PLATES_DIR, "plate_quick_fit_test.stl"))

    for h in (tok_bud, tok_classic, tok_full, tok_crown):
        h.hide_render = True

    print("=== [4/4] Rendering Denoised Cycles Studio Preview of v3.3 1-Piece Cloud & 3-Rib Kit ===")
    mat_bark   = make_mat("Bark",   (0.18, 0.10, 0.07, 1.0), roughness=0.58)
    mat_leaf   = make_mat("Leaf",   (0.17, 0.42, 0.19, 1.0), roughness=0.54, subsurface=0.14)
    mat_stone  = make_mat("Stone",  (0.27, 0.30, 0.33, 1.0), roughness=0.52)
    mat_sakura = make_mat("Sakura", (0.97, 0.62, 0.72, 1.0), roughness=0.36, subsurface=0.25)

    stub.location.x -= 68.0
    cloud.location = Vector((-68.0, 0.0, 12.0))
    fox_plug.location.x -= 68.0

    assign_mat_smooth(stub, mat_bark, 48.0)
    assign_mat_smooth(cloud, mat_leaf, 44.0)
    assign_mat_smooth(fox_plug, mat_stone, 36.0)
    for idx_m, bo in enumerate(seated_objs):
        bo.location += Vector((-68.0, 0.0, 12.0))
        assign_mat_smooth(bo, mat_sakura, 42.0)
        if mounts[idx_m][0] == 2:
            bo.location += mounts[idx_m][5] * 13.5

    for po in all_plate: po.location.x += 48.0
    assign_mat_smooth(cloud_z0, mat_leaf, 44.0)
    assign_mat_smooth(stub_z0, mat_bark, 48.0)
    assign_mat_smooth(fox_z0, mat_stone, 36.0)
    for bk in blossom_plate_objs: assign_mat_smooth(bk, mat_sakura, 42.0)

    bpy.ops.mesh.primitive_plane_add(size=950.0, location=(0, 0, 0))
    assign_mat_smooth(bpy.context.active_object, make_mat("Travertine", (0.56, 0.51, 0.45, 1.0), roughness=0.68), 60.0)

    for nm, en, col, ang_d, rot in [
        ("KeySun",  1.95, (1.00, 0.96, 0.90),  6.5, (46,  16,  28)),
        ("FillSun", 0.72, (0.88, 0.94, 1.00), 28.0, (60, -20, -42)),
        ("RimSun",  1.15, (1.00, 0.92, 0.82), 11.0, (38,   0, 158)),
    ]:
        ld = bpy.data.lights.new(name=nm, type='SUN'); ld.energy = en; ld.color = col; ld.angle = math.radians(ang_d)
        lo = bpy.data.objects.new(name=nm, object_data=ld); lo.rotation_euler = tuple(math.radians(a) for a in rot)
        bpy.context.collection.objects.link(lo)

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 80; scene.cycles.use_denoising = True
    try: scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'

    world = bpy.data.worlds.new("TestStudio"); scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value = (0.90, 0.87, 0.82, 1.0); bg.inputs[1].default_value = 0.35

    target = bpy.data.objects.new("Target", None); target.location = (6.0, -2.0, 22.0); bpy.context.collection.objects.link(target)
    cam_d = bpy.data.cameras.new("Cam"); cam_d.lens = 45.0
    cam_o = bpy.data.objects.new("Cam", object_data=cam_d); cam_o.location = (6.0, -325.0, 138.0); bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o
    tr = cam_o.constraints.new(type='TRACK_TO'); tr.target = target; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'

    scene.render.resolution_x = 1650; scene.render.resolution_y = 980
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_test_coupon.png")
    bpy.ops.render.render(write_still=True)
    print("=== [Quick Test Kit v3.3 Blender Stage Complete] ===")


main()
'''

FREECAD_TEST_CODE = r'''
import os, sys
FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path: sys.path.append(FREECAD_LIB)
import FreeCAD as App, Mesh

project_dir = sys.argv[-1]
plates_dir = os.path.join(project_dir, "plates")

doc = App.newDocument("VipakaQuickFitCoupon")
for pname in [
    "test_cloud",
    "test_branch_stub",
    "test_kitsune_sample",
    "test_blossoms_8x",
    "plate_quick_fit_test",
]:
    m = Mesh.Mesh(os.path.join(plates_dir, f"{pname}.stl"))
    assert m.isSolid(), f"FreeCAD Mesh.isSolid() failed on {pname}!"
    assert not m.hasNonManifolds(), f"FreeCAD Mesh.hasNonManifolds() failed on {pname}!"
    if pname != "plate_quick_fit_test":
        feat = doc.addObject("Mesh::Feature", pname); feat.Mesh = m
    print(f"  [FreeCAD Verified Solid] {pname}.stl ({m.CountFacets} facets, Volume={m.Volume:.1f} mm³)")

doc.recompute()
doc.saveAs(os.path.join(project_dir, "test_fit_coupon.FCStd"))
App.closeDocument(doc.Name)
for fn in os.listdir(project_dir):
    if fn.endswith(".FCBak"): os.remove(os.path.join(project_dir, fn))
'''


def run_test_build():
    print(">>> Stage 1: Building & Auditing Quick Test Coupon v3.3 (1-Piece Cloud + 3-Rib Matrix) in Blender 5.0...")
    subprocess.run(["blender", "--background", "--python-exit-code", "1", "--python-expr", BLENDER_TEST_CODE, "--", PROJECT_DIR], check=True)
    print(">>> Stage 2: Verifying Solids & Saving `test_fit_coupon.FCStd` in FreeCAD...")
    subprocess.run(["python3", "-c", FREECAD_TEST_CODE, PROJECT_DIR], check=True)
    print(">>> Stage 3: Rendering 4-View Orthographic Sheet `previews/test_coupon_diagnostic.png`...")
    subprocess.run(["python3", os.path.join(TOOLS_DIR, "render_views.py"), os.path.join(PLATES_DIR, "plate_quick_fit_test.stl"), os.path.join(PREVIEWS_DIR, "test_coupon_diagnostic.png")], check=True)
    print(">>> QUICK TEST PRINT KIT v3.3 BUILT & VERIFIED SUCCESSFULLY!")


if __name__ == "__main__":
    run_test_build()
