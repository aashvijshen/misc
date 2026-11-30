#!/usr/bin/env python3
"""Shared Parametric Builder, Manifold/Collision/Kinematic Verifier & Studio Renderer
for the Seasonal Bonsai Habit-Tracker Collection (`habit_tree/variants/*`).

Supports 3 complete seasonal architectures (each with 100% bespoke geometry across all 6 parts):
  1. `autumn_maple` — Sokan Twin-Trunk Maple, 7 Star-Scalloped Pagoda Fans, Level Loam Lid,
                      Large Shapeless Rippled Blue Puddle, 8-Faceted Tokoname Tray, 100 Crimson Maple Leaves
  2. `summer_yuzu`  — Hokidachi Center-Goblet Citrus, 5 Clustered Leaf-Rosette Domes, Level Raked Zen Sand Lid,
                      5-Stone Curved Stepping Path, 16-Flute Scalloped Terracotta Planter, 100 Golden Yuzu Fruits
  3. `winter_pine`  — Fukinagashi Right-Rooted Windswept Pine, 5 Asymmetric Windswept Wing Pads,
                      Level Pebbley-Gravel Alpine Bed, Glacial Ice Outcrop, 4-Lobed Mokko Tray, 100 6-Pt Snowflakes
"""

import os
import subprocess
import sys

TOOLS_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", "..", "tools"))

