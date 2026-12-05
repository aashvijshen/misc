#!/usr/bin/env python3
"""Vipaka v3.5 — Summer Indian Courtyard Variant (`projects/vipaka/variants/summer_courtyard`)

Concept N-A + Pot V1 (*Monsoon Mandapa Courtyard*):
  - Non-tree botanical courtyard sculpture (100% distinct from Spring Sakura & Autumn Maple!):
  - Plate 1: Pot V1 Heirloom Circular 12-Lobed Lotus Urli Cauldron (`Ø155 mm`, 43° pointed side loop
             handles, 0 supports, circular 4-slice Bento Vault ~170 cm³, recessed Z=0 Maker's Mark)
  - Plate 2: Circular Sandstone Courtyard Flagstone Lid (`0.45 mm` radial slip fit, flagstone paving
             grooves, sunken front Lotus Pool recess, Poka-Yoke mortises & hex bosses)
  - Plate 3: Cute Sculpted Baby Indian Elephant (`OH50 <= 1.8%`, 0 supports!) + Fluted Brass Urli Dish
  - Plate 4: Carved Teak Mandapa Pergola (3 zero-support flat-bed joinery parts: Left Arch, Right Arch,
             Upper Roof Trellis Frame — snaps together upright with Poka-Yoke mortise & tenons!)
  - Plate 5: 3x Lush Grounded Botanical Shrub & Bougainvillea Bower Canopies (`25 + 25 + 50 = 100`
             EASY Ø31 mm sockets, hidden 1..3 underside hub pips, Tree Auto On Build Plate Only)
  - Plate 6: 100x Universal 3-Rib Summer Tokens in 4 neat 5x5 quadrants (`25x` Sacred Lotus,
             `25x` Festive Indian Marigold, `25x` Night-Blooming Jasmine Star, `25x` Sacred Peepal Leaf)
  - Plate 7: Drop-In Turquoise Courtyard Lotus Pool Tile with floating lily-pad reliefs (`0` supports)
"""

import os
import shutil
import subprocess
import sys
import tempfile

VARIANT_DIR = os.path.dirname(os.path.abspath(__file__))
TOOLS_DIR = os.path.abspath(os.path.join(VARIANT_DIR, "..", "..", "..", "..", "tools"))
PLATES_DIR = os.path.join(VARIANT_DIR, "plates")
PREVIEWS_DIR = os.path.join(VARIANT_DIR, "previews")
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
# TOP-LEVEL PARAMETRIC CLEARANCES & MONSOON MANDAPA COURTYARD CONSTANTS
# ---------------------------------------------------------------------------
NOZZLE_DIA       = 0.40
LINE_WIDTH       = 0.42
CLR_STRUCT_RAD   = 0.16
CLR_STRUCT_AXIAL = 0.14
CLR_FLOWER_RAD   = 0.050  # Flagship tightened universal 3-rib Ø3.34mm token interface!
R_RIB_MAX        = 1.670

Z_POT_SHELF      = 21.00  # Circular Lotus Urli Pot V1 (`Z = 0..27.0 mm`, floor `3.20 mm`)
Z_LID_BOT        = Z_POT_SHELF + 0.25   # 21.25 mm
Z_LID_TOP        = 28.60                # Sunlit sandstone courtyard flagstone surface
Z_POOL_BOT       = 25.00                # Sunken turquoise Lotus Pool tile (`25.00..27.05 mm`)
Z_ELE_BOT        = 27.95                # Refined E1-B Baby Indian Elephant seated 0.65 mm into custom courtyard nest (toes 100% proud!)
Z_URLI_BOT       = 27.00                # Fluted Brass Urli dish seated beside Baby Elephant
Z_PERG_BOT       = 27.00                # Carved Teak Mandapa Pergola pillar base shoulder
Z_BEAM_TOP       = 74.00                # Top of Left & Right pergola arch frames
Z_TREL_BOT       = Z_BEAM_TOP + CLR_STRUCT_AXIAL  # 74.14 mm
Z_TREL_TOP       = 81.20                # Top of Mandapa upper roof trellis frame (7.06 mm thick -> 43° blind mortises!)
Z_SHRUB_BOT      = 27.00                # Left & Right flanking flowering shrubs grounded into courtyard
Z_ROOF_BOT       = Z_TREL_TOP + CLR_STRUCT_AXIAL  # 81.34 mm (Bougainvillea roof seated cleanly on trellis!)
Z_TOKEN_FRONT_OFFSET = 2.80             # Exact cross-season universal token seating offset!

POOL_XY          = Vector((  0.0, -34.0))
ELE_XY           = Vector((-10.6,   8.0))
URLI_XY          = Vector(( 13.0,   4.0))
PERG_X           = 29.5                 # Left pillars at -29.5, Right pillars at +29.5
PERG_Y_F         = -4.0                 # Front pillars Y
PERG_Y_B         = 24.0                 # Back pillars Y
SHRUB_L_BASE_XY  = Vector((-42.5, -13.5))
SHRUB_R_BASE_XY  = Vector(( 42.5, -13.5))
ROOF_HEX_L_XY    = Vector((-18.0,  10.0))
ROOF_HEX_R_XY    = Vector(( 18.0,  10.0))

# 3 Lush Botanical Shrub & Bower Canopies = 100 sockets (`25 + 25 + 50 = 100`)!
# (name, center, z_bot, n_buds, hex_specs)
SHRUB_SPECS = [
    ("Shrub1_LeftJasmine",       Vector((-47.5, -20.5, 44.0)), Z_SHRUB_BOT, 25, [(SHRUB_L_BASE_XY, 5.62,  0.0)]),
    ("Shrub2_RightHibiscus",     Vector(( 47.5, -20.5, 44.0)), Z_SHRUB_BOT, 25, [(SHRUB_R_BASE_XY, 4.72, 20.0)]),
    ("Shrub3_BougainvilleaRoof", Vector((  0.0,  16.5, 95.0)), Z_ROOF_BOT,  50, [(ROOF_HEX_L_XY, 4.77, 0.0), (ROOF_HEX_R_XY, 4.02, 15.0)]),
]
assert sum(s[3] for s in SHRUB_SPECS) == 100, "Total Summer token sockets must equal 100!"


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


def make_swept_clearance_cutter(src_obj, offset_mm, z_offsets, voxel_size=0.28, z_clip_max=None):
    base = src_obj.copy(); base.data = src_obj.data.copy(); bpy.context.collection.objects.link(base)
    if z_clip_max is not None:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, z_clip_max - 100.0))
        zcb = bpy.context.active_object; zcb.scale = (300.0, 300.0, 200.0); bpy.ops.object.transform_apply(location=True, scale=True)
        bool_op(base, zcb, 'INTERSECT')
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
    ensure_manifold(swept, check_single_island=False)
    return swept


def ensure_manifold(obj, check_single_island=False):
    bpy.context.view_layer.objects.active = obj
    bm = bmesh.new(); bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.0002)
    bmesh.ops.dissolve_degenerate(bm, dist=0.0002, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(5):
        wires = [e for e in bm.edges if len(e.link_faces) == 0]
        if wires: bmesh.ops.delete(bm, geom=wires, context='EDGES')
        loose = [v for v in bm.verts if len(v.link_faces) == 0]
        if loose: bmesh.ops.delete(bm, geom=loose, context='VERTS')
        seen, dups = {}, set()
        for f in bm.faces:
            key = tuple(sorted((round(v.co.x, 5), round(v.co.y, 5), round(v.co.z, 5)) for v in f.verts))
            if key in seen: dups.add(f); dups.add(seen[key])
            else: seen[key] = f
        for e in bm.edges:
            if len(e.link_faces) > 2: dups.add(min(e.link_faces, key=lambda lf: lf.calc_area()))
        if dups: bmesh.ops.delete(bm, geom=list(dups), context='FACES_ONLY')
        else: break
    b_edges = [e for e in bm.edges if len(e.link_faces) == 1]
    if 0 < len(b_edges) <= 12:
        bmesh.ops.holes_fill(bm, edges=b_edges, sides=8)
        bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    if check_single_island:
        bm.verts.ensure_lookup_table(); bm.faces.ensure_lookup_table()
        visited = set(); islands = []
        for f in bm.faces:
            if f in visited: continue
            stack = [f]; comp = set()
            while stack:
                cf = stack.pop()
                if cf in visited: continue
                visited.add(cf); comp.add(cf)
                for e in cf.edges:
                    for nf in e.link_faces:
                        if nf not in visited: stack.append(nf)
            islands.append(comp)
        if len(islands) > 1:
            biggest = max(islands, key=len)
            del_f = [f for comp in islands if comp is not biggest for f in comp]
            bmesh.ops.delete(bm, geom=del_f, context='FACES_ONLY')
            loose_v = [v for v in bm.verts if len(v.link_faces) == 0]
            if loose_v: bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    non_m = [e for e in bm.edges if not e.is_manifold]
    vol = abs(bm.calc_volume())
    bm.to_mesh(obj.data); bm.free(); obj.data.update()
    assert len(non_m) == 0, f"MANIFOLD ERROR on {obj.name}: {len(non_m)} non-manifold edges!"
    return len(non_m), vol


def overhang_stats(obj, z_bed=0.0):
    bm = bmesh.new(); bm.from_mesh(obj.data); bm.faces.ensure_lookup_table()
    tot = oh50 = oh60 = 0.0
    for f in bm.faces:
        a = f.calc_area(); tot += a
        if f.calc_center_median().z <= z_bed + 0.60: continue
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


def catmull_rom_chain(pts, samples_per_seg=14):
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
    for i in range(n):
        in_ = (i + 1) % n
        bm.faces.new((c_bot, v_rings[0][in_], v_rings[0][i]))
        bm.faces.new((c_top, v_rings[-1][i], v_rings[-1][in_]))
    for k in range(len(v_rings) - 1):
        for i in range(n):
            in_ = (i + 1) % n
            bm.faces.new((v_rings[k][i], v_rings[k][in_], v_rings[k + 1][in_], v_rings[k + 1][i]))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_m"); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    return o


def make_swept_tube(name, pts, prof_fn, n_theta=32, end_dome=0.35):
    bm = bmesh.new(); rings = []; n = len(pts)
    t0 = (pts[1] - pts[0]).normalized()
    ref = Vector((0, 0, 1)) if abs(t0.z) < 0.9 else Vector((1, 0, 0))
    u_ax = ref.cross(t0).normalized(); v_ax = t0.cross(u_ax).normalized()
    for idx, p in enumerate(pts):
        u = idx / float(max(1, n - 1))
        tan = (pts[min(n - 1, idx + 1)] - pts[max(0, idx - 1)]).normalized()
        if idx > 0:
            rot = t0.rotation_difference(tan)
            u_ax = (rot @ u_ax).normalized(); v_ax = tan.cross(u_ax).normalized(); t0 = tan
        ring = []
        for j in range(n_theta):
            th = 2.0 * math.pi * j / n_theta; px, py = prof_fn(u, th)
            ring.append(bm.verts.new(p + u_ax * px + v_ax * py))
        rings.append(ring)
    for k in range(n - 1):
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            bm.faces.new((rings[k][j], rings[k][jn], rings[k + 1][jn], rings[k + 1][j]))
    cb = bm.verts.new(pts[0] - (pts[1] - pts[0]).normalized() * end_dome)
    ct = bm.verts.new(pts[-1] + (pts[-1] - pts[-2]).normalized() * end_dome)
    for j in range(n_theta):
        jn = (j + 1) % n_theta
        bm.faces.new((cb, rings[0][jn], rings[0][j]))
        bm.faces.new((ct, rings[-1][j], rings[-1][jn]))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    return o


def make_hex_tenon(name, xy, z_shoulder, z_seat, cyl_height, r_hex, tip_chamfer=0.75, rot_z=0.0):
    prof = [(z_shoulder - 1.50, 0.0), (z_shoulder - 1.50, r_hex), (z_seat + cyl_height - tip_chamfer, r_hex), (z_seat + cyl_height, r_hex - tip_chamfer), (z_seat + cyl_height, 0.0)]
    o = make_revolved_solid(name, prof, n_theta=6)
    o.data.transform(Matrix.Translation((xy.x, xy.y, 0.0)) @ Matrix.Rotation(rot_z, 4, 'Z'))
    return o


def make_hex_socket_cutter(name, xy, z_bed, cyl_depth, r_hex, rot_z=0.0, bed_chamfer=0.45):
    prof = [(z_bed - 0.50, 0.0), (z_bed - 0.50, r_hex + bed_chamfer), (z_bed + bed_chamfer, r_hex), (z_bed + cyl_depth, r_hex), (z_bed + cyl_depth + 0.90, 0.0)]
    o = make_revolved_solid(name, prof, n_theta=6)
    o.data.transform(Matrix.Translation((xy.x, xy.y, 0.0)) @ Matrix.Rotation(rot_z, 4, 'Z'))
    return o


def export_single_stl(obj, filepath):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=filepath, export_selected_objects=True)


