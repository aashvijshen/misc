#!/usr/bin/env python3
"""Master Parametric Builder, Manifold/Collision Verifier & Cycles Studio Renderer for `vipaka` v3.3.

Project: Flagship 100-Day Sakura Vipaka Bonsai Ritual Sculpture (`projects/vipaka`)
Target Printer: Bambu Lab A1 (0.40 mm nozzle, 0.42 mm line width, Zero-AMS;
                Plates 1, 2, 3, 4, 6 = 100% Zero-Support;
                Plate 5 = 6 One-Piece Billowing Clouds with `Tree (Auto)` + `On build plate only`, `Top Z = 0.24-0.26 mm`)

Key v3.3 Upgrades (from Physical Print Test & Product Review):
  1. `pot_base.stl` / `.FCStd`          — **Option C: Chiseled Split-Slate Zen *Suiban* on Arched *Geta* Runners**
                                           (`145.0 × 101.6 × 22.8 mm`, `0` supports, zero "bathtub" silhouette!):
                                           Stepped *Nomi-bori* split-slate rock walls + smooth honed architectural rim +
                                           twin recessed arched *Geta* trestle runners + grounded shadow plinth +
                                           **4-Quadrant Multi-Habit Bento Vault (`~148 cm³` = `~370` blossoms)** +
                                           recessed `Z=0` Maker's Mark (`tools/maker_mark.py`).
  2. `moss_lid.stl` / `.FCStd`          — Rectangular sculpted *Kyoto* temple moss lid (`0` supports) synced to the
                                           *Suiban* gallery shelf with rear Poka-Yoke keyway & *nebari* root valleys.
  3. `garden_stones.stl` / `.FCStd`     — Integrated Sanctuary (`Plate 3`, `0` supports, ready for post-print painting):
                                           Weathered *Suiseki* rock + hollowed *Tsukubai* staging dish + Sleeping Kitsune.
  4. `bonsai_trunk.stl` / `.FCStd`      — Muscular S-zig-zagging *Moyogi* central trunk (`<= 43.9°`, `0` supports),
                                           pure `0°` vertical collar entries (`0` exposed spurs), and `6.35 mm` hex tenons.
  5. `canopy_pads.stl` + `Plate 5`      — **6 One-Piece 360°-Billowing Foliage Clouds** (eliminates 2-half clamshells,
                                           `16` biscuit splines, and glue!): grounded `Z = 0` central bough-collar hubs,
                                           hidden `1..6` hub ID pips, undulating outer underside billows (`Z = +2.15..+5.0 mm`),
                                           crater-free 3-sepal *Gaku* buds, and cascading `10°–65°` *Umbel* cheek clusters!
  6. `sakura_blossom.stl` + `Plate 6`   — **Tightened 3-Rib Reusable Lifecycle Blossoms** (`Ø3.12 mm` core + `3× 0.11 mm`
                                           longitudinal friction ribs = `Ø3.34 mm` crest over `2.30 mm` / `12` layers,
                                           paired with `0.050 mm` nominal bore clearance so flowers never plop out!).
"""

import json
import math
import os
import shutil
import subprocess
import sys

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PLATES_DIR = os.path.join(PROJECT_DIR, "plates")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
TOOLS_DIR = os.path.abspath(os.path.join(PROJECT_DIR, "..", "..", "tools"))

os.makedirs(PLATES_DIR, exist_ok=True)
os.makedirs(PREVIEWS_DIR, exist_ok=True)