BLENDER_SEASONAL_WORKER = r'''
import bpy
import bmesh
import json
import math
import os
import random
import sys
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree

VARIANT_ID = sys.argv[-3]
VARIANT_DIR = sys.argv[-2]
AUDIT_ONLY = (sys.argv[-1] == "audit_only")

PLATES_DIR = os.path.join(VARIANT_DIR, "plates")
PREVIEWS_DIR = os.path.join(VARIANT_DIR, "previews")
os.makedirs(PLATES_DIR, exist_ok=True)
os.makedirs(PREVIEWS_DIR, exist_ok=True)

# ---------------------------------------------------------------------------
# TOP-LEVEL BAMBU A1 CONSTANTS & CALIBRATED CLEARANCES (Identical to Iter 2.5)
# ---------------------------------------------------------------------------
NOZZLE_DIA       = 0.40
LINE_WIDTH       = 0.42
CLR_STRUCT_RAD   = 0.15   # Calibrated hex flat-to-flat clearance (r_hex 3.85 -> 4.02 mm; 6.28 -> 6.45 mm)
CLR_STRUCT_AXIAL = 0.14   # Axial shoulder clearance
CLR_FLOWER_RAD   = 0.15   # Calibrated Ø3.24 mm peg in Ø3.54 mm 360°-closed round bore
POT_RX, POT_RY   = 70.0, 50.0
Z_POT_SHELF      = 22.80
Z_LID_BOT        = Z_POT_SHELF + 0.25   # 23.05 mm
Z_TRUNK_BOT      = 28.25

# ---------------------------------------------------------------------------
# VARIANT-SPECIFIC ARCHITECTURAL SPECIFICATIONS
# ---------------------------------------------------------------------------
if VARIANT_ID == "autumn_maple":
    TRUNK_BASE_XY = Vector((-24.5, 3.5))
    Z_ACCENT_BOT  = 29.60
    ACCENT_SHIFT  = (-23.0, 6.5, -Z_ACCENT_BOT)
    TRUNK_SHIFT   = ( 16.0, -3.5, -Z_TRUNK_BOT)
    PART_NAMES = ("pot_base", "soil_lid", "zen_puddle", "bonsai_trunk", "canopy_pads", "maple_leaf")
    PLATE_NAMES = (
        "plate1_pot_base.stl",
        "plate2_soil_lid.stl",
        "plate3_zen_puddle.stl",
        "plate4_bonsai_trunk.stl",
        "plate5_canopy_pads.stl",
        "plate6_100_maple_leaves.stl",
    )
    Z_TOKEN_FRONT_OFFSET = 2.35
    # 7 Star-Scalloped Pagoda Maple Fans sorted by Z (4 on Mother Trunk + 3 on Pond-Leaning Daughter Trunk = 100 leaves!)
    PAD_SPECS = [
        ("Pad1_MotherLowLeft",     Vector((-61.5, -27.0,  86.0)), (30.0, 22.8, 13.0),  22.0,  76.20, Vector((-47.0, -18.5)), 17),
        ("Pad2_DaughterLowFront",  Vector(( 55.5, -30.5,  99.1)), (29.5, 22.2, 12.8), -20.0,  89.40, Vector(( 39.5, -20.8)), 17),
        ("Pad3_DaughterBackRight", Vector(( 54.0,  35.5, 114.5)), (27.2, 21.0, 12.5),  24.0, 105.00, Vector(( 40.0,  25.5)), 13),
        ("Pad4_MotherMidBackLeft", Vector((-55.0,  35.0, 118.0)), (27.5, 21.5, 12.6), -26.0, 108.40, Vector((-41.5,  25.5)), 15),
        ("Pad5_MotherBackCenter",  Vector(( -1.5,  52.5, 127.0)), (27.2, 21.0, 12.6),   4.0, 117.50, Vector(( -2.0,  43.0)), 14),
        ("Pad6_DaughterSubCrown",  Vector(( 25.0,   2.0, 143.5)), (25.0, 19.8, 12.8),  -6.0, 134.00, Vector(( 20.5,   1.5)), 11),
        ("Pad7_MotherCrownApex",   Vector((-22.5,   0.5, 161.5)), (26.0, 20.5, 13.0),   0.0, 151.50, Vector((-20.5,   0.5)), 13),
    ]
    GRID_XY = [
        (-76.0, -62.0), (0.0, -62.0), (76.0, -62.0),
        (-76.0,   0.0), (0.0,   0.0), (76.0,   0.0),
        (  0.0,  62.0),
    ]

elif VARIANT_ID == "summer_yuzu":
    TRUNK_BASE_XY = Vector((2.0, 5.0))
    Z_ACCENT_BOT  = 28.80
    ACCENT_SHIFT  = (-2.0, 18.0, -Z_ACCENT_BOT)
    TRUNK_SHIFT   = (-2.0, -5.0, -Z_TRUNK_BOT)
    PART_NAMES = ("pot_base", "soil_lid", "stepping_stones", "bonsai_trunk", "canopy_pads", "yuzu_fruit")
    PLATE_NAMES = (
        "plate1_pot_base.stl",
        "plate2_soil_lid.stl",
        "plate3_stepping_stones.stl",
        "plate4_bonsai_trunk.stl",
        "plate5_canopy_pads.stl",
        "plate6_100_yuzu_fruits.stl",
    )
    Z_TOKEN_FRONT_OFFSET = 2.65
    # 5 Lush Clustered Leaf-Rosette Orchard Domes (Symmetrical Hokidachi Goblet Crown = 100 Yuzu fruits!)
    PAD_SPECS = [
        ("Pad1_OrchardFrontLeft",  Vector((-48.0, -18.5, 100.0)), (30.5, 26.0, 14.8),  15.0,  88.80, Vector((-35.5, -12.5)), 20),
        ("Pad2_OrchardFrontRight", Vector(( 50.0, -18.5, 103.0)), (30.5, 26.0, 14.8), -15.0,  91.80, Vector(( 37.5, -12.5)), 20),
        ("Pad3_OrchardBackLeft",   Vector((-40.0,  32.5, 121.0)), (29.0, 24.5, 14.4), -20.0, 110.20, Vector((-30.0,  24.5)), 19),
        ("Pad4_OrchardBackRight",  Vector(( 44.0,  32.5, 124.0)), (29.0, 24.5, 14.4),  20.0, 113.20, Vector(( 34.0,  24.5)), 19),
        ("Pad5_OrchardApexDome",   Vector((  2.0,   5.0, 155.5)), (31.5, 27.0, 15.0),   0.0, 144.00, Vector((  2.0,   5.0)), 22),
    ]
    GRID_XY = [(-74.0, -38.0), (0.0, -38.0), (74.0, -38.0), (-40.0, 38.0), (40.0, 38.0)]

elif VARIANT_ID == "winter_pine":
    TRUNK_BASE_XY = Vector((22.0, 4.0))
    Z_ACCENT_BOT  = 29.50
    ACCENT_SHIFT  = (24.5, 6.5, -Z_ACCENT_BOT)
    TRUNK_SHIFT   = (-10.0, -4.0, -Z_TRUNK_BOT)
    PART_NAMES = ("pot_base", "soil_lid", "ice_outcrop", "bonsai_trunk", "canopy_pads", "snow_crystal")
    PLATE_NAMES = (
        "plate1_pot_base.stl",
        "plate2_soil_lid.stl",
        "plate3_ice_outcrop.stl",
        "plate4_bonsai_trunk.stl",
        "plate5_canopy_pads.stl",
        "plate6_100_snow_crystals.stl",
    )
    Z_TOKEN_FRONT_OFFSET = 2.40
    # 5 Asymmetric Wind-Swept Wing Pads (Right-rooted Fukinagashi sweeping dramatically left = 100 snowflakes!)
    PAD_SPECS = [
        ("Pad1_WindsweptLeftWing", Vector((-48.0, -23.0,  96.5)), (34.0, 23.8, 13.6),  10.0,  86.20, Vector((-31.0, -15.5)), 21),
        ("Pad2_RightCliffWing",    Vector(( 51.5, -23.5,  94.0)), (28.5, 22.2, 13.2), -16.0,  84.00, Vector(( 39.5, -16.5)), 18),
        ("Pad3_BackAlpineWing",    Vector((  2.0,  48.5, 114.5)), (30.0, 23.0, 13.5),   5.0, 104.20, Vector((  3.5,  37.0)), 20),
        ("Pad4_UpperLeftStreamer", Vector((-47.0,  28.5, 129.5)), (31.0, 23.0, 13.5), -16.0, 119.20, Vector((-32.5,  20.5)), 20),
        ("Pad5_WindsweptApex",     Vector(( -1.5,   1.5, 158.0)), (29.5, 22.8, 13.8),   4.0, 147.50, Vector((  1.5,   1.5)), 21),
    ]
    GRID_XY = [(-76.0, -38.0), (0.0, -38.0), (76.0, -38.0), (-42.0, 38.0), (42.0, 38.0)]

else:
    raise ValueError(f"Unknown VARIANT_ID: {VARIANT_ID}")

assert sum(p[6] for p in PAD_SPECS) == 100, "Total token count must equal 100!"


# ---------------------------------------------------------------------------
# CORE SOLID / BOOLEAN / MANIFOLD HELPERS
# ---------------------------------------------------------------------------
def clean_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def apply_all_modifiers(obj):
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def bool_op(target, cutter, operation='DIFFERENCE', delete_cutter=True):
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


def make_inflated_cutter(src_obj, offset_mm, voxel_size=0.35):
    cut = src_obj.copy()
    cut.data = src_obj.data.copy()
    bpy.context.collection.objects.link(cut)
    disp = cut.modifiers.new("Inflate", 'DISPLACE')
    disp.mid_level = 0.0
    disp.strength = offset_mm
    rem = cut.modifiers.new("CleanShell", 'REMESH')
    rem.mode = 'VOXEL'
    rem.voxel_size = voxel_size
    apply_all_modifiers(cut)
    return cut


def make_swept_clearance_cutter(src_obj, offset_mm, z_offsets, voxel_size=0.34):
    base = src_obj.copy()
    base.data = src_obj.data.copy()
    bpy.context.collection.objects.link(base)
    disp = base.modifiers.new("Inflate", 'DISPLACE')
    disp.mid_level = 0.0
    disp.strength = offset_mm
    apply_all_modifiers(base)

    copies = []
    for idx, dz in enumerate(z_offsets):
        cp = bpy.data.objects.new(f"Sweep_{idx}", base.data.copy())
        cp.location.z = dz
        bpy.context.collection.objects.link(cp)
        copies.append(cp)

    m_b = base.data
    bpy.data.objects.remove(base, do_unlink=True)
    bpy.data.meshes.remove(m_b, do_unlink=True)

    bpy.ops.object.select_all(action='DESELECT')
    for cp in copies:
        cp.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    bpy.ops.object.transform_apply(location=True)
    if len(copies) > 1:
        bpy.ops.object.join()
    swept = bpy.context.active_object
    rem = swept.modifiers.new("VoxelSweep", 'REMESH')
    rem.mode = 'VOXEL'
    rem.voxel_size = voxel_size
    apply_all_modifiers(swept)
    return swept


def ensure_manifold(obj, check_single_island=False):
    bpy.context.view_layer.objects.active = obj
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0008)
    bmesh.ops.dissolve_degenerate(bm, dist=0.0004, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)

    for _ in range(4):
        wire_edges = [e for e in bm.edges if len(e.link_faces) == 0]
        if wire_edges:
            bmesh.ops.delete(bm, geom=wire_edges, context='EDGES')
        loose_verts = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose_verts:
            bmesh.ops.delete(bm, geom=loose_verts, context='VERTS')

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
        for e in bm.edges:
            if len(e.link_faces) > 2:
                smallest = min(e.link_faces, key=lambda lf: lf.calc_area())
                dup_faces.add(smallest)
        if dup_faces:
            bmesh.ops.delete(bm, geom=list(dup_faces), context='FACES_ONLY')

        boundary_edges = [e for e in bm.edges if len(e.link_faces) == 1]
        if boundary_edges:
            bmesh.ops.holes_fill(bm, edges=boundary_edges, sides=24)
            bmesh.ops.triangulate(bm, faces=bm.faces)
        elif not any(not e.is_manifold for e in bm.edges):
            break

    if check_single_island and len(bm.verts) > 0:
        visited = set()
        islands = []
        for v in bm.verts:
            if v not in visited:
                comp = []
                stack = [v]
                visited.add(v)
                while stack:
                    curr = stack.pop()
                    comp.append(curr)
                    for e in curr.link_edges:
                        nb = e.other_vert(curr)
                        if nb not in visited:
                            visited.add(nb)
                            stack.append(nb)
                islands.append(comp)
        if len(islands) > 1:
            keep = set(max(islands, key=len))
            drop = [v for v in bm.verts if v not in keep]
            bmesh.ops.delete(bm, geom=drop, context='VERTS')

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    non_m = [e for e in bm.edges if not e.is_manifold]
    vol = abs(bm.calc_volume())
    n_tris = len(bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    assert len(non_m) == 0, f"MANIFOLD ERROR on {obj.name}: {len(non_m)} non-manifold edges!"
    return n_tris, vol


def check_exact_overlap(obj_a, obj_b):
    bba = [obj_a.matrix_world @ Vector(c) for c in obj_a.bound_box]
    bbb = [obj_b.matrix_world @ Vector(c) for c in obj_b.bound_box]
    if (max(v.x for v in bba) < min(v.x for v in bbb) or min(v.x for v in bba) > max(v.x for v in bbb) or
        max(v.y for v in bba) < min(v.y for v in bbb) or min(v.y for v in bba) > max(v.y for v in bbb) or
        max(v.z for v in bba) < min(v.z for v in bbb) or min(v.z for v in bbb) > max(v.z for v in bbb)):
        return 0.0

    ma = obj_a.data.copy()
    ta = bpy.data.objects.new("TmpCheckA", ma)
    ta.matrix_world = obj_a.matrix_world.copy()
    bpy.context.collection.objects.link(ta)

    mb = obj_b.data.copy()
    tb = bpy.data.objects.new("TmpCheckB", mb)
    tb.matrix_world = obj_b.matrix_world.copy()
    bpy.context.collection.objects.link(tb)

    bpy.ops.object.select_all(action='DESELECT')
    ta.select_set(True); tb.select_set(True)
    bpy.context.view_layer.objects.active = ta
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    mod = ta.modifiers.new("Common", 'BOOLEAN')
    mod.operation = 'INTERSECT'; mod.solver = 'EXACT'; mod.object = tb
    bpy.context.view_layer.objects.active = ta
    bpy.ops.object.modifier_apply(modifier=mod.name)

    bm = bmesh.new(); bm.from_mesh(ta.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    vol = abs(bm.calc_volume()) if len(bm.faces) > 0 else 0.0
    bm.free()

    bpy.data.objects.remove(ta, do_unlink=True)
    bpy.data.objects.remove(tb, do_unlink=True)
    bpy.data.meshes.remove(ma, do_unlink=True)
    bpy.data.meshes.remove(mb, do_unlink=True)
    return vol


def catmull_rom_chain(pts, samples_per_seg=16):
    ext = [pts[0] + (pts[0] - pts[1])] + list(pts) + [pts[-1] + (pts[-1] - pts[-2])]
    out = []
    for i in range(1, len(ext) - 2):
        p0, p1, p2, p3 = ext[i - 1], ext[i], ext[i + 1], ext[i + 2]
        n = samples_per_seg if i < len(ext) - 3 else samples_per_seg + 1
        for s in range(n):
            t = s / float(samples_per_seg)
            t2, t3 = t * t, t * t * t
            v = 0.5 * ((2.0 * p1) + (-p0 + p2) * t +
                       (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 +
                       (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)
            out.append(v)
    return out


def make_revolved_solid(name, profile_zr, n_theta=64, xy_func=None):
    bm = bmesh.new()
    rings = []
    for z, r in profile_zr:
        if r <= 0.0:
            cx, cy = xy_func(0.0, 0.0, z) if xy_func is not None else (0.0, 0.0)
            rings.append([bm.verts.new((cx, cy, z))])
        else:
            ring = []
            for i in range(n_theta):
                th = 2.0 * math.pi * i / n_theta
                x, y = xy_func(r, th, z) if xy_func is not None else (r * math.cos(th), r * math.sin(th))
                ring.append(bm.verts.new((x, y, z)))
            rings.append(ring)

    for idx in range(len(rings) - 1):
        r1, r2 = rings[idx], rings[idx + 1]
        if len(r1) == 1:
            for i in range(n_theta):
                bm.faces.new((r1[0], r2[(i + 1) % n_theta], r2[i]))
        elif len(r2) == 1:
            for i in range(n_theta):
                bm.faces.new((r1[i], r1[(i + 1) % n_theta], r2[0]))
        else:
            for i in range(n_theta):
                ni = (i + 1) % n_theta
                bm.faces.new((r1[i], r1[ni], r2[ni], r2[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh")
    bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def orient_matrix(pos, z_axis, spin=0.0):
    z = z_axis.normalized()
    ref = Vector((0.0, 1.0, 0.0)) if abs(z.y) < 0.9 else Vector((1.0, 0.0, 0.0))
    x0 = ref.cross(z).normalized()
    y0 = z.cross(x0).normalized()
    cs, sn = math.cos(spin), math.sin(spin)
    x = x0 * cs + y0 * sn
    y = -x0 * sn + y0 * cs
    m = Matrix.Identity(4)
    m[0][0], m[1][0], m[2][0] = x.x, x.y, x.z
    m[0][1], m[1][1], m[2][1] = y.x, y.y, y.z
    m[0][2], m[1][2], m[2][2] = z.x, z.y, z.z
    m[0][3], m[1][3], m[2][3] = pos.x, pos.y, pos.z
    return m


def make_hex_tenon(name, center_xy, z_shoulder, z_seat, cyl_height, r_hex, tip_chamfer=0.80, rot_z=0.0):
    prof = [
        (z_shoulder - 6.20,                 0.0),
        (z_shoulder - 2.20,                 r_hex + 0.45),
        (z_shoulder - 0.08,                 r_hex),
        (z_seat + cyl_height,               r_hex),
        (z_seat + cyl_height + tip_chamfer, max(0.6, r_hex - tip_chamfer)),
        (z_seat + cyl_height + tip_chamfer, 0.0),
    ]
    obj = make_revolved_solid(name, prof, n_theta=6)
    obj.rotation_euler = (0.0, 0.0, rot_z)
    obj.location = (center_xy.x, center_xy.y, 0.0)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def make_hex_socket_cutter(name, center_xy, z_bed, cyl_depth, r_hex, rot_z=0.0, bed_chamfer=0.55):
    prof = [
        (z_bed - 0.60,              0.0),
        (z_bed - 0.60,              r_hex + bed_chamfer + 0.60),
        (z_bed + bed_chamfer,       r_hex),
        (z_bed + cyl_depth,         r_hex),
        (z_bed + cyl_depth + r_hex, 0.0),
    ]
    obj = make_revolved_solid(name, prof, n_theta=6)
    obj.rotation_euler = (0.0, 0.0, rot_z)
    obj.location = (center_xy.x, center_xy.y, 0.0)
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def make_removable_socket_cutter_mesh():
    r_bore = 1.62 + CLR_FLOWER_RAD  # 1.77 mm -> Ø3.54 mm calibrated bore
    prof = [
        (-4.05, 0.00),
        (-3.25, r_bore),
        ( 0.05, r_bore),
        ( 0.35, 2.12),
        ( 0.68, 2.22),
        ( 0.82, 4.35),
        ( 1.06, 5.15),
        ( 1.42, 5.55),
        ( 6.20, 5.65),
        ( 6.20, 0.00),
    ]
    obj = make_revolved_solid("SocketCutterProto", prof, n_theta=48)
    m = obj.data.copy()
    bpy.data.objects.remove(obj, do_unlink=True)
    return m


# ---------------------------------------------------------------------------
# 1. BESPOKE SEASONAL POTS + ~110 cm³ INTERNAL 100-TOKEN STORAGE VAULTS
# ---------------------------------------------------------------------------
def tray_perimeter_mod(th):
    """Smooth perimeter silhouette shared by Pot & Soil Lid counterbore interface."""
    if VARIANT_ID == "autumn_maple":
        # Crisp 8-faceted Tokoname octagonal-oval bonsai tray
        return 1.0 / (abs(math.cos(4.0 * th)) * 0.044 + 0.978)
    elif VARIANT_ID == "summer_yuzu":
        # Classic Mediterranean oval interior (16 scallops are sculpted on exterior belly!)
        return 1.0 + 0.012 * math.cos(2.0 * th)
    else:
        # Prized Japanese 4-lobed Mokko quatrefoil bonsai tray
        return 1.0 + 0.052 * math.cos(4.0 * th) - 0.016 * math.cos(8.0 * th)


def build_pot_base():
    if VARIANT_ID == "autumn_maple":
        # Crisp chamfered Tokoname tray profile with angular bevel lip
        profile = [
            (-1.00, 0.000), (-1.00, 0.725), ( 3.40, 0.785), ( 3.40, 0.830),
            ( 6.50, 0.880), (18.50, 0.960), (20.00, 0.942), (21.80, 0.942),
            (24.50, 0.995), (26.00, 1.050), (28.60, 1.050), (29.00, 1.020),
            (28.60, 0.912), (Z_POT_SHELF, 0.892), (Z_POT_SHELF, 0.685),
            ( 2.52, 0.650), ( 2.52, 0.000),
        ]
        n_foot_sides = 8
    elif VARIANT_ID == "summer_yuzu":
        # Warm Mediterranean Cotto planter with corded belly band & rolled terracotta lip
        profile = [
            (-1.00, 0.000), (-1.00, 0.725), ( 3.40, 0.785), ( 3.40, 0.825),
            ( 7.50, 0.885), (16.50, 0.950), (17.80, 0.972), (19.40, 0.972),
            (20.60, 0.952), (24.80, 0.995), (26.00, 1.060), (28.50, 1.065),
            (29.00, 1.035), (28.60, 0.912), (Z_POT_SHELF, 0.892),
            (Z_POT_SHELF, 0.685), ( 2.52, 0.650), ( 2.52, 0.000),
        ]
        n_foot_sides = 36
    else:
        # Deep Cobalt Mokko Quatrefoil tray with double waist reveal
        profile = [
            (-1.00, 0.000), (-1.00, 0.725), ( 3.40, 0.785), ( 3.40, 0.828),
            ( 6.00, 0.875), (15.50, 0.955), (17.00, 0.938), (20.50, 0.938),
            (22.20, 0.975), (25.50, 1.005), (26.40, 1.055), (28.50, 1.058),
            (29.00, 1.032), (28.60, 0.912), (Z_POT_SHELF, 0.892),
            (Z_POT_SHELF, 0.685), ( 2.52, 0.650), ( 2.52, 0.000),
        ]
        n_foot_sides = 24

    def pot_xy(s, th, z):
        base_m = tray_perimeter_mod(th)
        # Exterior-only 16-flute scalloping on Summer Cotto planter belly!
        ext_flute = 0.0
        if VARIANT_ID == "summer_yuzu" and s > 0.80 and 6.0 <= z <= 25.0 and not (z >= Z_POT_SHELF and s < 0.95):
            w_z = math.sin(math.pi * (z - 6.0) / 19.0)
            ext_flute = 0.022 * w_z * math.cos(16.0 * th)
        is_inner_cb = (z >= Z_POT_SHELF and 0.80 < s < 0.95)
        d_ang = math.atan2(math.sin(th - math.pi / 2.0), math.cos(th - math.pi / 2.0))
        key_indent = -0.045 * math.exp(-((d_ang / 0.24) ** 2)) if is_inner_cb else 0.0
        mod = base_m + ext_flute + key_indent
        return POT_RX * s * mod * math.cos(th), POT_RY * s * mod * math.sin(th)

    pot = make_revolved_solid("pot_base", profile, n_theta=144, xy_func=pot_xy)

    for idx_f, deg in enumerate((38, 142, 218, 322)):
        ang = math.radians(deg)
        fx = POT_RX * 0.74 * math.cos(ang)
        fy = POT_RY * 0.74 * math.sin(ang)
        foot_prof = [(-1.50, 0.00), (-1.50, 9.60), (5.20, 10.10), (7.80, 7.90), (7.80, 0.00)]
        foot = make_revolved_solid(f"Foot_{idx_f}", foot_prof, n_theta=n_foot_sides)
        foot.scale = (1.30, 0.90, 1.0)
        foot.rotation_euler = (0.0, 0.0, ang + math.pi / 2.0)
        foot.location = (fx, fy, 0.0)
        bpy.ops.object.select_all(action='DESELECT')
        foot.select_set(True); bpy.context.view_layer.objects.active = foot
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bool_op(pot, foot, 'UNION')

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 25.0))
    z0_clip = bpy.context.active_object
    z0_clip.scale = (220.0, 180.0, 50.0)
    bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(pot, z0_clip, 'INTERSECT')

    _, vol = ensure_manifold(pot, check_single_island=True)
    assert vol > 60000.0
    return pot


# ---------------------------------------------------------------------------
# 2. BESPOKE SEASONAL DROP-IN ACCENTS (`Plate 3`)
# ---------------------------------------------------------------------------
def build_accent_feature():
    if VARIANT_ID == "autumn_maple":
        # Large (~58 x 39 mm), organic, shapeless Sky-Blue Rainwater Puddle with dual raindrop ripples!
        def puddle_xy(s, th, z):
            r_irr = (
                1.00
                + 0.24 * math.cos(2.0 * th - 0.5)
                + 0.19 * math.sin(3.0 * th + 0.8)
                - 0.14 * math.cos(4.0 * th - 1.1)
                + 0.10 * math.sin(5.0 * th + 0.3)
            )
            x = 23.0 + 25.0 * r_irr * s * math.cos(th)
            y = -6.5 + 18.2 * r_irr * s * math.sin(th)
            ell = math.hypot(x / 55.5, y / 39.0)
            if ell > 1.0:
                x /= ell; y /= ell
            return x, y

        prof = [
            (Z_ACCENT_BOT,        0.00),
            (Z_ACCENT_BOT,        1.00),
            (Z_ACCENT_BOT + 1.85, 1.00),
            (Z_ACCENT_BOT + 2.35, 0.96),
            (Z_ACCENT_BOT + 2.35, 0.00),
        ]
        puddle = make_revolved_solid("zen_puddle", prof, n_theta=144, xy_func=puddle_xy)
        rem = puddle.modifiers.new("RemPud", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = 0.35
        apply_all_modifiers(puddle)
        for v in puddle.data.vertices:
            if v.co.z > Z_ACCENT_BOT + 1.95:
                rr1 = math.hypot(v.co.x - 24.5, v.co.y + 5.0)
                rr2 = math.hypot(v.co.x -  7.0, v.co.y + 11.5)
                v.co.z += 0.36 * math.cos(rr1 * 1.25) * math.exp(-rr1 * 0.045) + 0.24 * math.cos(rr2 * 1.50) * math.exp(-rr2 * 0.07)
        puddle.data.update()
        sm = puddle.modifiers.new("SmPud", 'SMOOTH'); sm.factor = 0.25; sm.iterations = 1
        apply_all_modifiers(puddle)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_ACCENT_BOT + 20.0))
        kb = bpy.context.active_object; kb.scale = (160.0, 140.0, 40.0); bpy.ops.object.transform_apply(scale=True)
        bool_op(puddle, kb, 'INTERSECT')
        ensure_manifold(puddle, check_single_island=True)
        return puddle

    elif VARIANT_ID == "summer_yuzu":
        # Single-piece connected Curved 5-Stone Garden Flagstone Stepping Path!
        # Sub-sand curved connecting plinth (Z=28.80..30.15) + 5 proud beveled flagstones (up to Z=32.60)
        parts = []
        stone_coords = [
            (-25.0, -28.0, 7.5, 5.2,  24.0),
            (-10.5, -31.5, 6.8, 4.8,   8.0),
            (  5.0, -31.0, 7.8, 5.4,  -8.0),
            ( 19.5, -26.5, 7.0, 5.0, -26.0),
            ( 31.5, -18.0, 8.0, 5.6, -42.0),
        ]
        # Curved connecting sub-sand plinth strip via metaballs
        mball = bpy.data.metaballs.new("PathPlinthMb")
        mball.resolution = 0.40; mball.threshold = 0.60
        mo = bpy.data.objects.new("PathPlinthObj", mball)
        bpy.context.collection.objects.link(mo)
        pts_c = catmull_rom_chain([Vector((x, y, 29.3)) for x, y, _, _, _ in stone_coords], samples_per_seg=12)
        for p in pts_c:
            el = mball.elements.new(type='BALL')
            el.co = (p.x, p.y, p.z); el.radius = 4.2; el.stiffness = 2.2
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action='DESELECT')
        mo.select_set(True); bpy.context.view_layer.objects.active = mo
        bpy.ops.object.convert(target='MESH')
        plinth = bpy.context.active_object
        plinth.scale = (1.0, 1.0, 0.42)
        plinth.location.z = 29.3 * (1.0 - 0.42)
        bpy.ops.object.transform_apply(location=True, scale=True)
        parts.append(plinth)

        for idx_s, (sx, sy, srx, sry, srot) in enumerate(stone_coords):
            bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1.0, depth=4.4, location=(0, 0, 0))
            st = bpy.context.active_object
            for v in st.data.vertices:
                ang = math.atan2(v.co.y, v.co.x)
                irr = 1.0 + 0.08 * math.cos(3.0 * ang + idx_s) + 0.05 * math.sin(2.0 * ang)
                taper = 0.90 if v.co.z > 0 else 1.02
                v.co.x *= srx * irr * taper
                v.co.y *= sry * irr * taper
            st.data.update()
            st.rotation_euler = (0.0, 0.0, math.radians(srot))
            st.location = (sx, sy, 30.4)
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            parts.append(st)

        bpy.ops.object.select_all(action='DESELECT')
        for p in parts: p.select_set(True)
        bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
        path_obj = bpy.context.active_object; path_obj.name = "stepping_stones"
        rem = path_obj.modifiers.new("RemSt", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = 0.34
        sm = path_obj.modifiers.new("SmSt", 'SMOOTH'); sm.factor = 0.35; sm.iterations = 2
        apply_all_modifiers(path_obj)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_ACCENT_BOT + 20.0))
        kb = bpy.context.active_object; kb.scale = (160.0, 140.0, 40.0); bpy.ops.object.transform_apply(scale=True)
        bool_op(path_obj, kb, 'INTERSECT')
        ensure_manifold(path_obj, check_single_island=True)
        return path_obj

    else:
        # Winter Front-Left Glacial Ice Outcrop (Frozen octagonal pool plinth + 5 Hexagonal Crystal Spires!)
        crystals = []
        bpy.ops.mesh.primitive_cylinder_add(vertices=8, radius=1.0, depth=3.2, location=(-24.5, -6.5, 30.5))
        pool = bpy.context.active_object; pool.scale = (19.5, 14.0, 1.0)
        pool.rotation_euler = (0, 0, math.radians(12.0))
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        crystals.append(pool)

        spire_specs = [
            ((-23.5, -5.5, 36.5), 5.6, 1.1, 17.5, ( 10.0, -16.0,  15.0)),
            ((-31.0, -7.8, 34.8), 4.5, 0.9, 13.5, (-12.0, -20.0,  42.0)),
            ((-17.0, -8.8, 34.2), 4.1, 0.8, 11.8, ( 14.0,  12.0, -22.0)),
            ((-26.8, -0.8, 33.8), 3.8, 0.8, 11.0, (-15.0, -10.0,   8.0)),
            ((-20.5, -2.5, 33.2), 3.2, 0.7,  9.5, (  8.0,   8.0,  55.0)),
        ]
        for loc, r1, r2, dp, rot in spire_specs:
            bpy.ops.mesh.primitive_cone_add(vertices=6, radius1=r1, radius2=r2, depth=dp, location=loc)
            co = bpy.context.active_object
            co.rotation_euler = tuple(math.radians(a) for a in rot)
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            crystals.append(co)

        bpy.ops.object.select_all(action='DESELECT')
        for c in crystals: c.select_set(True)
        bpy.context.view_layer.objects.active = crystals[0]; bpy.ops.object.join()
        ice = bpy.context.active_object; ice.name = "ice_outcrop"
        rem = ice.modifiers.new("RemIce", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = 0.34
        sm = ice.modifiers.new("SmIce", 'SMOOTH'); sm.factor = 0.18; sm.iterations = 1
        apply_all_modifiers(ice)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_ACCENT_BOT + 20.0))
        kb = bpy.context.active_object; kb.scale = (160.0, 140.0, 40.0); bpy.ops.object.transform_apply(scale=True)
        bool_op(ice, kb, 'INTERSECT')
        ensure_manifold(ice, check_single_island=True)
        return ice


# ---------------------------------------------------------------------------
# 3. BESPOKE SEASONAL TRUNKS (`Plate 4` — 100% Support-Free <=49°)
# ---------------------------------------------------------------------------
def get_trunk_chains():
    if VARIANT_ID == "autumn_maple":
        # Sokan Twin-Trunk Japanese Maple (Mother Trunk + Pond-Leaning Daughter Trunk!)
        roots = [
            ([Vector((-24.5, 3.5, 40)), Vector((-37, -7, 33)), Vector((-47, -14, 28.5))], [6.6, 4.4, 3.0]),
            ([Vector((-24.5, 4.0, 40)), Vector((-36, 15, 33)), Vector((-45,  22, 28.5))], [6.2, 4.1, 2.8]),
            ([Vector((-24.5, 2.0, 39)), Vector((-23,-11, 32.5)), Vector((-22, -19, 28.5))], [5.6, 3.8, 2.6]),
            ([Vector((-22.5, 5.0, 39)), Vector((-14, 17, 33)), Vector(( -6,  24, 28.5))], [5.8, 3.8, 2.7]),
            ([Vector((-25.5, 3.5, 38.5)), Vector((-39,  4, 32.5)), Vector((-49,  4.5, 28.5))], [5.4, 3.7, 2.6]),
        ]
        trunks_and_boughs = [
            # Mother Trunk -> Pad 7 (-20.5, 0.5, 151.5)
            ([Vector((-24.5, 3.5, 26.5)), Vector((-27.5, 1.5, 48.0)), Vector((-29.5, 4.0, 76.0)),
              Vector((-23.0, 5.0, 108.0)), Vector((-21.0, 1.5, 134.0)), Vector((-20.5, 0.5, 152.5))],
             [11.8, 9.4, 7.5, 6.0, 5.2, 5.1]),
            # Bough -> Pad 1 (-47.0, -18.5, 76.2) with centered upward wrist
            ([Vector((-26.5, 2.0, 42.0)), Vector((-39.0, -10.5, 59.5)), Vector((-47.0, -18.5, 71.5)), Vector((-47.0, -18.5, 77.2))],
             [5.9, 5.2, 5.15, 5.15]),
            # Bough -> Pad 4 (-41.5, +25.5, 108.4) with centered upward wrist
            ([Vector((-25.5, 4.5, 73.0)), Vector((-35.0,  17.0, 91.0)), Vector((-41.5,  25.5, 103.5)), Vector((-41.5,  25.5, 109.4))],
             [5.4, 5.0, 5.15, 5.15]),
            # Bough -> Pad 5 (-2.0, +43.0, 117.5) with centered upward wrist
            ([Vector((-24.0, 5.0, 69.0)), Vector((-12.5,  24.5, 92.5)), Vector(( -2.0,  43.0, 113.5)), Vector(( -2.0,  43.0, 118.5))],
             [5.4, 5.0, 5.15, 5.15]),
            # Daughter Trunk splitting right at base -> Pad 6 (20.5, 1.5, 134.0)
            ([Vector((-22.0, 3.0, 29.5)), Vector(( -3.5, -1.8, 48.5)), Vector(( 11.5, -2.0, 71.0)),
              Vector(( 18.5, 0.8, 104.0)), Vector(( 20.5, 1.5, 128.5)), Vector(( 20.5, 1.5, 135.0))],
             [9.0, 7.4, 6.0, 5.2, 5.15, 5.15]),
            # Daughter Bough -> Pad 2 (+39.5, -20.8, 89.4) rooted dead-center in Daughter Trunk!
            ([Vector(( -3.5, -1.8, 48.5)), Vector(( 18.0, -11.3, 68.8)), Vector(( 39.5, -20.8, 88.8)), Vector(( 39.5, -20.8, 90.4))],
             [6.2, 5.3, 5.15, 5.15]),
            # Daughter Bough -> Pad 3 (+40.0, +25.5, 105.0) rooted inside Daughter Trunk!
            ([Vector((  9.5, -2.0, 65.0)), Vector(( 25.0,  12.0, 84.0)), Vector(( 40.0,  25.5, 103.5)), Vector(( 40.0,  25.5, 106.0))],
             [5.6, 5.1, 5.15, 5.15]),
        ]
        cradle_forks = [
            ([Vector((-39.0, -10.5, 62.5)), Vector((-55.0, -24.5, 81.5))], [4.1, 3.4]),
            ([Vector(( 21.5, -12.8, 72.5)), Vector(( 44.0, -24.0, 94.5))], [4.1, 3.4]),
            ([Vector((-21.0,  1.8, 136.0)), Vector((-29.5, -1.5, 153.0))], [4.0, 3.4]),
            ([Vector(( 18.5,  1.0, 116.0)), Vector(( 28.0,  3.0, 136.0))], [3.9, 3.3]),
        ]
        return roots, trunks_and_boughs, cradle_forks

    elif VARIANT_ID == "summer_yuzu":
        # Hokidachi Center-Goblet Twisted Orchard Trunk
        roots = [
            ([Vector((2.0, 5.0, 41)), Vector((-11, -3, 33)), Vector((-20, -9, 28.5))], [6.8, 4.5, 3.0]),
            ([Vector((2.0, 5.0, 41)), Vector(( 15, -3, 33)), Vector(( 24, -8, 28.5))], [6.8, 4.5, 3.0]),
            ([Vector((2.0, 5.0, 41)), Vector((-12, 17, 33)), Vector((-21, 25, 28.5))], [6.4, 4.3, 2.9]),
            ([Vector((2.0, 5.0, 41)), Vector(( 16, 17, 33)), Vector(( 25, 25, 28.5))], [6.4, 4.3, 2.9]),
            ([Vector((2.0, 4.0, 39)), Vector((  2, -6.5, 32.5)), Vector((  2, -13.5, 28.5))], [5.6, 3.8, 2.7]),
        ]
        trunks_and_boughs = [
            # Central Twisted Trunk -> Pad 5 (2.0, 5.0, 144.0)
            ([Vector((2.0, 5.0, 26.5)), Vector(( 4.8, 2.5, 46.0)), Vector((-1.5, 6.0, 68.0)),
              Vector((3.5, 5.5, 98.0)), Vector(( 2.0, 5.0, 144.0))],
             [13.6, 11.4, 9.2, 6.2, 4.7]),
            # 4 Symmetrical Goblet Boughs
            ([Vector(( 1.0, 4.0, 47.0)), Vector((-18.0, -4.5, 68.0)), Vector((-35.5, -12.5, 88.8))], [6.4, 5.2, 4.6]),
            ([Vector(( 3.5, 4.0, 50.0)), Vector(( 21.0, -4.5, 71.0)), Vector(( 37.5, -12.5, 91.8))], [6.4, 5.2, 4.6]),
            ([Vector(( 0.0, 5.5, 66.0)), Vector((-15.5, 15.5, 88.0)), Vector((-30.0,  24.5, 110.2))], [5.8, 4.9, 4.55]),
            ([Vector(( 3.0, 5.5, 69.0)), Vector(( 19.0, 15.5, 91.0)), Vector(( 34.0,  24.5, 113.2))], [5.8, 4.9, 4.55]),
        ]
        cradle_forks = [
            ([Vector((-21.0, -6.0, 72.0)), Vector((-42.5, -17.5, 94.0))], [4.2, 3.5]),
            ([Vector(( 24.0, -6.0, 75.0)), Vector(( 44.5, -17.5, 97.0))], [4.2, 3.5]),
            ([Vector((-18.5, 17.5, 92.0)), Vector((-36.5,  30.0, 115.0))], [4.0, 3.4]),
            ([Vector(( 22.0, 17.5, 95.0)), Vector(( 40.5,  30.0, 118.0))], [4.0, 3.4]),
            ([Vector((  2.5,  5.2, 128.0)), Vector(( -8.5,  1.5, 146.0))], [4.1, 3.4]),
            ([Vector((  2.2,  5.2, 129.0)), Vector(( 12.5,  7.5, 146.0))], [4.1, 3.4]),
        ]
        return roots, trunks_and_boughs, cradle_forks

    else:
        # Fukinagashi Right-Anchored Windswept Alpine Pine
        roots = [
            ([Vector((22.0, 4.0, 41)), Vector((34, -6, 33)), Vector((44, -12, 28.5))], [6.8, 4.5, 3.1]),
            ([Vector((22.0, 4.0, 41)), Vector((11, -5.5, 33)), Vector(( 3, -11.5, 28.5))], [6.6, 4.4, 3.0]),
            ([Vector((22.0, 5.0, 40)), Vector((33, 15, 33)), Vector((42,  21, 28.5))], [6.2, 4.2, 2.9]),
            ([Vector((21.0, 5.0, 40)), Vector((10, 15, 33)), Vector(( 2,  21, 28.5))], [6.2, 4.2, 2.9]),
            ([Vector((22.5, 3.0, 39)), Vector((24,-10, 32)), Vector((26, -17, 28.5))], [5.6, 3.8, 2.7]),
        ]
        trunks_and_boughs = [
            # Dramatic Windswept Trunk sweeping left from (+22, 4) to (-5, 3) then hooking to (+1.5, 1.5, 147.5)!
            ([Vector((22.0, 4.0, 26.5)), Vector((16.5, 2.0, 48.0)), Vector(( 2.0, -1.0, 74.0)),
              Vector((-5.0, 3.0, 102.0)), Vector((-2.0, 2.2, 125.0)), Vector(( 1.5,  1.5, 147.5))],
             [13.4, 11.0, 8.8, 7.0, 5.6, 4.7]),
            # Bough -> Pad 1 Windswept Left Wing (-31.0, -15.5, 86.2)
            ([Vector((14.0, 1.0, 39.0)), Vector(( -8.5, -7.2, 62.6)), Vector((-31.0, -15.5, 86.2))], [6.4, 5.2, 4.6]),
            # Bough -> Pad 2 Right Cliff Wing (+39.5, -16.5, 84.0)
            ([Vector((19.5, 2.5, 45.0)), Vector(( 29.5, -7.0, 64.5)), Vector(( 39.5, -16.5, 84.0))], [5.6, 4.9, 4.55]),
            # Bough -> Pad 3 Back Alpine Wing (+3.5, +37.0, 104.2)
            ([Vector(( 6.0, 1.0, 64.0)), Vector((  4.8, 19.0, 84.1)), Vector((  3.5,  37.0, 104.2))], [5.4, 4.8, 4.55]),
            # Bough -> Pad 4 Upper Left Streamer (-32.5, +20.5, 119.2)
            ([Vector((-3.0, 2.5, 83.0)), Vector((-17.8, 11.5, 101.1)), Vector((-32.5, 20.5, 119.2))], [5.2, 4.7, 4.55]),
        ]
        cradle_forks = [
            ([Vector((-14.5, -9.5, 69.0)), Vector((-39.0, -19.5, 92.5))], [4.3, 3.5]),
            ([Vector((-19.5, 12.5, 104.0)), Vector((-40.5, 25.0, 125.5))], [4.1, 3.4]),
            ([Vector(( -0.5,  1.8, 131.0)), Vector((-10.5, -0.5, 149.0))], [4.1, 3.4]),
        ]
        return roots, trunks_and_boughs, cradle_forks


def build_trunk_core_and_pre_tenon():
    roots, trunks_and_boughs, _ = get_trunk_chains()
    mball = bpy.data.metaballs.new("CoreTrunkMb")
    mball.resolution = 0.48; mball.threshold = 0.60
    mo = bpy.data.objects.new("CoreTrunkObj", mball)
    bpy.context.collection.objects.link(mo)

    for c_pts, c_rads in (roots + trunks_and_boughs):
        for k in range(len(c_pts) - 1):
            p0, p1 = c_pts[k], c_pts[k + 1]
            if p1.z > p0.z and p0.z > 38.0:
                deg = math.degrees(math.atan2(math.hypot(p1.x - p0.x, p1.y - p0.y), p1.z - p0.z))
                assert deg <= 50.0, f"Core bough segment too steep ({deg:.1f}° > 50°)!"
        pts = catmull_rom_chain(c_pts, samples_per_seg=14)
        n = len(pts)
        for i, p in enumerate(pts):
            t = i / float(max(1, n - 1))
            sf = t * (len(c_rads) - 1)
            i0 = min(len(c_rads) - 2, int(sf))
            fr = sf - i0
            r = c_rads[i0] * (1.0 - fr) + c_rads[i0 + 1] * fr
            el = mball.elements.new(type='BALL')
            el.co = (p.x, p.y, p.z); el.radius = r; el.stiffness = 2.2

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    mo.select_set(True); bpy.context.view_layer.objects.active = mo
    bpy.ops.object.convert(target='MESH')
    trunk = bpy.context.active_object; trunk.name = "core_trunk"
    sm = trunk.modifiers.new("SmCore", 'SMOOTH'); sm.factor = 0.45; sm.iterations = 3
    apply_all_modifiers(trunk)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_TRUNK_BOT + 100.0))
    ku = bpy.context.active_object; ku.scale = (260.0, 260.0, 200.0); bpy.ops.object.transform_apply(scale=True)
    bool_op(trunk, ku, 'INTERSECT')
    ensure_manifold(trunk, check_single_island=True)
    return trunk


def build_sculpted_trunk(canopy_obj):
    roots, trunks_and_boughs, cradle_forks = get_trunk_chains()
    mball = bpy.data.metaballs.new("SculptTrunkMb")
    mball.resolution = 0.46; mball.threshold = 0.60
    mo = bpy.data.objects.new("SculptTrunkObj", mball)
    bpy.context.collection.objects.link(mo)
    segs = []

    def add_c(c_pts, c_rads, samples=14, shrink_root=1.0, knuckle=0.04):
        for k in range(len(c_pts) - 1):
            p0, p1 = c_pts[k], c_pts[k + 1]
            if p1.z > p0.z and p0.z > 38.0:
                deg = math.degrees(math.atan2(math.hypot(p1.x - p0.x, p1.y - p0.y), p1.z - p0.z))
                assert deg <= 50.0, f"Sculpt bough/fork segment too steep ({deg:.1f}° > 50°)!"
        pts = catmull_rom_chain(c_pts, samples_per_seg=samples)
        for k in range(len(pts) - 1):
            segs.append((pts[k], pts[k + 1]))
        n = len(pts)
        for i, p in enumerate(pts):
            t = i / float(max(1, n - 1))
            sf = t * (len(c_rads) - 1)
            i0 = min(len(c_rads) - 2, int(sf))
            fr = sf - i0
            r = (c_rads[i0] * (1.0 - fr) + c_rads[i0 + 1] * fr) * (shrink_root if p.z < 40.5 else 1.0)
            kw = min(1.0, max(0.0, (p.z - 41.0) / 7.0))
            kn = 1.0 + kw * knuckle * math.sin(t * math.pi * 3.0)
            el = mball.elements.new(type='BALL')
            el.co = (p.x, p.y, p.z); el.radius = r * kn; el.stiffness = 2.2

    for rp, rr in roots:
        add_c(rp, rr, samples=12, shrink_root=0.96, knuckle=0.0)
    for bp, br in trunks_and_boughs:
        add_c(bp, br, samples=15, shrink_root=0.97, knuckle=0.045)
    for fp, fr in cradle_forks:
        add_c(fp, fr, samples=10, shrink_root=1.0, knuckle=0.025)

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT')
    mo.select_set(True); bpy.context.view_layer.objects.active = mo
    bpy.ops.object.convert(target='MESH')
    trunk = bpy.context.active_object; trunk.name = "bonsai_trunk"

    sm = trunk.modifiers.new("PreSm", 'SMOOTH'); sm.factor = 0.45; sm.iterations = 3
    apply_all_modifiers(trunk)

    kd = KDTree(len(segs))
    tans = []
    for idx_k, (pa, pb) in enumerate(segs):
        mid = 0.5 * (pa + pb)
        kd.insert(mid, idx_k)
        tans.append(((pb - pa).normalized() if (pb - pa).length > 1e-6 else Vector((0, 0, 1)), mid))
    kd.balance()

    for v in trunk.data.vertices:
        z_fade = min(1.0, max(0.0, (v.co.z - 41.0) / 5.0))
        if z_fade <= 0.0:
            continue
        _, idx_n, _ = kd.find(v.co)
        bt, bp = tans[idx_n]
        rv = v.co - bp; rv -= bt * rv.dot(bt)
        ref = Vector((0, 1, 0)) if abs(bt.y) < 0.9 else Vector((1, 0, 0))
        ux = ref.cross(bt).normalized(); wx = bt.cross(ux).normalized()
        ang = math.atan2(rv.dot(wx), rv.dot(ux))
        if VARIANT_ID == "autumn_maple":
            # Smooth slender Momiji maple grain + gentle longitudinal flutes
            disp = 0.28 * math.sin(ang * 7.0 + v.co.z * 0.06) + 0.14 * noise.fractal(v.co * 0.08, 1.7, 2.0, 2)
        elif VARIANT_ID == "summer_yuzu":
            # Deeply spiraled Mediterranean orchard wood torsion flutes!
            disp = 0.52 * math.sin(ang * 5.0 + v.co.z * 0.19) + 0.22 * math.cos(ang * 3.0 - v.co.z * 0.12)
        else:
            # Rugged Japanese Black Pine (Kuromatsu) plated bark scales!
            plate = math.sin(ang * 7.0) * math.sin(v.co.z * 0.36)
            disp = 0.48 * (1.0 if plate > 0.15 else (-0.35 if plate < -0.2 else 0.0)) + 0.18 * noise.fractal(v.co * 0.11, 1.8, 2.0, 2)
        v.co += v.normal * (z_fade * disp)
    trunk.data.update()

    rem_b = trunk.modifiers.new("CleanBark", 'REMESH'); rem_b.mode = 'VOXEL'; rem_b.voxel_size = 0.36
    sm2 = trunk.modifiers.new("PolBark", 'SMOOTH'); sm2.factor = 0.22; sm2.iterations = 2
    apply_all_modifiers(trunk)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_TRUNK_BOT + 100.0))
    ku = bpy.context.active_object; ku.scale = (260.0, 260.0, 200.0); bpy.ops.object.transform_apply(scale=True)
    bool_op(trunk, ku, 'INTERSECT')

    canopy_drop_cutter = make_swept_clearance_cutter(
        canopy_obj, offset_mm=0.28, z_offsets=(0.0, 1.6, 3.2, 5.0, 6.8), voxel_size=0.42
    )
    bool_op(trunk, canopy_drop_cutter, 'DIFFERENCE')

    for p_idx, (_, _, _, _, z_bot, sock_xy, _) in enumerate(PAD_SPECS):
        z_shoulder = z_bot - CLR_STRUCT_AXIAL
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=5.2, depth=12.0,
                                            location=(sock_xy.x, sock_xy.y, z_shoulder + 6.0))
        bool_op(trunk, bpy.context.active_object, 'DIFFERENCE')
        tenon = make_hex_tenon(
            f"Tenon_{p_idx}", sock_xy, z_shoulder=z_shoulder, z_seat=z_bot,
            cyl_height=4.80, r_hex=3.85, tip_chamfer=0.80, rot_z=math.radians(p_idx * 15.0)
        )
        bool_op(trunk, tenon, 'UNION')

    base_hex = make_hex_socket_cutter(
        "TrunkBaseHexCut", TRUNK_BASE_XY,
        z_bed=Z_TRUNK_BOT, cyl_depth=5.60, r_hex=6.45, rot_z=0.0, bed_chamfer=0.55
    )
    bool_op(trunk, base_hex, 'DIFFERENCE')
    ensure_manifold(trunk, check_single_island=True)
    return trunk


# ---------------------------------------------------------------------------
# 4. FLUSH LEVEL SEASONAL SOIL LIDS (`Plate 2` — Zero Angling!)
# ---------------------------------------------------------------------------
def build_soil_lid(accent_obj, core_trunk):
    random.seed(108)
    trim_prof = [
        (Z_LID_BOT, 0.0000),
        (Z_LID_BOT, 0.8886),
        (28.80,     0.9080),
        (45.00,     0.9080),
        (45.00,     0.0000),
    ]
    def lid_xy(s, th, z):
        base_m = tray_perimeter_mod(th)
        d_ang = math.atan2(math.sin(th - math.pi / 2.0), math.cos(th - math.pi / 2.0))
        key_indent = -0.047 * math.exp(-((d_ang / 0.25) ** 2))
        mod = base_m + key_indent
        return POT_RX * s * mod * math.cos(th), POT_RY * s * mod * math.sin(th)

    if VARIANT_ID == "autumn_maple":
        # Flush, completely level Forest-Loam Soil Lid (Z ≈ 30.8–31.8 mm)
        base_prof = [(Z_LID_BOT, 0.0), (Z_LID_BOT, 0.92), (31.4, 0.92), (32.0, 0.86), (32.0, 0.0)]
        lid = make_revolved_solid("soil_lid", base_prof, n_theta=144, xy_func=lid_xy)
        rem0 = lid.modifiers.new("R0", 'REMESH'); rem0.mode = 'VOXEL'; rem0.voxel_size = 0.52
        apply_all_modifiers(lid)
        for v in lid.data.vertices:
            if v.co.z > 29.5:
                v.co.z += 0.48 * noise.fractal(Vector((v.co.x * 0.08, v.co.y * 0.08, 1.5)), 1.8, 2.0, 3)
        lid.data.update()
        sm = lid.modifiers.new("SmLid", 'SMOOTH'); sm.factor = 0.40; sm.iterations = 2
        apply_all_modifiers(lid)

    elif VARIANT_ID == "summer_yuzu":
        # Flush, completely level Raked Karesansui Zen Sand-Wave Lid (Z ≈ 30.2–31.5 mm)
        base_prof = [(Z_LID_BOT, 0.0), (Z_LID_BOT, 0.92), (30.8, 0.92), (31.3, 0.87), (31.3, 0.0)]
        lid = make_revolved_solid("soil_lid", base_prof, n_theta=144, xy_func=lid_xy)
        rem0 = lid.modifiers.new("R0", 'REMESH'); rem0.mode = 'VOXEL'; rem0.voxel_size = 0.46
        apply_all_modifiers(lid)
        for v in lid.data.vertices:
            if v.co.z > 29.8:
                r_tr = math.hypot(v.co.x - TRUNK_BASE_XY.x, v.co.y - TRUNK_BASE_XY.y)
                edge_fade = min(1.0, max(0.0, (1.0 - math.hypot(v.co.x / 60.0, v.co.y / 42.5)) / 0.12))
                v.co.z = 30.65 + 0.58 * edge_fade * math.cos(r_tr * 1.25)
        lid.data.update()
        sm = lid.modifiers.new("SmLid", 'SMOOTH'); sm.factor = 0.25; sm.iterations = 1
        apply_all_modifiers(lid)

    else:
        # Flush, completely level Pebbley-Gravel Alpine Bed (~160 distinct tactile river pebbles!)
        random.seed(77)
        base_prof = [(Z_LID_BOT, 0.0), (Z_LID_BOT, 0.92), (30.4, 0.92), (30.7, 0.87), (30.7, 0.0)]
        lid_parts = [make_revolved_solid("soil_lid", base_prof, n_theta=128, xy_func=lid_xy)]
        for k in range(160):
            ang = k * 2.39996
            rad = math.sqrt((k + 0.5) / 160.0) * 0.85
            px = 67.0 * rad * math.cos(ang) + random.uniform(-1.4, 1.4)
            py = 47.0 * rad * math.sin(ang) + random.uniform(-1.4, 1.4)
            if math.hypot((px + 24.5) / 21.0, (py + 6.5) / 15.0) < 0.96:
                continue
            if math.hypot(px - TRUNK_BASE_XY.x, py - TRUNK_BASE_XY.y) < 11.5:
                continue
            prx = random.uniform(2.5, 5.0)
            pry = prx * random.uniform(0.72, 0.95)
            prz = random.uniform(1.3, 2.2)
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0, location=(px, py, 30.3))
            pb = bpy.context.active_object
            pb.scale = (prx, pry, prz)
            pb.rotation_euler = (random.uniform(-0.15, 0.15), random.uniform(-0.15, 0.15), random.uniform(0, 3.14))
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            lid_parts.append(pb)
        bpy.ops.object.select_all(action='DESELECT')
        for lp in lid_parts: lp.select_set(True)
        bpy.context.view_layer.objects.active = lid_parts[0]; bpy.ops.object.join()
        lid = bpy.context.active_object; lid.name = "soil_lid"
        rem0 = lid.modifiers.new("R0", 'REMESH'); rem0.mode = 'VOXEL'; rem0.voxel_size = 0.48
        sm = lid.modifiers.new("SmLid", 'SMOOTH'); sm.factor = 0.28; sm.iterations = 2
        apply_all_modifiers(lid)

    trim_solid = make_revolved_solid("LidTrim", trim_prof, n_theta=144, xy_func=lid_xy)
    bool_op(lid, trim_solid, 'INTERSECT')

    acc_swept = make_swept_clearance_cutter(
        accent_obj, offset_mm=0.25, z_offsets=(-0.20, 0.00, 1.20, 2.50, 4.00, 5.80), voxel_size=0.28
    )
    bool_op(lid, acc_swept, 'DIFFERENCE')

    tr_swept = make_swept_clearance_cutter(
        core_trunk, offset_mm=0.28, z_offsets=(-0.18, 0.00, 1.20, 2.60, 4.20, 6.00, 8.00, 10.00), voxel_size=0.28
    )
    bool_op(lid, tr_swept, 'DIFFERENCE')

    r_basin = 8.4 if VARIANT_ID == "autumn_maple" else 9.0
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r_basin, depth=14.0,
                                        location=(TRUNK_BASE_XY.x, TRUNK_BASE_XY.y, (Z_TRUNK_BOT - 0.16) + 7.0))
    bool_op(lid, bpy.context.active_object, 'DIFFERENCE')

    boss_prof = [
        (Z_TRUNK_BOT - 2.50, 0.00),
        (Z_TRUNK_BOT - 2.50, 6.28),
        (Z_TRUNK_BOT + 4.40, 6.28),
        (Z_TRUNK_BOT + 5.00, 5.68),
        (Z_TRUNK_BOT + 5.00, 0.00),
    ]
    boss = make_revolved_solid("LidTrunkBoss", boss_prof, n_theta=6)
    boss.location = (TRUNK_BASE_XY.x, TRUNK_BASE_XY.y, 0.0)
    bpy.ops.object.select_all(action='DESELECT')
    boss.select_set(True); bpy.context.view_layer.objects.active = boss
    bpy.ops.object.transform_apply(location=True)
    bool_op(lid, boss, 'UNION')

    ensure_manifold(lid, check_single_island=True)
    return lid


# ---------------------------------------------------------------------------
# 5. BESPOKE PEG-UP SEASONAL DAILY TOKENS (`Plate 6` — Z=0 Support-Free!)
# ---------------------------------------------------------------------------
def build_daily_token():
    bm = bmesh.new()
    n_th = 160

    def outer_r(th):
        if VARIANT_ID == "autumn_maple":
            # Crisp 5-pointed Japanese Momiji palmate maple leaf (max r = 5.12 mm -> Ø10.24 mm!)
            a = math.atan2(math.sin(th - math.pi / 2.0), math.cos(th - math.pi / 2.0))
            lobe_angles = (-0.72 * math.pi, -0.36 * math.pi, 0.0, 0.36 * math.pi, 0.72 * math.pi)
            lobe_lens   = (3.30, 4.55, 5.12, 4.55, 3.30)
            lobe_widths = (0.42, 0.45, 0.46, 0.45, 0.42)
            best = 2.05
            for la, ll, lw in zip(lobe_angles, lobe_lens, lobe_widths):
                da = abs(a - la) / lw
                if da < 1.0:
                    val = 2.05 + (ll - 2.05) * ((1.0 - da * da) ** 0.62)
                    val += 0.18 * math.cos(da * math.pi * 3.0) * max(0.0, 1.0 - da)
                    if val > best:
                        best = val
            if abs(abs(a) - math.pi) < 0.14:
                best = max(best, 2.75)  # Cute short leaf stem tab!
            return best
        elif VARIANT_ID == "summer_yuzu":
            # Plump 8-fluted Golden Yuzu / Mikan citrus orb (r = 4.55..4.95 mm -> Ø9.90 mm!)
            return 4.72 + 0.22 * math.cos(8.0 * th)
        else:
            # Crisp 6-pointed Dendritic Frost Snowflake Crystal (max r = 5.12 mm -> Ø10.24 mm!)
            sector = math.pi / 3.0
            a = abs(((th + 0.5 * sector) % sector) - 0.5 * sector)
            ray = 2.25
            if a < 0.17:
                ray = max(ray, 5.12 * (1.0 - (a / 0.17) ** 1.45) + 2.25 * ((a / 0.17) ** 1.45))
            if 0.12 < a < 0.35:
                ray = max(ray, 3.65 * math.exp(-(((a - 0.23) / 0.065) ** 2)))
            return ray

    def front_relief(r, th):
        if VARIANT_ID == "autumn_maple":
            a = math.atan2(math.sin(th - math.pi / 2.0), math.cos(th - math.pi / 2.0))
            vein = min(abs(a - la) for la in (-0.72 * math.pi, -0.36 * math.pi, 0.0, 0.36 * math.pi, 0.72 * math.pi))
            return 0.36 * math.exp(-((vein / 0.08) ** 2)) if r > 0.8 else 0.0
        elif VARIANT_ID == "summer_yuzu":
            blossom_dimple = 0.42 * math.exp(-(((r - 0.9) / 0.45) ** 2))
            seg_groove = 0.24 * (max(0.0, math.cos(8.0 * th + math.pi)) ** 2.0) if r > 1.4 else 0.0
            return min(0.45, blossom_dimple + seg_groove)
        else:
            sector = math.pi / 3.0
            a = abs(((th + 0.5 * sector) % sector) - 0.5 * sector)
            return 0.36 * math.exp(-((a / 0.07) ** 2)) if r > 0.9 else 0.0

    rings = [[bm.verts.new((0.0, 0.0, 0.00))]]
    for u in (0.18, 0.32, 0.50, 0.70, 0.88, 1.00):
        ring = []
        for it in range(n_th):
            th = 2.0 * math.pi * it / n_th
            ro = outer_r(th)
            r = u * ro
            zf = 0.00 if (u >= 0.95 or u <= 0.19) else front_relief(r, th)
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), zf)))
        rings.append(ring)

    # Back profile strictly inside socket cutter (at z_token = Z_TOKEN_FRONT_OFFSET - z_sock)!
    if VARIANT_ID == "summer_yuzu":
        # Extra plump 3D citrus fruit dome (Z_TOKEN_FRONT_OFFSET = 2.65 -> z_b <= 1.80 stays in open air above dome!)
        back_steps = [(0.98, 0.62), (0.90, 1.18), (0.76, 1.62), (0.55, 1.82)]
        z_peg0 = 1.98
        z_peg_top = 5.45
    else:
        back_steps = [(0.98, 0.52), (0.89, 0.95), (0.76, 1.28), (0.56, 1.46)]
        z_peg0 = 1.62
        z_peg_top = 5.05

    for us, zb in back_steps:
        ring = []
        for it in range(n_th):
            th = 2.0 * math.pi * it / n_th
            r = 1.95 + us * max(0.0, outer_r(th) - 1.95)
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), zb)))
        rings.append(ring)

    for zp, rp in [
        (z_peg0,            1.95),
        (z_peg0 + 0.38,     1.62),
        (z_peg_top - 0.45,  1.62),
        (z_peg_top,         1.18),
    ]:
        rings.append([bm.verts.new((rp * math.cos(2*math.pi*it/n_th), rp * math.sin(2*math.pi*it/n_th), zp)) for it in range(n_th)])
    rings.append([bm.verts.new((0.0, 0.0, z_peg_top))])

    for idx in range(len(rings) - 1):
        r1, r2 = rings[idx], rings[idx + 1]
        if len(r1) == 1:
            for i in range(n_th): bm.faces.new((r1[0], r2[(i + 1) % n_th], r2[i]))
        elif len(r2) == 1:
            for i in range(n_th): bm.faces.new((r1[i], r1[(i + 1) % n_th], r2[0]))
        else:
            for i in range(n_th):
                ni = (i + 1) % n_th
                bm.faces.new((r1[i], r1[ni], r2[ni], r2[i]))

    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{PART_NAMES[5]}_mesh")
    bm.to_mesh(mesh); bm.free()
    tok = bpy.data.objects.new(PART_NAMES[5], mesh)
    bpy.context.collection.objects.link(tok)
    ensure_manifold(tok, check_single_island=True)
    return tok


# ---------------------------------------------------------------------------
# 6. BESPOKE SEASONAL CANOPY PADS + 100 FINGER-OPEN 360°-ROUND SOCKETS
# ---------------------------------------------------------------------------
def build_canopy_pads_and_mounts(core_trunk):
    random.seed(42)
    pad_objs, pad_bvhs, pad_bms = [], [], []

    tr_clr = make_inflated_cutter(core_trunk, offset_mm=0.45, voxel_size=0.35)
    ensure_manifold(tr_clr, check_single_island=True)
    for _, _, _, _, z_bot, sock_xy, _ in PAD_SPECS:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=13.5, depth=18.0,
                                            location=(sock_xy.x, sock_xy.y, (z_bot - 0.50) + 9.0))
        bool_op(tr_clr, bpy.context.active_object, 'DIFFERENCE')

    bm_trunk = bmesh.new(); bm_trunk.from_mesh(core_trunk.data)
    trunk_bvh = BVHTree.FromBMesh(bm_trunk)
    cutter_mesh_proto = make_removable_socket_cutter_mesh()

    for pad_idx, (p_name, center, (rx, ry, rz), rot_deg, z_bot, sock_xy, n_buds) in enumerate(PAD_SPECS):
        puffs = []
        rot_rad = math.radians(rot_deg)
        ca, sa = math.cos(rot_rad), math.sin(rot_rad)

        def add_puff(dx, dy, dz, sx, sy, sz, local_yaw=0.0):
            wx = center.x + dx * ca - dy * sa
            wy = center.y + dx * sa + dy * ca
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(wx, wy, center.z + dz))
            sp = bpy.context.active_object
            sp.scale = (sx, sy, sz)
            sp.rotation_euler = (0.0, 0.0, rot_rad + local_yaw)
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            puffs.append(sp)

        if VARIANT_ID == "autumn_maple":
            # 9-lobed Star-Scalloped Pagoda Maple Leaf Fan!
            add_puff(0.0, 0.0, 0.0, rx * 0.78, ry * 0.78, rz * 0.86)
            for i in range(10):
                th = 2.0 * math.pi * i / 10.0 + pad_idx * 0.35
                add_puff(rx * 0.68 * math.cos(th), ry * 0.68 * math.sin(th), 0.2 + 0.6 * math.cos(i * 1.9),
                         rx * 0.40, ry * 0.26, rz * 0.62, local_yaw=th)
            for i in range(7):
                th = 2.0 * math.pi * i / 7.0 + 0.3
                add_puff(rx * 0.40 * math.cos(th), ry * 0.40 * math.sin(th), rz * 0.34,
                         rx * 0.34, ry * 0.30, rz * 0.56, local_yaw=th)
            add_puff(0.0, 0.0, rz * 0.46, rx * 0.34, ry * 0.34, rz * 0.52)

        elif VARIANT_ID == "summer_yuzu":
            # Lush 16-Rosette Berry/Citrus Topiary Orchard Dome!
            add_puff(0.0, 0.0, 0.0, rx * 0.78, ry * 0.78, rz * 0.90)
            for i in range(16):
                th = 2.0 * math.pi * i / 16.0 + pad_idx * 0.25
                rad_j = 0.66 + 0.03 * math.sin(i * 2.1)
                add_puff(rx * rad_j * math.cos(th), ry * rad_j * math.sin(th), 0.6 + 1.0 * math.sin(i * 2.0 + pad_idx),
                         rx * 0.31, ry * 0.31, rz * 0.64)
            for i in range(8):
                th = 2.0 * math.pi * i / 8.0 + 0.35
                add_puff(rx * 0.40 * math.cos(th), ry * 0.40 * math.sin(th), rz * 0.40,
                         rx * 0.33, ry * 0.33, rz * 0.56)
            for i in range(3):
                th = 2.0 * math.pi * i / 3.0 + pad_idx
                add_puff(rx * 0.16 * math.cos(th), ry * 0.16 * math.sin(th), rz * 0.56,
                         rx * 0.30, ry * 0.30, rz * 0.50)

        else:
            # Asymmetric Streamlined Wind-Swept Alpine Pine Wing Cushion (tapers toward -X leeward wind!)
            add_puff(-rx * 0.06, 0.0, 0.0, rx * 0.80, ry * 0.76, rz * 0.84)
            for i in range(12):
                th = 2.0 * math.pi * i / 12.0
                cs_t = math.cos(th)
                # Asymmetric teardrop stretch: longer tapered leeward tail (-X), fuller windward brow (+X)
                x_m = 0.74 if cs_t < 0 else 0.58
                y_m = 0.56 + 0.12 * (cs_t + 1.0) * 0.5
                s_m = 0.31 + 0.06 * (cs_t + 1.0) * 0.5
                add_puff(rx * x_m * cs_t, ry * y_m * math.sin(th), 0.4 + 0.8 * cs_t,
                         rx * (s_m + 0.05), ry * s_m, rz * 0.60)
            for i in range(7):
                th = 2.0 * math.pi * i / 7.0 + 0.25
                add_puff(rx * 0.38 * math.cos(th) - rx * 0.05, ry * 0.38 * math.sin(th), rz * 0.35,
                         rx * 0.34, ry * 0.32, rz * 0.55)
            add_puff(rx * 0.05, 0.0, rz * 0.48, rx * 0.36, ry * 0.34, rz * 0.50)

        bpy.ops.object.select_all(action='DESELECT')
        for sp in puffs: sp.select_set(True)
        bpy.context.view_layer.objects.active = puffs[0]; bpy.ops.object.join()
        pad_obj = bpy.context.active_object; pad_obj.name = p_name

        rem = pad_obj.modifiers.new("CloudVoxel", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = 0.62
        sm = pad_obj.modifiers.new("CloudSmooth", 'SMOOTH'); sm.factor = 0.40; sm.iterations = 3
        apply_all_modifiers(pad_obj)
        ensure_manifold(pad_obj, check_single_island=True)

        if VARIANT_ID in ("autumn_maple", "winter_pine"):
            bpy.ops.mesh.primitive_ico_sphere_add(
                subdivisions=3, radius=1.0, location=(sock_xy.x, sock_xy.y, z_bot + 4.2)
            )
            sp_seat = bpy.context.active_object
            sp_seat.scale = (11.5, 11.5, 6.8)
            bpy.ops.object.transform_apply(location=True, scale=True)
            bool_op(pad_obj, sp_seat, 'UNION')

        s_bot_env = 1.00 if VARIANT_ID == "autumn_maple" else (0.96 if VARIANT_ID == "winter_pine" else 0.74)
        env_prof = [
            (z_bot,        0.00),
            (z_bot,        s_bot_env),
            (z_bot + 10.5, 1.18),
            (z_bot + 36.0, 1.28),
            (z_bot + 36.0, 0.00),
        ]
        def pad_env_xy(s, th, z, _c=center, _rx=rx, _ry=ry, _ca=ca, _sa=sa):
            cs_e = math.cos(th)
            xm = (1.08 if cs_e < 0 else 0.94) if VARIANT_ID == "winter_pine" else 1.0
            lx = _rx * xm * s * cs_e
            ly = _ry * s * math.sin(th)
            return _c.x + lx * _ca - ly * _sa, _c.y + lx * _sa + ly * _ca

        env_solid = make_revolved_solid(f"Env_{p_name}", env_prof, n_theta=72, xy_func=pad_env_xy)
        bool_op(pad_obj, env_solid, 'INTERSECT')
        bool_op(pad_obj, tr_clr, 'DIFFERENCE', delete_cutter=False)
        hex_cut = make_hex_socket_cutter(
            f"PadHexCut_{pad_idx}", sock_xy, z_bed=z_bot, cyl_depth=6.20,
            r_hex=4.02, rot_z=math.radians(pad_idx * 15.0), bed_chamfer=0.55
        )
        bool_op(pad_obj, hex_cut, 'DIFFERENCE')

        bm_bvh = bmesh.new(); bm_bvh.from_mesh(pad_obj.data)
        pad_objs.append(pad_obj); pad_bms.append(bm_bvh); pad_bvhs.append(BVHTree.FromBMesh(bm_bvh))

    # Mandatory Canopy Open-Sky Roof Overlap Audit (<= 7.0% on every pad!)
    for i_aud in range(len(PAD_SPECS)):
        nm_a, c_a, _, _, _, _, _ = PAD_SPECS[i_aud]
        tot_top, shaded_top = 0, 0
        for ix in range(-95, 95, 2):
            for iy in range(-68, 82, 2):
                hi, _, _, _ = pad_bvhs[i_aud].ray_cast(Vector((ix, iy, c_a.z + 22.0)), Vector((0.0, 0.0, -1.0)), 32.0)
                if hi is not None:
                    tot_top += 1
                    if any(pad_bvhs[j_aud].ray_cast(hi + Vector((0.0, 0.0, 0.5)), Vector((0.0, 0.0, 1.0)), 100.0)[0] is not None
                           for j_aud in range(len(PAD_SPECS)) if j_aud != i_aud):
                        shaded_top += 1
        pct_roof = 100.0 * shaded_top / max(1, tot_top)
        print(f"  [Open-Sky Audit] {nm_a:22s}: {pct_roof:4.1f}% XY roof overlap (<= 7.0% target)")
        assert pct_roof <= 7.0, f"{nm_a} XY roof overlap too high ({pct_roof:.1f}% > 7.0%)!"

    ray_d1 = Vector((0.9510565, 0.2123456, 0.2245139)).normalized()
    ray_d2 = Vector((-0.3141593, 0.8819213, 0.3512345)).normalized()
    ray_d3 = Vector((0.1736482, -0.4694716, 0.8656789)).normalized()

    def ray_parity(bvh, pt, d):
        hits = 0; cur = pt
        for _ in range(16):
            loc, _, _, _ = bvh.ray_cast(cur, d)
            if loc is None: break
            hits += 1; cur = loc + d * 0.015
        return (hits & 1) == 1

    def is_inside_solid_bvh(bvh, pt):
        p1 = ray_parity(bvh, pt, ray_d1); p2 = ray_parity(bvh, pt, ray_d2)
        return p1 if p1 == p2 else ray_parity(bvh, pt, ray_d3)

    def site_dist(sa, sb):
        pa, na = sa[0], sa[1]; pb, nb = sb[0], sb[1]
        dp = ((pa + na * 1.65) - (pb + nb * 1.65)).length
        db = (pa - pb).length + 0.40
        return dp if dp < db else db

    all_mounts_internal = []
    for pad_idx, (p_name, center, (rx, ry, rz), rot_deg, z_bot, sock_xy, n_buds) in enumerate(PAD_SPECS):
        pad_obj = pad_objs[pad_idx]; bvh = pad_bvhs[pad_idx]
        rot_rad_p = math.radians(rot_deg); ca_p, sa_p = math.cos(rot_rad_p), math.sin(rot_rad_p)
        valid_sites = []
        verts = pad_obj.data.vertices
        for idx_v in range(len(verts)):
            v = verts[idx_v]
            pos = v.co.copy(); norm = v.normal.copy()
            dx_c, dy_c = pos.x - center.x, pos.y - center.y
            lx_c =  dx_c * ca_p + dy_c * sa_p
            ly_c = -dx_c * sa_p + dy_c * ca_p
            rx_lim = rx * (1.10 if (VARIANT_ID == "winter_pine" and lx_c < 0) else 1.04)
            ry_lim = ry * 1.04
            if (lx_c / rx_lim) ** 2 + (ly_c / ry_lim) ** 2 > 1.0:
                continue
            if norm.z < 0.52 or pos.z < z_bot + 7.8:
                continue
            n_sock = (norm * 0.94 + Vector((0.0, 0.0, 1.0)) * 0.06).normalized()
            if n_sock.z < 0.54:
                continue
            if math.hypot(pos.x - sock_xy.x, pos.y - sock_xy.y) < 8.2 and pos.z < z_bot + 15.5:
                continue

            tloc, _, _, tdist = trunk_bvh.find_nearest(pos + n_sock * 1.5)
            if tloc is not None and tdist < 9.5:
                continue
            crown_probe = pos + n_sock * 2.8
            if any(other_bvh.find_nearest(crown_probe)[3] < 11.5 for o_i, other_bvh in enumerate(pad_bvhs) if o_i != pad_idx):
                continue

            ref = Vector((0.0, 1.0, 0.0)) if abs(n_sock.y) < 0.9 else Vector((1.0, 0.0, 0.0))
            tx = ref.cross(n_sock).normalized(); ty = n_sock.cross(tx).normalized()

            # Mandatory Human Finger Pinch-Cone Gate (>=38mm 12.5° axial cone & >=32mm +Z sky!)
            up_orig = pos + Vector((0.0, 0.0, 1.5))
            if trunk_bvh.ray_cast(up_orig, Vector((0.0, 0.0, 1.0)), 32.0)[0] is not None:
                continue
            if any(pad_bvhs[o_i].ray_cast(up_orig, Vector((0.0, 0.0, 1.0)), 32.0)[0] is not None
                   for o_i in range(len(PAD_SPECS)) if o_i != pad_idx):
                continue
            cone_orig = pos + n_sock * 2.0
            cone_dirs = [n_sock] + [(n_sock + (tx * math.cos(a) + ty * math.sin(a)) * 0.22).normalized()
                                    for a in (0.0, 1.047, 2.094, 3.1416, 4.1888, 5.236)]
            if any(trunk_bvh.ray_cast(cone_orig, cd, 38.0)[0] is not None or
                   any(pad_bvhs[o_i].ray_cast(cone_orig, cd, 38.0)[0] is not None for o_i in range(len(PAD_SPECS)) if o_i != pad_idx)
                   for cd in cone_dirs):
                continue

            # 360° closed cylindrical bore wall + solid floor!
            if not is_inside_solid_bvh(bvh, pos - n_sock * 4.35):
                continue
            ok_bore = True
            for zl in (-0.55, -1.45, -2.45):
                for ka in range(8):
                    ang = 2.0 * math.pi * ka / 8.0
                    if not is_inside_solid_bvh(bvh, pos + n_sock * zl + (tx * math.cos(ang) + ty * math.sin(ang)) * 2.05):
                        ok_bore = False; break
                if not ok_bore: break
            if not ok_bore: continue

            ok_air = True
            for ka in range(8):
                ang = 2.0 * math.pi * ka / 8.0
                rv = tx * math.cos(ang) + ty * math.sin(ang)
                if (is_inside_solid_bvh(bvh, pos + n_sock * 0.95 + rv * 2.45)
                        or is_inside_solid_bvh(bvh, pos + n_sock * 1.25 + rv * 3.80)
                        or is_inside_solid_bvh(bvh, pos + n_sock * 3.00 + rv * 4.75)
                        or is_inside_solid_bvh(bvh, pos + n_sock * 5.00 + rv * 4.75)):
                    ok_air = False; break
            if not ok_air: continue

            valid_sites.append((pos, n_sock))

        print(f"  [Pinch+360° Filter] {p_name:22s}: {len(valid_sites):5d} finger-open 360° sites (need {n_buds})")
        assert len(valid_sites) >= n_buds * 5, f"Too few valid sites on {p_name}: {len(valid_sites)}"

        prev_sites = [(pm[1], pm[2]) for pm in all_mounts_internal]
        start_i = max(range(len(valid_sites)), key=lambda i: (valid_sites[i][0] - center).length)
        chosen = [start_i]
        min_dists = [min([site_dist(s, valid_sites[start_i])] + [site_dist(s, ps) for ps in prev_sites]) for s in valid_sites]
        for _ in range(1, n_buds):
            best_i = max(range(len(valid_sites)), key=lambda idx_s: min_dists[idx_s])
            chosen.append(best_i)
            bs = valid_sites[best_i]
            for idx_s, s in enumerate(valid_sites):
                d = site_dist(s, bs)
                if d < min_dists[idx_s]: min_dists[idx_s] = d

        for _ in range(40):
            improved = False
            for k in range(n_buds):
                others = [valid_sites[chosen[j]] for j in range(n_buds) if j != k] + prev_sites
                best_cand = chosen[k]; best_d = min(site_dist(valid_sites[chosen[k]], osite) for osite in others)
                for idx_s, s in enumerate(valid_sites):
                    d = min(site_dist(s, osite) for osite in others)
                    if d > best_d + 0.01: best_d = d; best_cand = idx_s
                if best_cand != chosen[k]: chosen[k] = best_cand; improved = True
            if not improved: break

        for c_idx in chosen:
            sp, sn = valid_sites[c_idx]
            all_mounts_internal.append([pad_idx, sp.copy(), sn.copy(), valid_sites])

    for _ in range(40):
        worst_i = min(range(100), key=lambda i: min(
            site_dist((all_mounts_internal[i][1], all_mounts_internal[i][2]), (all_mounts_internal[j][1], all_mounts_internal[j][2]))
            for j in range(100) if j != i))
        cur_min = min(site_dist((all_mounts_internal[worst_i][1], all_mounts_internal[worst_i][2]),
                                (all_mounts_internal[j][1], all_mounts_internal[j][2]))
                      for j in range(100) if j != worst_i)
        if cur_min >= 12.8: break
        vs = all_mounts_internal[worst_i][3]
        others = [(all_mounts_internal[j][1], all_mounts_internal[j][2]) for j in range(100) if j != worst_i]
        best_s = None; best_d = cur_min
        for s in vs:
            d = min(site_dist(s, osite) for osite in others)
            if d > best_d + 0.01: best_d = d; best_s = s
        if best_s is not None:
            all_mounts_internal[worst_i][1] = best_s[0].copy()
            all_mounts_internal[worst_i][2] = best_s[1].copy()
        else:
            break

    all_mounts = [(m[0], m[1], m[2]) for m in all_mounts_internal]

    min_bottom_lip_mm = 999.0
    verified_bores = 0
    for pad_idx, (p_name, center, (rx, ry, rz), rot_deg, z_bot, sock_xy, n_buds) in enumerate(PAD_SPECS):
        pad_obj = pad_objs[pad_idx]
        pad_mounts = [(loc, norm) for p_i, loc, norm in all_mounts if p_i == pad_idx]
        batches = []
        for m_k, (loc, norm) in enumerate(pad_mounts):
            pb = next((bl for bl in batches if all(
                (loc - pl).length >= 14.0 and ((loc + norm * 6.2) - (pl + pn * 6.2)).length >= 12.5
                for _, pl, pn in bl)), None)
            if pb is None: pb = []; batches.append(pb)
            pb.append((m_k, loc, norm))

        for b_list in batches:
            cut_objs = []
            for m_k, loc, norm in b_list:
                co = bpy.data.objects.new(f"Cut_{pad_idx}_{m_k}", cutter_mesh_proto.copy())
                co.matrix_world = orient_matrix(loc, norm, spin=0.0)
                bpy.context.collection.objects.link(co); cut_objs.append(co)
            bpy.ops.object.select_all(action='DESELECT')
            for co in cut_objs: co.select_set(True)
            bpy.context.view_layer.objects.active = cut_objs[0]
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            if len(cut_objs) > 1: bpy.ops.object.join()
            bool_op(pad_obj, bpy.context.active_object, 'DIFFERENCE')

        _, pad_vol = ensure_manifold(pad_obj, check_single_island=True)
        assert pad_vol > 14000.0

        bm_post = bmesh.new(); bm_post.from_mesh(pad_obj.data); post_bvh = BVHTree.FromBMesh(bm_post)
        for loc, norm in pad_mounts:
            ref = Vector((0.0, 1.0, 0.0)) if abs(norm.y) < 0.9 else Vector((1.0, 0.0, 0.0))
            tx = ref.cross(norm).normalized(); ty = norm.cross(tx).normalized()
            z_proj = Vector((0.0, 0.0, 1.0)) - norm * norm.z
            bot_dir = -(z_proj.normalized() if z_proj.length > 1e-4 else ty)
            solid_bot_h = sum(0.15 for step_k in range(15)
                              if is_inside_solid_bvh(post_bvh, loc + norm * (-0.55 - step_k * 0.15) + bot_dir * 1.98))
            if solid_bot_h < min_bottom_lip_mm: min_bottom_lip_mm = solid_bot_h
            assert solid_bot_h >= 1.80, f"Missing lower bore wall on {p_name}: {solid_bot_h:.2f} mm!"
            assert post_bvh.ray_cast(loc + norm * 2.5, norm, 4.0)[0] is None, f"Overhang blockade on {p_name}!"
            verified_bores += 1
        bm_post.free()

    for bm_bvh in pad_bms: bm_bvh.free()
    bm_trunk.free()
    m_tr = tr_clr.data
    bpy.data.objects.remove(tr_clr, do_unlink=True); bpy.data.meshes.remove(m_tr, do_unlink=True)
    bpy.data.meshes.remove(cutter_mesh_proto, do_unlink=True)

    min_d = min((all_mounts[i][1] - all_mounts[j][1]).length for i in range(100) for j in range(i + 1, 100))
    min_petal_d = min(((all_mounts[i][1] + all_mounts[i][2] * 1.65) - (all_mounts[j][1] + all_mounts[j][2] * 1.65)).length
                      for i in range(100) for j in range(i + 1, 100))
    print(f"[Solver] {VARIANT_ID}: {verified_bores}/100 360°-captive sockets! min_lip={min_bottom_lip_mm:.2f}mm | min_base={min_d:.2f}mm | min_petal={min_petal_d:.2f}mm")
    assert verified_bores == 100 and min_d >= 10.0 and min_petal_d >= 10.5
    return pad_objs, all_mounts, min_petal_d


# ---------------------------------------------------------------------------
# 7. EXPORT, COLLISION/KINEMATIC AUDIT & STUDIO RENDERING
# ---------------------------------------------------------------------------
def export_single_stl(obj, path):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


def bbox_dims(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return tuple(round(max(p[k] for p in pts) - min(p[k] for p in pts), 2) for k in range(3))


def make_mat(name, rgba, roughness=0.40, subsurface=0.0):
    mat = bpy.data.materials.new(name=name)
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = roughness
        if "Subsurface Weight" in bsdf.inputs and subsurface > 0:
            bsdf.inputs["Subsurface Weight"].default_value = subsurface
    return mat


def assign_mat_smooth(obj, mat, angle_deg=42.0):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons: p.use_smooth = True
    mod = obj.modifiers.new(name="EdgeSplit", type='EDGE_SPLIT')
    mod.use_edge_angle = True; mod.split_angle = math.radians(angle_deg)


def main():
    clean_scene()
    print(f"=== [{VARIANT_ID}] [1/5] Building All 6 Bespoke Seasonal Parts ===")
    pot_base = build_pot_base()
    accent_obj = build_accent_feature()
    core_trunk = build_trunk_core_and_pre_tenon()
    soil_lid = build_soil_lid(accent_obj, core_trunk)
    daily_token = build_daily_token()
    pad_objs, all_mounts, min_tok_dist = build_canopy_pads_and_mounts(core_trunk)

    dup_pads = []
    for p in pad_objs:
        dp = p.copy(); dp.data = p.data.copy()
        bpy.context.collection.objects.link(dp); dup_pads.append(dp)
    bpy.ops.object.select_all(action='DESELECT')
    for dp in dup_pads: dp.select_set(True)
    bpy.context.view_layer.objects.active = dup_pads[0]; bpy.ops.object.join()
    canopy_pads = bpy.context.active_object; canopy_pads.name = "canopy_pads"
    ensure_manifold(canopy_pads, check_single_island=False)

    m_core = core_trunk.data
    bpy.data.objects.remove(core_trunk, do_unlink=True); bpy.data.meshes.remove(m_core, do_unlink=True)
    bonsai_trunk = build_sculpted_trunk(canopy_pads)

    for dz_step in (0.0, 1.5, 3.0, 4.5, 6.0):
        cp_t = canopy_pads.copy(); cp_t.data = canopy_pads.data.copy(); cp_t.location.z += dz_step
        bpy.context.collection.objects.link(cp_t)
        ov_k = check_exact_overlap(bonsai_trunk, cp_t)
        m_kt = cp_t.data; bpy.data.objects.remove(cp_t, do_unlink=True); bpy.data.meshes.remove(m_kt, do_unlink=True)
        assert ov_k <= 1e-4, f"Kinematic drop-in collision at dz=+{dz_step}: {ov_k:.6f} mm³"
    print("  [Kinematic Drop-In Audit] Verified 0.000000 mm³ collision across dz = 0.0..6.0 mm!")

    seated_tokens = []
    for m_idx, (p_idx, pos, norm) in enumerate(all_mounts):
        bo = bpy.data.objects.new(f"SeatedToken_{m_idx:03d}", daily_token.data.copy())
        bo.matrix_world = orient_matrix(pos + norm * Z_TOKEN_FRONT_OFFSET, norm, spin=m_idx * 1.15) @ Matrix.Rotation(math.pi, 4, 'X')
        bpy.context.collection.objects.link(bo); seated_tokens.append(bo)

    print(f"=== [{VARIANT_ID}] [2/5] Running Exact 3D Boolean Collision & Anti-Rotation Audits ===")
    for i in range(100):
        pi = all_mounts[i][1]
        for j in range(i + 1, 100):
            if (pi - all_mounts[j][1]).length < 13.5:
                ov = check_exact_overlap(seated_tokens[i], seated_tokens[j])
                assert ov <= 1e-4, f"Token collision #{i}<->#{j}: {ov:.4f} mm³"

    dup_b = []
    for bo in seated_tokens:
        db = bo.copy(); db.data = bo.data.copy(); bpy.context.collection.objects.link(db); dup_b.append(db)
    bpy.ops.object.select_all(action='DESELECT')
    for db in dup_b: db.select_set(True)
    bpy.context.view_layer.objects.active = dup_b[0]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.object.join()
    all_100_joined = bpy.context.active_object; all_100_joined.name = "all_100_tokens"

    for i in range(len(pad_objs)):
        for j in range(i + 1, len(pad_objs)):
            ov_p = check_exact_overlap(pad_objs[i], pad_objs[j])
            assert ov_p <= 1e-4, f"Pad {i} <-> Pad {j} collision: {ov_p:.4f} mm³"

    assembly_pairs = [
        ("pot_base",     pot_base,     "soil_lid",        soil_lid),
        ("pot_base",     pot_base,     PART_NAMES[2],     accent_obj),
        ("pot_base",     pot_base,     "bonsai_trunk",    bonsai_trunk),
        ("soil_lid",     soil_lid,     PART_NAMES[2],     accent_obj),
        ("soil_lid",     soil_lid,     "bonsai_trunk",    bonsai_trunk),
        (PART_NAMES[2],  accent_obj,   "bonsai_trunk",    bonsai_trunk),
        ("bonsai_trunk", bonsai_trunk, "canopy_pads",     canopy_pads),
        ("canopy_pads",  canopy_pads,  "all_100_tokens",  all_100_joined),
        ("bonsai_trunk", bonsai_trunk, "all_100_tokens",  all_100_joined),
    ]
    for na, oa, nb, ob in assembly_pairs:
        ov = check_exact_overlap(oa, ob)
        print(f"  [Exact Bool] {na:15s} <-> {nb:15s}: {ov:.6f} mm³")
        assert ov <= 1e-3, f"COLLISION {na} <-> {nb}: {ov:.4f} mm³"

    for p_idx, (p_name, _, _, _, _, sock_xy, _) in enumerate(PAD_SPECS):
        rp = pad_objs[p_idx].copy(); rp.data = pad_objs[p_idx].data.copy()
        rp.matrix_world = Matrix.Translation(Vector((sock_xy.x, sock_xy.y, 0))) @ Matrix.Rotation(math.radians(30.0), 4, 'Z') @ Matrix.Translation(Vector((-sock_xy.x, -sock_xy.y, 0)))
        bpy.context.collection.objects.link(rp)
        ov_tw = check_exact_overlap(bonsai_trunk, rp)
        m_rp = rp.data; bpy.data.objects.remove(rp, do_unlink=True); bpy.data.meshes.remove(m_rp, do_unlink=True)
        print(f"  [30° Hex Lock] {p_name:22s}: {ov_tw:.2f} mm³")
        assert ov_tw > 3.5

    rt = bonsai_trunk.copy(); rt.data = bonsai_trunk.data.copy()
    rt.matrix_world = Matrix.Translation(Vector((TRUNK_BASE_XY.x, TRUNK_BASE_XY.y, 0))) @ Matrix.Rotation(math.radians(30.0), 4, 'Z') @ Matrix.Translation(Vector((-TRUNK_BASE_XY.x, -TRUNK_BASE_XY.y, 0)))
    bpy.context.collection.objects.link(rt)
    ov_bt = check_exact_overlap(soil_lid, rt)
    m_rt = rt.data; bpy.data.objects.remove(rt, do_unlink=True); bpy.data.meshes.remove(m_rt, do_unlink=True)
    print(f"  [30° Hex Lock] TrunkBase <-> SoilLid  : {ov_bt:.2f} mm³")
    assert ov_bt > 10.0

    if AUDIT_ONLY:
        print(f"=== [{VARIANT_ID}] AUDIT_ONLY PASSED 100%! ===")
        return

    print(f"=== [{VARIANT_ID}] [3/5] Exporting STLs & Numbered Z=0 Plates ===")
    core_parts = [
        (PART_NAMES[0], pot_base),
        (PART_NAMES[1], soil_lid),
        (PART_NAMES[2], accent_obj),
        (PART_NAMES[3], bonsai_trunk),
        (PART_NAMES[4], canopy_pads),
        (PART_NAMES[5], daily_token),
    ]
    metrics = {"variant": VARIANT_ID, "min_token_dist_mm": round(min_tok_dist, 2), "parts": {}}
    for pname, pobj in core_parts:
        tris, vol = ensure_manifold(pobj, check_single_island=False)
        export_single_stl(pobj, os.path.join(VARIANT_DIR, f"{pname}.stl"))
        metrics["parts"][pname] = {"bbox_mm": bbox_dims(pobj), "triangles": tris, "volume_mm3": round(vol, 1)}
        print(f"  Exported {pname}.stl: {bbox_dims(pobj)} mm | {tris} tris | {vol:.1f} mm³")

    bpy.ops.object.select_all(action='DESELECT')
    for pobj in (pot_base, soil_lid, accent_obj, bonsai_trunk, canopy_pads, all_100_joined):
        pobj.select_set(True)
    bpy.context.view_layer.objects.active = pot_base
    bpy.ops.wm.stl_export(filepath=os.path.join(VARIANT_DIR, "model.stl"), export_selected_objects=True)
    metrics["model_bbox_mm"] = bbox_dims(pot_base)

    for pl_fn, src_obj, shift_xyz in [
        (PLATE_NAMES[0], pot_base,     (0.0, 0.0, 0.0)),
        (PLATE_NAMES[1], soil_lid,     (0.0, 0.0, -Z_LID_BOT)),
        (PLATE_NAMES[2], accent_obj,   ACCENT_SHIFT),
        (PLATE_NAMES[3], bonsai_trunk, TRUNK_SHIFT),
    ]:
        po = src_obj.copy(); po.data = src_obj.data.copy(); po.location = shift_xyz
        bpy.context.collection.objects.link(po)
        bpy.ops.object.select_all(action='DESELECT')
        po.select_set(True); bpy.context.view_layer.objects.active = po
        bpy.ops.object.transform_apply(location=True)
        z_min = min(v.co.z for v in po.data.vertices)
        assert abs(z_min) < 1e-4, f"{pl_fn} z_min={z_min}"
        export_single_stl(po, os.path.join(PLATES_DIR, pl_fn))
        mp = po.data; bpy.data.objects.remove(po, do_unlink=True); bpy.data.meshes.remove(mp, do_unlink=True)

    plate_pads = []
    for idx_p, p_orig in enumerate(pad_objs):
        _, center, _, rot_deg, z_bot, _, _ = PAD_SPECS[idx_p]
        gx, gy = GRID_XY[idx_p]
        pc = p_orig.copy(); pc.data = p_orig.data.copy()
        pc.matrix_world = Matrix.Translation(Vector((gx, gy, -z_bot))) @ Matrix.Rotation(math.radians(-rot_deg), 4, 'Z') @ Matrix.Translation(Vector((-center.x, -center.y, 0.0)))
        bpy.context.collection.objects.link(pc)
        bpy.ops.object.select_all(action='DESELECT')
        pc.select_set(True); bpy.context.view_layer.objects.active = pc
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        assert abs(min(v.co.z for v in pc.data.vertices)) < 1e-4
        plate_pads.append(pc)
    bpy.ops.object.select_all(action='DESELECT')
    for pc in plate_pads: pc.select_set(True)
    bpy.context.view_layer.objects.active = plate_pads[0]
    bpy.ops.wm.stl_export(filepath=os.path.join(PLATES_DIR, PLATE_NAMES[4]), export_selected_objects=True)
    for pc in plate_pads:
        m = pc.data; bpy.data.objects.remove(pc, do_unlink=True); bpy.data.meshes.remove(m, do_unlink=True)

    plate_b = []
    spacing = 13.5; start_xy = -4.5 * spacing
    for r in range(10):
        for c in range(10):
            bc = bpy.data.objects.new(f"PlateTok_{r}_{c}", daily_token.data)
            bc.location = (start_xy + c * spacing, start_xy + r * spacing, 0.0)
            bpy.context.collection.objects.link(bc); plate_b.append(bc)
    bpy.ops.object.select_all(action='DESELECT')
    for bc in plate_b: bc.select_set(True)
    bpy.context.view_layer.objects.active = plate_b[0]
    bpy.ops.wm.stl_export(filepath=os.path.join(PLATES_DIR, PLATE_NAMES[5]), export_selected_objects=True)
    for bc in plate_b: bpy.data.objects.remove(bc, do_unlink=True)

    with open(os.path.join(VARIANT_DIR, "audit_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    print(f"=== [{VARIANT_ID}] [4/5] Rendering Studio Previews ===")
    daily_token.hide_render = True
    all_100_joined.hide_render = True
    canopy_pads.hide_render = True

    if VARIANT_ID == "autumn_maple":
        m_pot   = make_mat("Pot",    (0.17, 0.16, 0.18, 1.0), 0.36)
        m_lid   = make_mat("Lid",    (0.34, 0.41, 0.13, 1.0), 0.62, 0.08)
        m_acc   = make_mat("Acc",    (0.14, 0.55, 0.80, 1.0), 0.14, 0.25)
        m_trk   = make_mat("Trunk",  (0.28, 0.12, 0.08, 1.0), 0.44)
        m_can   = make_mat("Canopy", (0.88, 0.49, 0.11, 1.0), 0.44, 0.18)
        m_tok1  = make_mat("Tok1",   (0.82, 0.09, 0.10, 1.0), 0.34, 0.22)
        m_tok2  = make_mat("Tok2",   (0.92, 0.22, 0.08, 1.0), 0.34, 0.22)
    elif VARIANT_ID == "summer_yuzu":
        m_pot   = make_mat("Pot",    (0.74, 0.36, 0.21, 1.0), 0.44)
        m_lid   = make_mat("Lid",    (0.91, 0.86, 0.75, 1.0), 0.56)
        m_acc   = make_mat("Acc",    (0.32, 0.34, 0.37, 1.0), 0.46)
        m_trk   = make_mat("Trunk",  (0.35, 0.23, 0.13, 1.0), 0.48)
        m_can   = make_mat("Canopy", (0.09, 0.36, 0.16, 1.0), 0.42, 0.14)
        m_tok1  = make_mat("Tok1",   (0.99, 0.72, 0.06, 1.0), 0.26, 0.24)
        m_tok2  = make_mat("Tok2",   (0.98, 0.56, 0.05, 1.0), 0.26, 0.24)
    else:
        m_pot   = make_mat("Pot",    (0.14, 0.22, 0.37, 1.0), 0.28)
        m_lid   = make_mat("Lid",    (0.56, 0.58, 0.60, 1.0), 0.54)
        m_acc   = make_mat("Acc",    (0.36, 0.78, 0.96, 1.0), 0.12, 0.38)
        m_trk   = make_mat("Trunk",  (0.16, 0.13, 0.12, 1.0), 0.54)
        m_can   = make_mat("Canopy", (0.14, 0.37, 0.35, 1.0), 0.46, 0.15)
        m_tok1  = make_mat("Tok1",   (0.95, 0.98, 1.00, 1.0), 0.20, 0.25)
        m_tok2  = make_mat("Tok2",   (0.76, 0.92, 1.00, 1.0), 0.20, 0.25)

    assign_mat_smooth(pot_base, m_pot, 36.0)
    assign_mat_smooth(soil_lid, m_lid, 46.0)
    assign_mat_smooth(accent_obj, m_acc, 28.0)
    assign_mat_smooth(bonsai_trunk, m_trk, 48.0)
    for po in pad_objs: assign_mat_smooth(po, m_can, 40.0)
    for idx_b, bo in enumerate(seated_tokens):
        assign_mat_smooth(bo, m_tok2 if (idx_b % 4 == 0) else m_tok1, 40.0)

    scene = bpy.context.scene
    eevee = [k for k in ('BLENDER_EEVEE_NEXT', 'BLENDER_EEVEE') if k in bpy.types.RenderSettings.bl_rna.properties['engine'].enum_items.keys()]
    scene.render.engine = eevee[0] if eevee else 'CYCLES'
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'

    world = bpy.data.worlds.new("ZenStudio"); scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value = (0.13, 0.16, 0.20, 1.0); bg.inputs[1].default_value = 0.95

    bpy.ops.mesh.primitive_plane_add(size=1400.0, location=(0, 0, 0))
    assign_mat_smooth(bpy.context.active_object, make_mat("Desk", (0.28, 0.19, 0.13, 1.0), 0.45), 60.0)

    for nm, en, col, rot in [
        ("Key",  3.5, (1.00, 0.96, 0.90), (48.0,  14.0,  26.0)),
        ("Fill", 1.6, (0.86, 0.93, 1.00), (62.0, -18.0, -42.0)),
        ("Rim",  2.2, (1.00, 0.90, 0.80), (36.0,   0.0, 158.0)),
    ]:
        ld = bpy.data.lights.new(name=nm, type='SUN'); ld.energy = en; ld.color = col; ld.angle = math.radians(9.0)
        lo = bpy.data.objects.new(name=nm, object_data=ld); lo.rotation_euler = tuple(math.radians(a) for a in rot)
        bpy.context.collection.objects.link(lo)

    target = bpy.data.objects.new("CamTarget", None); bpy.context.collection.objects.link(target)
    cam_d = bpy.data.cameras.new("StudioCam"); cam_d.lens = 58.0
    cam_o = bpy.data.objects.new("StudioCam", object_data=cam_d); bpy.context.collection.objects.link(cam_o)
    scene.camera = cam_o
    tr = cam_o.constraints.new(type='TRACK_TO'); tr.target = target; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'

    scene.render.resolution_x = 1400; scene.render.resolution_y = 1150
    target.location = (-2.0, 2.0, 86.0)
    cam_o.location = (30.0, -415.0, 134.0)

    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_hero_bloom.png")
    bpy.ops.render.render(write_still=True)

    for bo in seated_tokens: bo.hide_render = True
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_day0_bare.png")
    bpy.ops.render.render(write_still=True)

    for bo in seated_tokens: bo.hide_render = False
    vd_mesh = daily_token.data.copy(); vd_mesh.materials.clear(); vd_mesh.materials.append(m_tok1)
    for k in range(25):
        ang = k * 2.39996; rad = 7.5 * math.sqrt(k + 0.5)
        vd = bpy.data.objects.new(f"VaultDemo_{k}", vd_mesh)
        vd.location = (rad * 1.15 * math.cos(ang), rad * 0.78 * math.sin(ang), 4.0 + (k % 3) * 3.5)
        vd.rotation_euler = (0.2 * math.sin(k), 0.2 * math.cos(k), k * 0.8)
        bpy.context.collection.objects.link(vd)

    soil_lid.location.z += 34.0
    accent_obj.location.z += 52.0
    bonsai_trunk.location.z += 68.0
    for idx_p, po in enumerate(pad_objs): po.location.z += 98.0 + idx_p * 3.0
    for m_idx, (p_idx, pos, norm) in enumerate(all_mounts):
        seated_tokens[m_idx].location += Vector((0.0, 0.0, 98.0 + p_idx * 3.0)) + norm * 14.0

    target.location = (-2.0, 2.0, 138.0)
    cam_o.location = (54.0, -570.0, 238.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_exploded_assembly.png")
    bpy.ops.render.render(write_still=True)
    print(f"=== [{VARIANT_ID}] Blender Stage Complete ===")


main()
'''