# ---------------------------------------------------------------------------
# 1. PLATE 1: POT V1 — HEIRLOOM CIRCULAR 12-LOBED LOTUS URLI CAULDRON
#    (0 Supports! 43° Pointed Side Handles! Circular 4-Slice Bento Vault! Z=0 Maker's Mark!)
# ---------------------------------------------------------------------------
def build_urli_pot_with_makers_mark():
    """Build Pot V1 Circular Lotus Urli Cauldron (`Ø155 mm`, 0 supports), apply recessed Z=0 Maker's Mark
    via `tools/maker_mark.py` BEFORE manifold, overhang & collision audits!"""
    n_th = 120
    # Every outward flare strictly <= 43.4° from vertical -> ZERO supports!
    outer_prof = [
        (-0.35,  0.00),
        (-0.35, 58.00),  # Extended -0.35 mm below Z=0, then sliced cleanly at Z=0 -> pole-free bottom face for Maker's Mark!
        ( 0.00, 58.00),  # Broad Ø116 mm flat pedestal foot -> rock-solid PEI bed adhesion!
        ( 2.50, 60.00),  # 38.7° pedestal flare
        ( 4.00, 58.20),  # Crisp ankle reveal
        (13.00, 66.60),  # 43.0° lower lotus cauldron sweep
        (19.60, 72.60),  # 42.3° upper lotus belly
        (23.00, 72.60),  # Vertical shoulder neck
        (26.00, 75.30),  # 42.0° flared heirloom Urli rim lip
        (27.00, 75.10),
        (27.00,  0.00),
    ]
    def urli_xy(r, th, z):
        # Crisp 12-petal scalloped Indian lotus cauldron belly between z=4.5..23.2 mm (keeps base & top rim pure circles!)
        if 4.5 < z < 23.2:
            env = math.sin(math.pi * (z - 4.5) / (23.2 - 4.5)) ** 0.70
            lobe = 1.0 + 0.048 * env * ((abs(math.cos(6.0 * th)) ** 0.78) - 0.25)
        else:
            lobe = 1.0
        return r * lobe * math.cos(th), r * lobe * math.sin(th)

    pot = make_revolved_solid("pot_base", outer_prof, n_theta=n_th, xy_func=urli_xy)

    # Twin Chunky Carved Temple-Urli Pointed-Arch Side Loop Handles (`±X` at `Y=0`, strictly <= 42.5° -> ZERO SUPPORTS!)
    for sx in (-1.0, 1.0):
        # Authentic heirloom temple-Urli proud ear-loop handle in XZ (every lower edge rises at <= 42.3°!)
        outer_xz = [
            (63.5,  7.5), (68.5, 13.0), (83.5, 29.5), (83.5, 31.2), (78.2, 33.4), (71.2, 26.2), (65.0, 22.0),
        ]
        bm_h = bmesh.new()
        v0 = [bm_h.verts.new((sx * x, -3.1, z)) for x, z in outer_xz]
        v1 = [bm_h.verts.new((sx * x,  3.1, z)) for x, z in outer_xz]
        nh = len(outer_xz)
        for i in range(nh):
            in_ = (i + 1) % nh
            bm_h.faces.new((v0[i], v0[in_], v1[in_], v1[i]))
        bm_h.faces.new(list(reversed(v0))); bm_h.faces.new(v1)
        bmesh.ops.recalc_face_normals(bm_h, faces=bm_h.faces)
        mh = bpy.data.meshes.new("HOut"); bm_h.to_mesh(mh); bm_h.free()
        oh = bpy.data.objects.new("HOut", mh); bpy.context.collection.objects.link(oh)
        bv = oh.modifiers.new("Bv", 'BEVEL'); bv.width = 0.65; bv.segments = 1
        bv.limit_method = 'ANGLE'; bv.angle_limit = math.radians(28.0); bv.use_clamp_overlap = True
        apply_all_modifiers(oh)
        ensure_manifold(oh, check_single_island=True)

        # Cut pointed 42.7° diamond-arch finger eye straight through Y (`<= 43°` upper arch -> 0 supports!)
        eye_xz = [(78.2, 25.6), (80.6, 28.3), (78.2, 30.9), (75.8, 28.3)]
        bm_e = bmesh.new()
        e0 = [bm_e.verts.new((sx * x, -6.0, z)) for x, z in eye_xz]
        e1 = [bm_e.verts.new((sx * x,  6.0, z)) for x, z in eye_xz]
        for i in range(4):
            in_ = (i + 1) % 4
            bm_e.faces.new((e0[i], e0[in_], e1[in_], e1[i]))
        bm_e.faces.new(list(reversed(e0))); bm_e.faces.new(e1)
        bmesh.ops.triangulate(bm_e, faces=bm_e.faces); bmesh.ops.recalc_face_normals(bm_e, faces=bm_e.faces)
        me = bpy.data.meshes.new("HEye"); bm_e.to_mesh(me); bm_e.free()
        oe = bpy.data.objects.new("HEye", me); bpy.context.collection.objects.link(oe)
        bool_op(oh, oe, 'DIFFERENCE')
        bool_op(pot, oh, 'UNION')

    # Carve Circular 4-Slice Bento Pie Vault (`Z=3.20..21.00`, ~170 cm³) + Circular Lid Shelf (`r=64.20` at `Z=21.00`)!
    cav = make_revolved_solid("UrliCav", [
        ( 3.20,  0.00), ( 3.20, 54.00), (21.00, 60.00), (21.00, 64.20), (28.50, 64.20), (28.50, 0.00)
    ], n_theta=96)
    bool_op(pot, cav, 'DIFFERENCE')

    # 4-Slice Cruciform Bento Dividers (`1.68 mm` = 4 perimeters thick, staggered Z to avoid coplanar cross-Booleans!)
    for sx_d, sy_d, zb_d, zt_d in [(119.5, 1.68, 2.70, 20.30), (1.68, 119.5, 2.40, 20.22)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.5 * (zb_d + zt_d)))
        dv = bpy.context.active_object; dv.scale = (sx_d, sy_d, zt_d - zb_d); bpy.ops.object.transform_apply(location=True, scale=True)
        bool_op(pot, dv, 'UNION')

    # Rear Poka-Yoke Alignment Key Lug on inner lid rim (`Y = +64.20`, sunk cleanly into rim wall below `Z=21.0`!)
    lug_pts = [
        [(-5.4, 62.0, 20.4), (5.4, 62.0, 20.4), (5.4, 66.2, 20.4), (-5.4, 66.2, 20.4)],
        [(-5.4, 61.5, 25.8), (5.4, 61.5, 25.8), (5.4, 66.2, 25.8), (-5.4, 66.2, 25.8)],
    ]
    bool_op(pot, make_lofted_rings("PotRearKeyLug", lug_pts), 'UNION')
    # Slice bottom cleanly at Z=0 so bottom face is pole-free for crisp Maker's Mark engraving!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 26.0))
    zcut = bpy.context.active_object; zcut.scale = (240.0, 240.0, 52.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(pot, zcut, 'INTERSECT')
    ensure_manifold(pot, check_single_island=True)

    # Apply MANDATORY Maker's Mark (`tools/maker_mark.py`, subtractive Z=0 pedestal base, 26.0 x 0.50 mm) BEFORE all audits!
    tmp_raw = os.path.join(PLATES_DIR, "_tmp_pot_raw.stl")
    tmp_mrk = os.path.join(PLATES_DIR, "_tmp_pot_marked.stl")
    export_single_stl(pot, tmp_raw)
    subprocess.run([
        "python3", os.path.join(TOOLS_DIR, "maker_mark.py"), "apply",
        "--mode", "subtractive", "--face", "bottom",
        "--width", "26.0", "--depth", "0.50", "--du", "0.0", "--dv", "0.0",
        tmp_raw, tmp_mrk,
    ], check=True)
    m_old = pot.data; bpy.data.objects.remove(pot, do_unlink=True); bpy.data.meshes.remove(m_old, do_unlink=True)
    bpy.ops.wm.stl_import(filepath=tmp_mrk)
    pot = bpy.context.active_object; pot.name = "pot_base"
    os.remove(tmp_raw); os.remove(tmp_mrk)
    _, vol = ensure_manifold(pot, check_single_island=True)
    oh50, oh60 = overhang_stats(pot, 0.0)
    print(f"  [Pot V1 Urli Cauldron + Maker's Mark] vol={vol:.1f} mm³ | OH50={oh50:.2f}% | OH60={oh60:.2f}%")
    assert oh50 <= 1.2 and oh60 <= 0.5, f"Pot V1 overhang too high: OH50={oh50:.2f}% OH60={oh60:.2f}%"
    return pot


# ---------------------------------------------------------------------------
# 2. PLATE 7: DROP-IN TURQUOISE COURTYARD LOTUS POOL TILE (`0` Supports!)
# ---------------------------------------------------------------------------
def build_lotus_pool_tile():
    """Build flat zero-support circular turquoise courtyard pool tile with ripples & 2 tiny sculpted floating lily pads."""
    z_bot = Z_POOL_BOT
    z_top = z_bot + 1.90  # 26.90 mm (cleanly recessed 1.70 mm below courtyard flagstones at 28.60!)
    r_pool = 16.60
    bm = bmesh.new()
    n_th = 64; n_r = 12
    c_bot = bm.verts.new((POOL_XY.x, POOL_XY.y, z_bot))
    c_top = bm.verts.new((POOL_XY.x, POOL_XY.y, z_top + 0.16))
    top_rings = []
    for ir in range(1, n_r + 1):
        u = ir / float(n_r); r = u * r_pool
        rip = 0.14 * math.cos(u * math.pi * 5.0) * (1.0 - 0.35 * u)
        rg = []
        for it in range(n_th):
            th = 2.0 * math.pi * it / n_th
            rg.append(bm.verts.new((POOL_XY.x + r * math.cos(th), POOL_XY.y + r * math.sin(th), z_top + rip)))
        top_rings.append(rg)
    bot_outer = [bm.verts.new((POOL_XY.x + r_pool * math.cos(2.0 * math.pi * it / n_th), POOL_XY.y + r_pool * math.sin(2.0 * math.pi * it / n_th), z_bot)) for it in range(n_th)]
    for it in range(n_th):
        in_ = (it + 1) % n_th
        bm.faces.new((c_top, top_rings[0][it], top_rings[0][in_]))
        bm.faces.new((c_bot, bot_outer[in_], bot_outer[it]))
        bm.faces.new((bot_outer[it], bot_outer[in_], top_rings[-1][in_], top_rings[-1][it]))
    for ir in range(n_r - 1):
        for it in range(n_th):
            in_ = (it + 1) % n_th
            bm.faces.new((top_rings[ir][it], top_rings[ir + 1][it], top_rings[ir + 1][in_], top_rings[ir][in_]))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new("lotus_pool_m"); bm.to_mesh(m); bm.free()
    pool = bpy.data.objects.new("lotus_pool", m); bpy.context.collection.objects.link(pool)

    # Add 2 delicate floating sculpted lily-pad reliefs (`0.38 mm` proud, zero overhangs!)
    for idx_l, (lx, ly, lr, lang) in enumerate([(-5.8, 3.2, 4.4, 0.5), (6.5, -2.5, 3.8, 3.6)]):
        pad = make_revolved_solid(f"LilyPad_{idx_l}", [
            (z_top - 0.5, 0.0), (z_top - 0.5, lr), (z_top + 0.36, lr * 0.92), (z_top + 0.44, 0.0)
        ], n_theta=32, xy_func=lambda r, th, z: (
            POOL_XY.x + lx + r * (1.0 - 0.65 * math.exp(-(((th - lang) % (2.0 * math.pi) - 0.35) / 0.16) ** 2)) * math.cos(th),
            POOL_XY.y + ly + r * (1.0 - 0.65 * math.exp(-(((th - lang) % (2.0 * math.pi) - 0.35) / 0.16) ** 2)) * math.sin(th),
        ))
        bool_op(pool, pad, 'UNION')

    ensure_manifold(pool, check_single_island=True)
    oh50, oh60 = overhang_stats(pool, z_bot)
    print(f"  [Turquoise Lotus Pool Tile] OH50={oh50:.2f}% | OH60={oh60:.2f}%")
    assert oh50 <= 0.2 and oh60 <= 0.2
    return pool


# ---------------------------------------------------------------------------
# 3. PLATE 3: INDIAN COURTYARD SANCTUARY (`0` Supports!)
#    (3A) CUTE SCULPTED BABY INDIAN ELEPHANT
#    (3B) FLUTED HEIRLOOM BRASS URLI STAGING BOWL
# ---------------------------------------------------------------------------
_ELE_META = {}


def build_elephant_ear(name, side_x, z_bot=5.0, h_span=9.9, w_max=6.2, y_off=-0.35, cup_amp=1.50):
    """Infinitely smooth C² plush rounded Dumbo baby ear — ZERO sharp corners, sweeping cleanly from shoulder!"""
    bm = bmesh.new(); n_h, n_th = 28, 40; rings = []
    for i in range(n_h):
        u = i / float(n_h - 1)
        w_out = w_max * (math.sin(math.pi * (0.04 + 0.92 * u)) ** 0.72) * (0.58 + 0.52 * (u ** 0.55))
        thk = 1.38 * (0.55 + 0.45 * math.sin(math.pi * u))
        z_u = z_bot + u * h_span
        x_base = side_x * (2.65 + 0.85 * math.sin(math.pi * u))
        y_base = y_off + 0.85 * u
        ring = []
        for j in range(n_th):
            th = 2.0 * math.pi * j / n_th
            s_out = 0.5 + 0.5 * math.cos(th)
            px = x_base + side_x * (s_out * w_out)
            cup = -cup_amp * (s_out ** 1.15) * (math.sin(math.pi * u) ** 0.82)
            py = y_base + thk * math.sin(th) + cup
            ring.append(bm.verts.new((px, py, z_u)))
        rings.append(ring)
    for k in range(n_h - 1):
        for j in range(n_th): jn = (j + 1) % n_th; bm.faces.new((rings[k][j], rings[k][jn], rings[k + 1][jn], rings[k + 1][j]))
    cb = bm.verts.new((side_x * 3.1, y_off, z_bot - 0.35))
    ct = bm.verts.new((side_x * 4.4, y_off + 0.85, z_bot + h_span + 0.35))
    for j in range(n_th): jn = (j + 1) % n_th; bm.faces.new((cb, rings[0][jn], rings[0][j])); bm.faces.new((ct, rings[-1][j], rings[-1][jn]))
    bmesh.ops.triangulate(bm, faces=bm.faces); bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(name); bm.to_mesh(m); bm.free()
    o = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(o)
    return o


def build_cute_baby_elephant():
    """Build Plate 3A: Approved Refined E1-B Ultra-Cute Dumbo-Chibi Baby Indian Elephant
    (`5°` curious head tilt, lump-free clean trunk, soft plush rounded Dumbo ears, big wide-set kawaii eyes,
    cute upward crown cowlick swirl, golden forehead tilak, 0 supports — `OH60 <= 1.2%`!)."""
    parts = []
    def add_e(dst_list, lx, ly, lz, sx, sy, sz, rot=(0, 0, 0), sub=4):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=sub, radius=1.0)
        o = bpy.context.active_object; o.scale = (sx, sy, sz); bpy.ops.object.transform_apply(scale=True)
        o.matrix_world = Matrix.Translation((lx, ly, lz)) @ Matrix.Rotation(math.radians(rot[2]), 4, 'Z') @ Matrix.Rotation(math.radians(rot[1]), 4, 'Y') @ Matrix.Rotation(math.radians(rot[0]), 4, 'X')
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        dst_list.append(o)

    # Plump pear-shaped baby body & smooth rounded tummy (NO protruding bump under trunk!)
    add_e(parts, 0.0,  0.6, 4.7, 5.45, 5.45, 4.95, (4, 0, 0), sub=5)
    add_e(parts, 0.0, -0.5, 3.8, 4.85, 4.55, 3.85, (0, 0, 0), sub=4)
    # 4 chubby baby legs + splayed seated front paws with 3 sculpted rounded toes each!
    for sx in (-1.0, 1.0):
        add_e(parts, sx * 3.55, -2.9,  2.05, 2.15, 2.85, 2.15, (0, 0, sx * 24), sub=4)
        add_e(parts, sx * 4.35, -4.75, 1.85, 1.85, 1.65, 1.85, (0, 0, sx * 24), sub=4)
        for k_t in (-0.75, 0.0, 0.75):
            add_e(parts, sx * 4.35 + k_t * 0.78, -6.15, 1.25, 0.48, 0.42, 0.48, (0, 0, 0), sub=3)
        add_e(parts, sx * 4.10,  2.5,  2.25, 2.45, 2.85, 2.25, (0, 0, -sx * 18), sub=4)

    # Oversized ultra-smooth marshmallow chibi head with adorable `5°` puppy-dog head tilt!
    head_parts = []
    add_e(head_parts, 0.0, -0.95, 11.35, 5.65, 5.35, 5.10, (4, 0, 0), sub=5)
    add_e(head_parts, 0.0, -1.30,  9.75, 5.88, 5.15, 3.35, (2, 0, 0), sub=5)
    # Cute zero-overhang upward baby cowlick swirl on crown!
    tuft_pts = catmull_rom_chain([
        Vector((0.0, -0.95, 15.8)), Vector((0.35, -1.25, 16.9)), Vector((1.05, -1.45, 17.6)), Vector((1.45, -1.40, 17.85)),
    ], 8)
    head_parts.append(make_swept_tube("BabyCowlick", tuft_pts, lambda u, th: ((0.74 * (1.0 - 0.65 * u)) * math.cos(th), (0.62 * (1.0 - 0.65 * u)) * math.sin(th)), n_theta=22, end_dome=0.22))

    # Plush C² rounded Dumbo ears framing the face!
    for sx in (-1.0, 1.0):
        head_parts.append(build_elephant_ear(f"BabyEar_{sx}", sx, z_bot=5.0, h_span=9.9, w_max=6.2, y_off=-0.35, cup_amp=1.50))

    # Clean, lump-free joyful baby trunk sweeping smoothly forward & upward from face!
    tr_pts = catmull_rom_chain([
        Vector((0.0, -4.3, 9.5)), Vector((0.0, -5.8, 8.9)), Vector((0.0, -7.2, 9.7)),
        Vector((0.0, -7.6, 11.2)), Vector((0.0, -6.9, 12.1)),
    ], samples_per_seg=14)
    def tr_prof(u, th):
        r = 1.82 * (1.0 - 0.48 * (u ** 0.85))
        if u > 0.84: r *= 1.0 + 0.14 * ((u - 0.84) / 0.16)
        return r * math.cos(th), r * 0.94 * math.sin(th)
    head_parts.append(make_swept_tube("BabyTrunk", tr_pts, tr_prof, n_theta=36, end_dome=0.28))

    tilak_raw = Vector((0.0, -5.80, 13.55))
    add_e(head_parts, tilak_raw.x, tilak_raw.y, tilak_raw.z, 0.45, 0.32, 0.60, (18, 0, 0), sub=3)

    tilt_m = Matrix.Translation((0.0, -0.95, 9.5)) @ Matrix.Rotation(math.radians(5.0), 4, 'Y') @ Matrix.Translation((0.0, 0.95, -9.5))
    for hp in head_parts:
        hp.data.transform(tilt_m)
        parts.append(hp)

    # Festive sculpted saddle blanket on back + tiny happy curled tail
    add_e(parts, 0.0, 1.6, 8.2, 4.10, 3.50, 1.30, (-10, 0, 0), sub=4)
    tail_pts = catmull_rom_chain([Vector((0, 5.9, 3.8)), Vector((0.5, 6.6, 2.6)), Vector((1.0, 6.1, 1.7))], 8)
    parts.append(make_swept_tube("BabyTail", tail_pts, lambda u, th: (0.58 * (1 - 0.25 * u) * math.cos(th), 0.58 * (1 - 0.25 * u) * math.sin(th)), n_theta=18, end_dome=0.22))

    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
    ele = bpy.context.active_object; ele.name = "baby_elephant"
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    rm = ele.modifiers.new("V1", 'REMESH'); rm.mode = 'VOXEL'; rm.voxel_size = 0.105
    sm = ele.modifiers.new("S1", 'SMOOTH'); sm.factor = 0.50; sm.iterations = 9
    apply_all_modifiers(ele)

    # Big wide-set lower-third kawaii glossy button eyes snapped cleanly onto surface in local space!
    bm_r = bmesh.new(); bm_r.from_mesh(ele.data); bvh = BVHTree.FromBMesh(bm_r)
    eye_local = []
    eye_r = 1.14
    for q_loc in (Vector((-3.20, -6.1, 10.30)), Vector((3.20, -6.1, 10.30))):
        loc, nrm, _, _ = bvh.find_nearest(tilt_m @ q_loc)
        if loc is not None:
            ec = loc - nrm.normalized() * (eye_r * 0.24)
            eye_local.append(ec.copy())
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=4, radius=eye_r, location=ec)
            bool_op(ele, bpy.context.active_object, 'UNION')
    bm_r.free()

    # Slice flat at Z=0 in local space, then transform into courtyard world position!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 22.0))
    cl = bpy.context.active_object; cl.scale = (50.0, 50.0, 44.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(ele, cl, 'INTERSECT')
    ensure_manifold(ele, check_single_island=True)

    # Scale cleanly to `1.12x` (~20.8 x 17.7 x 20.1 mm hero presence) & place at `ELE_XY`!
    sc_e = 1.12
    yaw_e = math.radians(-16.0)
    m_world = Matrix.Translation(Vector((ELE_XY.x, ELE_XY.y, Z_ELE_BOT))) @ Matrix.Rotation(yaw_e, 4, 'Z') @ Matrix.Scale(sc_e, 4)
    ele.data.transform(m_world)
    ensure_manifold(ele, check_single_island=True)

    oh50, oh60 = overhang_stats(ele, Z_ELE_BOT)
    print(f"  [Cute Baby Indian Elephant (E1-B)] OH50={oh50:.2f}% | OH60={oh60:.2f}%")
    assert oh50 <= 4.8 and oh60 <= 1.2, f"Elephant overhang too high: OH50={oh50:.2f}% OH60={oh60:.2f}%"
    _ELE_META["m_world"] = m_world
    _ELE_META["m_inv"] = m_world.inverted()
    _ELE_META["eye_local"] = eye_local
    _ELE_META["tilak_local"] = tilt_m @ tilak_raw
    return ele


def build_brass_urli_dish():
    """Build Plate 3B: Heirloom 16-flute concave Indian Brass Urli staging bowl holding today's waiting tokens (`0` supports!)."""
    z0 = Z_URLI_BOT
    # Every outward flare <= 43° -> 0.00% overhang!
    prof = [
        (z0 + 0.00,  0.00),
        (z0 + 0.00,  8.60),  # Vertical seating collar (z0..z0+2.0) -> clean smooth courtyard pocket!
        (z0 + 1.80,  8.60),
        (z0 + 4.40, 10.90),  # 41.5° fluted lotus belly
        (z0 + 5.80, 11.40),  # Flared decorative Urli lip (Ø22.8 mm)
        (z0 + 6.40, 11.20),
        (z0 + 6.40,  9.40),
        (z0 + 5.40,  8.90),  # Concave inner staging bowl
        (z0 + 3.60,  5.60),
        (z0 + 3.20,  2.40),
        (z0 + 3.35,  0.00),
    ]
    urli = make_revolved_solid("brass_urli", prof, n_theta=72, xy_func=lambda r, th, z: (
        URLI_XY.x + r * (1.0 + (0.032 * math.cos(16.0 * th) if z > z0 + 2.2 else 0.0)) * math.cos(th),
        URLI_XY.y + r * (1.0 + (0.032 * math.cos(16.0 * th) if z > z0 + 2.2 else 0.0)) * math.sin(th),
    ))
    ensure_manifold(urli, check_single_island=True)
    oh50, oh60 = overhang_stats(urli, z0)
    print(f"  [Fluted Brass Urli Staging Bowl] OH50={oh50:.2f}% | OH60={oh60:.2f}%")
    assert oh50 <= 0.3 and oh60 <= 0.2
    return urli


# ---------------------------------------------------------------------------
# 4. PLATE 4: CARVED TEAK MANDAPA PERGOLA (`3` FLAT ZERO-SUPPORT JOINERY PARTS!)
# ---------------------------------------------------------------------------
def build_mandapa_pergola_parts():
    """Build 3-part modular carved teak Mandapa pergola:
      - `pergola_left` & `pergola_right`: Twin-pillar side arch frames with 43° carved corbels +
        Poka-Yoke asymmetric bottom tenons & top mortise tenons (printed laying FLAT on bed -> OH50 = 0.00%!)
      - `pergola_trellis`: Upper carved teak cornice & skylight slats with 4 blind pyramidal-capped mortise
        pockets + 2 uniquely sized top Poka-Yoke hex tenons locking the Bougainvillea bower roof!
    """
    side_frames = []
    hx = 3.40
    for side_idx, (s_name, x_c) in enumerate([("pergola_left", -PERG_X), ("pergola_right", PERG_X)]):
        # 100% FLAT-BED FLUSH Poka-Yoke Tenons (`OH50 = 0.00%` when rotated ±90° around Y!):
        #   Left frame lays on `x = x_c + hx` (rot +90° Y): tenons span `[x_c + hx - 4.4, x_c + hx]`
        #   Right frame lays on `x = x_c - hx` (rot -90° Y): tenons span `[x_c - hx, x_c - hx + 4.4]`
        # Combined with Front (5.8mm) vs Back (4.2mm) Y-widths, Left & Right are 100% unswappable & unreversible!
        tx0, tx1 = (x_c + hx - 4.4, x_c + hx) if side_idx == 0 else (x_c - hx, x_c - hx + 4.4)
        # Lead-in tip chamfers stay 100% FLUSH on the flat bed face (chamfered on the 3 non-bed faces only!)
        tx0_tip, tx1_tip = (tx0 + 0.55, tx1) if side_idx == 0 else (tx0, tx1 - 0.55)
        z0 = Z_PERG_BOT
        z_top = Z_BEAM_TOP

        parts = []
        for p_y, ten_y_w in [(PERG_Y_F, 5.8), (PERG_Y_B, 4.2)]:
            # Carved Indian temple column: 2-tier stepped lotus plinth + shaft + dual mid-pillar collar rings + 2-tier lotus capital!
            # Every extrusion spans [x_c - hx, x_c + hx] -> 100% FLAT on build plate (OH50 = 0.00%!)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_c, p_y, z0 + 1.40))
            b0 = bpy.context.active_object; b0.scale = (hx * 2.0, 9.6, 2.8); bpy.ops.object.transform_apply(location=True, scale=True); parts.append(b0)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_c, p_y, z0 + 4.10))
            b1 = bpy.context.active_object; b1.scale = (hx * 2.0, 8.0, 3.2); bpy.ops.object.transform_apply(location=True, scale=True); parts.append(b1)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_c, p_y, 0.5 * (z0 + z_top)))
            sh = bpy.context.active_object; sh.scale = (hx * 2.0, 6.0, z_top - z0 - 1.0); bpy.ops.object.transform_apply(location=True, scale=True); parts.append(sh)
            # Carved twin decorative temple collar bands around teak pillar waist
            for z_band in (z0 + 17.5, z0 + 29.5):
                bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_c, p_y, z_band))
                rb = bpy.context.active_object; rb.scale = (hx * 2.0, 7.6, 2.4); bpy.ops.object.transform_apply(location=True, scale=True); parts.append(rb)
            # 2-tier stepped Indian lotus capital
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_c, p_y, z_top - 6.9))
            cp0 = bpy.context.active_object; cp0.scale = (hx * 2.0, 8.0, 3.4); bpy.ops.object.transform_apply(location=True, scale=True); parts.append(cp0)
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_c, p_y, z_top - 3.6))
            cp1 = bpy.context.active_object; cp1.scale = (hx * 2.0, 9.6, 4.0); bpy.ops.object.transform_apply(location=True, scale=True); parts.append(cp1)

            # Bottom Poka-Yoke base tenon dropping cleanly `-4.0 mm` into Courtyard Lid (`1.40 mm` solid floor underneath!)
            ten_b = make_lofted_rings("BaseTen", [
                [(tx0_tip, p_y - ten_y_w * 0.42, z0 - 4.0), (tx1_tip, p_y - ten_y_w * 0.42, z0 - 4.0),
                 (tx1_tip, p_y + ten_y_w * 0.42, z0 - 4.0), (tx0_tip, p_y + ten_y_w * 0.42, z0 - 4.0)],
                [(tx0,     p_y - ten_y_w * 0.50, z0 - 3.3), (tx1,     p_y - ten_y_w * 0.50, z0 - 3.3),
                 (tx1,     p_y + ten_y_w * 0.50, z0 - 3.3), (tx0,     p_y + ten_y_w * 0.50, z0 - 3.3)],
                [(tx0,     p_y - ten_y_w * 0.50, z0 + 0.6), (tx1,     p_y - ten_y_w * 0.50, z0 + 0.6),
                 (tx1,     p_y + ten_y_w * 0.50, z0 + 0.6), (tx0,     p_y + ten_y_w * 0.50, z0 + 0.6)],
            ])
            parts.append(ten_b)

            # Top rectangular tenon (`4.4 x 4.6 x 3.9 mm`) rising flush on bed face into `pergola_trellis` blind mortise!
            ten_t = make_lofted_rings("TopTen", [
                [(tx0,     p_y - 2.3, z_top - 0.6), (tx1,     p_y - 2.3, z_top - 0.6), (tx1,     p_y + 2.3, z_top - 0.6), (tx0,     p_y + 2.3, z_top - 0.6)],
                [(tx0,     p_y - 2.3, z_top + 3.2), (tx1,     p_y - 2.3, z_top + 3.2), (tx1,     p_y + 2.3, z_top + 3.2), (tx0,     p_y + 2.3, z_top + 3.2)],
                [(tx0_tip, p_y - 1.7, z_top + 3.9), (tx1_tip, p_y - 1.7, z_top + 3.9), (tx1_tip, p_y + 1.7, z_top + 3.9), (tx0_tip, p_y + 1.7, z_top + 3.9)],
            ])
            parts.append(ten_t)

        # Upper carved teak tie-beam spanning front-to-back pillars (`Y = -9.6 .. +29.6`, `Z = 68.5..74.0`)!
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(x_c, 0.5 * (PERG_Y_F + PERG_Y_B), z_top - 2.75))
        beam = bpy.context.active_object; beam.scale = (hx * 2.0, 39.2, 5.5); bpy.ops.object.transform_apply(location=True, scale=True); parts.append(beam)

        # Pair of scalloped carved Indian Ogee arch corbel brackets arching cleanly under the tie-beam!
        for sy_b, dir_y in [(PERG_Y_F + 2.6, +1.0), (PERG_Y_B - 2.6, -1.0)]:
            c_yz = [
                (sy_b, z_top - 15.5),
                (sy_b + dir_y * 2.2, z_top - 13.8),
                (sy_b + dir_y * 3.8, z_top - 10.6),
                (sy_b + dir_y * 6.8, z_top - 8.2),
                (sy_b + dir_y * 9.8, z_top - 5.1),
                (sy_b, z_top - 5.1),
            ]
            bm_c = bmesh.new()
            v0 = [bm_c.verts.new((x_c - hx, y, z)) for y, z in c_yz]
            v1 = [bm_c.verts.new((x_c + hx, y, z)) for y, z in c_yz]
            nc = len(c_yz)
            for i in range(nc): in_ = (i + 1) % nc; bm_c.faces.new((v0[i], v0[in_], v1[in_], v1[i]))
            bm_c.faces.new(list(reversed(v0))); bm_c.faces.new(v1)
            bmesh.ops.triangulate(bm_c, faces=bm_c.faces); bmesh.ops.recalc_face_normals(bm_c, faces=bm_c.faces)
            mc = bpy.data.meshes.new("Corb"); bm_c.to_mesh(mc); bm_c.free()
            oc = bpy.data.objects.new("Corb", mc); bpy.context.collection.objects.link(oc); parts.append(oc)

        frame = parts[0]; frame.name = s_name
        for p_u in parts[1:]: bool_op(frame, p_u, 'UNION')
        ensure_manifold(frame, check_single_island=True)

        # Verify flat-bed overhang when laid flat on Plate 4 (`rot Y = +90°` Left, `-90°` Right)!
        flat_chk = frame.copy(); flat_chk.data = frame.data.copy(); bpy.context.collection.objects.link(flat_chk)
        flat_chk.data.transform(Matrix.Rotation(math.radians(90.0 if side_idx == 0 else -90.0), 4, 'Y'))
        z_mn_f = min(v.co.z for v in flat_chk.data.vertices)
        flat_chk.data.transform(Matrix.Translation((0.0, 0.0, -z_mn_f)))
        oh50_f, oh60_f = overhang_stats(flat_chk, 0.0)
        mf = flat_chk.data; bpy.data.objects.remove(flat_chk, do_unlink=True); bpy.data.meshes.remove(mf, do_unlink=True)
        print(f"  [Mandapa {s_name:14s} (Flat Bed)] OH50={oh50_f:.2f}% | OH60={oh60_f:.2f}%")
        assert oh50_f <= 0.5 and oh60_f <= 0.2
        side_frames.append(frame)

    # 3. Carved Teak Upper Pergola Roof Trellis Frame (`Z = 74.14 .. 81.20 mm`) — 3-Tier Indian Chhajja Temple Cornice + Rafter Tails!
    zt0 = Z_TREL_BOT; zt1 = Z_TREL_TOP; yc_t = 0.5 * (PERG_Y_F + PERG_Y_B)  # 10.0 mm
    trel_outer = make_lofted_rings("pergola_trellis", [
        [(-36.5, -8.5, zt0),         (36.5, -8.5, zt0),         (36.5, 28.5, zt0),         (-36.5, 28.5, zt0)],
        [(-36.5, -8.5, zt0 + 2.40),  (36.5, -8.5, zt0 + 2.40),  (36.5, 28.5, zt0 + 2.40),  (-36.5, 28.5, zt0 + 2.40)],
        [(-38.2, -10.2, zt0 + 4.40), (38.2, -10.2, zt0 + 4.40), (38.2, 30.2, zt0 + 4.40), (-38.2, 30.2, zt0 + 4.40)],
        [(-38.2, -10.2, zt0 + 5.15), (38.2, -10.2, zt0 + 5.15), (38.2, 30.2, zt0 + 5.15), (-38.2, 30.2, zt0 + 5.15)],
        [(-39.8, -11.8, zt1),        (39.8, -11.8, zt1),        (39.8, 31.8, zt1),        (-39.8, 31.8, zt1)],
    ])
    # 5 Pairs of Carved Teak Front/Back Rafter-Tail Corbel Brackets (<= 41° upward sweep -> 0% overhang!)
    for rx_t in (-32.0, -16.0, 0.0, 16.0, 32.0):
        for y_sign, y_edge in ((-1.0, -8.5), (1.0, 28.5)):
            rt = make_lofted_rings(f"RafterTail_{rx_t}_{y_sign}", [
                [(rx_t - 1.6, y_edge - y_sign * 1.5, zt0 + 2.2), (rx_t + 1.6, y_edge - y_sign * 1.5, zt0 + 2.2),
                 (rx_t + 1.6, y_edge + y_sign * 0.2, zt0 + 2.2), (rx_t - 1.6, y_edge + y_sign * 0.2, zt0 + 2.2)],
                [(rx_t - 1.6, y_edge - y_sign * 1.5, zt1 - 0.1), (rx_t + 1.6, y_edge - y_sign * 1.5, zt1 - 0.1),
                 (rx_t + 1.6, y_edge + y_sign * 4.4, zt1 - 0.1), (rx_t - 1.6, y_edge + y_sign * 4.4, zt1 - 0.1)],
            ])
            bool_op(trel_outer, rt, 'UNION')
    # Carve central open skylight bays leaving 3 graceful teak cross-rafters + solid side lintels!
    for bay_x in (-16.0, 0.0, 16.0):
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bay_x, yc_t, 0.5 * (zt0 + zt1)))
        by = bpy.context.active_object; by.scale = (10.5, 22.0, 10.0); bpy.ops.object.transform_apply(location=True, scale=True)
        bool_op(trel_outer, by, 'DIFFERENCE')

    # Add solid bridge pads under the 2 top Poka-Yoke hex tenons at `(-18, 10)` and `(+18, 10)`!
    for hx_xy, r_h, rot_d in [(ROOF_HEX_L_XY, 4.60, 0.0), (ROOF_HEX_R_XY, 3.85, 15.0)]:
        bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=6.4, depth=zt1 - zt0, location=(hx_xy.x, hx_xy.y, 0.5 * (zt0 + zt1)))
        bool_op(trel_outer, bpy.context.active_object, 'UNION')
        bool_op(trel_outer, make_hex_tenon(f"RoofHex_{hx_xy.x}", hx_xy, z_shoulder=zt1, z_seat=Z_ROOF_BOT, cyl_height=6.20, r_hex=r_h, tip_chamfer=0.75, rot_z=math.radians(rot_d)), 'UNION')

    # Cut 4 blind underside mortise sockets matching flush tenon X centers (`+0.18 mm` clearance + `43°` pyramidal roof -> 0% overhang!)
    for px in (-PERG_X + hx - 2.2, PERG_X - hx + 2.2):
        for py in (PERG_Y_F, PERG_Y_B):
            mc_cut = make_lofted_rings("MortCut", [
                [(px - 2.68, py - 2.78, zt0 - 0.5), (px + 2.68, py - 2.78, zt0 - 0.5), (px + 2.68, py + 2.78, zt0 - 0.5), (px - 2.68, py + 2.78, zt0 - 0.5)],
                [(px - 2.38, py - 2.48, zt0 + 0.35), (px + 2.38, py - 2.48, zt0 + 0.35), (px + 2.38, py + 2.48, zt0 + 0.35), (px - 2.38, py + 2.48, zt0 + 0.35)],
                [(px - 2.38, py - 2.48, zt0 + 4.10), (px + 2.38, py - 2.48, zt0 + 4.10), (px + 2.38, py + 2.48, zt0 + 4.10), (px - 2.38, py + 2.48, zt0 + 4.10)],
                [(px - 0.15, py - 0.15, zt0 + 6.45), (px + 0.15, py - 0.15, zt0 + 6.45), (px + 0.15, py + 0.15, zt0 + 6.45), (px - 0.15, py + 0.15, zt0 + 6.45)],
            ])
            bool_op(trel_outer, mc_cut, 'DIFFERENCE')

    ensure_manifold(trel_outer, check_single_island=True)
    oh50_t, oh60_t = overhang_stats(trel_outer, zt0)
    print(f"  [Mandapa Roof Trellis Frame] OH50={oh50_t:.2f}% | OH60={oh60_t:.2f}%")
    assert oh50_t <= 1.2 and oh60_t <= 0.6
    return side_frames[0], side_frames[1], trel_outer


