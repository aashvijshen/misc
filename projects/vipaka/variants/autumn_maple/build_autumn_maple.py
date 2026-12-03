#!/usr/bin/env python3
"""Master Parametric Builder, Manifold/Collision/Reachability Verifier & Cycles Studio Renderer
for Variant 1: Autumn Woodland Vipaka v3.5 — Option A (*Algonquin 3-Tree Maple Grove*).

Theme & Micro-Story: North American Woodland (*Algonquin 3-Tree Maple Grove & Creek Crossing*)
  - Zero Sakura clichés: NO single central stick-trunk, NO round puffy cloud-muffins,
    NO Kyoto green pillow-moss pad, and NO grey Suiseki rock island!
  - Plate 1: Algonquin Logger Crib Pot (L1) — Stacked hand-hewn round logs + vertical riveted iron straps,
             pre-set Bambu Studio Fuzzy Skin (`external` 0.25mm), 4-Quad Bento Vault (~155 cm³), Z=0 Maker's Mark
  - Plate 2: Smooth-Wall Woodland Creek & Log-Step Floor Lid — Earthy forest topography, diagonal creek channel,
             5 carved sawn-log stepping rounds, 3 uniquely sized Poka-Yoke trunk hex bosses, 0.20 mm smooth pockets
  - Plate 3: Non-Rock Timber Sanctuary (2 crisp zero-support pieces):
             (3A) Vaulted Arched Timber Footbridge spanning right over the blue creek (`<=43°` vaulted arch, 0 supports)
             (3B) Hollowed Sawn Cedar Stump Staging Bowl + Netsuke Woodland Squirrel cradling 3D acorn
  - Plate 4: 3-Tree *Yose-ue* Algonquin Maple Grove (3 separate Poka-Yoke zero-support trunks side-by-side)
  - Plate 5: 7 Sleek Horizontally Layered Pagoda Maple-Bough Decks (Tree Auto, Plate Only, Z=0.25, 1..7 hub pips, 100/100 EASY!)
  - Plate 6: 100x Universal 3-Rib Autumn Tokens in 4 neat 5x5 quadrants (25x Sugar Maple, Red Maple, Ginkgo Fan, Paper Birch)
  - Plate 7: Drop-In Sky-Blue Woodland Creek Ribbon (10-min flat 0-support print slotting cleanly under the Footbridge!)
"""

import json
import math
import os
import shutil
import subprocess
import sys
import tempfile

VARIANT_DIR = os.path.dirname(os.path.abspath(__file__))
PLATES_DIR = os.path.join(VARIANT_DIR, "plates")
PREVIEWS_DIR = os.path.join(VARIANT_DIR, "previews")
TOOLS_DIR = os.path.abspath(os.path.join(VARIANT_DIR, "..", "..", "..", "..", "tools"))

os.makedirs(PLATES_DIR, exist_ok=True)
os.makedirs(PREVIEWS_DIR, exist_ok=True)