FREECAD_SEASONAL_WORKER = r'''
import json
import os
import sys

FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path:
    sys.path.append(FREECAD_LIB)

import FreeCAD as App
import Mesh

variant_id = sys.argv[-3]
variant_dir = sys.argv[-2]
part_names = sys.argv[-1].split(",")

for pname in part_names:
    doc = App.newDocument(pname)
    m = Mesh.Mesh(os.path.join(variant_dir, f"{pname}.stl"))
    assert m.isSolid(), f"FreeCAD Mesh.isSolid() failed on {variant_id}/{pname}!"
    assert not m.hasNonManifolds(), f"FreeCAD hasNonManifolds() failed on {variant_id}/{pname}!"
    feat = doc.addObject("Mesh::Feature", pname)
    feat.Mesh = m
    doc.recompute()
    doc.saveAs(os.path.join(variant_dir, f"{pname}.FCStd"))
    App.closeDocument(doc.Name)
    print(f"  [FreeCAD Solid OK] {variant_id}/{pname}.FCStd ({m.CountFacets} facets, Vol={m.Volume:.1f} mm³)")

plates_dir = os.path.join(variant_dir, "plates")
for pl_fn in sorted(os.listdir(plates_dir)):
    if pl_fn.endswith(".stl"):
        mp = Mesh.Mesh(os.path.join(plates_dir, pl_fn))
        assert mp.isSolid(), f"FreeCAD Mesh.isSolid() failed on {pl_fn}!"
        assert not mp.hasNonManifolds(), f"FreeCAD hasNonManifolds() failed on {pl_fn}!"
        assert abs(mp.BoundBox.ZMin) < 1e-3, f"Plate {pl_fn} ZMin={mp.BoundBox.ZMin} != 0!"
        print(f"  [FreeCAD Plate OK] {variant_id}/{pl_fn} ({mp.CountFacets} facets, Z_min={mp.BoundBox.ZMin:.4f} mm)")

master = App.newDocument(f"{variant_id}_Master")
for pname in part_names[:5]:
    feat = master.addObject("Mesh::Feature", pname)
    feat.Mesh = Mesh.Mesh(os.path.join(variant_dir, f"{pname}.stl"))
full_m = Mesh.Mesh(os.path.join(variant_dir, "model.stl"))
full_feat = master.addObject("Mesh::Feature", "full_100_token_assembly")
full_feat.Mesh = full_m
master.recompute()
master.saveAs(os.path.join(variant_dir, "model.FCStd"))
App.closeDocument(master.Name)

bb = full_m.BoundBox
print(f"  [Master Model] {variant_id}/model.FCStd: {bb.XLength:.2f} x {bb.YLength:.2f} x {bb.ZLength:.2f} mm | {full_m.CountFacets} tris | {full_m.Volume:.1f} mm³")

for fn in os.listdir(variant_dir):
    if fn.endswith(".FCBak"):
        os.remove(os.path.join(variant_dir, fn))
'''