BLENDER_WORKER_CODE = r'''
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

PROJECT_DIR = sys.argv[-1]
PLATES_DIR = os.path.join(PROJECT_DIR, "plates")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")

# ---------------------------------------------------------------------------
# TOP-LEVEL PARAMETRIC CLEARANCES & BAMBU A1 CONSTANTS
# ---------------------------------------------------------------------------
NOZZLE_DIA       = 0.40
LINE_WIDTH       = 0.42
CLR_STRUCT_RAD   = 0.15
CLR_STRUCT_AXIAL = 0.14
CLR_FLOWER_RAD   = 0.050  # Tightened flagship radial clearance for 3-rib Ø3.34mm tactile pegs!
R_RIB_MAX        = 1.670  # Ø3.340 mm outer crest across 3 longitudinal friction ribs

Z_EQ_ABOVE_COLLAR = 6.20  # Billowing outer foliage equator height above bough collar seat

Z_POT_SHELF      = 19.60                                # Sleek 22.80 mm Chiseled-Slate Zen Suiban!
Z_MOSS_BOT       = Z_POT_SHELF + 0.25                   # 19.85 mm
Z_STONES_BOT     = 27.00
Z_TRUNK_BOT      = 25.40
TRUNK_BASE_XY    = Vector((-12.5, 1.8))
Z_BLOSSOM_FRONT_OFFSET = 2.80                           # Proud back-neck -> ZERO Ø12.7 mm Day-0 craters!

# Trunk-hugging Moyogi Bonsai 1-Piece Cloud Layout (counts balanced to each cloud's unobstructed Ø30mm pinch-open dome!):
PAD_SPECS = [
    ("Pad1_LowerLeft",  Vector((-53.5, -19.5,  84.5)), (33.5, 26.0, 14.4),  20.0,  74.50, Vector((-42.0, -14.0)), 18),
    ("Pad2_LowerRight", Vector(( 41.5, -20.0, 103.5)), (33.5, 26.0, 14.2), -18.0,  93.50, Vector(( 28.0, -14.0)), 16),
    ("Pad3_BackDepth",  Vector((  1.5,  48.5, 106.0)), (30.2, 24.5, 13.8),   6.0,  96.00, Vector((  0.5,  35.0)), 13),
    ("Pad4_MidLeft",    Vector((-43.5,  26.5, 119.5)), (30.4, 24.4, 13.8), -24.0, 109.50, Vector((-32.5,  19.5)), 17),
    ("Pad5_UpperRight", Vector(( 39.5,  25.5, 131.5)), (30.4, 24.4, 13.8),  24.0, 121.50, Vector(( 28.0,  18.5)), 17),
    ("Pad6_CrownApex",  Vector(( -3.5,   0.5, 154.5)), (30.2, 24.2, 14.2),  -4.0, 144.00, Vector(( -3.5,   1.0)), 19),
]
assert sum(p[6] for p in PAD_SPECS) == 100, "Total flower count must equal 100!"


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


def make_swept_clearance_cutter(src_obj, offset_mm, z_offsets, voxel_size=0.34):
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
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    m = bpy.data.meshes.new(f"{name}_Mesh"); bm.to_mesh(m); bm.free()
    ob = bpy.data.objects.new(name, m); bpy.context.collection.objects.link(ob)
    ensure_manifold(ob, check_single_island=True)
    return ob


def chamf_rect_ring(hx, hy, ch, z, subdiv=18):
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


def make_hex_tenon(name, center_xy, z_shoulder, z_seat, cyl_height, r_hex, tip_chamfer=0.75, rot_z=0.0):
    prof = [
        (z_shoulder - 1.20,                 0.0),
        (z_shoulder - 1.20,                 r_hex),
        (z_seat + cyl_height,               r_hex),
        (z_seat + cyl_height + tip_chamfer, max(0.6, r_hex - tip_chamfer)),
        (z_seat + cyl_height + tip_chamfer, 0.0),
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


# ---------------------------------------------------------------------------
# 1. `pot_base`: OPTION C CHISELED-SLATE ZEN SUIBAN ON ARCHED GETA RUNNERS
#    (100% Zero-Support `0%` OH60 + ~148 cm³ 4-Quadrant Bento Vault!)
# ---------------------------------------------------------------------------
def build_pot_base():
    # Grounded Z=0 central shadow plinth + 41.5° dark shadow undercut (`Z=1.40..6.60`, 0% OH50!) +
    # 3 stepped horizontal Nomi-bori split-slate wall bands (`Z=6.60..18.80`) + honed top gallery rim!
    rings = [
        chamf_rect_ring(66.5, 44.8, 3.8,  0.00, subdiv=18),
        chamf_rect_ring(67.2, 45.5, 4.0,  1.40, subdiv=18),
        chamf_rect_ring(71.8, 50.1, 4.4,  6.60, subdiv=18),  # 41.5° self-supporting shadow undercut!
        chamf_rect_ring(70.5, 48.8, 4.2,  8.20, subdiv=18),  # Split-slate strata cleft #1
        chamf_rect_ring(72.1, 50.4, 4.4, 10.60, subdiv=18),
        chamf_rect_ring(70.7, 49.0, 4.2, 12.20, subdiv=18),  # Split-slate strata cleft #2
        chamf_rect_ring(72.3, 50.6, 4.4, 14.60, subdiv=18),
        chamf_rect_ring(70.9, 49.2, 4.2, 16.20, subdiv=18),  # Split-slate strata cleft #3
        chamf_rect_ring(72.5, 50.8, 4.5, 18.80, subdiv=18),
        chamf_rect_ring(72.5, 50.8, 4.5, 22.80, subdiv=18),  # Smooth honed architectural top rim!
    ]
    pot = make_lofted_rings("pot_base", rings)

    # Z-coherent Nomi-bori hand-chiseled slate facets along the 3 rock bands (<= 39° slope everywhere!)
    for v in pot.data.vertices:
        if 6.6 <= v.co.z <= 18.4:
            chisel = 0.88 * (0.5 - abs(noise.noise(Vector((v.co.x * 0.082, v.co.y * 0.082, v.co.z * 0.035)))))
            out_xy = Vector((v.co.x, v.co.y, 0.0)).normalized()
            v.co.x += out_xy.x * chisel
            v.co.y += out_xy.y * chisel
    pot.data.update()

    # Twin Recessed Arched Geta Trestle Runners at `X = ±38.5 mm` standing proud in the front/back shadow reveal!
    for sx in (-1.0, 1.0):
        rx_c = sx * 38.5
        runner = make_lofted_rings(f"GetaRunner_{sx}", [
            chamf_rect_ring(9.2, 46.8, 1.6, 0.00, subdiv=2),
            chamf_rect_ring(10.6,48.6, 1.8, 5.20, subdiv=2),
            chamf_rect_ring(11.8,49.4, 2.0, 7.20, subdiv=2),
        ])
        runner.data.transform(Matrix.Translation((rx_c, 0.0, 0.0)))
        bool_op(pot, runner, 'UNION')

        # 38°-gabled archway through the front & back tips of each Geta runner (0% OH50!)
        for sy_a in (-1.0, 1.0):
            ay_c = sy_a * 47.4
            arch = make_lofted_rings(f"GetaArch_{sx}_{sy_a}", [
                chamf_rect_ring(4.8, 4.2, 0.6, -0.40, subdiv=2),
                chamf_rect_ring(0.8, 4.2, 0.3,  4.50, subdiv=2),
            ])
            arch.data.transform(Matrix.Translation((rx_c, ay_c, 0.0)))
            bool_op(pot, arch, 'DIFFERENCE')

    # Carve smooth rectangular 4-Quadrant Bento Vault (`Z = 2.60..19.60`) + Moss Gallery Shelf (`Z = 19.60..22.80`)!
    cav = make_lofted_rings("SuibanVaultCut", [
        chamf_rect_ring(62.2, 40.5, 3.2,  2.60, subdiv=4),
        chamf_rect_ring(64.8, 43.0, 3.5, Z_POT_SHELF, subdiv=4),
        chamf_rect_ring(67.6, 45.8, 4.0, Z_POT_SHELF + 0.02, subdiv=4),
        chamf_rect_ring(68.1, 46.3, 4.1, 24.50, subdiv=4),
    ])
    bool_op(pot, cav, 'DIFFERENCE')

    # Rear Poka-Yoke Alignment Key Lug on back `+Y` inner gallery wall (`Z = 19.40..22.80`)
    key_lug = make_lofted_rings("PotRearKeyLug", [
        chamf_rect_ring(6.2, 2.4, 1.2, Z_POT_SHELF - 0.30, subdiv=2),
        chamf_rect_ring(5.6, 2.4, 1.2, 22.80, subdiv=2),
    ])
    key_lug.data.transform(Matrix.Translation((0.0, 45.8, 0.0)))
    bool_op(pot, key_lug, 'UNION')

    # 4-Quadrant Stoneware Bento Divider Cross-Ribs (`Z = 2.40..17.60`, clears `Z_MOSS_BOT = 19.85` by 2.25 mm!)
    for nm_r, sx_r, sy_r in [("VaultRibX", 126.5, 1.85), ("VaultRibY", 1.85, 83.0)]:
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 10.0))
        rib = bpy.context.active_object
        rib.scale = (sx_r, sy_r, 15.20)
        bpy.ops.object.transform_apply(location=True, scale=True)
        bool_op(pot, rib, 'UNION')

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 25.0))
    z0_clip = bpy.context.active_object; z0_clip.scale = (220.0, 180.0, 50.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(pot, z0_clip, 'INTERSECT')

    _, vol = ensure_manifold(pot, check_single_island=True)
    assert vol > 60000.0, f"pot_base volume unexpectedly small ({vol:.1f} mm³)!"
    return pot


# ---------------------------------------------------------------------------
# 2. INTEGRATED SANCTUARY (`garden_stones` — Netsuke Kitsune & Chiseled Suiseki!)
# ---------------------------------------------------------------------------
_FOX_PAINT_META = {}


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
            jn = (j + 1) % n_theta
            bm.faces.new((c0, rings[0][jn], rings[0][j]))
    if cap_end:
        t1 = (centers[-1] - centers[-2]).normalized()
        c1 = bm.verts.new(centers[-1] + t1 * end_dome)
        for j in range(n_theta):
            jn = (j + 1) % n_theta
            bm.faces.new((c1, rings[-1][j], rings[-1][jn]))

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def build_leaf_fox_ear(name, base_pos, yaw_deg, roll_deg, pitch_deg, height=5.55, width=2.40, depth=1.60):
    bm = bmesh.new()
    n_h, n_th = 24, 36
    rings = []
    for i in range(n_h):
        u = i / float(n_h - 1)
        w_u = max(0.46, width * (math.sin(math.pi * (0.16 + 0.84 * (1.0 - u))) ** 0.70) * (1.0 - 0.78 * (u ** 1.38)))
        d_u = max(0.40, depth * (1.0 - 0.66 * (u ** 1.15)))
        z_u = u * height
        y_sweep = 0.52 * (u ** 1.55)
        x_sweep = 0.16 * math.sin(u * math.pi)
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
    for j in range(n_th):
        bm.faces.new((cb, rings[0][(j + 1) % n_th], rings[0][j]))
    ct = bm.verts.new((0.0, 0.52, height + 0.28))
    for j in range(n_th):
        bm.faces.new((ct, rings[-1][j], rings[-1][(j + 1) % n_th]))

    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.rotation_euler = (math.radians(pitch_deg), math.radians(roll_deg), math.radians(yaw_deg))
    obj.location = base_pos
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    return obj


def build_shared_garden_base():
    dz = Z_STONES_BOT - 30.20
    stones = []
    specs = [
        (26.5, -6.5, 31.1 + dz, 24.5, 18.8,  2.8,  0.08, "plinth"),
        (25.5,  5.2, 33.6 + dz, 13.0,  8.6, 11.8,  0.28, "suiseki"),
        (39.0,  3.2, 31.2 + dz,  8.6,  6.8,  7.6, -0.42, "suiseki"),
        (16.5,-15.5, 30.6 + dz, 12.4,  9.4,  6.2,  0.16, "tsukubai"),
        ( 9.5,-10.5, 30.0 + dz,  4.0,  3.4,  3.2,  0.35, "pebble"),
        (34.5,-13.0, 30.6 + dz, 12.0, 11.0,  4.6, -0.15, "terrace"),
        (43.5, -4.5, 30.0 + dz,  4.6,  3.8,  3.2, -0.30, "pebble"),
    ]
    for rx, ry, rz, sx, sy, sz, rz_ang, mode in specs:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=(4 if mode == "suiseki" else 3), radius=1.0, location=(0, 0, 0))
        rk = bpy.context.active_object
        for v in rk.data.vertices:
            if mode == "suiseki":
                ang = math.atan2(v.co.y, v.co.x)
                z_n = v.co.z
                ledge = 0.055 * math.sin(z_n * 11.5 + 0.6 * math.cos(2.0 * ang))
                ridge = 1.0 + 0.14 * math.cos(3.0 * ang + z_n * 1.4) + 0.07 * math.sin(5.0 * ang) + ledge
                gn = 0.035 * noise.noise(Vector((v.co.x * 2.8 + rx, v.co.y * 2.8 + ry, z_n * 4.5)))
                v.co.x *= sx * (ridge + gn); v.co.y *= sy * (ridge + gn); v.co.z *= sz * (1.20 if z_n > 0 else 0.65)
                if v.co.z > 0.10 * sz: v.co.x -= 0.24 * v.co.z
            elif mode == "plinth":
                # Pure vertical lower seating collar (`Z = 26.5..28.7 mm`) -> zero overhang & zero tapered moat!
                z_n = v.co.z
                r_xy = math.hypot(v.co.x, v.co.y)
                if -0.75 <= z_n <= 0.35 and r_xy > 0.55:
                    rad_scale = 1.0 / r_xy
                    v.co.x *= sx * rad_scale; v.co.y *= sy * rad_scale
                else:
                    v.co.x *= sx; v.co.y *= sy
                v.co.z = (z_n * 1.75) if z_n >= 0 else (z_n * 2.40)
            elif mode in ("tsukubai", "terrace"):
                v.co.x *= sx; v.co.y *= sy; v.co.z *= sz * (0.76 if v.co.z > 0 else 1.05)
            else:
                v.co.x *= sx; v.co.y *= sy; v.co.z *= sz
        rk.data.update()
        rk.rotation_euler = (0.04 if mode == "suiseki" else 0.0, -0.04 if mode == "suiseki" else 0.0, rz_ang)
        rk.location = (rx, ry, rz)
        bpy.ops.object.select_all(action='DESELECT'); rk.select_set(True); bpy.context.view_layer.objects.active = rk
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        stones.append(rk)

    bpy.ops.object.select_all(action='DESELECT')
    for s in stones: s.select_set(True)
    bpy.context.view_layer.objects.active = stones[0]; bpy.ops.object.join()
    base_cluster = bpy.context.active_object; base_cluster.name = "garden_base_cluster"

    rem = base_cluster.modifiers.new("RemeshBaseStones", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = 0.24
    sm = base_cluster.modifiers.new("SmoothBaseStones", 'SMOOTH'); sm.factor = 0.25; sm.iterations = 1
    apply_all_modifiers(base_cluster)

    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=(16.5, -15.5, 36.2 + dz))
    dish_cut = bpy.context.active_object; dish_cut.scale = (9.4, 6.7, 3.6); dish_cut.rotation_euler = (0.0, 0.0, 0.16)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bool_op(base_cluster, dish_cut, 'DIFFERENCE')

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=11.8, depth=8.0, location=(34.5, -13.0, 33.40 + dz + 4.0))
    bool_op(base_cluster, bpy.context.active_object, 'DIFFERENCE')

    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=1.0, depth=45.0, location=(26.5, -6.0, Z_STONES_BOT + 22.5))
    keep_cyl = bpy.context.active_object; keep_cyl.scale = (26.5, 21.5, 1.0); bpy.ops.object.transform_apply(scale=True)
    bool_op(base_cluster, keep_cyl, 'INTERSECT')

    ensure_manifold(base_cluster, check_single_island=True)
    return base_cluster


def build_sleeping_kitsune_sculpt(center_xy=Vector((34.5, -13.0)), z_seat=30.20):
    """Sculpt an ivory-smooth Netsuke-Grade Sleeping Kitsune (~20.2 x 18.8 x 15.3 mm, 0 supports)."""
    cx, cy = center_xy.x, center_xy.y
    z0 = z_seat - 0.50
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

    nose_pos_w = head_world(0.0, -5.55, -0.88)
    add_head_ellip(0.0, -5.55, -0.88, 0.92, 0.76, 0.70, (-8, 0, 0), subdiv=4)

    ear_l_pos = head_world(-2.15, 0.30, 2.20); ear_r_pos = head_world(2.15, 0.30, 2.20)
    parts.append(build_leaf_fox_ear("FoxEarRight", ear_l_pos, yaw_deg=-42.0, roll_deg=-17.0, pitch_deg=6.0, height=5.55, width=2.40, depth=1.60))
    parts.append(build_leaf_fox_ear("FoxEarLeft",  ear_r_pos, yaw_deg=  6.0, roll_deg= 17.0, pitch_deg=6.0, height=5.55, width=2.40, depth=1.60))

    bpy.ops.object.select_all(action='DESELECT')
    for p in parts: p.select_set(True)
    bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join()
    fox = bpy.context.active_object; fox.name = "SleepingKitsune"

    rem = fox.modifiers.new("FoxVoxel", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = 0.10
    sm = fox.modifiers.new("FoxSmooth", 'SMOOTH'); sm.factor = 0.42; sm.iterations = 5
    apply_all_modifiers(fox)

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
        assert len(target.data.polygons) > 100, "Kitsune detail boolean emptied mesh!"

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

    rem2 = fox.modifiers.new("FoxClean", 'REMESH'); rem2.mode = 'VOXEL'; rem2.voxel_size = 0.105
    sm2 = fox.modifiers.new("FoxPolish", 'SMOOTH'); sm2.factor = 0.12; sm2.iterations = 1
    apply_all_modifiers(fox)
    ensure_manifold(fox, check_single_island=True)

    _FOX_PAINT_META["nose"] = nose_pos_w.copy()
    _FOX_PAINT_META["tail_cream"] = [p.copy() for p in tail_pts[len(tail_pts) // 2:]]
    _FOX_PAINT_META["z_seat"] = z_seat
    return fox


def build_garden_stones_vignette():
    dz = Z_STONES_BOT - 30.20
    st = build_shared_garden_base(); st.name = "garden_stones"
    fox = build_sleeping_kitsune_sculpt(Vector((34.5, -13.0)), z_seat=33.40 + dz)
    bool_op(st, fox, 'UNION')
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(26.5, -6.0, Z_STONES_BOT + 22.5))
    clip_b = bpy.context.active_object; clip_b.scale = (75.0, 65.0, 45.0); bpy.ops.object.transform_apply(location=True, scale=True)
    bool_op(st, clip_b, 'INTERSECT')
    ensure_manifold(st, check_single_island=True)
    return st


# ---------------------------------------------------------------------------
# 3. BOLD S-ZIG-ZAGGING MOYOGI TRUNK + SPUR-FREE COLLARS + 1-PIECE TENONS
# ---------------------------------------------------------------------------
def build_core_and_woodcarved_trunk():
    mball = bpy.data.metaballs.new("CoreTrunkMball")
    mball.resolution = 0.50; mball.threshold = 0.60
    mb_obj = bpy.data.objects.new("CoreTrunkMballObj", mball); bpy.context.collection.objects.link(mb_obj)

    def add_spline_balls(ctrl_pts, radii, samples=16):
        for k in range(len(ctrl_pts) - 1):
            p0, p1 = ctrl_pts[k], ctrl_pts[k + 1]
            if p1.z > p0.z and p0.z > 35.0:
                deg = math.degrees(math.atan2(math.hypot(p1.x - p0.x, p1.y - p0.y), p1.z - p0.z))
                assert deg <= 45.5, f"Steep branch segment {p0} -> {p1}: {deg:.1f}° > 45.5°!"
        pts = catmull_rom_chain(ctrl_pts, samples_per_seg=samples)
        for i, p in enumerate(pts):
            t = i / float(max(1, len(pts) - 1)); sf = t * (len(radii) - 1); idx0 = min(len(radii) - 2, int(sf)); frac = sf - idx0
            r = radii[idx0] * (1.0 - frac) + radii[idx0 + 1] * frac
            el = mball.elements.new(type='BALL'); el.co = (p.x, p.y, p.z); el.radius = r; el.stiffness = 2.2

    trunk_pts = [
        Vector((-12.5,  1.8,  23.2)),
        Vector((-23.5, -1.8,  43.0)),
        Vector(( -4.5,  3.5,  71.5)),
        Vector((-14.8,  2.8,  97.5)),
        Vector(( -3.2,  1.8, 121.5)),
        Vector(( -3.5,  1.0, 139.0)),
        Vector(( -3.5,  1.0, 144.5)),
    ]
    trunk_rads = [15.0, 11.6, 8.9, 6.9, 5.5, 4.45, 4.30]
    add_spline_balls(trunk_pts, trunk_rads, samples=16)

    root_specs = [
        ([Vector((-13.0, 1.8, 38.5)), Vector((-24.5, -5.8, 29.8)), Vector((-36.5, -12.0, 25.6))], [7.4, 4.6, 3.0]),
        ([Vector((-12.5, 1.8, 38.5)), Vector(( -6.0, -6.5, 29.8)), Vector((  0.2, -13.0, 25.6))], [6.8, 4.4, 2.9]),
        ([Vector((-12.5, 1.8, 37.5)), Vector(( -4.0,  8.5, 29.5)), Vector((  4.8,  13.8, 25.6))], [6.5, 4.2, 2.9]),
        ([Vector((-14.0, 2.0, 37.5)), Vector((-26.0,  8.5, 29.5)), Vector((-36.8,  14.8, 25.6))], [6.5, 4.2, 2.9]),
        ([Vector((-13.0, 1.2, 36.5)), Vector((-15.8,-10.5, 29.0)), Vector((-19.0, -19.0, 25.6))], [5.9, 3.8, 2.7]),
        ([Vector((-12.0, 3.0, 36.5)), Vector(( -9.5, 13.5, 29.0)), Vector(( -6.8,  21.5, 25.6))], [5.8, 3.8, 2.7]),
        ([Vector((-14.5, 1.2, 35.5)), Vector((-27.5,  1.0, 28.8)), Vector((-38.0,   1.5, 25.6))], [5.4, 3.6, 2.6]),
        ([Vector((-11.5, 2.5, 35.5)), Vector(( -3.5,  2.2, 28.8)), Vector((  3.2,   2.0, 25.6))], [5.3, 3.5, 2.6]),
    ]
    for rp, rr in root_specs:
        add_spline_balls(rp, rr, samples=12)

    bough_specs = [
        ([Vector((-21.5, -1.5,  42.0)), Vector((-35.0, -9.5,  58.5)), Vector((-37.5,-11.5,  65.5)), Vector((-42.0, -14.0,  71.5)), Vector((-42.0, -14.0,  75.2))], [6.7, 5.3, 4.85, 4.40, 4.25]),
        ([Vector(( -9.5,  1.2,  44.5)), Vector((  9.5, -7.5,  66.5)), Vector(( 14.5, -9.5,  76.5)), Vector(( 28.0, -14.0,  92.0)), Vector(( 28.0, -14.0,  94.2))], [6.7, 5.4, 4.85, 4.40, 4.25]),
        ([Vector(( -5.5,  3.5,  55.0)), Vector(( -2.0, 18.5,  73.5)), Vector((  0.5,  35.0,  91.5)), Vector((  0.5,  35.0,  96.8))], [5.8, 4.9, 4.38, 4.25]),
        ([Vector((-13.5,  3.0,  77.5)), Vector((-23.5, 11.5,  92.5)), Vector((-32.5,  19.5, 105.0)), Vector((-32.5,  19.5, 110.2))], [5.5, 4.7, 4.35, 4.25]),
        ([Vector(( -5.0,  3.5,  71.5)), Vector(( 12.5, 11.0,  93.0)), Vector(( 16.5, 13.5, 103.5)), Vector(( 28.0,  18.5, 117.5)), Vector(( 28.0,  18.5, 122.2))], [5.6, 4.8, 4.50, 4.35, 4.25]),
    ]
    for bp, br in bough_specs:
        add_spline_balls(bp, br, samples=14)

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); mb_obj.select_set(True); bpy.context.view_layer.objects.active = mb_obj
    bpy.ops.object.convert(target='MESH')
    trunk = bpy.context.active_object; trunk.name = "core_trunk"
    sm = trunk.modifiers.new("SmoothCore", 'SMOOTH'); sm.factor = 0.42; sm.iterations = 3; apply_all_modifiers(trunk)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_TRUNK_BOT + 100.0))
    keep_up = bpy.context.active_object; keep_up.scale = (260.0, 260.0, 200.0); bpy.ops.object.transform_apply(scale=True)
    bool_op(trunk, keep_up, 'INTERSECT')

    trunk_pre_tenon = trunk.copy(); trunk_pre_tenon.data = trunk.data.copy(); trunk_pre_tenon.name = "trunk_pre_tenon"
    bpy.context.collection.objects.link(trunk_pre_tenon)
    for _, _, _, _, z_bot, sock_xy, _ in PAD_SPECS:
        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=14.5, depth=18.0, location=(sock_xy.x, sock_xy.y, (z_bot - 4.50) + 9.0))
        bool_op(trunk_pre_tenon, bpy.context.active_object, 'DIFFERENCE')

    ensure_manifold(trunk, check_single_island=True)
    return trunk, trunk_pre_tenon, trunk_pts, trunk_rads, root_specs, bough_specs


def build_woodcarved_bonsai_trunk(canopy_obj, trunk_pts, trunk_rads, root_specs, bough_specs):
    mball = bpy.data.metaballs.new("WoodcarvedTrunkMball")
    mball.resolution = 0.42; mball.threshold = 0.60
    mb_obj = bpy.data.objects.new("WoodcarvedTrunkMballObj", mball); bpy.context.collection.objects.link(mb_obj)
    spine_segments = []

    def add_chain(ctrl_pts, radii, samples=16, knuckle_amp=0.065):
        for k in range(len(ctrl_pts) - 1):
            p0, p1 = ctrl_pts[k], ctrl_pts[k + 1]
            if p1.z > p0.z and p0.z > 35.0:
                deg = math.degrees(math.atan2(math.hypot(p1.x - p0.x, p1.y - p0.y), p1.z - p0.z))
                assert deg <= 45.5, f"Steep bough/fork segment {p0} -> {p1}: {deg:.1f}° > 45.5°!"
        pts = catmull_rom_chain(ctrl_pts, samples_per_seg=samples)
        for k in range(len(pts) - 1): spine_segments.append((pts[k], pts[k + 1]))
        for i, p in enumerate(pts):
            t = i / float(max(1, len(pts) - 1)); sf = t * (len(radii) - 1); i0 = min(len(radii) - 2, int(sf)); fr = sf - i0
            r = radii[i0] * (1.0 - fr) + radii[i0 + 1] * fr
            k_w = min(1.0, max(0.0, (p.z - 36.0) / 8.0))
            el = mball.elements.new(type='BALL'); el.co = (p.x, p.y, p.z)
            el.radius = r * (1.0 + k_w * knuckle_amp * math.sin(t * math.pi * 3.5)); el.stiffness = 2.2

    add_chain(trunk_pts, trunk_rads, samples=16, knuckle_amp=0.07)
    for rp, rr in root_specs: add_chain(rp, rr, samples=12, knuckle_amp=0.0)
    for bp, br in bough_specs: add_chain(bp, br, samples=14, knuckle_amp=0.075)

    cradle_forks = [
        ([Vector((-37.5,-11.5,  65.5)), Vector((-46.5, -18.0,  77.5))], [3.9, 3.35]),
        ([Vector(( 14.5, -9.5,  76.5)), Vector(( 22.5, -16.5,  89.5))], [3.9, 3.35]),
        ([Vector(( -2.0, 18.5,  73.5)), Vector((  5.5,  34.5,  95.0))], [3.8, 3.30]),
        ([Vector((-23.5, 11.5,  92.5)), Vector((-34.5,  21.5, 108.5))], [3.8, 3.30]),
        ([Vector(( 16.5, 13.5, 103.5)), Vector(( 29.5,  21.5, 120.5))], [3.8, 3.30]),
    ]
    for fp, fr in cradle_forks:
        add_chain(fp, fr, samples=10, knuckle_amp=0.035)

    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action='DESELECT'); mb_obj.select_set(True); bpy.context.view_layer.objects.active = mb_obj
    bpy.ops.object.convert(target='MESH')
    trunk = bpy.context.active_object; trunk.name = "bonsai_trunk"
    sm = trunk.modifiers.new("PreSmoothBark", 'SMOOTH'); sm.factor = 0.44; sm.iterations = 3; apply_all_modifiers(trunk)

    kd = KDTree(len(spine_segments)); seg_tans = []
    for idx_k, (pa, pb) in enumerate(spine_segments):
        mid = 0.5 * (pa + pb); kd.insert(mid, idx_k)
        seg_tans.append(((pb - pa).normalized() if (pb - pa).length > 1e-6 else Vector((0.0, 0.0, 1.0)), mid))
    kd.balance()

    for v in trunk.data.vertices:
        z_fade = min(1.0, max(0.0, (v.co.z - 28.0) / 6.0))
        oh_safe = min(1.0, max(0.0, (v.normal.z + 0.62) / 0.30))
        w_tot = z_fade * oh_safe
        if w_tot <= 0.0: continue
        _, idx_near, _ = kd.find(v.co); best_tan, best_proj = seg_tans[idx_near]
        rad_vec = v.co - best_proj; rad_vec -= best_tan * rad_vec.dot(best_tan)
        ref = Vector((0.0, 1.0, 0.0)) if abs(best_tan.y) < 0.9 else Vector((1.0, 0.0, 0.0))
        u_ax = ref.cross(best_tan).normalized(); w_ax = best_tan.cross(u_ax).normalized()
        local_ang = math.atan2(rad_vec.dot(w_ax), rad_vec.dot(u_ax))
        along_s = v.co.z * 0.115
        flute = 0.50 * math.sin(local_ang * 6.0 + along_s * 1.35) + 0.26 * math.cos(local_ang * 3.0 - along_s * 0.85)
        lenticel = -0.14 * (max(0.0, math.sin(v.co.z * 1.45 + 1.8 * math.cos(local_ang * 2.0))) ** 6)
        macro_bark = 0.20 * noise.fractal(Vector((v.co.x * 0.09, v.co.y * 0.09, v.co.z * 0.05)), 1.7, 2.0, 2)
        v.co += v.normal * (w_tot * (flute + lenticel + macro_bark))
    trunk.data.update()

    rem_bark = trunk.modifiers.new("CleanWoodVoxel", 'REMESH'); rem_bark.mode = 'VOXEL'; rem_bark.voxel_size = 0.35
    sm2 = trunk.modifiers.new("PolishWood", 'SMOOTH'); sm2.factor = 0.24; sm2.iterations = 2
    apply_all_modifiers(trunk)

    canopy_drop_cutter = make_swept_clearance_cutter(canopy_obj, offset_mm=0.58, z_offsets=(0.0, 2.0, 4.2, 6.6, 9.5), voxel_size=0.36)
    bool_op(trunk, canopy_drop_cutter, 'DIFFERENCE')
    rem_clean = trunk.modifiers.new("FinalManifoldWood", 'REMESH'); rem_clean.mode = 'VOXEL'; rem_clean.voxel_size = 0.28
    apply_all_modifiers(trunk)

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_TRUNK_BOT + 100.0))
    keep_up = bpy.context.active_object; keep_up.scale = (260.0, 260.0, 200.0); bpy.ops.object.transform_apply(scale=True)
    bool_op(trunk, keep_up, 'INTERSECT')

    # Spur-free vertical collars (`r = 4.55 mm` under Ø15.0 mm flat `z_bot` cloud hub) + `6.35 mm` 1-piece hex tenons!
    for p_idx, (_, _, _, _, z_bot, sock_xy, _) in enumerate(PAD_SPECS):
        z_shoulder = z_bot - CLR_STRUCT_AXIAL
        collar_riser = make_revolved_solid(f"CollarRiser_{p_idx}", [
            (z_shoulder - 7.50, 0.00),
            (z_shoulder - 2.00, 4.55),
            (z_shoulder + 2.00, 4.55),
            (z_shoulder + 2.00, 0.00),
        ], n_theta=48)
        collar_riser.data.transform(Matrix.Translation((sock_xy.x, sock_xy.y, 0.0)))
        bool_op(trunk, collar_riser, 'UNION')

        bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=5.15, depth=14.0, location=(sock_xy.x, sock_xy.y, z_shoulder + 7.0))
        bool_op(trunk, bpy.context.active_object, 'DIFFERENCE')

        tenon = make_hex_tenon(
            f"WoodTenon_{p_idx}", sock_xy,
            z_shoulder=z_shoulder, z_seat=z_bot,
            cyl_height=6.35,
            r_hex=3.85, tip_chamfer=0.75, rot_z=math.radians(p_idx * 15.0)
        )
        bool_op(trunk, tenon, 'UNION')

    base_hex_cut = make_hex_socket_cutter("WoodTrunkBaseHexCut", TRUNK_BASE_XY, z_bed=Z_TRUNK_BOT, cyl_depth=5.60, r_hex=6.45, rot_z=0.0, bed_chamfer=0.55)
    bool_op(trunk, base_hex_cut, 'DIFFERENCE')

    ensure_manifold(trunk, check_single_island=True)
    return trunk


# ---------------------------------------------------------------------------
# 4. `moss_lid`: VELVET KYOTO TEMPLE MOSS SYNCED TO RECTANGULAR SUIBAN SHELF
# ---------------------------------------------------------------------------
def build_moss_lid(garden_stones_final, bonsai_trunk_final):
    random.seed(108)
    dz = Z_MOSS_BOT - 23.05  # -3.20 mm shift matching sleeker 22.8 mm Suiban
    balls = []
    def add_sphere(x, y, z, sx, sy, sz):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(x, y, z))
        ob = bpy.context.active_object; ob.scale = (sx, sy, sz); bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        balls.append(ob)

    # Full rectangular Suiban bed coverage (plump pillows in outer garden & corners, low natural apron under roots/stones)
    add_sphere(0.0, 0.0, 25.0 + dz, 78.0, 56.0, 7.6)
    add_sphere(-16.0, 3.0, 28.4 + dz, 28.0, 22.5, 4.6)
    add_sphere(18.0, -3.0, 28.0 + dz, 29.0, 22.5, 4.4)
    for sx_c in (-1.0, 1.0):
        for sy_c in (-1.0, 1.0):
            add_sphere(sx_c * 53.5, sy_c * 34.5, 27.6 + dz, 21.0, 17.5, 5.4)

    for i in range(40):
        th = 2.0 * math.pi * i / 40.0 + random.uniform(-0.04, 0.04)
        mx = 60.5 * math.cos(th); my = 41.5 * math.sin(th)
        mz = 28.0 + dz + (1.4 if mx < -4 else 0.5) + random.uniform(-0.5, 0.8)
        add_sphere(mx, my, mz, random.uniform(11.0, 15.5), random.uniform(9.5, 13.5), random.uniform(4.4, 5.8))

    for i in range(28):
        mx = random.uniform(-52.0, 48.0); my = random.uniform(-34.0, 34.0)
        mz = 28.8 + dz + (1.2 if mx < 0 else 0.3) + random.uniform(-0.5, 0.8)
        add_sphere(mx, my, mz, random.uniform(9.0, 14.0), random.uniform(8.2, 12.2), random.uniform(4.0, 5.2))

    bpy.ops.object.select_all(action='DESELECT')
    for b in balls: b.select_set(True)
    bpy.context.view_layer.objects.active = balls[0]; bpy.ops.object.join()
    moss = bpy.context.active_object; moss.name = "moss_lid"

    for v in moss.data.vertices:
        if v.co.z > 27.0 + dz:
            p1 = Vector((v.co.x * 0.12, v.co.y * 0.12, v.co.z * 0.12))
            p2 = Vector((v.co.x * 0.34, v.co.y * 0.34, v.co.z * 0.34))
            v.co += v.normal * (0.42 * noise.fractal(p1, 1.8, 2.0, 3) + 0.14 * abs(noise.noise(p2)))
    moss.data.update()

    rem = moss.modifiers.new("RemeshMoss", 'REMESH'); rem.mode = 'VOXEL'; rem.voxel_size = 0.42
    sm = moss.modifiers.new("SmoothMoss", 'SMOOTH'); sm.factor = 0.36; sm.iterations = 2
    apply_all_modifiers(moss)

    # Smoothly grade moss height around BOTH pockets AFTER voxelization so moss cradles roots & stones flush
    # instead of towering into 4-6 mm vertical shadow canyons!
    for v in moss.data.vertices:
        if v.co.z <= Z_MOSS_BOT + 1.0:
            continue
        # 1. Nebari Root Apron around TRUNK_BASE_XY: cradle outer roots gently at Z~27.65 mm, rising to ~28.8 mm near collar
        d_rt = math.hypot((v.co.x - TRUNK_BASE_XY.x) / 31.0, (v.co.y - TRUNK_BASE_XY.y) / 25.0)
        if d_rt < 1.38:
            w_rt = 1.0 if d_rt <= 0.88 else 0.5 * (1.0 + math.cos(math.pi * (d_rt - 0.88) / 0.50))
            z_cap_rt = 27.65 + 1.15 * max(0.0, 1.0 - d_rt / 0.55)
            if v.co.z > z_cap_rt:
                v.co.z = v.co.z * (1.0 - w_rt) + z_cap_rt * w_rt
        # 2. Kitsune Sanctuary Stone Apron: meet the vertical stone seating collar cleanly at Z~28.85 mm (zero moat!)
        d_st = math.hypot((v.co.x - 26.5) / 27.8, (v.co.y + 6.5) / 21.8)
        if d_st < 1.38:
            w_st = 1.0 if d_st <= 0.96 else 0.5 * (1.0 + math.cos(math.pi * (d_st - 0.96) / 0.42))
            z_cap_st = 28.85
            if v.co.z > z_cap_st:
                v.co.z = v.co.z * (1.0 - w_st) + z_cap_st * w_st
    moss.data.update()

    # Trim cleanly to rectangular Suiban shelf (`67.32 x 45.52 mm` -> crisp ~0.30 mm radial bento-lid slip fit!)
    trim_solid = make_lofted_rings("MossRectTrim", [
        chamf_rect_ring(67.32, 45.52, 3.8, Z_MOSS_BOT, subdiv=6),
        chamf_rect_ring(67.42, 45.62, 3.9, 25.00, subdiv=6),
        chamf_rect_ring(67.42, 45.62, 3.9, 44.00, subdiv=6),
    ])
    bool_op(moss, trim_solid, 'INTERSECT')

    # Subtract Rear Poka-Yoke Key Notch (`+0.32 mm` clearance around `PotRearKeyLug`!)
    key_notch = make_lofted_rings("MossRearKeyNotch", [
        chamf_rect_ring(6.58, 2.80, 1.3, Z_MOSS_BOT - 0.50, subdiv=2),
        chamf_rect_ring(6.05, 2.80, 1.3, 25.50, subdiv=2),
    ])
    key_notch.data.transform(Matrix.Translation((0.0, 45.8, 0.0)))
    bool_op(moss, key_notch, 'DIFFERENCE')

    # Tight 0.20 mm smooth-wall Bambu A1 slip-fit pockets cut directly from the FINAL printed stones & fluted trunk!
    st_swept = make_swept_clearance_cutter(
        garden_stones_final, offset_mm=0.20,
        z_offsets=(-0.15, 0.00, 0.70, 1.50, 2.50, 4.00, 6.00, 8.50), voxel_size=0.22
    )
    bool_op(moss, st_swept, 'DIFFERENCE')

    tr_swept = make_swept_clearance_cutter(
        bonsai_trunk_final, offset_mm=0.20,
        z_offsets=(-0.15, 0.00, 0.70, 1.50, 2.50, 3.80, 5.40, 7.50, 10.00), voxel_size=0.22
    )
    bool_op(moss, tr_swept, 'DIFFERENCE')

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=9.2, depth=14.0, location=(TRUNK_BASE_XY.x, TRUNK_BASE_XY.y, (Z_TRUNK_BOT - 0.15) + 7.0))
    bool_op(moss, bpy.context.active_object, 'DIFFERENCE')

    boss = make_revolved_solid("MossTrunkBoss", [
        (Z_TRUNK_BOT - 2.50, 0.00), (Z_TRUNK_BOT - 2.50, 6.28),
        (Z_TRUNK_BOT + 4.40, 6.28), (Z_TRUNK_BOT + 5.00, 5.68), (Z_TRUNK_BOT + 5.00, 0.00),
    ], n_theta=6)
    boss.data.transform(Matrix.Translation((TRUNK_BASE_XY.x, TRUNK_BASE_XY.y, 0.0)))
    bool_op(moss, boss, 'UNION')

    _, vol = ensure_manifold(moss, check_single_island=True)
    assert vol > 30000.0, f"moss_lid volume unexpectedly small ({vol:.1f} mm³)!"
    return moss


# ---------------------------------------------------------------------------
# 5. TIGHTENED 3-RIB REUSABLE BLOSSOMS & 1-PIECE BILLOWING CLOUDS
# ---------------------------------------------------------------------------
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

    # 3 Slicer-Resolvable Longitudinal Friction Ribs (`Ø3.12 mm` shaft + `0.110 mm` ribs = `Ø3.340 mm` crest over `2.30 mm`!)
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
        rings.append([bm.verts.new(((r_base + lobe_a * ((0.5 + 0.5 * math.cos(3.0 * (2.0 * math.pi * it / n_th))) ** 1.6)) * math.cos(2.0 * math.pi * it / n_th),
                                    (r_base + lobe_a * ((0.5 + 0.5 * math.cos(3.0 * (2.0 * math.pi * it / n_th))) ** 1.6)) * math.sin(2.0 * math.pi * it / n_th), zp)) for it in range(n_th)])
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
    m = bpy.data.meshes.new("BudCalyxProto"); bm.to_mesh(m); bm.free()
    return m


def make_angle_compensated_socket_cutter_mesh(nominal_clr, cos_theta):
    sin2 = max(0.0, 1.0 - cos_theta * cos_theta)
    r_bore = R_RIB_MAX + max(0.018, nominal_clr - 0.014 * sin2)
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
        ( 1.35, r_mouth + 0.04),  # Crater-free mouth up to +1.35mm above foliage!
        ( 1.50, 4.35),
        ( 1.88, 6.35),
        ( 6.20, 7.20),
        ( 6.20, 0.00),
    ]
    obj = make_revolved_solid("SocketCutterAng", prof, n_theta=64, xy_func=bore_xy)
    m = obj.data.copy()
    bpy.data.objects.remove(obj, do_unlink=True)
    return m


def build_canopy_pads_and_mounts(core_trunk, trunk_pre_tenon):
    random.seed(42)
    pad_objs, pad_shell_objs = [], []
    pad_bvhs, pad_bms = [], []

    tr_clr = make_inflated_cutter(trunk_pre_tenon, offset_mm=0.45, voxel_size=0.35)
    m_pre = trunk_pre_tenon.data; bpy.data.objects.remove(trunk_pre_tenon, do_unlink=True); bpy.data.meshes.remove(m_pre, do_unlink=True)

    bm_trunk = bmesh.new(); bm_trunk.from_mesh(core_trunk.data); trunk_bvh = BVHTree.FromBMesh(bm_trunk)
    calyx_mesh_proto = make_bud_calyx_crown_mesh()
    cutter_bins = {
        b_i: make_angle_compensated_socket_cutter_mesh(CLR_FLOWER_RAD, cos_v)
        for b_i, cos_v in enumerate((0.96, 0.84, 0.66, 0.44))
    }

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

    # Pass 1: Sculpt 6 seamless 1-piece 360°-billowing clouds with undulating undersides + grounded `z_bot` collar hubs!
    for pad_idx, (p_name, center, (rx, ry, rz), rot_deg, z_bot, sock_xy, n_buds) in enumerate(PAD_SPECS):
        rng = random.Random(300 + pad_idx * 37)
        rot_rad = math.radians(rot_deg); ca, sa = math.cos(rot_rad), math.sin(rot_rad)
        z_eq = z_bot + Z_EQ_ABOVE_COLLAR

        puffs = []
        def add_puff_local(lx, ly, cz_off, sx, sy, sz_up, sz_dn):
            wx, wy = center.x + lx * ca - ly * sa, center.y + lx * sa + ly * ca
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(0.0, 0.0, 0.0))
            sp = bpy.context.active_object
            for v in sp.data.vertices:
                x, y, z = v.co.x, v.co.y, v.co.z
                px, py = x * sx, y * sy
                pz = z_eq + cz_off + z * (sz_up if z >= 0.0 else sz_dn)
                v.co = Vector((wx + px * ca - py * sa, wy + px * sa + py * ca, pz))
            sp.data.update(); puffs.append(sp)

        add_puff_local( 0.0,         0.0,       0.0, rx * 0.68, ry * 0.68, rz * 1.08, 4.2)
        add_puff_local(-rx * 0.42, -ry * 0.10,  0.0, rx * 0.48, ry * 0.48, rz * 0.84, 3.8)
        add_puff_local( rx * 0.40, -ry * 0.08,  0.0, rx * 0.46, ry * 0.46, rz * 0.82, 3.8)
        add_puff_local( rx * 0.06,  ry * 0.36,  0.0, rx * 0.45, ry * 0.45, rz * 0.84, 3.8)

        dx_s, dy_s = sock_xy.x - center.x, sock_xy.y - center.y
        add_puff_local((dx_s * ca + dy_s * sa) * 0.88, (-dx_s * sa + dy_s * ca) * 0.88, -1.0, 14.2, 13.2, 14.4, 4.4)

        # Asymmetric undulating outer perimeter lobes (no flat horizontal split seam!)
        for k in range(18):
            th = 2.0 * math.pi * k / 18.0 + rng.uniform(-0.09, 0.09)
            asym = 1.0 + 0.07 * math.cos(th - 0.6 * pad_idx) + 0.05 * math.sin(2.0 * th + pad_idx)
            undul_z = 0.85 * math.sin(3.0 * th + pad_idx * 0.8) + 0.45 * math.cos(2.0 * th - pad_idx)
            rf = rng.uniform(0.54, 0.64); sr = rx * rng.uniform(0.22, 0.28)
            add_puff_local(rx * rf * asym * math.cos(th), ry * rf * asym * math.sin(th), undul_z,
                           sr * 1.04, sr * 0.94, rng.uniform(7.8, 10.6), rng.uniform(3.2, 4.3))

        for k in range(16):
            u = (k + 0.5) / 16.0; rf = 0.12 + 0.45 * math.sqrt(u); th = k * golden_ang + pad_idx * 0.9
            add_puff_local(rx * rf * math.cos(th), ry * rf * math.sin(th), rng.uniform(3.8, 7.2),
                           rx * rng.uniform(0.22, 0.29), ry * rng.uniform(0.24, 0.31),
                           rng.uniform(5.8, 7.8), 3.6)

        bpy.ops.object.select_all(action='DESELECT')
        for sp in puffs: sp.select_set(True)
        bpy.context.view_layer.objects.active = puffs[0]; bpy.ops.object.join()
        pad = bpy.context.active_object; pad.name = p_name

        r1 = pad.modifiers.new("V1", 'REMESH'); r1.mode = 'VOXEL'; r1.voxel_size = 0.38
        s1 = pad.modifiers.new("S1", 'SMOOTH'); s1.factor = 0.38; s1.iterations = 2
        apply_all_modifiers(pad)

        for v in pad.data.vertices:
            tuft = 0.50 * (0.65 - abs(noise.noise(v.co * 0.23))) + 0.20 * (0.55 - abs(noise.noise(v.co * 0.50)))
            v.co += v.normal * tuft
        pad.data.update()

        r2 = pad.modifiers.new("V2", 'REMESH'); r2.mode = 'VOXEL'; r2.voxel_size = 0.34
        s2 = pad.modifiers.new("S2", 'SMOOTH'); s2.factor = 0.22; s2.iterations = 1
        apply_all_modifiers(pad)

        bool_op(pad, tr_clr, 'DIFFERENCE', delete_cutter=False)

        # Keep outer billowing lobes >= `z_bot + 1.70 mm` so `On build plate only` Tree Supports have clean room!
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(center.x, center.y, (z_bot + 1.70) + 30.0))
        lobe_floor = bpy.context.active_object; lobe_floor.scale = (120.0, 100.0, 60.0); bpy.ops.object.transform_apply(location=True, scale=True)
        bool_op(pad, lobe_floor, 'INTERSECT')

        # Union Sleek Grounded Central Branch-Collar Hub at `z_bot` (`r = 5.45 mm` — flush with wood collar, zero step!)
        hub = make_revolved_solid(f"PadCollarHub_{pad_idx}", [
            (z_bot - 1.20, 0.00),
            (z_bot - 1.20, 5.45),
            (z_bot + 0.25, 5.45),
            (z_bot + 2.40, 8.80),
            (z_bot + 4.20, 0.00),
        ], n_theta=64)
        hub.data.transform(Matrix.Translation((sock_xy.x, sock_xy.y, 0.0)))
        bool_op(pad, hub, 'UNION')

        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(center.x, center.y, z_bot + 35.0))
        z_bed_clip = bpy.context.active_object; z_bed_clip.scale = (125.0, 105.0, 70.0); bpy.ops.object.transform_apply(location=True, scale=True)
        bool_op(pad, z_bed_clip, 'INTERSECT')
        ensure_manifold(pad, check_single_island=True)

        sh_copy = bpy.data.objects.new(f"PadShell_{pad_idx}", pad.data.copy())
        bpy.context.collection.objects.link(sh_copy); pad_shell_objs.append(sh_copy)

        # Self-bridging gabled blind hex socket (`r_hex=4.02 mm`, depth `6.90 mm`)
        hex_sock = make_hex_socket_cutter(
            f"PadHexBlind_{pad_idx}", sock_xy, z_bed=z_bot, cyl_depth=6.90,
            r_hex=4.02, rot_z=math.radians(pad_idx * 15.0), bed_chamfer=0.40
        )
        bool_op(pad, hex_sock, 'DIFFERENCE')

        # Hidden `1..6` ID Pips engraved on the flat `z_bot` collar ring (`r = 4.78 mm` — invisible when assembled!)
        for d_i in range(pad_idx + 1):
            ang_id = math.radians(-90.0 + d_i * 42.0)
            px_id = sock_xy.x + 4.78 * math.cos(ang_id)
            py_id = sock_xy.y + 4.78 * math.sin(ang_id)
            pip_cut = make_revolved_solid(f"HubID_{pad_idx}_{d_i}", [
                (z_bot - 0.25, 0.00), (z_bot - 0.25, 0.44), (z_bot + 0.42, 0.16), (z_bot + 0.42, 0.00)
            ], n_theta=18)
            pip_cut.data.transform(Matrix.Translation((px_id, py_id, 0.0)))
            bool_op(pad, pip_cut, 'DIFFERENCE')

        ensure_manifold(pad, check_single_island=True)
        bm_p = bmesh.new(); bm_p.from_mesh(pad.data)
        pad_objs.append(pad); pad_bms.append(bm_p); pad_bvhs.append(BVHTree.FromBMesh(bm_p))

    # Mandatory Canopy Open-Sky Audit: <= 7.0% XY roof shading!
    for i_aud in range(len(PAD_SPECS)):
        nm_a, c_a, _, _, _, _, _ = PAD_SPECS[i_aud]
        tot_top, shaded_top = 0, 0
        for ix in range(-95, 95, 2):
            for iy in range(-68, 82, 2):
                hi, _, _, _ = pad_bvhs[i_aud].ray_cast(Vector((ix, iy, c_a.z + 24.0)), Vector((0.0, 0.0, -1.0)), 36.0)
                if hi is not None:
                    tot_top += 1
                    if any(pad_bvhs[j_aud].ray_cast(hi + Vector((0.0, 0.0, 0.5)), Vector((0.0, 0.0, 1.0)), 100.0)[0] is not None
                           for j_aud in range(i_aud + 1, len(PAD_SPECS))):
                        shaded_top += 1
        pct_roof = 100.0 * shaded_top / max(1, tot_top)
        print(f"  [Open-Sky Audit] {nm_a:16s}: {pct_roof:4.1f}% XY roof overlap (<= 7.0% target)")
        assert pct_roof <= 7.0, f"{nm_a} XY roof overlap too high ({pct_roof:.1f}% > 7.0%)!"

    def petal_dist(sa, sb):
        return ((sa[0] + sa[1] * Z_BLOSSOM_FRONT_OFFSET) - (sb[0] + sb[1] * Z_BLOSSOM_FRONT_OFFSET)).length

    def site_ok_pair(sa, sb, min_pet=11.00, min_base=9.00):
        return (sa[0] - sb[0]).length >= min_base and petal_dist(sa, sb) >= min_pet

    # Pass 2: Pre-filter 360°-closed finger-accessible sites (`10°..65°`) & pack Botanical Umbel Clusters!
    all_mounts = []
    for pad_idx, (p_name, center, (rx, ry, rz), rot_deg, z_bot, sock_xy, n_buds) in enumerate(PAD_SPECS):
        pad = pad_objs[pad_idx]
        bvh_pad = pad_bvhs[pad_idx]
        z_eq = z_bot + Z_EQ_ABOVE_COLLAR

        strict_sites = []
        fallback_sites = []
        other_pad_ids = [o_i for o_i in range(len(PAD_SPECS)) if o_i != pad_idx]
        verts = pad.data.vertices
        for idx_v in range(0, len(verts), 2):
            v = verts[idx_v]; pos = v.co.copy()
            if pos.z < z_eq + 3.20: continue
            ux_n = (pos.x - center.x) / rx; uy_n = (pos.y - center.y) / ry
            r_dome = math.hypot(ux_n, uy_n)
            if r_dome > 1.03: continue
            macro_n = Vector((ux_n * 1.06, uy_n * 1.06, max(0.43, 1.04 - 0.60 * r_dome))).normalized()
            n_sock = (macro_n * 0.88 + v.normal * 0.12).normalized()
            if n_sock.z < 0.423: continue

            # 1. Direct line-of-sight insertion axis clear out to 85 mm against trunk & ALL other 5 clouds!
            ray_o = pos + n_sock * 2.5
            if trunk_bvh.ray_cast(ray_o, n_sock, 85.0)[0] is not None: continue
            if any(pad_bvhs[o_i].ray_cast(ray_o, n_sock, 85.0)[0] is not None for o_i in other_pad_ids):
                continue

            # 2. True 3D Human Two-Finger Pinch Cylinder along `n_sock` (`d = 6..56 mm`)!
            #    Guarantees effortless thumb+index insertion even after ALL 6 clouds are installed.
            min_pinch_r = 999.0
            for d_p in (6.0, 12.0, 18.0, 24.0, 30.0, 36.0, 42.0, 48.0, 54.0):
                probe = pos + n_sock * d_p
                t_hit = trunk_bvh.find_nearest(probe)
                if t_hit[3] is not None:
                    # +1.5 mm safety buffer on core_trunk for carved bark flutes & cradle forks
                    r_tr = t_hit[3] - 1.5
                    if r_tr < min_pinch_r: min_pinch_r = r_tr
                for o_i in other_pad_ids:
                    p_hit = pad_bvhs[o_i].find_nearest(probe)
                    if p_hit[3] is not None and p_hit[3] < min_pinch_r:
                        min_pinch_r = p_hit[3]
                if min_pinch_r < 13.5:
                    break
            if min_pinch_r < 13.5: continue

            # 3. Overhead `+Z` finger approach (`r = 10.5 mm` cylinder against ALL other clouds & trunk!)
            p_crown = pos + n_sock * 2.8
            z_ovh_ok_strict = True
            z_ovh_ok_fb = True
            for dz_p in (6.0, 12.0, 18.0, 24.0, 30.0, 36.0):
                pz = p_crown + Vector((0.0, 0.0, dz_p))
                blocked_z = ((trunk_bvh.find_nearest(pz)[3] or 999.0) < 11.5 or
                             any((pad_bvhs[o_i].find_nearest(pz)[3] or 999.0) < 10.5 for o_i in other_pad_ids))
                if blocked_z:
                    z_ovh_ok_strict = False
                    if dz_p <= 24.0:
                        z_ovh_ok_fb = False
                        break
            if not z_ovh_ok_fb: continue

            ref = Vector((0.0, 1.0, 0.0)) if abs(n_sock.y) < 0.9 else Vector((1.0, 0.0, 0.0))
            tx = ref.cross(n_sock).normalized(); ty = n_sock.cross(tx).normalized()

            if (pos - n_sock * 4.55).z < z_bot + 3.20: continue
            if not is_inside_solid_bvh(bvh_pad, pos - n_sock * 4.55): continue
            ok_bore = True
            for zl in (-0.65, -1.55, -2.55, -3.65):
                for ka in range(8):
                    ang = 2.0 * math.pi * ka / 8.0
                    probe = pos + n_sock * zl + (tx * math.cos(ang) + ty * math.sin(ang)) * 2.18
                    if probe.z < z_bot + 3.00 or not is_inside_solid_bvh(bvh_pad, probe):
                        ok_bore = False; break
                if not ok_bore: break
            if not ok_bore: continue

            ok_air = True
            for ka in range(8):
                ang = 2.0 * math.pi * ka / 8.0
                rad_v = tx * math.cos(ang) + ty * math.sin(ang)
                if (is_inside_solid_bvh(bvh_pad, pos + n_sock * 2.20 + rad_v * 4.80) or
                    is_inside_solid_bvh(bvh_pad, pos + n_sock * 3.80 + rad_v * 5.80) or
                    is_inside_solid_bvh(bvh_pad, pos + n_sock * 5.40 + rad_v * 5.80)):
                    ok_air = False; break
            if not ok_air: continue

            if min_pinch_r >= 15.5 and z_ovh_ok_strict:
                strict_sites.append((pos, n_sock))
            else:
                fallback_sites.append((pos, n_sock))

        all_ergo_sites = strict_sites + fallback_sites
        print(f"  [3D Pinch-Cylinder Filter] {p_name:16s}: {len(strict_sites):5d} EASY (Ø31mm) + {len(fallback_sites):4d} GOOD (Ø27mm) sites (need {n_buds})")
        assert len(all_ergo_sites) >= n_buds * 3, f"Too few ergonomic pinch-open sites on {p_name}: {len(all_ergo_sites)}"

        prev_global = [(pm[1], pm[2]) for pm in all_mounts]
        pad_chosen = []
        # First try strictly EASY (Ø31 mm) pool; only if needed allow Ø27 mm GOOD fallback sites (still 0 Difficult!)
        for pool_idx, valid_sites in enumerate((strict_sites, all_ergo_sites)):
            if len(valid_sites) < n_buds * 2:
                continue
            cheek_sorted = sorted(valid_sites, key=lambda c: (c[0].y - center.y) / ry + 0.42 * c[1].z)
            for trial in range(60):
                rng_t = random.Random(500 + pad_idx * 97 + pool_idx * 701 + trial * 13)
                ang_off = trial * 0.24
                spray_angs = [a + ang_off for a in (-2.05, -1.18, -0.32, 0.62, 1.68, 2.55)]
                rng_t.shuffle(spray_angs)
                seed_sep = 16.5 if trial < 20 else (14.5 if trial < 40 else 12.8)
                spray_seeds = []
                for s_ang in spray_angs[:5]:
                    tx_s = center.x + rx * 0.72 * math.cos(s_ang)
                    ty_s = center.y + ry * 0.72 * math.sin(s_ang)
                    cand_s = min(valid_sites, key=lambda c: math.hypot(c[0].x - tx_s, c[0].y - ty_s))
                    if (all(petal_dist(cand_s, ps) >= seed_sep for ps in spray_seeds) and
                        all(site_ok_pair(cand_s, pg, 11.0, 9.1) for pg in prev_global)):
                        spray_seeds.append(cand_s)

                cand_chosen = []
                tight_budget = 3 if trial < 24 else (4 if trial < 42 else 6)
                used_tight = 0
                for seed in spray_seeds:
                    if len(cand_chosen) < n_buds and all(site_ok_pair(seed, pc, 10.90, 9.05) for pc in cand_chosen + prev_global):
                        cand_chosen.append(seed)
                    near_seed = sorted(valid_sites, key=lambda c: (c[0] - seed[0]).length)
                    added_sis = 0
                    for cc in near_seed:
                        if len(cand_chosen) >= n_buds or added_sis >= 2: break
                        d_s = (cc[0] - seed[0]).length
                        if 9.0 <= d_s <= 14.8:
                            if all(site_ok_pair(cc, pc, 10.90, 9.00) for pc in cand_chosen + prev_global):
                                cand_chosen.append(cc); added_sis += 1
                            elif used_tight < tight_budget and all(site_ok_pair(cc, pc, 9.75, 8.60) for pc in cand_chosen + prev_global):
                                cand_chosen.append(cc); added_sis += 1; used_tight += 1

                iter_sites = cheek_sorted if (trial % 2 == 0) else rng_t.sample(valid_sites, len(valid_sites))
                for min_pet_pass, min_base_pass, allow_tight in [
                    (11.00, 9.10, False),
                    (10.75, 8.90, False),
                    ( 9.75, 8.55, True),
                ]:
                    if len(cand_chosen) >= n_buds: break
                    for cc in iter_sites:
                        if len(cand_chosen) >= n_buds: break
                        if allow_tight and used_tight >= tight_budget: break
                        if all(site_ok_pair(cc, pc, min_pet_pass, min_base_pass) for pc in cand_chosen + prev_global):
                            cand_chosen.append(cc)
                            if allow_tight: used_tight += 1

                if len(cand_chosen) > len(pad_chosen):
                    pad_chosen = cand_chosen
                if len(pad_chosen) == n_buds:
                    break
            if len(pad_chosen) == n_buds:
                break

        assert len(pad_chosen) == n_buds, f"Expected {n_buds} clustered sites on {p_name}, got {len(pad_chosen)}!"
        for sp, sn in pad_chosen:
            all_mounts.append((pad_idx, sp.copy(), sn.copy()))

    # Pass 3: Union Crater-Free 3-Sepal *Gaku* Buds onto 1-piece `Pad`, THEN cut Tightened Angle-Compensated Bores!
    min_bottom_lip_mm = 999.0
    verified_bores = 0
    for pad_idx, (p_name, center, (rx, ry, rz), rot_deg, z_bot, sock_xy, n_buds) in enumerate(PAD_SPECS):
        pad = pad_objs[pad_idx]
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
        assert pad_vol > 18000.0, f"Pad {p_name} volume unexpectedly small ({pad_vol:.1f} mm³)!"

        bm_post = bmesh.new(); bm_post.from_mesh(pad.data); post_bvh = BVHTree.FromBMesh(bm_post)
        for loc, norm in pad_mounts:
            ref = Vector((0.0, 1.0, 0.0)) if abs(norm.y) < 0.9 else Vector((1.0, 0.0, 0.0))
            tx = ref.cross(norm).normalized(); ty = norm.cross(tx).normalized()
            z_proj = Vector((0.0, 0.0, 1.0)) - norm * norm.z
            bot_dir = -(z_proj.normalized() if z_proj.length > 1e-4 else ty)
            solid_bot_h = sum(0.15 for step_k in range(15) if is_inside_solid_bvh(post_bvh, loc + norm * (-0.55 - step_k * 0.15) + bot_dir * 1.98))
            if solid_bot_h < min_bottom_lip_mm: min_bottom_lip_mm = solid_bot_h
            assert solid_bot_h >= 1.80, f"Missing lower wall on {p_name} at {loc}: bottom_lip={solid_bot_h:.2f} mm!"
            assert post_bvh.ray_cast(loc + norm * 2.5, norm, 4.0)[0] is None, f"Overhang blockade above socket on {p_name}!"
            verified_bores += 1
        bm_post.free()

    for bm_bvh in pad_bms: bm_bvh.free()
    bm_trunk.free()
    m_tr = tr_clr.data; bpy.data.objects.remove(tr_clr, do_unlink=True); bpy.data.meshes.remove(m_tr, do_unlink=True)
    for m_cb in cutter_bins.values(): bpy.data.meshes.remove(m_cb, do_unlink=True)
    bpy.data.meshes.remove(calyx_mesh_proto, do_unlink=True)

    min_d = min((all_mounts[i][1] - all_mounts[j][1]).length for i in range(100) for j in range(i + 1, 100))
    min_petal_d = min(((all_mounts[i][1] + all_mounts[i][2] * Z_BLOSSOM_FRONT_OFFSET) - (all_mounts[j][1] + all_mounts[j][2] * Z_BLOSSOM_FRONT_OFFSET)).length for i in range(100) for j in range(i + 1, 100))
    max_tilt_deg = max(math.degrees(math.acos(max(-1.0, min(1.0, m[2].z)))) for m in all_mounts)
    print(f"[Solver] Verified {verified_bores}/100 Tightened 3-Rib Sockets! max_cheek_tilt={max_tilt_deg:.1f}° (<=65.0°) | min_lip={min_bottom_lip_mm:.2f} mm | min_petal_d={min_petal_d:.2f} mm")
    assert verified_bores == 100 and min_d >= 8.4 and min_petal_d >= 9.5

    return pad_objs, pad_shell_objs, all_mounts, min_petal_d


# ---------------------------------------------------------------------------
# 6. EXPORT STLS, FULL BOOLEAN AUDIT & CYCLES STUDIO RENDERS
# ---------------------------------------------------------------------------
def export_single_stl(obj, path):
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True); bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


def bbox_dims(obj):
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    return (round(max(p.x for p in pts) - min(p.x for p in pts), 2),
            round(max(p.y for p in pts) - min(p.y for p in pts), 2),
            round(max(p.z for p in pts) - min(p.z for p in pts), 2))


def make_mat(name, rgba, roughness=0.42, subsurface=0.0):
    mat = bpy.data.materials.new(name=name); bsdf = mat.node_tree.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba; bsdf.inputs["Roughness"].default_value = roughness
        if "Subsurface Weight" in bsdf.inputs and subsurface > 0: bsdf.inputs["Subsurface Weight"].default_value = subsurface
    return mat


def make_weathered_basalt_suiban_mat():
    mat = make_mat("KyotoWeatheredBasalt", (0.29, 0.26, 0.24, 1.0), roughness=0.62, subsurface=0.02)
    nt = mat.node_tree; bsdf = nt.nodes.get("Principled BSDF")
    try:
        tc = nt.nodes.new(type="ShaderNodeTexCoord"); vor = nt.nodes.new(type="ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 3.2; ramp = nt.nodes.new(type="ShaderNodeValToRGB")
        ramp.color_ramp.elements[0].position = 0.04; ramp.color_ramp.elements[0].color = (0.18, 0.16, 0.14, 1.0)
        ramp.color_ramp.elements[1].position = 0.14; ramp.color_ramp.elements[1].color = (0.31, 0.28, 0.25, 1.0)
        nt.links.new(tc.outputs["Object"], vor.inputs["Vector"]); nt.links.new(vor.outputs["Distance"], ramp.inputs["Fac"])
        nt.links.new(ramp.outputs["Color"], bsdf.inputs["Base Color"])
    except Exception:
        pass
    return mat


def assign_mat_smooth(obj, mat, angle_deg=42.0):
    obj.data.materials.clear(); obj.data.materials.append(mat)
    for p in obj.data.polygons: p.use_smooth = True
    for m in list(obj.modifiers):
        if m.type == 'EDGE_SPLIT': obj.modifiers.remove(m)
    mod = obj.modifiers.new(name="EdgeSplit", type='EDGE_SPLIT'); mod.use_edge_angle = True; mod.split_angle = math.radians(angle_deg)


def build_studio_cyclorama_and_lights():
    bm = bmesh.new(); w_half = 520.0
    prof_yz = [(-480.0, 0.0), (150.0, 0.0)] + [(150.0 + 160.0 * math.sin((k / 16.0) * (math.pi / 2.0)), 160.0 * (1.0 - math.cos((k / 16.0) * (math.pi / 2.0)))) for k in range(1, 17)] + [(310.0, 460.0)]
    rows = [[bm.verts.new((-w_half, y_p, z_p)), bm.verts.new((w_half, y_p, z_p))] for y_p, z_p in prof_yz]
    for i in range(len(rows) - 1): bm.faces.new((rows[i][0], rows[i][1], rows[i + 1][1], rows[i + 1][0]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    cove_mesh = bpy.data.meshes.new("StudioCycloramaMesh"); bm.to_mesh(cove_mesh); bm.free()
    cove = bpy.data.objects.new("StudioCyclorama", cove_mesh); bpy.context.collection.objects.link(cove)
    assign_mat_smooth(cove, make_mat("WarmTravertineCove", (0.54, 0.49, 0.43, 1.0), roughness=0.68), 85.0)

    for nm, en, col, ang_d, rot in [
        ("KeySun",  1.85, (1.00, 0.96, 0.90),  7.0, (46.0,  16.0,  28.0)),
        ("FillSun", 0.65, (0.88, 0.94, 1.00), 28.0, (60.0, -20.0, -42.0)),
        ("RimSun",  1.10, (1.00, 0.92, 0.82), 11.0, (38.0,   0.0, 158.0)),
    ]:
        sd = bpy.data.lights.new(name=nm, type='SUN'); sd.energy = en; sd.color = col; sd.angle = math.radians(ang_d)
        so = bpy.data.objects.new(name=nm, object_data=sd); so.rotation_euler = tuple(math.radians(a) for a in rot)
        bpy.context.collection.objects.link(so)
    ld = bpy.data.lights.new(name="TopBounce", type='AREA'); ld.energy = 85000.0; ld.shape = 'RECTANGLE'; ld.size = 360.0; ld.size_y = 360.0
    lo = bpy.data.objects.new(name="TopBounce", object_data=ld); lo.location = (0.0, -40.0, 320.0); bpy.context.collection.objects.link(lo)
    return cove


def main():
    clean_scene()
    print("=== [1/6] Building Sakura Vipaka v3.3 (Option C Suiban + 1-Piece Clouds + 3-Rib Tightened Pegs) ===")
    pot_base = build_pot_base()
    garden_stones = build_garden_stones_vignette()

    core_trunk, trunk_pre_tenon, t_pts, t_rads, r_specs, b_specs = build_core_and_woodcarved_trunk()

    tok_bud     = build_sakura_token_variant("tsubomi_bud")
    tok_classic = build_sakura_token_variant("somei_yoshino"); tok_classic.name = "sakura_blossom"
    tok_full    = build_sakura_token_variant("yaezakura_full")
    tok_crown   = build_sakura_token_variant("mankai_crown")

    pad_objs, pad_shell_objs, all_mounts, min_flower_dist = build_canopy_pads_and_mounts(core_trunk, trunk_pre_tenon)

    dup_canopy = []
    for src_c in pad_objs:
        dp = src_c.copy(); dp.data = src_c.data.copy(); bpy.context.collection.objects.link(dp); dup_canopy.append(dp)
    bpy.ops.object.select_all(action='DESELECT')
    for dp in dup_canopy: dp.select_set(True)
    bpy.context.view_layer.objects.active = dup_canopy[0]; bpy.ops.object.join()
    canopy_pads = bpy.context.active_object; canopy_pads.name = "canopy_pads"
    ensure_manifold(canopy_pads, check_single_island=False)

    bpy.ops.object.select_all(action='DESELECT')
    for sp_sh in pad_shell_objs: sp_sh.select_set(True)
    bpy.context.view_layer.objects.active = pad_shell_objs[0]; bpy.ops.object.join()
    canopy_shells_joined = bpy.context.active_object
    ensure_manifold(canopy_shells_joined, check_single_island=False)

    m_core = core_trunk.data; bpy.data.objects.remove(core_trunk, do_unlink=True); bpy.data.meshes.remove(m_core, do_unlink=True)
    bonsai_trunk = build_woodcarved_bonsai_trunk(canopy_shells_joined, t_pts, t_rads, r_specs, b_specs)
    m_csj = canopy_shells_joined.data; bpy.data.objects.remove(canopy_shells_joined, do_unlink=True); bpy.data.meshes.remove(m_csj, do_unlink=True)

    # Cut `moss_lid` directly from the FINAL printed `garden_stones` & fluted `bonsai_trunk` (`0.20 mm` smooth-wall fit!)
    moss_lid = build_moss_lid(garden_stones, bonsai_trunk)

    # Kinematic `-Z` drop-in verification for clouds onto trunk AND trunk/stones into moss_lid!
    for dz_step in (0.0, 2.0, 4.0, 6.5, 9.0):
        for c_part in pad_objs:
            cp_test = c_part.copy(); cp_test.data = c_part.data.copy(); cp_test.location.z += dz_step
            bpy.context.collection.objects.link(cp_test)
            ov_part = check_exact_overlap(bonsai_trunk, cp_test)
            m_kt = cp_test.data; bpy.data.objects.remove(cp_test, do_unlink=True); bpy.data.meshes.remove(m_kt, do_unlink=True)
            assert ov_part <= 1e-4, f"Kinematic drop-in collision on {c_part.name} at dz=+{dz_step} mm: {ov_part:.6f} mm³"
    for dz_step in (0.0, 1.5, 3.5, 6.5, 10.0):
        for nm_drop, drop_obj in (("bonsai_trunk", bonsai_trunk), ("garden_stones", garden_stones)):
            dt = drop_obj.copy(); dt.data = drop_obj.data.copy(); dt.location.z += dz_step
            bpy.context.collection.objects.link(dt)
            ov_m = check_exact_overlap(moss_lid, dt)
            m_dt = dt.data; bpy.data.objects.remove(dt, do_unlink=True); bpy.data.meshes.remove(m_dt, do_unlink=True)
            assert ov_m <= 1e-4, f"Moss pocket drop-in collision on {nm_drop} at dz=+{dz_step} mm: {ov_m:.6f} mm³"
    print("  [Kinematic Drop-In Audit] Verified 0.000000 mm³ collision for all 6 clouds, trunk & stones across dz = 0.0..10.0 mm!")

    # Assign 100-piece Natural Growth Lifecycle Mix safely across clustered mounts!
    petal_centers = [all_mounts[i][1] + all_mounts[i][2] * Z_BLOSSOM_FRONT_OFFSET for i in range(100)]
    nn_petal = [min((petal_centers[i] - petal_centers[j]).length for j in range(100) if j != i) for i in range(100)]
    crest_score = [all_mounts[i][2].z * 18.0 + (all_mounts[i][1].z - PAD_SPECS[all_mounts[i][0]][4]) for i in range(100)]

    forced_buds = set()
    for i in range(100):
        for j in range(i + 1, 100):
            if (petal_centers[i] - petal_centers[j]).length < 10.80:
                if i not in forced_buds and j not in forced_buds:
                    forced_buds.add(i if crest_score[i] <= crest_score[j] else j)
    bud_order = sorted([i for i in range(100) if i not in forced_buds],
                       key=lambda i: (nn_petal[i] if nn_petal[i] < 11.5 else (12.5 + crest_score[i] * 0.25)))
    bud_set = set(forced_buds)
    for idx_b in bud_order:
        if len(bud_set) >= 25: break
        bud_set.add(idx_b)

    rem_for_blooms = [i for i in range(100) if i not in bud_set]
    bloom_order = sorted(rem_for_blooms, key=lambda i: ((100.0 if nn_petal[i] >= 12.2 else (40.0 if nn_petal[i] >= 11.6 else 0.0)) + crest_score[i]), reverse=True)
    assigned_r = {m_i: 4.05 for m_i in bud_set}
    token_mesh_by_mount = [None] * 100
    for m_i in bud_set: token_mesh_by_mount[m_i] = tok_bud.data
    n_crown_left, n_full_left = 5, 25
    for m_i in bloom_order:
        if n_crown_left > 0 and all((petal_centers[m_i] - petal_centers[nb]).length >= 6.00 + r_nb + 0.12 for nb, r_nb in assigned_r.items()):
            token_mesh_by_mount[m_i] = tok_crown.data; assigned_r[m_i] = 6.00; n_crown_left -= 1
        elif n_full_left > 0 and all((petal_centers[m_i] - petal_centers[nb]).length >= 5.65 + r_nb + 0.10 for nb, r_nb in assigned_r.items()):
            token_mesh_by_mount[m_i] = tok_full.data; assigned_r[m_i] = 5.65; n_full_left -= 1
        else:
            token_mesh_by_mount[m_i] = tok_classic.data; assigned_r[m_i] = 5.30

    seated_blossom_objs = []
    for m_idx, (p_idx, pos, norm) in enumerate(all_mounts):
        bo = bpy.data.objects.new(f"SeatedBlossom_{m_idx:03d}", token_mesh_by_mount[m_idx].copy())
        bpy.context.collection.objects.link(bo)
        bo.matrix_world = orient_matrix_sky_aligned(pos + norm * Z_BLOSSOM_FRONT_OFFSET, norm, spin=m_idx * 1.15) @ Matrix.Rotation(math.pi, 4, 'X')
        seated_blossom_objs.append(bo)
    bpy.context.view_layer.update()

    print("=== [2/6] Running Full 3D Exact Boolean Collision & Manifold Audit ===")
    max_flower_pair_ov = 0.0
    for i in range(100):
        pi = all_mounts[i][1]
        for j in range(i + 1, 100):
            if (pi - all_mounts[j][1]).length < 14.5:
                ov = check_exact_overlap(seated_blossom_objs[i], seated_blossom_objs[j])
                if ov > max_flower_pair_ov: max_flower_pair_ov = ov
                assert ov <= 1e-4, f"Flower collision between #{i} and #{j}: {ov:.4f} mm³"
    print(f"  [PASS] 100 Clustered Lifecycle Blossoms Pairwise Check: Max overlap = {max_flower_pair_ov:.6f} mm³")

    dup_b = []
    for m_idx, bo in enumerate(seated_blossom_objs):
        m_db = bo.data.copy(); m_db.transform(bo.matrix_world)
        db = bpy.data.objects.new(f"JoinedBlossom_{m_idx:03d}", m_db); bpy.context.collection.objects.link(db); dup_b.append(db)
    bpy.context.view_layer.update(); bpy.ops.object.select_all(action='DESELECT')
    for db in dup_b: db.select_set(True)
    bpy.context.view_layer.objects.active = dup_b[0]; bpy.ops.object.join()
    all_100_joined = bpy.context.active_object; all_100_joined.name = "all_100_blossoms"

    for i in range(len(PAD_SPECS)):
        for j in range(i + 1, len(PAD_SPECS)):
            assert check_exact_overlap(pad_objs[i], pad_objs[j]) <= 1e-4

    assembly_pairs = [
        ("pot_base",       pot_base,      "moss_lid",         moss_lid),
        ("pot_base",       pot_base,      "bonsai_trunk",     bonsai_trunk),
        ("moss_lid",       moss_lid,      "bonsai_trunk",     bonsai_trunk),
        ("bonsai_trunk",   bonsai_trunk,  "canopy_pads",      canopy_pads),
        ("canopy_pads",    canopy_pads,   "all_100_blossoms", all_100_joined),
        ("bonsai_trunk",   bonsai_trunk,  "all_100_blossoms", all_100_joined),
        ("moss_lid",       moss_lid,      "garden_stones",    garden_stones),
        ("pot_base",       pot_base,      "garden_stones",    garden_stones),
        ("bonsai_trunk",   bonsai_trunk,  "garden_stones",    garden_stones),
    ]
    collision_log = {}
    failed_pairs = []
    for na, oa, nb, ob in assembly_pairs:
        if ob is all_100_joined and oa is canopy_pads:
            ov = sum(check_exact_overlap(pad_objs[all_mounts[b_i][0]], bo) for b_i, bo in enumerate(seated_blossom_objs))
        elif ob is all_100_joined:
            ov = sum(check_exact_overlap(oa, bo) for bo in seated_blossom_objs)
        elif ob is canopy_pads:
            ov = sum(check_exact_overlap(oa, cp) for cp in pad_objs)
        else:
            ov = check_exact_overlap(oa, ob)
        key = f"{na} <-> {nb}"; collision_log[key] = round(ov, 6)
        print(f"  [Exact Bool] {key:38s}: {ov:.6f} mm³")
        if ov > 1e-3: failed_pairs.append((key, ov))
    assert not failed_pairs, f"COLLISIONS DETECTED: {failed_pairs}"

    print("  --- Verifying Mechanical Hex Anti-Rotation Lock on All 6 One-Piece Clouds & Trunk ---")
    for p_idx, (p_name, _, _, _, _, sock_xy, _) in enumerate(PAD_SPECS):
        xf_twist = Matrix.Translation(Vector((sock_xy.x, sock_xy.y, 0.0))) @ Matrix.Rotation(math.radians(30.0), 4, 'Z') @ Matrix.Translation(Vector((-sock_xy.x, -sock_xy.y, 0.0)))
        m_rp = pad_objs[p_idx].data.copy(); m_rp.transform(xf_twist)
        rot_h = bpy.data.objects.new(f"Twist_{p_idx}", m_rp); bpy.context.collection.objects.link(rot_h)
        ov_tw = check_exact_overlap(bonsai_trunk, rot_h)
        bpy.data.objects.remove(rot_h, do_unlink=True); bpy.data.meshes.remove(m_rp, do_unlink=True)
        print(f"  [Anti-Rotation 30° Lock] {p_name:16s}: {ov_tw:.2f} mm³ solid hex interference")
        assert ov_tw > 6.0, f"ANTI-ROTATION LOCK FAILED on {p_name}: only {ov_tw:.3f} mm³!"

    m_rt = bonsai_trunk.data.copy()
    m_rt.transform(Matrix.Translation(Vector((TRUNK_BASE_XY.x, TRUNK_BASE_XY.y, 0.0))) @ Matrix.Rotation(math.radians(30.0), 4, 'Z') @ Matrix.Translation(Vector((-TRUNK_BASE_XY.x, -TRUNK_BASE_XY.y, 0.0))))
    rot_trunk = bpy.data.objects.new("TwistTrunk", m_rt); bpy.context.collection.objects.link(rot_trunk)
    ov_base_twist = check_exact_overlap(moss_lid, rot_trunk)
    bpy.data.objects.remove(rot_trunk, do_unlink=True); bpy.data.meshes.remove(m_rt, do_unlink=True)
    print(f"  [Anti-Rotation 30° Lock] TrunkBase <-> Moss     : {ov_base_twist:.2f} mm³ solid hex interference")
    assert ov_base_twist > 10.0

    print("=== [3/6] Exporting Slicer-Ready STLs & Compact 6-Cloud Plate 5 ===")
    metrics = {"parts": {}, "collisions": collision_log, "min_flower_dist_mm": round(min_flower_dist, 2)}

    for pname, pobj in [
        ("pot_base",       pot_base),
        ("moss_lid",       moss_lid),
        ("garden_stones",  garden_stones),
        ("bonsai_trunk",   bonsai_trunk),
        ("canopy_pads",    canopy_pads),
        ("sakura_blossom", tok_classic),
    ]:
        tris, vol = ensure_manifold(pobj, check_single_island=False)
        export_single_stl(pobj, os.path.join(PROJECT_DIR, f"{pname}.stl"))
        metrics["parts"][pname] = {"bbox_mm": bbox_dims(pobj), "triangles": tris, "volume_mm3": round(vol, 1), "non_manifold_edges": 0}
        print(f"  Exported {pname}.stl: {bbox_dims(pobj)} mm | {tris} tris | {vol:.1f} mm³")

    # Export lightweight (<40 MiB) full-assembly `model.stl` for GitHub non-LFS & diagnostic_views.png
    disp_copies = []
    for pobj in (pot_base, moss_lid, garden_stones, bonsai_trunk, canopy_pads, all_100_joined):
        dc = pobj.copy(); dc.data = pobj.data.copy(); bpy.context.collection.objects.link(dc)
        if len(dc.data.polygons) > 8000:
            dec = dc.modifiers.new("DispDecim", 'DECIMATE'); dec.ratio = 0.34
            apply_all_modifiers(dc)
        disp_copies.append(dc)
    bpy.ops.object.select_all(action='DESELECT')
    for dc in disp_copies:
        dc.select_set(True)
    bpy.context.view_layer.objects.active = disp_copies[0]
    bpy.ops.wm.stl_export(filepath=os.path.join(PROJECT_DIR, "model.stl"), export_selected_objects=True)
    for dc in disp_copies:
        md = dc.data; bpy.data.objects.remove(dc, do_unlink=True); bpy.data.meshes.remove(md, do_unlink=True)

    for pl_name, src_obj, shift_xyz in [
        ("plate1_pot_base.stl",       pot_base,      (  0.0,  0.0,           0.0)),
        ("plate2_moss_lid.stl",       moss_lid,      (  0.0,  0.0,   -Z_MOSS_BOT)),
        ("plate3_garden_stones.stl",  garden_stones, (-26.0,  8.0, -Z_STONES_BOT)),
        ("plate4_bonsai_trunk.stl",   bonsai_trunk,  ( 12.0, -3.5,  -Z_TRUNK_BOT)),
    ]:
        po = src_obj.copy(); po.data = src_obj.data.copy(); po.location = shift_xyz
        bpy.context.collection.objects.link(po)
        bpy.ops.object.select_all(action='DESELECT'); po.select_set(True); bpy.context.view_layer.objects.active = po
        bpy.ops.object.transform_apply(location=True)
        z_min = min(v.co.z for v in po.data.vertices)
        assert abs(z_min) < 1e-4, f"{pl_name} not flat on Z=0 (z_min={z_min:.5f})!"
        export_single_stl(po, os.path.join(PLATES_DIR, pl_name))
        mp = po.data; bpy.data.objects.remove(po, do_unlink=True); bpy.data.meshes.remove(mp, do_unlink=True)

    # Compact `3 x 2` Single-Bed Plate 5 (`6` One-Piece Billowing Clouds, each grounded at `Z = 0.00` on its collar hub!)
    raw_grid = [[None] * 3 for _ in range(2)]
    for idx_p in range(len(PAD_SPECS)):
        _, center, _, rot_deg, z_bot, _, _ = PAD_SPECS[idx_p]
        mp_c = pad_objs[idx_p].data.copy()
        mp_c.transform(Matrix.Rotation(math.radians(-rot_deg), 4, 'Z') @ Matrix.Translation(Vector((-center.x, -center.y, -z_bot))))
        raw_grid[idx_p // 3][idx_p % 3] = (f"Plate5_Pad_{idx_p}", mp_c)

    gap_xy = 4.0
    col_widths, row_heights = [0.0, 0.0, 0.0], [0.0, 0.0]
    cell_bounds = [[None] * 3 for _ in range(2)]
    for r_i in range(2):
        for c_i in range(3):
            nm_c, m_cell = raw_grid[r_i][c_i]
            xs = [v.co.x for v in m_cell.vertices]; ys = [v.co.y for v in m_cell.vertices]; zs = [v.co.z for v in m_cell.vertices]
            assert abs(min(zs)) < 1e-4, f"{nm_c} central hub not flat on Z=0 (z_min={min(zs):.5f})!"
            mn_x, mx_x, mn_y, mx_y = min(xs), max(xs), min(ys), max(ys)
            cell_bounds[r_i][c_i] = (mn_x, mx_x, mn_y, mx_y)
            col_widths[c_i] = max(col_widths[c_i], mx_x - mn_x)
            row_heights[r_i] = max(row_heights[r_i], mx_y - mn_y)

    tot_w = sum(col_widths) + 2.0 * gap_xy
    tot_h = sum(row_heights) + 1.0 * gap_xy
    col_centers_x, cur_x = [], -0.5 * tot_w
    for c_i in range(3):
        col_centers_x.append(cur_x + 0.5 * col_widths[c_i]); cur_x += col_widths[c_i] + gap_xy
    row_centers_y, cur_y = [], 0.5 * tot_h
    for r_i in range(2):
        row_centers_y.append(cur_y - 0.5 * row_heights[r_i]); cur_y -= row_heights[r_i] + gap_xy

    plate5_objs = []
    for r_i in range(2):
        for c_i in range(3):
            nm_c, m_cell = raw_grid[r_i][c_i]
            mn_x, mx_x, mn_y, mx_y = cell_bounds[r_i][c_i]
            m_cell.transform(Matrix.Translation(Vector((col_centers_x[c_i] - 0.5 * (mn_x + mx_x), row_centers_y[r_i] - 0.5 * (mn_y + mx_y), 0.0))))
            oc = bpy.data.objects.new(nm_c, m_cell); bpy.context.collection.objects.link(oc); plate5_objs.append(oc)

    p5_w = max(max(v.co.x for v in po.data.vertices) for po in plate5_objs) - min(min(v.co.x for v in po.data.vertices) for po in plate5_objs)
    p5_d = max(max(v.co.y for v in po.data.vertices) for po in plate5_objs) - min(min(v.co.y for v in po.data.vertices) for po in plate5_objs)
    print(f"  [Plate 5 Single-Bed Pack] 6 one-piece clouds packed in {p5_w:.1f} x {p5_d:.1f} mm (<= 256x256 mm A1 bed!)")
    assert p5_w <= 250.0 and p5_d <= 250.0
    for i in range(len(plate5_objs)):
        for j in range(i + 1, len(plate5_objs)):
            assert check_exact_overlap(plate5_objs[i], plate5_objs[j]) <= 1e-4

    bpy.ops.object.select_all(action='DESELECT')
    for po in plate5_objs: po.select_set(True)
    bpy.context.view_layer.objects.active = plate5_objs[0]
    bpy.ops.wm.stl_export(filepath=os.path.join(PLATES_DIR, "plate5_canopy_pads.stl"), export_selected_objects=True)
    for po in plate5_objs:
        m = po.data; bpy.data.objects.remove(po, do_unlink=True); bpy.data.meshes.remove(m, do_unlink=True)

    # Export `plate6_100_blossoms.stl`
    plate_b = []; spacing = 14.2; start_xy = -4.5 * spacing
    mix_order = ([tok_bud.data] * 25) + ([tok_classic.data] * 45) + ([tok_full.data] * 25) + ([tok_crown.data] * 5)
    for idx_100, m_tok in enumerate(mix_order):
        r, c = divmod(idx_100, 10)
        bc = bpy.data.objects.new(f"PlateB_{r}_{c}", m_tok); bc.location = (start_xy + c * spacing, start_xy + r * spacing, 0.0)
        bpy.context.collection.objects.link(bc); plate_b.append(bc)
    bpy.ops.object.select_all(action='DESELECT')
    for bc in plate_b: bc.select_set(True)
    bpy.context.view_layer.objects.active = plate_b[0]
    bpy.ops.wm.stl_export(filepath=os.path.join(PLATES_DIR, "plate6_100_blossoms.stl"), export_selected_objects=True)
    for bc in plate_b: bpy.data.objects.remove(bc, do_unlink=True)

    with open(os.path.join(PROJECT_DIR, "audit_metrics.json"), "w") as f:
        json.dump(metrics, f, indent=2)

    # -----------------------------------------------------------------------
    # CYCLES STUDIO RENDERS (Hero, Multi-Habit, Day 0, Bento Vault, Exploded!)
    # -----------------------------------------------------------------------
    print("=== [4/6] Rendering Denoised Cycles Studio Previews (v3.3 Option C Suiban & 1-Piece Clouds) ===")
    for h_obj in (tok_bud, tok_classic, tok_full, tok_crown, all_100_joined, canopy_pads):
        h_obj.hide_render = True

    mat_suiban   = make_weathered_basalt_suiban_mat()
    mat_moss     = make_mat("KyotoMoss",     (0.14, 0.31, 0.11, 1.0), roughness=0.74, subsurface=0.06)
    mat_slate    = make_mat("KuramaSlate",   (0.25, 0.28, 0.31, 1.0), roughness=0.52)
    mat_fox_crm  = make_mat("FoxCreamPaint", (0.95, 0.91, 0.84, 1.0), roughness=0.40, subsurface=0.10)
    mat_fox_amb  = make_mat("FoxAmberPaint", (0.84, 0.43, 0.20, 1.0), roughness=0.42, subsurface=0.08)
    mat_fox_drk  = make_mat("FoxDarkPaint",  (0.15, 0.13, 0.13, 1.0), roughness=0.35)
    mat_bark     = make_mat("Yamazakura",    (0.18, 0.10, 0.07, 1.0), roughness=0.58)
    mat_foliage  = make_mat("KarikomiLeaf",  (0.17, 0.42, 0.19, 1.0), roughness=0.54, subsurface=0.14)
    mat_sakura   = make_mat("SakuraBlush",   (0.98, 0.60, 0.71, 1.0), roughness=0.35, subsurface=0.25)
    mat_h2_ivor  = make_mat("ShiroSakura",   (0.98, 0.95, 0.90, 1.0), roughness=0.34, subsurface=0.22)
    mat_h3_gold  = make_mat("UkonPeach",     (0.99, 0.78, 0.48, 1.0), roughness=0.35, subsurface=0.22)
    mat_h4_wist  = make_mat("FujiWisteria",  (0.76, 0.64, 0.95, 1.0), roughness=0.36, subsurface=0.22)

    assign_mat_smooth(pot_base, mat_suiban, 18.0)
    assign_mat_smooth(moss_lid, mat_moss, 52.0)
    assign_mat_smooth(bonsai_trunk, mat_bark, 48.0)

    garden_stones.data.materials.clear()
    for _m in (mat_slate, mat_fox_crm, mat_fox_amb, mat_fox_drk): garden_stones.data.materials.append(_m)
    fox_nose = _FOX_PAINT_META.get("nose", Vector((34.5, -18.5, Z_STONES_BOT + 9.0)))
    fox_tail_c = _FOX_PAINT_META.get("tail_cream", [])
    z_fox_s = _FOX_PAINT_META.get("z_seat", Z_STONES_BOT + 3.2)
    for p in garden_stones.data.polygons:
        p.use_smooth = True; c = p.center
        dx_f, dy_f, dz_f = c.x - 34.5, c.y + 13.0, c.z - z_fox_s
        if math.hypot(dx_f / 11.8, dy_f / 11.2) < 1.0 and dz_f > 0.08:
            if (c - fox_nose).length < 1.05:
                p.material_index = 3
            elif dz_f > 11.4:
                p.material_index = 3
            elif any((c - tp).length < 3.7 for tp in fox_tail_c) and dz_f < 5.0:
                p.material_index = 1
            elif dy_f < -2.6 and dz_f < 5.6 and abs(dx_f + 1.4) < 3.2 and (c - fox_nose).length > 1.4:
                p.material_index = 1
            else:
                p.material_index = 2
        else:
            p.material_index = 0
    es_st = garden_stones.modifiers.new(name="EdgeSplit", type='EDGE_SPLIT'); es_st.use_edge_angle = True; es_st.split_angle = math.radians(38.0)

    for po in pad_objs: assign_mat_smooth(po, mat_foliage, 44.0)
    for bo in seated_blossom_objs: assign_mat_smooth(bo, mat_sakura, 42.0)

    staging_blossoms = []
    dz_st = Z_STONES_BOT - 30.20
    for idx_sb, (s_loc, s_rot) in enumerate([
        ((13.5, -15.0, 34.4 + dz_st), ( 0.18, -0.14, 0.4)),
        ((19.5, -16.4, 34.5 + dz_st), (-0.15,  0.22, 1.7)),
        ((16.0, -18.0, 34.6 + dz_st), ( 0.25,  0.10, 2.9)),
        ((12.0, -17.2, 34.8 + dz_st), (-0.10, -0.22, 4.1)),
        ((17.4, -13.6, 34.7 + dz_st), ( 0.12,  0.18, 5.2)),
    ]):
        sb_mesh = (tok_bud.data if idx_sb == 3 else tok_classic.data).copy()
        sb = bpy.data.objects.new(f"StagingBlossom_{idx_sb}", sb_mesh)
        sb.location = s_loc; sb.rotation_euler = (math.pi + s_rot[0], s_rot[1], s_rot[2])
        bpy.context.collection.objects.link(sb); assign_mat_smooth(sb, mat_sakura, 42.0); staging_blossoms.append(sb)

    build_studio_cyclorama_and_lights()

    scene = bpy.context.scene
    scene.render.engine = 'CYCLES'; scene.cycles.samples = 96; scene.cycles.use_denoising = True
    try: scene.cycles.denoiser = 'OPENIMAGEDENOISE'
    except Exception: pass
    scene.view_settings.view_transform = 'AgX' if 'AgX' in [i.identifier for i in scene.view_settings.bl_rna.properties['view_transform'].enum_items] else 'Standard'

    world = bpy.data.worlds.new("VipakaWarmStudio"); scene.world = world
    bg = world.node_tree.nodes.get("Background")
    if bg: bg.inputs[0].default_value = (0.92, 0.89, 0.84, 1.0); bg.inputs[1].default_value = 0.35

    target = bpy.data.objects.new("CamTarget", None); bpy.context.collection.objects.link(target)
    cam_data = bpy.data.cameras.new("StudioCam"); cam_data.lens = 62.0
    cam_obj = bpy.data.objects.new("StudioCam", object_data=cam_data); bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    tr = cam_obj.constraints.new(type='TRACK_TO'); tr.target = target; tr.track_axis = 'TRACK_NEGATIVE_Z'; tr.up_axis = 'UP_Y'

    # 1. Classic Sakura Blush Hero Full Bloom
    scene.render.resolution_x = 1400; scene.render.resolution_y = 1150
    target.location = (-3.0, 0.0, 84.0); cam_obj.location = (36.0, -415.0, 114.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_hero_bloom.png")
    bpy.ops.render.render(write_still=True)

    # 2. Multi-Habit 4-Color Add-On Bloom Showcase
    rng_mh = random.Random(88)
    for bo in seated_blossom_objs:
        rp = rng_mh.random()
        hm = mat_sakura if rp < 0.56 else (mat_h2_ivor if rp < 0.76 else (mat_h3_gold if rp < 0.90 else mat_h4_wist))
        assign_mat_smooth(bo, hm, 42.0)
    for k_sb, sb in enumerate(staging_blossoms):
        assign_mat_smooth(sb, [mat_sakura, mat_h2_ivor, mat_h3_gold, mat_sakura, mat_h4_wist][k_sb], 42.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_multihabit_bloom.png")
    bpy.ops.render.render(write_still=True)

    # 3. Crater-Free Day 0 Bare Bonsai
    for sb in staging_blossoms: assign_mat_smooth(sb, mat_sakura, 42.0)
    for bo in seated_blossom_objs:
        assign_mat_smooth(bo, mat_sakura, 42.0)
        bo.hide_render = True
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_day0_bare.png")
    bpy.ops.render.render(write_still=True)

    for bo in seated_blossom_objs: bo.hide_render = False

    # 4. Sanctuary Close-Up (Painted Kitsune + Tsukubai Staging Dish)
    scene.render.resolution_x = 1200; scene.render.resolution_y = 1000; cam_data.lens = 75.0
    target.location = (25.5, -6.5, 35.5); cam_obj.location = (48.0, -176.0, 81.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_sanctuary_closeup.png")
    bpy.ops.render.render(write_still=True)

    # 5. Open 4-Quadrant Multi-Habit Bento Suiban Vault Showcase
    bonsai_trunk.hide_render = True
    for po in pad_objs + seated_blossom_objs + staging_blossoms: po.hide_render = True
    moss_lid.location = Vector((134.0, 56.0, -Z_MOSS_BOT))
    garden_stones.location = Vector((134.0, 56.0, -Z_MOSS_BOT))

    bento_demos = []
    rng_v = random.Random(55)
    for sx_q, sy_q, q_mat in [(+1, +1, mat_sakura), (-1, +1, mat_h2_ivor), (-1, -1, mat_h3_gold), (+1, -1, mat_h4_wist)]:
        for k_t in range(38):
            row_z = k_t // 13
            px = sx_q * (8.5 + 46.0 * ((k_t * 0.37) % 1.0))
            py = sy_q * (7.5 + 27.0 * (((k_t * 0.61) + 0.17) % 1.0))
            vt = bpy.data.objects.new(f"BentoDemo_{sx_q}_{sy_q}_{k_t}", tok_classic.data.copy())
            bpy.context.collection.objects.link(vt)
            vt.location = (px, py, 3.8 + row_z * 3.0)
            vt.rotation_euler = (math.pi + rng_v.uniform(-0.2, 0.2), rng_v.uniform(-0.2, 0.2), rng_v.uniform(0, 6.28))
            assign_mat_smooth(vt, q_mat, 42.0); bento_demos.append(vt)

    scene.render.resolution_x = 1350; scene.render.resolution_y = 1080; cam_data.lens = 52.0
    target.location = (24.0, 10.0, 10.0); cam_obj.location = (-8.0, -235.0, 182.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_bento_vault.png")
    bpy.ops.render.render(write_still=True)
    for bd in bento_demos:
        mbd = bd.data; bpy.data.objects.remove(bd, do_unlink=True); bpy.data.meshes.remove(mbd, do_unlink=True)

    # 6. Clean 1-Piece Cloud Exploded Modular Assembly
    bonsai_trunk.hide_render = False
    for po in pad_objs + seated_blossom_objs: po.hide_render = False

    moss_lid.location = Vector((0.0, 0.0, 32.0))
    garden_stones.location = Vector((0.0, 0.0, 48.0))
    bonsai_trunk.location.z += 64.0
    for idx_p in range(len(PAD_SPECS)):
        pad_objs[idx_p].location.z += 94.0 + idx_p * 3.0
    for m_idx, (p_idx, pos, norm) in enumerate(all_mounts):
        seated_blossom_objs[m_idx].location += Vector((0.0, 0.0, 94.0 + p_idx * 3.0)) + norm * 14.0

    scene.render.resolution_x = 1400; scene.render.resolution_y = 1200; cam_data.lens = 56.0
    target.location = (-4.0, 2.0, 144.0); cam_obj.location = (64.0, -620.0, 252.0)
    scene.render.filepath = os.path.join(PREVIEWS_DIR, "studio_exploded_assembly.png")
    bpy.ops.render.render(write_still=True)
    print("=== [Blender v3.3 Stage Complete] ===")


main()
'''