BLENDER_WORKER_CODE = r'''
import bpy
import bmesh
import json
import math
import os
import random
import subprocess
import sys
from mathutils import Vector, Matrix, noise
from mathutils.bvhtree import BVHTree
from mathutils.kdtree import KDTree
from mathutils.geometry import tessellate_polygon

VARIANT_DIR = sys.argv[-2]
TOOLS_DIR = sys.argv[-1]
PLATES_DIR = os.path.join(VARIANT_DIR, "plates")
PREVIEWS_DIR = os.path.join(VARIANT_DIR, "previews")

# ---------------------------------------------------------------------------
# TOP-LEVEL PARAMETRIC CLEARANCES & OPTION A GROVE CONSTANTS
# ---------------------------------------------------------------------------
NOZZLE_DIA       = 0.40
LINE_WIDTH       = 0.42
CLR_STRUCT_RAD   = 0.15
CLR_STRUCT_AXIAL = 0.14
CLR_FLOWER_RAD   = 0.050  # Tightened flagship radial clearance for universal 3-rib Ø3.34mm pegs!
R_RIB_MAX        = 1.670  # Ø3.340 mm outer crest across 3 longitudinal friction ribs

Z_POT_SHELF      = 20.40  # L1 Stacked Round-Log Logger Crib Pot (height ~24.4 mm, floor 3.2 mm)
Z_LID_BOT        = Z_POT_SHELF + 0.25   # 20.65 mm
Z_CREEK_BOT      = 24.40  # Sky-blue creek ribbon seated in sunken diagonal channel (`24.40..26.25 mm`)
Z_BRIDGE_BOT     = 25.80  # Vaulted Timber Footbridge abutments straddling the creek (`arch apex 31.8 mm` -> +5.5mm daylight!)
Z_STUMP_BOT      = 26.20  # Hollowed Sawn Cedar Stump Bowl + Netsuke Squirrel on south-right bank
Z_TRUNK_BOT      = 26.80  # 3 Yose-ue Maple Grove trunks grounded cleanly into smooth-wall pockets
Z_TOKEN_FRONT_OFFSET = 2.80             # Exact flagship universal token seating offset!

# 3 Distinct Yose-ue Grove Trunk Stations (3 different Poka-Yoke hex sizes -> impossible to swap!)
# (name, xy, r_hex_boss, r_hex_sock, rot_deg)
TRUNK_STATIONS = [
    ("tree1_elder",     Vector((-38.0,  21.0)), 6.28, 6.45,  0.0),
    ("tree2_companion", Vector(( 28.0,  20.0)), 5.05, 5.22, 15.0),
    ("tree3_sapling",   Vector((-25.5, -21.5)), 4.10, 4.27, 30.0),
]

BRIDGE_P0 = Vector(( 8.0, -16.0))
BRIDGE_P1 = Vector((11.5,  13.0))
STUMP_XY  = Vector((32.0, -27.0))
SQ_XY     = Vector((42.5, -26.0))


def creek_y(x):
    """Canonical diagonal Algonquin woodland creek centerline running back-left -> front-right."""
    return -0.30 * x - 1.5 + 5.8 * math.sin(x * 0.052)


# 7 Sleek Horizontally Layered Pagoda Maple-Bough Decks across the 3 Grove Trunks = 100 sockets!
# (name, tree_idx, center, (rx, ry, h_deck), rot_deg, z_bot, sock_xy, n_buds)
DECK_SPECS = [
    ("Deck1_SaplingLowFL",   2, Vector((-33.0, -37.0,  76.0)), (28.8, 22.6, 11.8),  12.0,  69.50, Vector((-28.5, -30.5)), 12),
    ("Deck2_ElderMidLeft",   0, Vector((-73.5,  -5.5,  97.5)), (31.0, 23.6, 12.0),  16.0,  91.00, Vector((-57.5,   3.0)), 14),
    ("Deck3_CompFrontRight", 1, Vector(( 71.0, -27.5, 101.5)), (31.8, 24.0, 12.0), -14.0,  95.00, Vector(( 53.0, -13.0)), 14),
    ("Deck4_CompBackRight",  1, Vector(( 73.5,  48.5, 117.5)), (30.8, 23.4, 11.8),  18.0, 111.00, Vector(( 56.0,  35.5)), 13),
    ("Deck5_ElderBackLeft",  0, Vector((-68.0,  53.5, 127.5)), (31.2, 23.6, 11.8), -18.0, 121.00, Vector((-53.0,  38.5)), 14),
    ("Deck6_CompSubCrown",   1, Vector(( 36.5,  11.5, 141.5)), (31.6, 24.0, 12.2),  -8.0, 135.00, Vector(( 30.5,  14.5)), 15),
    ("Deck7_ElderCrownApex", 0, Vector((-21.0,  23.5, 161.5)), (32.8, 25.0, 12.4),   6.0, 155.00, Vector((-24.5,  20.5)), 18),
]
assert sum(p[7] for p in DECK_SPECS) == 100, "Total token count must equal 100!"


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


def make_inflated_cutter(src_obj, offset_mm, voxel_size=0.35):
    cut = src_obj.copy(); cut.data = src_obj.data.copy(); bpy.context.collection.objects.link(cut)
    disp = cut.modifiers.new("Inflate", 'DISPLACE'); disp.mid_level = 0.0; disp.strength = offset_mm
    rem = cut.modifiers.new("CleanShell", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = voxel_size
    apply_all_modifiers(cut)
    return cut


def make_swept_clearance_cutter(src_obj, offset_mm, z_offsets, voxel_size=0.30):
    base = src_obj.copy(); base.data = src_obj.data.copy(); bpy.context.collection.objects.link(base)
    disp = base.modifiers.new("Inflate", 'DISPLACE'); disp.mid_level = 0.0; disp.strength = offset_mm
    apply_all_modifiers(base)
    copies = []
    for idx, dz in enumerate(z_offsets):
        m_cp = base.data.copy(); m_cp.transform(Matrix.Translation((0.0, 0.0, dz)))
        cp = bpy.data.objects.new(f"Sweep_{idx}", m_cp); bpy.context.collection.objects.link(cp); copies.append(cp)
    m_b = base.data; bpy.data.objects.remove(base, do_unlink=True); bpy.data.meshes.remove(m_b, do_unlink=True)
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
    for cp in copies: cp.select_set(True)
    bpy.context.view_layer.objects.active = copies[0]
    if len(copies) > 1: bpy.ops.object.join()
    swept = bpy.context.active_object
    rem = swept.modifiers.new("VoxelSweep", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = voxel_size
    apply_all_modifiers(swept)
    return swept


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
            bmesh.ops.holes_fill(bm, edges=bounds, sides=24); bmesh.ops.triangulate(bm, faces=bm.faces)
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
    vol = abs(bm.calc_volume()); n_tris = len(bm.faces)
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    assert len(non_m) == 0, f"MANIFOLD ERROR on {obj.name}: {len(non_m)} non-manifold edges!"
    return n_tris, vol


def overhang_stats(obj, z_bed=0.0):
    bm = bmesh.new(); bm.from_mesh(obj.data)
    tot, oh50, oh60 = 0.0, 0.0, 0.0
    for f in bm.faces:
        if f.calc_center_median().z <= z_bed + 0.60:
            continue
        a = f.calc_area(); tot += a
        if f.normal.z < -0.7660: oh50 += a
        if f.normal.z < -0.8660: oh60 += a
    bm.free()
    return 100.0 * oh50 / max(1e-6, tot), 100.0 * oh60 / max(1e-6, tot)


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
    bma = bmesh.new(); bma.from_mesh(ma); bmb = bmesh.new(); bmb.from_mesh(mb)
    bvha = BVHTree.FromBMesh(bma); bvhb = BVHTree.FromBMesh(bmb)
    surf_hits = bvha.overlap(bvhb)
    if not surf_hits:
        def inside_3ray(bvh, pt):
            dirs = (
                Vector((0.9510565, 0.2123456, 0.2245139)).normalized(),
                Vector((-0.3141593, 0.8819213, 0.3512345)).normalized(),
                Vector((0.1736482, -0.4694716, 0.8656789)).normalized(),
            )
            votes = 0
            for d in dirs:
                hits, cur = 0, pt
                for _ in range(24):
                    loc, _, _, _ = bvh.ray_cast(cur, d)
                    if loc is None: break
                    hits += 1; cur = loc + d * 0.015
                if (hits & 1) == 1: votes += 1
            return votes >= 2
        nested = False
        if len(bmb.verts) > 0:
            bmb.verts.ensure_lookup_table()
            if inside_3ray(bvha, bmb.verts[0].co): nested = True
        if not nested and len(bma.verts) > 0:
            bma.verts.ensure_lookup_table()
            if inside_3ray(bvhb, bma.verts[0].co): nested = True
        bma.free(); bmb.free()
        if not nested:
            bpy.data.meshes.remove(ma, do_unlink=True); bpy.data.meshes.remove(mb, do_unlink=True)
            return 0.0
    else:
        bma.free(); bmb.free()

    ta = bpy.data.objects.new("TmpCheckA", ma); bpy.context.collection.objects.link(ta)
    tb = bpy.data.objects.new("TmpCheckB", mb); bpy.context.collection.objects.link(tb)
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
        for s in range(n):
            t = s / float(samples_per_seg); t2, t3 = t * t, t * t * t
            out.append(0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3))
    return out


def make_revolved_solid(name, profile_zr, n_theta=64, xy_func=None):
    bm = bmesh.new(); rings = []
    for z, r in profile_zr:
        if r <= 0.0:
            cx, cy = xy_func(0.0, 0.0, z) if xy_func is not None else (0.0, 0.0)
            rings.append([bm.verts.new((cx, cy, z))])
        else:
            rings.append([bm.verts.new((*(xy_func(r, 2.0 * math.pi * i / n_theta, z) if xy_func is not None else (r * math.cos(2.0 * math.pi * i / n_theta), r * math.sin(2.0 * math.pi * i / n_theta))), z)) for i in range(n_theta)])
    for idx in range(len(rings) - 1):
        r1, r2 = rings[idx], rings[idx + 1]
        if len(r1) == 1:
            for i in range(n_theta): bm.faces.new((r1[0], r2[(i + 1) % n_theta], r2[i]))
        elif len(r2) == 1:
            for i in range(n_theta): bm.faces.new((r1[i], r1[(i + 1) % n_theta], r2[0]))
        else:
            for i in range(n_theta): bm.faces.new((r1[i], r1[(i + 1) % n_theta], r2[(i + 1) % n_theta], r2[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(f"{name}_Mesh"); bm.to_mesh(mesh); bm.free()
    obj = bpy.data.objects.new(name, mesh); bpy.context.collection.objects.link(obj)
    return obj


def make_lofted_rings(name, rings_pts):
    bm = bmesh.new(); v_rings = [[bm.verts.new(p) for p in ring] for ring in rings_pts]
    n = len(v_rings[0])
    c_bot = bm.verts.new(tuple(sum(p[j] for p in rings_pts[0]) / n for j in range(3)))
    c_top = bm.verts.new(tuple(sum(p[j] for p in rings_pts[-1]) / n for j in range(3)))
    for i in range(n): bm.faces.new((c_bot, v_rings[0][(i + 1) % n], v_rings[0][i]))
    for r_idx in range(len(v_rings) - 1):
        r1, r2 = v_rings[r_idx], v_rings[r_idx + 1]
        for i in range(n): bm.faces.new((r1[i], r1[(i + 1) % n], r2[(i + 1) % n], r2[i]))
    for i in range(n): bm.faces.new((v_rings[-1][i], v_rings[-1][(i + 1) % n], c_top))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh"); bm.to_mesh(m); bm.free()
    ob = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(ob)
    ensure_manifold(ob, check_single_island=True)
    return ob


def chamf_rect_ring(hx, hy, ch, z, subdiv=8):
    c = min(ch, hx * 0.45, hy * 0.45)
    corners = [
        ( hx - c,  hy), (-hx + c,  hy),
        (-hx,  hy - c), (-hx, -hy + c),
        (-hx + c, -hy), ( hx - c, -hy),
        ( hx, -hy + c), ( hx,  hy - c),
    ]
    pts = []
    for i in range(8):
        p0, p1 = corners[i], corners[(i + 1) % 8]
        for s in range(subdiv):
            t = s / float(subdiv)
            pts.append((p0[0] * (1.0 - t) + p1[0] * t, p0[1] * (1.0 - t) + p1[1] * t, z))
    return pts


def make_swept_tube(name, centers, profile_fn, n_theta=40, cap_start=True, cap_end=True, z_floor=None, end_dome=0.0):
    bm = bmesh.new(); n_c = len(centers); rings = []; prev_side = None
    for i, c in enumerate(centers):
        u = i / float(max(1, n_c - 1))
        tan = (centers[1] - centers[0]).normalized() if i == 0 else ((centers[-1] - centers[-2]).normalized() if i == n_c - 1 else (centers[i + 1] - centers[i - 1]).normalized())
        up_ref = Vector((0.0, 0.0, 1.0)) if abs(tan.z) <= 0.92 else Vector((1.0, 0.0, 0.0))
        side = tan.cross(up_ref).normalized()
        if prev_side is not None and side.dot(prev_side) < 0.0: side = -side
        prev_side = side
        up = side.cross(tan).normalized()
        if up.z < 0: up = -up; side = -side
        ring = []
        for j in range(n_theta):
            th = (2.0 * math.pi * j) / n_theta
            xs, ys = profile_fn(u, th)
            pt = c + side * xs + up * ys
            if z_floor is not None and pt.z < z_floor: pt.z = z_floor
            ring.append(bm.verts.new(pt))
        rings.append(ring)
    for i in range(n_c - 1):
        r0, r1 = rings[i], rings[i + 1]
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            bm.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    if cap_start:
        c0 = bm.verts.new(centers[0] - (centers[1] - centers[0]).normalized() * end_dome)
        for j in range(n_theta): bm.faces.new((c0, rings[0][(j + 1) % n_theta], rings[0][j]))
    if cap_end:
        c1 = bm.verts.new(centers[-1] + (centers[-1] - centers[-2]).normalized() * end_dome)
        for j in range(n_theta): bm.faces.new((c1, rings[-1][j], rings[-1][(j + 1) % n_theta]))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    return o


def make_hex_tenon(name, center_xy, z_shoulder, z_seat, cyl_height, r_hex, tip_chamfer=0.75, rot_z=0.0):
    prof = [
        (z_shoulder - 1.20, 0.0), (z_shoulder - 1.20, r_hex),
        (z_seat + cyl_height, r_hex), (z_seat + cyl_height + tip_chamfer, max(0.6, r_hex - tip_chamfer)),
        (z_seat + cyl_height + tip_chamfer, 0.0),
    ]
    obj = make_revolved_solid(name, prof, n_theta=6)
    obj.data.transform(Matrix.Translation((center_xy.x, center_xy.y, 0.0)) @ Matrix.Rotation(rot_z, 4, 'Z'))
    return obj


def make_hex_socket_cutter(name, center_xy, z_bed, cyl_depth, r_hex, rot_z=0.0, bed_chamfer=0.50):
    prof = [
        (z_bed - 0.60, 0.0), (z_bed - 0.60, r_hex + (bed_chamfer + 0.60) * 0.72),
        (z_bed + bed_chamfer, r_hex), (z_bed + cyl_depth, r_hex),
        (z_bed + cyl_depth + r_hex * 1.45, 0.0),
    ]
    obj = make_revolved_solid(name, prof, n_theta=6)
    obj.data.transform(Matrix.Translation((center_xy.x, center_xy.y, 0.0)) @ Matrix.Rotation(rot_z, 4, 'Z'))
    return obj


def export_single_stl(obj, path):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


# ---------------------------------------------------------------------------
# 1. `pot_base`: APPROVED OPTION L1 STACKED ROUND-LOG CRIB + VERTICAL STRAPS
# ---------------------------------------------------------------------------
def make_support_free_log(name, p0, p1, z_bot, z_top, r_width, seed=0.0, crook_amp=0.62, taper=0.05, axe_flat=0.24, n_len=28, end_skew_l=0.0, end_skew_r=0.0, bottom_on_bed=False):
    v0, v1 = Vector((p0[0], p0[1], 0.0)), Vector((p1[0], p1[1], 0.0))
    axis = v1 - v0; L = axis.length; t_dir = axis.normalized(); n_dir = Vector((-t_dir.y, t_dir.x, 0.0)); H = z_top - z_bot
    cs = ([(-0.62, 0.00), (-0.84, 0.16), (-0.98, 0.36), (-1.00, 0.56), (-0.90, 0.76), (-0.66, 0.92), (-0.32, 0.99), (0.00, 1.00),
           (0.32, 0.99), (0.66, 0.92), (0.90, 0.76), (1.00, 0.56), (0.98, 0.36), (0.84, 0.16), (0.62, 0.00)]
          if bottom_on_bed else
          [(-0.46, 0.00), (-0.70, 0.17), (-0.90, 0.35), (-1.00, 0.55), (-0.92, 0.76), (-0.68, 0.92), (-0.34, 0.99), (0.00, 1.00),
           (0.34, 0.99), (0.68, 0.92), (0.92, 0.76), (1.00, 0.55), (0.90, 0.35), (0.70, 0.17), (0.46, 0.00)])
    s_vals = sorted(set([0.0, min(0.04, 1.2 / max(L, 1.0))] + [i / float(n_len) for i in range(1, n_len)] + [max(0.96, 1.0 - 1.2 / max(L, 1.0)), 1.0]))
    rings = []
    for idx_s, s in enumerate(s_vals):
        is_end = (idx_s == 0 or idx_s == len(s_vals) - 1)
        end_sc = 0.76 if is_end else 1.0; z_end_trim = 0.35 if is_end else 0.0
        crook_n = crook_amp * (0.65 * math.sin(s * math.pi * 1.4 + seed) + 0.35 * math.cos(s * math.pi * 3.1 - seed * 1.7))
        crook_z = 0.28 * math.sin(s * math.pi * 2.2 + seed * 2.1)
        if bottom_on_bed: crook_z = max(0.0, crook_z)
        r_loc = r_width * (1.0 + taper * (s - 0.5) + 0.05 * math.sin(s * math.pi * 5.0 + seed * 3.0)) * end_sc
        skew = end_skew_l if s < 0.05 else (end_skew_r if s > 0.95 else 0.0)
        base_xy = v0 + t_dir * (s * L) + n_dir * crook_n
        ring = []
        for k, (u, v) in enumerate(cs):
            hew = 1.0 - axe_flat * 0.14 * (0.5 + 0.5 * math.sin(s * 17.0 + k * 1.3 + seed))
            z_val = z_bot + v * H + (crook_z * (0.35 + 0.65 * v) if (not bottom_on_bed or v > 0.02) else 0.0)
            if z_end_trim > 0.0:
                if v < 0.02 and not bottom_on_bed: z_val += z_end_trim
                elif v > 0.95: z_val -= z_end_trim
            p = base_xy + n_dir * (u * r_loc * hew) + t_dir * (skew * (v - 0.5) * 1.8)
            ring.append((p.x, p.y, z_val))
        rings.append(ring)
    bm = bmesh.new(); n_c = len(cs)
    vr = [[bm.verts.new(p) for p in r] for r in rings]
    for k in range(len(vr) - 1):
        for i in range(n_c):
            in_ = (i + 1) % n_c; bm.faces.new((vr[k][i], vr[k][in_], vr[k + 1][in_], vr[k + 1][i]))
    for end_idx, flip in ((0, True), (-1, False)):
        ring_v, ring_p = vr[end_idx], rings[end_idx]
        cv = bm.verts.new(Vector((sum(p[0] for p in ring_p) / n_c, sum(p[1] for p in ring_p) / n_c, sum(p[2] for p in ring_p) / n_c)) + t_dir * ((1.0 if end_idx == 0 else -1.0) * 0.45))
        for i in range(n_c):
            in_ = (i + 1) % n_c; bm.faces.new((cv, ring_v[in_], ring_v[i]) if flip else (cv, ring_v[i], ring_v[in_]))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    ensure_manifold(o); return o


def make_teardrop_rivet(name, loc, normal_xy, r=1.65, proud=1.15):
    n = Vector((normal_xy[0], normal_xy[1], 0.0)).normalized(); t = Vector((-n.y, n.x, 0.0)); u = Vector((0.0, 0.0, 1.0)); c = Vector(loc)
    n_seg = 12; layers = [(-0.8, 1.08, -0.55), (0.0, 1.00, -0.40), (proud * 0.62, 0.86, 0.0), (proud, 0.50, 0.08)]
    rings = [[tuple(c + n * d_out + t * (math.cos(2 * math.pi * i / n_seg) * r * sc) + u * (math.sin(2 * math.pi * i / n_seg) * r * sc + (z_drop * abs(math.sin(2 * math.pi * i / n_seg)) * r if math.sin(2 * math.pi * i / n_seg) < 0 else 0.0))) for i in range(n_seg)] for d_out, sc, z_drop in layers]
    bm = bmesh.new(); vr = [[bm.verts.new(p) for p in rg] for rg in rings]
    for k in range(len(vr) - 1):
        for i in range(n_seg): in_ = (i + 1) % n_seg; bm.faces.new((vr[k][i], vr[k][in_], vr[k + 1][in_], vr[k + 1][i]))
    cb = bm.verts.new(c + n * (-0.8)); ct_v = bm.verts.new(c + n * (proud + 0.15))
    for i in range(n_seg):
        in_ = (i + 1) % n_seg; bm.faces.new((cb, vr[0][in_], vr[0][i])); bm.faces.new((ct_v, vr[-1][i], vr[-1][in_]))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o); return o


def make_vertical_cinch_strap(name, x_c, y_wall, outward_sign, axis="Y", width=8.2, thick=1.75, z_top=24.3):
    strap_prof = [(0.00, 3.6 + thick), (2.20, 4.9 + thick), (4.60, 5.4 + thick), (7.60, 4.3 + thick), (10.00, 5.3 + thick), (12.20, 5.6 + thick), (15.50, 4.4 + thick), (18.00, 5.3 + thick), (20.60, 5.5 + thick), (23.40, 4.4 + thick), (z_top, 3.3 + thick)]
    rings = []; hw = width * 0.5
    for z, off in strap_prof:
        if axis == "Y":
            yi, yo = y_wall - outward_sign * 4.5, y_wall + outward_sign * off
            pts = [(x_c - hw, yi, z), (x_c + hw, yi, z), (x_c + hw, yo - outward_sign * 0.45, z), (x_c + hw - 0.55, yo, z), (x_c - hw + 0.55, yo, z), (x_c - hw, yo - outward_sign * 0.45, z)]
        else:
            xi, xo = y_wall - outward_sign * 4.5, y_wall + outward_sign * off
            pts = [(xi, x_c - hw, z), (xi, x_c + hw, z), (xo - outward_sign * 0.45, x_c + hw, z), (xo, x_c + hw - 0.55, z), (xo, x_c - hw + 0.55, z), (xo - outward_sign * 0.45, x_c - hw, z)]
        if outward_sign < 0: pts = list(reversed(pts))
        rings.append(pts)
    o = make_lofted_rings(name, rings)
    norm_xy = (0.0, outward_sign) if axis == "Y" else (outward_sign, 0.0)
    for zr, off_r in [(4.6, 5.4 + thick), (12.2, 5.6 + thick), (20.5, 5.5 + thick)]:
        loc = (x_c, y_wall + outward_sign * off_r, zr) if axis == "Y" else (y_wall + outward_sign * off_r, x_c, zr)
        bool_op(o, make_teardrop_rivet(f"{name}_Rv", loc, norm_xy, r=1.65, proud=1.15), 'UNION')
    ensure_manifold(o); return o


def build_pot_base_with_makers_mark():
    rx_c, ry_c = 68.2, 46.2
    pot = make_lofted_rings("pot_base", [chamf_rect_ring(rx_c, ry_c, 4.0, 0.0, subdiv=4), chamf_rect_ring(rx_c + 0.6, ry_c + 0.6, 4.0, 23.6, subdiv=4)])
    courses = [(0.00, 8.35, 5.35, 7.6, True, 0.4), (7.65, 16.25, 5.55, 6.4, False, 2.1), (15.55, 24.15, 5.40, 5.3, False, 4.3)]
    for ci, (zb, zt, rw, ext, on_bed, sd) in enumerate(courses):
        for si, sy in enumerate((-1.0, 1.0)):
            y_pos = sy * (ry_c + 1.0)
            ext_l = ext + 0.75 * math.sin(ci * 2.3 + si * 1.9 + 0.5); ext_r = ext + 0.75 * math.cos(ci * 1.7 + si * 2.7 + 1.1)
            bool_op(pot, make_support_free_log(f"L1_X_{ci}_{si}", (-(rx_c + 1.0 + ext_l), y_pos), (rx_c + 1.0 + ext_r, y_pos), zb, zt, rw, seed=sd + si * 3.1, crook_amp=0.62, taper=0.05 * (1 if (ci + si) % 2 == 0 else -1), end_skew_l=0.45 * sy, end_skew_r=-0.40 * sy, bottom_on_bed=on_bed), 'UNION')
        for si, sx in enumerate((-1.0, 1.0)):
            x_pos = sx * (rx_c + 1.0)
            ext_b = ext + 0.70 * math.cos(ci * 2.1 + si * 1.5 + 0.8); ext_t = ext + 0.70 * math.sin(ci * 2.9 + si * 2.3 + 0.2)
            bool_op(pot, make_support_free_log(f"L1_Y_{ci}_{si}", (x_pos, -(ry_c + 1.0 + ext_b)), (x_pos, ry_c + 1.0 + ext_t), zb, zt, rw, seed=sd + 6.4 + si * 2.7, crook_amp=0.52, taper=0.04 * (1 if ci % 2 == 0 else -1), end_skew_l=0.35 * sx, end_skew_r=-0.35 * sx, bottom_on_bed=on_bed), 'UNION')
    for x_s in (-33.0, 33.0):
        for sy in (-1.0, 1.0): bool_op(pot, make_vertical_cinch_strap(f"StY_{x_s}_{sy}", x_s, sy * (ry_c + 1.0), sy, axis="Y"), 'UNION')
    for sx in (-1.0, 1.0): bool_op(pot, make_vertical_cinch_strap(f"StX_{sx}", 0.0, sx * (rx_c + 1.0), sx, axis="X"), 'UNION')

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 26.0))
    zc = bpy.context.active_object; zc.scale = (240.0, 240.0, 52.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(pot, zc, 'INTERSECT')

    bool_op(pot, make_lofted_rings("PotShelfCut", [chamf_rect_ring(64.70, 43.00, 4.2, Z_POT_SHELF, subdiv=5), chamf_rect_ring(65.05, 43.35, 4.2, 26.80, subdiv=5)]), 'DIFFERENCE')
    bool_op(pot, make_lofted_rings("PotVaultCut", [chamf_rect_ring(61.50, 39.80, 3.6, 3.20, subdiv=5), chamf_rect_ring(62.30, 40.60, 3.6, Z_POT_SHELF + 0.35, subdiv=5)]), 'DIFFERENCE')

    key_lug = make_lofted_rings("PotRearKeyLug", [chamf_rect_ring(6.0, 0.4, 0.2, Z_POT_SHELF - 2.20, subdiv=2), chamf_rect_ring(6.0, 2.3, 1.1, Z_POT_SHELF - 0.10, subdiv=2), chamf_rect_ring(5.5, 2.3, 1.1, 23.50, subdiv=2)])
    key_lug.data.transform(Matrix.Translation((0.0, 43.00, 0.0)))
    bool_op(pot, key_lug, 'UNION')

    for sx_r, sy_r in [(124.2, 1.90), (1.90, 80.8)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 10.60))
        rib = bpy.context.active_object; rib.scale = (sx_r, sy_r, 15.20); bpy.ops.object.transform_apply(location=True, scale=True)
        bool_op(pot, rib, 'UNION')
    ensure_manifold(pot, check_single_island=True)

    # Mandatory Z=0 Subtractive Maker's Mark applied BEFORE all manifold & collision checks!
    tmp_raw = os.path.join(PLATES_DIR, "_tmp_pot_unmarked.stl")
    tmp_mrk = os.path.join(PLATES_DIR, "_tmp_pot_marked.stl")
    export_single_stl(pot, tmp_raw)
    subprocess.run(["python3", os.path.join(TOOLS_DIR, "maker_mark.py"), "apply", tmp_raw, tmp_mrk, "--mode", "subtractive", "--face", "bottom", "--width", "26.0", "--depth", "0.50"], check=True)
    m_old = pot.data; bpy.data.objects.remove(pot, do_unlink=True); bpy.data.meshes.remove(m_old, do_unlink=True)
    bpy.ops.wm.stl_import(filepath=tmp_mrk); pot = bpy.context.active_object; pot.name = "pot_base"
    for fp in (tmp_raw, tmp_mrk):
        if os.path.isfile(fp): os.remove(fp)

    _, vol = ensure_manifold(pot, check_single_island=True)
    oh50, oh60 = overhang_stats(pot, 0.0)
    print(f"  [Pot L1 + Maker's Mark] vol={vol:.1f} mm³ | OH50={oh50:.2f}% | OH60={oh60:.2f}%")
    assert vol > 65000.0 and oh50 <= 1.5 and oh60 <= 1.2
    return pot


# ---------------------------------------------------------------------------
# 2. PLATE 7: DROP-IN SKY-BLUE ALGONQUIN WOODLAND CREEK RIBBON (`0` SUPPORTS!)
# ---------------------------------------------------------------------------
def build_creek_ribbon():
    """Build flat-bottomed (`Z=Z_CREEK_BOT`) sculpted sinusoidal water ribbon following `creek_y(x)`
    cleanly trimmed to the Woodland Floor Lid perimeter (10-min flat Zero-AMS blue print!)."""
    n_s = 72
    half_w = 4.65
    z_bot = Z_CREEK_BOT
    z_top = Z_CREEK_BOT + 1.85  # 26.25 mm (leaves +5.5 mm vaulted clearance under center of Footbridge!)

    left_b, right_b, left_t, right_t = [], [], [], []
    bm = bmesh.new()
    for i in range(n_s + 1):
        x = -65.0 + 130.0 * (i / float(n_s))
        y = creek_y(x)
        dy = -0.30 + 5.8 * 0.052 * math.cos(x * 0.052)
        n_v = Vector((-dy, 1.0)).normalized()
        # Gentle natural width swell along stream bends
        hw = half_w * (1.0 + 0.14 * math.sin(x * 0.075 + 0.6))
        pl = Vector((x, y)) - n_v * hw
        pr = Vector((x, y)) + n_v * hw
        # Delicate carved surface flow-ripples on top of creek!
        rip_l = 0.22 * math.sin(x * 0.55 + 0.3)
        rip_r = 0.22 * math.sin(x * 0.55 - 0.9)
        left_b.append(bm.verts.new((pl.x, pl.y, z_bot)))
        right_b.append(bm.verts.new((pr.x, pr.y, z_bot)))
        left_t.append(bm.verts.new((pl.x, pl.y, z_top + rip_l)))
        right_t.append(bm.verts.new((pr.x, pr.y, z_top + rip_r)))

    # Add a raised center ridge vertex row for gentle flowing water crown
    mid_t = []
    for i in range(n_s + 1):
        x = -65.0 + 130.0 * (i / float(n_s))
        y = creek_y(x)
        rip_m = 0.30 * math.sin(x * 0.55 + 1.6) + 0.12
        mid_t.append(bm.verts.new((x, y, z_top + rip_m)))

    for i in range(n_s):
        bm.faces.new((left_b[i], right_b[i], right_b[i + 1], left_b[i + 1]))   # Flat bottom (`-Z`)
        bm.faces.new((left_t[i], left_t[i + 1], mid_t[i + 1], mid_t[i]))       # Top left flow
        bm.faces.new((mid_t[i], mid_t[i + 1], right_t[i + 1], right_t[i]))     # Top right flow
        bm.faces.new((left_b[i], left_b[i + 1], left_t[i + 1], left_t[i]))     # Left bank wall
        bm.faces.new((right_b[i + 1], right_b[i], right_t[i], right_t[i + 1])) # Right bank wall

    # End caps
    bm.faces.new((left_b[0], left_t[0], mid_t[0], right_t[0], right_b[0]))
    bm.faces.new((right_b[-1], right_t[-1], mid_t[-1], left_t[-1], left_b[-1]))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("creek_ribbon_m"); bm.to_mesh(m); bm.free()
    crk = bpy.data.objects.new("creek_ribbon", m); bpy.context.collection.objects.link(crk)
    ensure_manifold(crk, check_single_island=True)

    # Trim cleanly `0.35 mm` inside `soil_lid` outer boundary so creek sits neatly inside the lid rim!
    trim_c = make_lofted_rings("CreekTrim", [chamf_rect_ring(63.85, 42.15, 3.9, z_bot - 1.0, subdiv=6), chamf_rect_ring(63.85, 42.15, 3.9, z_top + 4.0, subdiv=6)])
    bool_op(crk, trim_c, 'INTERSECT')
    ensure_manifold(crk, check_single_island=True)
    oh50, oh60 = overhang_stats(crk, z_bot)
    print(f"  [Sky-Blue Creek Ribbon] OH50={oh50:.2f}% | OH60={oh60:.2f}%")
    assert oh50 <= 0.2 and oh60 <= 0.2
    return crk


# ---------------------------------------------------------------------------
# 3. PLATE 3 (NON-ROCK TIMBER SANCTUARY):
#    (3A) VAULTED ZERO-SUPPORT ARCHED TIMBER FOOTBRIDGE
#    (3B) HOLLOWED SAWN CEDAR STUMP BOWL + NETSUKE WOODLAND SQUIRREL
# ---------------------------------------------------------------------------
def build_timber_footbridge():
    """Build 100% support-free (`<=43°` vaulted arch!) Rustic Timber Footbridge spanning right over
    the diagonal blue creek from `BRIDGE_P0` to `BRIDGE_P1` with carved deck planks & timber parapets!"""
    axis = BRIDGE_P1 - BRIDGE_P0
    L = axis.length
    t_dir = axis.normalized()
    n_dir = Vector((-t_dir.y, t_dir.x))
    z_bot = Z_BRIDGE_BOT
    hw = 5.65  # 11.3 mm total bridge width

    # Build continuous vaulted bridge body with <=43.7° gabled arch clearance right over the diagonal creek!
    s_center = 0.5 * L
    half_arch = 7.40
    arch_rise = 7.75  # 7.75 mm rise over 7.40 mm half-span -> 43.7° from vertical -> ZERO SUPPORTS + >=0.55mm creek clearance!

    n_st = 40
    bm = bmesh.new()
    rings = []
    for i in range(n_st + 1):
        s = L * (i / float(n_st))
        d_mid = abs(s - s_center)
        # Vaulted underside arch (`Z_under`)
        if d_mid >= half_arch:
            z_under = z_bot
        else:
            frac = 1.0 - (d_mid / half_arch)
            z_under = z_bot + arch_rise * frac
        # Graceful arched timber plank deck top (`Z_deck`) + raised side parapet curbs!
        u_arch = math.sin(math.pi * (s / L))
        # Subtle carved cross-plank seam grooves every ~3.4 mm along deck!
        plank_groove = -0.35 * (max(0.0, math.cos(2.0 * math.pi * (s / 3.4))) ** 8)
        z_deck = z_bot + 3.40 + 6.35 * (u_arch ** 0.72) + plank_groove
        z_curb = z_deck + 2.15  # Solid low log parapet rails (0 overhang!)

        # Cross-section profile (8 points CCW around bridge width)
        c_xy = BRIDGE_P0 + t_dir * s
        pts_2d = [
            (-hw,        z_under),
            ( hw,        z_under),
            ( hw,        z_curb),
            ( hw - 1.55, z_curb),
            ( hw - 1.75, z_deck),
            (-hw + 1.75, z_deck),
            (-hw + 1.55, z_curb),
            (-hw,        z_curb),
        ]
        rings.append([bm.verts.new((c_xy.x + n_dir.x * xw, c_xy.y + n_dir.y * xw, zw)) for xw, zw in pts_2d])

    n_p = 8
    for i in range(n_st):
        r0, r1 = rings[i], rings[i + 1]
        for k in range(n_p):
            kn = (k + 1) % n_p
            bm.faces.new((r0[k], r0[kn], r1[kn], r1[k]))
    # Cap both ends
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("timber_bridge_m"); bm.to_mesh(m); bm.free()
    brg = bpy.data.objects.new("timber_bridge", m); bpy.context.collection.objects.link(brg)
    ensure_manifold(brg, check_single_island=True)

    # Add 6 chunky carved timber corner & midpoint bollard posts rising above the parapet curbs (0 supports!)
    for s_frac in (0.09, 0.50, 0.91):
        s = L * s_frac
        u_arch = math.sin(math.pi * s_frac)
        z_curb = z_bot + 3.40 + 6.35 * (u_arch ** 0.72) + 2.15
        for side_s in (-1.0, 1.0):
            c_xy = BRIDGE_P0 + t_dir * s + n_dir * (side_s * (hw - 0.80))
            post = make_revolved_solid(f"BrgPost_{s_frac}_{side_s}", [
                (z_curb - 2.2, 0.0), (z_curb - 2.2, 1.25), (z_curb + 2.4, 1.18), (z_curb + 3.0, 0.65), (z_curb + 3.0, 0.0)
            ], n_theta=8)
            post.data.transform(Matrix.Translation((c_xy.x, c_xy.y, 0.0)))
            bool_op(brg, post, 'UNION')

    ensure_manifold(brg, check_single_island=True)
    oh50, oh60 = overhang_stats(brg, z_bot)
    print(f"  [Vaulted Timber Footbridge] OH50={oh50:.2f}% | OH60={oh60:.2f}%")
    assert oh50 <= 1.2 and oh60 <= 0.4, f"Footbridge overhang too high: OH50={oh50}, OH60={oh60}"
    return brg


_SQUIRREL_META = {}


def build_leaf_ear(name, base_pos, yaw_deg, roll_deg, pitch_deg, height=3.6, width=1.65, depth=1.15):
    bm = bmesh.new(); n_h, n_th = 20, 32; rings = []
    for i in range(n_h):
        u = i / float(n_h - 1)
        w_u = max(0.40, width * (math.sin(math.pi * (0.18 + 0.82 * (1.0 - u))) ** 0.65) * (1.0 - 0.62 * (u ** 1.45)))
        d_u = max(0.35, depth * (1.0 - 0.58 * (u ** 1.15)))
        z_u = u * height; y_sw = 0.36 * (u ** 1.45); ring = []
        for j in range(n_th):
            th = 2.0 * math.pi * j / n_th; cx_t, sy_t = math.cos(th), math.sin(th)
            px = cx_t * w_u
            if sy_t >= 0.0: py = sy_t * d_u
            else:
                rim_b = (cx_t * cx_t) ** 0.78
                bowl = math.sin(math.pi * min(1.0, max(0.0, (u - 0.14) / 0.74))) ** 1.1
                py = sy_t * d_u * (0.32 + 0.58 * rim_b) + 0.72 * d_u * (1.0 - rim_b) * bowl * (-sy_t)
            ring.append(bm.verts.new((px, py + y_sw, z_u)))
        rings.append(ring)
    for i in range(n_h - 1):
        for j in range(n_th): jn = (j + 1) % n_th; bm.faces.new((rings[i][j], rings[i][jn], rings[i + 1][jn], rings[i + 1][j]))
    cb = bm.verts.new((0.0, 0.0, -0.30)); ct = bm.verts.new((0.0, 0.36, height + 0.22))
    for j in range(n_th):
        jn = (j + 1) % n_th; bm.faces.new((cb, rings[0][jn], rings[0][j])); bm.faces.new((ct, rings[-1][j], rings[-1][jn]))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    o.rotation_euler = (math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg))
    o.location = base_pos
    bpy.ops.object.select_all(action='DESELECT'); o.select_set(True); bpy.context.view_layer.objects.active = o
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True); return o


def build_stump_and_squirrel():
    """Build Plate 3B: Hollowed Sawn Cedar Tree-Stump Staging Bowl + Flared Root Shelf +
    Netsuke-Grade Woodland Squirrel cradling 3D Acorn (ZERO grey rock! 0 Supports!)."""
    z_bot = Z_STUMP_BOT
    h_stump = 7.60
    z_rim = z_bot + h_stump  # 33.80 mm
    r_outer = 10.60

    # 1. Hollowed Sawn Cedar Stump with flared buttress roots + vertical bark flutes + pure vertical seating collar!
    # Start slightly below z_bot (-0.80 mm) and stagger bench (-0.60 mm) so UNION has zero coplanar bottom faces,
    # then cleanly slice flat at z_bot at the end!
    n_th = 72
    z_prof = [(-0.80 / h_stump, 1.06), (0.00, 1.06), (0.30, 1.06), (0.58, 1.01), (0.88, 0.96), (0.97, 0.95), (1.00, 0.90)]
    rings = []
    for uz, sc in z_prof:
        rg = []
        for i in range(n_th):
            th = 2.0 * math.pi * i / n_th
            # Vertical seating collar (uz <= 0.30) keeps constant root footprint -> zero smooth-lid overhang trench!
            flare_w = 1.0 if uz <= 0.30 else max(0.0, 1.0 - (uz - 0.30) / 0.70)
            root_fl = 0.14 * flare_w * (max(0.0, math.cos(5.0 * th + 0.5)) ** 1.4)
            bark_fl = 0.045 * math.sin(13.0 * th) + 0.025 * math.cos(21.0 * th + 0.4)
            r = r_outer * sc * (1.0 + root_fl + bark_fl)
            rg.append((STUMP_XY.x + r * math.cos(th), STUMP_XY.y + r * math.sin(th), z_bot + uz * h_stump))
        rings.append(rg)
    stump = make_lofted_rings("stump_squirrel", rings)

    # Flared mossy cedar root-bench shelf connecting smoothly to SQ_XY for the perched squirrel!
    z_sq_seat = z_bot + 4.40  # 30.60 mm low mossy root shelf beside the hollowed stump rim!
    bench_h = z_sq_seat - z_bot
    bench_rings = []
    for uz, sc in [(-0.60 / bench_h, 1.00), (0.00, 1.00), (0.52, 1.00), (0.88, 0.94), (1.00, 0.84)]:
        rg = []
        for i in range(48):
            th = 2.0 * math.pi * i / 48.0
            bark = 1.0 + 0.04 * math.sin(9.0 * th + 0.8)
            rg.append((SQ_XY.x + 7.2 * sc * bark * math.cos(th), SQ_XY.y + 6.8 * sc * bark * math.sin(th), z_bot + uz * bench_h))
        bench_rings.append(rg)
    bool_op(stump, make_lofted_rings("SqRootBench", bench_rings), 'UNION')

    # Carve smooth concave staging bowl inside the top of the sawn cedar stump (holds 2-4 today's tokens!)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=(STUMP_XY.x, STUMP_XY.y, z_rim + 2.0))
    bowl_cut = bpy.context.active_object; bowl_cut.scale = (8.1, 8.1, 4.4); bpy.ops.object.transform_apply(scale=True)
    bool_op(stump, bowl_cut, 'DIFFERENCE')

    # Carve delicate concentric tree growth rings right along the concave bowl floor surface!
    for r_g in (2.4, 4.5):
        z_surf = (z_rim + 2.0) - 4.4 * math.sqrt(max(0.05, 1.0 - (r_g / 8.1) ** 2))
        bpy.ops.mesh.primitive_torus_add(major_segments=40, minor_segments=12, major_radius=r_g, minor_radius=0.24, location=(STUMP_XY.x, STUMP_XY.y, z_surf + 0.04))
        bool_op(stump, bpy.context.active_object, 'DIFFERENCE')
    ensure_manifold(stump, check_single_island=True)

    # 2. Netsuke-Grade Sitting Woodland Squirrel cradling its 3D Acorn on the cedar root bench!
    z0 = z_sq_seat - 0.45
    yaw_s = math.radians(-55.0)  # Facing warmly toward the hollowed stump bowl & front viewer!
    m_s = Matrix.Translation(Vector((SQ_XY.x, SQ_XY.y, z0))) @ Matrix.Rotation(yaw_s, 4, 'Z')
    sw = lambda lx, ly, lz: m_s @ Vector((lx, ly, lz))

    sp = []
    def add_sq_ellip(lx, ly, lz, sx, sy, sz, rot_deg=(0.0, 0.0, 0.0), subdiv=4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=subdiv, radius=1.0, location=(0, 0, 0))
        ob = bpy.context.active_object; ob.scale = (sx, sy, sz); bpy.ops.object.transform_apply(scale=True)
        ml = (Matrix.Translation(Vector((lx, ly, lz))) @ Matrix.Rotation(math.radians(rot_deg[2]), 4, 'Z')
              @ Matrix.Rotation(math.radians(rot_deg[1]), 4, 'Y') @ Matrix.Rotation(math.radians(rot_deg[0]), 4, 'X'))
        ob.matrix_world = m_s @ ml; bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        sp.append(ob)

    sp.append(make_revolved_solid("SqBase", [(z0 - 0.50, 0.0), (z0 - 0.50, 4.4), (z0 + 1.20, 4.7), (z0 + 2.80, 4.1), (z0 + 2.80, 0.0)], n_theta=48, xy_func=lambda r, th, z: (SQ_XY.x + r * 0.96 * math.cos(th), SQ_XY.y + r * 1.06 * math.sin(th))))
    add_sq_ellip( 0.0,  0.6, 4.1, 3.85, 4.25, 4.45, (10, 0, 0), subdiv=5)
    add_sq_ellip(-2.7,  0.4, 2.5, 2.25, 2.95, 2.55, (0, 12, -10), subdiv=4)
    add_sq_ellip( 2.7,  0.4, 2.5, 2.25, 2.95, 2.55, (0,-12,  10), subdiv=4)
    add_sq_ellip( 0.0, -2.0, 4.2, 2.95, 2.55, 3.05, (6, 0, 0), subdiv=4)
    add_sq_ellip(-2.2, -2.5, 1.35, 1.25, 2.05, 1.05, (0, 0, 18), subdiv=4)
    add_sq_ellip( 2.2, -2.5, 1.35, 1.25, 2.05, 1.05, (0, 0,-18), subdiv=4)
    add_sq_ellip( 0.0, -1.35, 8.65, 3.25, 3.30, 3.05, (12, 0, 0), subdiv=5)
    add_sq_ellip(-1.55,-2.40, 8.05, 1.75, 1.70, 1.45, (8, -10, 14), subdiv=4)
    add_sq_ellip( 1.55,-2.40, 8.05, 1.75, 1.70, 1.45, (8,  10,-14), subdiv=4)
    add_sq_ellip( 0.0, -4.15, 8.15, 1.48, 1.65, 1.22, (12, 0, 0), subdiv=4)
    add_sq_ellip( 0.0, -5.45, 8.30, 0.58, 0.48, 0.46, (0, 0, 0), subdiv=4)
    add_sq_ellip( 0.0, -3.45, 6.75, 1.85, 1.90, 1.65, (0, 0, 0), subdiv=4)

    sp.append(build_leaf_ear("SqEarR", sw(-1.85, -0.35, 10.65), yaw_deg=-55 - 18, roll_deg=-12, pitch_deg=6, height=3.35, width=1.45, depth=1.05))
    sp.append(build_leaf_ear("SqEarL", sw( 1.85, -0.35, 10.65), yaw_deg=-55 + 18, roll_deg= 12, pitch_deg=6, height=3.35, width=1.45, depth=1.05))
    for s_x in (-1.0, 1.0):
        add_sq_ellip(s_x * 1.85, -3.25, 4.95, 1.15, 1.75, 1.12, (18, s_x * -14, s_x * 16), subdiv=4)
    acorn_c = sw(0.0, -4.15, 4.75)
    add_sq_ellip(0.0, -4.15, 4.55, 1.68, 1.60, 2.05, (6, 0, 0), subdiv=5)
    add_sq_ellip(0.0, -4.10, 6.05, 1.98, 1.88, 1.02, (6, 0, 0), subdiv=4)
    add_sq_ellip(0.0, -3.55, 2.35, 2.45, 2.35, 2.35, (0, 0, 0), subdiv=4)

    tail_ctrl = [sw(0.0, 2.5, 2.2), sw(0.3, 5.2, 4.2), sw(0.7, 6.8, 7.4), sw(0.6, 6.5, 10.8), sw(0.2, 4.8, 13.4), sw(-0.2, 2.9, 14.3)]
    st_pts = catmull_rom_chain(tail_ctrl, samples_per_seg=14)
    def sq_tail_prof(u, th):
        env = 0.76 + 0.42 * math.sin(math.pi * (0.12 + 0.88 * u))
        if u > 0.82: env *= max(0.38, 1.0 - 2.6 * (u - 0.82))
        fl = 1.0 + 0.065 * math.cos(6.0 * th - 2.8 * u) + 0.02 * math.cos(12.0 * th - 5.6 * u)
        return 2.65 * env * fl * math.cos(th), 2.40 * env * fl * math.sin(th)
    sp.append(make_swept_tube("SqPlumeTail", st_pts, sq_tail_prof, n_theta=48, z_floor=z0 - 0.30, end_dome=0.55))
    add_sq_ellip(0.2, 4.6, 2.4, 2.6, 2.9, 2.6, (0, 0, 0), subdiv=4)

    bpy.ops.object.select_all(action='DESELECT')
    for p in sp: p.select_set(True)
    bpy.context.view_layer.objects.active = sp[0]; bpy.ops.object.join()
    sq = bpy.context.active_object
    rem_s = sq.modifiers.new("SqV", 'REMESH'); rem_s.mode = 'VOXEL'; rem_s.voxel_size = 0.10
    sm_s = sq.modifiers.new("SqS", 'SMOOTH'); sm_s.factor = 0.42; sm_s.iterations = 5
    apply_all_modifiers(sq)

    bm_r = bmesh.new(); bm_r.from_mesh(sq.data); bvh_s = BVHTree.FromBMesh(bm_r)
    def snap_pts(pts_w, off=0.04):
        out = []
        for pw in pts_w:
            loc, nrm, _, _ = bvh_s.find_nearest(pw)
            pt = (loc + nrm.normalized() * off) if (loc is not None and nrm is not None and nrm.length > 1e-6) else pw
            if not out or (pt - out[-1]).length > 0.08: out.append(pt)
        return out
    for s_x in (-1.0, 1.0):
        eye_c = snap_pts(catmull_rom_chain([sw(s_x * 0.95, -4.15, 9.05), sw(s_x * 1.65, -3.75, 9.48), sw(s_x * 2.42, -2.95, 9.05)], 8))
        c_e = make_swept_tube(f"SqEye_{s_x}", eye_c, lambda u, th: (0.26 * (0.4 + 0.6 * math.sin(math.pi * u)) * math.cos(th), 0.26 * (0.4 + 0.6 * math.sin(math.pi * u)) * math.sin(th)), n_theta=16, end_dome=0.08)
        ensure_manifold(c_e); bool_op(sq, c_e, 'DIFFERENCE')
        sm_c = snap_pts(catmull_rom_chain([sw(0.0, -5.50, 7.65), sw(s_x * 0.55, -5.10, 7.45), sw(s_x * 1.15, -4.35, 7.65)], 6))
        c_m = make_swept_tube(f"SqSm_{s_x}", sm_c, lambda u, th: (0.17 * math.cos(th), 0.17 * math.sin(th)), n_theta=14, end_dome=0.06)
        ensure_manifold(c_m); bool_op(sq, c_m, 'DIFFERENCE')
    bm_r.free()

    rem_s2 = sq.modifiers.new("SqV2", 'REMESH'); rem_s2.mode = 'VOXEL'; rem_s2.voxel_size = 0.105
    sm_s2 = sq.modifiers.new("SqS2", 'SMOOTH'); sm_s2.factor = 0.14; sm_s2.iterations = 1
    apply_all_modifiers(sq); ensure_manifold(sq, check_single_island=True)

    bool_op(stump, sq, 'UNION')
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(37.0, -26.5, z_bot + 25.0))
    cl_z = bpy.context.active_object; cl_z.scale = (60.0, 60.0, 50.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(stump, cl_z, 'INTERSECT')
    ensure_manifold(stump, check_single_island=True)

    oh50, oh60 = overhang_stats(stump, z_bot)
    print(f"  [Cedar Stump Bowl + Netsuke Squirrel] OH50={oh50:.2f}% | OH60={oh60:.2f}%")
    assert oh50 <= 2.0 and oh60 <= 0.8
    _SQUIRREL_META["z_rim"] = z_rim; _SQUIRREL_META["z_sq_seat"] = z_sq_seat; _SQUIRREL_META["acorn_c"] = acorn_c.copy()
    return stump


# ---------------------------------------------------------------------------
# 4. PLATE 4: 3-TREE YOSE-UE ALGONQUIN MAPLE GROVE (3 SEPARATE POKA-YOKE TRUNKS!)
# ---------------------------------------------------------------------------
def get_grove_tree_chains(tree_idx):
    """Return `(roots, trunks_and_boughs, cradle_forks)` for Tree 0 (Elder), Tree 1 (Companion), or Tree 2 (Sapling)."""
    if tree_idx == 0:
        # Tree 1: Elder Dominant Maple at (-38.0, 21.0) -> carries Deck 2, Deck 5, Deck 7!
        roots = [
            ([Vector((-38.0, 21.0, 38.0)), Vector((-46.5, 22.0, 31.0)), Vector((-52.5, 23.0, 27.0))], [6.2, 4.1, 2.7]),
            ([Vector((-38.0, 21.0, 38.0)), Vector((-27.5, 16.5, 31.0)), Vector((-20.0, 14.0, 27.0))], [5.8, 3.9, 2.6]),
            ([Vector((-38.0, 21.0, 38.0)), Vector((-47.5, 29.0, 31.0)), Vector((-54.0, 34.5, 27.0))], [5.8, 3.8, 2.6]),
            ([Vector((-38.0, 21.0, 38.0)), Vector((-31.0, 30.0, 31.0)), Vector((-26.0, 35.5, 27.0))], [5.4, 3.6, 2.5]),
            ([Vector((-38.0, 21.0, 37.5)), Vector((-38.0, 17.5, 30.8)), Vector((-38.0, 14.5, 27.0))], [5.2, 3.5, 2.5]),
        ]
        boughs = [
            # Main Elder Trunk: graceful sinuous bonsai S-curve -> Deck 7 Crown Apex (-24.5, 20.5, 155.0)
            ([Vector((-38.0, 21.0, 25.0)), Vector((-44.5, 18.0, 55.0)), Vector((-39.5, 20.0, 86.0)),
              Vector((-29.5, 21.5, 118.0)), Vector((-24.5, 20.5, 151.0)), Vector((-24.5, 20.5, 155.8))],
             [12.2, 9.2, 7.0, 5.5, 4.45, 4.28]),
            # Mid-Left Bowed Bough -> Deck 2 (-57.5, 3.0, 91.0)
            ([Vector((-43.2, 18.5, 48.0)), Vector((-53.0, 11.0, 66.0)), Vector((-57.5, 3.0, 87.5)), Vector((-57.5, 3.0, 91.8))],
             [6.2, 5.0, 4.40, 4.28]),
            # Back-Left Bowed Bough -> Deck 5 (-53.0, 38.5, 121.0)
            ([Vector((-40.5, 19.6, 76.0)), Vector((-49.5, 28.5, 95.5)), Vector((-53.0, 38.5, 117.5)), Vector((-53.0, 38.5, 121.8))],
             [5.7, 4.8, 4.38, 4.28]),
        ]
        forks = [
            ([Vector((-53.0, 11.0, 68.0)), Vector((-62.0, 1.0, 90.0))], [3.8, 3.2]),
            ([Vector((-29.5, 21.5, 126.0)), Vector((-18.0, 23.2, 154.0))], [3.8, 3.2]),
        ]
        return roots, boughs, forks

    elif tree_idx == 1:
        # Tree 2: Companion Mid-Right Maple at (28.0, 20.0) across the creek -> carries Deck 3, Deck 4, Deck 6!
        roots = [
            ([Vector((28.0, 20.0, 36.5)), Vector((38.5, 14.5, 30.8)), Vector((46.0, 10.5, 27.0))], [5.4, 3.6, 2.5]),
            ([Vector((28.0, 20.0, 36.5)), Vector((18.5, 26.0, 30.8)), Vector((12.0, 31.0, 27.0))], [5.0, 3.5, 2.4]),
            ([Vector((28.0, 20.0, 36.5)), Vector((37.0, 28.5, 30.8)), Vector((44.5, 34.0, 27.0))], [5.0, 3.4, 2.4]),
            ([Vector((28.0, 20.0, 36.0)), Vector((24.0, 11.5, 30.5)), Vector((21.5,  6.5, 27.0))], [4.8, 3.3, 2.4]),
        ]
        boughs = [
            # Companion Main Trunk: sweeping S-curve bowing right-back then arching inward -> Deck 6 (30.5, 14.5, 135.0)
            ([Vector((28.0, 20.0, 25.0)), Vector((37.5, 24.0, 56.0)), Vector((34.5, 20.0, 86.0)),
              Vector((26.5, 16.5, 112.0)), Vector((30.5, 14.5, 131.0)), Vector((30.5, 14.5, 135.8))],
             [10.0, 7.8, 5.9, 5.1, 4.42, 4.28]),
            # Front-Right Bowed Bough -> Deck 3 (53.0, -13.0, 95.0)
            ([Vector((34.8, 22.8, 46.0)), Vector((45.5, 5.0, 70.0)), Vector((53.0, -13.0, 91.5)), Vector((53.0, -13.0, 95.8))],
             [5.7, 4.8, 4.40, 4.28]),
            # Back-Right Bowed Bough -> Deck 4 (56.0, 35.5, 111.0)
            ([Vector((36.5, 22.8, 64.0)), Vector((48.0, 30.0, 84.5)), Vector((56.0, 35.5, 107.5)), Vector((56.0, 35.5, 111.8))],
             [5.5, 4.7, 4.38, 4.28]),
        ]
        forks = [
            ([Vector((45.5, 5.0, 69.0)), Vector((56.5, -13.5, 94.0))], [3.7, 3.15]),
            ([Vector((26.5, 16.5, 114.0)), Vector((36.5, 13.0, 134.0))], [3.7, 3.15]),
        ]
        return roots, boughs, forks

    else:
        # Tree 3: Low Shoreline Sapling at (-25.5, -21.5) -> playful outward-leaning bow to Deck 1 (-28.5, -30.5, 69.5)!
        roots = [
            ([Vector((-25.5, -21.5, 34.5)), Vector((-33.5, -17.0, 30.2)), Vector((-39.5, -14.0, 27.0))], [4.5, 3.1, 2.3]),
            ([Vector((-25.5, -21.5, 34.5)), Vector((-17.5, -26.5, 30.2)), Vector((-12.0, -30.5, 27.0))], [4.4, 3.0, 2.3]),
            ([Vector((-25.5, -21.5, 34.5)), Vector((-31.0, -29.0, 30.2)), Vector((-35.5, -34.0, 27.0))], [4.2, 3.0, 2.3]),
            ([Vector((-25.5, -21.5, 34.5)), Vector((-18.5, -15.5, 30.2)), Vector((-14.5, -12.0, 27.0))], [4.2, 3.0, 2.3]),
        ]
        boughs = [
            ([Vector((-25.5, -21.5, 25.0)), Vector((-32.5, -25.0, 45.0)), Vector((-28.5, -30.5, 66.0)), Vector((-28.5, -30.5, 70.3))],
             [8.0, 5.8, 4.40, 4.28]),
        ]
        forks = [
            ([Vector((-32.5, -25.0, 47.5)), Vector((-35.5, -34.5, 68.5))], [3.6, 3.1]),
        ]
        return roots, boughs, forks


def build_grove_core_trunks():
    core_trunks, pre_tenon_list = [], []
    for t_idx, (t_name, _, _, _, _) in enumerate(TRUNK_STATIONS):
        roots, boughs, _ = get_grove_tree_chains(t_idx)
        mball = bpy.data.metaballs.new(f"CoreMb_{t_idx}"); mball.resolution = 0.50; mball.threshold = 0.60
        mo = bpy.data.objects.new(f"CoreMbO_{t_idx}", mball); bpy.context.collection.objects.link(mo)
        for c_pts, c_rads in (roots + boughs):
            for k in range(len(c_pts) - 1):
                p0, p1 = c_pts[k], c_pts[k + 1]
                if p1.z > p0.z and p0.z > 35.0:
                    deg = math.degrees(math.atan2(math.hypot(p1.x - p0.x, p1.y - p0.y), p1.z - p0.z))
                    assert deg <= 45.5, f"Steep {t_name} segment {p0} -> {p1}: {deg:.1f}° > 45.5°!"
            pts = catmull_rom_chain(c_pts, samples_per_seg=14)
            for i, p in enumerate(pts):
                t = i / float(max(1, len(pts) - 1)); sf = t * (len(c_rads) - 1); i0 = min(len(c_rads) - 2, int(sf)); fr = sf - i0
                el = mball.elements.new(type='BALL'); el.co = (p.x, p.y, p.z); el.radius = c_rads[i0] * (1.0 - fr) + c_rads[i0 + 1] * fr; el.stiffness = 2.2
        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action='DESELECT'); mo.select_set(True); bpy.context.view_layer.objects.active = mo
        bpy.ops.object.convert(target='MESH')
        tr = bpy.context.active_object; tr.name = f"core_{t_name}"
        sm = tr.modifiers.new("Sm", 'SMOOTH'); sm.factor = 0.42; sm.iterations = 3; apply_all_modifiers(tr)
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_TRUNK_BOT + 100.0))
        ku = bpy.context.active_object; ku.scale = (260.0, 260.0, 200.0); bpy.ops.object.transform_apply(scale=True)
        bool_op(tr, ku, 'INTERSECT')

        pre = tr.copy(); pre.data = tr.data.copy(); bpy.context.collection.objects.link(pre)
        for _, d_tidx, _, _, _, z_bot, sock_xy, _ in DECK_SPECS:
            if d_tidx == t_idx:
                bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=14.5, depth=18.0, location=(sock_xy.x, sock_xy.y, (z_bot - 4.50) + 9.0))
                bool_op(pre, bpy.context.active_object, 'DIFFERENCE')
        ensure_manifold(tr, check_single_island=True)
        core_trunks.append(tr); pre_tenon_list.append(pre)

    # Join all 3 core trunks & pre-tenons into unified BVH/cutters for canopy clearance!
    bpy.ops.object.select_all(action='DESELECT')
    for c in core_trunks: c.select_set(True)
    bpy.context.view_layer.objects.active = core_trunks[0]; bpy.ops.object.join()
    all_core = bpy.context.active_object; all_core.name = "all_core_trunks"

    bpy.ops.object.select_all(action='DESELECT')
    for p in pre_tenon_list: p.select_set(True)
    bpy.context.view_layer.objects.active = pre_tenon_list[0]; bpy.ops.object.join()
    all_pre = bpy.context.active_object; all_pre.name = "all_pre_tenons"
    return all_core, all_pre


def build_3_woodcarved_grove_trunks(canopy_shells_obj):
    """Build all 3 final furrowed-bark zero-support Algonquin maple grove trunks with Poka-Yoke base hex sockets!"""
    canopy_drop_cutter = make_swept_clearance_cutter(canopy_shells_obj, offset_mm=0.58, z_offsets=(0.0, 2.0, 4.2, 6.6, 9.5), voxel_size=0.36)
    final_trunks = []

    for t_idx, (t_name, base_xy, _, r_hex_sock, base_rot_deg) in enumerate(TRUNK_STATIONS):
        roots, boughs, forks = get_grove_tree_chains(t_idx)
        mball = bpy.data.metaballs.new(f"WoodMb_{t_idx}"); mball.resolution = 0.42; mball.threshold = 0.60
        mo = bpy.data.objects.new(f"WoodMbO_{t_idx}", mball); bpy.context.collection.objects.link(mo)
        spine_segs = []

        def add_chain(ctrl_pts, radii, samples=14, knuckle_amp=0.06):
            for k in range(len(ctrl_pts) - 1):
                p0, p1 = ctrl_pts[k], ctrl_pts[k + 1]
                if p1.z > p0.z and p0.z > 35.0:
                    deg = math.degrees(math.atan2(math.hypot(p1.x - p0.x, p1.y - p0.y), p1.z - p0.z))
                    assert deg <= 45.5, f"Steep woodcarved {t_name}: {deg:.1f}°!"
            pts = catmull_rom_chain(ctrl_pts, samples_per_seg=samples)
            for k in range(len(pts) - 1): spine_segs.append((pts[k], pts[k + 1]))
            for i, p in enumerate(pts):
                t = i / float(max(1, len(pts) - 1)); sf = t * (len(radii) - 1); i0 = min(len(radii) - 2, int(sf)); fr = sf - i0
                r = radii[i0] * (1.0 - fr) + radii[i0 + 1] * fr
                k_w = min(1.0, max(0.0, (p.z - 36.0) / 8.0))
                el = mball.elements.new(type='BALL'); el.co = (p.x, p.y, p.z)
                el.radius = r * (1.0 + k_w * knuckle_amp * math.sin(t * math.pi * 3.5)); el.stiffness = 2.2

        for rp, rr in roots: add_chain(rp, rr, samples=12, knuckle_amp=0.0)
        for bp, br in boughs: add_chain(bp, br, samples=14, knuckle_amp=0.06)
        for fp, fr in forks: add_chain(fp, fr, samples=10, knuckle_amp=0.03)

        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action='DESELECT'); mo.select_set(True); bpy.context.view_layer.objects.active = mo
        bpy.ops.object.convert(target='MESH')
        tr = bpy.context.active_object; tr.name = t_name
        sm = tr.modifiers.new("PreSm", 'SMOOTH'); sm.factor = 0.44; sm.iterations = 3; apply_all_modifiers(tr)

        kd = KDTree(len(spine_segs)); seg_tans = []
        for idx_k, (pa, pb) in enumerate(spine_segs):
            mid = 0.5 * (pa + pb); kd.insert(mid, idx_k)
            seg_tans.append(((pb - pa).normalized() if (pb - pa).length > 1e-6 else Vector((0, 0, 1)), mid))
        kd.balance()

        for v in tr.data.vertices:
            z_fade = min(1.0, max(0.0, (v.co.z - 29.0) / 6.0))
            oh_safe = min(1.0, max(0.0, (v.normal.z + 0.62) / 0.30))
            w_tot = z_fade * oh_safe
            if w_tot <= 0.0: continue
            _, idx_n, _ = kd.find(v.co); btan, bproj = seg_tans[idx_n]
            rv = v.co - bproj; rv -= btan * rv.dot(btan)
            ref = Vector((0, 1, 0)) if abs(btan.y) < 0.9 else Vector((1, 0, 0))
            u_ax = ref.cross(btan).normalized(); w_ax = btan.cross(u_ax).normalized()
            ang = math.atan2(rv.dot(w_ax), rv.dot(u_ax)); s_z = v.co.z * 0.105
            fl = 0.46 * math.sin(ang * 7.0 + s_z * 1.15) + 0.22 * math.cos(ang * 4.0 - s_z * 0.75)
            mc = 0.18 * noise.fractal(Vector((v.co.x * 0.09, v.co.y * 0.09, v.co.z * 0.05)), 1.7, 2.0, 2)
            v.co += v.normal * (w_tot * (fl + mc))
        tr.data.update()

        rb = tr.modifiers.new("VoxB", 'REMESH'); rb.mode = 'VOXEL'; rb.voxel_size = 0.34
        s2 = tr.modifiers.new("PolB", 'SMOOTH'); s2.factor = 0.24; s2.iterations = 2
        apply_all_modifiers(tr)

        bool_op(tr, canopy_drop_cutter, 'DIFFERENCE', delete_cutter=False)
        rc = tr.modifiers.new("FinW", 'REMESH'); rc.mode = 'VOXEL'; rc.voxel_size = 0.28
        apply_all_modifiers(tr)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_TRUNK_BOT + 100.0))
        ku = bpy.context.active_object; ku.scale = (260.0, 260.0, 200.0); bpy.ops.object.transform_apply(scale=True)
        bool_op(tr, ku, 'INTERSECT')

        # Spur-free vertical collars + clocked 6.35mm hex tenons for this tree's decks!
        for p_idx, (_, d_tidx, _, _, _, z_bot, sock_xy, _) in enumerate(DECK_SPECS):
            if d_tidx != t_idx: continue
            z_sh = z_bot - CLR_STRUCT_AXIAL
            riser = make_revolved_solid(f"Riser_{p_idx}", [(z_sh - 7.5, 0.0), (z_sh - 2.0, 4.55), (z_sh + 2.0, 4.55), (z_sh + 2.0, 0.0)], n_theta=48)
            riser.data.transform(Matrix.Translation((sock_xy.x, sock_xy.y, 0.0)))
            bool_op(tr, riser, 'UNION')
            bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=5.15, depth=14.0, location=(sock_xy.x, sock_xy.y, z_sh + 7.0))
            bool_op(tr, bpy.context.active_object, 'DIFFERENCE')
            bool_op(tr, make_hex_tenon(f"Tenon_{p_idx}", sock_xy, z_shoulder=z_sh, z_seat=z_bot, cyl_height=6.35, r_hex=3.85, tip_chamfer=0.75, rot_z=math.radians(p_idx * 15.0)), 'UNION')

        # Uniquely sized & clocked base Poka-Yoke hex socket!
        bool_op(tr, make_hex_socket_cutter(f"BaseHex_{t_idx}", base_xy, z_bed=Z_TRUNK_BOT, cyl_depth=5.40, r_hex=r_hex_sock, rot_z=math.radians(base_rot_deg), bed_chamfer=0.50), 'DIFFERENCE')
        ensure_manifold(tr, check_single_island=True)
        final_trunks.append(tr)

    m_cd = canopy_drop_cutter.data; bpy.data.objects.remove(canopy_drop_cutter, do_unlink=True); bpy.data.meshes.remove(m_cd, do_unlink=True)
    return final_trunks


# ---------------------------------------------------------------------------
# 5. PLATE 2: SMOOTH-WALL WOODLAND CREEK & LOG-STEP FLOOR LID (`soil_lid`)
# ---------------------------------------------------------------------------
def build_woodland_creek_floor_lid(creek_final, bridge_final, stump_final, grove_trunks_final):
    """Build earthy smooth-wall Woodland Creek Floor Lid with:
      - Diagonal sunken creek channel (`0.22 mm` slip fit for Plate 7 Blue Creek Ribbon)
      - 5 carved sawn-log stepping rounds leading across the woodland trail
      - 3 uniquely sized Poka-Yoke hex bosses + `0.20 mm` pockets for all 3 Grove Trunks
      - Tight `0.20 mm` pockets for the Arched Timber Footbridge & Hollowed Stump Squirrel!"""
    bm = bmesh.new()
    nx, ny = 84, 58
    hx, hy = 64.25, 42.55  # 0.45 mm slip fit inside Pot L1 shelf (64.70 x 43.00)!
    z_bot = Z_LID_BOT

    top_grid = []
    for iy in range(ny + 1):
        row = []
        y = -hy + 2.0 * hy * (iy / float(ny))
        for ix in range(nx + 1):
            x = -hx + 2.0 * hx * (ix / float(nx))
            # Soft woodland loam micro-relief + natural bank grading toward the diagonal creek!
            n_loam = (0.55 * noise.fractal(Vector((x * 0.055, y * 0.055, 1.3)), 1.8, 2.0, 2)
                      + 0.16 * noise.noise(Vector((x * 0.18, y * 0.18, 2.1))))
            d_ck = abs(y - creek_y(x))
            # Gentle sloped creek banks dropping softly toward the sunken creek bed (Z~26.2mm at creek edge!)
            creek_dip = -2.25 * math.exp(-((d_ck / 9.2) ** 2))
            z = 28.65 + n_loam + creek_dip

            # Root-cradling smooth grading around all 3 grove trunk stations -> zero shadow canyons!
            for _, t_xy, _, _, _ in TRUNK_STATIONS:
                d_t = math.hypot((x - t_xy.x) / 20.0, (y - t_xy.y) / 16.0)
                if d_t < 1.35:
                    w_t = 1.0 if d_t <= 0.85 else 0.5 * (1.0 + math.cos(math.pi * (d_t - 0.85) / 0.50))
                    z_cap = Z_TRUNK_BOT + 1.80 + 0.85 * max(0.0, 1.0 - d_t / 0.55)
                    if z > z_cap: z = z * (1.0 - w_t) + z_cap * w_t
            # Gentle grading around stump & squirrel clearing
            d_st = math.hypot((x - 36.5) / 18.0, (y + 26.5) / 14.0)
            if d_st < 1.35:
                w_s = 1.0 if d_st <= 0.88 else 0.5 * (1.0 + math.cos(math.pi * (d_st - 0.88) / 0.47))
                z_cap_s = Z_STUMP_BOT + 1.95
                if z > z_cap_s: z = z * (1.0 - w_s) + z_cap_s * w_s

            row.append(bm.verts.new((x, y, z)))
        top_grid.append(row)

    bot_grid = [[bm.verts.new((v.co.x, v.co.y, z_bot)) for v in row] for row in top_grid]
    for iy in range(ny):
        for ix in range(nx):
            bm.faces.new((top_grid[iy][ix], top_grid[iy][ix + 1], top_grid[iy + 1][ix + 1], top_grid[iy + 1][ix]))
            bm.faces.new((bot_grid[iy][ix], bot_grid[iy + 1][ix], bot_grid[iy + 1][ix + 1], bot_grid[iy][ix + 1]))
    for ix in range(nx):
        bm.faces.new((bot_grid[0][ix], bot_grid[0][ix + 1], top_grid[0][ix + 1], top_grid[0][ix]))
        bm.faces.new((bot_grid[ny][ix + 1], bot_grid[ny][ix], top_grid[ny][ix], top_grid[ny][ix + 1]))
    for iy in range(ny):
        bm.faces.new((bot_grid[iy + 1][0], bot_grid[iy][0], top_grid[iy][0], top_grid[iy + 1][0]))
        bm.faces.new((bot_grid[iy][nx], bot_grid[iy + 1][nx], top_grid[iy + 1][nx], top_grid[iy][nx]))

    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("soil_lid_m"); bm.to_mesh(m); bm.free()
    lid = bpy.data.objects.new("soil_lid", m); bpy.context.collection.objects.link(lid)
    ensure_manifold(lid, check_single_island=True)

    # Trim cleanly to Pot L1 chamfered rectangular shelf (`64.25 x 42.55 mm` -> 0.45mm fuzzy-safe slip fit!)
    trim_s = make_lofted_rings("LidTrim", [chamf_rect_ring(64.25, 42.55, 4.0, z_bot, subdiv=6), chamf_rect_ring(64.35, 42.65, 4.0, 44.0, subdiv=6)])
    bool_op(lid, trim_s, 'INTERSECT')

    # Union 5 carved sawn-log woodland stepping rounds along the forest trail leading to the Footbridge & Stump!
    for r_idx, (rx_s, ry_s, rad_s) in enumerate([
        (-48.5, -24.5, 4.6), (-36.5, -31.0, 4.3), (-5.5, -24.5, 4.7), (16.5, -22.5, 4.2), (16.5, 23.0, 4.5),
    ]):
        z_top_r = 29.25 - 0.15 * (r_idx % 2)
        rnd = make_revolved_solid(f"StepRound_{r_idx}", [
            (z_bot + 1.0, 0.0), (z_bot + 1.0, rad_s + 0.3), (z_top_r - 0.5, rad_s), (z_top_r, rad_s - 0.45), (z_top_r, 0.0)
        ], n_theta=22)
        rnd.data.transform(Matrix.Translation((rx_s, ry_s, 0.0)))
        bool_op(lid, rnd, 'UNION')

    # Subtract Rear Poka-Yoke Key Notch (`+0.35 mm` clearance around `PotRearKeyLug`!)
    kn = make_lofted_rings("LidRearKeyNotch", [chamf_rect_ring(6.40, 2.75, 1.2, z_bot - 0.50, subdiv=2), chamf_rect_ring(5.95, 2.75, 1.2, 26.50, subdiv=2)])
    kn.data.transform(Matrix.Translation((0.0, 43.00, 0.0)))
    bool_op(lid, kn, 'DIFFERENCE')

    # Cut tight `0.22 mm` drop-in channel directly from `creek_ribbon`!
    crk_cut = make_swept_clearance_cutter(creek_final, offset_mm=0.22, z_offsets=(-0.15, 0.00, 0.80, 1.80, 3.20, 5.20, 8.00), voxel_size=0.22)
    bool_op(lid, crk_cut, 'DIFFERENCE')

    # Cut tight `0.20 mm` drop-in pockets from `timber_bridge`, `stump_squirrel`, and all 3 final fluted grove trunks!
    brg_cut = make_swept_clearance_cutter(bridge_final, offset_mm=0.20, z_offsets=(-0.15, 0.00, 0.70, 1.50, 2.60, 4.20, 6.50), voxel_size=0.22)
    bool_op(lid, brg_cut, 'DIFFERENCE')

    stm_cut = make_swept_clearance_cutter(stump_final, offset_mm=0.20, z_offsets=(-0.15, 0.00, 0.70, 1.50, 2.60, 4.20, 6.50, 9.00), voxel_size=0.22)
    bool_op(lid, stm_cut, 'DIFFERENCE')

    for t_idx, (tr_obj, (_, base_xy, r_boss, _, base_rot_deg)) in enumerate(zip(grove_trunks_final, TRUNK_STATIONS)):
        tr_cut = make_swept_clearance_cutter(tr_obj, offset_mm=0.20, z_offsets=(-0.15, 0.00, 0.70, 1.50, 2.60, 4.00, 6.00, 8.50), voxel_size=0.22)
        bool_op(lid, tr_cut, 'DIFFERENCE')
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r_boss + 2.4, depth=14.0, location=(base_xy.x, base_xy.y, (Z_TRUNK_BOT - 0.15) + 7.0))
        bool_op(lid, bpy.context.active_object, 'DIFFERENCE')
        boss = make_revolved_solid(f"LidBoss_{t_idx}", [
            (Z_TRUNK_BOT - 2.40, 0.00), (Z_TRUNK_BOT - 2.40, r_boss),
            (Z_TRUNK_BOT + 4.20, r_boss), (Z_TRUNK_BOT + 4.80, r_boss - 0.60), (Z_TRUNK_BOT + 4.80, 0.00),
        ], n_theta=6)
        boss.data.transform(Matrix.Translation((base_xy.x, base_xy.y, 0.0)) @ Matrix.Rotation(math.radians(base_rot_deg), 4, 'Z'))
        bool_op(lid, boss, 'UNION')

    _, vol = ensure_manifold(lid, check_single_island=True)
    assert vol > 28000.0, f"soil_lid volume unexpectedly small ({vol:.1f} mm³)!"
    return lid


# ---------------------------------------------------------------------------
# 6. LOCKED 4 AUTUMN TOKENS (25x EACH = 100 UNIVERSAL 3-RIB REUSABLE TOKENS!)
# ---------------------------------------------------------------------------
def make_universal_3rib_peg(name="Universal3RibPeg"):
    bm = bmesh.new(); n_th = 64
    spec = [(0.65, 2.28, 0.0), (0.90, 2.28, 0.0), (1.34, 1.98, 0.0), (1.85, 1.56, 0.0), (2.25, 1.56, 0.0), (2.65, 1.56, 0.110), (4.95, 1.56, 0.110), (5.22, 1.53, 0.025), (5.60, 1.18, 0.0)]
    rings = [[bm.verts.new((0.0, 0.0, 0.65))]]
    for zp, rb, la in spec:
        rings.append([bm.verts.new(((rb + la * ((0.5 + 0.5 * math.cos(3.0 * (2.0 * math.pi * i / n_th))) ** 1.6)) * math.cos(2.0 * math.pi * i / n_th),
                                    (rb + la * ((0.5 + 0.5 * math.cos(3.0 * (2.0 * math.pi * i / n_th))) ** 1.6)) * math.sin(2.0 * math.pi * i / n_th), zp)) for i in range(n_th)])
    rings.append([bm.verts.new((0.0, 0.0, 5.60))])
    for k in range(len(rings) - 1):
        r1, r2 = rings[k], rings[k + 1]
        if len(r1) == 1:
            for i in range(n_th): bm.faces.new((r1[0], r2[(i + 1) % n_th], r2[i]))
        elif len(r2) == 1:
            for i in range(n_th): bm.faces.new((r1[i], r1[(i + 1) % n_th], r2[0]))
        else:
            for i in range(n_th): bm.faces.new((r1[i], r1[(i + 1) % n_th], r2[(i + 1) % n_th], r2[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    ensure_manifold(o, check_single_island=True); return o


def build_polar_token_with_peg(name, outer_r_fn, front_z_relief_fn, n_th=144):
    bm = bmesh.new(); rings = [[bm.verts.new((0.0, 0.0, 0.00))]]
    for u in [0.16, 0.28, 0.42, 0.58, 0.74, 0.90, 1.00]:
        ring = []
        for it in range(n_th):
            th = 2.0 * math.pi * it / n_th; rm = outer_r_fn(th); r = u * rm
            zf = 0.00 if (u >= 0.94 or u <= 0.18) else front_z_relief_fn(r, th, rm)
            ring.append(bm.verts.new((r * math.cos(th), r * math.sin(th), zf)))
        rings.append(ring)
    for u_scale, zb in [(1.00, 0.42), (0.90, 0.74), (0.66, 1.00), (0.42, 1.20)]:
        rings.append([bm.verts.new(((2.02 + u_scale * (outer_r_fn(2.0 * math.pi * it / n_th) - 2.02)) * math.cos(2.0 * math.pi * it / n_th),
                                    (2.02 + u_scale * (outer_r_fn(2.0 * math.pi * it / n_th) - 2.02)) * math.sin(2.0 * math.pi * it / n_th), zb)) for it in range(n_th)])
    for zp, rb, la in [(1.34, 1.98, 0.0), (1.85, 1.56, 0.0), (2.25, 1.56, 0.0), (2.65, 1.56, 0.110), (4.95, 1.56, 0.110), (5.22, 1.53, 0.025), (5.60, 1.18, 0.0)]:
        rings.append([bm.verts.new(((rb + la * ((0.5 + 0.5 * math.cos(3.0 * (2.0 * math.pi * it / n_th))) ** 1.6)) * math.cos(2.0 * math.pi * it / n_th),
                                    (rb + la * ((0.5 + 0.5 * math.cos(3.0 * (2.0 * math.pi * it / n_th))) ** 1.6)) * math.sin(2.0 * math.pi * it / n_th), zp)) for it in range(n_th)])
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
    m = bpy.data.meshes.new(f"{name}_m"); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    ensure_manifold(o, check_single_island=True); return o


def build_extruded_leaf_with_peg(name, poly_ccw, vein_segments, shift_xy=(0.0, 0.0)):
    sx_off, sy_off = shift_xy
    poly = [(x - sx_off, y - sy_off) for x, y in poly_ccw]; n = len(poly)
    bm = bmesh.new()
    r0 = [bm.verts.new((x, y, 0.00)) for x, y in poly]; r1 = [bm.verts.new((x, y, 0.90)) for x, y in poly]
    for i in range(n): in_ = (i + 1) % n; bm.faces.new((r0[i], r0[in_], r1[in_], r1[i]))
    for i0, i1, i2 in tessellate_polygon([[Vector((x, y, 0.0)) for x, y in poly]]):
        p0, p1, p2 = poly[i0], poly[i1], poly[i2]
        if (p1[0] - p0[0]) * (p2[1] - p0[1]) - (p1[1] - p0[1]) * (p2[0] - p0[0]) > 0.0:
            bm.faces.new((r0[i0], r0[i2], r0[i1])); bm.faces.new((r1[i0], r1[i1], r1[i2]))
        else:
            bm.faces.new((r0[i0], r0[i1], r0[i2])); bm.faces.new((r1[i0], r1[i2], r1[i1]))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_b"); bm.to_mesh(m); bm.free()
    leaf = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(leaf)
    ensure_manifold(leaf, check_single_island=True)

    for (x0, y0), (x1, y1), vw in vein_segments:
        p0 = Vector((x0 - sx_off, y0 - sy_off, 0.0)); p1 = Vector((x1 - sx_off, y1 - sy_off, 0.0))
        seg = p1 - p0
        if seg.length < 0.2: continue
        t_v = seg.normalized(); n_v = Vector((-t_v.y, t_v.x, 0.0)); hw = vw * 0.5
        bm_v = bmesh.new()
        va = [bm_v.verts.new(p0 - n_v * hw + Vector((0, 0, -0.25))), bm_v.verts.new(p0 + n_v * hw + Vector((0, 0, -0.25))), bm_v.verts.new(p0 + Vector((0, 0, 0.34)))]
        vb = [bm_v.verts.new(p1 - n_v * hw + Vector((0, 0, -0.25))), bm_v.verts.new(p1 + n_v * hw + Vector((0, 0, -0.25))), bm_v.verts.new(p1 + Vector((0, 0, 0.34)))]
        for k in range(3): kn = (k + 1) % 3; bm_v.faces.new((va[k], va[kn], vb[kn], vb[k]))
        bm_v.faces.new((va[0], va[2], va[1])); bm_v.faces.new((vb[0], vb[1], vb[2]))
        bmesh.ops.triangulate(bm_v, faces=bm_v.faces); bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
        mv = bpy.data.meshes.new("VC"); bm_v.to_mesh(mv); bm_v.free()
        vo = bpy.data.objects.new("VC", mv); bpy.context.collection.objects.link(vo)
        bool_op(leaf, vo, 'DIFFERENCE')

    bool_op(leaf, make_universal_3rib_peg(f"{name}_Peg"), 'UNION')
    ensure_manifold(leaf, check_single_island=True); return leaf


def build_4_locked_autumn_tokens():
    half_maple = [(0.00, -5.10), (0.42, -5.00), (0.46, -3.15), (2.35, -3.40), (3.30, -2.45), (2.55, -1.55), (4.95, -1.25), (4.35, -0.38), (5.40, 0.88), (3.95, 1.18), (4.22, 2.15), (2.10, 1.75), (2.68, 3.42), (1.60, 3.70), (0.00, 5.55)]
    poly_maple = list(half_maple) + [(-x, y) for x, y in reversed(half_maple[1:-1])]
    veins_maple = [((0.0, -2.6), (0.0, 4.4), 0.56), ((0.0, -2.3), (-4.2, 0.7), 0.50), ((0.0, -2.3), (4.2, 0.7), 0.50), ((0.0, -2.4), (-2.5, -2.2), 0.44), ((0.0, -2.4), (2.5, -2.2), 0.44)]
    tok_sugar = build_extruded_leaf_with_peg("token_sugar_maple", poly_maple, veins_maple, shift_xy=(0.0, 0.25))

    def r_red7(th):
        a = th - math.pi * 0.5; r = 1.95
        for la, ll in zip([0.0, 0.75, -0.75, 1.48, -1.48, 2.22, -2.22], [5.55, 5.10, 5.10, 4.60, 4.60, 3.25, 3.25]):
            da = math.atan2(math.sin(a - la), math.cos(a - la)); r = max(r, 1.95 + (ll - 1.95) * math.exp(-((da / 0.27) ** 2)))
        return r
    def z_red7(r, th, rm):
        a = th - math.pi * 0.5
        vein = max(math.exp(-((math.atan2(math.sin(a - la), math.cos(a - la)) / 0.08) ** 2)) for la in [0.0, 0.75, -0.75, 1.48, -1.48, 2.22, -2.22])
        return min(0.42, 0.36 * vein * math.sin(math.pi * min(1.0, r / max(1.0, rm))) + 0.22 * math.exp(-(((r - 1.35) / 0.42) ** 2)))
    tok_red7 = build_polar_token_with_peg("token_red_maple", r_red7, z_red7, n_th=144)

    y_piv = -3.10; n_arc = 44; poly_gk = [(0.0, -4.45), (0.42, -4.38), (0.48, y_piv)]
    for k in range(n_arc + 1):
        u = k / float(n_arc); ang = math.radians(60.0 - 120.0 * u)
        r = 6.50 * (1.0 - 0.16 * math.exp(-(((u - 0.50) / 0.065) ** 2))) * (1.0 + 0.028 * math.sin(10.0 * math.pi * u))
        poly_gk.append((r * math.sin(ang), y_piv + r * math.cos(ang)))
    poly_gk.extend([(-0.48, y_piv), (-0.42, -4.38)])
    veins_gk = [((0.0, y_piv + 0.35), ((5.3 if kp != 0 else 4.3) * math.sin(math.radians(kp * 16.0)), y_piv + (5.3 if kp != 0 else 4.3) * math.cos(math.radians(kp * 16.0))), 0.42) for kp in range(-3, 4)]
    tok_ginkgo = build_extruded_leaf_with_peg("token_ginkgo_fan", poly_gk, veins_gk, shift_xy=(0.0, 0.35))

    # 4. Serrated Algonquin Paper Birch Leaf (broad-ovate serrated woodland leaf with crisp chevron veins!)
    birch_r = [(0.0, -4.95), (0.45, -4.85), (0.45, -3.95)]
    for k in range(8):
        f = k / 7.0
        y_m = -3.70 + 8.35 * f
        w_env = 4.95 * (math.sin(math.pi * (0.16 + 0.82 * f)) ** 0.82) * (1.0 - 0.18 * f)
        birch_r.append((w_env, y_m))
        if k < 7:
            birch_r.append((w_env * 0.86, y_m + 0.45))
    birch_r.append((0.0, 5.45))
    poly_birch = list(birch_r) + [(-x, y) for x, y in reversed(birch_r[1:-1])]
    veins_birch = [
        ((0.0, -4.2), (0.0, 4.4), 0.56),
        ((0.0, -2.5), ( 3.1, -1.2), 0.36), ((0.0, -2.5), (-3.1, -1.2), 0.36),
        ((0.0, -0.7), ( 3.6,  0.9), 0.38), ((0.0, -0.7), (-3.6,  0.9), 0.38),
        ((0.0,  1.1), ( 2.8,  2.7), 0.34), ((0.0,  1.1), (-2.8,  2.7), 0.34),
        ((0.0,  2.7), ( 1.5,  3.9), 0.30), ((0.0,  2.7), (-1.5,  3.9), 0.30),
    ]
    tok_birch = build_extruded_leaf_with_peg("token_paper_birch", poly_birch, veins_birch, shift_xy=(0.0, 0.0))

    for tk in (tok_sugar, tok_red7, tok_ginkgo, tok_birch):
        oh50, oh60 = overhang_stats(tk, 0.0)
        print(f"  [Token {tk.name:18s}] OH50={oh50:.2f}% OH60={oh60:.2f}%")
        assert oh50 <= 0.5 and oh60 <= 0.5
    return tok_sugar, tok_red7, tok_ginkgo, tok_birch


# ---------------------------------------------------------------------------
# 7. PLATE 5: 7 SLEEK HORIZONTALLY LAYERED PAGODA MAPLE-BOUGH DECKS (100/100 EASY!)
# ---------------------------------------------------------------------------
def orient_matrix_sky_aligned(pos, normal, spin=0.0):
    z_axis = normal.normalized()
    sky_proj = Vector((0.0, 0.0, 1.0)) - z_axis * z_axis.z
    if sky_proj.length > 1e-4:
        y_axis = sky_proj.normalized(); x_axis = y_axis.cross(z_axis).normalized()
    else:
        x_axis = Vector((1.0, 0.0, 0.0)); y_axis = z_axis.cross(x_axis).normalized()
    rot_base = Matrix(((x_axis.x, y_axis.x, z_axis.x, 0), (x_axis.y, y_axis.y, z_axis.y, 0), (x_axis.z, y_axis.z, z_axis.z, 0), (0, 0, 0, 1)))
    return Matrix.Translation(pos) @ rot_base @ Matrix.Rotation(spin, 4, 'Z')


def make_bud_calyx_crown_mesh():
    bm = bmesh.new(); n_th = 48; rings = []
    for z_s, r_base, lobe_amp in [(-1.90, 0.00, 0.0), (-1.90, 3.85, 0.0), (-0.25, 2.95, 0.20), (0.20, 2.50, 0.38), (0.50, 2.08, 0.28), (0.55, 0.00, 0.0)]:
        if r_base <= 0.0: rings.append([bm.verts.new((0.0, 0.0, z_s))])
        else:
            rings.append([bm.verts.new(((r_base + lobe_amp * ((0.5 + 0.5 * math.cos(3.0 * (2 * math.pi * i / n_th))) ** 1.4)) * math.cos(2 * math.pi * i / n_th),
                                        (r_base + lobe_amp * ((0.5 + 0.5 * math.cos(3.0 * (2 * math.pi * i / n_th))) ** 1.4)) * math.sin(2 * math.pi * i / n_th),
                                        z_s + (0.12 * math.cos(3.0 * (2 * math.pi * i / n_th)) if z_s > 0.1 else 0.0))) for i in range(n_th)])
    for idx in range(len(rings) - 1):
        r1, r2 = rings[idx], rings[idx + 1]
        if len(r1) == 1:
            for i in range(n_th): bm.faces.new((r1[0], r2[(i + 1) % n_th], r2[i]))
        elif len(r2) == 1:
            for i in range(n_th): bm.faces.new((r1[i], r1[(i + 1) % n_th], r2[0]))
        else:
            for i in range(n_th): bm.faces.new((r1[i], r1[(i + 1) % n_th], r2[(i + 1) % n_th], r2[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("BudCalyxProto"); bm.to_mesh(m); bm.free(); return m


def make_angle_compensated_socket_cutter_mesh(nominal_clr, cos_theta):
    sin2 = max(0.0, 1.0 - cos_theta * cos_theta)
    r_bore = R_RIB_MAX + max(0.018, nominal_clr - 0.014 * sin2)
    r_mouth = max(1.98, r_bore + 0.24)
    crown_peak = 0.16 * sin2
    def bore_xy(r, th, z):
        if -3.6 <= z <= 0.85 and r < 2.4:
            return r * math.cos(th), (r + crown_peak * (max(0.0, math.sin(th)) ** 3)) * math.sin(th)
        return r * math.cos(th), r * math.sin(th)
    prof = [(-4.25, 0.0), (-3.55, r_bore), (-0.10, r_bore), (0.25, r_mouth), (1.35, r_mouth + 0.04), (1.50, 4.35), (1.88, 6.35), (6.20, 7.20), (6.20, 0.0)]
    obj = make_revolved_solid("SocketCutterAng", prof, n_theta=64, xy_func=bore_xy)
    m = obj.data.copy(); bpy.data.objects.remove(obj, do_unlink=True); return m


def build_sleek_pagoda_maple_deck_mesh(name, center, rx, ry, h_deck, rot_deg, z_bot, sock_xy, seed):
    """Build ONE sleek, horizontally layered 2-tier scalloped Pagoda Maple-Bough Deck —
    dramatically flatter & more architectural than Sakura's round clouds while holding full 3.55mm bores
    across BOTH the wide outer scalloped shingle balcony AND the stepped upper pagoda crown!"""
    ca, sa = math.cos(math.radians(rot_deg)), math.sin(math.radians(rot_deg))
    n_th = 84

    def make_shingle_layer(l_name, cx, cy, z0, sx, sy, h_lay, n_lobes, phase, is_lower=True):
        # Crisp architectural horizontal pagoda eave with thick solid plateau out to r_sc=0.94 ->
        # full 3.55mm deep bores + >=2.4mm bottom lip all the way across the outer scalloped maple balcony!
        if is_lower:
            z_levels = [
                (0.00, 0.78),
                (0.20, 0.94),
                (0.44, 1.00),  # Wide razor-crisp horizontal maple bough eave!
                (0.72, 0.99),
                (0.88, 0.95),  # Broad flat-ish upper maple shingle shelf for outer token ring!
                (0.97, 0.85),
                (1.00, 0.55),
            ]
        else:
            z_levels = [
                (0.00, 0.96),
                (0.30, 1.00),
                (0.65, 0.94),
                (0.88, 0.76),
                (1.00, 0.36),
            ]
        rings = []
        for uz, r_sc in z_levels:
            rg = []
            for i in range(n_th):
                th = 2.0 * math.pi * i / n_th
                # Distinct scalloped maple-fan rim lobes + organic asymmetry (NOT smooth oval!)
                lobe = (1.0 + 0.095 * math.sin(n_lobes * th + phase)
                        + 0.038 * math.cos(2.0 * n_lobes * th - phase)
                        + 0.030 * math.sin(th + seed))
                lx = math.cos(th) * sx * r_sc * lobe
                ly = math.sin(th) * sy * r_sc * lobe
                # Subtle maple-shingle rim wave
                zw = z0 + uz * h_lay + 0.30 * math.sin(n_lobes * th + phase) * (0.20 + 0.80 * uz)
                rg.append((cx + lx * ca - ly * sa, cy + lx * sa + ly * ca, zw))
            rings.append(rg)
        return make_lofted_rings(l_name, rings)

    # Lower primary wide scalloped maple shingle tier (`z_bot + 1.85 .. z_bot + 11.1 mm` -> full-depth outer balcony!)
    d1 = make_shingle_layer(f"{name}_L1", center.x, center.y, z_bot + 1.85, rx, ry, h_deck * 0.78, n_lobes=7, phase=seed * 1.2, is_lower=True)

    # Upper sleek stepped pagoda crown tier (`+2.6mm` crisp architectural step with ZERO cliff exclusion moat!)
    off_x, off_y = -0.04 * rx, 0.03 * ry
    ux, uy = center.x + off_x * ca - off_y * sa, center.y + off_x * sa + off_y * ca
    d2 = make_shingle_layer(f"{name}_L2", ux, uy, z_bot + 1.85 + h_deck * 0.70, rx * 0.74, ry * 0.72, h_deck * 0.36, n_lobes=6, phase=seed * 1.8 + 0.9, is_lower=False)

    # Reinforced hub bridge cushion over `sock_xy` so the 6.90 mm blind hex socket has >= 3.2 mm solid crown roof!
    hub_c = make_revolved_solid(f"{name}_HubCush", [
        (z_bot + 1.80, 0.0), (z_bot + 1.80, 12.2), (z_bot + 7.40, 12.6), (z_bot + 10.80, 8.5), (z_bot + 11.50, 0.0)
    ], n_theta=48)
    hub_c.data.transform(Matrix.Translation((sock_xy.x, sock_xy.y, 0.0)))

    bool_op(d1, d2, 'UNION')
    bool_op(d1, hub_c, 'UNION')

    # Clean organic maple-foliage micro-texture via voxel remesh (keeps sleek horizontal tiers razor-clear!)
    r1 = d1.modifiers.new("V1", 'REMESH'); r1.mode = 'VOXEL'; r1.voxel_size = 0.36
    s1 = d1.modifiers.new("S1", 'SMOOTH'); s1.factor = 0.30; s1.iterations = 2
    apply_all_modifiers(d1)
    for v in d1.data.vertices:
        if v.co.z > z_bot + 2.4:
            tuft = 0.32 * (0.60 - abs(noise.noise(v.co * 0.24))) + 0.14 * (0.50 - abs(noise.noise(v.co * 0.52)))
            v.co += v.normal * tuft
    d1.data.update()
    r2 = d1.modifiers.new("V2", 'REMESH'); r2.mode = 'VOXEL'; r2.voxel_size = 0.34
    s2 = d1.modifiers.new("S2", 'SMOOTH'); s2.factor = 0.18; s2.iterations = 1
    apply_all_modifiers(d1)
    d1.name = name
    return d1


def build_pagoda_canopy_and_mounts(all_core_trunks, all_pre_tenons):
    random.seed(91)
    deck_objs, deck_shell_objs, deck_bvhs, deck_bms = [], [], [], []

    tr_clr = make_inflated_cutter(all_pre_tenons, offset_mm=0.45, voxel_size=0.35)
    m_pre = all_pre_tenons.data; bpy.data.objects.remove(all_pre_tenons, do_unlink=True); bpy.data.meshes.remove(m_pre, do_unlink=True)

    bm_trunk = bmesh.new(); bm_trunk.from_mesh(all_core_trunks.data); trunk_bvh = BVHTree.FromBMesh(bm_trunk)
    calyx_mesh_proto = make_bud_calyx_crown_mesh()
    cutter_bins = {b_i: make_angle_compensated_socket_cutter_mesh(CLR_FLOWER_RAD, cos_v) for b_i, cos_v in enumerate((0.96, 0.84, 0.66, 0.44))}
    golden_ang = 2.39996323
    ray_d1 = Vector((0.9510565, 0.2123456, 0.2245139)).normalized()
    ray_d2 = Vector((-0.3141593, 0.8819213, 0.3512345)).normalized()
    ray_d3 = Vector((0.1736482, -0.4694716, 0.8656789)).normalized()

    def ray_parity(bvh, pt, d):
        hits, cur = 0, pt
        for _ in range(16):
            loc, _, _, _ = bvh.ray_cast(cur, d)
            if loc is None: break
            hits += 1; cur = loc + d * 0.015
        return (hits & 1) == 1

    def is_inside_solid_bvh(bvh, pt):
        p1 = ray_parity(bvh, pt, ray_d1); p2 = ray_parity(bvh, pt, ray_d2)
        return p1 if p1 == p2 else ray_parity(bvh, pt, ray_d3)

    # Pass 1: Build all 7 sleek horizontally layered Pagoda Maple Decks + grounded Z=z_bot hubs + 1..7 ID pips!
    for pad_idx, (p_name, t_idx, center, (rx, ry, h_deck), rot_deg, z_bot, sock_xy, n_buds) in enumerate(DECK_SPECS):
        pad = build_sleek_pagoda_maple_deck_mesh(p_name, center, rx, ry, h_deck, rot_deg, z_bot, sock_xy, seed=pad_idx + 1)
        bool_op(pad, tr_clr, 'DIFFERENCE', delete_cutter=False)

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(center.x, center.y, (z_bot + 1.80) + 30.0))
        lobe_floor = bpy.context.active_object; lobe_floor.scale = (120.0, 100.0, 60.0); bpy.ops.object.transform_apply(location=True, scale=True)
        bool_op(pad, lobe_floor, 'INTERSECT')

        hub = make_revolved_solid(f"DeckHub_{pad_idx}", [(z_bot - 1.20, 0.0), (z_bot - 1.20, 5.45), (z_bot + 0.25, 5.45), (z_bot + 2.40, 8.80), (z_bot + 4.20, 0.0)], n_theta=64)
        hub.data.transform(Matrix.Translation((sock_xy.x, sock_xy.y, 0.0)))
        bool_op(pad, hub, 'UNION')

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(center.x, center.y, z_bot + 35.0))
        z_clip = bpy.context.active_object; z_clip.scale = (125.0, 105.0, 70.0); bpy.ops.object.transform_apply(location=True, scale=True)
        bool_op(pad, z_clip, 'INTERSECT')
        ensure_manifold(pad, check_single_island=True)

        sh_cp = bpy.data.objects.new(f"DeckShell_{pad_idx}", pad.data.copy()); bpy.context.collection.objects.link(sh_cp); deck_shell_objs.append(sh_cp)

        bool_op(pad, make_hex_socket_cutter(f"DeckHex_{pad_idx}", sock_xy, z_bed=z_bot, cyl_depth=6.90, r_hex=4.02, rot_z=math.radians(pad_idx * 15.0), bed_chamfer=0.40), 'DIFFERENCE')

        for d_i in range(pad_idx + 1):
            ang_id = math.radians(-114.0 + d_i * 38.0)
            pip = make_revolved_solid(f"HubID_{pad_idx}_{d_i}", [(z_bot - 0.25, 0.0), (z_bot - 0.25, 0.44), (z_bot + 0.42, 0.16), (z_bot + 0.42, 0.0)], n_theta=18)
            pip.data.transform(Matrix.Translation((sock_xy.x + 4.78 * math.cos(ang_id), sock_xy.y + 4.78 * math.sin(ang_id), 0.0)))
            bool_op(pad, pip, 'DIFFERENCE')

        ensure_manifold(pad, check_single_island=True)
        bm_p = bmesh.new(); bm_p.from_mesh(pad.data)
        deck_objs.append(pad); deck_bms.append(bm_p); deck_bvhs.append(BVHTree.FromBMesh(bm_p))

    # Open-Sky Roof Overlap Audit (`<= 7.0%`)
    open_sky_log = {}
    for i_aud in range(len(DECK_SPECS)):
        nm_a, _, c_a, _, _, _, _, _ = DECK_SPECS[i_aud]
        tot_top, shaded_top = 0, 0
        for ix in range(-105, 105, 2):
            for iy in range(-75, 85, 2):
                hi, _, _, _ = deck_bvhs[i_aud].ray_cast(Vector((ix, iy, c_a.z + 24.0)), Vector((0.0, 0.0, -1.0)), 36.0)
                if hi is not None:
                    tot_top += 1
                    if any(deck_bvhs[j_aud].ray_cast(hi + Vector((0.0, 0.0, 0.5)), Vector((0.0, 0.0, 1.0)), 115.0)[0] is not None for j_aud in range(i_aud + 1, len(DECK_SPECS))):
                        shaded_top += 1
        pct_roof = 100.0 * shaded_top / max(1, tot_top)
        open_sky_log[nm_a] = round(pct_roof, 1)
        print(f"  [Open-Sky Audit] {nm_a:22s}: {pct_roof:4.1f}% XY roof overlap (<= 7.0% target)")
        assert pct_roof <= 7.0, f"{nm_a} XY roof overlap too high ({pct_roof:.1f}% > 7.0%)!"

    def petal_dist(sa, sb): return ((sa[0] + sa[1] * Z_TOKEN_FRONT_OFFSET) - (sb[0] + sb[1] * Z_TOKEN_FRONT_OFFSET)).length
    def site_ok_pair(sa, sb, min_pet=11.35, min_base=9.05): return (sa[0] - sb[0]).length >= min_base and petal_dist(sa, sb) >= min_pet

    # Pass 2: True 3D Two-Finger Pinch Cylinder (`Ø31mm` EASY / `Ø27mm` GOOD) + `+Z` overhead filter -> 0 Difficult!
    all_mounts = []; easy_count = 0; good_count = 0
    for pad_idx, (p_name, _, center, (rx, ry, h_deck), rot_deg, z_bot, sock_xy, n_buds) in enumerate(DECK_SPECS):
        pad = deck_objs[pad_idx]; bvh_pad = deck_bvhs[pad_idx]
        strict_sites, fallback_sites = [], []
        other_ids = [o_i for o_i in range(len(DECK_SPECS)) if o_i != pad_idx]
        verts = pad.data.vertices
        for idx_v in range(0, len(verts), 2):
            v = verts[idx_v]; pos = v.co.copy()
            # Sleek pagoda decks: sockets sit gracefully on the upper sky-facing shingle shelves (`z >= z_bot + 7.2 mm`)!
            if pos.z < z_bot + 7.00: continue
            if v.normal.z < 0.50: continue
            ux_n = (pos.x - center.x) / rx; uy_n = (pos.y - center.y) / ry
            r_dome = math.hypot(ux_n, uy_n)
            if r_dome > 1.04: continue
            # Gently fanned skyward normal (0°..48° tilt -> effortless top-down insertion & gleaming leaf faces!)
            macro_n = Vector((ux_n * 0.68, uy_n * 0.68, max(0.68, 1.05 - 0.36 * r_dome))).normalized()
            n_sock = (macro_n * 0.86 + v.normal * 0.14).normalized()
            if n_sock.z < 0.58: continue

            ray_o = pos + n_sock * 2.5
            if trunk_bvh.ray_cast(ray_o, n_sock, 85.0)[0] is not None: continue
            if any(deck_bvhs[o_i].ray_cast(ray_o, n_sock, 85.0)[0] is not None for o_i in other_ids): continue

            min_pinch_r = 999.0
            for d_p in (6.0, 12.0, 18.0, 24.0, 30.0, 36.0, 42.0, 48.0, 54.0):
                probe = pos + n_sock * d_p
                t_hit = trunk_bvh.find_nearest(probe)
                if t_hit[3] is not None: min_pinch_r = min(min_pinch_r, t_hit[3] - 1.5)
                for o_i in other_ids:
                    p_hit = deck_bvhs[o_i].find_nearest(probe)
                    if p_hit[3] is not None and p_hit[3] < min_pinch_r: min_pinch_r = p_hit[3]
                if min_pinch_r < 13.5: break
            if min_pinch_r < 13.5: continue

            p_crown = pos + n_sock * 2.8; z_ovh_strict = True; z_ovh_fb = True
            for dz_p in (6.0, 12.0, 18.0, 24.0, 30.0, 36.0):
                pz = p_crown + Vector((0, 0, dz_p))
                if ((trunk_bvh.find_nearest(pz)[3] or 999.0) < 11.5 or any((deck_bvhs[o_i].find_nearest(pz)[3] or 999.0) < 10.5 for o_i in other_ids)):
                    z_ovh_strict = False
                    if dz_p <= 24.0: z_ovh_fb = False; break
            if not z_ovh_fb: continue

            ref = Vector((0, 1, 0)) if abs(n_sock.y) < 0.9 else Vector((1, 0, 0))
            tx = ref.cross(n_sock).normalized(); ty = n_sock.cross(tx).normalized()
            if (pos - n_sock * 4.45).z < z_bot + 2.30: continue
            if not is_inside_solid_bvh(bvh_pad, pos - n_sock * 4.45): continue

            ok_bore = True
            for zl in (-0.65, -1.55, -2.55, -3.65):
                for ka in range(8):
                    ang = 2.0 * math.pi * ka / 8.0
                    probe = pos + n_sock * zl + (tx * math.cos(ang) + ty * math.sin(ang)) * 2.15
                    if probe.z < z_bot + 2.15 or not is_inside_solid_bvh(bvh_pad, probe): ok_bore = False; break
                if not ok_bore: break
            if not ok_bore: continue

            ok_air = True
            for ka in range(8):
                ang = 2.0 * math.pi * ka / 8.0; rad_v = tx * math.cos(ang) + ty * math.sin(ang)
                if (is_inside_solid_bvh(bvh_pad, pos + n_sock * 2.20 + rad_v * 4.80) or
                    is_inside_solid_bvh(bvh_pad, pos + n_sock * 3.80 + rad_v * 5.80) or
                    is_inside_solid_bvh(bvh_pad, pos + n_sock * 5.40 + rad_v * 5.80)):
                    ok_air = False; break
            if not ok_air: continue

            if min_pinch_r >= 15.5 and z_ovh_strict: strict_sites.append((pos, n_sock, True))
            else: fallback_sites.append((pos, n_sock, False))

        all_ergo = strict_sites + fallback_sites
        print(f"  [3D Pinch-Cylinder] {p_name:22s}: {len(strict_sites):5d} EASY (Ø31mm) + {len(fallback_sites):4d} GOOD (Ø27mm) (need {n_buds})")
        assert len(all_ergo) >= n_buds * 3, f"Too few sites on {p_name}: {len(all_ergo)}"

        prev_global = [(pm[1], pm[2]) for pm in all_mounts]
        pad_chosen = []
        for pool_idx, valid_sites in enumerate((strict_sites, all_ergo)):
            if len(valid_sites) < n_buds * 2: continue
            # 1) KDTree-accelerated Hex-Lattice-Guided Packing (spacious pitches first -> optimal rhythmic leaf coverage!)
            kd_xy = KDTree(len(valid_sites))
            for k_i, (vp, _, _) in enumerate(valid_sites):
                kd_xy.insert(Vector((vp.x, vp.y, 0.0)), k_i)
            kd_xy.balance()
            rim_sorted = sorted(valid_sites, key=lambda c: (-math.hypot((c[0].x - center.x) / rx, (c[0].y - center.y) / ry), math.atan2(c[0].y - center.y, c[0].x - center.x)))
            for pitch in (12.80, 12.30, 11.85, 11.55, 11.35):
                dy_h = pitch * 0.8660254
                for ang_d in (0.0, 15.0, 30.0, 45.0):
                    ca_h, sa_h = math.cos(math.radians(ang_d)), math.sin(math.radians(ang_d))
                    for ox in (0.0, 0.33 * pitch, 0.66 * pitch):
                        for oy in (0.0, 0.50 * dy_h):
                            # Order lattice targets from outer scalloped perimeter inward for rich rim framing!
                            lat_pts = []
                            for row in range(-4, 5):
                                for col in range(-4, 5):
                                    lx = (col + (0.5 if row & 1 else 0.0)) * pitch + ox
                                    ly = row * dy_h + oy
                                    tx = center.x + lx * ca_h - ly * sa_h
                                    ty = center.y + lx * sa_h + ly * ca_h
                                    r_el = math.hypot((tx - center.x) / rx, (ty - center.y) / ry)
                                    if r_el <= 1.15:
                                        lat_pts.append((-r_el, tx, ty))
                            lat_pts.sort()
                            ch = []
                            for _, tx, ty in lat_pts:
                                if len(ch) >= n_buds: break
                                near = kd_xy.find_range(Vector((tx, ty, 0.0)), 4.6)
                                near.sort(key=lambda item: item[2])
                                for _, k_idx, _ in near:
                                    cc = valid_sites[k_idx]
                                    if all(site_ok_pair(cc, pc, 11.28, 8.95) for pc in ch + prev_global):
                                        ch.append(cc); break
                            if len(ch) < n_buds:
                                for cc in rim_sorted:
                                    if len(ch) >= n_buds: break
                                    if all(site_ok_pair(cc, pc, 11.28, 8.95) for pc in ch + prev_global):
                                        ch.append(cc)
                            if len(ch) > len(pad_chosen): pad_chosen = ch
                            if len(pad_chosen) == n_buds: break
                        if len(pad_chosen) == n_buds: break
                    if len(pad_chosen) == n_buds: break
                if len(pad_chosen) == n_buds: break
            if len(pad_chosen) == n_buds: break

            # 2) Direct rim/random greedy fallback at crisp tight tolerances!
            for trial in range(40):
                rng_t = random.Random(700 + pad_idx * 97 + pool_idx * 701 + trial * 13)
                cand_chosen = []
                iter_sites = (rim_sorted[(trial * 41) % len(rim_sorted):] + rim_sorted[:(trial * 41) % len(rim_sorted)]) if trial % 2 == 0 else rng_t.sample(valid_sites, len(valid_sites))
                for cc in iter_sites:
                    if len(cand_chosen) >= n_buds: break
                    if all(site_ok_pair(cc, pc, 11.28, 8.95) for pc in cand_chosen + prev_global):
                        cand_chosen.append(cc)
                if len(cand_chosen) > len(pad_chosen): pad_chosen = cand_chosen
                if len(pad_chosen) == n_buds: break
            if len(pad_chosen) == n_buds: break

        assert len(pad_chosen) == n_buds, f"Expected {n_buds} sites on {p_name}, got {len(pad_chosen)}!"
        for sp, sn, is_easy in pad_chosen:
            all_mounts.append((pad_idx, sp.copy(), sn.copy()))
            if is_easy: easy_count += 1
            else: good_count += 1

    # Pass 3: Union Proud Bud Crowns & Cut Tightened Angle-Compensated Bores!
    min_bottom_lip_mm = 999.0; verified_bores = 0
    for pad_idx, (p_name, _, center, _, _, z_bot, _, _) in enumerate(DECK_SPECS):
        pad = deck_objs[pad_idx]
        pad_mounts = [(loc, norm) for p_i, loc, norm in all_mounts if p_i == pad_idx]
        calyx_batches = []
        for m_k, (loc, norm) in enumerate(pad_mounts):
            placed = next((b for b in calyx_batches if all((loc - pl).length >= 9.5 for _, pl, _ in b)), None)
            if placed is None: placed = []; calyx_batches.append(placed)
            placed.append((m_k, loc, norm))
        for b_list in calyx_batches:
            cal_objs = []
            for m_k, loc, norm in b_list:
                co = bpy.data.objects.new(f"Calyx_{pad_idx}_{m_k}", calyx_mesh_proto.copy())
                co.matrix_world = orient_matrix_sky_aligned(loc, norm, spin=m_k * golden_ang + pad_idx)
                bpy.context.collection.objects.link(co); cal_objs.append(co)
            bpy.ops.object.select_all(action='DESELECT')
            for co in cal_objs: co.select_set(True)
            bpy.context.view_layer.objects.active = cal_objs[0]
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            if len(cal_objs) > 1: bpy.ops.object.join()
            bool_op(pad, bpy.context.active_object, 'UNION')

        batches = []
        for m_k, (loc, norm) in enumerate(pad_mounts):
            placed_b = next((b for b in batches if all((loc - pl).length >= 13.5 and ((loc + norm * 6.0) - (pl + pn * 6.0)).length >= 12.8 for _, pl, pn in b)), None)
            if placed_b is None: placed_b = []; batches.append(placed_b)
            placed_b.append((m_k, loc, norm))
        for b_list in batches:
            cut_objs = []
            for m_k, loc, norm in b_list:
                b_bin = 0 if norm.z >= 0.90 else (1 if norm.z >= 0.75 else (2 if norm.z >= 0.55 else 3))
                co = bpy.data.objects.new(f"Cut_{pad_idx}_{m_k}", cutter_bins[b_bin].copy())
                co.matrix_world = orient_matrix_sky_aligned(loc, norm, spin=0.0)
                bpy.context.collection.objects.link(co); cut_objs.append(co)
            bpy.ops.object.select_all(action='DESELECT')
            for co in cut_objs: co.select_set(True)
            bpy.context.view_layer.objects.active = cut_objs[0]
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            if len(cut_objs) > 1: bpy.ops.object.join()
            bool_op(pad, bpy.context.active_object, 'DIFFERENCE')

        _, pad_vol = ensure_manifold(pad, check_single_island=True)
        assert pad_vol > 12000.0, f"Deck {p_name} volume small ({pad_vol:.1f} mm³)!"
        bm_post = bmesh.new(); bm_post.from_mesh(pad.data); post_bvh = BVHTree.FromBMesh(bm_post)
        for loc, norm in pad_mounts:
            ref = Vector((0, 1, 0)) if abs(norm.y) < 0.9 else Vector((1, 0, 0))
            tx = ref.cross(norm).normalized(); ty = norm.cross(tx).normalized()
            z_proj = Vector((0, 0, 1)) - norm * norm.z
            bot_dir = -(z_proj.normalized() if z_proj.length > 1e-4 else ty)
            solid_bot_h = sum(0.15 for step_k in range(15) if is_inside_solid_bvh(post_bvh, loc + norm * (-0.55 - step_k * 0.15) + bot_dir * 1.98))
            min_bottom_lip_mm = min(min_bottom_lip_mm, solid_bot_h)
            assert solid_bot_h >= 1.80, f"Missing lower wall on {p_name}: bottom_lip={solid_bot_h:.2f}mm!"
            assert post_bvh.ray_cast(loc + norm * 2.5, norm, 4.0)[0] is None
            verified_bores += 1
        bm_post.free()

    for bm_bvh in deck_bms: bm_bvh.free()
    bm_trunk.free()
    m_tr = tr_clr.data; bpy.data.objects.remove(tr_clr, do_unlink=True); bpy.data.meshes.remove(m_tr, do_unlink=True)
    for m_cb in cutter_bins.values(): bpy.data.meshes.remove(m_cb, do_unlink=True)
    bpy.data.meshes.remove(calyx_mesh_proto, do_unlink=True)

    min_d = min((all_mounts[i][1] - all_mounts[j][1]).length for i in range(100) for j in range(i + 1, 100))
    min_tok_d = min(((all_mounts[i][1] + all_mounts[i][2] * Z_TOKEN_FRONT_OFFSET) - (all_mounts[j][1] + all_mounts[j][2] * Z_TOKEN_FRONT_OFFSET)).length for i in range(100) for j in range(i + 1, 100))
    max_tilt = max(math.degrees(math.acos(max(-1.0, min(1.0, m[2].z)))) for m in all_mounts)
    print(f"[Solver] Verified {verified_bores}/100 Pagoda Sockets: {easy_count} EASY + {good_count} GOOD + 0 DIFFICULT | max_tilt={max_tilt:.1f}° | min_lip={min_bottom_lip_mm:.2f}mm | min_token_d={min_tok_d:.2f}mm")
    assert verified_bores == 100 and (easy_count + good_count) == 100
    return deck_objs, deck_shell_objs, all_mounts, {
        "easy_31mm": easy_count, "good_27mm": good_count, "difficult": 0,
        "max_tilt_deg": round(max_tilt, 1), "min_bottom_lip_mm": round(min_bottom_lip_mm, 2),
        "min_base_dist_mm": round(min_d, 2), "min_token_dist_mm": round(min_tok_d, 2),
        "open_sky_overlap_pct": open_sky_log,
    }


# ---------------------------------------------------------------------------
# 8. STUDIO SHADERS, CYCLES RENDERS & 3-TREE / 7-DECK ASSEMBLY KEY
# ---------------------------------------------------------------------------
def bbox_dims(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return (round(max(p.x for p in pts) - min(p.x for p in pts), 2),
            round(max(p.y for p in pts) - min(p.y for p in pts), 2),
            round(max(p.z for p in pts) - min(p.z for p in pts), 2))


def make_mat(name, rgba, roughness=0.45, subsurface=0.0):
    mat = bpy.data.materials.new(name=name); bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba; bsdf.inputs["Roughness"].default_value = roughness
        if "Subsurface Weight" in bsdf.inputs and subsurface > 0: bsdf.inputs["Subsurface Weight"].default_value = subsurface
    return mat


def make_fuzzy_cedar_logger_mat():
    mat = bpy.data.materials.new("AlgonquinCedarFuzzy"); nt = mat.node_tree; nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial"); bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Roughness"].default_value = 0.74
    if "Specular IOR Level" in bsdf.inputs: bsdf.inputs["Specular IOR Level"].default_value = 0.20
    tc = nt.nodes.new("ShaderNodeTexCoord"); mp = nt.nodes.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = (2.1, 2.1, 3.4)
    nf = nt.nodes.new("ShaderNodeTexNoise"); nf.inputs["Scale"].default_value = 1.0; nf.inputs["Detail"].default_value = 10.0; nf.inputs["Roughness"].default_value = 0.78
    nm = nt.nodes.new("ShaderNodeTexNoise"); nm.inputs["Scale"].default_value = 0.08; nm.inputs["Detail"].default_value = 3.0
    mc = nt.nodes.new("ShaderNodeMix"); mc.data_type = 'RGBA'; mc.inputs[6].default_value = (0.28, 0.16, 0.095, 1.0); mc.inputs[7].default_value = (0.21, 0.12, 0.07, 1.0)
    bp = nt.nodes.new("ShaderNodeBump"); bp.inputs["Strength"].default_value = 0.58; bp.inputs["Distance"].default_value = 0.26
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"]); nt.links.new(mp.outputs["Vector"], nf.inputs["Vector"])
    nt.links.new(tc.outputs["Object"], nm.inputs["Vector"]); nt.links.new(nm.outputs["Fac"], mc.inputs["Factor"])
    nt.links.new(mc.outputs[2], bsdf.inputs["Base Color"]); nt.links.new(nf.outputs["Fac"], bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"]); nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def assign_mat_smooth(obj, mat, angle_deg=42.0):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons: p.use_smooth = True
    for m in list(obj.modifiers):
        if m.type == 'EDGE_SPLIT': obj.modifiers.remove(m)
    mod = obj.modifiers.new("EdgeSplit", 'EDGE_SPLIT'); mod.use_edge_angle = True; mod.split_angle = math.radians(angle_deg)


def build_studio_cyclorama_and_lights():
    bm = bmesh.new(); w_half = 1200.0
    prof_yz = [(-680.0, 0.0), (150.0, 0.0)] + [(150.0 + 180.0 * math.sin((k / 16.0) * (math.pi / 2.0)), 180.0 * (1.0 - math.cos((k / 16.0) * (math.pi / 2.0)))) for k in range(1, 17)] + [(330.0, 720.0)]
    rows = [[bm.verts.new((-w_half, y_p, z_p)), bm.verts.new((w_half, y_p, z_p))] for y_p, z_p in prof_yz]
    for i in range(len(rows) - 1): bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cm = bpy.data.meshes.new("CoveM"); bm.to_mesh(cm); bm.free()
    cove = bpy.data.objects.new("StudioCyclorama", cm); bpy.context.collection.objects.link(cove)
    assign_mat_smooth(cove, make_mat("WarmWoodlandCove", (0.56, 0.51, 0.44, 1.0), roughness=0.68), 85.0)
    for nm, en, col, ang_d, rot in [("KeySun", 1.90, (1.0, 0.95, 0.87), 7.0, (46, 16, 28)), ("FillSun", 0.65, (0.88, 0.94, 1.0), 28.0, (60, -20, -42)), ("RimSun", 1.15, (1.0, 0.90, 0.78), 11.0, (38, 0, 158))]:
        sd = bpy.data.lights.new(nm, 'SUN'); sd.energy = en; sd.color = col; sd.angle = math.radians(ang_d)
        so = bpy.data.objects.new(nm, sd); so.rotation_euler = tuple(math.radians(a) for a in rot); bpy.context.collection.objects.link(so)
    ld = bpy.data.lights.new("TopBounce", 'AREA'); ld.energy = 85000.0; ld.shape = 'RECTANGLE'; ld.size = 360.0; ld.size_y = 360.0
    lo = bpy.data.objects.new("TopBounce", ld); lo.location = (0, -40, 320); bpy.context.collection.objects.link(lo)


def main():
    clean_scene()
    print("=== [1/6] Building Autumn Woodland v3.5 — Option A (Algonquin 3-Tree Grove + Pagoda Decks + Creek & Bridge) ===")
    pot_base = build_pot_base_with_makers_mark()
    creek_ribbon = build_creek_ribbon()
    timber_bridge = build_timber_footbridge()
    stump_squirrel = build_stump_and_squirrel()

    all_core_trunks, all_pre_tenons = build_grove_core_trunks()
    tok_sugar, tok_red7, tok_ginkgo, tok_birch = build_4_locked_autumn_tokens()
    deck_objs, deck_shell_objs, all_mounts, reach_summary = build_pagoda_canopy_and_mounts(all_core_trunks, all_pre_tenons)

    dup_c = []
    for sc in deck_objs:
        dp = sc.copy(); dp.data = sc.data.copy(); bpy.context.collection.objects.link(dp); dup_c.append(dp)
    bpy.ops.object.select_all(action='DESELECT')
    for dp in dup_c: dp.select_set(True)
    bpy.context.view_layer.objects.active = dup_c[0]; bpy.ops.object.join()
    canopy_pads = bpy.context.active_object; canopy_pads.name = "canopy_pads"
    ensure_manifold(canopy_pads, check_single_island=False)

    bpy.ops.object.select_all(action='DESELECT')
    for sp_sh in deck_shell_objs: sp_sh.select_set(True)
    bpy.context.view_layer.objects.active = deck_shell_objs[0]; bpy.ops.object.join()
    canopy_shells_joined = bpy.context.active_object
    ensure_manifold(canopy_shells_joined, check_single_island=False)

    m_core = all_core_trunks.data; bpy.data.objects.remove(all_core_trunks, do_unlink=True); bpy.data.meshes.remove(m_core, do_unlink=True)
    grove_trunks = build_3_woodcarved_grove_trunks(canopy_shells_joined)
    m_csj = canopy_shells_joined.data; bpy.data.objects.remove(canopy_shells_joined, do_unlink=True); bpy.data.meshes.remove(m_csj, do_unlink=True)

    # Cut smooth-wall Woodland Creek Floor Lid directly from FINAL creek, bridge, stump & all 3 trunks!
    soil_lid = build_woodland_creek_floor_lid(creek_ribbon, timber_bridge, stump_squirrel, grove_trunks)

    # Kinematic `-Z` drop-in verification across dz = 0.0..10.0 mm for ALL drop-in assemblies!
    for dz_step in (0.0, 2.0, 4.5, 7.5, 10.0):
        for p_idx, c_part in enumerate(deck_objs):
            t_idx = DECK_SPECS[p_idx][1]
            cp_t = c_part.copy(); cp_t.data = c_part.data.copy(); cp_t.location.z += dz_step
            bpy.context.collection.objects.link(cp_t)
            ov = check_exact_overlap(grove_trunks[t_idx], cp_t)
            mt = cp_t.data; bpy.data.objects.remove(cp_t, do_unlink=True); bpy.data.meshes.remove(mt, do_unlink=True)
            assert ov <= 1e-4, f"Kinematic drop-in collision on {c_part.name} at dz=+{dz_step}: {ov:.6f} mm³"
        for nm_d, d_obj in [("creek_ribbon", creek_ribbon), ("timber_bridge", timber_bridge), ("stump_squirrel", stump_squirrel)] + [(t.name, t) for t in grove_trunks]:
            dt = d_obj.copy(); dt.data = d_obj.data.copy(); dt.location.z += dz_step
            bpy.context.collection.objects.link(dt)
            ov_m = check_exact_overlap(soil_lid, dt)
            mdt = dt.data; bpy.data.objects.remove(dt, do_unlink=True); bpy.data.meshes.remove(mdt, do_unlink=True)
            assert ov_m <= 1e-4, f"Lid pocket drop-in collision on {nm_d} at dz=+{dz_step}: {ov_m:.6f} mm³"
    print("  [Kinematic Drop-In Audit] Verified 0.000000 mm³ collision for all 7 decks, 3 trunks, bridge, stump & creek across dz=0..10 mm!")

    # Seat all 100 Universal Autumn Tokens (25x each of the 4 locked designs!)
    tok_pool = [tok_sugar, tok_red7, tok_ginkgo, tok_birch]
    rng_mix = random.Random(314)
    tok_type_by_mount = ([0] * 25) + ([1] * 25) + ([2] * 25) + ([3] * 25)
    rng_mix.shuffle(tok_type_by_mount)

    seated_token_objs = []
    for m_idx, (p_idx, pos, norm) in enumerate(all_mounts):
        t_kind = tok_type_by_mount[m_idx]
        bo = bpy.data.objects.new(f"SeatedTok_{m_idx:03d}", tok_pool[t_kind].data.copy())
        bpy.context.collection.objects.link(bo)
        bo.matrix_world = orient_matrix_sky_aligned(pos + norm * Z_TOKEN_FRONT_OFFSET, norm, spin=m_idx * 1.15) @ Matrix.Rotation(math.pi, 4, 'X')
        seated_token_objs.append((t_kind, bo))
    bpy.context.view_layer.update()

    print("=== [2/6] Running Full 3D Exact Boolean Collision & Anti-Rotation Audit (Post-Maker's-Mark!) ===")
    max_tok_ov = 0.0
    for i in range(100):
        pi = all_mounts[i][1]
        for j in range(i + 1, 100):
            if (pi - all_mounts[j][1]).length < 15.0:
                ov = check_exact_overlap(seated_token_objs[i][1], seated_token_objs[j][1])
                max_tok_ov = max(max_tok_ov, ov)
                assert ov <= 1e-4, f"Token collision #{i}<->#{j}: {ov:.4f} mm³"
    print(f"  [PASS] 100 Autumn Tokens Pairwise Check: Max overlap = {max_tok_ov:.6f} mm³")

    dup_b = []
    for m_idx, (_, bo) in enumerate(seated_token_objs):
        mb = bo.data.copy(); mb.transform(bo.matrix_world)
        db = bpy.data.objects.new(f"JTok_{m_idx:03d}", mb); bpy.context.collection.objects.link(db); dup_b.append(db)
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
    for db in dup_b: db.select_set(True)
    bpy.context.view_layer.objects.active = dup_b[0]; bpy.ops.object.join()
    all_100_joined = bpy.context.active_object; all_100_joined.name = "all_100_tokens"

    # Pairwise decks & pairwise trunks
    for i in range(len(DECK_SPECS)):
        for j in range(i + 1, len(DECK_SPECS)): assert check_exact_overlap(deck_objs[i], deck_objs[j]) <= 1e-4
    for i in range(3):
        for j in range(i + 1, 3): assert check_exact_overlap(grove_trunks[i], grove_trunks[j]) <= 1e-4

    collision_log = {}
    static_pairs = [
        ("pot_base",      pot_base,      "soil_lid",       soil_lid),
        ("pot_base",      pot_base,      "creek_ribbon",   creek_ribbon),
        ("pot_base",      pot_base,      "timber_bridge",  timber_bridge),
        ("pot_base",      pot_base,      "stump_squirrel", stump_squirrel),
        ("soil_lid",      soil_lid,      "creek_ribbon",   creek_ribbon),
        ("soil_lid",      soil_lid,      "timber_bridge",  timber_bridge),
        ("soil_lid",      soil_lid,      "stump_squirrel", stump_squirrel),
        ("creek_ribbon",  creek_ribbon,  "timber_bridge",  timber_bridge),
        ("creek_ribbon",  creek_ribbon,  "stump_squirrel", stump_squirrel),
        ("timber_bridge", timber_bridge, "stump_squirrel", stump_squirrel),
    ]
    for na, oa, nb, ob in static_pairs:
        ov = check_exact_overlap(oa, ob); k = f"{na} <-> {nb}"; collision_log[k] = round(ov, 6)
        print(f"  [Exact Bool] {k:42s}: {ov:.6f} mm³")
        assert ov <= 1e-3, f"COLLISION on {k}: {ov:.6f} mm³"

    for nm_t, tgt_o in [("pot_base", pot_base), ("soil_lid", soil_lid), ("creek_ribbon", creek_ribbon), ("timber_bridge", timber_bridge), ("stump_squirrel", stump_squirrel)]:
        ov = sum(check_exact_overlap(tgt_o, tr) for tr in grove_trunks)
        k = f"{nm_t} <-> 3_grove_trunks"; collision_log[k] = round(ov, 6)
        print(f"  [Exact Bool] {k:42s}: {ov:.6f} mm³")
        assert ov <= 1e-3, f"COLLISION on {k}: {ov:.6f} mm³"

    ov_tc = sum(check_exact_overlap(tr, cp) for tr in grove_trunks for cp in deck_objs)
    ov_ct = sum(check_exact_overlap(deck_objs[all_mounts[i][0]], bo) for i, (_, bo) in enumerate(seated_token_objs))
    ov_tt = sum(check_exact_overlap(tr, bo) for tr in grove_trunks for _, bo in seated_token_objs)
    for k, ov in [("3_grove_trunks <-> 7_pagoda_decks", ov_tc), ("7_pagoda_decks <-> all_100_tokens", ov_ct), ("3_grove_trunks <-> all_100_tokens", ov_tt)]:
        collision_log[k] = round(ov, 6); print(f"  [Exact Bool] {k:42s}: {ov:.6f} mm³")
        assert ov <= 1e-3, f"COLLISION on {k}: {ov:.6f} mm³"

    # Anti-Rotation 30° Hex Locks on ALL 7 Pagoda Decks & ALL 3 Grove Trunks!
    hex_locks = {}
    for p_idx, (p_name, t_idx, _, _, _, _, sock_xy, _) in enumerate(DECK_SPECS):
        xf = Matrix.Translation(Vector((sock_xy.x, sock_xy.y, 0))) @ Matrix.Rotation(math.radians(30.0), 4, 'Z') @ Matrix.Translation(Vector((-sock_xy.x, -sock_xy.y, 0)))
        mr = deck_objs[p_idx].data.copy(); mr.transform(xf)
        rh = bpy.data.objects.new(f"TwD_{p_idx}", mr); bpy.context.collection.objects.link(rh)
        ov_tw = check_exact_overlap(grove_trunks[t_idx], rh)
        bpy.data.objects.remove(rh, do_unlink=True); bpy.data.meshes.remove(mr, do_unlink=True)
        hex_locks[p_name] = round(ov_tw, 2); print(f"  [Anti-Rotation 30° Lock] {p_name:22s}: {ov_tw:.2f} mm³")
        assert ov_tw > 6.0

    for t_idx, (t_name, base_xy, _, _, _) in enumerate(TRUNK_STATIONS):
        xf = Matrix.Translation(Vector((base_xy.x, base_xy.y, 0))) @ Matrix.Rotation(math.radians(30.0), 4, 'Z') @ Matrix.Translation(Vector((-base_xy.x, -base_xy.y, 0)))
        mr = grove_trunks[t_idx].data.copy(); mr.transform(xf)
        rh = bpy.data.objects.new(f"TwT_{t_idx}", mr); bpy.context.collection.objects.link(rh)
        ov_tw = check_exact_overlap(soil_lid, rh)
        bpy.data.objects.remove(rh, do_unlink=True); bpy.data.meshes.remove(mr, do_unlink=True)
        hex_locks[f"{t_name}_vs_Lid"] = round(ov_tw, 2); print(f"  [Anti-Rotation 30° Lock] {t_name:22s}: {ov_tw:.2f} mm³")
        assert ov_tw > 8.0

    print("=== [3/6] Exporting Plate STLs for 7-Plate 3MF Packing & Lightweight Assembly model.stl ===")
    metrics = {
        "variant": "autumn_maple_v3.5_optionA_grove",
        "pot_design": "L1_Algonquin_Stacked_Logger_Log_Crib_Fuzzy_Skin_0.25mm",
        "ground_and_sanctuary": "Woodland_Creek_LogSteps_Vaulted_Timber_Footbridge_Cedar_Stump_Squirrel",
        "grove_architecture": "3_Tree_YoseUe_Maple_Grove_7_Sleek_Pagoda_Decks",
        "tokens": {"sugar_maple": 25, "red_maple_7lobe": 25, "ginkgo_fan": 25, "paper_birch": 25},
        "parts": {}, "collisions": collision_log, "hex_locks_mm3": hex_locks, "reachability": reach_summary,
    }
    for pname, pobj in [
        ("pot_base", pot_base), ("soil_lid", soil_lid), ("creek_ribbon", creek_ribbon),
        ("timber_bridge", timber_bridge), ("stump_squirrel", stump_squirrel),
        ("tree1_elder", grove_trunks[0]), ("tree2_companion", grove_trunks[1]), ("tree3_sapling", grove_trunks[2]),
        ("canopy_pads", canopy_pads),
        ("token_sugar_maple", tok_sugar), ("token_red_maple", tok_red7), ("token_ginkgo_fan", tok_ginkgo), ("token_paper_birch", tok_birch),
    ]:
        tris, vol = ensure_manifold(pobj, check_single_island=False)
        metrics["parts"][pname] = {"bbox_mm": bbox_dims(pobj), "triangles": tris, "volume_mm3": round(vol, 1), "non_manifold_edges": 0}
        print(f"  Verified {pname:20s}: {bbox_dims(pobj)} mm | {tris:7d} tris | {vol:9.1f} mm³")

    # Export lightweight (< 40 MiB) full-assembly `model.stl`
    disp_copies = []
    for pobj in [pot_base, soil_lid, creek_ribbon, timber_bridge, stump_squirrel, canopy_pads, all_100_joined] + grove_trunks:
        dc = pobj.copy(); dc.data = pobj.data.copy(); bpy.context.collection.objects.link(dc)
        if len(dc.data.polygons) > 8000:
            dec = dc.modifiers.new("Dec", 'DECIMATE'); dec.ratio = 0.28; apply_all_modifiers(dc)
        disp_copies.append(dc)
    bpy.ops.object.select_all(action='DESELECT')
    for dc in disp_copies: dc.select_set(True)
    bpy.context.view_layer.objects.active = disp_copies[0]
    bpy.ops.wm.stl_export(filepath=os.path.join(VARIANT_DIR, "model.stl"), export_selected_objects=True)
    for dc in disp_copies: md = dc.data; bpy.data.objects.remove(dc, do_unlink=True); bpy.data.meshes.remove(md, do_unlink=True)

    # Export grounded Z=0 STLs for Plates 1, 2, 3A, 3B, 4A, 4B, 4C, 7!
    def export_grounded(src_obj, out_fn):
        po = src_obj.copy(); po.data = src_obj.data.copy(); bpy.context.collection.objects.link(po)
        xs = [v.co.x for v in po.data.vertices]; ys = [v.co.y for v in po.data.vertices]; zs = [v.co.z for v in po.data.vertices]
        po.data.transform(Matrix.Translation((-0.5 * (min(xs) + max(xs)), -0.5 * (min(ys) + max(ys)), -min(zs))))
        z_mn = min(v.co.z for v in po.data.vertices)
        assert abs(z_mn) < 1e-3, f"{out_fn} not grounded on Z=0 ({z_mn:.5f})!"
        export_single_stl(po, os.path.join(PLATES_DIR, out_fn))
        mp = po.data; bpy.data.objects.remove(po, do_unlink=True); bpy.data.meshes.remove(mp, do_unlink=True)

    export_grounded(pot_base,        "plate1_pot_base.stl")
    export_grounded(soil_lid,        "plate2_soil_lid.stl")
    export_grounded(timber_bridge,   "plate3a_timber_bridge.stl")
    export_grounded(stump_squirrel,  "plate3b_stump_squirrel.stl")
    export_grounded(grove_trunks[0], "plate4a_tree1_elder.stl")
    export_grounded(grove_trunks[1], "plate4b_tree2_companion.stl")
    export_grounded(grove_trunks[2], "plate4c_tree3_sapling.stl")
    export_grounded(creek_ribbon,    "plate7_creek_ribbon.stl")

    # Compact `3 + 3 + 1` Single-Bed Plate 5 (7 Sleek Pagoda Maple Decks grounded on Z=0 hubs!)
    raw_rows = []
    for r_ids in [[0, 1, 2], [3, 4, 5], [6]]:
        row_items = []
        for idx_p in r_ids:
            _, _, center, _, rot_deg, z_bot, _, _ = DECK_SPECS[idx_p]
            mp_c = deck_objs[idx_p].data.copy()
            mp_c.transform(Matrix.Rotation(math.radians(-rot_deg), 4, 'Z') @ Matrix.Translation(Vector((-center.x, -center.y, -z_bot))))
            zs = [v.co.z for v in mp_c.vertices]; assert abs(min(zs)) < 1e-4
            xs = [v.co.x for v in mp_c.vertices]; ys = [v.co.y for v in mp_c.vertices]
            row_items.append((f"Plate5_Deck_{idx_p}", mp_c, min(xs), max(xs), min(ys), max(ys)))
        raw_rows.append(row_items)

    gap_xy = 5.0
    row_heights = [max(it[5] - it[4] for it in r) for r in raw_rows]
    cur_y = 0.5 * (sum(row_heights) + gap_xy * (len(raw_rows) - 1))
    plate5_objs = []
    for r_idx, r_items in enumerate(raw_rows):
        rh = row_heights[r_idx]; cy_row = cur_y - 0.5 * rh; cur_y -= rh + gap_xy
        cur_x = -0.5 * (sum(it[3] - it[2] for it in r_items) + gap_xy * (len(r_items) - 1))
        for nm_c, m_cell, mn_x, mx_x, mn_y, mx_y in r_items:
            w_c = mx_x - mn_x; cx_c = cur_x + 0.5 * w_c; cur_x += w_c + gap_xy
            m_cell.transform(Matrix.Translation(Vector((cx_c - 0.5 * (mn_x + mx_x), cy_row - 0.5 * (mn_y + mx_y), 0.0))))
            oc = bpy.data.objects.new(nm_c, m_cell); bpy.context.collection.objects.link(oc); plate5_objs.append(oc)

    p5_w = max(max(v.co.x for v in po.data.vertices) for po in plate5_objs) - min(min(v.co.x for v in po.data.vertices) for po in plate5_objs)
    p5_d = max(max(v.co.y for v in po.data.vertices) for po in plate5_objs) - min(min(v.co.y for v in po.data.vertices) for po in plate5_objs)
    print(f"  [Plate 5 Single-Bed Pack] 7 sleek pagoda decks packed in {p5_w:.1f} x {p5_d:.1f} mm (<= 256x256 mm A1 bed!)")
    assert p5_w <= 248.0 and p5_d <= 248.0
    for i in range(len(plate5_objs)):
        for j in range(i + 1, len(plate5_objs)): assert check_exact_overlap(plate5_objs[i], plate5_objs[j]) <= 1e-4
    bpy.ops.object.select_all(action='DESELECT')
    for po in plate5_objs: po.select_set(True)
    bpy.context.view_layer.objects.active = plate5_objs[0]
    bpy.ops.wm.stl_export(filepath=os.path.join(PLATES_DIR, "plate5_canopy_pads.stl"), export_selected_objects=True)
    for po in plate5_objs: m = po.data; bpy.data.objects.remove(po, do_unlink=True); bpy.data.meshes.remove(m, do_unlink=True)

    for tk in (tok_sugar, tok_red7, tok_ginkgo, tok_birch):
        export_single_stl(tk, os.path.join(PLATES_DIR, f"{tk.name}.stl"))

    with open(os.path.join(VARIANT_DIR, "audit_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    # -----------------------------------------------------------------------
    # 4. DENOISED CYCLES STUDIO RENDERS + 3-TREE & 7-DECK ASSEMBLY KEY!
    # -----------------------------------------------------------------------
    print("=== [4/6] Rendering Denoised Cycles Studio Previews & 3-Tree / 7-Deck Assembly Key ===")
    for h_obj in (tok_sugar, tok_red7, tok_ginkgo, tok_birch, all_100_joined, canopy_pads):
        h_obj.hide_render = True

    mat_pot    = make_fuzzy_cedar_logger_mat()
    mat_loam   = make_mat("WoodlandEarth",  (0.25, 0.23, 0.13, 1.0), roughness=0.76, subsurface=0.03)  # Earthy autumn woodland floor!
    mat_creek  = make_mat("AlgonquinCreek", (0.24, 0.48, 0.64, 1.0), roughness=0.16)
    mat_timber = make_mat("CedarBridge",    (0.46, 0.30, 0.17, 1.0), roughness=0.58)
    mat_stump  = make_mat("CedarStump",     (0.36, 0.22, 0.13, 1.0), roughness=0.62)
    mat_sq_fur = make_mat("SquirrelRusset", (0.64, 0.28, 0.12, 1.0), roughness=0.45, subsurface=0.06)
    mat_sq_crm = make_mat("SquirrelCream",  (0.86, 0.77, 0.65, 1.0), roughness=0.45, subsurface=0.06)
    mat_acorn  = make_mat("AcornBrown",     (0.30, 0.16, 0.08, 1.0), roughness=0.42)
    mat_bark   = make_mat("MapleBark",      (0.20, 0.11, 0.075, 1.0), roughness=0.58)
    mat_deck   = make_mat("TurningGoldenOlive", (0.49, 0.43, 0.10, 1.0), roughness=0.52, subsurface=0.10)
    tok_mats   = [
        make_mat("CrimsonMaple", (0.80, 0.13, 0.12, 1.0), roughness=0.35, subsurface=0.16),
        make_mat("BurntOrange",  (0.88, 0.30, 0.11, 1.0), roughness=0.36, subsurface=0.16),
        make_mat("HarvestGold",  (0.95, 0.70, 0.11, 1.0), roughness=0.35, subsurface=0.16),
        make_mat("WarmAmber",    (0.90, 0.46, 0.12, 1.0), roughness=0.36, subsurface=0.16),
    ]

    assign_mat_smooth(pot_base, mat_pot, 32.0)
    assign_mat_smooth(soil_lid, mat_loam, 44.0)
    assign_mat_smooth(creek_ribbon, mat_creek, 45.0)
    assign_mat_smooth(timber_bridge, mat_timber, 30.0)
    for tr in grove_trunks: assign_mat_smooth(tr, mat_bark, 48.0)
    for po in deck_objs: assign_mat_smooth(po, mat_deck, 40.0)
    for t_k, bo in seated_token_objs: assign_mat_smooth(bo, tok_mats[t_k], 36.0)

    # Paint-accent preview shading on `stump_squirrel` (Cedar Stump + Russet/Cream Squirrel + Dark Acorn — zero stump bleed!)
    stump_squirrel.data.materials.clear()
    for _m in (mat_stump, mat_sq_fur, mat_sq_crm, mat_acorn): stump_squirrel.data.materials.append(_m)
    z_sq_s = _SQUIRREL_META["z_sq_seat"]; ac_c = _SQUIRREL_META["acorn_c"]; z_rim = _SQUIRREL_META["z_rim"]
    m_sq_inv = (Matrix.Translation(Vector((SQ_XY.x, SQ_XY.y, z_sq_s - 0.45))) @ Matrix.Rotation(math.radians(-55.0), 4, 'Z')).inverted()
    for p in stump_squirrel.data.polygons:
        p.use_smooth = True; c = p.center
        lc = m_sq_inv @ c
        d_stump_xy = math.hypot(c.x - STUMP_XY.x, c.y - STUMP_XY.y)
        is_stump_wall = (c.z <= z_rim + 0.35 and d_stump_xy < 11.4 and lc.z < 3.8)
        if (c - ac_c).length < 2.25 and lc.z > 2.2: p.material_index = 3
        elif (not is_stump_wall) and lc.z > 0.55 and math.hypot(lc.x / 5.2, (lc.y - 1.2) / 7.8) < 1.0:
            p.material_index = 2 if (lc.y < -1.15 and 1.15 < lc.z < 7.25 and abs(lc.x) < 2.85) else 1
        else:
            p.material_index = 0
    es_st = stump_squirrel.modifiers.new("ES", 'EDGE_SPLIT'); es_st.use_edge_angle = True; es_st.split_angle = math.radians(36.0)

    # 3 Staging Autumn Tokens resting inside the Hollowed Sawn Cedar Stump Bowl!
    staging_toks = []
    for idx_sb, (t_k, s_loc, s_rot) in enumerate([
        (0, (STUMP_XY.x - 2.2, STUMP_XY.y + 0.8, z_rim - 1.2), ( 0.14, -0.10, 0.4)),
        (2, (STUMP_XY.x + 2.4, STUMP_XY.y - 0.6, z_rim - 1.1), (-0.12,  0.14, 1.9)),
        (3, (STUMP_XY.x - 0.3, STUMP_XY.y - 2.3, z_rim - 1.0), ( 0.16,  0.08, 3.5)),
    ]):
        sb = bpy.data.objects.new(f"StgTok_{idx_sb}", tok_pool[t_k].data.copy())
        sb.location = s_loc; sb.rotation_euler = (math.pi + s_rot[0], s_rot[1], s_rot[2])
        bpy.context.collection.objects.link(sb); assign_mat_smooth(sb, tok_mats[t_k], 36.0); staging_toks.append(sb)

    build_studio_cyclorama_and_lights()
    scene = bpy.context.scene; scene.render.engine = 'CYCLES'; scene.cycles.samples = 72; scene.cycles.use_denoising = True
    try: scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
    world = bpy.data.worlds.new("AutumnStudio"); scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value = (0.93, 0.89, 0.83, 1.0); bg.inputs[1].default_value = 0.35

    target = bpy.data.objects.new("CamTarget", None); bpy.context.collection.objects.link(target)
    cam_data = bpy.data.cameras.new("StudioCam"); cam_data.lens = 60.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data); bpy.context.collection.objects.link(cam_obj); scene.camera = cam_obj
    tr_c = cam_obj.constraints.new('TRACK_TO'); tr_c.target = target; tr_c.track_axis = 'TRACK_NEGATIVE_Z'; tr_c.up_axis = 'UP_Y'

    # 1. Hero 3-Tree Algonquin Grove Full Bloom!
    scene.render.resolution_x = 1400; scene.render.resolution_y = 1150
    target.location = (-2.0, 2.0, 86.0); cam_obj.location = (38.0, -445.0, 124.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_hero_autumn.png")
    bpy.ops.render.render(write_still=True)

    # 2. Crater-Free Day-0 Bare Pagoda Maple Grove
    for _, bo in seated_token_objs: bo.hide_render = True
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_day0_bare.png")
    bpy.ops.render.render(write_still=True)

    # 2b. Labeled 3-Tree & 7-Deck Canopy Assembly Key!
    from bpy_extras.object_utils import world_to_camera_view
    from PIL import Image, ImageDraw, ImageFont
    guide_raw = os.path.join(PREVIEWS_DIR, "_tmp_guide_raw.png")
    scene.render.resolution_x = 1280; scene.render.resolution_y = 980; scene.cycles.samples = 56
    target.location = (-2.0, 6.0, 108.0); cam_obj.location = (22.0, -415.0, 175.0)
    scene.render.filepath = guide_raw; bpy.ops.render.render(write_still=True); bpy.context.view_layer.update()

    im_g = Image.open(guide_raw).convert("RGB"); GW, GH = im_g.size
    out_g = Image.new("RGB", (GW, GH + 92), (20, 22, 27)); out_g.paste(im_g, (0, 92)); dg = ImageDraw.Draw(out_g)
    try:
        fh = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 20)
        fs = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", 12)
        fb = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 18)
        fl = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 12)
    except Exception:
        fh = fs = fb = fl = ImageFont.load_default()
    dg.text((18, 12), "Autumn Woodland Option A (v3.5) — 3-Tree Grove & 7-Deck Assembly Key (Hub Pips 1–7)", fill=(246, 240, 232), font=fh)
    dg.text((18, 44), "3 Trunks have 3 unique Poka-Yoke hex sizes (T1 Elder=6.45mm, T2 Companion=5.22mm, T3 Sapling=4.27mm) · Flip Plate 5 decks & count 1–7 pips!", fill=(238, 186, 146), font=fs)
    dg.text((18, 66), f"1: Sapling FL ({DECK_SPECS[0][7]}) · 2: Elder Mid-L ({DECK_SPECS[1][7]}) · 3: Comp Front-R ({DECK_SPECS[2][7]}) · 4: Comp Back-R ({DECK_SPECS[3][7]}) · 5: Elder Back-L ({DECK_SPECS[4][7]}) · 6: Comp Sub-Crn ({DECK_SPECS[5][7]}) · 7: Elder Apex ({DECK_SPECS[6][7]})", fill=(196, 206, 218), font=fs)

    short_labels = ["1·T3 Low-FL", "2·T1 Mid-L", "3·T2 Frnt-R", "4·T2 Back-R", "5·T1 Back-L", "6·T2 Sub-Crn", "7·T1 Apex"]
    for idx_p, (_, _, center, (_, _, h_d), _, _, _, n_b) in enumerate(DECK_SPECS):
        ndc = world_to_camera_view(scene, cam_obj, Vector((center.x, center.y, center.z + h_d * 0.55)))
        px, py = int(ndc.x * GW), 92 + int((1.0 - ndc.y) * GH); r_b = 18
        dg.ellipse([px - r_b, py - r_b, px + r_b, py + r_b], fill=(208, 62, 34), outline=(255, 248, 236), width=3)
        tw = dg.textlength(str(idx_p + 1), font=fb)
        dg.text((px - tw * 0.5, py - 11), str(idx_p + 1), fill=(255, 252, 246), font=fb)
        tag = f"{short_labels[idx_p]} ({n_b})"; tw2 = int(dg.textlength(tag, font=fl)) + 12
        dg.rounded_rectangle([px - tw2 // 2, py + r_b + 3, px + tw2 // 2, py + r_b + 22], radius=5, fill=(22, 24, 30))
        dg.text((px - tw2 // 2 + 6, py + r_b + 5), tag, fill=(246, 240, 232), font=fl)

    # Also label the 3 Grove Trunks T1, T2, T3 near their bases!
    for t_i, (_, t_xy, _, _, _) in enumerate(TRUNK_STATIONS):
        ndc = world_to_camera_view(scene, cam_obj, Vector((t_xy.x, t_xy.y, 44.0)))
        px, py = int(ndc.x * GW), 92 + int((1.0 - ndc.y) * GH)
        lbl_t = f"T{t_i+1}"
        dg.rounded_rectangle([px - 18, py - 12, px + 18, py + 12], radius=6, fill=(48, 86, 56), outline=(245, 240, 230), width=2)
        tw = dg.textlength(lbl_t, font=fl); dg.text((px - tw * 0.5, py - 7), lbl_t, fill=(255, 252, 246), font=fl)

    out_g.save(os.path.join(PREVIEWS_DIR, "canopy_assembly_guide.png"), optimize=True)
    if os.path.isfile(guide_raw): os.remove(guide_raw)

    for _, bo in seated_token_objs: bo.hide_render = False
    scene.cycles.samples = 72

    # 3. Close-Up of Timber Creek Footbridge + Sky-Blue Creek + Hollowed Cedar Stump Bowl & Squirrel (ZERO ROCK!)
    scene.render.resolution_x = 1280; scene.render.resolution_y = 980; cam_data.lens = 72.0
    target.location = (24.0, -14.0, 31.5); cam_obj.location = (38.0, -192.0, 96.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_sanctuary_closeup.png")
    bpy.ops.render.render(write_still=True)

    # 4. Open 4-Quadrant Bento Vault in L1 Logger Crib Pot!
    for obj_h in grove_trunks + deck_objs + staging_toks: obj_h.hide_render = True
    for _, bo in seated_token_objs: bo.hide_render = True
    for obj_sh in (soil_lid, creek_ribbon, timber_bridge, stump_squirrel):
        obj_sh.location = Vector((142.0, 56.0, -Z_LID_BOT))

    bento_demos = []; rng_v = random.Random(55)
    for t_k, sx_q, sy_q in [(0, -1, +1), (1, +1, +1), (2, -1, -1), (3, +1, -1)]:
        for k_t in range(25):
            px = sx_q * (9.0 + 44.0 * ((k_t * 0.37) % 1.0)); py = sy_q * (8.0 + 25.0 * (((k_t * 0.61) + 0.17) % 1.0))
            vt = bpy.data.objects.new(f"BD_{t_k}_{k_t}", tok_pool[t_k].data.copy()); bpy.context.collection.objects.link(vt)
            vt.location = (px, py, 4.4 + (k_t // 10) * 3.0)
            vt.rotation_euler = (math.pi + rng_v.uniform(-0.2, 0.2), rng_v.uniform(-0.2, 0.2), rng_v.uniform(0, 6.28))
            assign_mat_smooth(vt, tok_mats[t_k], 36.0); bento_demos.append(vt)

    scene.render.resolution_x = 1350; scene.render.resolution_y = 1080; cam_data.lens = 52.0
    target.location = (24.0, 10.0, 10.0); cam_obj.location = (-12.0, -242.0, 186.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_bento_vault.png")
    bpy.ops.render.render(write_still=True)
    for bd in bento_demos: mbd = bd.data; bpy.data.objects.remove(bd, do_unlink=True); bpy.data.meshes.remove(mbd, do_unlink=True)

    # 5. Clean 7-Plate Exploded Assembly!
    for obj_h in grove_trunks + deck_objs: obj_h.hide_render = False
    for _, bo in seated_token_objs: bo.hide_render = False
    soil_lid.location       = Vector((0.0, 0.0, 30.0))
    creek_ribbon.location   = Vector((0.0, 0.0, 44.0))
    timber_bridge.location  = Vector((0.0, 0.0, 56.0))
    stump_squirrel.location = Vector((0.0, 0.0, 56.0))
    for tr in grove_trunks: tr.location = Vector((0.0, 0.0, 74.0))
    for idx_p in range(len(DECK_SPECS)): deck_objs[idx_p].location = Vector((0.0, 0.0, 104.0 + idx_p * 3.0))
    for m_idx, (p_idx, pos, norm) in enumerate(all_mounts):
        seated_token_objs[m_idx][1].location += Vector((0.0, 0.0, 104.0 + p_idx * 3.0)) + norm * 14.0

    scene.render.resolution_x = 1400; scene.render.resolution_y = 1200; cam_data.lens = 54.0
    target.location = (-2.0, 4.0, 152.0); cam_obj.location = (56.0, -660.0, 265.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_exploded_assembly.png")
    bpy.ops.render.render(write_still=True)
    print("=== [Blender Autumn Woodland Option A v3.5 Complete] ===")


main()
'''