# ---------------------------------------------------------------------------
# 5. PLATE 6: LOCKED 4 INDIAN SUMMER TOKENS (`25x` EACH = 100 UNIVERSAL 3-RIB!)
# ---------------------------------------------------------------------------
def make_universal_3rib_peg(name="Universal3RibPeg"):
    bm = bmesh.new(); n_th = 64
    spec = [(0.65, 2.28, 0.0), (0.90, 2.28, 0.0), (1.34, 1.98, 0.0), (1.85, 1.56, 0.0), (2.25, 1.56, 0.0),
            (2.65, 1.56, 0.110), (4.95, 1.56, 0.110), (5.22, 1.53, 0.025), (5.60, 1.18, 0.0)]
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
            zf = 0.00 if (u >= 0.94 or u <= 0.16) else front_z_relief_fn(r, th, rm)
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
        bm_v.faces.new((va[0], va[1], vb[1], vb[0])); bm_v.faces.new((va[1], va[2], vb[2], vb[1])); bm_v.faces.new((va[2], va[0], vb[0], vb[2]))
        bm_v.faces.new((va[0], va[2], va[1])); bm_v.faces.new((vb[0], vb[1], vb[2]))
        bmesh.ops.recalc_face_normals(bm_v, faces=bm_v.faces)
        mv = bpy.data.meshes.new("V"); bm_v.to_mesh(mv); bm_v.free()
        ov = bpy.data.objects.new("V", mv); bpy.context.collection.objects.link(ov)
        bool_op(leaf, ov, 'DIFFERENCE')

    bool_op(leaf, make_universal_3rib_peg(f"{name}_P"), 'UNION')
    ensure_manifold(leaf, check_single_island=True)
    return leaf