FREECAD_WORKER_CODE = r'''
import os, sys
FREECAD_LIB = "/usr/lib/freecad-python3/lib"
if FREECAD_LIB not in sys.path: sys.path.append(FREECAD_LIB)
import FreeCAD as App, Mesh

project_dir = sys.argv[-1]
for pname in ["pot_base", "moss_lid", "garden_stones", "bonsai_trunk", "canopy_pads", "sakura_blossom"]:
    doc = App.newDocument(pname)
    m = Mesh.Mesh(os.path.join(project_dir, f"{pname}.stl"))
    assert m.isSolid(), f"FreeCAD Mesh.isSolid() failed on {pname}!"
    assert not m.hasNonManifolds(), f"FreeCAD Mesh.hasNonManifolds() failed on {pname}!"
    feat = doc.addObject("Mesh::Feature", pname); feat.Mesh = m; doc.recompute()
    doc.saveAs(os.path.join(project_dir, f"{pname}.FCStd"))
    App.closeDocument(doc.Name)
    print(f"  [FreeCAD Verified Solid] {pname}.FCStd ({m.CountFacets} facets, Volume={m.Volume:.1f} mm³)")

plates_dir = os.path.join(project_dir, "plates")
for pl_fn in [
    "plate1_pot_base.stl",
    "plate2_moss_lid.stl",
    "plate3_garden_stones.stl",
    "plate4_bonsai_trunk.stl",
    "plate5_canopy_pads.stl",
    "plate6_100_blossoms.stl",
]:
    mp = Mesh.Mesh(os.path.join(plates_dir, pl_fn))
    assert mp.isSolid(), f"FreeCAD Mesh.isSolid() failed on {pl_fn}!"
    assert not mp.hasNonManifolds(), f"FreeCAD Mesh.hasNonManifolds() failed on {pl_fn}!"
    print(f"  [FreeCAD Verified Plate] {pl_fn} ({mp.CountFacets} facets, Z_min={mp.BoundBox.ZMin:.4f} mm)")

master = App.newDocument("SakuraVipakaMaster")
full_feat = master.addObject("Mesh::Feature", "SakuraVipaka_Assembly")
full_feat.Mesh = Mesh.Mesh(os.path.join(project_dir, "model.stl"))
master.recompute()
master.saveAs(os.path.join(project_dir, "model.FCStd"))
App.closeDocument(master.Name)
for fn in os.listdir(project_dir):
    if fn.endswith(".FCBak"): os.remove(os.path.join(project_dir, fn))
print("[FreeCAD] Exported all .FCStd documents cleanly.")
'''