FREECAD_VERIFY_CODE = r'''
import os, sys
FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path: sys.path.append(FREECAD_LIB)
import FreeCAD as App, Mesh

variant_dir = sys.argv[-1]
plates_dir = os.path.join(variant_dir, "plates")
for pl_fn in [
    "plate1_pot_base.stl", "plate2_soil_lid.stl",
    "plate3a_timber_bridge.stl", "plate3b_stump_squirrel.stl",
    "plate4a_tree1_elder.stl", "plate4b_tree2_companion.stl", "plate4c_tree3_sapling.stl",
    "plate5_canopy_pads.stl", "plate7_creek_ribbon.stl",
    "token_sugar_maple.stl", "token_red_maple.stl", "token_ginkgo_fan.stl", "token_paper_birch.stl",
]:
    mp = Mesh.Mesh(os.path.join(plates_dir, pl_fn))
    assert mp.isSolid(), f"FreeCAD Mesh.isSolid() failed on {pl_fn}!"
    assert not mp.hasNonManifolds(), f"FreeCAD Mesh.hasNonManifolds() failed on {pl_fn}!"
    print(f"  [FreeCAD Solid OK] {pl_fn:32s} | {mp.CountFacets:7d} facets | Vol={mp.Volume:9.1f} mm³ | ZMin={mp.BoundBox.ZMin:.4f} mm")

print("[FreeCAD] Verified all 13 plate/token meshes (`isSolid() == True`, `hasNonManifolds() == False`).")
'''