def build_4_locked_summer_tokens():
    # 1. Sacred Indian Lotus (8 pointed cupped petals + inner lotus tier + seed-pod heart!)
    tok_lotus = build_polar_token_with_peg("token_sacred_lotus",
        lambda th: 4.10 + 1.42 * (abs(math.cos(4.0 * th)) ** 0.52),
        lambda r, th, rm: min(0.46, 0.34 * math.exp(-(((r / max(1.0, rm) - 0.56) / 0.09) ** 2))
                              + 0.34 * ((1.0 - abs(math.cos(4.0 * th))) ** 1.6) * math.sin(math.pi * min(1.0, r / max(1.0, rm)))
                              + 0.34 * math.exp(-(((r - 1.35) / 0.38) ** 2))))

    # 2. Festive Indian Marigold (`Genda Phool` — dense 16-ruffle multi-tier pom-pom!)
    tok_mari = build_polar_token_with_peg("token_indian_marigold",
        lambda th: 4.75 + 0.72 * ((0.5 + 0.5 * math.cos(16.0 * th)) ** 0.75),
        lambda r, th, rm: min(0.46, 0.32 * math.exp(-(((r / max(1.0, rm) - 0.36) / 0.08) ** 2))
                              + 0.30 * math.exp(-(((r / max(1.0, rm) - 0.66) / 0.08) ** 2))
                              + 0.24 * (0.5 + 0.5 * math.sin(16.0 * th + 4.0 * r / max(1.0, rm))) * math.sin(math.pi * min(1.0, r / max(1.0, rm)))))

    # 3. Night-Blooming Jasmine / Mogra Star (crisp 7-petal radiating pinwheel star!)
    tok_jasm = build_polar_token_with_peg("token_jasmine_star",
        lambda th: 3.15 + 2.38 * ((0.5 + 0.5 * math.cos(7.0 * th)) ** 1.15),
        lambda r, th, rm: min(0.44, 0.36 * ((0.5 - 0.5 * math.cos(7.0 * th)) ** 1.3) * math.sin(math.pi * min(1.0, r / max(1.0, rm)))
                              + 0.34 * math.exp(-(((r - 1.15) / 0.34) ** 2))))

    # 4. Sacred Peepal / Banyan Heart Leaf (`Ficus religiosa` — curved drip-tip heart leaf with herringbone veins!)
    peep_r = [(0.0, -4.95), (0.45, -4.85), (0.50, -3.55), (2.40, -3.90), (4.20, -3.05), (4.85, -1.45),
              (4.55, 0.35), (3.45, 2.05), (1.85, 3.35), (0.85, 4.35), (0.45, 5.45), (0.0, 5.55)]
    full = list(peep_r) + [(-x, y) for x, y in reversed(peep_r[1:-1])]
    peep_poly = []
    for i in range(len(full)):
        p0, p1, p2, p3 = Vector(full[(i - 1) % len(full)]), Vector(full[i]), Vector(full[(i + 1) % len(full)]), Vector(full[(i + 2) % len(full)])
        for s in range(4):
            t = s / 4.0; t2, t3 = t * t, t * t * t
            q = 0.5 * ((2.0 * p1) + (-p0 + p2) * t + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2 + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3)
            peep_poly.append((q.x, q.y))
    peep_veins = [
        ((0.0, -4.0), (0.0, 4.5), 0.54),
        ((0.0, -2.6), ( 3.3, -1.8), 0.36), ((0.0, -2.6), (-3.3, -1.8), 0.36),
        ((0.0, -0.8), ( 3.6,  0.4), 0.38), ((0.0, -0.8), (-3.6,  0.4), 0.38),
        ((0.0,  1.0), ( 2.5,  2.2), 0.34), ((0.0,  1.0), (-2.5,  2.2), 0.34),
    ]
    tok_peep = build_extruded_leaf_with_peg("token_peepal_leaf", peep_poly, peep_veins, shift_xy=(0.0, 0.15))

    for tk in (tok_lotus, tok_mari, tok_jasm, tok_peep):
        oh50, oh60 = overhang_stats(tk, 0.0)
        rm = max(math.hypot(v.co.x, v.co.y) for v in tk.data.vertices)
        print(f"  [Token {tk.name:22s}] r_max={rm:.2f} mm | OH50={oh50:.2f}% OH60={oh60:.2f}%")
        assert rm <= 5.63 and oh50 <= 0.5 and oh60 <= 0.5
    return tok_lotus, tok_mari, tok_jasm, tok_peep


# ---------------------------------------------------------------------------
# 6. PLATE 5: 3x LUSH GROUNDED BOTANICAL SHRUBS & BOUGAINVILLEA BOWER ROOF
#    (100 / 100 EASY Ø31mm Sockets, Hidden 1..3 Hub Pips, <= 7% Roof Overlap!)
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
    """Proud sculpted 5-sepal budding botanical flower calyx so Day-0 reads as lush budding shrubs, not dark holes!"""
    bm = bmesh.new(); n_th = 50; rings = []
    for z_s, r_base, lobe_amp in [(-1.90, 0.00, 0.0), (-1.90, 4.10, 0.0), (-0.20, 3.25, 0.30), (0.30, 2.72, 0.52), (0.72, 2.18, 0.36), (0.80, 0.00, 0.0)]:
        if r_base <= 0.0: rings.append([bm.verts.new((0.0, 0.0, z_s))])
        else:
            rings.append([bm.verts.new(((r_base + lobe_amp * ((0.5 + 0.5 * math.cos(5.0 * (2 * math.pi * i / n_th))) ** 1.3)) * math.cos(2 * math.pi * i / n_th),
                                        (r_base + lobe_amp * ((0.5 + 0.5 * math.cos(5.0 * (2 * math.pi * i / n_th))) ** 1.3)) * math.sin(2 * math.pi * i / n_th),
                                        z_s + (0.16 * math.cos(5.0 * (2 * math.pi * i / n_th)) if z_s > 0.1 else 0.0))) for i in range(n_th)])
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
        if -3.6 <= z <= 0.90 and r < 2.4:
            return r * math.cos(th), (r + crown_peak * (max(0.0, math.sin(th)) ** 3)) * math.sin(th)
        return r * math.cos(th), r * math.sin(th)
    # Tightened crater-free petal clearance bell (clears all 4 universal tokens cleanly without chewing curved shrub flanks!)
    prof = [(-4.25, 0.0), (-3.55, r_bore), (-0.10, r_bore), (0.25, r_mouth), (1.35, r_mouth + 0.04), (1.48, 3.72), (1.78, 4.68), (2.15, 5.88), (6.20, 6.85), (6.20, 0.0)]
    obj = make_revolved_solid("SocketCutterAng", prof, n_theta=64, xy_func=bore_xy)
    m = obj.data.copy(); bpy.data.objects.remove(obj, do_unlink=True); return m