VARIANT_PART_CSV = {
    "autumn_maple": "pot_base,soil_lid,zen_puddle,bonsai_trunk,canopy_pads,maple_leaf",
    "summer_yuzu":  "pot_base,soil_lid,stepping_stones,bonsai_trunk,canopy_pads,yuzu_fruit",
    "winter_pine":  "pot_base,soil_lid,ice_outcrop,bonsai_trunk,canopy_pads,snow_crystal",
}


def run_variant_pipeline(variant_id, variant_dir, audit_only=False):
    mode = "audit_only" if audit_only else "full"
    print(f">>> [{variant_id}] Stage 1: Running Headless Blender 5.0 ({mode})...")
    subprocess.run(
        ["blender", "--background", "--python-exit-code", "1", "--python-expr",
         BLENDER_SEASONAL_WORKER, "--", variant_id, variant_dir, mode],
        check=True,
    )
    if audit_only:
        return

    print(f">>> [{variant_id}] Stage 2: Building & Verifying Native FreeCAD (.FCStd) Files...")
    subprocess.run(
        ["python3", "-c", FREECAD_SEASONAL_WORKER, variant_id, variant_dir, VARIANT_PART_CSV[variant_id]],
        check=True,
    )

    print(f">>> [{variant_id}] Stage 3: Rendering 4-View Orthographic & Isometric `previews/diagnostic_views.png`...")
    render_tool = os.path.join(TOOLS_DIR, "render_views.py")
    subprocess.run(
        ["python3", render_tool, os.path.join(variant_dir, "model.stl"),
         os.path.join(variant_dir, "previews", "diagnostic_views.png")],
        check=True,
    )
    audit_json = os.path.join(variant_dir, "audit_metrics.json")
    if os.path.exists(audit_json):
        with open(audit_json) as f:
            print(f">>> [{variant_id}] Metrics:", f.read())
        os.remove(audit_json)
    print(f">>> [{variant_id}] ALL DELIVERABLES BUILT & VERIFIED SUCCESSFULLY!")