def run_pipeline():
    print(">>> Stage 1: Running Headless Blender 5.0 Autumn Woodland Option A v3.5 Build, Maker's Mark, Audits & Studio Renders...")
    with tempfile.NamedTemporaryFile("w", suffix="_autumn_optA.py", delete=False) as tf:
        tf.write(BLENDER_WORKER_CODE)
        worker_py = tf.name
    try:
        subprocess.run(
            ["blender", "--background", "--python-exit-code", "1", "--python", worker_py, "--", VARIANT_DIR, TOOLS_DIR],
            check=True,
        )
    finally:
        if os.path.isfile(worker_py): os.remove(worker_py)

    print(">>> Stage 2: Verifying Watertightness via FreeCAD (`isSolid()`)...")
    subprocess.run(["python3", "-c", FREECAD_VERIFY_CODE, VARIANT_DIR], check=True)
    print(">>> Stage 3: Running `tools/mesh_audit.py` on Primary Plate Meshes...")
    for fn in ("plate1_pot_base.stl", "plate2_soil_lid.stl", "plate3a_timber_bridge.stl", "plate3b_stump_squirrel.stl",
               "plate4a_tree1_elder.stl", "plate4b_tree2_companion.stl", "plate4c_tree3_sapling.stl",
               "plate5_canopy_pads.stl", "plate7_creek_ribbon.stl"):
        subprocess.run(["python3", os.path.join(TOOLS_DIR, "mesh_audit.py"), os.path.join(PLATES_DIR, fn)], check=True)
    print(">>> Stage 4: Rendering 4-View Orthographic Diagnostic Sheet (`previews/diagnostic_views.png`)...")
    subprocess.run(
        ["python3", os.path.join(TOOLS_DIR, "render_views.py"),
         os.path.join(VARIANT_DIR, "model.stl"), os.path.join(PREVIEWS_DIR, "diagnostic_views.png")],
        check=True,
    )
    print(">>> Stage 5: Packing Single All-in-One 7-Plate `autumn_maple_a1_plates.3mf`...")
    subprocess.run(["python3", os.path.join(VARIANT_DIR, "export_autumn_3mf.py")], check=True)

    print(">>> Stage 6: Cleaning Up Intermediate & Legacy Files...")
    for d_rm in (PLATES_DIR, os.path.join(VARIANT_DIR, "__pycache__")):
        if os.path.isdir(d_rm):
            shutil.rmtree(d_rm)
            print(f"  [Cleaned Intermediate] {os.path.basename(d_rm)}/")

    model_stl_mb = os.path.getsize(os.path.join(VARIANT_DIR, "model.stl")) / (1024 * 1024)
    a3mf_mb = os.path.getsize(os.path.join(VARIANT_DIR, "autumn_maple_a1_plates.3mf")) / (1024 * 1024)
    print(f">>> AUTUMN WOODLAND OPTION A v3.5 COMPLETE! `autumn_maple_a1_plates.3mf`={a3mf_mb:.2f} MiB | `model.stl`={model_stl_mb:.2f} MiB")
    assert model_stl_mb < 40.0 and a3mf_mb < 50.0


if __name__ == "__main__":
    run_pipeline()