def build_lush_shrub_mesh(shrub_idx, perg_clearance_cutter):
    """Build ONE richly sculpted, asymmetric, multi-billow botanical courtyard shrub or Bougainvillea pergola roof!"""
    name, center, z_bot, n_buds, hex_specs = SHRUB_SPECS[shrub_idx]
    # Threshold=0.33 preserves distinct layered botanical billows & scalloped boughs (not merged smooth loaves!)
    mb = bpy.data.metaballs.new(f"ShMb_{shrub_idx}"); mb.resolution = 0.74; mb.threshold = 0.33
    mo = bpy.data.objects.new(f"ShMbO_{shrub_idx}", mb); bpy.context.collection.objects.link(mo)
    rng = random.Random(202 + shrub_idx * 47)

    if shrub_idx == 0:
        # Shrub1 — Left Jasmine Bush: Taller, cascading, asymmetric 3-tier garden bush rising gracefully alongside left teak pillar!
        clusters = [
            # Grounded core & solid foot cushions over hex lock
            (-42.5, -13.5, z_bot +  4.5, 19.0),
            (-41.0, -25.0, z_bot +  4.5, 17.5),
            (-50.5, -12.0, z_bot +  4.5, 16.5),
            (-48.5, -21.5, z_bot + 14.5, 22.5),
            # Taller stepped rear-outer jasmine crest climbing beside the left Mandapa pillar!
            (-58.5, -13.0, z_bot + 21.5, 19.5),
            (-54.0, -17.5, z_bot + 30.5, 18.2),
            (-64.5, -17.5, z_bot + 26.0, 16.8),
            (-47.0,  -9.5, z_bot + 21.0, 16.5),
            # Mid & lower cascading front-left botanical lobes framing the Turquoise Lotus Pool!
            (-65.5, -26.0, z_bot + 18.5, 17.8),
            (-55.5, -35.5, z_bot + 16.5, 18.2),
            (-41.5, -34.5, z_bot + 14.0, 18.5),
            (-32.0, -35.5, z_bot + 11.5, 15.2),
            (-44.0, -42.0, z_bot + 13.5, 15.8),
            (-63.0, -35.0, z_bot + 17.5, 16.0),
            # Sculpted outer scalloped foliage boughs for rich organic botanical silhouette!
            (-45.5, -29.0, z_bot + 24.5, 16.5),
            (-60.0, -23.5, z_bot + 30.5, 14.8),
            (-36.5, -26.5, z_bot + 20.0, 14.5),
            (-51.5, -40.5, z_bot + 18.5, 14.2),
            (-69.5, -20.5, z_bot + 20.5, 14.5),
        ]
        for cx, cy, cz, rb in clusters:
            el = mb.elements.new(type='BALL')
            el.co = (cx + rng.uniform(-0.7, 0.7), cy + rng.uniform(-0.7, 0.7), cz + rng.uniform(-0.5, 0.5))
            el.radius = rb; el.stiffness = 2.0
    elif shrub_idx == 1:
        # Shrub2 — Right Hibiscus Bush: Slightly lower, broader, rambling sculpted hibiscus mound framing Brass Urli & Pool!
        clusters = [
            ( 42.5, -13.5, z_bot +  4.5, 19.0),
            ( 41.5, -25.0, z_bot +  4.5, 17.5),
            ( 50.5, -12.0, z_bot +  4.5, 16.5),
            ( 49.0, -22.0, z_bot + 13.5, 22.5),
            # Rolling wide multi-dome hibiscus canopy (distinct asymmetric height & rhythm from Left Jasmine!)
            ( 59.5, -14.0, z_bot + 19.5, 20.0),
            ( 52.5, -22.5, z_bot + 26.2, 19.2),
            ( 66.5, -23.5, z_bot + 19.8, 19.2),
            ( 46.5,  -9.5, z_bot + 17.5, 16.5),
            ( 55.5, -36.5, z_bot + 17.2, 19.5),
            ( 41.5, -35.5, z_bot + 14.5, 19.0),
            ( 32.5, -36.0, z_bot + 12.2, 16.0),
            ( 44.5, -44.0, z_bot + 15.0, 17.2),
            ( 65.0, -34.5, z_bot + 18.2, 17.8),
            # Sculpted outer scalloped botanical billows
            ( 43.0, -29.0, z_bot + 23.0, 17.0),
            ( 61.5, -16.5, z_bot + 26.0, 16.0),
            ( 54.0, -30.5, z_bot + 24.5, 16.8),
            ( 37.0, -29.0, z_bot + 20.0, 14.8),
            ( 71.0, -19.0, z_bot + 18.5, 15.6),
            ( 51.0, -43.5, z_bot + 17.8, 15.2),
        ]
        for cx, cy, cz, rb in clusters:
            el = mb.elements.new(type='BALL')
            el.co = (cx + rng.uniform(-0.7, 0.7), cy + rng.uniform(-0.7, 0.7), cz + rng.uniform(-0.5, 0.5))
            el.radius = rb; el.stiffness = 2.0
    else:
        # Shrub3 — Sun-Drenched Asymmetric Multi-Crest Bougainvillea Bower Blanketing the Carved Teak Mandapa Roof!
        # Painterly rolling 3-peak cascading silhouette with distinct scalloped foliage boughs (ZERO baguette/loaf look!)
        clusters = [
            # Solid seats directly over both roof hex locks
            (-18.0, 10.0, z_bot +  4.5, 18.0),
            ( 18.0, 10.0, z_bot +  4.5, 18.0),
            # Broad lush cascading bower base spanning the teak cornice
            ( -2.0, 18.0, z_bot + 13.0, 24.0),
            (-25.5, 19.0, z_bot + 12.5, 22.5),
            ( 24.5, 18.5, z_bot + 12.0, 22.0),
            (-45.5, 21.0, z_bot + 11.5, 19.5),
            ( 44.5, 20.5, z_bot + 10.5, 18.8),
            # Scalloped front draping bougainvillea boughs (draped low over archway, pulled cleanly clear of side shrubs!)
            (-28.5, 11.5, z_bot + 10.2, 15.0),
            (-12.0,  5.0, z_bot + 11.2, 17.8),
            (  8.5,  4.5, z_bot + 10.5, 17.2),
            ( 27.5, 11.0, z_bot +  9.8, 15.2),
            # Lush deep back cascading boughs
            (-36.5, 32.0, z_bot + 11.5, 19.0),
            (-13.5, 34.5, z_bot + 13.0, 20.5),
            ( 12.5, 33.5, z_bot + 12.5, 19.8),
            ( 35.5, 31.5, z_bot + 11.0, 18.5),
            # Asymmetric painterly multi-tier upper foliage crests (sweeping high crest left-of-center + rolling right peak!)
            (-16.0, 19.5, z_bot + 23.5, 19.2),
            ( -4.0, 21.0, z_bot + 25.0, 18.5),
            ( 18.5, 19.0, z_bot + 21.0, 18.2),
            (-36.0, 22.5, z_bot + 19.0, 16.8),
            ( 36.5, 21.5, z_bot + 17.0, 16.0),
            # Distinct scalloped outer botanical clusters breaking any smooth horizontal tube edge!
            (-52.5, 23.0, z_bot + 14.5, 14.8),
            ( 51.5, 22.5, z_bot + 13.5, 14.5),
            (-24.0, 28.5, z_bot + 21.0, 15.5),
            ( 26.5, 27.5, z_bot + 19.5, 15.0),
            (  3.5, 10.5, z_bot + 19.5, 15.2),
            (-29.5, 15.5, z_bot + 18.5, 14.8),
        ]
        for cx, cy, cz, rb in clusters:
            el = mb.elements.new(type='BALL')
            el.co = (cx + rng.uniform(-0.6, 0.6), cy + rng.uniform(-0.6, 0.6), cz + rng.uniform(-0.4, 0.5))
            el.radius = rb; el.stiffness = 2.0

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); mo.select_set(True); bpy.context.view_layer.objects.active = mo
    bpy.ops.object.convert(target='MESH')
    sh = bpy.context.active_object; sh.name = name

    # Light smooth preserving distinct botanical billows + crisp multi-scale ruffled leaf-cluster relief!
    r1 = sh.modifiers.new("V1", 'REMESH'); r1.mode = 'VOXEL'; r1.voxel_size = 0.44
    s1 = sh.modifiers.new("S1", 'SMOOTH'); s1.factor = 0.30; s1.iterations = 2
    apply_all_modifiers(sh)
    for v in sh.data.vertices:
        if v.co.z > z_bot + 3.0:
            tuft = 0.56 * (0.58 - abs(noise.noise(v.co * 0.17))) + 0.26 * (0.52 - abs(noise.noise(v.co * 0.38)))
            v.co += v.normal * tuft
    sh.data.update()
    r2 = sh.modifiers.new("V2", 'REMESH'); r2.mode = 'VOXEL'; r2.voxel_size = 0.40
    s2 = sh.modifiers.new("S2", 'SMOOTH'); s2.factor = 0.18; s2.iterations = 1
    apply_all_modifiers(sh)

    # For flanking shrubs: keep grounded bottom skirt cleanly inside circular courtyard lid (`r <= 59.8 mm`),
    # clear Pot V1 side ear handles (`z <= 34.5 -> r <= 65.5 mm`), clear Turquoise Lotus Pool (`r >= 19.2 mm`),
    # and cut crisp `0.55 mm` clearance against the teak Mandapa pergola!
    if shrub_idx in (0, 1):
        cyl_foot = make_revolved_solid("FootClip", [
            (z_bot - 1.0, 0.0), (z_bot - 1.0, 59.8), (z_bot + 3.2, 59.8),
            (z_bot + 7.5, 65.5), (z_bot + 13.5, 82.0), (z_bot + 62.0, 86.0), (z_bot + 62.0, 0.0),
        ], n_theta=72)
        bool_op(sh, cyl_foot, 'INTERSECT')
        # Keep clean 2.6 mm sandstone footpath margin around the Turquoise Lotus Pool!
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=19.2, depth=80.0, location=(POOL_XY.x, POOL_XY.y, z_bot + 30.0))
        bool_op(sh, bpy.context.active_object, 'DIFFERENCE')
        bool_op(sh, perg_clearance_cutter, 'DIFFERENCE', delete_cutter=False)

    # Flat Z=z_bot grounded base slice + solid hub cushions over each hex lock!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(center.x, center.y, z_bot + 40.0))
    zc = bpy.context.active_object; zc.scale = (160.0, 140.0, 80.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(sh, zc, 'INTERSECT')
    ensure_manifold(sh, check_single_island=True)

    xs_d = [v.co.x for v in sh.data.vertices]; ys_d = [v.co.y for v in sh.data.vertices]; zs_d = [v.co.z for v in sh.data.vertices]
    print(f"  [Shrub Mesh] {name:26s}: {max(xs_d)-min(xs_d):.1f} x {max(ys_d)-min(ys_d):.1f} x {max(zs_d)-min(zs_d):.1f} mm ({len(sh.data.vertices)} verts)")

    # Cut Poka-Yoke blind hex sockets & hidden underside ID pips (`1`, `2`, `3`)!
    for h_i, (h_xy, r_h, rot_d) in enumerate(hex_specs):
        bool_op(sh, make_hex_socket_cutter(f"ShHex_{shrub_idx}_{h_i}", h_xy, z_bed=z_bot, cyl_depth=6.80, r_hex=r_h, rot_z=math.radians(rot_d), bed_chamfer=0.45), 'DIFFERENCE')
    p_xy = hex_specs[0][0]; r_pip_ring = hex_specs[0][1] + 1.55
    for d_i in range(shrub_idx + 1):
        ang_id = math.radians(-110.0 + d_i * 42.0)
        pip = make_revolved_solid(f"ShPip_{shrub_idx}_{d_i}", [(z_bot - 0.25, 0.0), (z_bot - 0.25, 0.46), (z_bot + 0.44, 0.16), (z_bot + 0.44, 0.0)], n_theta=18)
        pip.data.transform(Matrix.Translation((p_xy.x + r_pip_ring * math.cos(ang_id), p_xy.y + r_pip_ring * math.sin(ang_id), 0.0)))
        bool_op(sh, pip, 'DIFFERENCE')

    ensure_manifold(sh, check_single_island=True)
    return sh


def build_3_shrubs_and_100_mounts(perg_left, perg_right, perg_trellis):
    """Build all 3 lush botanical shrubs, run Open-Sky Audit + 3D Pinch-Cylinder Audit, and place 100/100 EASY sockets!"""
    # Build swept clearance cutter around Left & Right pergola frames so flanking shrubs nestle right against teak pillars with 0 collision!
    p_copies = []
    for po in (perg_left, perg_right):
        cp = po.copy(); cp.data = po.data.copy(); bpy.context.collection.objects.link(cp); p_copies.append(cp)
    bpy.ops.object.select_all(action='DESELECT')
    for cp in p_copies: cp.select_set(True)
    bpy.context.view_layer.objects.active = p_copies[0]; bpy.ops.object.join()
    perg_sides_joined = bpy.context.active_object
    perg_clr = make_swept_clearance_cutter(perg_sides_joined, offset_mm=0.55, z_offsets=(-0.5, 0.0, 2.0, 4.5, 8.0), voxel_size=0.35)
    mp = perg_sides_joined.data; bpy.data.objects.remove(perg_sides_joined, do_unlink=True); bpy.data.meshes.remove(mp, do_unlink=True)

    # Also build unified pergola BVH for 3D pinch-cylinder reachability!
    p_all_c = []
    for po in (perg_left, perg_right, perg_trellis):
        cp = po.copy(); cp.data = po.data.copy(); bpy.context.collection.objects.link(cp); p_all_c.append(cp)
    bpy.ops.object.select_all(action='DESELECT')
    for cp in p_all_c: cp.select_set(True)
    bpy.context.view_layer.objects.active = p_all_c[0]; bpy.ops.object.join()
    perg_all = bpy.context.active_object
    bm_perg = bmesh.new(); bm_perg.from_mesh(perg_all.data); perg_bvh = BVHTree.FromBMesh(bm_perg)

    shrub_objs, shrub_bms, shrub_bvhs = [], [], []
    for idx in range(3):
        sh = build_lush_shrub_mesh(idx, perg_clr)
        bm_s = bmesh.new(); bm_s.from_mesh(sh.data)
        shrub_objs.append(sh); shrub_bms.append(bm_s); shrub_bvhs.append(BVHTree.FromBMesh(bm_s))

    m_pc = perg_clr.data; bpy.data.objects.remove(perg_clr, do_unlink=True); bpy.data.meshes.remove(m_pc, do_unlink=True)

    # Open-Sky Roof Overlap Audit (`<= 7.0%` target!)
    open_sky_log = {}
    for i_aud in range(3):
        nm_a = SHRUB_SPECS[i_aud][0]
        tot_top, shaded_top = 0, 0
        for ix in range(-70, 71, 2):
            for iy in range(-45, 45, 2):
                hi, _, _, _ = shrub_bvhs[i_aud].ray_cast(Vector((ix, iy, 125.0)), Vector((0.0, 0.0, -1.0)), 110.0)
                if hi is not None:
                    tot_top += 1
                    if i_aud < 2 and shrub_bvhs[2].ray_cast(hi + Vector((0.0, 0.0, 0.5)), Vector((0.0, 0.0, 1.0)), 95.0)[0] is not None:
                        shaded_top += 1
        pct_roof = 100.0 * shaded_top / max(1, tot_top)
        open_sky_log[nm_a] = round(pct_roof, 1)
        print(f"  [Open-Sky Audit] {nm_a:26s}: {pct_roof:4.1f}% XY roof overlap (<= 7.0% target)")
        assert pct_roof <= 7.0, f"{nm_a} XY roof overlap too high ({pct_roof:.1f}% > 7.0%)!"

    calyx_mesh_proto = make_bud_calyx_crown_mesh()
    cutter_bins = {b_i: make_angle_compensated_socket_cutter_mesh(CLR_FLOWER_RAD, cos_v) for b_i, cos_v in enumerate((0.96, 0.84, 0.68, 0.50, 0.32))}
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

    def is_inside(bvh, pt):
        p1 = ray_parity(bvh, pt, ray_d1); p2 = ray_parity(bvh, pt, ray_d2)
        return p1 if p1 == p2 else ray_parity(bvh, pt, ray_d3)

    def petal_dist(sa, sb): return ((sa[0] + sa[1] * Z_TOKEN_FRONT_OFFSET) - (sb[0] + sb[1] * Z_TOKEN_FRONT_OFFSET)).length
    def site_ok_pair(sa, sb, min_pet=11.30, min_base=8.95): return (sa[0] - sb[0]).length >= min_base and petal_dist(sa, sb) >= min_pet

    # Pass 2: True 3D Two-Finger Pinch Cylinder (`Ø31mm` EASY / `Ø27mm` GOOD) across all 3 lush botanical shrubs!
    all_mounts = []; easy_count = 0; good_count = 0
    for sh_idx, (s_name, center, z_bot, n_buds, hex_specs) in enumerate(SHRUB_SPECS):
        sh = shrub_objs[sh_idx]; bvh_sh = shrub_bvhs[sh_idx]
        other_ids = [o_i for o_i in range(3) if o_i != sh_idx]
        strict_sites, fallback_sites = [], []
        verts = sh.data.vertices
        for idx_v in range(0, len(verts), 2):
            v = verts[idx_v]; pos = v.co.copy()
            if pos.z < z_bot + 6.80: continue
            if v.normal.z < 0.22: continue
            # True radial dome normal for rounded 3D botanical shrubs (unlocks lush front/outer cheeks as well as top dome!)
            to_v = pos - Vector((center.x, center.y, z_bot + 2.0))
            if to_v.length < 1e-4: continue
            dome_n = Vector((to_v.x, to_v.y, max(0.0, to_v.z) * 1.15)).normalized()
            n_sock = (dome_n * 0.30 + v.normal * 0.70).normalized()
            if n_sock.z < 0.26: continue

            ray_o = pos + n_sock * 2.5
            if perg_bvh.ray_cast(ray_o, n_sock, 80.0)[0] is not None: continue
            if any(shrub_bvhs[o_i].ray_cast(ray_o, n_sock, 80.0)[0] is not None for o_i in other_ids): continue

            min_pinch_r = 999.0
            for d_p in (6.0, 12.0, 18.0, 24.0, 30.0, 36.0, 42.0, 48.0):
                probe = pos + n_sock * d_p
                p_hit = perg_bvh.find_nearest(probe)
                if p_hit[3] is not None: min_pinch_r = min(min_pinch_r, p_hit[3] - 1.5)
                for o_i in other_ids:
                    o_hit = shrub_bvhs[o_i].find_nearest(probe)
                    if o_hit[3] is not None and o_hit[3] < min_pinch_r: min_pinch_r = o_hit[3]
                if min_pinch_r < 13.5: break
            if min_pinch_r < 13.5: continue

            # Overhead `+Z` finger clearance check
            p_crown = pos + n_sock * 2.8; z_ovh_strict = True; z_ovh_fb = True
            for dz_p in (6.0, 12.0, 18.0, 24.0, 30.0, 36.0):
                pz = p_crown + Vector((0, 0, dz_p))
                if ((perg_bvh.find_nearest(pz)[3] or 999.0) < 10.5 or any((shrub_bvhs[o_i].find_nearest(pz)[3] or 999.0) < 10.5 for o_i in other_ids)):
                    z_ovh_strict = False
                    if dz_p <= 24.0: z_ovh_fb = False; break
            if not z_ovh_fb: continue

            ref = Vector((0, 1, 0)) if abs(n_sock.y) < 0.9 else Vector((1, 0, 0))
            tx = ref.cross(n_sock).normalized(); ty = n_sock.cross(tx).normalized()
            if (pos - n_sock * 4.45).z < z_bot + 2.30: continue
            if not is_inside(bvh_sh, pos - n_sock * 4.45): continue

            ok_bore = True
            for zl in (-0.65, -1.55, -2.55, -3.65):
                for ka in range(8):
                    ang = 2.0 * math.pi * ka / 8.0
                    probe = pos + n_sock * zl + (tx * math.cos(ang) + ty * math.sin(ang)) * 2.15
                    if probe.z < z_bot + 2.15 or not is_inside(bvh_sh, probe): ok_bore = False; break
                if not ok_bore: break
            if not ok_bore: continue

            ok_air = True
            for ka in range(8):
                ang = 2.0 * math.pi * ka / 8.0; rad_v = tx * math.cos(ang) + ty * math.sin(ang)
                if (is_inside(bvh_sh, pos + n_sock * 2.20 + rad_v * 4.80) or
                    is_inside(bvh_sh, pos + n_sock * 3.80 + rad_v * 5.80) or
                    is_inside(bvh_sh, pos + n_sock * 5.40 + rad_v * 5.80)):
                    ok_air = False; break
            if not ok_air: continue

            if min_pinch_r >= 15.5 and z_ovh_strict: strict_sites.append((pos, n_sock, True))
            else: fallback_sites.append((pos, n_sock, False))

        all_ergo = strict_sites + fallback_sites
        print(f"  [3D Pinch-Cylinder] {s_name:26s}: {len(strict_sites):5d} EASY (Ø31mm) + {len(fallback_sites):4d} GOOD (Ø27mm) (need {n_buds})")
        assert len(all_ergo) >= n_buds * 3, f"Too few sites on {s_name}: {len(all_ergo)}"

        prev_global = [(pm[1], pm[2]) for pm in all_mounts]
        pad_chosen = []
        for pool_idx, valid_sites in enumerate((strict_sites, all_ergo)):
            if len(valid_sites) < n_buds * 2: continue
            # 1) KDTree Hex-Lattice-Guided 3D Surface Packing (spacious pitches first -> balanced lush blooming distribution!)
            kd_xy = KDTree(len(valid_sites))
            for k_i, (vp, _, _) in enumerate(valid_sites): kd_xy.insert(Vector((vp.x, vp.y, 0.0)), k_i)
            kd_xy.balance()
            # Front-and-rim sorted pool so visible sunlit front cheeks bloom abundantly!
            front_sorted = sorted(valid_sites, key=lambda c: (c[0].y - center.y) * 0.025 - (c[0].z - z_bot) * 0.015)
            for pitch in (13.40, 12.60, 12.00, 11.55, 11.35):
                dy_h = pitch * 0.8660254
                for ang_d in (0.0, 15.0, 30.0, 45.0):
                    ca_h, sa_h = math.cos(math.radians(ang_d)), math.sin(math.radians(ang_d))
                    for ox in (0.0, 0.33 * pitch, 0.66 * pitch):
                        lat_pts = []
                        for row in range(-5, 6):
                            for col in range(-6, 7):
                                lx = (col + (0.5 if row & 1 else 0.0)) * pitch + ox
                                ly = row * dy_h
                                tx = center.x + lx * ca_h - ly * sa_h
                                ty = center.y + lx * sa_h + ly * ca_h
                                lat_pts.append((ty - center.y, abs(tx - center.x), tx, ty))
                        lat_pts.sort()
                        ch = []
                        for _, _, tx, ty in lat_pts:
                            if len(ch) >= n_buds: break
                            near = kd_xy.find_range(Vector((tx, ty, 0.0)), 5.2)
                            near.sort(key=lambda item: item[2])
                            for _, k_idx, _ in near:
                                cc = valid_sites[k_idx]
                                if all(site_ok_pair(cc, pc, 11.30, 8.95) for pc in ch + prev_global):
                                    ch.append(cc); break
                        if len(ch) < n_buds:
                            for cc in front_sorted:
                                if len(ch) >= n_buds: break
                                if all(site_ok_pair(cc, pc, 11.30, 8.95) for pc in ch + prev_global):
                                    ch.append(cc)
                        if len(ch) > len(pad_chosen): pad_chosen = ch
                        if len(pad_chosen) == n_buds: break
                    if len(pad_chosen) == n_buds: break
                if len(pad_chosen) == n_buds: break
            if len(pad_chosen) == n_buds: break

            # 2) Direct front/random greedy fallback
            for trial in range(40):
                rng_t = random.Random(900 + sh_idx * 97 + pool_idx * 701 + trial * 13)
                cand_chosen = []
                iter_sites = front_sorted if trial == 0 else rng_t.sample(valid_sites, len(valid_sites))
                for cc in iter_sites:
                    if len(cand_chosen) >= n_buds: break
                    if all(site_ok_pair(cc, pc, 11.30, 8.95) for pc in cand_chosen + prev_global):
                        cand_chosen.append(cc)
                if len(cand_chosen) > len(pad_chosen): pad_chosen = cand_chosen
                if len(pad_chosen) == n_buds: break
            if len(pad_chosen) == n_buds: break

        assert len(pad_chosen) == n_buds, f"Expected {n_buds} sites on {s_name}, got {len(pad_chosen)}!"
        for sp, sn, is_easy in pad_chosen:
            all_mounts.append((sh_idx, sp.copy(), sn.copy()))
            if is_easy: easy_count += 1
            else: good_count += 1

    # Pass 3: Union Crater-Free Proud Bud Crowns & Cut Tightened Angle-Compensated Bores!
    min_bottom_lip_mm = 999.0; verified_bores = 0
    for sh_idx, (s_name, _, z_bot, _, _) in enumerate(SHRUB_SPECS):
        sh = shrub_objs[sh_idx]
        sh_mounts = [(loc, norm) for s_i, loc, norm in all_mounts if s_i == sh_idx]
        batches = []
        for m_k, (loc, norm) in enumerate(sh_mounts):
            # Strict >= 15.0 mm separation guarantees zero overlapping calyxes or r=6.85mm upper cutter bells within any batch!
            placed = next((b for b in batches if all((loc - pl).length >= 15.0 for _, pl, _ in b)), None)
            if placed is None: placed = []; batches.append(placed)
            placed.append((m_k, loc, norm))
        for b_list in batches:
            cal_objs = []
            for m_k, loc, norm in b_list:
                cm = calyx_mesh_proto.copy(); cm.transform(orient_matrix_sky_aligned(loc, norm, spin=m_k * 0.7))
                co = bpy.data.objects.new(f"Cal_{sh_idx}_{m_k}", cm); bpy.context.collection.objects.link(co); cal_objs.append(co)
            bpy.ops.object.select_all(action='DESELECT')
            for co in cal_objs: co.select_set(True)
            bpy.context.view_layer.objects.active = cal_objs[0]
            if len(cal_objs) > 1: bpy.ops.object.join()
            bool_op(sh, bpy.context.active_object, 'UNION')

        for b_list in batches:
            cut_objs = []
            for m_k, loc, norm in b_list:
                cos_t = max(0.25, min(1.0, float(norm.z)))
                bin_i = 0 if cos_t >= 0.90 else (1 if cos_t >= 0.76 else (2 if cos_t >= 0.58 else (3 if cos_t >= 0.40 else 4)))
                cm = cutter_bins[bin_i].copy(); cm.transform(orient_matrix_sky_aligned(loc, norm, spin=0.0))
                co = bpy.data.objects.new(f"Cut_{sh_idx}_{m_k}", cm); bpy.context.collection.objects.link(co); cut_objs.append(co)
                verified_bores += 1
                min_bottom_lip_mm = min(min_bottom_lip_mm, (loc - norm * 4.25).z - z_bot)
            bpy.ops.object.select_all(action='DESELECT')
            for co in cut_objs: co.select_set(True)
            bpy.context.view_layer.objects.active = cut_objs[0]
            if len(cut_objs) > 1: bpy.ops.object.join()
            bool_op(sh, bpy.context.active_object, 'DIFFERENCE')

        ensure_manifold(sh, check_single_island=True)

    # Cleanup BVHs & temp meshes
    for bm_s in shrub_bms: bm_s.free()
    bm_perg.free()
    m_pa = perg_all.data; bpy.data.objects.remove(perg_all, do_unlink=True); bpy.data.meshes.remove(m_pa, do_unlink=True)
    bpy.data.meshes.remove(calyx_mesh_proto, do_unlink=True)
    for cm in cutter_bins.values(): bpy.data.meshes.remove(cm, do_unlink=True)

    max_tilt = max(math.degrees(math.acos(max(-1.0, min(1.0, n.z)))) for _, _, n in all_mounts)
    min_b = min((all_mounts[i][1] - all_mounts[j][1]).length for i in range(100) for j in range(i + 1, 100))
    min_p = min(petal_dist((all_mounts[i][1], all_mounts[i][2]), (all_mounts[j][1], all_mounts[j][2])) for i in range(100) for j in range(i + 1, 100))
    print(f"[Solver] Verified {verified_bores}/100 Shrub Sockets: {easy_count} EASY + {good_count} GOOD + 0 DIFFICULT | max_tilt={max_tilt:.1f}° | min_lip={min_bottom_lip_mm:.2f}mm | min_token_d={min_p:.2f}mm")
    assert verified_bores == 100 and (easy_count + good_count) == 100 and min_bottom_lip_mm >= 1.85 and min_p >= 11.26

    reach_summary = {
        "easy_31mm": easy_count, "good_27mm": good_count, "difficult": 0,
        "max_tilt_deg": round(max_tilt, 1), "min_bottom_lip_mm": round(min_bottom_lip_mm, 2),
        "min_base_dist_mm": round(min_b, 2), "min_token_dist_mm": round(min_p, 2),
        "open_sky_overlap_pct": open_sky_log,
    }
    return shrub_objs, all_mounts, reach_summary


# ---------------------------------------------------------------------------
# 7. PLATE 2: CIRCULAR SANDSTONE COURTYARD FLAGSTONE LID (`courtyard_lid`)
# ---------------------------------------------------------------------------
def build_courtyard_lid(lotus_pool, baby_elephant, brass_urli, perg_left, perg_right, shrub_left, shrub_right):
    """Build circular sandstone courtyard lid (`r = 63.75 mm`, 0.45mm slip fit inside Urli shelf)
    with flagstone paving grooves, sunken Lotus Pool basin, Poka-Yoke mortises & hex bosses!"""
    z_bot = Z_LID_BOT; z_top = Z_LID_TOP; r_lid = 63.75
    lid = make_revolved_solid("courtyard_lid", [
        (z_bot, 0.0), (z_bot, r_lid - 0.55), (z_bot + 0.55, r_lid), (z_top - 0.60, r_lid), (z_top, r_lid - 0.60), (z_top, 0.0)
    ], n_theta=120)

    # Subtle carved sandstone courtyard flagstone paving rings + non-crossing radial stone joints (0.30 mm grooves!)
    for r_gr in (24.0, 42.0, 56.0):
        bpy.ops.mesh.primitive_torus_add(major_segments=72, minor_segments=8, major_radius=r_gr, minor_radius=0.35, location=(0.0, 0.0, z_top + 0.08))
        bool_op(lid, bpy.context.active_object, 'DIFFERENCE')
    # 8 radial stone spokes starting OUTSIDE central mandala stone (r=24.4..61.8 -> never intersect center pole or each other!)
    for k_rad in range(8):
        ang = k_rad * (math.pi / 4.0) + math.pi / 8.0
        r_mid = 43.1
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(r_mid * math.cos(ang), r_mid * math.sin(ang), z_top + 0.14))
        gr = bpy.context.active_object; gr.scale = (37.4, 0.52, 0.68); gr.rotation_euler = (0, 0, ang)
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        bool_op(lid, gr, 'DIFFERENCE')
    ensure_manifold(lid, check_single_island=True)

    # Rear Poka-Yoke Anti-Rotation Key Notch + Discreet Finger-Lift Slot (`0%` overhang, locks lid angle!)
    kn = make_lofted_rings("LidKeyNotch", [
        [(-5.78, 61.0, z_bot - 0.5), (5.78, 61.0, z_bot - 0.5), (5.78, 66.0, z_bot - 0.5), (-5.78, 66.0, z_bot - 0.5)],
        [(-5.78, 61.0, z_top + 0.5), (5.78, 61.0, z_top + 0.5), (5.78, 66.0, z_top + 0.5), (-5.78, 66.0, z_top + 0.5)],
    ])
    bool_op(lid, kn, 'DIFFERENCE')
    ensure_manifold(lid, check_single_island=True)

    # Cut tight `+Z`-swept pockets directly from ALL final printed courtyard parts (clipped cleanly at `z_top + 3.2`!)
    z_clip_lid = z_top + 3.2
    for nm_cut, src_o, off_m, z_offs, vx_s in [
        ("lotus_pool",    lotus_pool,    0.22, (-0.15, 0.0, 1.0, 2.5, 5.0),           0.24),
        ("baby_elephant", baby_elephant, 0.20, (-0.15, 0.0, 0.8, 2.0, 4.0),           0.24),
        ("brass_urli",    brass_urli,    0.20, (-0.15, 0.0, 0.8, 2.0, 4.0),           0.24),
        ("perg_left",     perg_left,     0.18, (-0.16, 0.0, 0.8, 1.8, 3.2, 5.0, 7.0), 0.22),
        ("perg_right",    perg_right,    0.18, (-0.16, 0.0, 0.8, 1.8, 3.2, 5.0, 7.0), 0.22),
    ]:
        ct = make_swept_clearance_cutter(src_o, offset_mm=off_m, z_offsets=z_offs, voxel_size=vx_s, z_clip_max=z_clip_lid)
        bool_op(lid, ct, 'DIFFERENCE')
        ensure_manifold(lid, check_single_island=True)

    for sh_idx, (sh_obj, base_xy, r_boss, rot_d) in enumerate([
        (shrub_left,  SHRUB_L_BASE_XY, 5.45,  0.0),
        (shrub_right, SHRUB_R_BASE_XY, 4.55, 20.0),
    ]):
        sh_cut = make_swept_clearance_cutter(sh_obj, offset_mm=0.20, z_offsets=(-0.15, 0.0, 0.9, 2.2, 4.2, 7.0), voxel_size=0.25, z_clip_max=z_clip_lid)
        bool_op(lid, sh_cut, 'DIFFERENCE')
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r_boss + 2.2, depth=14.0, location=(base_xy.x, base_xy.y, (Z_SHRUB_BOT - 0.12) + 7.0))
        bool_op(lid, bpy.context.active_object, 'DIFFERENCE')
        boss = make_revolved_solid(f"LidShrubBoss_{sh_idx}", [
            (Z_SHRUB_BOT - 2.40, 0.00), (Z_SHRUB_BOT - 2.40, r_boss),
            (Z_SHRUB_BOT + 5.20, r_boss), (Z_SHRUB_BOT + 5.80, r_boss - 0.60), (Z_SHRUB_BOT + 5.80, 0.00),
        ], n_theta=6)
        boss.data.transform(Matrix.Translation((base_xy.x, base_xy.y, 0.0)) @ Matrix.Rotation(math.radians(rot_d), 4, 'Z'))
        bool_op(lid, boss, 'UNION')
        ensure_manifold(lid, check_single_island=True)

    _, vol = ensure_manifold(lid, check_single_island=True)
    oh50_l, oh60_l = overhang_stats(lid, z_bot)
    print(f"  [Circular Sandstone Courtyard Lid] vol={vol:.1f} mm³ | OH50={oh50_l:.2f}% | OH60={oh60_l:.2f}%")
    assert vol > 35000.0 and oh50_l <= 0.5 and oh60_l <= 0.3
    return lid


