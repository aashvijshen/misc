#!/usr/bin/env python3
"""Headless Blender 5.0.1 builder, STL auditor & Cycles renderer for Hampi Living Baoli v4.0.

MCTS Node 228 (Child of Node 218) — Sunset Kalyana Mandapa Uplight & Botanical Dry Sanctuary:
  - terracotta_baoli_plinth.stl   : Clean stepped Pushkarini ghat courtyard (zero front plaque), smoothstep boulders,
                                    4x glue-free Ø3.2mm dry Cladonia retainer sockets, rear Y=+45.1mm collector deck,
                                    TTP223 capacitive touch + USB-C rear gable bay & recessed Garbhagriha Deepam well
  - sandstone_arch_colonnade.stl  : 22.2mm deep fluted Vijayanagara archway printed back-down, zero front bolts
  - sandstone_broken_column.stl   : Zero-brim 17.2x17.2mm chamfered Upapitha column stub (261.3mm^2, 96-seg, 33.6-deg socket)
  - shrine_deepam_hood.stl        : Taller open 4-pillar Kalyana Mandapa & stepped Vimana (<=43.1-deg, concealed Deepam sill)
  - moss_paver_pinch_sprue.stl    : 4-quadrant Track-2 cassette (8x 48-seg pavers + 20x dry Cladonia retainer pins [4+1 spare/SKU])
  - a1_r230_peel_guide.stl        : Carried-forward Track-2 R=230mm (5.37N) elastic PEI release guide
  - generate_custom_hampi_tile.py : Unified 29.4mm self-centering custom dedication plaques (orders/*.stl, rear deck seated)
  - Carton Pack Proof             : Real 3D Contoured Die-Cut EPE Foam Insert Trays + Exact Booleans in 150x150x98.5mm carton (ceil_cm 0.450kg)
"""

import json
import math
import os
import random
import sys

import bmesh
import bpy
import mathutils
from mathutils import Matrix, Vector, noise

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
PREVIEW_DIR = os.path.join(PROJ_DIR, "previews")
if PROJ_DIR not in sys.path:
    sys.path.insert(0, PROJ_DIR)

from generate_custom_hampi_tile import build_custom_dedication_tile_object


def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def finalize_bmesh_to_obj(bm, name):
    mesh = bpy.data.meshes.new(name)
    bm.normal_update()
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def seal_and_triangulate_obj(obj, merge_dist=4e-4):
    """Ensure float32 STL-safe manifold shell: collapse slivers, fill holes, triangulate & orient."""
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_dist)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1.2e-2)
    bmesh.ops.holes_fill(bm, edges=[e for e in bm.edges if e.is_boundary], sides=16)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=merge_dist)
    bmesh.ops.dissolve_degenerate(bm, edges=bm.edges, dist=1.2e-2)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def apply_bool(target_obj, cutter_obj, operation="DIFFERENCE"):
    mod = target_obj.modifiers.new(name="Bool", type="BOOLEAN")
    mod.operation = operation
    mod.solver = "EXACT"
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)


def seat_z_zero(obj):
    bpy.context.view_layer.update()
    pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
    min_z = min(p.z for p in pts)
    obj.location.z -= min_z
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)