def run_pipeline():
    print(">>> Stage 1: Running Headless Blender 5.0 Sakura Vipaka v3.3 Geometry, Audit & Cycles Studio Renders...")
    subprocess.run(["blender", "--background", "--python-exit-code", "1", "--python-expr", BLENDER_WORKER_CODE, "--", PROJECT_DIR], check=True)
    print(">>> Stage 1.5: Applying Recessed Z=0 Maker's Mark (`tools/maker_mark.py`) to `pot_base`...")
    pot_stl = os.path.join(PROJECT_DIR, "pot_base.stl")
    subprocess.run([
        "python3", os.path.join(TOOLS_DIR, "maker_mark.py"),
        "apply", pot_stl, pot_stl,
        "--mode", "subtractive", "--face", "bottom", "--width", "26.0", "--depth", "0.45",
    ], check=True)
    shutil.copy2(pot_stl, os.path.join(PLATES_DIR, "plate1_pot_base.stl"))
    print(">>> Stage 2: Building & Verifying Native FreeCAD (.FCStd) Files...")
    subprocess.run(["python3", "-c", FREECAD_WORKER_CODE, PROJECT_DIR], check=True)
    print(">>> Stage 3: Rendering 4-View Orthographic Diagnostic Sheet...")
    subprocess.run(["python3", os.path.join(TOOLS_DIR, "render_views.py"), os.path.join(PROJECT_DIR, "model.stl"), os.path.join(PREVIEWS_DIR, "diagnostic_views.png")], check=True)
    # If Quick-Fit STLs are present, pack the single all-in-one 7-plate Bambu Studio .3mf and clean intermediate files!
    if os.path.isfile(os.path.join(PLATES_DIR, "test_cloud.stl")):
        print(">>> Stage 4: Packing Single All-In-One 7-Plate `sakura_vipaka_a1_plates.3mf` & Cleaning Intermediate STLs...")
        subprocess.run(["python3", os.path.join(PROJECT_DIR, "export_vipaka_3mf.py")], check=True)
        for fn in ("pot_base", "moss_lid", "garden_stones", "bonsai_trunk", "canopy_pads", "sakura_blossom"):
            for ext in (".stl", ".FCStd"):
                fp = os.path.join(PROJECT_DIR, fn + ext)
                if os.path.isfile(fp): os.remove(fp)
        tc_fc = os.path.join(PROJECT_DIR, "test_fit_coupon.FCStd")
        if os.path.isfile(tc_fc): os.remove(tc_fc)
        if os.path.isdir(PLATES_DIR): shutil.rmtree(PLATES_DIR)
    print(">>> ALL SAKURA VIPAKA v3.3 DELIVERABLES BUILT & VERIFIED SUCCESSFULLY!")


if __name__ == "__main__":
    run_pipeline()