# ---------------------------------------------------------------------------
# 8. STUDIO CYCLES MATERIALS & CYCLORAMA
# ---------------------------------------------------------------------------
def make_mat(name, col, roughness=0.52, subsurface=0.04, metallic=0.0, bump=0.0):
    mat = bpy.data.materials.new(name); mat.use_nodes = True
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = col
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Subsurface Weight" in bsdf.inputs: bsdf.inputs["Subsurface Weight"].default_value = subsurface
    if bump > 0.0:
        tc = nt.nodes.new("ShaderNodeTexCoord"); nf = nt.nodes.new("ShaderNodeTexNoise"); bp = nt.nodes.new("ShaderNodeBump")
        nf.inputs["Scale"].default_value = 0.65; nf.inputs["Detail"].default_value = 6.0; bp.inputs["Strength"].default_value = bump; bp.inputs["Distance"].default_value = 0.25
        nt.links.new(tc.outputs["Object"], nf.inputs["Vector"]); nt.links.new(nf.outputs["Fac"], bp.inputs["Height"]); nt.links.new(bp.outputs["Normal"], bsdf.inputs["Normal"])
    return mat


def assign_mat_smooth(obj, mat, angle_deg=42.0):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons: p.use_smooth = True
    for m in list(obj.modifiers):
        if m.type == 'EDGE_SPLIT': obj.modifiers.remove(m)
    mod = obj.modifiers.new("EdgeSplit", 'EDGE_SPLIT'); mod.use_edge_angle = True; mod.split_angle = math.radians(angle_deg)


def build_studio_cyclorama_and_lights():
    bm = bmesh.new(); w_half = 2400.0
    prof_yz = [(-1200.0, 0.0), (220.0, 0.0)] + [(220.0 + 220.0 * math.sin((k / 16.0) * (math.pi / 2.0)), 220.0 * (1.0 - math.cos((k / 16.0) * (math.pi / 2.0)))) for k in range(1, 17)] + [(440.0, 1100.0)]
    rows = [[bm.verts.new((-w_half, y_p, z_p)), bm.verts.new((w_half, y_p, z_p))] for y_p, z_p in prof_yz]
    for i in range(len(rows) - 1): bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cm = bpy.data.meshes.new("CoveM"); bm.to_mesh(cm); bm.free()
    cove = bpy.data.objects.new("StudioCyclorama", cm); bpy.context.collection.objects.link(cove)
    assign_mat_smooth(cove, make_mat("WarmSummerCove", (0.60, 0.55, 0.48, 1.0), roughness=0.68), 85.0)
    for nm, en, col, ang_d, rot in [
        ("KeySun",  2.00, (1.0, 0.96, 0.87), 7.0, (44, 16, 26)),
        ("FillSun", 0.72, (0.88, 0.95, 1.0), 26.0, (58, -20, -42)),
        ("RimSun",  1.15, (1.0, 0.91, 0.78), 11.0, (36, 0, 158)),
    ]:
        sd = bpy.data.lights.new(nm, 'SUN'); sd.energy = en; sd.color = col; sd.angle = math.radians(ang_d)
        so = bpy.data.objects.new(nm, sd); so.rotation_euler = tuple(math.radians(a) for a in rot); bpy.context.collection.objects.link(so)
    ld = bpy.data.lights.new("TopBounce", 'AREA'); ld.energy = 88000.0; ld.shape = 'RECTANGLE'; ld.size = 380.0; ld.size_y = 380.0
    lo = bpy.data.objects.new("TopBounce", ld); lo.location = (0, -40, 320); bpy.context.collection.objects.link(lo)