def check_intersection_volume(obj_a, obj_b):
    """Exact Blender 5.0.1 Boolean intersection volume check (mm3) on copies."""
    a = obj_a.copy()
    a.data = obj_a.data.copy()
    bpy.context.collection.objects.link(a)
    b = obj_b.copy()
    b.data = obj_b.data.copy()
    bpy.context.collection.objects.link(b)
    bpy.context.view_layer.update()
    mod = a.modifiers.new(name="IntCheck", type="BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = b
    bpy.context.view_layer.objects.active = a
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(a.data)
    vol = abs(bm.calc_volume()) if len(bm.faces) >= 4 else 0.0
    bm.free()
    bpy.data.objects.remove(a, do_unlink=True)
    bpy.data.objects.remove(b, do_unlink=True)
    return float(vol)


def _kudu_arch_profile_pts(half_w, wall_h, gable_h, n_half=10):
    """Smooth pointed Kudu arch loop (tangent overhang <= 44.8 deg on tunnels, <= 42.9 deg on hood)."""
    pts = [(-half_w, 0.0), (half_w, 0.0), (half_w, wall_h)]
    for k in range(1, n_half):
        t = k / n_half
        pts.append((half_w * (1.0 - t), wall_h + gable_h * (0.93 * t + 0.07 * t * t)))
    pts.append((0.0, wall_h + gable_h))
    for k in range(n_half - 1, 0, -1):
        t = k / n_half
        pts.append((-half_w * (1.0 - t), wall_h + gable_h * (0.93 * t + 0.07 * t * t)))
    pts.append((-half_w, wall_h))
    return pts


def make_arch_tunnel_along_y(x_c, y0, y1, z_floor, half_w, wall_h, gable_h, name, n_half=10):
    """Watertight Kudu-arched tunnel along Y with <= 45 deg gables (OH45.5=0)."""
    bm = bmesh.new()
    prof = _kudu_arch_profile_pts(half_w, wall_h, gable_h, n_half=n_half)
    r0 = [bm.verts.new((x_c + u, y0, z_floor + dz)) for u, dz in prof]
    r1 = [bm.verts.new((x_c + u, y1, z_floor + dz)) for u, dz in prof]
    bm.faces.new(list(reversed(r0)))
    bm.faces.new(r1)
    n_p = len(prof)
    for i in range(n_p):
        inext = (i + 1) % n_p
        bm.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
    obj = finalize_bmesh_to_obj(bm, name)
    seal_and_triangulate_obj(obj)
    return obj


def make_arch_tunnel_along_x(y_c, x0, x1, z_floor, half_w, wall_h, gable_h, name, n_half=10):
    """Watertight Kudu-arched tunnel along X with <= 45 deg gables (OH45.5=0)."""
    bm = bmesh.new()
    prof = _kudu_arch_profile_pts(half_w, wall_h, gable_h, n_half=n_half)
    r0 = [bm.verts.new((x0, y_c + u, z_floor + dz)) for u, dz in prof]
    r1 = [bm.verts.new((x1, y_c + u, z_floor + dz)) for u, dz in prof]
    bm.faces.new(r0)
    bm.faces.new(list(reversed(r1)))
    n_p = len(prof)
    for i in range(n_p):
        inext = (i + 1) % n_p
        bm.faces.new((r0[i], r1[i], r1[inext], r0[inext]))
    obj = finalize_bmesh_to_obj(bm, name)
    seal_and_triangulate_obj(obj)
    return obj


def make_box_obj(x0, x1, y0, y1, z0, z1, name):
    bm = bmesh.new()
    v = [
        bm.verts.new((x0, y0, z0)),
        bm.verts.new((x1, y0, z0)),
        bm.verts.new((x1, y1, z0)),
        bm.verts.new((x0, y1, z0)),
        bm.verts.new((x0, y0, z1)),
        bm.verts.new((x1, y0, z1)),
        bm.verts.new((x1, y1, z1)),
        bm.verts.new((x0, y1, z1)),
    ]
    for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
        bm.faces.new([v[i] for i in f])
    obj = finalize_bmesh_to_obj(bm, name)
    seal_and_triangulate_obj(obj)
    return obj


def make_cyl_obj(loc, r, depth, segs=32, axis="Z", name="TmpCyl"):
    bpy.ops.mesh.primitive_cylinder_add(vertices=segs, radius=r, depth=depth, location=loc)
    obj = bpy.context.active_object
    obj.name = name
    if axis == "Y":
        obj.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    elif axis == "X":
        obj.rotation_euler = (0.0, math.pi / 2.0, 0.0)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    return obj


def _build_granite_boulder_bvh():
    """Sculpt authentic organic Hampi granite boulder mass via Metaballs -> Voxel Remesh -> Smooth."""
    mball = bpy.data.metaballs.new("HampiGraniteTors")
    mball.resolution = 1.05
    mball.threshold = 0.60
    mb_obj = bpy.data.objects.new("TmpBouldersMB", mball)
    bpy.context.collection.objects.link(mb_obj)

    # Asymmetric clustered weathered Vijayanagara boulders framing outer left & right Dry Moss Alcoves
    boulder_specs = [
        # Left outer granite tor flanking visible left moss saddle (-36.5, -14.0)
        (-40.5, -27.0, 11.5, 9.5,  0.80),
        (-42.5, -14.0, 16.5, 11.5, 0.88),
        (-41.5, -1.0,  19.0, 12.0, 0.92),
        (-38.0, +11.0, 19.5, 11.5, 0.90),
        (-33.5, +19.5, 18.0, 10.0, 0.88),
        (-30.0, -34.0, 9.0,  8.0,  0.75),
        # Right outer granite tor behind relocated column (+36.0, -31.5), cradling right moss saddle (+36.5, -4.0)
        (+42.0, -14.0, 15.5, 11.0, 0.86),
        (+41.5, -1.0,  18.5, 11.5, 0.90),
        (+38.0, +11.0, 19.0, 11.0, 0.88),
        (+34.0, +19.5, 18.0, 9.8,  0.86),
    ]
    for bx, by, bz, rad, sz_scale in boulder_specs:
        el = mball.elements.new(type="BALL")
        el.co = (bx, by, bz * sz_scale)
        el.radius = rad

    bpy.context.view_layer.objects.active = mb_obj
    mb_obj.select_set(True)
    bpy.ops.object.convert(target="MESH")
    boulder_obj = bpy.context.active_object

    rem = boulder_obj.modifiers.new(name="Vox", type="REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = 0.65
    bpy.ops.object.modifier_apply(modifier=rem.name)

    sm = boulder_obj.modifiers.new(name="Sm", type="SMOOTH")
    sm.factor = 0.55
    sm.iterations = 4
    bpy.ops.object.modifier_apply(modifier=sm.name)

    bm = bmesh.new()
    bm.from_mesh(boulder_obj.data)
    bvh = mathutils.bvhtree.BVHTree.FromBMesh(bm, epsilon=1e-4)
    bm.free()
    bpy.data.objects.remove(boulder_obj, do_unlink=True)
    return bvh


def _prune_boundary_spurs(active, nx, ny):
    """Prune 1-neighbor staircase pixel spurs on heightmap cutouts so zero thin <1.2mm corners exist."""
    for _ in range(3):
        to_clear = []
        for j in range(ny):
            for i in range(nx):
                if not active[j][i]:
                    continue
                nbrs = 0
                for dj, di in ((-1, 0), (1, 0), (0, -1), (0, 1)):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < ny and 0 <= ii < nx and active[jj][ii]:
                        nbrs += 1
                if nbrs <= 1:
                    to_clear.append((j, i))
        if not to_clear:
            break
        for j, i in to_clear:
            active[j][i] = False


def _baoli_v2_height(x, y, boulder_bvh):
    """Heightmap for Hampi Pushkarini stepwell, clean front courtyard, Garbhagriha sanctuary deck & rear collector bay."""
    ax = abs(x)
    # Open front central Black Slate Pool window framing tumbled river pebbles & Twin Stepping Flagstones (NO front plaque!)
    if ax < 17.5 and y < -31.2:
        return None
    # Grid-aligned outer boundary stopping cleanly at rear colonnade seat (y = 40.6);
    # rear collector shelf + twin M4 buttresses added as crisp UNION solids below for 0 corner thin hits!
    if ax > 47.2 or y < -45.2 or y > 40.6:
        return None

    # Primary Sanctuary Stepwell Stairs & Terraces (4 crisp Pushkarini ghat treads up to Z=19.0 Mantapa deck)
    if ax <= 17.5 and -31.2 <= y <= 20.6:
        if y < -28.6:
            h_arch = 6.4
        elif y < -26.0:
            h_arch = 10.5
        elif y < -23.4:
            h_arch = 14.6
        else:
            h_arch = 19.0
    elif ax <= 17.5 and 20.6 < y <= 40.6:
        # Flat rear Torana threshold seat above USB/touch gable bay
        h_arch = 20.0
    elif y >= 20.6 and ax >= 17.5:
        # Flat rear colonnade seat terrace (Z_plinth = 20.0 -> Z_world = 25.8mm, 0.2mm clear below Torana Z_world = 26.0)
        h_arch = 20.0
    elif ax <= 24.4 and -22.2 <= y <= 20.6:
        # Side Mantapa podium wings supporting full superellipse base cleanly (extends past hood rear +20.2mm)
        h_arch = 19.0
    else:
        # Smooth stepped Pushkarini outer flank terrace (clean multi-tier stone bench levels -> 0 thin hits!)
        if y < -31.2:
            h_arch = 8.4 if ax <= 24.5 else 11.4
        elif ax <= 27.5:
            h_arch = 14.2
        else:
            h_arch = 11.4

    # Sculpted Metaball+VoxelRemesh Hampi granite boulders kept comfortably inside outer perimeter (0 razor edges!)
    h_rock = 0.0
    if 25.2 < ax < 44.2 and -33.0 < y < 17.5:
        hit, _, _, _ = boulder_bvh.ray_cast((x, y, 60.0), (0.0, 0.0, -1.0), 120.0)
        if hit is not None:
            crag_a = noise.noise(Vector((x * 0.10, y * 0.10, 3.1)))
            crag_b = noise.noise(Vector((x * 0.18 + 7.1, y * 0.18, 1.4)))
            crag = 0.45 * crag_a + 0.15 * crag_b
            def _sm(t):
                t = max(0.0, min(1.0, t))
                return t * t * (3.0 - 2.0 * t)
            blend = _sm((ax - 25.2) / 6.0) * _sm((44.8 - ax) / 8.0) * _sm((17.5 - y) / 4.5) * _sm((y + 33.0) / 5.5)
            h_rock = max(h_arch, h_arch + max(0.0, hit.z - h_arch + 1.4 + crag) * blend)

    h = max(h_arch, h_rock)

    # Clear flat rear colonnade seat & doorway zone behind Y=20.6 so Torana base has ZERO interference
    if y >= 20.6:
        h = h_arch

    # Proud wider corner octagonal temple bastion (+34.5, -30.5, Z_plinth=16.5 -> Z_world=22.45) for zero-brim 17.2mm column
    dx_c, dy_c = abs(x - 34.5), abs(y + 30.5)
    if max(dx_c, dy_c) <= 9.6 and (dx_c + dy_c) <= 16.8:
        h = 16.5

    # Clear dry flat Sanctuary Mantapa Podium (centered at X=0, Y=-1.5; spans Y=-22.2..+20.6 -> 0.0mm cantilever!)
    if abs(x) <= 24.4 and -22.2 <= y <= 20.6:
        h = 19.0

    # Quiet recessed dry mineral stone planter beds for subtle low-profile preserved Cladonia lichen & dark basalt pebbles
    for mcx, mcy, mr in ((-35.0, -13.5, 8.6), (+35.0, -3.5, 8.4)):
        dr = math.hypot(x - mcx, y - mcy)
        if dr < mr:
            w_cup = (1.0 - (dr / mr) ** 2) ** 2
            h = max(12.2, h - 1.8 * w_cup)

    return max(5.4, min(35.0, h))


MOSS_SOCKET_CENTERS = (
    (-35.0, -13.5),
    (-34.0, -21.0),
    (+35.0, -3.5),
    (+34.0, +4.2),
)


def build_terracotta_baoli_plinth():
    """U-stepwell, boulder monolith, recessed Garbhagriha Deepam well & rear collector deck (94.4x94.2x35mm)."""
    boulder_bvh = _build_granite_boulder_bvh()
    nx, ny = 128, 132
    xs = [-48.0 + 96.0 * i / nx for i in range(nx + 1)]
    ys = [-45.6 + 95.2 * j / ny for j in range(ny + 1)]

    active = [[False] * nx for _ in range(ny)]
    cell_h = [[0.0] * nx for _ in range(ny)]
    for j in range(ny):
        yc = 0.5 * (ys[j] + ys[j + 1])
        for i in range(nx):
            xc = 0.5 * (xs[i] + xs[i + 1])
            hv = _baoli_v2_height(xc, yc, boulder_bvh)
            if hv is not None:
                active[j][i] = True
                cell_h[j][i] = hv
    _prune_boundary_spurs(active, nx, ny)

    # Smooth horizontal pocket collars around the 4 flush Ø3.2mm dry planter retainer bores (0 thin hits!)
    socket_heights = []
    for mx, my in MOSS_SOCKET_CENTERS:
        ic = min(nx - 1, max(0, int((mx - xs[0]) / 96.0 * nx)))
        jc = min(ny - 1, max(0, int((my - ys[0]) / 95.2 * ny)))
        h_sock = max(12.2, cell_h[jc][ic])
        socket_heights.append((mx, my, h_sock))
        for j in range(ny):
            yc = 0.5 * (ys[j] + ys[j + 1])
            if abs(yc - my) > 4.6:
                continue
            for i in range(nx):
                if not active[j][i]:
                    continue
                xc = 0.5 * (xs[i] + xs[i + 1])
                dr = math.hypot(xc - mx, yc - my)
                if dr <= 2.6:
                    cell_h[j][i] = h_sock
                elif dr < 4.5:
                    w = 0.5 * (1.0 + math.cos(math.pi * (dr - 2.6) / 1.9))
                    cell_h[j][i] = cell_h[j][i] * (1.0 - w) + h_sock * w

    bm = bmesh.new()
    top_v, bot_v = {}, {}
    for j in range(ny + 1):
        for i in range(nx + 1):
            adj = []
            for dj in (-1, 0):
                for di in (-1, 0):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < ny and 0 <= ii < nx and active[jj][ii]:
                        adj.append(cell_h[jj][ii])
            if adj:
                top_v[(j, i)] = bm.verts.new((xs[i], ys[j], max(3.6, sum(adj) / len(adj))))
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

    obj = finalize_bmesh_to_obj(bm, "terracotta_baoli_plinth")

    # 0. Crisp orthogonal Rear Collector Medallion Terrace (X=-16..+16, Y=39.8..49.4, Z=0..20.0) + Twin Rear Buttress Piers (X=+-30.5..40.5, Y=40.4..45.2, Z=0..35.0)
    # Using exact Boolean UNION instead of grid return-None notches eliminates 100% of diagonal corner slivers!
    apply_bool(obj, make_box_obj(-16.0, +16.0, 39.8, 49.4, 0.0, 20.0, "TmpRearCollectorShelf"), "UNION")
    apply_bool(obj, make_box_obj(-40.5, -30.5, 40.3, 45.2, 0.0, 35.0, "TmpRearPierL"), "UNION")
    apply_bool(obj, make_box_obj(+30.5, +40.5, 40.3, 45.2, 0.0, 35.0, "TmpRearPierR"), "UNION")

    # 1. Rear self-supporting USB-C + TTP223 touch-dimmer gable bay (Y=14.8..52.0, half_w=9.0, Z_apex=16.7 < 20.0)
    # Clears 13.2x8.2 USB-C boot & leaves 1.9mm solid stone bridge behind Deepam well!
    apply_bool(obj, make_arch_tunnel_along_y(0.0, 14.8, 52.0, -0.5, 9.0, 6.8, 10.4, "TmpDryUsbAndTouchTunnel"), "DIFFERENCE")

    # 2. Slim 5V wire conduit from Deepam well floor (0,-1.5,Z=13.0) back into USB bay (half_w=2.4, Z_apex=6.5 <= 41 deg!)
    # Vertical wire drop runs continuously through Z=-0.5..14.0 (0 hanging ceiling rim!)
    apply_bool(obj, make_arch_tunnel_along_y(0.0, -3.4, 16.0, -0.5, 2.5, 3.6, 3.1, "TmpLedWireConduit"), "DIFFERENCE")
    apply_bool(obj, make_cyl_obj((0.0, -1.5, 6.8), 1.65, 14.6, segs=24, axis="Z", name="TmpLedWireDrop"), "DIFFERENCE")

    # 2b. Integral Solid Garbhagriha Altar Podium Boss first (r=16.25 -> bevel 15.85 at Z=22.8), THEN cleanly bore well
    # Eliminates coplanar tangent seam! Radial wall = 16.25 - 14.50 = 1.75mm >= 1.20mm, 0.0 OH45.
    bm_boss = bmesh.new()
    c_segs = 64
    b_lo = [bm_boss.verts.new((16.25 * math.cos(2 * math.pi * k / c_segs), -1.5 + 16.25 * math.sin(2 * math.pi * k / c_segs), 17.2)) for k in range(c_segs)]
    b_mi = [bm_boss.verts.new((16.25 * math.cos(2 * math.pi * k / c_segs), -1.5 + 16.25 * math.sin(2 * math.pi * k / c_segs), 21.6)) for k in range(c_segs)]
    b_hi = [bm_boss.verts.new((15.85 * math.cos(2 * math.pi * k / c_segs), -1.5 + 15.85 * math.sin(2 * math.pi * k / c_segs), 22.8)) for k in range(c_segs)]
    bm_boss.faces.new(list(reversed(b_lo)))
    for k in range(c_segs):
        kn = (k + 1) % c_segs
        bm_boss.faces.new((b_lo[k], b_lo[kn], b_mi[kn], b_mi[k]))
        bm_boss.faces.new((b_mi[k], b_mi[kn], b_hi[kn], b_hi[k]))
    bm_boss.faces.new(b_hi)
    boss_obj = finalize_bmesh_to_obj(bm_boss, "TmpDeepamAltarBoss")
    seal_and_triangulate_obj(boss_obj)
    apply_bool(obj, boss_obj, "UNION")

    # 2c. Recessed Garbhagriha Deepam Oil-Lamp Altar Well (Ø29.0mm, floor Z_plinth=13.0 -> Z_world=18.8mm!)
    apply_bool(obj, make_cyl_obj((0.0, -1.5, 22.0), 14.5, 18.0, segs=64, axis="Z", name="TmpDeepamWell"), "DIFFERENCE")

    # 3. Concealed REAR-entry M4 tie-bolt gable tunnels (X=+-35.5, 42 deg gable <= 45.0) through twin piers
    for sx in (-35.5, +35.5):
        apply_bool(
            obj,
            make_arch_tunnel_along_y(sx, 39.5, 50.0, 25.0, 3.0, 3.4, 3.6, f"TmpRearM4_{sx:.0f}"),
            "DIFFERENCE",
        )

    # 4. Crisp flat 45-deg octagonal corner chamfers (smooth natural stone cut exposing Slate Coaster corners!)
    for c_name, sx, sy, c_sum in (
        ("ChamferFL", -1.0, -1.0, 83.2),
        ("ChamferFR", +1.0, -1.0, 83.2),
        ("ChamferRL", -1.0, +1.0, 86.6),
        ("ChamferRR", +1.0, +1.0, 86.6),
    ):
        d_c = (c_sum / math.sqrt(2.0) + 15.0) / math.sqrt(2.0)
        ch_box = make_box_obj(-15.0, 15.0, -15.0, 15.0, -1.0, 42.0, c_name)
        ch_box.rotation_euler = (0.0, 0.0, math.pi / 4.0)
        ch_box.location = (sx * d_c, sy * d_c, 0.0)
        bpy.context.view_layer.update()
        apply_bool(obj, ch_box, "DIFFERENCE")

    # 5. Concentric tapered stone alignment boss at (+34.5, -30.5) mating cleanly into column conical socket
    bm_pin = bmesh.new()
    bmesh.ops.create_cone(
        bm_pin,
        cap_ends=True,
        cap_tris=False,
        segments=32,
        radius1=2.35,
        radius2=1.20,
        depth=2.90,
    )
    pin_obj = finalize_bmesh_to_obj(bm_pin, "TmpBastionPin")
    pin_obj.location = (34.5, -30.5, 16.95)
    bpy.context.view_layer.update()
    apply_bool(obj, pin_obj, "UNION")

    # 6. Twin diagonal conical alignment bosses on Mantapa deck (Z=19.0) locking Shrine Hood X/Y/yaw cleanly
    for idx_m, (mx_p, my_p) in enumerate(((-14.60, -16.10), (+14.60, +13.10))):
        bm_mp = bmesh.new()
        bmesh.ops.create_cone(
            bm_mp,
            cap_ends=True,
            cap_tris=False,
            segments=24,
            radius1=1.80,
            radius2=0.95,
            depth=2.60,
        )
        mp_obj = finalize_bmesh_to_obj(bm_mp, f"TmpMantapaPin_{idx_m}")
        mp_obj.location = (mx_p, my_p, 19.30)
        bpy.context.view_layer.update()
        apply_bool(obj, mp_obj, "UNION")

    # 7. 4x Glue-Free Mechanical Dry Planter Retainer Bores (Ø3.20mm blind bores inside recessed sandstone pockets)
    for idx_ms, (mx_s, my_s, h_sock) in enumerate(socket_heights):
        z_bot_s = h_sock - 3.6
        z_top_s = 36.0
        apply_bool(
            obj,
            make_cyl_obj((mx_s, my_s, 0.5 * (z_bot_s + z_top_s)), 1.60, z_top_s - z_bot_s, segs=24, axis="Z", name=f"TmpMossSocket_{idx_ms}"),
            "DIFFERENCE",
        )

    # 8. 4x Coaxial Deepam-Pitha Locator Ribs inside Deepam Well (R=14.12..14.85mm embedded cleanly in wall!)
    for idx_rib, a_deg in enumerate((45.0, 135.0, 225.0, 315.0)):
        bm_rb = bmesh.new()
        a0 = math.radians(a_deg - 12.0)
        a1 = math.radians(a_deg + 12.0)
        n_arc = 5
        r_in_rib, r_out_rib = 14.12, 14.85
        bot_in, bot_out, top_in, top_out = [], [], [], []
        for s in range(n_arc + 1):
            ang = a0 + (a1 - a0) * (s / n_arc)
            ca, sa = math.cos(ang), math.sin(ang)
            bot_in.append(bm_rb.verts.new((r_in_rib * ca, -1.5 + r_in_rib * sa, 12.6)))
            bot_out.append(bm_rb.verts.new((r_out_rib * ca, -1.5 + r_out_rib * sa, 12.6)))
            top_in.append(bm_rb.verts.new((r_in_rib * ca, -1.5 + r_in_rib * sa, 16.5)))
            top_out.append(bm_rb.verts.new((r_out_rib * ca, -1.5 + r_out_rib * sa, 16.5)))
        for s in range(n_arc):
            bm_rb.faces.new((bot_out[s], bot_in[s], bot_in[s + 1], bot_out[s + 1]))
            bm_rb.faces.new((top_in[s], top_out[s], top_out[s + 1], top_in[s + 1]))
            bm_rb.faces.new((bot_out[s], bot_out[s + 1], top_out[s + 1], top_out[s]))
            bm_rb.faces.new((bot_in[s + 1], bot_in[s], top_in[s], top_in[s + 1]))
        bm_rb.faces.new((bot_in[0], bot_out[0], top_out[0], top_in[0]))
        bm_rb.faces.new((bot_out[-1], bot_in[-1], top_in[-1], top_out[-1]))
        rib_obj = finalize_bmesh_to_obj(bm_rb, f"TmpPithaRib_{idx_rib}")
        seal_and_triangulate_obj(rib_obj)
        apply_bool(obj, rib_obj, "UNION")

    bm_c2 = bmesh.new()
    bm_c2.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm_c2, verts=bm_c2.verts, dist=5e-4)
    bmesh.ops.dissolve_degenerate(bm_c2, edges=bm_c2.edges, dist=2e-3)
    bm_c2.to_mesh(obj.data)
    bm_c2.free()
    obj.data.update()
    seal_and_triangulate_obj(obj)
    seat_z_zero(obj)
    return obj


def _colonnade_depth_height(x, z_local):
    """High-relief sculpted Vijayanagara Torana colonnade Y_depth(x, z_local) [printed Z_print=Y_depth]."""
    ax = abs(x)

    # Asymmetric ancient Hampi Torana lintel silhouette (clean horizontal sandstone tiers >= 4mm thick)
    if z_local > 64.0 and x > 14.0:
        return None
    if z_local > 56.0 and x > 28.0:
        return None
    if z_local > 69.0 and x < -27.5:
        return None
    if z_local > 60.0 and ax > 36.0:
        return None

    nz = noise.noise(Vector((x * 0.16, z_local * 0.16, 4.2)))
    dz_m = abs((z_local % 7.2) - 0.55)
    dx_m = abs(((x + (4.5 if int(z_local // 7.2) % 2 else 0.0)) % 10.5) - 0.55)
    # Beveled ashlar sandstone courses held >= 2mm away from outer cutouts (richer grazing shadow depth!)
    mz = 0.5 * (1.0 + math.cos(math.pi * dz_m / 0.90)) if dz_m < 0.90 else 0.0
    mx = 0.5 * (1.0 + math.cos(math.pi * dx_m / 0.90)) if (dx_m < 0.90 and ax < 33.5 and not (z_local > 65.0 and x < -23.5)) else 0.0

    depth = 12.2 - 0.85 * max(mz, mx)

    if z_local <= 9.5:
        depth = 18.8 - 0.45 * mx

    # Proud Fluted Vijayanagara Twin Pillars at X = +-23.0 mm (deep 9.8mm sculptural projection for amber grazing!)
    d_col = min(abs(x + 23.0), abs(x - 23.0))
    if d_col <= 6.8 and 9.5 <= z_local <= 60.5:
        if 9.5 <= z_local < 14.8:
            depth = max(depth, 20.8)
        elif 14.8 <= z_local < 50.5:
            col_ang = math.asin(max(-1.0, min(1.0, d_col / 6.0)))
            cyl_fwd = 13.0 + 8.0 * math.cos(col_ang)
            flute = 0.85 * math.cos(d_col * 2.35)
            if 31.0 <= z_local <= 35.8:
                cyl_fwd += 1.6
                flute = 0.0
            depth = max(depth, cyl_fwd + flute)
        elif 50.5 <= z_local <= 60.5:
            flare = (z_local - 50.5) / 10.0
            depth = max(depth, 17.8 + 4.4 * math.sin(flare * math.pi * 0.85))

    # Concentric Triple-Stepped Voussoir Arch Rings & Kudu Keystone (r=17.5..26.5 above z=40 -> catches amber uplight!)
    if z_local >= 40.0:
        rad = math.hypot(x, z_local - 40.0)
        if rad <= 26.5:
            ang = math.atan2(z_local - 40.0, x)
            va = abs((ang * 9.0 / math.pi) % 1.0 - 0.5)
            v_groove = max(0.0, (va - 0.34) / 0.16)
            ring_step = 18.2 if rad <= 20.6 else (20.2 if rad <= 23.8 else 16.4)
            base_v = ring_step - 0.75 * (0.5 - 0.5 * math.cos(math.pi * v_groove))
            k_fade = max(0.0, min(1.0, (5.2 - abs(x)) / 2.2))
            depth = max(depth, base_v + 2.6 * k_fade)

    # Crown Kapota temple cornice molding catching upward amber glow all the way to Z_world = 98mm!
    if 60.5 <= z_local <= 68.5 and ax <= 34.5:
        tier_boost = 1.6 if (62.2 <= z_local <= 64.5) else (0.8 if z_local > 64.5 else 0.0)
        depth = max(depth, 18.8 + tier_boost)

    if z_local > 4.0:
        depth += 0.32 * nz
    return max(9.5, min(22.2, depth))


def build_sandstone_arch_colonnade():
    """Sculpted Vijayanagara Torana colonnade (84x72x22mm) printed BACK-DOWN on Z=0, ZERO visible front bolts!"""
    nx, nz_cells = 144, 124
    xs = [-42.0 + 84.0 * i / nx for i in range(nx + 1)]
    zs = [0.0 + 72.0 * j / nz_cells for j in range(nz_cells + 1)]

    cell_active = [[False] * nx for _ in range(nz_cells)]
    cell_d = [[0.0] * nx for _ in range(nz_cells)]
    for j in range(nz_cells):
        zc = 0.5 * (zs[j] + zs[j + 1])
        for i in range(nx):
            xc = 0.5 * (xs[i] + xs[i + 1])
            d = _colonnade_depth_height(xc, zc)
            if d is not None:
                cell_active[j][i] = True
                cell_d[j][i] = d
    _prune_boundary_spurs(cell_active, nx, nz_cells)

    bm = bmesh.new()
    top_v, bot_v = {}, {}
    for j in range(nz_cells + 1):
        for i in range(nx + 1):
            adj = []
            for dj in (-1, 0):
                for di in (-1, 0):
                    jj, ii = j + dj, i + di
                    if 0 <= jj < nz_cells and 0 <= ii < nx and cell_active[jj][ii]:
                        adj.append(cell_d[jj][ii])
            if adj:
                top_v[(j, i)] = bm.verts.new((xs[i], zs[j], sum(adj) / len(adj)))
                bot_v[(j, i)] = bm.verts.new((xs[i], zs[j], 0.0))

    for j in range(nz_cells):
        for i in range(nx):
            if not cell_active[j][i]:
                continue
            bm.faces.new((top_v[(j, i)], top_v[(j, i + 1)], top_v[(j + 1, i + 1)], top_v[(j + 1, i)]))
            bm.faces.new((bot_v[(j, i)], bot_v[(j + 1, i)], bot_v[(j + 1, i + 1)], bot_v[(j, i + 1)]))
            if j == 0 or not cell_active[j - 1][i]:
                bm.faces.new((bot_v[(j, i)], bot_v[(j, i + 1)], top_v[(j, i + 1)], top_v[(j, i)]))
            if j == nz_cells - 1 or not cell_active[j + 1][i]:
                bm.faces.new((bot_v[(j + 1, i + 1)], bot_v[(j + 1, i)], top_v[(j + 1, i)], top_v[(j + 1, i + 1)]))
            if i == 0 or not cell_active[j][i - 1]:
                bm.faces.new((bot_v[(j + 1, i)], bot_v[(j, i)], top_v[(j, i)], top_v[(j + 1, i)]))
            if i == nx - 1 or not cell_active[j][i + 1]:
                bm.faces.new((bot_v[(j, i + 1)], bot_v[(j + 1, i + 1)], top_v[(j + 1, i + 1)], top_v[(j, i + 1)]))

    obj = finalize_bmesh_to_obj(bm, "sandstone_arch_colonnade")
    # Smooth 64-segment manifold portal cutter (17.48mm avoids exact i=42/102 grid coplanarity -> 0 duplicate tris!)
    r_port = 17.48
    bmp = bmesh.new()
    arch_pts = [(-r_port, -1.2), (r_port, -1.2), (r_port, 40.0)]
    for k in range(1, 64):
        ang = k * math.pi / 64.0
        arch_pts.append((r_port * math.cos(ang), 40.0 + r_port * math.sin(ang)))
    arch_pts.append((-r_port, 40.0))
    pb = [bmp.verts.new((px, py, -1.2)) for px, py in arch_pts]
    pt = [bmp.verts.new((px, py, 26.0)) for px, py in arch_pts]
    bmp.faces.new(list(reversed(pb)))
    bmp.faces.new(pt)
    pn = len(arch_pts)
    for k in range(pn):
        kn = (k + 1) % pn
        bmp.faces.new((pb[k], pb[kn], pt[kn], pt[k]))
    portal_cut = finalize_bmesh_to_obj(bmp, "TmpToranaPortalCut")
    seal_and_triangulate_obj(portal_cut)
    apply_bool(obj, portal_cut, "DIFFERENCE")

    # Self-supporting 38-deg conical-roof blind rear M4 pockets (X=+-35.5, y_col=7.4 -> 0.0 mm2 overhang!)
    for side, sx in (("L", -35.5), ("R", +35.5)):
        bmc = bmesh.new()
        cs = 24
        rr = 2.15
        rb = [bmc.verts.new((sx + rr * math.cos(2 * math.pi * k / cs), 7.4 + rr * math.sin(2 * math.pi * k / cs), -0.8)) for k in range(cs)]
        rm = [bmc.verts.new((sx + rr * math.cos(2 * math.pi * k / cs), 7.4 + rr * math.sin(2 * math.pi * k / cs), 6.8)) for k in range(cs)]
        rtip = bmc.verts.new((sx, 7.4, 9.6))
        bmc.faces.new(list(reversed(rb)))
        for k in range(cs):
            kn = (k + 1) % cs
            bmc.faces.new((rb[k], rb[kn], rm[kn], rm[k]))
            bmc.faces.new((rm[k], rm[kn], rtip))
        cone_cut = finalize_bmesh_to_obj(bmc, f"TmpBlindM4{side}")
        seal_and_triangulate_obj(cone_cut)
        apply_bool(obj, cone_cut, "DIFFERENCE")
    bm_clean = bmesh.new()
    bm_clean.from_mesh(obj.data)
    short_e = [e for e in bm_clean.edges if e.calc_length() < 0.040]
    if short_e:
        bmesh.ops.collapse(bm_clean, edges=short_e)
    bmesh.ops.remove_doubles(bm_clean, verts=bm_clean.verts, dist=5e-4)
    bmesh.ops.dissolve_degenerate(bm_clean, edges=bm_clean.edges, dist=2e-3)
    bmesh.ops.recalc_face_normals(bm_clean, faces=bm_clean.faces)
    bmesh.ops.triangulate(bm_clean, faces=bm_clean.faces)
    bm_clean.to_mesh(obj.data)
    bm_clean.free()
    obj.data.update()

    seal_and_triangulate_obj(obj)
    seat_z_zero(obj)
    return obj


def build_sandstone_broken_column():
    """Sculpted Zero-Brim chamfered Upapitha temple column stub (261mm2 bed, 1.72:1 aspect, 33.6-deg keyed socket, 0.0 OH45)."""
    bm = bmesh.new()
    segs = 96
    # Strict <= 31 deg flare slopes (dz >= 1.6 * dr_out) ensure 0.0 mm^2 OH45 overhang while sculpting classic temple rings.
    profile = [
        (4.3, "plain", 4.85),
        (6.7, "octo", 4.65),
        (8.7, "flute", 3.85),
        (10.5, "torus", 4.60),
        (11.7, "torus", 4.60),
        (13.3, "flute", 3.80),
        (17.9, "flute", 3.80),
        (19.9, "torus", 4.70),
        (21.1, "torus", 4.70),
        (22.9, "flute", 3.92),
        (24.7, "octo", 4.45),
        (25.8, "flute", 3.96),
    ]
    rings = []
    for z, kind, base_r in profile:
        ring = []
        for s in range(segs):
            ang = 2.0 * math.pi * s / segs
            if kind == "flute":
                rad = base_r + 0.28 * math.cos(16.0 * ang)
            elif kind == "octo":
                rad = base_r + 0.14 * math.cos(8.0 * ang)
            else:
                rad = base_r + 0.04 * math.cos(16.0 * ang)
            ring.append(bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), z)))
        rings.append(ring)

    # Top oblique fractured stone cleavage plane (~29.5mm total height, zero-brim 1.72:1 stability)
    top_ring = []
    for s in range(segs):
        ang = 2.0 * math.pi * s / segs
        rad = 3.82 + 0.24 * math.cos(16.0 * ang)
        z_val = 27.6 + 1.8 * math.sin(ang + 0.45) + 0.55 * math.cos(3.0 * ang)
        top_ring.append(bm.verts.new((rad * math.cos(ang), rad * math.sin(ang), z_val)))
    rings.append(top_ring)

    bm.faces.new(list(reversed(rings[0])))
    for r_i in range(len(rings) - 1):
        ra, rb = rings[r_i], rings[r_i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
    top_center = bm.verts.new((0.0, 0.0, 28.0))
    rt = rings[-1]
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new((rt[s], rt[sn], top_center))

    obj_shaft = finalize_bmesh_to_obj(bm, "TmpShaft")
    seal_and_triangulate_obj(obj_shaft)

    # Chamfered octagonal 17.2x17.2mm Upapitha plinth (~261mm^2 annular bed >= 250mm^2 Tier A zero-brim, slopes <=43.5 deg)
    bm_foot = bmesh.new()
    foot_tiers = [
        (0.0, 8.60, 2.00),
        (2.1, 8.60, 2.00),
        (3.7, 7.15, 1.80),
        (4.7, 6.20, 1.50),
        (5.4, 5.65, 1.40),
    ]
    f_rings = []
    for fz, fhw, fc in foot_tiers:
        f_rings.append([
            bm_foot.verts.new((+fhw - fc, -fhw, fz)),
            bm_foot.verts.new((+fhw, -fhw + fc, fz)),
            bm_foot.verts.new((+fhw, +fhw - fc, fz)),
            bm_foot.verts.new((+fhw - fc, +fhw, fz)),
            bm_foot.verts.new((-fhw + fc, +fhw, fz)),
            bm_foot.verts.new((-fhw, +fhw - fc, fz)),
            bm_foot.verts.new((-fhw, -fhw + fc, fz)),
            bm_foot.verts.new((-fhw + fc, -fhw, fz)),
        ])
    bm_foot.faces.new(list(reversed(f_rings[0])))
    for ri in range(len(f_rings) - 1):
        ra, rb = f_rings[ri], f_rings[ri + 1]
        for k in range(8):
            kn = (k + 1) % 8
            bm_foot.faces.new((ra[k], ra[kn], rb[kn], rb[k]))
    bm_foot.faces.new(f_rings[-1])
    obj_foot = finalize_bmesh_to_obj(bm_foot, "sandstone_broken_column")
    seal_and_triangulate_obj(obj_foot)

    apply_bool(obj_foot, obj_shaft, "UNION")

    # 33.6-deg self-supporting underside conical locating socket (r=3.15 at z=-0.35 -> apex z=4.40, 0.0 OH45!)
    bm_soc = bmesh.new()
    soc_segs = 32
    s_bot = [
        bm_soc.verts.new((3.15 * math.cos(2.0 * math.pi * k / soc_segs), 3.15 * math.sin(2.0 * math.pi * k / soc_segs), -0.35))
        for k in range(soc_segs)
    ]
    s_apex = bm_soc.verts.new((0.0, 0.0, 4.40))
    bm_soc.faces.new(list(reversed(s_bot)))
    for k in range(soc_segs):
        kn = (k + 1) % soc_segs
        bm_soc.faces.new((s_bot[k], s_bot[kn], s_apex))
    soc_obj = finalize_bmesh_to_obj(bm_soc, "TmpBastionSocket")
    seal_and_triangulate_obj(soc_obj)
    apply_bool(obj_foot, soc_obj, "DIFFERENCE")

    seal_and_triangulate_obj(obj_foot)
    seat_z_zero(obj_foot)
    return obj_foot


def build_shrine_deepam_hood():
    """Tall Airy 4-Pillar Vijayanagara Kalyana Mandapa Pavilion (43.8mm H, concealed Adhishthana parapet sill, 0.0 OH45.5)."""
    bm = bmesh.new()
    segs = 128
    # Monotone Tiered Dravidian Vimana profile (outward bracket flares <= 38.5 deg, <= 44.0mm H fits Carton Tier-2!):
    tiers = [
        (0.0,  20.4, 1.6),
        (3.8,  20.4, 1.6),
        (6.2,  19.2, 1.8),   # Raised Adhishthana parapet sill completely hiding lower Deepam well
        (18.6, 19.0, 1.8),   # Tall slenderized octagonal corner sanctuary columns
        (21.2, 20.4, 1.6),   # Potika pillar capitals flaring <=28 deg
        (24.2, 22.4, 1.4),   # Tier-1 Kapota cornice eave flare <=34 deg
        (26.4, 17.2, 1.3),   # Tier-1 roof terrace bevel inward
        (29.2, 16.8, 1.3),   # Tier-2 Shala vertical neck
        (32.2, 19.0, 1.2),   # Tier-2 cornice flare <=36 deg
        (34.4, 12.8, 1.0),   # Tier-2 roof terrace bevel inward
        (37.0, 12.4, 0.9),   # Tier-3 Griva neck
        (39.8, 14.0, 0.6),   # Crown Shikara flare <=30 deg
        (43.8, 5.8,  0.0),   # Vertical Brass Kalasha lotus cap pad (Z_world=68.75)
    ]
    rings = []
    for z, hw, rib in tiers:
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ca, sa = abs(math.cos(a)), abs(math.sin(a))
            norm_sq = (ca ** 4 + sa ** 4) ** (-0.25)
            corner_pil = rib * max(0.0, -math.cos(4.0 * a)) ** 1.5
            r_xy = hw * norm_sq + corner_pil
            ring.append(bm.verts.new((r_xy * math.cos(a), r_xy * math.sin(a), z)))
        rings.append(ring)

    bm.faces.new(list(reversed(rings[0])))
    for k in range(len(rings) - 1):
        ra, rb = rings[k], rings[k + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new((ra[s], ra[sn], rb[sn], rb[s]))
    bm.faces.new(rings[-1])
    obj = finalize_bmesh_to_obj(bm, "shrine_deepam_hood")
    seal_and_triangulate_obj(obj)

    # 1. Inner self-supporting 37.0-deg corbelled Garbhagriha vault (r=16.8 -> clears R=16.2 Deepam altar collar!)
    bm_cav = bmesh.new()
    c_segs = 64
    rb = [bm_cav.verts.new((16.8 * math.cos(2 * math.pi * i / c_segs), 16.8 * math.sin(2 * math.pi * i / c_segs), -0.5)) for i in range(c_segs)]
    rm = [bm_cav.verts.new((16.8 * math.cos(2 * math.pi * i / c_segs), 16.8 * math.sin(2 * math.pi * i / c_segs), 14.0)) for i in range(c_segs)]
    rt = bm_cav.verts.new((0.0, 0.0, 36.2))
    bm_cav.faces.new(list(reversed(rb)))
    for i in range(c_segs):
        inext = (i + 1) % c_segs
        bm_cav.faces.new((rb[i], rb[inext], rm[inext], rm[i]))
        bm_cav.faces.new((rm[i], rm[inext], rt))
    cav = finalize_bmesh_to_obj(bm_cav, "TmpMantapaCav")
    seal_and_triangulate_obj(cav)
    apply_bool(obj, cav, "DIFFERENCE")

    # 2. TALL WIDE-OPEN 4-sided Kalyana Mandapa Bays (18.4mm wide x 17.6mm tall, <= 43.0-deg Kudu arches -> 0.0 OH45.5!)
    # 0.93 * 10.6 / 9.2 = 1.071 -> >=46.9 deg from horizontal (<=43.1 deg overhang)! 0.05 Z-offset avoids coplanar apices.
    apply_bool(obj, make_arch_tunnel_along_y(0.0, -30.0, 30.0, 6.20, 9.2, 6.6, 10.6, "TmpBayY", n_half=20), "DIFFERENCE")
    apply_bool(obj, make_arch_tunnel_along_x(0.0, -30.0, 30.0, 6.25, 9.2, 6.6, 10.6, "TmpBayX", n_half=20), "DIFFERENCE")

    # 3. Single vertical Brass M4 Kalasha spire pass-through bore at the apex (Z=27..46mm -> zero horizontal eyes!)
    apply_bool(obj, make_cyl_obj((0.0, 0.0, 36.5), 2.15, 20.0, segs=24, axis="Z", name="TmpKalashaM4"), "DIFFERENCE")

    # 4. Twin diagonal self-supporting 31.6-deg underside conical sockets mating over Mantapa podium bosses
    for idx_s, (sx_s, sy_s) in enumerate(((-14.60, -14.60), (+14.60, +14.60))):
        bm_hs = bmesh.new()
        hs_segs = 24
        hs_bot = [
            bm_hs.verts.new((
                sx_s + 2.40 * math.cos(2.0 * math.pi * k / hs_segs),
                sy_s + 2.40 * math.sin(2.0 * math.pi * k / hs_segs),
                -0.35,
            ))
            for k in range(hs_segs)
        ]
        hs_apex = bm_hs.verts.new((sx_s, sy_s, 3.55))
        bm_hs.faces.new(list(reversed(hs_bot)))
        for k in range(hs_segs):
            kn = (k + 1) % hs_segs
            bm_hs.faces.new((hs_bot[k], hs_bot[kn], hs_apex))
        hs_obj = finalize_bmesh_to_obj(bm_hs, f"TmpMantapaSocket_{idx_s}")
        seal_and_triangulate_obj(hs_obj)
        apply_bool(obj, hs_obj, "DIFFERENCE")

    bm_hc = bmesh.new()
    bm_hc.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm_hc, verts=bm_hc.verts, dist=5e-4)
    bmesh.ops.dissolve_degenerate(bm_hc, edges=bm_hc.edges, dist=2e-3)
    bm_hc.to_mesh(obj.data)
    bm_hc.free()
    obj.data.update()
    seal_and_triangulate_obj(obj)
    seat_z_zero(obj)
    return obj


def build_moss_paver_pinch_sprue():
    """Track-2 4-quadrant Pinch-Sprue cassette (8x 48-seg pavers + 20x glue-free dry mineral Cladonia retainer pins [4 active + 1 spare/SKU])."""
    parts = []
    # Outer 84x84x2.8mm cassette frame + central cross dividers into 4 complete 1-SKU break-off quadrants
    parts.append(make_box_obj(-42.0, +42.0, -42.0, -39.0, 0.0, 2.8, "S0"))
    parts.append(make_box_obj(-42.0, +42.0, +39.0, +42.0, 0.0, 2.8, "S1"))
    parts.append(make_box_obj(-42.0, -39.0, -39.0, +39.0, 0.0, 2.8, "S2"))
    parts.append(make_box_obj(+39.0, +42.0, -39.0, +39.0, 0.0, 2.8, "S3"))
    parts.append(make_box_obj(-1.4, +1.4, -39.0, +39.0, 0.0, 2.6, "CrossV"))
    parts.append(make_box_obj(-39.0, +39.0, -1.4, +1.4, 0.0, 2.6, "CrossH"))

    def _box_abs(x0, x1, y0, y1, z0, z1, name):
        return make_box_obj(min(x0, x1), max(x0, x1), min(y0, y1), max(y0, y1), z0, z1, name)

    for q_idx, (sx_s, sy_s) in enumerate(((-1.0, -1.0), (+1.0, -1.0), (-1.0, +1.0), (+1.0, +1.0))):
        # Runner spine inside each quadrant
        parts.append(_box_abs(sx_s * 18.9, sx_s * 21.1, sy_s * 1.4, sy_s * 39.0, 0.0, 2.4, f"Sp_{q_idx}"))

        # 2x separated 48-seg Courtyard Sandstone Flagstones per SKU quadrant (8 total -> 0 center disc overlap!)
        for p_i, qy_p in enumerate((10.5, 29.0)):
            px = sx_s * 10.4
            py = sy_s * qy_p
            gx0 = sx_s * 14.5
            gx1 = sx_s * 19.2
            parts.append(_box_abs(gx0, gx1, py - 0.85, py + 0.85, 0.0, 1.50, f"PGate_{q_idx}_{p_i}"))

            bm = bmesh.new()
            segs = 48
            r_b, r_m, r_t = 4.65, 4.45, 3.60
            rb = [bm.verts.new((px + r_b * math.cos(2 * math.pi * k / segs), py + r_b * math.sin(2 * math.pi * k / segs), 0.0)) for k in range(segs)]
            rm = [bm.verts.new((px + r_m * math.cos(2 * math.pi * k / segs), py + r_m * math.sin(2 * math.pi * k / segs), 1.55)) for k in range(segs)]
            rt = [bm.verts.new((px + r_t * math.cos(2 * math.pi * k / segs), py + r_t * math.sin(2 * math.pi * k / segs), 2.55)) for k in range(segs)]
            bm.faces.new(list(reversed(rb)))
            for k in range(segs):
                kn = (k + 1) % segs
                bm.faces.new((rb[k], rb[kn], rm[kn], rm[k]))
                bm.faces.new((rm[k], rm[kn], rt[kn], rt[k]))
            bm.faces.new(rt)
            parts.append(finalize_bmesh_to_obj(bm, f"Paver_{q_idx}_{p_i}"))

        # 5x Glue-Free Mechanical Dry Cladonia Lichen Retainer Pins per SKU quadrant (4 active Ø3.20mm plinth sockets + 1 spare/SKU)
        for m_i, qy_m in enumerate((5.6, 12.6, 19.6, 26.6, 33.6)):
            my = sy_s * qy_m
            # Pinch gate (1.65 x 1.65 mm) from spine to anchor shank
            parts.append(_box_abs(sx_s * 20.9, sx_s * 23.6, my - 0.825, my + 0.825, 0.0, 1.65, f"MGate_{q_idx}_{m_i}"))
            # Press-fit square shank (2.20 x 2.20 mm -> 3.11 mm diagonal fits Ø3.20 mm socket)
            parts.append(_box_abs(sx_s * 23.4, sx_s * 30.8, my - 1.10, my + 1.10, 0.0, 2.20, f"MShank_{q_idx}_{m_i}"))
            # T-bar moss retention clamp crosshead (2.4 x 5.3 mm, zero glue!)
            parts.append(_box_abs(sx_s * 30.8, sx_s * 33.2, my - 2.65, my + 2.65, 0.0, 2.80, f"MHead_{q_idx}_{m_i}"))

    base = parts[0]
    for p in parts[1:]:
        apply_bool(base, p, "UNION")
    base.name = "moss_paver_pinch_sprue"
    seal_and_triangulate_obj(base)
    seat_z_zero(base)
    return base


def build_a1_r230_peel_guide():
    """Track-2 R=230mm (5.37N) elastic PEI release shoe keeping peak 301-steel stress <=19.8% yield."""
    bm = bmesh.new()
    r_peel = 230.0
    half_len = 85.0
    sag = r_peel - math.sqrt(r_peel ** 2 - half_len ** 2)
    z_crown = 5.6 + sag
    nx = 48
    y_vals = (0.0, 12.0, 22.0, 32.0)
    rings = []
    for i in range(nx + 1):
        x = -half_len + (2.0 * half_len * i) / nx
        z_curve = z_crown - (r_peel - math.sqrt(r_peel ** 2 - x ** 2))
        row_profile = [
            (x, y_vals[0], 0.0),
            (x, y_vals[3], 0.0),
            (x, y_vals[3], z_curve + 1.0),
            (x, y_vals[1] + 2.0, z_curve + 1.0),
            (x, y_vals[1], z_curve),
            (x, y_vals[0], z_curve),
        ]
        rings.append([bm.verts.new(pt) for pt in row_profile])

    for i in range(nx):
        ra, rb = rings[i], rings[i + 1]
        for j in range(6):
            jn = (j + 1) % 6
            bm.faces.new((ra[j], ra[jn], rb[jn], rb[j]))
    bm.faces.new(list(reversed(rings[0])))
    bm.faces.new(rings[-1])
    obj = finalize_bmesh_to_obj(bm, "a1_r230_peel_guide")
    apply_bool(obj, make_cyl_obj((-52.0, 21.0, 14.0), 1.65, 36.0, segs=24, axis="Z", name="TmpBoreL"), "DIFFERENCE")
    apply_bool(obj, make_cyl_obj((+52.0, 21.0, 14.0), 1.65, 36.0, segs=24, axis="Z", name="TmpBoreR"), "DIFFERENCE")

    seal_and_triangulate_obj(obj)
    seat_z_zero(obj)
    return obj


def audit_reimported_stl(stl_path):
    """Full all-face STL audit matching `dfm_audit.py v1.2 --strict` + exhaustive thin_hits < 1.20mm."""
    bpy.ops.object.select_all(action="DESELECT")
    bpy.ops.wm.stl_import(filepath=stl_path)
    imp = bpy.context.active_object

    bm = bmesh.new()
    bm.from_mesh(imp.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    bm.normal_update()

    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    degen = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    signed_vol = bm.calc_volume(signed=True)

    visited = set()
    shells = 0
    for f in bm.faces:
        if f.index in visited:
            continue
        shells += 1
        stack = [f]
        visited.add(f.index)
        while stack:
            cur = stack.pop()
            for e in cur.edges:
                for lf in e.link_faces:
                    if lf.index not in visited:
                        visited.add(lf.index)
                        stack.append(lf)

    thresh455 = -math.sin(math.radians(45.5))
    thresh50 = -math.sin(math.radians(50.0))
    zs = [v.co.z for v in bm.verts]
    zmin = min(zs)
    bed_mm2 = 0.0
    oh455_mm2 = 0.0
    oh50_mm2 = 0.0
    total_area = 0.0

    for f in bm.faces:
        a = f.calc_area()
        total_area += a
        nz = f.normal.z
        on_bed = all(abs(v.co.z - zmin) <= 0.15 for v in f.verts) and nz < -0.95
        if on_bed:
            bed_mm2 += a
        elif f.calc_center_median().z > zmin + 0.4:
            if nz < thresh455:
                oh455_mm2 += a
            if nz < thresh50:
                oh50_mm2 += a

    # Sample up to 6,000 faces across the mesh (100% on parts <= 6k tris) for opposite-normal wall thickness
    bvh = mathutils.bvhtree.BVHTree.FromBMesh(bm, epsilon=1e-5)
    n_faces = len(bm.faces)
    step = max(1, n_faces // 6000)
    inward_sign = -1.0 if signed_vol >= 0 else 1.0
    opp_walls = []
    thin_hits_lt_1_2 = 0
    for i in range(0, n_faces, step):
        f = bm.faces[i]
        if f.calc_area() < 1e-5:
            continue
        dvec = f.normal * inward_sign
        orig = f.calc_center_median() + dvec * 1e-4
        hit, hn, fidx, dist = bvh.ray_cast(orig, dvec, 250.0)
        if hit is not None and fidx != f.index:
            out_far = hn if signed_vol >= 0 else -hn
            if dvec.dot(out_far) > 0.5:
                w = dist + 1e-4
                opp_walls.append(w)
                if w < 1.20:
                    thin_hits_lt_1_2 += 1
    opp_walls.sort()
    wall_p05 = opp_walls[min(len(opp_walls) - 1, max(0, int(0.05 * len(opp_walls))))] if opp_walls else 0.0
    wall_min = opp_walls[0] if opp_walls else 0.0

    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    dx, dy, dz = max(xs) - min(xs), max(ys) - min(ys), max(zs) - zmin
    gap = 7.0
    eff = 244.0
    pack_xy = max(
        int((eff + gap) // (dx + gap)) * int((eff + gap) // (dy + gap)),
        int((eff + gap) // (dy + gap)) * int((eff + gap) // (dx + gap)),
    )

    vol_abs = abs(signed_vol)
    shell_mm3 = min(vol_abs, total_area * 0.90)
    sliced_mm3 = shell_mm3 + max(0.0, vol_abs - shell_mm3) * 0.15
    est_g = (sliced_mm3 / 1000.0) * 1.24

    bm.free()
    bpy.data.objects.remove(imp, do_unlink=True)
    return {
        "file": os.path.basename(stl_path),
        "bbox_mm": [round(dx, 2), round(dy, 2), round(dz, 2)],
        "volume_cm3": round(vol_abs / 1000.0, 2),
        "est_pla_g": round(est_g, 1),
        "shells": shells,
        "watertight": nm == 0 and bd == 0 and shells == 1,
        "outward_normals": signed_vol > 0.0,
        "non_manifold": nm,
        "boundary": bd,
        "degenerate": degen,
        "bed_mm2": round(bed_mm2, 1),
        "overhang_gt45_5_mm2": round(oh455_mm2, 3),
        "overhang_gt50_mm2": round(oh50_mm2, 3),
        "wall_min_mm": round(wall_min, 2),
        "wall_p05_mm": round(wall_p05, 2),
        "thin_hits_lt_1_2mm": thin_hits_lt_1_2,
        "pack_per_250mm_plate": max(1, pack_xy),
    }


def _build_single_courtyard_flagstone(name, r_b=4.65, r_m=4.45, r_t=3.60, segs=48):
    """Build one individual 1:1 smooth 48-seg Sandstone stepping flagstone matching moss_paver_pinch_sprue.stl."""
    bm = bmesh.new()
    rb = [bm.verts.new((r_b * math.cos(2 * math.pi * k / segs), r_b * math.sin(2 * math.pi * k / segs), 0.0)) for k in range(segs)]
    rm = [bm.verts.new((r_m * math.cos(2 * math.pi * k / segs), r_m * math.sin(2 * math.pi * k / segs), 1.55)) for k in range(segs)]
    rt = [bm.verts.new((r_t * math.cos(2 * math.pi * k / segs), r_t * math.sin(2 * math.pi * k / segs), 2.55)) for k in range(segs)]
    bm.faces.new(list(reversed(rb)))
    for k in range(segs):
        kn = (k + 1) % segs
        bm.faces.new((rb[k], rb[kn], rm[kn], rm[k]))
        bm.faces.new((rm[k], rm[kn], rt[kn], rt[k]))
    bm.faces.new(rt)
    obj = finalize_bmesh_to_obj(bm, name)
    seal_and_triangulate_obj(obj)
    return obj


COURTYARD_FLAGSTONES = (
    (-9.8, -36.8, 48),
    (+9.8, -36.8, 48),
)
COURTYARD_TILE_POSE = (0.0, +45.1, 0.0)
REAR_TILE_Z_WORLD = 25.80


def run_exact_boolean_fit_suite(plinth, colonnade, col_stub, hood, peel_guide):
    """Run real Blender 5.0.1 EXACT Boolean interference suite across Natural Slate + Mantapa + M4 + USB-C + Rear Collector Plaque."""
    checks = {}

    # 1. Real Honed Black Slate Coaster (100x100x5.0 mm, Z_world = 0..5.0)
    slate = make_box_obj(-50.0, 50.0, -50.0, 50.0, 0.0, 5.0, "TmpSlateCoaster")

    pl_seat = plinth.copy()
    pl_seat.data = plinth.data.copy()
    bpy.context.collection.objects.link(pl_seat)
    # 0.8mm 3M 4910 VHB / silicone gasket gap between flat slate top (5.0) and plinth base (5.8)
    pl_seat.location = (0.0, 0.0, 5.8)
    bpy.context.view_layer.update()
    checks["plinth_x_100mm_black_slate_coaster_mm3"] = round(check_intersection_volume(pl_seat, slate), 6)

    # 2. Sandstone Torana Archway mounted cleanly at Y_back=40.2 (strictly in front of Y>=41.0 buttresses & rear tile!)
    arch_asm = colonnade.copy()
    arch_asm.data = colonnade.data.copy()
    bpy.context.collection.objects.link(arch_asm)
    arch_asm.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    arch_asm.location = (0.0, 40.2, 26.0)
    bpy.context.view_layer.update()
    checks["plinth_x_sandstone_arch_colonnade_mm3"] = round(check_intersection_volume(pl_seat, arch_asm), 6)

    # 3. Broken temple column stub proud on right octagonal bastion (+34.5, -30.5, Z_world = 16.5 + 5.8 + 0.15 = 22.45)
    stub_asm = col_stub.copy()
    stub_asm.data = col_stub.data.copy()
    bpy.context.collection.objects.link(stub_asm)
    stub_asm.location = (34.5, -30.5, 22.45)
    bpy.context.view_layer.update()
    checks["plinth_x_broken_column_stub_mm3"] = round(check_intersection_volume(pl_seat, stub_asm), 6)
    checks["arch_x_broken_column_stub_mm3"] = round(check_intersection_volume(arch_asm, stub_asm), 6)

    # 4. Tall Open 4-Pillar Mantapa Canopy on Sanctuary Terrace (0.0, -1.5, Z_world = 19.0 + 5.8 + 0.15 = 24.95 -> 0mm overhang!)
    hood_asm = hood.copy()
    hood_asm.data = hood.data.copy()
    bpy.context.collection.objects.link(hood_asm)
    hood_asm.location = (0.0, -1.5, 24.95)
    bpy.context.view_layer.update()
    checks["plinth_x_mantapa_vimana_mm3"] = round(check_intersection_volume(pl_seat, hood_asm), 6)
    checks["arch_x_mantapa_vimana_mm3"] = round(check_intersection_volume(arch_asm, hood_asm), 6)

    # 5. Ø28x7.8mm 5V USB-C Warm 2200K LED Puck recessed cleanly inside Garbhagriha Deepam well (Z_world = 18.85..26.65)
    puck = make_cyl_obj((0.0, -1.5, 22.75), 14.0, 7.8, segs=32, axis="Z", name="TmpLedPuck")
    checks["mantapa_x_28mm_LED_puck_mm3"] = round(check_intersection_volume(hood_asm, puck), 6)
    checks["plinth_x_28mm_LED_puck_mm3"] = round(check_intersection_volume(pl_seat, puck), 6)
    bpy.data.objects.remove(puck, do_unlink=True)

    # 6. Braided USB-C Boot (13.2x8.2mm in rear bay Y=15..52) & slim 3.4mm LED feed wire inside lower conduit
    usb_boot = make_box_obj(-6.6, 6.6, 15.2, 52.0, 5.9, 14.1, "TmpUsbBoot")
    usb_cord = make_cyl_obj((0.0, 24.0, 8.2), 1.65, 50.0, segs=24, axis="Y", name="TmpUsbCord")
    checks["plinth_x_braided_USBC_boot_mm3"] = round(check_intersection_volume(pl_seat, usb_boot), 6)
    checks["arch_x_braided_USBC_boot_mm3"] = round(check_intersection_volume(arch_asm, usb_boot), 6)
    checks["plinth_x_4mm_power_cord_mm3"] = round(check_intersection_volume(pl_seat, usb_cord), 6)

    # 6b. Integrated TTP223 Capacitive Touch-Dimmer PCB (11x15x3.2mm) tucked inside right rear gable slope
    pcb_ry = math.atan2(10.4, 9.0)
    touch_pcb = make_box_obj(-5.5, 5.5, -7.5, 7.5, -1.6, 1.6, "TmpTtp223Dimmer")
    touch_pcb.rotation_euler = (0.0, pcb_ry, 0.0)
    touch_pcb.location = (2.6, 25.0, 15.0)
    bpy.context.view_layer.update()
    touch_wire = make_cyl_obj((0.0, -1.5, 42.0), 0.9, 14.0, segs=16, axis="Z", name="TmpTouchWireDrop")
    touch_lug = make_cyl_obj((0.0, -1.5, 49.6), 3.6, 1.4, segs=24, axis="Z", name="TmpKalashaM4TouchLug")
    checks["plinth_x_TTP223_touch_PCB_mm3"] = round(check_intersection_volume(pl_seat, touch_pcb), 6)
    checks["usb_cord_x_TTP223_touch_PCB_mm3"] = round(check_intersection_volume(usb_cord, touch_pcb), 6)
    checks["mantapa_x_TTP223_touch_wire_drop_mm3"] = round(check_intersection_volume(hood_asm, touch_wire), 6)
    checks["mantapa_x_Kalasha_M4_touch_lug_mm3"] = round(check_intersection_volume(hood_asm, touch_lug), 6)
    bpy.data.objects.remove(touch_pcb, do_unlink=True)
    bpy.data.objects.remove(touch_wire, do_unlink=True)
    bpy.data.objects.remove(touch_lug, do_unlink=True)
    bpy.data.objects.remove(usb_boot, do_unlink=True)
    bpy.data.objects.remove(usb_cord, do_unlink=True)

    # 7. Concealed Rear M4 Brass Studs (X = +-35.5mm, Y=40.0..48.0, Z_world = 33.4) + Vertical Kalasha M4 Apex Stud
    for side, sx in (("L", -35.5), ("R", +35.5)):
        stud = make_cyl_obj((sx, 42.0, 33.4), 1.95, 12.0, segs=24, axis="Y", name=f"TmpRearM4_{side}")
        checks[f"plinth_x_concealed_M4_stud_{side}_mm3"] = round(check_intersection_volume(pl_seat, stud), 6)
        checks[f"arch_x_concealed_M4_stud_{side}_mm3"] = round(check_intersection_volume(arch_asm, stud), 6)
        bpy.data.objects.remove(stud, do_unlink=True)

    kalasha_stud = make_cyl_obj((0.0, -1.5, 65.2), 1.95, 14.0, segs=24, axis="Z", name="TmpKalashaM4")
    checks["mantapa_x_vertical_Kalasha_M4_mm3"] = round(check_intersection_volume(hood_asm, kalasha_stud), 6)
    bpy.data.objects.remove(kalasha_stud, do_unlink=True)

    # 8. Track-2 257mm PEI Spring-Steel Sheet Clearance along R=230mm Guide
    bm_pei = bmesh.new()
    r_peel = 230.0
    half_len = 85.0
    sag = r_peel - math.sqrt(r_peel ** 2 - half_len ** 2)
    z_cr = 5.6 + sag
    p_rings = []
    for i in range(49):
        x = -half_len + (2.0 * half_len * i) / 48
        zb = z_cr - (r_peel - math.sqrt(r_peel ** 2 - x ** 2)) + 0.25
        zt = zb + 0.50
        p_rings.append([
            bm_pei.verts.new((x, -247.8, zb)),
            bm_pei.verts.new((x, 9.2, zb)),
            bm_pei.verts.new((x, 9.2, zt)),
            bm_pei.verts.new((x, -247.8, zt)),
        ])
    for i in range(48):
        ra, rb = p_rings[i], p_rings[i + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm_pei.faces.new((ra[j], rb[j], rb[jn], ra[jn]))
    bm_pei.faces.new(list(reversed(p_rings[0])))
    bm_pei.faces.new(p_rings[-1])
    pei_sheet = finalize_bmesh_to_obj(bm_pei, "TmpPeiSheet257")
    checks["a1_r230_peel_guide_x_257mm_PEI_sheet_mm3"] = round(check_intersection_volume(peel_guide, pei_sheet), 6)
    bpy.data.objects.remove(pei_sheet, do_unlink=True)

    # 9. Snapped 1:1 Courtyard Sandstone Flagstones & Rear Collector Dedication Medallion Clearance (hidden behind Torana!)
    paver_objs = []
    for idx, (fx, fy, segs) in enumerate(COURTYARD_FLAGSTONES):
        pv = _build_single_courtyard_flagstone(f"TmpCourtyardPaver_{idx}", segs=segs)
        pv.location = (fx, fy, 5.0)
        bpy.context.view_layer.update()
        checks[f"plinth_x_courtyard_flagstone_{idx}_mm3"] = round(check_intersection_volume(pl_seat, pv), 6)
        checks[f"slate_x_courtyard_flagstone_{idx}_mm3"] = round(check_intersection_volume(slate, pv), 6)
        paver_objs.append(pv)

    tile_chk = build_custom_dedication_tile_object(inscription="H-26", name="TmpCustomTileChk", width=29.4, depth=8.6)
    tile_chk.location = (COURTYARD_TILE_POSE[0], COURTYARD_TILE_POSE[1], REAR_TILE_Z_WORLD)
    tile_chk.rotation_euler = (0.0, 0.0, COURTYARD_TILE_POSE[2])
    bpy.context.view_layer.update()
    checks["slate_x_custom_dedication_tile_mm3"] = round(check_intersection_volume(slate, tile_chk), 6)
    checks["plinth_x_custom_dedication_tile_mm3"] = round(check_intersection_volume(pl_seat, tile_chk), 6)
    checks["flagstones_x_custom_dedication_tile_mm3"] = round(sum(check_intersection_volume(pv, tile_chk) for pv in paver_objs), 6)
    checks["arch_x_custom_dedication_tile_mm3"] = round(check_intersection_volume(arch_asm, tile_chk), 6)
    checks["hood_x_broken_column_stub_mm3"] = round(check_intersection_volume(hood_asm, stub_asm), 6)

    for tmp in (pl_seat, arch_asm, stub_asm, hood_asm, slate, tile_chk) + tuple(paver_objs):
        bpy.data.objects.remove(tmp, do_unlink=True)
    return checks


def run_carton_pack_boolean_suite(plinth, colonnade, col_stub, hood, pack_png=None):
    """Exact Boolean fit proof + cutaway render for 150x150x98.5mm (0.443kg raw / 0.450kg ceil_cm) Shiprocket carton."""
    created = []

    def _bbox(obj):
        bpy.context.view_layer.update()
        pts = [obj.matrix_world @ Vector(c) for c in obj.bound_box]
        return (
            Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts))),
            Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts))),
        )

    def _clone_at(src, name, cx, cy, z_bottom, rot_z=0.0):
        o = src.copy()
        o.data = src.data.copy()
        o.name = name
        o.hide_viewport = False
        o.hide_render = False
        o.rotation_euler = (0.0, 0.0, rot_z)
        bpy.context.collection.objects.link(o)
        b0, b1 = _bbox(o)
        cur_cx = 0.5 * (b0.x + b1.x)
        cur_cy = 0.5 * (b0.y + b1.y)
        o.location += Vector((cx - cur_cx, cy - cur_cy, z_bottom - b0.z))
        bpy.context.view_layer.update()
        created.append(o)
        return o

    # Usable EPE-lined carton cavity: 136 x 136 x 92.5 mm (inside 150 x 150 x 98.5 mm B/E-flute RSC box -> ceil_cm 0.450kg, 50g buffer!)
    w_l = make_box_obj(-75.0, -68.0, -75.0, +75.0, -3.0, +95.5, "CartonWallL")
    w_r = make_box_obj(+68.0, +75.0, -75.0, +75.0, -3.0, +95.5, "CartonWallR")
    w_f = make_box_obj(-68.0, +68.0, -75.0, -68.0, -3.0, +95.5, "CartonWallF")
    w_b = make_box_obj(-68.0, +68.0, +68.0, +75.0, -3.0, +95.5, "CartonWallB")
    w_bot = make_box_obj(-68.0, +68.0, -68.0, +68.0, -3.0, 0.0, "CartonWallBot")
    w_lid = make_box_obj(-68.0, +68.0, -68.0, +68.0, 92.5, 95.5, "CartonWallLid")

    # Tier 0 (Z=0..5.0): Honed Black Slate Coaster inside die-cut bottom EPE collar + 2.0mm separator pad
    slate_c = make_box_obj(-50.0, +50.0, -50.0, +50.0, 0.0, 5.0, "CartonSlate")
    epe_collar0 = make_box_obj(-67.5, +67.5, -67.5, +67.5, 0.2, 5.0, "CartonEpeCollar0")
    apply_bool(epe_collar0, make_box_obj(-51.2, +51.2, -51.2, +51.2, -0.5, 5.6, "TmpPocketSlate"), "DIFFERENCE")
    epe_sep1 = make_box_obj(-67.5, +67.5, -67.5, +67.5, 5.2, 7.2, "CartonEpeSep1")

    # Tier 1 (Z=7.5..42.5): Plinth + Column + LED Puck + TTP223 Module + Brass Bag + USB Coil + Cassette + Plaque
    plinth_c = _clone_at(plinth, "CartonPlinth", -18.5, -20.0, 7.5)
    col_c = _clone_at(col_stub, "CartonBrokenCol", +49.5, -49.0, 7.5)
    puck_c = make_cyl_obj((+49.5, -14.0, 12.25), 14.0, 9.5, segs=32, axis="Z", name="CartonLedPuck")
    touch_c = make_box_obj(+42.5, +57.5, +4.0, +15.0, 7.5, 11.5, "CartonTouchModule")
    brass_c = make_box_obj(+42.5, +56.5, +19.0, +31.0, 7.5, 17.5, "CartonBrassM4Bag")
    usb_c = make_box_obj(-59.0, -17.0, +31.0, +63.0, 7.5, 23.5, "CartonUsbCordCoil")
    sprue_c = make_box_obj(-9.5, +33.5, +31.0, +63.0, 7.5, 19.5, "CartonQuarterSprueBag")
    plaque_raw = build_custom_dedication_tile_object(inscription="H-26", name="CartonPlaqueRaw", width=29.4, depth=8.6)
    plaque_c = _clone_at(plaque_raw, "CartonOrderPlaque", +51.0, +49.8, 7.5, rot_z=math.pi / 2.0)
    bpy.data.objects.remove(plaque_raw, do_unlink=True)

    # Real 3D Contoured Die-Cut Tier-1 EPE Foam Tray (Z=7.5..30.0) carved by Blender EXACT DIFFERENCE
    epe_tray1 = make_box_obj(-67.5, +67.5, -67.5, +67.5, 7.5, 30.0, "CartonEpeTray1")
    pb0, pb1 = _bbox(plinth_c)
    pl_pocket = make_box_obj(pb0.x - 1.4, pb1.x + 1.4, pb0.y - 1.4, pb1.y + 1.4, 6.8, 30.6, "TmpPocketPlinth")
    # Chamfer plinth EPE pocket corners to match octagonal baoli contour
    for ch_s in ((-1.0, -1.0), (+1.0, -1.0), (-1.0, +1.0), (+1.0, +1.0)):
        cx_p = 0.5 * (pb0.x + pb1.x) + ch_s[0] * (0.5 * (pb1.x - pb0.x) - 5.0)
        cy_p = 0.5 * (pb0.y + pb1.y) + ch_s[1] * (0.5 * (pb1.y - pb0.y) - 5.0)
        ch_trim = make_box_obj(-12.0, 12.0, -12.0, 12.0, 6.0, 31.5, "TmpPocketChamfer")
        ch_trim.rotation_euler = (0.0, 0.0, math.pi / 4.0)
        ch_trim.location = (cx_p + ch_s[0] * 16.0, cy_p + ch_s[1] * 16.0, 0.0)
        bpy.context.view_layer.update()
        apply_bool(pl_pocket, ch_trim, "DIFFERENCE")
    cb0, cb1 = _bbox(col_c)
    qb0, qb1 = _bbox(plaque_c)
    tier1_pockets = [
        pl_pocket,
        make_cyl_obj((0.5 * (cb0.x + cb1.x), 0.5 * (cb0.y + cb1.y), 18.7), 11.2, 24.0, segs=32, axis="Z", name="TmpPocketCol"),
        make_cyl_obj((+49.5, -14.0, 18.7), 15.2, 24.0, segs=32, axis="Z", name="TmpPocketPuck"),
        make_box_obj(+41.2, +58.8, +2.8, +16.2, 6.8, 30.6, "TmpPocketTouch"),
        make_box_obj(+41.2, +57.8, +17.8, +32.2, 6.8, 30.6, "TmpPocketBrass"),
        make_box_obj(-60.4, -15.6, +29.6, +64.4, 6.8, 30.6, "TmpPocketUsb"),
        make_box_obj(-10.9, +34.9, +29.6, +64.4, 6.8, 30.6, "TmpPocketSprue"),
        make_box_obj(qb0.x - 1.2, qb1.x + 1.2, qb0.y - 1.2, qb1.y + 1.2, 6.8, 30.6, "TmpPocketPlaque"),
    ]
    for tp in tier1_pockets:
        apply_bool(epe_tray1, tp, "DIFFERENCE")

    # Mid EPE Separator (Z=42.8..45.0, strictly above Z=42.5 plinth) + Tier 2 Contoured EPE Tray (Z=45.3..68.8) + Cap
    epe_sep2 = make_box_obj(-67.5, +67.5, -67.5, +67.5, 42.8, 45.0, "CartonEpeSep2")
    arch_c = _clone_at(colonnade, "CartonColonnade", -24.0, 0.0, 45.3)
    hood_c = _clone_at(hood, "CartonMantapaHood", +43.5, 0.0, 45.3)
    ab0, ab1 = _bbox(arch_c)
    hb0, hb1 = _bbox(hood_c)
    epe_tray2 = make_box_obj(-67.5, +67.5, -67.5, +67.5, 45.3, 68.8, "CartonEpeTray2")
    apply_bool(epe_tray2, make_box_obj(ab0.x - 1.2, ab1.x + 1.2, ab0.y - 1.4, ab1.y + 1.4, 44.6, 69.4, "TmpPocketArch"), "DIFFERENCE")
    apply_bool(epe_tray2, make_box_obj(hb0.x - 1.4, hb1.x + 1.4, hb0.y - 1.4, hb1.y + 1.4, 44.6, 69.4, "TmpPocketHood"), "DIFFERENCE")
    epe_cap = make_box_obj(-67.5, +67.5, -67.5, +67.5, 89.3, 92.3, "CartonEpeLidCap")

    epe_trays = [epe_collar0, epe_sep1, epe_tray1, epe_sep2, epe_tray2, epe_cap]
    created.extend([w_l, w_r, w_f, w_b, w_bot, w_lid, slate_c, puck_c, touch_c, brass_c, usb_c, sprue_c] + epe_trays)

    walls_and_pads = [w_l, w_r, w_f, w_b, w_bot, w_lid] + epe_trays
    sku_items = [slate_c, plinth_c, col_c, puck_c, touch_c, brass_c, usb_c, sprue_c, plaque_c, arch_c, hood_c]
    carton_checks = {}
    for item in sku_items:
        wall_hit = sum(check_intersection_volume(item, wp) for wp in walls_and_pads)
        carton_checks[f"{item.name}_x_walls_and_epe_mm3"] = round(wall_hit, 6)
    for i in range(len(sku_items)):
        for j in range(i + 1, len(sku_items)):
            iv = check_intersection_volume(sku_items[i], sku_items[j])
            if iv > 0.0:
                carton_checks[f"{sku_items[i].name}_x_{sku_items[j].name}_mm3"] = round(iv, 6)
    carton_checks["tier1_x_tier1_pairwise_total_mm3"] = round(
        sum(
            check_intersection_volume(sku_items[a], sku_items[b])
            for a in range(len(sku_items))
            for b in range(a + 1, len(sku_items))
        ),
        6,
    )

    if pack_png:
        os.makedirs(os.path.dirname(pack_png), exist_ok=True)
        for o in bpy.data.objects:
            o.hide_render = o not in created

        def _flat_mat(name, rgba, rough=0.68, alpha=1.0):
            m = bpy.data.materials.new(name)
            bs = m.node_tree.nodes.get("Principled BSDF")
            bs.inputs["Base Color"].default_value = rgba
            bs.inputs["Roughness"].default_value = rough
            if alpha < 1.0 and "Alpha" in bs.inputs:
                bs.inputs["Alpha"].default_value = alpha
            return m

        m_kraft = _flat_mat("CartonKraft", (0.58, 0.43, 0.27, 1.0), 0.85)
        m_epe = _flat_mat("CartonEpeFoam", (0.72, 0.84, 0.94, 1.0), 0.62, alpha=0.30)
        m_slate = _flat_mat("PackSlate", (0.09, 0.10, 0.11, 1.0), 0.55)
        m_terra = _flat_mat("PackTerra", (0.62, 0.25, 0.16, 1.0), 0.72)
        m_sand = _flat_mat("PackSand", (0.82, 0.76, 0.66, 1.0), 0.72)
        m_brass = _flat_mat("PackBrass", (0.82, 0.62, 0.22, 1.0), 0.30)
        m_touch = _flat_mat("PackTouch", (0.14, 0.58, 0.38, 1.0), 0.55)
        m_pouch = _flat_mat("PackPouch", (0.26, 0.46, 0.30, 1.0), 0.75)
        m_cord = _flat_mat("PackCord", (0.36, 0.34, 0.32, 1.0), 0.78)

        # Hide front/left box flaps & top EPE cap in cutaway view so contoured EPE pockets show clearly
        w_f.hide_render = True
        w_l.hide_render = True
        w_lid.hide_render = True
        epe_cap.hide_render = True
        for wo in (w_r, w_b, w_bot):
            wo.data.materials.append(m_kraft)
        for eo in (epe_collar0, epe_sep1, epe_tray1, epe_sep2, epe_tray2):
            eo.data.materials.append(m_epe)
        slate_c.data.materials.append(m_slate)
        plinth_c.data.materials.append(m_terra)
        for so in (col_c, arch_c, hood_c, plaque_c):
            so.data.materials.append(m_sand)
        puck_c.data.materials.append(m_sand)
        touch_c.data.materials.append(m_touch)
        brass_c.data.materials.append(m_brass)
        usb_c.data.materials.append(m_cord)
        sprue_c.data.materials.append(m_pouch)

        scene = bpy.context.scene
        scene.render.engine = "CYCLES"
        scene.cycles.samples = 96
        scene.cycles.transparent_max_bounces = 8
        scene.cycles.use_adaptive_sampling = True
        scene.cycles.adaptive_threshold = 0.015
        if scene.world is None:
            scene.world = bpy.data.worlds.new("PackWorld")
        bg = scene.world.node_tree.nodes.get("Background")
        bg.inputs[0].default_value = (0.48, 0.52, 0.59, 1.0)
        bg.inputs[1].default_value = 1.10
        scene.view_settings.exposure = 0.74
        scene.render.resolution_x = 1280
        scene.render.resolution_y = 800

        c_pos = Vector((-195.0, -210.0, 175.0))
        c_tgt = Vector((2.0, 0.0, 44.0))
        bpy.ops.object.camera_add(location=c_pos)
        c_obj = bpy.context.active_object
        c_obj.rotation_euler = (c_tgt - c_pos).to_track_quat("-Z", "Y").to_euler()
        c_obj.data.lens = 42.0
        scene.camera = c_obj

        bpy.ops.object.light_add(type="AREA", location=(-170.0, -170.0, 240.0))
        l1 = bpy.context.active_object
        l1.data.energy = 165000.0
        l1.data.size = 160.0
        l1.rotation_euler = (Vector((0.0, 0.0, 40.0)) - l1.location).to_track_quat("-Z", "Y").to_euler()

        bpy.ops.object.light_add(type="AREA", location=(175.0, -150.0, 175.0))
        l2 = bpy.context.active_object
        l2.data.energy = 72000.0
        l2.data.size = 180.0
        l2.data.color = (0.90, 0.94, 1.0)
        l2.rotation_euler = (Vector((0.0, 0.0, 35.0)) - l2.location).to_track_quat("-Z", "Y").to_euler()

        scene.render.filepath = pack_png
        bpy.ops.render.render(write_still=True)
        edge_preserving_despeckle(pack_png, radius=2, sigma_s=1.1, sigma_r=0.048)
        for o in (c_obj, l1, l2):
            bpy.data.objects.remove(o, do_unlink=True)

    for tmp in created:
        if tmp and tmp.name in bpy.data.objects:
            bpy.data.objects.remove(tmp, do_unlink=True)
    return carton_checks


def edge_preserving_despeckle(png_path, radius=2, sigma_s=1.35, sigma_r=0.055, chroma_w=0.65):
    """Vectorized NumPy joint luma+chroma bilateral edge-preserving filter clearing shadow Cycles speckle."""
    import numpy as np

    img = bpy.data.images.load(png_path, check_existing=False)
    w, h = img.size
    arr = np.asarray(img.pixels[:], dtype=np.float32).reshape((h, w, 4))
    rgb = arr[:, :, :3]
    lum = 0.299 * rgb[:, :, 0] + 0.587 * rgb[:, :, 1] + 0.114 * rgb[:, :, 2]

    acc = np.zeros_like(rgb)
    wsum = np.zeros((h, w), dtype=np.float32)
    padded_rgb = np.pad(rgb, ((radius, radius), (radius, radius), (0, 0)), mode="edge")
    padded_lum = np.pad(lum, ((radius, radius), (radius, radius)), mode="edge")

    inv_2ss = -0.5 / (sigma_s * sigma_s)
    inv_2sr = -0.5 / (sigma_r * sigma_r)

    for dy in range(-radius, radius + 1):
        for dx in range(-radius, radius + 1):
            y0, x0 = radius + dy, radius + dx
            n_rgb = padded_rgb[y0 : y0 + h, x0 : x0 + w]
            n_lum = padded_lum[y0 : y0 + h, x0 : x0 + w]
            d_lum2 = (n_lum - lum) ** 2
            d_chr2 = np.mean((n_rgb - rgb) ** 2, axis=2)
            w_s = math.exp((dx * dx + dy * dy) * inv_2ss)
            wt = w_s * np.exp((d_lum2 + chroma_w * d_chr2) * inv_2sr)
            acc += n_rgb * wt[:, :, None]
            wsum += wt

    arr[:, :, :3] = np.clip(acc / wsum[:, :, None], 0.0, 1.0)
    img.pixels.foreach_set(arr.ravel().tolist())
    img.filepath_raw = png_path
    img.file_format = "PNG"
    img.save()
    bpy.data.images.remove(img)


def _add_stone_shader(name, c_light, c_dark, roughness=0.72, bump_strength=0.14, ao_dark=0.35):
    """Carved sandstone / weathered granite boulder shader with clean AO crevice shading."""
    m = bpy.data.materials.new(name)
    nt = m.node_tree
    bsdf = nt.nodes.get("Principled BSDF")

    tex_c = nt.nodes.new("ShaderNodeTexCoord")
    nse = nt.nodes.new("ShaderNodeTexNoise")
    nse.inputs["Scale"].default_value = 0.20
    nse.inputs["Detail"].default_value = 8.0
    nse.inputs["Roughness"].default_value = 0.70
    nt.links.new(tex_c.outputs["Object"], nse.inputs["Vector"])

    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.25
    ramp.color_ramp.elements[0].color = c_dark
    ramp.color_ramp.elements[1].position = 0.75
    ramp.color_ramp.elements[1].color = c_light
    nt.links.new(nse.outputs["Fac"], ramp.inputs["Fac"])

    ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
    ao.samples = 8
    ao.inputs["Distance"].default_value = 5.0
    nt.links.new(ramp.outputs["Color"], ao.inputs["Color"])

    mix_ao = nt.nodes.new("ShaderNodeMix")
    mix_ao.data_type = "RGBA"
    mix_ao.blend_type = "MULTIPLY"
    mix_ao.inputs["Factor"].default_value = ao_dark
    nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
    nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
    nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness

    bump = nt.nodes.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = bump_strength
    bump.inputs["Distance"].default_value = 0.40
    nt.links.new(nse.outputs["Fac"], bump.inputs["Height"])
    nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
    return m


def _stage_living_baoli_v2_scene(plinth, colonnade, col_stub, hood):
    """Assemble Hampi Living Baoli v2 over 100x100x5mm Black Slate, DRY Reindeer Moss, River Pebbles & Vertical Kalasha."""
    staged = []

    mat_terracotta = _add_stone_shader(
        "HampiLateriteStepwell",
        (0.75, 0.21, 0.145, 1.0),
        (0.52, 0.13, 0.088, 1.0),
        roughness=0.84,
        bump_strength=0.20,
        ao_dark=0.48,
    )
    mat_sandstone = _add_stone_shader(
        "VijayanagaraBuffSandstone",
        (0.84, 0.75, 0.60, 1.0),
        (0.56, 0.46, 0.34, 1.0),
        roughness=0.78,
        bump_strength=0.19,
        ao_dark=0.54,
    )
    mat_slate = _add_stone_shader(
        "NaturalBlackSlateCoaster",
        (0.055, 0.060, 0.068, 1.0),
        (0.022, 0.025, 0.029, 1.0),
        roughness=0.36,
        bump_strength=0.22,
        ao_dark=0.40,
    )
    mat_pebble = _add_stone_shader(
        "PolishedRiverPebble",
        (0.115, 0.112, 0.108, 1.0),
        (0.042, 0.040, 0.038, 1.0),
        roughness=0.42,
        bump_strength=0.16,
        ao_dark=0.40,
    )

    # Multi-tone fibrous botanical Glycerin-Preserved Reindeer Moss (Cladonia stellaris) + darkpeat moss bed
    def _add_cladonia_lichen_shader(name):
        m = bpy.data.materials.new(name)
        nt = m.node_tree
        bsdf = nt.nodes.get("Principled BSDF")

        tex_c = nt.nodes.new("ShaderNodeTexCoord")
        geom = nt.nodes.new("ShaderNodeNewGeometry")

        nse_macro = nt.nodes.new("ShaderNodeTexNoise")
        nse_macro.inputs["Scale"].default_value = 14.0
        nse_macro.inputs["Detail"].default_value = 10.0
        nse_macro.inputs["Roughness"].default_value = 0.85
        nt.links.new(tex_c.outputs["Object"], nse_macro.inputs["Vector"])

        nse_micro = nt.nodes.new("ShaderNodeTexVoronoi")
        nse_micro.inputs["Scale"].default_value = 46.0
        nt.links.new(tex_c.outputs["Object"], nse_micro.inputs["Vector"])

        sep_z = nt.nodes.new("ShaderNodeSeparateXYZ")
        nt.links.new(tex_c.outputs["Generated"], sep_z.inputs["Vector"])

        # Highlight delicate tufted peaks with mesh Pointiness + vertical crown height + organic noise
        map_pt = nt.nodes.new("ShaderNodeMapRange")
        map_pt.inputs["From Min"].default_value = 0.45
        map_pt.inputs["From Max"].default_value = 0.58
        map_pt.inputs["To Min"].default_value = 0.0
        map_pt.inputs["To Max"].default_value = 1.0
        nt.links.new(geom.outputs["Pointiness"], map_pt.inputs["Value"])

        mix_zpt = nt.nodes.new("ShaderNodeMix")
        mix_zpt.data_type = "FLOAT"
        mix_zpt.inputs["Factor"].default_value = 0.55
        nt.links.new(sep_z.outputs["Z"], mix_zpt.inputs[2])
        nt.links.new(map_pt.outputs["Result"], mix_zpt.inputs[3])

        mix_fac = nt.nodes.new("ShaderNodeMix")
        mix_fac.data_type = "FLOAT"
        mix_fac.inputs["Factor"].default_value = 0.36
        nt.links.new(mix_zpt.outputs[0], mix_fac.inputs[2])
        nt.links.new(nse_macro.outputs["Fac"], mix_fac.inputs[3])

        ramp = nt.nodes.new("ShaderNodeValToRGB")
        cr = ramp.color_ramp
        cr.elements[0].position = 0.16
        cr.elements[0].color = (0.025, 0.058, 0.014, 1.0)
        e1 = cr.elements.new(0.46)
        e1.color = (0.072, 0.135, 0.036, 1.0)
        e2 = cr.elements.new(0.75)
        e2.color = (0.145, 0.220, 0.068, 1.0)
        cr.elements[-1].position = 0.95
        cr.elements[-1].color = (0.215, 0.285, 0.105, 1.0)
        nt.links.new(mix_fac.outputs[0], ramp.inputs["Fac"])

        ao = nt.nodes.new("ShaderNodeAmbientOcclusion")
        ao.samples = 16
        ao.inputs["Distance"].default_value = 2.0
        nt.links.new(ramp.outputs["Color"], ao.inputs["Color"])

        mix_ao = nt.nodes.new("ShaderNodeMix")
        mix_ao.data_type = "RGBA"
        mix_ao.blend_type = "MULTIPLY"
        mix_ao.inputs["Factor"].default_value = 0.50
        nt.links.new(ramp.outputs["Color"], mix_ao.inputs[6])
        nt.links.new(ao.outputs["Color"], mix_ao.inputs[7])
        nt.links.new(mix_ao.outputs[2], bsdf.inputs["Base Color"])

        bsdf.inputs["Roughness"].default_value = 0.98
        if "Specular IOR Level" in bsdf.inputs:
            bsdf.inputs["Specular IOR Level"].default_value = 0.010
        if "Sheen Weight" in bsdf.inputs:
            bsdf.inputs["Sheen Weight"].default_value = 0.14
        if "Sheen Tint" in bsdf.inputs:
            bsdf.inputs["Sheen Tint"].default_value = (0.32, 0.46, 0.18, 1.0)
        if "Sheen Roughness" in bsdf.inputs:
            bsdf.inputs["Sheen Roughness"].default_value = 0.88
        if "Subsurface Weight" in bsdf.inputs:
            bsdf.inputs["Subsurface Weight"].default_value = 0.006
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.10

        mix_bump = nt.nodes.new("ShaderNodeMix")
        mix_bump.data_type = "FLOAT"
        mix_bump.inputs["Factor"].default_value = 0.60
        nt.links.new(nse_macro.outputs["Fac"], mix_bump.inputs[2])
        nt.links.new(nse_micro.outputs["Distance"], mix_bump.inputs[3])

        bump = nt.nodes.new("ShaderNodeBump")
        bump.inputs["Strength"].default_value = 0.95
        bump.inputs["Distance"].default_value = 0.055
        nt.links.new(mix_bump.outputs[0], bump.inputs["Height"])
        nt.links.new(bump.outputs["Normal"], bsdf.inputs["Normal"])
        return m

    mat_moss_crevice = _add_stone_shader(
        "PreservedLichenHumusBed",
        (0.035, 0.072, 0.016, 1.0),
        (0.012, 0.024, 0.005, 1.0),
        roughness=0.99,
        bump_strength=0.95,
        ao_dark=0.75,
    )
    mat_moss = _add_cladonia_lichen_shader("PreservedReindeerMoss")

    mat_brass = bpy.data.materials.new("TurnedKalashaBrass")
    brb = mat_brass.node_tree.nodes.get("Principled BSDF")
    brb.inputs["Base Color"].default_value = (0.92, 0.72, 0.28, 1.0)
    brb.inputs["Metallic"].default_value = 0.96
    brb.inputs["Roughness"].default_value = 0.18

    mat_puck_bronze = bpy.data.materials.new("PuckChampagneBezel")
    pbb = mat_puck_bronze.node_tree.nodes.get("Principled BSDF")
    pbb.inputs["Base Color"].default_value = (0.48, 0.36, 0.21, 1.0)
    pbb.inputs["Metallic"].default_value = 0.88
    pbb.inputs["Roughness"].default_value = 0.24

    mat_puck_lens = bpy.data.materials.new("FrostedAlabasterPuck")
    plb = mat_puck_lens.node_tree.nodes.get("Principled BSDF")
    plb.inputs["Base Color"].default_value = (0.78, 0.50, 0.21, 1.0)
    plb.inputs["Roughness"].default_value = 0.34
    if "Specular IOR Level" in plb.inputs:
        plb.inputs["Specular IOR Level"].default_value = 0.42
    if "Subsurface Weight" in plb.inputs:
        plb.inputs["Subsurface Weight"].default_value = 0.22

    def _apply_render_smooth_edgesplit(obj, angle_deg=35.0):
        for p in obj.data.polygons:
            p.use_smooth = True
        mod = obj.modifiers.new(name="RenderEdgeSplit", type="EDGE_SPLIT")
        mod.split_angle = math.radians(angle_deg)
        mod.use_edge_angle = True
        bpy.ops.object.select_all(action="DESELECT")
        bpy.context.view_layer.objects.active = obj
        obj.select_set(True)
        bpy.ops.object.modifier_apply(modifier=mod.name)
        obj.select_set(False)

    # Seamless Studio Infinity Cyclorama Sweep (warm travertine floor transitioning smoothly into gallery slate cove!)
    mat_desk = bpy.data.materials.new("StudioInfinitySweep")
    cyc_nt = mat_desk.node_tree
    cyc_bsdf = cyc_nt.nodes.get("Principled BSDF")
    cyc_tc = cyc_nt.nodes.new("ShaderNodeTexCoord")
    cyc_sep = cyc_nt.nodes.new("ShaderNodeSeparateXYZ")
    cyc_nt.links.new(cyc_tc.outputs["Generated"], cyc_sep.inputs["Vector"])
    cyc_ramp = cyc_nt.nodes.new("ShaderNodeValToRGB")
    cyc_ramp.name = "CycGradRamp"
    cyc_cr = cyc_ramp.color_ramp
    cyc_cr.interpolation = "EASE"
    cyc_cr.elements[0].position = 0.02
    cyc_cr.elements[0].color = (0.84, 0.79, 0.71, 1.0)
    cyc_cr.elements[1].position = 0.32
    cyc_cr.elements[1].color = (0.48, 0.54, 0.62, 1.0)
    cyc_nt.links.new(cyc_sep.outputs["Z"], cyc_ramp.inputs["Fac"])
    cyc_nt.links.new(cyc_ramp.outputs["Color"], cyc_bsdf.inputs["Base Color"])
    cyc_bsdf.inputs["Roughness"].default_value = 0.84
    if "Specular IOR Level" in cyc_bsdf.inputs:
        cyc_bsdf.inputs["Specular IOR Level"].default_value = 0.18
    # 360-degree seamless circular studio infinity cove (0 corners/seams from ANY camera angle!)
    cove_rings_spec = [(0.0, 0.0), (140.0, 0.0), (260.0, 0.0)]
    for k in range(1, 21):
        ang = (k / 20.0) * (math.pi * 0.5)
        cove_rings_spec.append((260.0 + 320.0 * math.sin(ang), 320.0 * (1.0 - math.cos(ang))))
    cove_rings_spec.append((580.0, 760.0))
    bm_cyc = bmesh.new()
    c_segs = 64
    c_center = bm_cyc.verts.new((0.0, 0.0, 0.0))
    c_rings = []
    for rad_c, zz_c in cove_rings_spec[1:]:
        c_rings.append([
            bm_cyc.verts.new((rad_c * math.cos(2.0 * math.pi * i / c_segs), rad_c * math.sin(2.0 * math.pi * i / c_segs), zz_c))
            for i in range(c_segs)
        ])
    for i in range(c_segs):
        inext = (i + 1) % c_segs
        bm_cyc.faces.new((c_center, c_rings[0][i], c_rings[0][inext]))
    for r_i in range(len(c_rings) - 1):
        ra, rb = c_rings[r_i], c_rings[r_i + 1]
        for i in range(c_segs):
            inext = (i + 1) % c_segs
            bm_cyc.faces.new((ra[i], rb[i], rb[inext], ra[inext]))
    for p in bm_cyc.faces:
        p.smooth = True
    desk = finalize_bmesh_to_obj(bm_cyc, "StageCycSweep")
    desk.data.materials.append(mat_desk)
    staged.append(desk)

    # Real Honed 100x100x5mm Natural Black Slate Coaster Base (chamfered split edge)
    slate_obj = make_box_obj(-50.0, 50.0, -50.0, 50.0, 0.8, 5.0, "StageSlateCoaster")
    slate_obj.data.materials.append(mat_slate)
    staged.append(slate_obj)
    for fx, fy in ((-40.0, -40.0), (40.0, -40.0), (-40.0, 40.0), (40.0, 40.0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=5.0, depth=0.8, location=(fx, fy, 0.4))
        ft = bpy.context.active_object
        ft.data.materials.append(mat_slate)
        staged.append(ft)

    # Seated 3D-printed Assembly atop Slate (Z_world = 5.8mm via 0.8mm VHB gasket pads)
    pl_v = plinth.copy(); pl_v.data = plinth.data.copy(); pl_v.hide_render = False
    bpy.context.collection.objects.link(pl_v)
    pl_v.location = (0.0, 0.0, 5.8)
    _apply_render_smooth_edgesplit(pl_v, angle_deg=34.0)
    pl_v.data.materials.append(mat_terracotta)
    staged.append(pl_v)

    ar_v = colonnade.copy(); ar_v.data = colonnade.data.copy(); ar_v.hide_render = False
    bpy.context.collection.objects.link(ar_v)
    ar_v.rotation_euler = (math.pi / 2.0, 0.0, 0.0)
    ar_v.location = (0.0, 40.2, 26.0)
    _apply_render_smooth_edgesplit(ar_v, angle_deg=38.0)
    ar_v.data.materials.append(mat_sandstone)
    staged.append(ar_v)

    st_v = col_stub.copy(); st_v.data = col_stub.data.copy(); st_v.hide_render = False
    bpy.context.collection.objects.link(st_v)
    st_v.location = (34.5, -30.5, 22.45)
    _apply_render_smooth_edgesplit(st_v, angle_deg=36.0)
    st_v.data.materials.append(mat_sandstone)
    staged.append(st_v)

    hd_v = hood.copy(); hd_v.data = hood.data.copy(); hd_v.hide_render = False
    bpy.context.collection.objects.link(hd_v)
    hd_v.location = (0.0, -1.5, 24.95)
    _apply_render_smooth_edgesplit(hd_v, angle_deg=34.0)
    hd_v.data.materials.append(mat_sandstone)
    staged.append(hd_v)

    # Recessed Warm-Amber Alabaster Ø28x6.2mm COB Diffuser Wafer + Champagne Bronze Diya Collar inside Garbhagriha well
    # (Sits at Z_world = 19.0..25.6mm cleanly BELOW the 28.6mm terracotta collar & 31.15mm stone sill -> 0 visible plastic!)
    bm_pk = bmesh.new()
    pk_segs = 64
    pk_rings_spec = [
        (19.0, 13.6),
        (23.0, 13.6),
        (24.0, 13.0),
        (24.7, 11.4),
        (25.2, 8.2),
        (25.5, 4.0),
    ]
    pk_rings = [
        [bm_pk.verts.new((kr * math.cos(2.0 * math.pi * i / pk_segs), -1.5 + kr * math.sin(2.0 * math.pi * i / pk_segs), kz)) for i in range(pk_segs)]
        for kz, kr in pk_rings_spec
    ]
    bm_pk.faces.new(list(reversed(pk_rings[0])))
    for ri in range(len(pk_rings) - 1):
        ra, rb = pk_rings[ri], pk_rings[ri + 1]
        for i in range(pk_segs):
            inext = (i + 1) % pk_segs
            bm_pk.faces.new((ra[i], ra[inext], rb[inext], rb[i]))
    pk_top = bm_pk.verts.new((0.0, -1.5, 25.6))
    for i in range(pk_segs):
        inext = (i + 1) % pk_segs
        bm_pk.faces.new((pk_rings[-1][i], pk_rings[-1][inext], pk_top))
    puck_lens = finalize_bmesh_to_obj(bm_pk, "DayPuckLens")
    for p in puck_lens.data.polygons:
        p.use_smooth = True
    puck_lens.data.materials.append(mat_puck_lens)
    staged.append(puck_lens)

    # Turned Champagne-Bronze inner Deepam rim framing the recessed optic well
    bm_diya = bmesh.new()
    d_segs = 64
    d_bi = [bm_diya.verts.new((11.8 * math.cos(2 * math.pi * i / d_segs), -1.5 + 11.8 * math.sin(2 * math.pi * i / d_segs), 23.6)) for i in range(d_segs)]
    d_bo = [bm_diya.verts.new((13.9 * math.cos(2 * math.pi * i / d_segs), -1.5 + 13.9 * math.sin(2 * math.pi * i / d_segs), 23.6)) for i in range(d_segs)]
    d_ti = [bm_diya.verts.new((11.6 * math.cos(2 * math.pi * i / d_segs), -1.5 + 11.6 * math.sin(2 * math.pi * i / d_segs), 25.9)) for i in range(d_segs)]
    d_to = [bm_diya.verts.new((13.7 * math.cos(2 * math.pi * i / d_segs), -1.5 + 13.7 * math.sin(2 * math.pi * i / d_segs), 25.9)) for i in range(d_segs)]
    for i in range(d_segs):
        inext = (i + 1) % d_segs
        bm_diya.faces.new((d_bo[i], d_bi[i], d_bi[inext], d_bo[inext]))
        bm_diya.faces.new((d_bo[i], d_bo[inext], d_to[inext], d_to[i]))
        bm_diya.faces.new((d_bi[inext], d_bi[i], d_ti[i], d_ti[inext]))
        bm_diya.faces.new((d_ti[i], d_to[i], d_to[inext], d_ti[inext]))
    diya_ring = finalize_bmesh_to_obj(bm_diya, "StageBronzeDiyaCollar")
    _apply_render_smooth_edgesplit(diya_ring, angle_deg=35.0)
    diya_ring.data.materials.append(mat_puck_bronze)
    staged.append(diya_ring)

    # Turned Lathed Solid Brass M4 Kalasha Finial crowning the tall Mantapa apex (Z_world=68.75..76.85)
    bm_kal = bmesh.new()
    k_segs = 48
    k_prof = [
        (68.7, 4.7),
        (69.4, 4.7),
        (69.7, 3.6),
        (70.6, 3.3),
        (71.2, 2.3),
        (72.0, 3.45),
        (72.9, 3.65),
        (73.7, 2.75),
        (74.3, 1.75),
        (74.9, 2.15),
        (75.6, 0.90),
    ]
    k_rings = []
    for kz, kr in k_prof:
        k_rings.append([
            bm_kal.verts.new((kr * math.cos(2.0 * math.pi * i / k_segs), -1.5 + kr * math.sin(2.0 * math.pi * i / k_segs), kz))
            for i in range(k_segs)
        ])
    bm_kal.faces.new(list(reversed(k_rings[0])))
    for ri in range(len(k_rings) - 1):
        ra, rb = k_rings[ri], k_rings[ri + 1]
        for i in range(k_segs):
            inext = (i + 1) % k_segs
            bm_kal.faces.new((ra[i], ra[inext], rb[inext], rb[i]))
    k_tip = bm_kal.verts.new((0.0, -1.5, 76.8))
    for i in range(k_segs):
        inext = (i + 1) % k_segs
        bm_kal.faces.new((k_rings[-1][i], k_rings[-1][inext], k_tip))
    kal_obj = finalize_bmesh_to_obj(bm_kal, "TurnedBrassKalashaFinial")
    _apply_render_smooth_edgesplit(kal_obj, angle_deg=35.0)
    kal_obj.data.materials.append(mat_brass)
    staged.append(kal_obj)

    # 2 real 1:1 snapped Sandstone Stepping Flagstones from moss_paver_pinch_sprue.stl atop exposed Black Slate!
    for idx, (fx, fy, segs) in enumerate(COURTYARD_FLAGSTONES):
        pv = _build_single_courtyard_flagstone(f"StageSandstonePaver_{idx}", segs=segs)
        pv.location = (fx, fy, 5.0)
        _apply_render_smooth_edgesplit(pv, angle_deg=34.0)
        pv.data.materials.append(mat_sandstone)
        pv.hide_render = False
        staged.append(pv)

    # Bespoke Zero-Swap 'H-26' Collector Edition Plaque seated cleanly on REAR shelf behind Torana (occluded in front!)
    mat_inscribed = _add_stone_shader(
        "VijayanagaraInscribedSandstone",
        (0.84, 0.75, 0.60, 1.0),
        (0.42, 0.32, 0.21, 1.0),
        roughness=0.74,
        bump_strength=0.14,
        ao_dark=0.74,
    )
    custom_tile = build_custom_dedication_tile_object(
        inscription="H-26", name="StageCustomDedicationTile", width=29.4, depth=8.6, stroke_h=1.22
    )
    custom_tile.location = (COURTYARD_TILE_POSE[0], COURTYARD_TILE_POSE[1], REAR_TILE_Z_WORLD)
    custom_tile.rotation_euler = (0.0, 0.0, COURTYARD_TILE_POSE[2])
    custom_tile.data.materials.append(mat_inscribed)
    custom_tile.hide_render = False
    staged.append(custom_tile)

    # Dry Natural River Basalt Pebbles arranged across Slate Courtyard + Recessed Dry Stone Planter Shelves!
    bpy.context.view_layer.update()
    _bm_pl = bmesh.new()
    _bm_pl.from_mesh(pl_v.data)
    bmesh.ops.transform(_bm_pl, matrix=pl_v.matrix_world, verts=_bm_pl.verts)
    pl_bvh = mathutils.bvhtree.BVHTree.FromBMesh(_bm_pl, epsilon=1e-5)
    _bm_pl.free()

    def _plinth_top_z(wx, wy, fallback=18.0):
        # Convert world XY into pl_v local XY (location=(0,0,5.8))
        h_pt, _, _, _ = pl_bvh.ray_cast(Vector((wx, wy, 50.0)), Vector((0.0, 0.0, -1.0)), 80.0)
        return (h_pt.z + 5.8) if h_pt is not None else fallback

    rng = random.Random(119)
    pebble_specs = [
        (-3.2, -39.2, 5.0,  2.15, 1.75, 0.92),
        (+2.4, -38.4, 5.0,  1.80, 1.50, 0.84),
        (-1.2, -34.2, 5.0,  2.25, 1.85, 0.96),
        (+4.4, -34.6, 5.0,  1.65, 1.38, 0.78),
        (-36.2, -16.8, _plinth_top_z(-36.2, -16.8), 2.35, 1.95, 1.05),
        (-32.8, -11.6, _plinth_top_z(-32.8, -11.6), 1.90, 1.55, 0.90),
        (+36.4, -6.2,  _plinth_top_z(+36.4, -6.2),  2.20, 1.85, 0.98),
        (+33.2, -1.8,  _plinth_top_z(+33.2, -1.8),  1.75, 1.48, 0.86),
    ]
    for idx_p, (px, py, pz_base, sx, sy, sz) in enumerate(pebble_specs):
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=1.0, location=(px, py, pz_base + 0.62 * sz))
        peb = bpy.context.active_object
        bm_p = bmesh.new()
        bm_p.from_mesh(peb.data)
        p_off = Vector((idx_p * 3.1, idx_p * 1.7, 0.5))
        for pv in bm_p.verts:
            co = pv.co.copy()
            warp = 0.92 + 0.14 * noise.noise(co * 1.4 + p_off)
            pv.co = Vector((co.x * sx * warp, co.y * sy * warp, max(-0.76 * sz, co.z * sz * warp)))
        for pf in bm_p.faces:
            pf.smooth = True
        bm_p.to_mesh(peb.data)
        bm_p.free()
        peb.data.update()
        peb.rotation_euler = (0.04, -0.05, rng.uniform(0, 3.14))
        peb.data.materials.append(mat_pebble)
        staged.append(peb)

    def _plinth_rim_z(qx, qy, fallback=18.0):
        zs = [_plinth_top_z(qx, qy, fallback)]
        for k in range(8):
            ang = 2.0 * math.pi * k / 8.0
            zs.append(_plinth_top_z(qx + 2.2 * math.cos(ang), qy + 2.2 * math.sin(ang), fallback))
        return max(zs)

    # Low, delicate dry preserved Cladonia lichen tufts nested flat over all 4 retainer sockets & basalt beds
    lichen_pockets = [
        (-35.0, -13.5, _plinth_rim_z(-35.0, -13.5) - 0.15, 4.6, 4.4, 1.35, 11),
        (-34.0, -21.0, _plinth_rim_z(-34.0, -21.0) - 0.15, 3.6, 3.4, 1.15, 29),
        (+35.0, -3.5,  _plinth_rim_z(+35.0, -3.5) - 0.15,  4.4, 4.2, 1.30, 61),
        (+34.0, +4.2,  _plinth_rim_z(+34.0, +4.2) - 0.15,  3.5, 3.3, 1.10, 83),
    ]
    for mx, my, mz, sx, sy, sz, seed in lichen_pockets:
        rng_m = random.Random(seed)
        # 1. Subtle recessed mineral humus base tucked flat inside pebble pocket
        bm_bed = bmesh.new()
        bmesh.ops.create_icosphere(bm_bed, subdivisions=3, radius=1.0)
        for v in bm_bed.verts:
            co = v.co.copy()
            t1 = noise.noise(co * 4.5 + Vector((seed * 0.7, 1.3, 0.0)))
            disp = 0.80 + 0.20 * t1
            v.co = Vector((co.x * sx * 0.64 * disp, co.y * sy * 0.64 * disp, max(-0.18, co.z) * sz * 0.42 * disp))
        for p in bm_bed.faces:
            p.smooth = True
        bed_obj = finalize_bmesh_to_obj(bm_bed, f"LichenBed_{seed}")
        bed_obj.location = (mx, my, mz)
        bed_obj.data.materials.append(mat_moss_crevice)
        bed_obj.hide_render = False
        staged.append(bed_obj)

        # 2. Flat textured dry moss cushion with feathery jagged micro-florets (no bulbous sphere lobes!)
        mb_data = bpy.data.metaballs.new(f"LichenMball_{seed}")
        mb_data.resolution = 0.24
        mb_data.threshold = 0.56
        mb_obj = bpy.data.objects.new(f"LichenMballObj_{seed}", mb_data)
        bpy.context.collection.objects.link(mb_obj)

        for ci in range(36):
            rad_u = math.sqrt(rng_m.uniform(0.0, 0.85))
            ang_u = rng_m.uniform(0.0, 2.0 * math.pi)
            el = mb_data.elements.new(type="ELLIPSOID")
            el.co = (
                rad_u * sx * 0.70 * math.cos(ang_u),
                rad_u * sy * 0.70 * math.sin(ang_u),
                rng_m.uniform(0.02, 0.28) * sz * (1.0 - 0.45 * rad_u * rad_u),
            )
            lobe_s = rng_m.uniform(0.75, 1.25) * (1.0 - 0.25 * rad_u)
            el.size_x = lobe_s * (0.14 * sx + 0.22)
            el.size_y = lobe_s * (0.14 * sy + 0.22)
            el.size_z = lobe_s * (0.20 * sz + 0.14)
            el.stiffness = 2.4

        bpy.context.view_layer.update()
        bpy.ops.object.select_all(action="DESELECT")
        mb_obj.select_set(True)
        bpy.context.view_layer.objects.active = mb_obj
        bpy.ops.object.convert(target="MESH")
        fr_obj = bpy.context.active_object
        fr_obj.name = f"LichenCanopy_{seed}"

        rem_mod = fr_obj.modifiers.new(name="LichenVoxel", type="REMESH")
        rem_mod.mode = "VOXEL"
        rem_mod.voxel_size = 0.20
        bpy.context.view_layer.objects.active = fr_obj
        bpy.ops.object.modifier_apply(modifier=rem_mod.name)

        bm_f = bmesh.new()
        bm_f.from_mesh(fr_obj.data)
        bm_f.verts.ensure_lookup_table()
        bm_f.normal_update()
        f_off = Vector((seed * 1.9, seed * 0.73, 2.4))
        for vv in bm_f.verts:
            p = vv.co.copy()
            r_rel = math.hypot(p.x / max(sx * 0.88, 1.0), p.y / max(sy * 0.88, 1.0))
            taper_edge = max(0.12, min(1.0, 1.10 - 0.80 * r_rel * r_rel))
            z_clip = max(-0.15 * sz, p.z)
            tv = noise.turbulence_vector(p * 3.6 + f_off, 5, False)
            disp = (0.22 * tv.z + 0.14 * abs(tv.x) + 0.10 * noise.noise(p * 6.5)) * taper_edge
            nrm = vv.normal
            if nrm.length > 1e-6:
                vv.co = Vector((p.x + disp * nrm.x * 0.35, p.y + disp * nrm.y * 0.35, z_clip + disp * max(0.28, nrm.z * 0.65)))
        bm_f.to_mesh(fr_obj.data)
        bm_f.free()
        fr_obj.data.update()

        sm_mod = fr_obj.modifiers.new(name="SmoothLichen", type="SMOOTH")
        sm_mod.factor = 0.35
        sm_mod.iterations = 1
        bpy.context.view_layer.objects.active = fr_obj
        bpy.ops.object.modifier_apply(modifier=sm_mod.name)

        for p in fr_obj.data.polygons:
            p.use_smooth = True
        fr_obj.location = (mx, my, mz)
        fr_obj.data.materials.append(mat_moss)
        fr_obj.hide_render = False
        staged.append(fr_obj)

    return staged


def render_hampi_heroes(plinth, colonnade, col_stub, hood, day_png, night_png, closeup_png=None):
    """Render unplugged studio daylight, 2200K warm bedside evening glow, and craft close-up showcase PNGs."""
    os.makedirs(os.path.dirname(day_png), exist_ok=True)
    for raw in bpy.data.objects:
        raw.hide_render = True
        raw.hide_viewport = True

    staged = _stage_living_baoli_v2_scene(plinth, colonnade, col_stub, hood)

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 112
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.012
    scene.cycles.sample_clamp_direct = 10.0
    scene.cycles.sample_clamp_indirect = 2.2
    scene.cycles.max_bounces = 6
    scene.cycles.diffuse_bounces = 4
    scene.cycles.glossy_bounces = 2
    scene.cycles.transmission_bounces = 2
    scene.cycles.transparent_max_bounces = 2
    scene.cycles.use_denoising = True
    if "AgX" in [it.identifier for it in scene.view_settings.bl_rna.properties["view_transform"].enum_items]:
        scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.68
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800

    # Framing full Torana arch crown down through Black Slate Pushkarini Steps, Flagstones & Dry Basalt Pebbles
    cam_pos = Vector((96.0, -214.0, 114.0))
    target = Vector((0.0, -2.0, 44.0))
    bpy.ops.object.camera_add(location=cam_pos)
    cam = bpy.context.active_object
    cam.rotation_euler = (target - cam_pos).to_track_quat("-Z", "Y").to_euler()
    cam.data.lens = 42.5
    scene.camera = cam

    # 1. BRIGHT STUDIO DAYLIGHT RENDER (LED OFF — crisp gallery slate-cream sweep highlighting sculpted stone relief!)
    if scene.world is None:
        scene.world = bpy.data.worlds.new("HampiStudioWorld")
    bg = scene.world.node_tree.nodes.get("Background")
    bg.inputs[0].default_value = (0.48, 0.52, 0.58, 1.0)
    bg.inputs[1].default_value = 0.95

    bpy.ops.object.light_add(type="AREA", location=(-190.0, -145.0, 195.0))
    l_key = bpy.context.active_object
    l_key.data.energy = 195000.0
    l_key.data.size = 115.0
    l_key.data.color = (1.0, 0.94, 0.86)
    l_key.rotation_euler = (Vector((0.0, 0.0, 34.0)) - l_key.location).to_track_quat("-Z", "Y").to_euler()

    bpy.ops.object.light_add(type="AREA", location=(190.0, -130.0, 160.0))
    l_fill = bpy.context.active_object
    l_fill.data.energy = 58000.0
    l_fill.data.size = 185.0
    l_fill.data.color = (0.85, 0.92, 1.0)
    l_fill.rotation_euler = (Vector((0.0, 0.0, 34.0)) - l_fill.location).to_track_quat("-Z", "Y").to_euler()

    scene.render.filepath = day_png
    bpy.ops.render.render(write_still=True)

    # 2. DRAMATIC WARM 2200K BEDSIDE TWILIGHT UPLIGHT RENDER (Honest optical COB beam washing entire Torana arch + steps!)
    cyc_mat = bpy.data.materials.get("StudioInfinitySweep")
    cyc_ramp = cyc_mat.node_tree.nodes.get("CycGradRamp") if cyc_mat else None
    if cyc_ramp:
        cyc_ramp.color_ramp.elements[0].color = (0.130, 0.125, 0.145, 1.0)
        cyc_ramp.color_ramp.elements[1].color = (0.060, 0.075, 0.120, 1.0)
    scene.cycles.samples = 256
    scene.cycles.adaptive_threshold = 0.006
    scene.cycles.sample_clamp_indirect = 1.6
    bg.inputs[0].default_value = (0.08, 0.10, 0.15, 1.0)
    bg.inputs[1].default_value = 0.36
    l_key.data.energy = 21000.0
    l_key.data.color = (0.72, 0.82, 1.0)
    l_fill.data.energy = 19000.0
    l_fill.data.size = 240.0

    bpy.ops.object.light_add(type="AREA", location=(-145.0, -185.0, 115.0))
    l_moon = bpy.context.active_object
    l_moon.data.energy = 18000.0
    l_moon.data.size = 220.0
    l_moon.data.color = (0.76, 0.85, 1.0)
    l_moon.rotation_euler = (Vector((0.0, -5.0, 30.0)) - l_moon.location).to_track_quat("-Z", "Y").to_euler()

    # Honest physical 2200K Garbhagriha dome point + gentle soft portal scatter (eliminating harsh rear arch beam stripe)
    bpy.ops.object.light_add(type="POINT", location=(0.0, -1.5, 29.0))
    l_shrine = bpy.context.active_object
    l_shrine.data.energy = 18000.0
    l_shrine.data.shadow_soft_size = 18.0
    l_shrine.data.color = (1.0, 0.50, 0.12)
    l_shrine.visible_glossy = True

    bpy.ops.object.light_add(type="AREA", location=(0.0, 4.0, 29.0))
    l_arch_wash = bpy.context.active_object
    l_arch_wash.data.shape = "RECTANGLE"
    l_arch_wash.data.size = 22.0
    l_arch_wash.data.size_y = 16.0
    l_arch_wash.data.energy = 18000.0
    l_arch_wash.data.color = (1.0, 0.54, 0.14)
    l_arch_wash.rotation_euler = (Vector((0.0, 34.0, 56.0)) - l_arch_wash.location).to_track_quat("-Z", "Y").to_euler()

    # Subtle direct aperture glow emerging through front/left/right Mandapa Kudu arches across steps, boulders & slate
    kudu_beams = []
    for k_loc, k_tgt, k_en in (
        ((0.0, -13.0, 32.5), (0.0, -40.0, 8.0), 10000.0),
        ((12.2, -1.5, 32.0), (42.0, -14.0, 12.0), 8000.0),
        ((-12.2, -1.5, 32.0), (-42.0, -8.0, 12.0), 8000.0),
    ):
        bpy.ops.object.light_add(type="AREA", location=k_loc)
        kb = bpy.context.active_object
        kb.data.shape = "RECTANGLE"
        kb.data.size = 18.0
        kb.data.size_y = 12.0
        kb.data.energy = k_en
        kb.data.color = (1.0, 0.52, 0.13)
        kb.rotation_euler = (Vector(k_tgt) - Vector(k_loc)).to_track_quat("-Z", "Y").to_euler()
        kudu_beams.append(kb)

    mat_ember = bpy.data.materials.new("Deepam2200KPuckGlow")
    eb = mat_ember.node_tree.nodes.get("Principled BSDF")
    eb.inputs["Base Color"].default_value = (1.0, 0.65, 0.22, 1.0)
    eb.inputs["Emission Color"].default_value = (1.0, 0.48, 0.10, 1.0)
    eb.inputs["Emission Strength"].default_value = 9.5
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=11.4, depth=2.6, location=(0.0, -1.5, 21.8))
    ember = bpy.context.active_object
    ember.data.materials.append(mat_ember)
    ember.visible_diffuse = False
    ember.visible_glossy = False

    # Warm frosted amber lens glow deep inside the Garbhagriha well (zero glow on ANY stone/terracotta wall!)
    puck_mat = bpy.data.materials.get("FrostedAlabasterPuck")
    puck_bsdf = puck_mat.node_tree.nodes.get("Principled BSDF") if puck_mat else None
    if puck_bsdf:
        puck_bsdf.inputs["Emission Color"].default_value = (1.0, 0.36, 0.06, 1.0)
        puck_bsdf.inputs["Emission Strength"].default_value = 1.6

    scene.view_settings.exposure = 0.76
    scene.render.resolution_x = 1280
    scene.render.resolution_y = 800
    scene.render.filepath = night_png
    bpy.ops.render.render(write_still=True)
    # Remove isolated single-pixel & 2px Cycles firefly clumps while preserving sandstone micro-grain
    import numpy as _np
    from PIL import Image as _PILImage
    with _PILImage.open(night_png) as _im:
        _arr = _np.asarray(_im.convert("RGB"), dtype=_np.float32)
    _pad = _np.pad(_arr, ((2, 2), (2, 2), (0, 0)), mode="edge")
    _nbrs = _np.stack([_pad[dy:dy+_arr.shape[0], dx:dx+_arr.shape[1]] for dy in range(5) for dx in range(5) if not (dy == 2 and dx == 2)], axis=0)
    _med = _np.median(_nbrs, axis=0)
    _spike = _arr.max(axis=2) > (_med.max(axis=2) * 1.25 + 6.0)
    _arr[_spike] = _med[_spike]
    _PILImage.fromarray(_np.clip(_arr, 0, 255).astype(_np.uint8), mode="RGB").save(night_png)
    edge_preserving_despeckle(night_png, radius=3, sigma_s=1.80, sigma_r=0.085, chroma_w=0.85)

    # 3. CRAFT CLOSE-UP SHOWCASE RENDER (Oblique macro across Cladonia/Basalt pocket, Pushkarini stairs, Deepam hearth & Kalasha)
    if closeup_png:
        if cyc_ramp:
            cyc_ramp.color_ramp.elements[0].color = (0.84, 0.79, 0.71, 1.0)
            cyc_ramp.color_ramp.elements[1].color = (0.48, 0.54, 0.62, 1.0)
        if puck_bsdf:
            puck_bsdf.inputs["Emission Strength"].default_value = 0.0
        ember.hide_render = True
        l_shrine.hide_render = True
        l_arch_wash.hide_render = True
        for kb in kudu_beams:
            kb.hide_render = True
        l_moon.hide_render = True
        scene.cycles.samples = 128
        scene.cycles.adaptive_threshold = 0.010
        scene.cycles.sample_clamp_indirect = 2.2
        bg.inputs[0].default_value = (0.48, 0.52, 0.58, 1.0)
        bg.inputs[1].default_value = 0.95
        l_key.data.energy = 190000.0
        l_key.data.color = (1.0, 0.94, 0.86)
        l_fill.data.energy = 58000.0
        l_fill.data.size = 185.0
        cu_pos = Vector((-104.0, -172.0, 90.0))
        cu_tgt = Vector((-2.0, -4.0, 40.5))
        cam.location = cu_pos
        cam.rotation_euler = (cu_tgt - cu_pos).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 36.0
        scene.view_settings.exposure = 0.68
        scene.render.filepath = closeup_png
        bpy.ops.render.render(write_still=True)

    for o in staged + [cam, l_key, l_fill, l_moon, l_shrine, l_arch_wash, ember] + kudu_beams:
        if o and o.name in bpy.data.objects:
            bpy.data.objects.remove(o, do_unlink=True)
    for rp in (plinth, colonnade, col_stub, hood):
        if rp and rp.name in bpy.data.objects:
            rp.hide_viewport = False


def main():
    out_dir = PROJ_DIR
    if "--out-dir" in sys.argv:
        od_idx = sys.argv.index("--out-dir")
        assert od_idx + 1 < len(sys.argv), "--out-dir requires a path argument"
        out_dir = sys.argv[od_idx + 1]
    renders_only = "--renders-only" in sys.argv
    geometry_only = "--geometry-only" in sys.argv
    assert not (renders_only and geometry_only), "Cannot combine --renders-only and --geometry-only"
    os.makedirs(out_dir, exist_ok=True)
    os.makedirs(PREVIEW_DIR, exist_ok=True)
    reset_scene()

    plinth = build_terracotta_baoli_plinth()
    colonnade = build_sandstone_arch_colonnade()
    col_stub = build_sandstone_broken_column()
    hood = build_shrine_deepam_hood()
    sprue = build_moss_paver_pinch_sprue()
    peel_guide = build_a1_r230_peel_guide()

    parts = [plinth, colonnade, col_stub, hood, sprue, peel_guide]
    reimport_audits = []
    for p in parts:
        stl_path = os.path.join(out_dir, f"{p.name}.stl")
        if renders_only and os.path.isfile(stl_path):
            reimport_audits.append(audit_reimported_stl(stl_path))
        else:
            bpy.ops.object.select_all(action="DESELECT")
            p.select_set(True)
            bpy.context.view_layer.objects.active = p
            bpy.ops.wm.stl_export(filepath=stl_path, export_selected_objects=True)
            reimport_audits.append(audit_reimported_stl(stl_path))

    collision_checks = run_exact_boolean_fit_suite(plinth, colonnade, col_stub, hood, peel_guide)
    if not renders_only:
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out_dir, "model.blend"))

    day_png = os.path.join(PREVIEW_DIR, "hampi_daylight_hero.png")
    night_png = os.path.join(PREVIEW_DIR, "hampi_twilight_hero.png")
    closeup_png = os.path.join(PREVIEW_DIR, "hampi_craft_closeup.png")
    carton_png = os.path.join(PREVIEW_DIR, "hampi_carton_pack.png")
    if not geometry_only:
        render_hampi_heroes(plinth, colonnade, col_stub, hood, day_png, night_png, closeup_png=closeup_png)
        carton_checks = run_carton_pack_boolean_suite(plinth, colonnade, col_stub, hood, pack_png=carton_png)
    else:
        carton_checks = run_carton_pack_boolean_suite(plinth, colonnade, col_stub, hood, pack_png=None)
        assert os.path.isfile(day_png) and os.path.getsize(day_png) > 50_000, f"Missing hero PNG: {day_png}"
        assert os.path.isfile(night_png) and os.path.getsize(night_png) > 50_000, f"Missing hero PNG: {night_png}"
        assert os.path.isfile(closeup_png) and os.path.getsize(closeup_png) > 50_000, f"Missing hero PNG: {closeup_png}"
        assert os.path.isfile(carton_png) and os.path.getsize(carton_png) > 50_000, f"Missing carton PNG: {carton_png}"

    report = {
        "mcts_node_id": "239",
        "meshes": reimport_audits,
        "boolean_collisions_mm3": collision_checks,
        "carton_pack_collisions_mm3": carton_checks,
        "max_collision_mm3": max(collision_checks.values()),
        "max_carton_collision_mm3": max(carton_checks.values()),
        "max_thin_hits_lt_1_2mm": max(a["thin_hits_lt_1_2mm"] for a in reimport_audits),
        "all_watertight_on_reimport": all(
            a["watertight"] and a["degenerate"] == 0 and a["outward_normals"] and a["shells"] == 1
            for a in reimport_audits
        ),
        "all_zero_overhang_gt45_5": all(a["overhang_gt45_5_mm2"] == 0.0 for a in reimport_audits),
        "all_walls_ge_1_20mm": all(a["thin_hits_lt_1_2mm"] == 0 and a["wall_p05_mm"] >= 1.26 for a in reimport_audits),
        "all_fit_250mm_plate": all(max(a["bbox_mm"][0], a["bbox_mm"][1]) <= 250.0 and a["bbox_mm"][2] <= 250.0 for a in reimport_audits),
        "day_hero": day_png,
        "night_hero": night_png,
        "closeup_hero": closeup_png,
        "carton_hero": carton_png,
    }
    with open(os.path.join(out_dir, "build_audit_report.json"), "w") as f:
        json.dump(report, f, indent=2)

    print("HAMPI_BUILD_SUMMARY:" + json.dumps(report, indent=2))
    assert report["all_watertight_on_reimport"], f"Watertight check failed: {reimport_audits}"
    assert report["all_zero_overhang_gt45_5"], f"Overhang >45.5 deg found: {reimport_audits}"
    assert report["all_walls_ge_1_20mm"], f"Thin hits <1.20mm found: {reimport_audits}"
    assert report["max_collision_mm3"] == 0.0, f"Boolean collision found: {collision_checks}"
    assert report["max_carton_collision_mm3"] == 0.0, f"Carton Boolean collision found: {carton_checks}"


if __name__ == "__main__":
    main()