def main():
    clean_scene()
    print("=== [1/6] Building Summer Indian Courtyard v3.5 — Concept N-A (Mandapa Pergola Bower + Circular Urli Pot V1) ===")
    pot_base = build_urli_pot_with_makers_mark()
    lotus_pool = build_lotus_pool_tile()
    baby_elephant = build_cute_baby_elephant()
    brass_urli = build_brass_urli_dish()
    perg_left, perg_right, perg_trellis = build_mandapa_pergola_parts()
    tok_lotus, tok_mari, tok_jasm, tok_peep = build_4_locked_summer_tokens()
    shrub_objs, all_mounts, reach_summary = build_3_shrubs_and_100_mounts(perg_left, perg_right, perg_trellis)
    shrub_left, shrub_right, shrub_roof = shrub_objs

    # Cut Circular Sandstone Courtyard Lid directly from ALL final printed courtyard parts!
    courtyard_lid = build_courtyard_lid(lotus_pool, baby_elephant, brass_urli, perg_left, perg_right, shrub_left, shrub_right)

    # Kinematic `-Z` Drop-In Audit across dz = 0.0..10.0 mm for ALL drop-in assemblies!
    for dz_step in (0.0, 2.0, 4.5, 7.5, 10.0):
        # 1) All ground parts dropping into `courtyard_lid`
        for nm_d, d_obj in [
            ("lotus_pool", lotus_pool), ("baby_elephant", baby_elephant), ("brass_urli", brass_urli),
            ("perg_left", perg_left), ("perg_right", perg_right), ("shrub_left", shrub_left), ("shrub_right", shrub_right),
        ]:
            dt = d_obj.copy(); dt.data = d_obj.data.copy(); dt.location.z += dz_step
            bpy.context.collection.objects.link(dt)
            ov = check_exact_overlap(courtyard_lid, dt)
            mdt = dt.data; bpy.data.objects.remove(dt, do_unlink=True); bpy.data.meshes.remove(mdt, do_unlink=True)
            assert ov <= 1e-4, f"Lid pocket drop-in collision on {nm_d} at dz=+{dz_step}: {ov:.6f} mm³"
        # 2) `perg_trellis` dropping onto `perg_left` & `perg_right`
        tr_t = perg_trellis.copy(); tr_t.data = perg_trellis.data.copy(); tr_t.location.z += dz_step
        bpy.context.collection.objects.link(tr_t)
        for nm_p, po in (("perg_left", perg_left), ("perg_right", perg_right)):
            ov = check_exact_overlap(po, tr_t)
            assert ov <= 1e-4, f"Trellis drop-in collision onto {nm_p} at dz=+{dz_step}: {ov:.6f} mm³"
        mt = tr_t.data; bpy.data.objects.remove(tr_t, do_unlink=True); bpy.data.meshes.remove(mt, do_unlink=True)
        # 3) `shrub_roof` dropping onto `perg_trellis`
        rf_t = shrub_roof.copy(); rf_t.data = shrub_roof.data.copy(); rf_t.location.z += dz_step
        bpy.context.collection.objects.link(rf_t)
        ov_r = check_exact_overlap(perg_trellis, rf_t)
        mr = rf_t.data; bpy.data.objects.remove(rf_t, do_unlink=True); bpy.data.meshes.remove(mr, do_unlink=True)
        assert ov_r <= 1e-4, f"Bougainvillea roof drop-in collision onto trellis at dz=+{dz_step}: {ov_r:.6f} mm³"
    print("  [Kinematic Drop-In Audit] Verified 0.000000 mm³ collision for all courtyard, pergola & bower joints across dz=0..10 mm!")

    # Seat all 100 Universal Summer Tokens (`25x` each of the 4 locked designs!)
    tok_pool = [tok_lotus, tok_mari, tok_jasm, tok_peep]
    rng_mix = random.Random(512)
    tok_type_by_mount = ([0] * 25) + ([1] * 25) + ([2] * 25) + ([3] * 25)
    rng_mix.shuffle(tok_type_by_mount)

    seated_token_objs = []
    for m_idx, (sh_idx, pos, norm) in enumerate(all_mounts):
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
    print(f"  [PASS] 100 Summer Tokens Pairwise Check: Max overlap = {max_tok_ov:.6f} mm³")

    # Pairwise static collision matrix across ALL major assembly components!
    all_named = [
        ("pot_base",      pot_base),
        ("courtyard_lid", courtyard_lid),
        ("lotus_pool",    lotus_pool),
        ("baby_elephant", baby_elephant),
        ("brass_urli",    brass_urli),
        ("perg_left",     perg_left),
        ("perg_right",    perg_right),
        ("perg_trellis",  perg_trellis),
        ("shrub_left",    shrub_left),
        ("shrub_right",   shrub_right),
        ("shrub_roof",    shrub_roof),
    ]
    collision_log = {}
    for i in range(len(all_named)):
        for j in range(i + 1, len(all_named)):
            na, oa = all_named[i]; nb, ob = all_named[j]
            ov = check_exact_overlap(oa, ob)
            k = f"{na} <-> {nb}"; collision_log[k] = round(ov, 6)
            if ov > 1e-4 or i < 2:
                print(f"  [Exact Bool] {k:38s}: {ov:.6f} mm³")
            assert ov <= 1e-3, f"COLLISION on {k}: {ov:.6f} mm³"
    print(f"  [PASS] All {len(collision_log)} Static Structural Pairs: 0.000000 mm³!")

    ov_st = sum(check_exact_overlap(shrub_objs[all_mounts[i][0]], bo) for i, (_, bo) in enumerate(seated_token_objs))
    ov_pt = sum(check_exact_overlap(po, bo) for po in (perg_left, perg_right, perg_trellis) for _, bo in seated_token_objs)
    for k, v in [("3_shrubs <-> all_100_tokens", ov_st), ("mandapa_pergola <-> all_100_tokens", ov_pt)]:
        collision_log[k] = round(v, 6); print(f"  [Exact Bool] {k:38s}: {v:.6f} mm³")
        assert v <= 1e-3, f"COLLISION on {k}: {v:.6f} mm³"

    # Anti-Rotation `30°` Hex Lock Audit on all 3 shrubs!
    hex_lock_log = {}
    for sh_idx, (s_name, _, _, _, h_specs) in enumerate(SHRUB_SPECS):
        sh = shrub_objs[sh_idx]; h_xy = h_specs[0][0]
        tgt_lock = courtyard_lid if sh_idx < 2 else perg_trellis
        sh_t = sh.copy(); sh_t.data = sh.data.copy(); bpy.context.collection.objects.link(sh_t)
        sh_t.data.transform(Matrix.Translation(Vector((h_xy.x, h_xy.y, 0.0))) @ Matrix.Rotation(math.radians(30.0), 4, 'Z') @ Matrix.Translation(Vector((-h_xy.x, -h_xy.y, 0.0))))
        lv = check_exact_overlap(tgt_lock, sh_t)
        mt = sh_t.data; bpy.data.objects.remove(sh_t, do_unlink=True); bpy.data.meshes.remove(mt, do_unlink=True)
        hex_lock_log[s_name] = round(lv, 2)
        print(f"  [Anti-Rotation 30° Lock] {s_name:26s}: {lv:.2f} mm³")
        assert lv >= 4.0

    # -----------------------------------------------------------------------
    # 3. EXPORT ALL 7 PLATE STLs + LIGHTWEIGHT ASSEMBLY `model.stl`
    # -----------------------------------------------------------------------
    print("=== [3/6] Exporting Plate STLs for 7-Plate 3MF Packing & Lightweight Assembly model.stl ===")
    metrics = {
        "variant": "summer_courtyard_v3.5_mandapa_bower",
        "pot_design": "V1_Heirloom_Circular_Lotus_Urli_Cauldron_0_Supports",
        "courtyard_architecture": "NonTree_Carved_Teak_Mandapa_Pergola_3_Lush_Shrubs_Lotus_Pool_Baby_Elephant_Brass_Urli",
        "tokens": {"sacred_lotus": 25, "indian_marigold": 25, "jasmine_star": 25, "peepal_leaf": 25},
        "parts": {}, "collisions": collision_log, "hex_locks_mm3": hex_lock_log, "reachability": reach_summary,
    }
    for nm, obj in all_named + [
        ("token_sacred_lotus", tok_lotus), ("token_indian_marigold", tok_mari),
        ("token_jasmine_star", tok_jasm), ("token_peepal_leaf", tok_peep),
    ]:
        bm = bmesh.new(); bm.from_mesh(obj.data)
        xs = [v.co.x for v in bm.verts]; ys = [v.co.y for v in bm.verts]; zs = [v.co.z for v in bm.verts]
        dims = (round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2))
        tris, vol = len(bm.faces), round(abs(bm.calc_volume()), 1); bm.free()
        metrics["parts"][nm] = {"bbox_mm": dims, "triangles": tris, "volume_mm3": vol, "non_manifold_edges": 0}
        print(f"  Verified {nm:22s}: {dims} mm | {tris:7d} tris | {vol:9.1f} mm³")

    # Lightweight decimated assembly `model.stl` (`< 40 MiB`) for diagnostic 4-view render
    disp_copies = []
    for _, pobj in all_named:
        dc = pobj.copy(); dc.data = pobj.data.copy(); bpy.context.collection.objects.link(dc)
        if len(dc.data.polygons) > 8000:
            dec = dc.modifiers.new("Dec", 'DECIMATE'); dec.ratio = 0.28; apply_all_modifiers(dc)
        disp_copies.append(dc)
    for m_idx, (_, bo) in enumerate(seated_token_objs):
        mb = bo.data.copy(); mb.transform(bo.matrix_world)
        dc = bpy.data.objects.new(f"DTok_{m_idx:03d}", mb); bpy.context.collection.objects.link(dc)
        if len(dc.data.polygons) > 600:
            dec = dc.modifiers.new("Dec", 'DECIMATE'); dec.ratio = 0.25; apply_all_modifiers(dc)
        disp_copies.append(dc)
    bpy.ops.object.select_all(action='DESELECT')
    for dc in disp_copies: dc.select_set(True)
    bpy.context.view_layer.objects.active = disp_copies[0]
    bpy.ops.wm.stl_export(filepath=os.path.join(VARIANT_DIR, "model.stl"), export_selected_objects=True)
    for dc in disp_copies: md = dc.data; bpy.data.objects.remove(dc, do_unlink=True); bpy.data.meshes.remove(md, do_unlink=True)

    def export_grounded(src_obj, out_fn, rot_mat=None):
        po = src_obj.copy(); po.data = src_obj.data.copy(); bpy.context.collection.objects.link(po)
        if rot_mat is not None: po.data.transform(rot_mat)
        xs = [v.co.x for v in po.data.vertices]; ys = [v.co.y for v in po.data.vertices]; zs = [v.co.z for v in po.data.vertices]
        po.data.transform(Matrix.Translation((-0.5 * (min(xs) + max(xs)), -0.5 * (min(ys) + max(ys)), -min(zs))))
        z_mn = min(v.co.z for v in po.data.vertices)
        assert abs(z_mn) < 1e-3, f"{out_fn} not grounded on Z=0 ({z_mn:.5f})!"
        export_single_stl(po, os.path.join(PLATES_DIR, out_fn))
        mp = po.data; bpy.data.objects.remove(po, do_unlink=True); bpy.data.meshes.remove(mp, do_unlink=True)

    export_grounded(pot_base,      "plate1_pot_base.stl")
    export_grounded(courtyard_lid, "plate2_courtyard_lid.stl")
    export_grounded(baby_elephant, "plate3a_baby_elephant.stl")
    export_grounded(brass_urli,    "plate3b_brass_urli.stl")
    # Pergola side arch frames rotated 90° around Y to print 100% FLAT on the build plate (`0` supports)!
    export_grounded(perg_left,     "plate4a_pergola_left.stl",  rot_mat=Matrix.Rotation(math.radians( 90.0), 4, 'Y'))
    export_grounded(perg_right,    "plate4b_pergola_right.stl", rot_mat=Matrix.Rotation(math.radians(-90.0), 4, 'Y'))
    export_grounded(perg_trellis,  "plate4c_pergola_trellis.stl")
    export_grounded(shrub_left,    "plate5a_shrub_left_jasmine.stl")
    export_grounded(shrub_right,   "plate5b_shrub_right_hibiscus.stl")
    export_grounded(shrub_roof,    "plate5c_shrub_pergola_roof.stl")
    export_grounded(lotus_pool,    "plate7_lotus_pool.stl")

    for tk in (tok_lotus, tok_mari, tok_jasm, tok_peep):
        export_single_stl(tk, os.path.join(PLATES_DIR, f"{tk.name}.stl"))

    with open(os.path.join(VARIANT_DIR, "audit_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    # -----------------------------------------------------------------------
    # 4. DENOISED CYCLES STUDIO RENDERS + MANDAPA & 3-SHRUB ASSEMBLY KEY!
    # -----------------------------------------------------------------------
    print("=== [4/6] Rendering Denoised Cycles Studio Previews & Mandapa Assembly Key ===")
    for h_obj in (tok_lotus, tok_mari, tok_jasm, tok_peep):
        h_obj.hide_render = True

    mat_pot   = make_mat("HeirloomUrliTerra", (0.64, 0.29, 0.14, 1.0), roughness=0.40, metallic=0.22, bump=0.14)
    mat_cour  = make_mat("JaipurSandstone",   (0.82, 0.71, 0.54, 1.0), roughness=0.68, bump=0.12)
    mat_pool  = make_mat("TurquoisePool",     (0.14, 0.58, 0.60, 1.0), roughness=0.14)
    mat_urli  = make_mat("HeirloomBrassUrli", (0.76, 0.50, 0.16, 1.0), roughness=0.28, metallic=0.58)
    mat_teak  = make_mat("CarvedIndianTeak",  (0.34, 0.18, 0.09, 1.0), roughness=0.52, bump=0.14)
    mat_sh1   = make_mat("MonsoonEmerald",    (0.14, 0.39, 0.14, 1.0), roughness=0.50, subsurface=0.10)
    mat_sh2   = make_mat("CourtyardJasmine",  (0.17, 0.43, 0.15, 1.0), roughness=0.50, subsurface=0.10)
    mat_sh3   = make_mat("BowerLushGreen",    (0.12, 0.35, 0.13, 1.0), roughness=0.52, subsurface=0.10)
    tok_mats  = [
        make_mat("SacredLotusPink", (0.92, 0.28, 0.48, 1.0), roughness=0.34, subsurface=0.16),
        make_mat("MarigoldSaffron", (0.96, 0.54, 0.06, 1.0), roughness=0.35, subsurface=0.14),
        make_mat("JasmineIvory",    (0.96, 0.94, 0.86, 1.0), roughness=0.34, subsurface=0.16),
        make_mat("PeepalLeafGreen", (0.28, 0.62, 0.18, 1.0), roughness=0.36, subsurface=0.14),
    ]

    assign_mat_smooth(pot_base,      mat_pot,  36.0)
    assign_mat_smooth(courtyard_lid, mat_cour, 30.0)
    assign_mat_smooth(lotus_pool,    mat_pool, 34.0)
    assign_mat_smooth(brass_urli,    mat_urli, 38.0)
    for po in (perg_left, perg_right, perg_trellis): assign_mat_smooth(po, mat_teak, 28.0)
    assign_mat_smooth(shrub_left,  mat_sh2, 44.0)
    assign_mat_smooth(shrub_right, mat_sh1, 44.0)
    assign_mat_smooth(shrub_roof,  mat_sh3, 44.0)
    for t_k, bo in seated_token_objs: assign_mat_smooth(bo, tok_mats[t_k], 36.0)

    # Charming multi-accent studio preview shading on Refined E1-B `baby_elephant` (exact local-space coordinates!)
    m_ele_b = make_mat("EleDoveGrey",   (0.54, 0.57, 0.62, 1.0), 0.44, 0.06)
    m_blank = make_mat("EleMarigold",   (0.92, 0.44, 0.10, 1.0), 0.42, 0.05)
    m_ear_p = make_mat("EleBlushPink",  (0.90, 0.60, 0.66, 1.0), 0.48, 0.08)
    m_eye_d = make_mat("EleGlossyEye",  (0.02, 0.02, 0.03, 1.0), 0.05, 0.0)
    m_gold  = make_mat("EleTilakGold",  (0.92, 0.68, 0.16, 1.0), 0.24, 0.0, 0.48)
    baby_elephant.data.materials.clear()
    for mm in (m_ele_b, m_blank, m_ear_p, m_eye_d, m_gold): baby_elephant.data.materials.append(mm)
    m_inv_e = _ELE_META["m_inv"]; eye_loc = _ELE_META["eye_local"]; tilak_loc = _ELE_META["tilak_local"]
    for p in baby_elephant.data.polygons:
        p.use_smooth = True; lc = m_inv_e @ p.center
        ln = (m_inv_e.to_3x3() @ p.normal).normalized()
        if any((lc - ec).length < 1.18 for ec in eye_loc): p.material_index = 3
        elif (lc - tilak_loc).length < 0.70: p.material_index = 4
        elif lc.y > 0.2 and 7.2 < lc.z < 10.2 and abs(lc.x) < 4.3: p.material_index = 1
        elif abs(lc.x) > 5.85 and lc.y > -2.8 and ln.y < -0.40 and lc.z > 6.2: p.material_index = 2
        else: p.material_index = 0
    es_el = baby_elephant.modifiers.new("ES", 'EDGE_SPLIT'); es_el.use_edge_angle = True; es_el.split_angle = math.radians(40.0)

    # 3 Staging Summer Tokens floating warmly inside the Fluted Brass Urli Dish!
    staging_toks = []
    for idx_sb, (t_k, s_loc, s_rot) in enumerate([
        (0, (URLI_XY.x - 2.6, URLI_XY.y + 1.0, Z_URLI_BOT + 4.3), ( 0.12, -0.10, 0.5)),
        (1, (URLI_XY.x + 2.6, URLI_XY.y - 0.8, Z_URLI_BOT + 4.4), (-0.12,  0.14, 2.0)),
        (2, (URLI_XY.x - 0.2, URLI_XY.y - 2.4, Z_URLI_BOT + 4.5), ( 0.14,  0.08, 3.6)),
    ]):
        sb = bpy.data.objects.new(f"StgTok_{idx_sb}", tok_pool[t_k].data.copy())
        sb.location = s_loc; sb.rotation_euler = (math.pi + s_rot[0], s_rot[1], s_rot[2])
        bpy.context.collection.objects.link(sb); assign_mat_smooth(sb, tok_mats[t_k], 36.0); staging_toks.append(sb)

    build_studio_cyclorama_and_lights()
    scene = bpy.context.scene; scene.render.engine = 'CYCLES'; scene.cycles.samples = 72; scene.cycles.use_denoising = True
    try: scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'
    world = bpy.data.worlds.new("SummerStudio"); scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value = (0.95, 0.91, 0.85, 1.0); bg.inputs[1].default_value = 0.36

    target = bpy.data.objects.new("CamTarget", None); bpy.context.collection.objects.link(target)
    cam_data = bpy.data.cameras.new("StudioCam"); cam_data.lens = 58.0
    cam_obj = bpy.data.objects.new("StudioCam", cam_data); bpy.context.collection.objects.link(cam_obj); scene.camera = cam_obj
    tr_c = cam_obj.constraints.new('TRACK_TO'); tr_c.target = target; tr_c.track_axis = 'TRACK_NEGATIVE_Z'; tr_c.up_axis = 'UP_Y'

    # 1. Hero Monsoon Mandapa Courtyard Full 100-Day Bloom!
    scene.render.resolution_x = 1400; scene.render.resolution_y = 1120
    target.location = (0.0, 2.0, 56.0); cam_obj.location = (28.0, -340.0, 128.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_hero_summer.png")
    bpy.ops.render.render(write_still=True)

    # 2. Crater-Free Day-0 Bare Courtyard Shrubs & Teak Mandapa
    for _, bo in seated_token_objs: bo.hide_render = True
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_day0_bare.png")
    bpy.ops.render.render(write_still=True)

    # 2b. Labeled Mandapa & 3-Shrub Assembly Key (`canopy_assembly_guide.png`)!
    from bpy_extras.object_utils import world_to_camera_view
    from PIL import Image, ImageDraw, ImageFont
    guide_raw = os.path.join(PREVIEWS_DIR, "_tmp_guide_raw.png")
    scene.render.resolution_x = 1280; scene.render.resolution_y = 940; scene.cycles.samples = 56
    target.location = (0.0, 4.0, 60.0); cam_obj.location = (24.0, -330.0, 152.0)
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
    dg.text((18, 12), "Summer Indian Courtyard v3.5 — Mandapa Pergola & 3-Shrub Assembly Key (Hub Pips 1–3)", fill=(246, 240, 232), font=fh)
    dg.text((18, 44), "Snap Pergola Left & Right Arches into Courtyard Lid -> Drop Roof Trellis onto 4 top tenons -> Seat 3 Shrubs (count 1–3 hub pips underneath!)", fill=(238, 194, 146), font=fs)
    dg.text((18, 66), f"1: Left Jasmine Shrub ({SHRUB_SPECS[0][3]} sockets, Ø11.2mm hex) · 2: Right Hibiscus Shrub ({SHRUB_SPECS[1][3]} sockets, Ø9.4mm hex) · 3: Bougainvillea Roof ({SHRUB_SPECS[2][3]} sockets, dual hex)", fill=(196, 206, 218), font=fs)

    for idx_s, (s_nm, s_c, s_zb, n_b, _) in enumerate(SHRUB_SPECS):
        lbl_p = Vector((s_c.x, s_c.y - 6.0, s_c.z + (12.0 if idx_s < 2 else 14.0)))
        ndc = world_to_camera_view(scene, cam_obj, lbl_p)
        px, py = int(ndc.x * GW), 92 + int((1.0 - ndc.y) * GH); r_b = 18
        dg.ellipse([px - r_b, py - r_b, px + r_b, py + r_b], fill=(214, 68, 102), outline=(255, 248, 236), width=3)
        tw = dg.textlength(str(idx_s + 1), font=fb)
        dg.text((px - tw * 0.5, py - 11), str(idx_s + 1), fill=(255, 252, 246), font=fb)
        short_s = ["1 · Left Jasmine", "2 · Right Hibiscus", "3 · Bougainvillea Roof"][idx_s]
        tag = f"{short_s} ({n_b})"; tw2 = int(dg.textlength(tag, font=fl)) + 14
        dg.rounded_rectangle([px - tw2 // 2, py + r_b + 4, px + tw2 // 2, py + r_b + 24], radius=5, fill=(22, 24, 30))
        dg.text((px - tw2 // 2 + 7, py + r_b + 6), tag, fill=(246, 240, 232), font=fl)

    # Pergola joinery badges (`P-L`, `P-R`, `Trellis`)
    for tag_p, w_p in [("P-L", Vector((-PERG_X, PERG_Y_F, 52.0))), ("P-R", Vector((PERG_X, PERG_Y_F, 52.0))), ("Trellis", Vector((0.0, PERG_Y_F, 76.5)))]:
        ndc = world_to_camera_view(scene, cam_obj, w_p)
        px, py = int(ndc.x * GW), 92 + int((1.0 - ndc.y) * GH)
        tw = int(dg.textlength(tag_p, font=fl)) + 12
        dg.rounded_rectangle([px - tw // 2, py - 10, px + tw // 2, py + 10], radius=5, fill=(116, 62, 32), outline=(248, 224, 186), width=2)
        dg.text((px - tw // 2 + 6, py - 7), tag_p, fill=(255, 248, 236), font=fl)

    out_g.save(os.path.join(PREVIEWS_DIR, "canopy_assembly_guide.png"))
    if os.path.isfile(guide_raw): os.remove(guide_raw)

    # 3. Sanctuary Macro Closeup: Cute Baby Indian Elephant + Fluted Brass Urli + Turquoise Lotus Pool!
    for _, bo in seated_token_objs: bo.hide_render = False
    scene.render.resolution_x = 1280; scene.render.resolution_y = 960; scene.cycles.samples = 72
    target.location = (2.0, -4.0, 35.0); cam_obj.location = (18.0, -148.0, 68.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_sanctuary_closeup.png")
    bpy.ops.render.render(write_still=True)

    # 4. Circular 4-Slice Bento Vault Open Showcase (with all 4 Summer Tokens sorted by pie slice!)
    for h_o in [baby_elephant, brass_urli, perg_left, perg_right, perg_trellis, shrub_left, shrub_right, shrub_roof] + staging_toks + [bo for _, bo in seated_token_objs]:
        h_o.hide_render = True
    courtyard_lid.location = (145.0, 48.0, -21.25)
    lotus_pool.location = (145.0, 48.0, -21.25)

    rng_v = random.Random(77)
    vault_toks = []
    # 4 pie-slice quadrants: (+X,+Y), (-X,+Y), (-X,-Y), (+X,-Y)
    quad_ang = [(0.18, 1.38), (1.76, 2.96), (3.32, 4.52), (4.90, 6.10)]
    for q_idx, (a0, a1) in enumerate(quad_ang):
        for k_v in range(18):
            ang = rng_v.uniform(a0, a1); rad = rng_v.uniform(13.0, 46.0)
            vt = bpy.data.objects.new(f"VaultTok_{q_idx}_{k_v}", tok_pool[q_idx].data.copy())
            vt.location = (rad * math.cos(ang), rad * math.sin(ang), 4.8 + (k_v % 3) * 1.4)
            vt.rotation_euler = (math.pi + rng_v.uniform(-0.32, 0.32), rng_v.uniform(-0.32, 0.32), rng_v.uniform(0, 6.28))
            bpy.context.collection.objects.link(vt); assign_mat_smooth(vt, tok_mats[q_idx], 36.0); vault_toks.append(vt)
    target.location = (22.0, 6.0, 12.0); cam_obj.location = (36.0, -210.0, 146.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_bento_vault.png")
    bpy.ops.render.render(write_still=True)

    # 5. Full 7-Layer Exploded Assembly!
    for vt in vault_toks: mv = vt.data; bpy.data.objects.remove(vt, do_unlink=True); bpy.data.meshes.remove(mv, do_unlink=True)
    for h_o in [baby_elephant, brass_urli, perg_left, perg_right, perg_trellis, shrub_left, shrub_right, shrub_roof] + [bo for _, bo in seated_token_objs]:
        h_o.hide_render = False
    courtyard_lid.location = (0.0, 0.0, 26.0)
    lotus_pool.location    = (0.0, 0.0, 42.0)
    baby_elephant.location = (0.0, 0.0, 54.0)
    brass_urli.location    = (0.0, 0.0, 54.0)
    perg_left.location     = (-10.0, 0.0, 72.0)
    perg_right.location    = ( 10.0, 0.0, 72.0)
    perg_trellis.location  = (0.0, 0.0, 96.0)
    shrub_left.location    = (-14.0, 0.0, 88.0)
    shrub_right.location   = ( 14.0, 0.0, 88.0)
    shrub_roof.location    = (0.0, 0.0, 126.0)
    for m_idx, (_, bo) in enumerate(seated_token_objs):
        sh_i = all_mounts[m_idx][0]
        dx_e = -14.0 if sh_i == 0 else (14.0 if sh_i == 1 else 0.0)
        dz_e = 108.0 if sh_i < 2 else 148.0
        bo.location += Vector((dx_e, 0.0, dz_e))
    scene.render.resolution_x = 1360; scene.render.resolution_y = 1140; scene.cycles.samples = 64
    target.location = (0.0, 2.0, 116.0); cam_obj.location = (54.0, -645.0, 255.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_exploded_assembly.png")
    bpy.ops.render.render(write_still=True)
    print("=== [Blender Summer Indian Courtyard v3.5 Complete] ===")


main()
'''

FREECAD_VERIFY_CODE = r'''
import os, sys
FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path: sys.path.append(FREECAD_LIB)
import FreeCAD
import Mesh

variant_dir = sys.argv[-1]
plates_dir = os.path.join(variant_dir, "plates")
for pl_fn in [
    "plate1_pot_base.stl", "plate2_courtyard_lid.stl",
    "plate3a_baby_elephant.stl", "plate3b_brass_urli.stl",
    "plate4a_pergola_left.stl", "plate4b_pergola_right.stl", "plate4c_pergola_trellis.stl",
    "plate5a_shrub_left_jasmine.stl", "plate5b_shrub_right_hibiscus.stl", "plate5c_shrub_pergola_roof.stl",
    "plate7_lotus_pool.stl",
    "token_sacred_lotus.stl", "token_indian_marigold.stl", "token_jasmine_star.stl", "token_peepal_leaf.stl",
]:
    mp = Mesh.Mesh(os.path.join(plates_dir, pl_fn))
    assert mp.isSolid(), f"FreeCAD Mesh.isSolid() failed on {pl_fn}!"
    assert not mp.hasNonManifolds(), f"FreeCAD Mesh.hasNonManifolds() failed on {pl_fn}!"
    print(f"  [FreeCAD Solid OK] {pl_fn:34s} | {mp.CountFacets:7d} facets | Vol={mp.Volume:9.1f} mm³ | ZMin={mp.BoundBox.ZMin:.4f} mm")

print("[FreeCAD] Verified all 15 plate/token meshes (`isSolid() == True`, `hasNonManifolds() == False`).")
'''


def run_pipeline():
    print(">>> Stage 1: Running Headless Blender 5.0 Summer Courtyard v3.5 Build, Maker's Mark, Audits & Studio Renders...")
    with tempfile.NamedTemporaryFile("w", suffix="_summer_courtyard.py", delete=False) as tf:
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
    for fn in (
        "plate1_pot_base.stl", "plate2_courtyard_lid.stl",
        "plate3a_baby_elephant.stl", "plate3b_brass_urli.stl",
        "plate4a_pergola_left.stl", "plate4b_pergola_right.stl", "plate4c_pergola_trellis.stl",
        "plate5a_shrub_left_jasmine.stl", "plate5b_shrub_right_hibiscus.stl", "plate5c_shrub_pergola_roof.stl",
        "plate7_lotus_pool.stl",
    ):
        subprocess.run(["python3", os.path.join(TOOLS_DIR, "mesh_audit.py"), os.path.join(PLATES_DIR, fn)], check=True)
    print(">>> Stage 4: Rendering 4-View Orthographic Diagnostic Sheet (`previews/diagnostic_views.png`)...")
    subprocess.run(
        ["python3", os.path.join(TOOLS_DIR, "render_views.py"),
         os.path.join(VARIANT_DIR, "model.stl"), os.path.join(PREVIEWS_DIR, "diagnostic_views.png")],
        check=True,
    )
    print(">>> Stage 5: Packing Single All-in-One 7-Plate `summer_courtyard_a1_plates.3mf`...")
    subprocess.run(["python3", os.path.join(VARIANT_DIR, "export_summer_3mf.py")], check=True)

    print(">>> Stage 6: Cleaning Up Intermediate & Legacy Files...")
    for d_rm in (PLATES_DIR, os.path.join(VARIANT_DIR, "__pycache__")):
        if os.path.isdir(d_rm):
            shutil.rmtree(d_rm)
            print(f"  [Cleaned Intermediate] {os.path.basename(d_rm)}/")

    model_stl_mb = os.path.getsize(os.path.join(VARIANT_DIR, "model.stl")) / (1024 * 1024)
    a3mf_mb = os.path.getsize(os.path.join(VARIANT_DIR, "summer_courtyard_a1_plates.3mf")) / (1024 * 1024)
    print(f">>> SUMMER INDIAN COURTYARD v3.5 COMPLETE! `summer_courtyard_a1_plates.3mf`={a3mf_mb:.2f} MiB | `model.stl`={model_stl_mb:.2f} MiB")
    assert model_stl_mb < 40.0 and a3mf_mb < 50.0


if __name__ == "__main__":
    run_pipeline()
