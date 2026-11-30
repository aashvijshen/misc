#!/usr/bin/env python3
"""Parametric Blender 5.0+ Hybrid Sculpting & Multi-Part Assembly Builder (v4):
Baby Elephant at a Working Mini-Easel ("No. 26" Birthday Gift Diorama)
Project: ~/playground/3d/projects/elephant_easel_26/

v4 Designer-Toy Sculptural Architecture:
  - Hybrid Metaball (plump baby head, pear torso, J-curled trunk, tail)
    + Parametric Subsurf Butterfly-Wing Elephant Ears (rolled rim + concave front bowl)
    + Distinct Articulated Front Pillar Legs & Splayed Hind Feet
    -> Unified 0.30 mm Voxel REMESH + Smooth
    -> Crisp Post-Remesh Details: 3 front toe arches per paw, bold circular hind sole pads
       with plush-toy seam rims, happy cheek smile, Ø6.7mm eye sockets, Ø4.6mm trunk brush cradle,
       snug 19-deg tilted crown seat for the plush domed French beret, and twin 40-deg bottom sockets!

Engineered for Bambu Lab A1 (0.40 mm nozzle, 0.42 mm line width, textured PEI bed)
using only 3 staple spools (Matte Ash Grey, Matte Warm Light Brown / Latte, Matte White):

  Plate 1 — Matte Ash Grey PLA:
    1. parts/elephant_body.stl

  Plate 2 — Matte Warm Light Brown / Latte PLA (100% support-free flat prints):
    2. parts/plinth_base.stl         (Maker's Mark cartouche on Z=0 underside)
    3. parts/easel_front_frame.stl   (Slimmer A-frame + charming top mast dowel pin!)
    4. parts/easel_ledge_plaque.stl  (OpenCASCADE B-Rep serif "No. 26" nameplate facing +Z!)
    5. parts/easel_rear_leg.stl      (Flat-side kickstand locking easel at 16-deg artist tilt)
    6. parts/brush_handle.stl        (Chunkier wooden artist brush handle)

  Plate 3 — Matte White PLA (canvas stays white; tiny accents ~20 mins to paint):
    7. parts/canvas_tile.stl         (54x58x4.6 mm swappable gallery canvas w/ rear stretcher recess)
    8. parts/artist_beret.stl        (Snug plush domed wool-style French beret, <=38 deg OH!)
    9. parts/brush_ferrule_tip.stl   (Stepped ferrule + full sculpted flame/teardrop bristle tuft)
   10. parts/eye_pegs_pair.stl       (2x Ø6.3mm domed eye pegs w/ 45-deg self-supporting collar)

Run headlessly via:
    blender -b -P design_blender.py
"""

import json
import math
import os
import subprocess
import sys
import tempfile

import bmesh
import bpy
import mathutils


# ==============================================================================
# 1. TOP-LEVEL PARAMETRIC DIMENSIONS & BAMBU A1 TOLERANCES (mm)
# ==============================================================================
NOZZLE_DIA = 0.40
LINE_WIDTH = 0.42
FIT_CLEAR = 0.20          # Standard drop-in clearance per side
SNUG_CLEAR = 0.15         # Snug friction fit clearance per side

# Oval Plinth
PLINTH_RX = 70.0          # 140.0 mm width (X)
PLINTH_RY = 52.0          # 104.0 mm depth (Y)
PLINTH_H = 12.0           # Top deck Z = 12.0 mm
PLINTH_BOT_CHAMFER = 1.0  # 45-deg bottom bed chamfer (zero elephant's foot)
PLINTH_TOP_BEVEL = 2.8    # Smooth turned-wood top fillet

# Assembled Scene Layout (Balanced Hero Scale: Elephant is the charming centerpiece!)
EASEL_XY = (-26.0, -1.0)
EASEL_YAW_DEG = 56.0      # Canvas front faces right toward elephant & forward toward viewer
EASEL_TILT_DEG = 16.0     # Classic 16-deg backward artist tilt

ELE_XY = (23.5, 4.0)
ELE_YAW_DEG = -46.0       # Shows joyful sideways J-trunk profile, smile & full cute face!
ELE_SCALE = 0.96          # Hero kawaii scale (~78mm body, ~93mm w/ beret — taller than canvas!)

# Elephant Locating Pegs (rising from plinth top deck Z = 12.0 mm — hidden cleanly under torso & rump!)
ELE_MAIN_PEG_R = 6.0
ELE_MAIN_PEG_H = 3.6
ELE_KEY_PEG_OFFSET_Y = 12.5
ELE_KEY_PEG_R = 3.0
ELE_KEY_PEG_H = 3.2

# Refined Compact Easel Geometry (easel local: u=width, v=along tilted frame, w=forward normal)
EASEL_FRAME_H = 92.0      # Compact charming height (~88.5 mm above plinth -> frames elephant!)
EASEL_FRAME_T = 5.4       # Slim refined oak-style leg thickness
EASEL_LEG_W = 5.6
EASEL_FOOT_HALF_U = 19.0  # Front leg centers at u = +/-19.0 mm
EASEL_TOP_HALF_U = 4.6    # Dual top mast tips
EASEL_FOOT_TENON_DEPTH = 0.0  # Flat-bottomed easel feet glue cleanly onto seamless plinth top!
EASEL_GLUE_MARK_DEPTH = 0.30  # Subtle 0.30 mm shallow alignment guide hidden completely under each glued foot!
EASEL_GLUE_MARK_INSET = 0.45  # Inset 0.45 mm inside each foot so marks disappear cleanly after gluing!
EASEL_KICK_ANGLE_DEG = 22.0  # Sturdy tripod stance comfortably inside oval plinth top deck!

# Refined Canvas Ledge & Framed "No. 26" Nameplate
LEDGE_V0 = 15.0           # Bottom of ledge bar along frame
LEDGE_V1 = 24.8           # Top canvas-resting shelf (9.8 mm slim oak bar)
LEDGE_W_TOTAL = 10.2      # Forward projection from front of frame
LEDGE_SHELF_FLAT_W = 5.4  # Flat canvas shelf (accepts 4.6mm canvas easily)
LEDGE_LIP_H = 2.0         # Front canvas retention lip (45-deg self-supporting ramp!)
LEDGE_WIDTH = 56.0        # Crisp 1 mm reveal past 54 mm canvas
PLAQUE_TEXT = "No. 26"
FONT_PATH = "/usr/share/fonts/truetype/dejavu/DejaVuSerif-Bold.ttf"

# Compact Square-ish Swappable Mini Canvas Tile
CANVAS_W = 54.0
CANVAS_H = 58.0
CANVAS_T = 4.6

# Snug Plush Slouchy Beret Mount (hugs the upper cranium tilted jauntily down toward right ear!)
BERET_TILT_ROLL_DEG = 18.0    # Positive Ry tilts crown (+Z) down toward elephant's right ear (+X)!
BERET_TILT_PITCH_DEG = 6.0    # Slightly tipped back (+Y)
BERET_BASE_R = 16.4           # Wide head-hugging wool headband (matches cranium radius -> ZERO UFO gap!)
BERET_KNOB_R_BOT = 3.6
BERET_KNOB_R_TOP = 2.4
BERET_KNOB_H = 3.8

# Big Sparkling Kawaii Eyes (Dual-ready for printed pegs OR 6 mm black half-round beads!)
EYE_SOCKET_D = 6.70
EYE_PEG_D = 6.30

# Chunkier Cute Artist Paintbrush
BRUSH_HANDLE_R = 2.05     # Ø4.1 mm cozy wooden artist handle
BRUSH_FERRULE_R = 2.18    # Ø4.36 mm stepped gold-paintable ferrule
BRUSH_PIN_R = 1.15        # Ø2.30 mm coupling pin
BRUSH_PIN_LEN = 5.0
BRUSH_HANDLE_LEN = 46.0
BRUSH_TIP_LEN = 20.5      # 8.5 mm ferrule + 12.0 mm full flame/teardrop bristle tuft!
BRUSH_CANVAS_HOVER = 1.8  # Crisp mid-stroke hover with guaranteed tool-free canvas swaps!
TRUNK_BORE_R = 2.38       # Ø4.76 mm smooth pass-through cradle inside curled trunk

PROJECT_DIR = os.path.dirname(os.path.abspath(__file__))
PARTS_DIR = os.path.join(PROJECT_DIR, "parts")
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")


# ==============================================================================
# 2. GEOMETRY, REMESH, BOOLEAN & AUDIT UTILITIES
# ==============================================================================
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
        elif isinstance(data, bpy.types.Curve):
            bpy.data.curves.remove(data)
        elif isinstance(data, bpy.types.MetaBall):
            bpy.data.metaballs.remove(data)


def purge_degenerate_bmesh(bm, min_edge=0.002):
    bmesh.ops.triangulate(bm, faces=bm.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm_chk = bm.copy()
    bmesh.ops.remove_doubles(bm_chk, verts=bm_chk.verts, dist=0.0005)
    bmesh.ops.dissolve_degenerate(bm_chk, dist=min_edge, edges=bm_chk.edges)
    bmesh.ops.triangulate(bm_chk, faces=bm_chk.faces, quad_method="BEAUTY", ngon_method="BEAUTY")
    bmesh.ops.recalc_face_normals(bm_chk, faces=bm_chk.faces)
    nm_before = sum(1 for e in bm.edges if not e.is_manifold)
    nm_after = sum(1 for e in bm_chk.edges if not e.is_manifold)
    if nm_after <= nm_before:
        bm.clear()
        mesh_tmp = bpy.data.meshes.new("_tmp_purge")
        bm_chk.to_mesh(mesh_tmp)
        bm.from_mesh(mesh_tmp)
        bpy.data.meshes.remove(mesh_tmp)
    bm_chk.free()


def finalize_mesh(name, bm):
    purge_degenerate_bmesh(bm)
    mesh = bpy.data.meshes.new(name)
    bm.to_mesh(mesh)
    bm.free()
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    return obj


def smooth_shade(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def flat_shade(obj):
    for p in obj.data.polygons:
        p.use_smooth = False


def smart_shade_plinth(obj):
    """Smooth-shades curved bevel walls while keeping flat top/bottom faces razor-clean."""
    for p in obj.data.polygons:
        p.use_smooth = abs(p.normal.z) < 0.94


def duplicate_mesh_obj(src, new_name):
    mesh_copy = src.data.copy()
    mesh_copy.name = new_name + "_Mesh"
    obj = bpy.data.objects.new(new_name, mesh_copy)
    bpy.context.collection.objects.link(obj)
    obj.matrix_world = src.matrix_world.copy()
    return obj


def bake_transform(obj, mat=None):
    m = obj.matrix_world.copy() if mat is None else mat
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.transform(bm, matrix=m, verts=bm.verts)
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    if mat is None:
        obj.matrix_world = mathutils.Matrix.Identity(4)


def clean_boolean(target, cutter, op="DIFFERENCE", solver="EXACT", keep_cutter=False):
    mod = target.modifiers.new(name=f"Bool_{op}", type="BOOLEAN")
    mod.operation = op
    mod.solver = solver
    mod.object = cutter
    bpy.ops.object.select_all(action="DESELECT")
    target.select_set(True)
    bpy.context.view_layer.objects.active = target
    bpy.ops.object.modifier_apply(modifier=mod.name)
    assert len(target.modifiers) == 0, f"Boolean {op} failed on {target.name}"
    if not keep_cutter:
        remove_obj(cutter)
    bm = bmesh.new()
    bm.from_mesh(target.data)
    purge_degenerate_bmesh(bm)
    bm.to_mesh(target.data)
    bm.free()
    target.data.update()


def apply_voxel_remesh(obj, voxel_size=0.32, smooth_factor=0.50, smooth_iters=5):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj

    rem = obj.modifiers.new("VoxelRemesh", "REMESH")
    rem.mode = "VOXEL"
    rem.voxel_size = voxel_size
    rem.use_smooth_shade = True
    bpy.ops.object.modifier_apply(modifier=rem.name)

    if smooth_iters > 0:
        sm = obj.modifiers.new("Smooth", "SMOOTH")
        sm.factor = smooth_factor
        sm.iterations = smooth_iters
        bpy.ops.object.modifier_apply(modifier=sm.name)

    bm = bmesh.new()
    bm.from_mesh(obj.data)
    purge_degenerate_bmesh(bm)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def set_flat_bottom_cut(obj, z_cut=0.0, drop_to_zero=True):
    bm_chk = bmesh.new()
    bm_chk.from_mesh(obj.data)
    xs = [v.co.x for v in bm_chk.verts]
    ys = [v.co.y for v in bm_chk.verts]
    zs = [v.co.z for v in bm_chk.verts]
    bm_chk.free()

    if min(zs) < z_cut - 1e-4:
        bm = bmesh.new()
        bmesh.ops.create_cube(bm, size=1.0)
        sx = max(20.0, (max(xs) - min(xs)) + 40.0)
        sy = max(20.0, (max(ys) - min(ys)) + 40.0)
        sz = max(20.0, (z_cut - min(zs)) + 20.0)
        cx = 0.5 * (min(xs) + max(xs))
        cy = 0.5 * (min(ys) + max(ys))
        bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
        bmesh.ops.translate(bm, vec=(cx, cy, z_cut - sz / 2.0), verts=bm.verts)
        cutter = finalize_mesh("BottomPlaneCut", bm)
        clean_boolean(obj, cutter, "DIFFERENCE")

    if drop_to_zero:
        bm = bmesh.new()
        bm.from_mesh(obj.data)
        z_min = min(v.co.z for v in bm.verts)
        for v in bm.verts:
            v.co.z -= z_min
            if abs(v.co.z) < 0.004:
                v.co.z = 0.0
        purge_degenerate_bmesh(bm)
        bm.to_mesh(obj.data)
        bm.free()
        obj.data.update()


def drop_z_to_zero(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    z_min = min(v.co.z for v in bm.verts)
    for v in bm.verts:
        v.co.z -= z_min
        if abs(v.co.z) < 0.004:
            v.co.z = 0.0
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()


def make_lathe(name, rz_pts, segs=72, cx=0.0, cy=0.0):
    bm = bmesh.new()
    rings = []
    axis_v = {}
    for idx, (r, z) in enumerate(rz_pts):
        if r <= 1e-5:
            axis_v[idx] = bm.verts.new((cx, cy, z))
            rings.append(None)
        else:
            ring = []
            for s in range(segs):
                a = 2.0 * math.pi * s / segs
                ring.append(bm.verts.new((cx + r * math.cos(a), cy + r * math.sin(a), z)))
            rings.append(ring)
    n = len(rz_pts)
    for i in range(n):
        j = (i + 1) % n
        ri, rj = rings[i], rings[j]
        if ri is None and rj is None:
            continue
        elif ri is None:
            vc = axis_v[i]
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new([vc, rj[sn], rj[s]])
        elif rj is None:
            vc = axis_v[j]
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new([ri[s], ri[sn], vc])
        else:
            for s in range(segs):
                sn = (s + 1) % segs
                bm.faces.new([ri[s], ri[sn], rj[sn], rj[s]])
    return finalize_mesh(name, bm)


def make_box(name, x0, x1, y0, y1, z0, z1, bevel=0.0, bevel_segs=2):
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = x1 - x0, y1 - y0, z1 - z0
    cx, cy, cz = 0.5 * (x0 + x1), 0.5 * (y0 + y1), 0.5 * (z0 + z1)
    bmesh.ops.scale(bm, vec=(sx, sy, sz), verts=bm.verts)
    bmesh.ops.translate(bm, vec=(cx, cy, cz), verts=bm.verts)
    if bevel > 0.0:
        bmesh.ops.bevel(
            bm,
            geom=list(bm.edges),
            offset=bevel,
            offset_type="OFFSET",
            segments=bevel_segs,
            profile=0.5,
            affect="EDGES",
            clamp_overlap=True,
        )
    return finalize_mesh(name, bm)


def make_extruded_poly_z(name, xy_pts, z0, z1):
    bm = bmesh.new()
    vb = [bm.verts.new((x, y, z0)) for (x, y) in xy_pts]
    vt = [bm.verts.new((x, y, z1)) for (x, y) in xy_pts]
    bm.faces.new(list(reversed(vb)))
    bm.faces.new(vt)
    n = len(xy_pts)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new([vb[i], vb[j], vt[j], vt[i]])
    return finalize_mesh(name, bm)


def make_conical_socket(name, radius, straight_depth, cx=0.0, cy=0.0, roof_deg=40.0, z_start=-0.5, segs=40):
    cone_h = radius / math.tan(math.radians(roof_deg))
    return make_lathe(
        name,
        [
            (0.0, z_start),
            (radius, z_start),
            (radius, straight_depth),
            (0.0, straight_depth + cone_h),
        ],
        segs=segs,
        cx=cx,
        cy=cy,
    )


def make_swept_capsule_limb(name, p0, r0, p1, r1, segs=32, cap_rings=8):
    """Builds a smooth rounded capsule/tapered pillar limb between p0 (radius r0) and p1 (radius r1)."""
    p0 = mathutils.Vector(p0)
    p1 = mathutils.Vector(p1)
    vec = p1 - p0
    L = vec.length
    assert L > 1e-4
    rz = [(0.0, -r0)]
    for k in range(1, cap_rings):
        a = -0.5 * math.pi + 0.5 * math.pi * k / cap_rings
        rz.append((r0 * math.cos(a), r0 * math.sin(a)))
    rz.append((r0, 0.0))
    rz.append((0.5 * (r0 + r1), 0.5 * L))
    rz.append((r1, L))
    for k in range(1, cap_rings):
        a = 0.5 * math.pi * k / cap_rings
        rz.append((r1 * math.cos(a), L + r1 * math.sin(a)))
    rz.append((0.0, L + r1))
    obj = make_lathe(name, rz, segs=segs)
    q = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(vec.normalized())
    bake_transform(obj, mathutils.Matrix.Translation(p0) @ q.to_matrix().to_4x4())
    return obj


def catmull_rom_chain(pts, samples_per_seg=12):
    n = len(pts)
    assert n >= 2
    ext = [pts[0]] + list(pts) + [pts[-1]]
    out = []
    for i in range(1, n):
        p0, p1, p2, p3 = [mathutils.Vector(p[:3]) for p in ext[i - 1 : i + 3]]
        r0, r1, r2, r3 = [p[3] for p in ext[i - 1 : i + 3]]
        steps = samples_per_seg if i < n - 1 else samples_per_seg + 1
        for k in range(steps):
            t = k / float(samples_per_seg)
            t2, t3 = t * t, t * t * t
            pos = 0.5 * (
                (2.0 * p1)
                + (-p0 + p2) * t
                + (2.0 * p0 - 5.0 * p1 + 4.0 * p2 - p3) * t2
                + (-p0 + 3.0 * p1 - 3.0 * p2 + p3) * t3
            )
            rad = 0.5 * (
                (2.0 * r1)
                + (-r0 + r2) * t
                + (2.0 * r0 - 5.0 * r1 + 4.0 * r2 - r3) * t2
                + (-r0 + 3.0 * r1 - 3.0 * r2 + r3) * t3
            )
            out.append((pos.x, pos.y, pos.z, max(0.8, rad)))
    return out


def audit_mesh_obj(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    bm.edges.ensure_lookup_table()
    bm.faces.ensure_lookup_table()
    nm = sum(1 for e in bm.edges if not e.is_manifold)
    bd = sum(1 for e in bm.edges if e.is_boundary)
    deg = sum(1 for f in bm.faces if f.calc_area() < 1e-6)
    vol = bm.calc_volume()
    xs = [v.co.x for v in bm.verts]
    ys = [v.co.y for v in bm.verts]
    zs = [v.co.z for v in bm.verts]
    n_verts, n_faces = len(bm.verts), len(bm.faces)
    bm.free()
    return {
        "name": obj.name,
        "verts": n_verts,
        "faces": n_faces,
        "non_manifold": nm,
        "boundary": bd,
        "degenerate": deg,
        "volume_mm3": round(abs(vol), 2),
        "bbox_mm": [round(max(xs) - min(xs), 2), round(max(ys) - min(ys), 2), round(max(zs) - min(zs), 2)],
        "z_min": round(min(zs), 4),
        "z_max": round(max(zs), 4),
    }


def boolean_intersection_volume(obj_a, obj_b):
    a_dup = duplicate_mesh_obj(obj_a, "_ColA")
    b_dup = duplicate_mesh_obj(obj_b, "_ColB")
    bake_transform(a_dup)
    bake_transform(b_dup)

    bb_a = [mathutils.Vector(c) for c in a_dup.bound_box]
    bb_b = [mathutils.Vector(c) for c in b_dup.bound_box]
    for axis in range(3):
        if max(v[axis] for v in bb_a) < min(v[axis] for v in bb_b) - 1e-4:
            remove_obj(a_dup)
            remove_obj(b_dup)
            return 0.0
        if max(v[axis] for v in bb_b) < min(v[axis] for v in bb_a) - 1e-4:
            remove_obj(a_dup)
            remove_obj(b_dup)
            return 0.0

    mod = a_dup.modifiers.new("ColInter", "BOOLEAN")
    mod.operation = "INTERSECT"
    mod.solver = "EXACT"
    mod.object = b_dup
    bpy.ops.object.select_all(action="DESELECT")
    a_dup.select_set(True)
    bpy.context.view_layer.objects.active = a_dup
    bpy.ops.object.modifier_apply(modifier=mod.name)

    bm = bmesh.new()
    bm.from_mesh(a_dup.data)
    vol = abs(bm.calc_volume()) if len(bm.faces) > 0 else 0.0
    bm.free()
    remove_obj(a_dup)
    remove_obj(b_dup)
    return vol


def export_stl(obj, path):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=path, export_selected_objects=True)


# ==============================================================================
# 3. COORDINATE TRANSFORMS FOR EASEL, ELEPHANT & PAINTBRUSH
# ==============================================================================
def get_easel_world_matrix():
    t = math.radians(EASEL_TILT_DEG)
    eu = mathutils.Vector((1.0, 0.0, 0.0))
    ev = mathutils.Vector((0.0, math.sin(t), math.cos(t)))
    ew = mathutils.Vector((0.0, -math.cos(t), math.sin(t)))
    rz = mathutils.Matrix.Rotation(math.radians(EASEL_YAW_DEG), 3, "Z")
    eu, ev, ew = rz @ eu, rz @ ev, rz @ ew
    o = mathutils.Vector((EASEL_XY[0], EASEL_XY[1], PLINTH_H))
    return mathutils.Matrix((
        (eu.x, ev.x, ew.x, o.x),
        (eu.y, ev.y, ew.y, o.y),
        (eu.z, ev.z, ew.z, o.z),
        (0.0,  0.0,  0.0,  1.0),
    ))


def get_elephant_world_matrix():
    m = mathutils.Matrix.Translation((ELE_XY[0], ELE_XY[1], PLINTH_H))
    m = m @ mathutils.Matrix.Rotation(math.radians(ELE_YAW_DEG), 4, "Z")
    return m


def compute_brush_world_pose():
    """Exact 3D paintbrush axis from elephant trunk J-curl cradle to canvas painting point."""
    m_easel = get_easel_world_matrix()
    m_ele = get_elephant_world_matrix()

    canvas_front_w = EASEL_FRAME_T + 0.30 + CANVAS_T
    # Target spot: upper-center-front of the 54x58 mm canvas (matches concept_1_easel_color!)
    target_local = mathutils.Vector((-4.0, LEDGE_V1 + 0.25 + 39.0, canvas_front_w + BRUSH_CANVAS_HOVER))
    tip_world = m_easel @ target_local

    # Trunk J-curl cradle center in elephant local space (scaled by ELE_SCALE!)
    cradle_local = mathutils.Vector((0.0, -30.2 * ELE_SCALE, (50.8 - 1.6) * ELE_SCALE))
    cradle_world = m_ele @ cradle_local

    axis_dir = (tip_world - cradle_world).normalized()
    total_len = BRUSH_HANDLE_LEN + BRUSH_TIP_LEN
    butt_world = tip_world - axis_dir * total_len
    cradle_s = (cradle_world - butt_world).dot(axis_dir)

    up_ref = mathutils.Vector((0.0, 0.0, 1.0))
    by = up_ref.cross(axis_dir).normalized()
    bz = axis_dir.cross(by).normalized()
    m_brush = mathutils.Matrix((
        (axis_dir.x, by.x, bz.x, butt_world.x),
        (axis_dir.y, by.y, bz.y, butt_world.y),
        (axis_dir.z, by.z, bz.z, butt_world.z),
        (0.0,        0.0,  0.0,  1.0),
    ))
    print(
        f"[BrushPose] cradle_s={cradle_s:.2f} mm / {total_len:.1f} mm, "
        f"cradle_to_tip={(tip_world - cradle_world).length:.2f} mm, "
        f"axis=({axis_dir.x:.3f}, {axis_dir.y:.3f}, {axis_dir.z:.3f})"
    )
    return tip_world, axis_dir, cradle_world, m_brush


# ==============================================================================
# 4. PARAMETRIC SCULPTED BUTTERFLY-WING ELEPHANT EAR BUILDER
# ==============================================================================
def build_sculpted_ear_mesh(side):
    """Builds a graceful, toy-grade sculpted butterfly-wing elephant ear mesh for side (-1=left, +1=right).

    Features:
      - Classic sweeping heart/butterfly-wing silhouette rising high beside the beret
      - Smooth deeply cupped concave front bowl & gently domed rear shell
      - Plush ~5.4 mm rolled outer ear rim (never blobby, always >= 4.2 mm thick for crisp FDM printing!)
      - Anchored solidly into the side-rear cranium before unified 0.30 mm Voxel REMESH.
    """
    # Closed smooth 2D ear contour in local ear plane (u=outward 0..29 mm, v=vertical -19..+17 mm)
    # Parameterized around theta in [0, 2*pi) with harmonic sculpting matching concept_1_easel_color!
    n_ang = 56
    n_rad = 10

    def ear_outline(theta):
        """Returns (u, v) on the outer rim for angle theta (0=outer-mid, pi/2=top crest, pi=head root, -pi/2=bottom lobe)."""
        c, s = math.cos(theta), math.sin(theta)
        # Base organic ellipse centered at (u=13.5, v=-0.5), rx=14.8, ry=17.5
        # Modulate harmonics for the unmistakable upward-sweeping upper lobe & tapered lower floppy lobe!
        r_mod = (
            1.00
            + 0.12 * math.sin(theta - 0.35)      # Fuller upper ear wing sweeping high!
            + 0.09 * math.cos(2.0 * theta - 0.5) # Wide outer wing flare
            - 0.07 * math.sin(2.0 * theta + 0.3) # Soft graceful inward taper at lower lobe
            + 0.04 * math.cos(3.0 * theta + 0.2) # Gentle organic lower-rim wave
        )
        u = 13.0 + 15.2 * r_mod * c
        v = -0.5 + 17.6 * r_mod * s
        # Slight upward lift on outer-upper quadrant & gentle inward tuck at bottom lobe
        if s < 0.0:
            u -= 2.8 * (s * s) * max(0.0, c + 0.3)
        return u, v

    def ear_surface_point(u, v, rho, is_front):
        """Maps (u, v, radial fraction rho in [0,1]) to 3D ear local (u, w_depth, v).
        Front faces -w (toward -Y viewer), back faces +w (+Y rear).
        """
        # Smooth concave bowl bending backward (+w) in the interior, curling slightly forward at outer rim!
        bowl_w = 3.4 * (1.0 - rho * rho) - 1.4 * (rho ** 3) * (u / 28.0)
        # Plush rolled rim thickness: thickens smoothly toward outer edge (half_t = 2.2 center -> 2.75 rolled rim!)
        # Rounded elliptical cap right at rho -> 1.0
        rim_profile = math.sqrt(max(0.0, 1.0 - rho ** 6))
        half_t = (2.15 + 0.85 * (rho ** 2) * (1.0 - 0.20 * rho)) * max(0.0, rim_profile)
        # Thick root flange near head attachment (u < 6 mm) for a seamless plush merge!
        root_boost = 2.4 * max(0.0, 1.0 - u / 9.0)
        w_mid = bowl_w + 0.35 * root_boost
        if is_front:
            w = w_mid - (half_t + 0.45 * root_boost)
        else:
            w = w_mid + (half_t + 0.65 * root_boost)
        return (u, w, v)

    bm = bmesh.new()
    # Build front sheet rings (rho = 0 center -> rho = 0.995 rim) and back sheet rings, stitched cleanly at rim!
    u_c, v_c = 12.5, -0.5
    v_front_c = bm.verts.new(ear_surface_point(u_c, v_c, 0.0, True))
    v_back_c = bm.verts.new(ear_surface_point(u_c, v_c, 0.0, False))

    front_rings = []
    back_rings = []
    rhos = [0.16, 0.34, 0.52, 0.68, 0.80, 0.89, 0.95, 0.985]
    for rho in rhos:
        fr, br = [], []
        for k in range(n_ang):
            th = 2.0 * math.pi * k / n_ang
            uo, vo = ear_outline(th)
            u = u_c + rho * (uo - u_c)
            v = v_c + rho * (vo - v_c)
            fr.append(bm.verts.new(ear_surface_point(u, v, rho, True)))
            br.append(bm.verts.new(ear_surface_point(u, v, rho, False)))
        front_rings.append(fr)
        back_rings.append(br)

    # Outer equator rim ring (rho = 1.0, half_t = 0)
    rim_ring = []
    for k in range(n_ang):
        th = 2.0 * math.pi * k / n_ang
        uo, vo = ear_outline(th)
        rim_ring.append(bm.verts.new(ear_surface_point(uo, vo, 1.0, True)))

    # Connect front center fan & concentric quads
    for k in range(n_ang):
        kn = (k + 1) % n_ang
        bm.faces.new([v_front_c, front_rings[0][kn], front_rings[0][k]])
        bm.faces.new([v_back_c, back_rings[0][k], back_rings[0][kn]])
    for ri in range(len(rhos) - 1):
        for k in range(n_ang):
            kn = (k + 1) % n_ang
            bm.faces.new([front_rings[ri][k], front_rings[ri][kn], front_rings[ri + 1][kn], front_rings[ri + 1][k]])
            bm.faces.new([back_rings[ri][kn], back_rings[ri][k], back_rings[ri + 1][k], back_rings[ri + 1][kn]])
    # Stitch front & back outer rings onto rim_ring
    for k in range(n_ang):
        kn = (k + 1) % n_ang
        bm.faces.new([front_rings[-1][k], front_rings[-1][kn], rim_ring[kn], rim_ring[k]])
        bm.faces.new([back_rings[-1][kn], back_rings[-1][k], rim_ring[k], rim_ring[kn]])

    ear = finalize_mesh(f"SculptedEar_{side}", bm)

    # Mirror for left side (-1) & sweep ears OPEN outward-and-back so their wide cupped heart-wing faces
    # display proudly toward the viewer just like concept_1_easel_color!
    # For side=+1 (right ear): +24 deg around Z swings +u=(+1,0,0) -> (+0.91, +0.41) (out & gently back!).
    m_scale = mathutils.Matrix.Diagonal((side * 1.12 * ELE_SCALE, ELE_SCALE, 1.08 * ELE_SCALE, 1.0))
    m_rot = (
        mathutils.Matrix.Rotation(math.radians(side * 24.0), 4, "Z")
        @ mathutils.Matrix.Rotation(math.radians(6.0), 4, "X")
        @ mathutils.Matrix.Rotation(math.radians(side * 4.0), 4, "Y")
    )
    m_pos = mathutils.Matrix.Translation((side * 13.8 * ELE_SCALE, 1.8 * ELE_SCALE, 58.0 * ELE_SCALE))
    bake_transform(ear, m_pos @ m_rot @ m_scale)
    return ear


# ==============================================================================
# 5. PART BUILDERS
# ==============================================================================
def build_easel_front_frame():
    """Builds the refined compact A-frame easel front with charming top wooden dowel pin!"""
    t = EASEL_FRAME_T
    hw_leg = EASEL_LEG_W * 0.5
    v_top = EASEL_FRAME_H
    v_hdr0 = 75.0
    v_hdr1 = 83.0

    def make_leg_bar(name, side):
        u_bot = side * EASEL_FOOT_HALF_U
        u_top = side * EASEL_TOP_HALF_U
        v0 = -EASEL_FOOT_TENON_DEPTH - 2.0
        v1 = v_top
        dv = mathutils.Vector((u_top - u_bot, v1 - v0)).normalized()
        perp = mathutils.Vector((-dv.y, dv.x)) * hw_leg
        p0 = mathutils.Vector((u_bot, v0))
        p1 = mathutils.Vector((u_top, v1))
        poly = [
            (p0.x - perp.x, p0.y - perp.y),
            (p0.x + perp.x, p0.y + perp.y),
            (p1.x + perp.x, p1.y + perp.y),
            (p1.x - perp.x, p1.y - perp.y),
        ]
        area2 = sum((poly[i][0] * poly[(i + 1) % 4][1] - poly[(i + 1) % 4][0] * poly[i][1]) for i in range(4))
        if area2 < 0:
            poly.reverse()
        return make_extruded_poly_z(name, poly, 0.0, t)

    frame = make_leg_bar("EaselFrontFrame", -1.0)
    right_leg = make_leg_bar("EaselRightLeg", +1.0)
    clean_boolean(frame, right_leg, "UNION")

    def leg_u_at(v):
        frac = max(0.0, min(1.0, v / v_top))
        return EASEL_FOOT_HALF_U * (1.0 - frac) + EASEL_TOP_HALF_U * frac

    hdr_u = leg_u_at(v_hdr0) + 0.8
    hdr = make_box("EaselHeader", -hdr_u, hdr_u, v_hdr0, v_hdr1, 0.0, t)
    clean_boolean(frame, hdr, "UNION")

    # Charming decorative wooden dowel cross-pin at the top header (prints flat in XY = 0-deg overhang!)
    pin_u = leg_u_at(82.5) + 4.4
    dowel = make_box("EaselTopPin", -pin_u, pin_u, 81.2, 84.0, 0.8, t - 0.8, bevel=0.55, bevel_segs=2)
    clean_boolean(frame, dowel, "UNION")

    # Lower structural crossbar at ledge height
    bar_u = leg_u_at(LEDGE_V0) + 0.8
    crossbar = make_box("EaselCrossbar", -bar_u, bar_u, LEDGE_V0 + 0.6, LEDGE_V1 - 0.6, 0.0, t)
    clean_boolean(frame, crossbar, "UNION")

    # Twin front mounting tenons (0-deg overhang when printed flat on back w=0!)
    tenon_w = 7.0
    tenon_h = 4.8
    tenon_proj = 3.0
    v_mid = 0.5 * (LEDGE_V0 + LEDGE_V1)
    for side in (-1.0, 1.0):
        u_c = side * 14.5
        ten = make_box(
            f"LedgeTenon_{side}",
            u_c - tenon_w / 2.0, u_c + tenon_w / 2.0,
            v_mid - tenon_h / 2.0, v_mid + tenon_h / 2.0,
            t - 0.5, t + tenon_proj,
            bevel=0.30, bevel_segs=1,
        )
        clean_boolean(frame, ten, "UNION")

    # Rear hinge mortise pocket on back face (w = 0..3.4 mm)
    mort_w = 5.0 + 2.0 * SNUG_CLEAR
    mort_v0 = 75.5 - SNUG_CLEAR
    mort_v1 = 82.5 + SNUG_CLEAR
    mort_d = 3.2 + SNUG_CLEAR
    mort_cut = make_box("RearHingeMortise", -mort_w / 2.0, mort_w / 2.0, mort_v0, mort_v1, -0.5, mort_d)
    clean_boolean(frame, mort_cut, "DIFFERENCE")

    # Slice bottom foot tenons cleanly at world Z = PLINTH_H - EASEL_FOOT_TENON_DEPTH
    m_ew = get_easel_world_matrix()
    m_ew_inv = m_ew.inverted()
    bake_transform(frame, m_ew)
    set_flat_bottom_cut(frame, z_cut=PLINTH_H - EASEL_FOOT_TENON_DEPTH, drop_to_zero=False)
    bake_transform(frame, m_ew_inv)

    flat_shade(frame)
    return frame


def build_easel_ledge_plaque():
    """Builds the refined snap-in canvas shelf + OpenCASCADE serif 'No. 26' plaque."""
    w0 = EASEL_FRAME_T + 0.15
    w_flat = w0 + LEDGE_SHELF_FLAT_W
    w_lip_top = w_flat + LEDGE_LIP_H
    w_front = w0 + LEDGE_W_TOTAL
    hu = LEDGE_WIDTH * 0.5
    v0 = LEDGE_V0
    v1 = LEDGE_V1
    v_lip = v1 + LEDGE_LIP_H

    vw_prof = [
        (v0,    w0),
        (v1,    w0),
        (v1,    w_flat),
        (v_lip, w_lip_top),
        (v_lip, w_front),
        (v0,    w_front),
    ]
    bm = bmesh.new()
    vl = [bm.verts.new((-hu, v, w)) for (v, w) in vw_prof]
    vr = [bm.verts.new((+hu, v, w)) for (v, w) in vw_prof]
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    m = len(vw_prof)
    for i in range(m):
        j = (i + 1) % m
        bm.faces.new([vl[i], vl[j], vr[j], vr[i]])
    ledge = finalize_mesh("EaselLedgePlaque", bm)

    # Raised decorative plaque border frame centered on front face (w = w_front)
    plq_hu = 15.8
    plq_v0 = v0 + 0.55
    plq_v1 = v_lip - 0.55
    border_t = 1.05
    relief_h = 0.72
    outer_f = make_box("PlaqueFrameOut", -plq_hu, plq_hu, plq_v0, plq_v1, w_front - 0.3, w_front + relief_h)
    inner_f = make_box(
        "PlaqueFrameIn",
        -(plq_hu - border_t), (plq_hu - border_t),
        plq_v0 + border_t, plq_v1 - border_t,
        w_front - 0.5, w_front + relief_h + 0.5,
    )
    clean_boolean(outer_f, inner_f, "DIFFERENCE")
    clean_boolean(ledge, outer_f, "UNION")

    # Crisp raised serif "No. 26" lettering via FreeCAD OpenCASCADE B-Rep
    font_dir = os.path.dirname(FONT_PATH) + "/"
    font_file = os.path.basename(FONT_PATH)
    cy_txt = 0.5 * (plq_v0 + plq_v1)
    with tempfile.TemporaryDirectory(prefix="no26_txt_") as tmpd:
        txt_stl = os.path.join(tmpd, "no26.stl")
        fc_expr = f"""
import sys
for d in ("/usr/lib/freecad/lib", "/usr/lib/freecad-python3/lib"):
    if d not in sys.path: sys.path.append(d)
import FreeCAD as App, Part, Mesh
wires = Part.makeWireString({repr(PLAQUE_TEXT)}, {repr(font_dir)}, {repr(font_file)}, 5.4, 0.20)
solids = []
for wlist in wires:
    if not wlist:
        continue
    face = Part.makeFace(wlist, "Part::FaceMakerBullseye")
    sol = face.extrude(App.Vector(0, 0, {relief_h + 0.25:.4f}))
    assert sol.isValid() and sol.Volume > 0.0
    solids.append(sol)
assert len(solids) == 5, f"Expected 5 glyphs for No. 26, got {{len(solids)}}"
comp = Part.Compound(solids)
bb = comp.BoundBox
cx = 0.5 * (bb.XMin + bb.XMax)
cy = 0.5 * (bb.YMin + bb.YMax)
mesh = Mesh.Mesh()
for s in solids:
    sc = s.copy()
    sc.translate(App.Vector(-cx, {cy_txt:.4f} - cy, {w_front - 0.25:.4f}))
    sub = Mesh.Mesh()
    sub.addFacets(sc.tessellate(0.02))
    mesh.addMesh(sub)
mesh.write({repr(txt_stl)})
print(f"FreeCAD text OK: {{len(solids)}} glyphs, width={{bb.XLength:.2f}}mm, height={{bb.YLength:.2f}}mm")
"""
        res = subprocess.run(["python3", "-c", fc_expr], capture_output=True, text=True)
        print(" ", res.stdout.strip())
        if res.returncode != 0:
            raise RuntimeError(f"FreeCAD text generation failed:\n{res.stderr}")
        bpy.ops.wm.stl_import(filepath=txt_stl)
        txt_mesh = bpy.context.selected_objects[0]
        txt_mesh.name = "No26Text"

    clean_boolean(ledge, txt_mesh, "UNION")

    # Twin rear mounting sockets receiving easel_front_frame's tenons
    sock_w = 7.0 + 2.0 * FIT_CLEAR
    sock_h = 4.8 + 2.0 * FIT_CLEAR
    sock_d = 3.3 + FIT_CLEAR
    v_mid = 0.5 * (v0 + v1)
    for side in (-1.0, 1.0):
        u_c = side * 14.5
        roof_h = min(sock_w, sock_h) * 0.5 / math.tan(math.radians(42.0))
        bm_s = bmesh.new()
        x0, x1 = u_c - sock_w / 2.0, u_c + sock_w / 2.0
        y0, y1 = v_mid - sock_h / 2.0, v_mid + sock_h / 2.0
        z_bot = w0 - 0.5
        z_str = w0 + sock_d
        z_pk = z_str + roof_h * 0.65
        v_bot = [bm_s.verts.new((x0, y0, z_bot)), bm_s.verts.new((x1, y0, z_bot)), bm_s.verts.new((x1, y1, z_bot)), bm_s.verts.new((x0, y1, z_bot))]
        v_mid_r = [bm_s.verts.new((x0, y0, z_str)), bm_s.verts.new((x1, y0, z_str)), bm_s.verts.new((x1, y1, z_str)), bm_s.verts.new((x0, y1, z_str))]
        v_top = bm_s.verts.new((u_c, v_mid, z_pk))
        bm_s.faces.new(list(reversed(v_bot)))
        for k in range(4):
            kn = (k + 1) % 4
            bm_s.faces.new([v_bot[k], v_bot[kn], v_mid_r[kn], v_mid_r[k]])
            bm_s.faces.new([v_mid_r[k], v_mid_r[kn], v_top])
        sock = finalize_mesh(f"LedgeSock_{side}", bm_s)
        clean_boolean(ledge, sock, "DIFFERENCE")

    flat_shade(ledge)
    return ledge


def build_easel_rear_leg():
    """Builds the rear kickstand strut in easel local coords (u, v, w)."""
    half_u = 5.0 * 0.5
    thick = 5.6
    v_hinge = 79.0
    ang = math.radians(EASEL_KICK_ANGLE_DEG)
    dv = -math.cos(ang)
    dw = -math.sin(ang)
    pv = -dw
    pw = dv

    len_strut = 102.0
    p_top = mathutils.Vector((v_hinge + 2.5, -0.20))
    p_bot = p_top + mathutils.Vector((dv, dw)) * len_strut
    perp = mathutils.Vector((pv, pw)) * (thick * 0.5)

    strut_pts = [
        (p_top.x + perp.x, p_top.y + perp.y),
        (p_top.x - perp.x, p_top.y - perp.y),
        (p_bot.x - perp.x, p_bot.y - perp.y),
        (p_bot.x + perp.x, p_bot.y + perp.y),
    ]
    area2 = sum((strut_pts[i][0] * strut_pts[(i + 1) % 4][1] - strut_pts[(i + 1) % 4][0] * strut_pts[i][1]) for i in range(4))
    if area2 < 0:
        strut_pts.reverse()

    bm = bmesh.new()
    vl = [bm.verts.new((-half_u, v, w)) for (v, w) in strut_pts]
    vr = [bm.verts.new((+half_u, v, w)) for (v, w) in strut_pts]
    bm.faces.new(list(reversed(vl)))
    bm.faces.new(vr)
    for i in range(4):
        j = (i + 1) % 4
        bm.faces.new([vl[i], vl[j], vr[j], vr[i]])
    rear = finalize_mesh("EaselRearLeg", bm)

    trim_front = make_box("RearFrontTrim", -12.0, 12.0, 45.0, 105.0, -0.15, 25.0)
    clean_boolean(rear, trim_front, "DIFFERENCE")

    tenon = make_box("RearTenon", -half_u, half_u, 75.7, 82.3, -1.5, 3.05)
    clean_boolean(rear, tenon, "UNION")

    m_ew = get_easel_world_matrix()
    m_ew_inv = m_ew.inverted()
    bake_transform(rear, m_ew)
    set_flat_bottom_cut(rear, z_cut=PLINTH_H - EASEL_FOOT_TENON_DEPTH, drop_to_zero=False)
    bake_transform(rear, m_ew_inv)

    flat_shade(rear)
    return rear


def build_canvas_tile():
    """Builds the swappable 54x58x4.6 mm gallery mini canvas tile w/ wooden stretcher-bar back."""
    hu = CANVAS_W * 0.5
    v0 = LEDGE_V1 + 0.25
    v1 = v0 + CANVAS_H
    w0 = EASEL_FRAME_T + 0.30
    w1 = w0 + CANVAS_T

    canvas = make_box("CanvasTile", -hu, hu, v0, v1, w0, w1, bevel=0.75, bevel_segs=2)

    border = 5.6
    brace_hw = 2.1
    recess_d = 1.20
    for side in (-1.0, 1.0):
        u_in = side * brace_hw
        u_out = side * (hu - border)
        ua, ub = min(u_in, u_out), max(u_in, u_out)
        rec = make_box(f"StretcherRecess_{side}", ua, ub, v0 + border, v1 - border, w0 - 0.5, w0 + recess_d)
        clean_boolean(canvas, rec, "DIFFERENCE")

    flat_shade(canvas)
    return canvas


def build_plinth_base(easel_front_world, easel_rear_world):
    """Builds the 140x104x12 mm rounded oval plinth with elephant locator pegs & exact easel foot pockets."""
    segs = 128
    profile = [
        (PLINTH_RX - PLINTH_BOT_CHAMFER, PLINTH_RY - PLINTH_BOT_CHAMFER, 0.0),
        (PLINTH_RX,                      PLINTH_RY,                      PLINTH_BOT_CHAMFER),
        (PLINTH_RX,                      PLINTH_RY,                      PLINTH_H - PLINTH_TOP_BEVEL),
    ]
    n_arc = 8
    for k in range(1, n_arc + 1):
        ang = 0.5 * math.pi * k / n_arc
        inset = PLINTH_TOP_BEVEL * (1.0 - math.cos(ang))
        z = (PLINTH_H - PLINTH_TOP_BEVEL) + PLINTH_TOP_BEVEL * math.sin(ang)
        profile.append((PLINTH_RX - inset, PLINTH_RY - inset, z))

    bm = bmesh.new()
    rings = []
    for (rx, ry, z) in profile:
        ring = []
        for s in range(segs):
            a = 2.0 * math.pi * s / segs
            ring.append(bm.verts.new((rx * math.cos(a), ry * math.sin(a), z)))
        rings.append(ring)

    v_bot_c = bm.verts.new((0.0, 0.0, 0.0))
    v_top_c = bm.verts.new((0.0, 0.0, PLINTH_H))
    for s in range(segs):
        sn = (s + 1) % segs
        bm.faces.new([v_bot_c, rings[0][sn], rings[0][s]])
        bm.faces.new([rings[-1][s], rings[-1][sn], v_top_c])
    for i in range(len(rings) - 1):
        r0, r1 = rings[i], rings[i + 1]
        for s in range(segs):
            sn = (s + 1) % segs
            bm.faces.new([r0[s], r0[sn], r1[sn], r1[s]])

    plinth = finalize_mesh("PlinthBase", bm)

    # Elephant registration pegs rising from Z = PLINTH_H
    m_ele = get_elephant_world_matrix()
    p_main = m_ele @ mathutils.Vector((0.0, 0.0, 0.0))
    p_key = m_ele @ mathutils.Vector((0.0, ELE_KEY_PEG_OFFSET_Y, 0.0))

    main_peg = make_lathe(
        "EleMainPeg",
        [
            (0.0, PLINTH_H - 0.8),
            (ELE_MAIN_PEG_R, PLINTH_H - 0.8),
            (ELE_MAIN_PEG_R, PLINTH_H + ELE_MAIN_PEG_H - 0.8),
            (ELE_MAIN_PEG_R - 0.8, PLINTH_H + ELE_MAIN_PEG_H),
            (0.0, PLINTH_H + ELE_MAIN_PEG_H),
        ],
        segs=44,
        cx=p_main.x,
        cy=p_main.y,
    )
    clean_boolean(plinth, main_peg, "UNION")

    key_peg = make_lathe(
        "EleKeyPeg",
        [
            (0.0, PLINTH_H - 0.8),
            (ELE_KEY_PEG_R, PLINTH_H - 0.8),
            (ELE_KEY_PEG_R, PLINTH_H + ELE_KEY_PEG_H - 0.7),
            (ELE_KEY_PEG_R - 0.7, PLINTH_H + ELE_KEY_PEG_H),
            (0.0, PLINTH_H + ELE_KEY_PEG_H),
        ],
        segs=32,
        cx=p_key.x,
        cy=p_key.y,
    )
    clean_boolean(plinth, key_peg, "UNION")

    # Analytical 2D convex-hull drop-in foot pockets (collinear-safe mitered offset!)
    def offset_ccw_hull_2d(pts, dist):
        clean = []
        for p in pts:
            if not clean or (p - clean[-1]).length > 0.05:
                clean.append(p)
        if len(clean) >= 2 and (clean[0] - clean[-1]).length <= 0.05:
            clean.pop()
        area2 = sum(clean[i].x * clean[(i + 1) % len(clean)].y - clean[(i + 1) % len(clean)].x * clean[i].y for i in range(len(clean)))
        if area2 < 0:
            clean = list(reversed(clean))
        filtered = []
        m = len(clean)
        for i in range(m):
            p_prev = clean[(i - 1) % m]
            p_curr = clean[i]
            p_next = clean[(i + 1) % m]
            d0 = (p_curr - p_prev).normalized()
            d1 = (p_next - p_curr).normalized()
            if abs(d0.x * d1.y - d0.y * d1.x) > 0.05:
                filtered.append(p_curr)
        pts = filtered if len(filtered) >= 3 else clean
        n = len(pts)
        lines = []
        for i in range(n):
            p0 = pts[i]
            p1 = pts[(i + 1) % n]
            d = (p1 - p0).normalized()
            out_n = mathutils.Vector((d.y, -d.x))
            lines.append((p0 + out_n * dist, d))
        out_pts = []
        for i in range(n):
            a0, da = lines[(i - 1) % n]
            b0, db = lines[i]
            det = da.x * db.y - da.y * db.x
            if abs(det) < 0.02:
                out_pts.append((b0.x, b0.y))
            else:
                rhs = b0 - a0
                t = (rhs.x * db.y - rhs.y * db.x) / det
                ip = a0 + da * t
                out_pts.append((ip.x, ip.y))
        return out_pts

    # Cut three ultra-clean shallow (0.30 mm) glue-alignment guide marks inset INSIDE each easel foot!
    # Visible before assembly for exact yaw/spacing, 100% hidden under the glued feet (no ugly slots!).
    m_easel_inv = get_easel_world_matrix().inverted()
    foot_specs = [
        ("FrontLeft",  easel_front_world, lambda p_loc: p_loc.x < 0.0),
        ("FrontRight", easel_front_world, lambda p_loc: p_loc.x > 0.0),
        ("RearKick",   easel_rear_world,  lambda p_loc: True),
    ]
    z_mark_bot = PLINTH_H - EASEL_GLUE_MARK_DEPTH
    z_mark_top = PLINTH_H + 2.0

    for fname_tag, leg_obj, loc_pred in foot_specs:
        pts_2d = []
        w_verts = [leg_obj.matrix_world @ v.co for v in leg_obj.data.vertices]
        for pw in w_verts:
            if pw.z <= PLINTH_H + 0.6:
                pl = m_easel_inv @ pw
                if loc_pred(pl):
                    pts_2d.append(mathutils.Vector((pw.x, pw.y)))
        assert len(pts_2d) >= 3, f"Foot {fname_tag} has too few base vertices!"
        hull_idx = mathutils.geometry.convex_hull_2d(pts_2d)
        hull_pts = [pts_2d[idx] for idx in hull_idx]
        # Clean near-duplicate vertices and scale 0.78x toward foot centroid (strictly convex, zero self-intersection!)
        clean_h = []
        for p in hull_pts:
            if not clean_h or (p - clean_h[-1]).length > 0.15:
                clean_h.append(p)
        if len(clean_h) >= 2 and (clean_h[0] - clean_h[-1]).length <= 0.15:
            clean_h.pop()
        area2 = sum(clean_h[i].x * clean_h[(i + 1) % len(clean_h)].y - clean_h[(i + 1) % len(clean_h)].x * clean_h[i].y for i in range(len(clean_h)))
        if area2 < 0:
            clean_h = list(reversed(clean_h))
        cx = sum(p.x for p in clean_h) / len(clean_h)
        cy = sum(p.y for p in clean_h) / len(clean_h)
        inset_pts = [(cx + 0.78 * (p.x - cx), cy + 0.78 * (p.y - cy)) for p in clean_h]
        mark = make_extruded_poly_z(f"EaselGlueMark_{fname_tag}", inset_pts, z_mark_bot, z_mark_top)
        clean_boolean(plinth, mark, "DIFFERENCE")

    set_flat_bottom_cut(plinth, 0.0, drop_to_zero=True)
    smart_shade_plinth(plinth)
    return plinth


def build_baby_elephant(m_brush_world):
    """Builds the v4 Designer-Toy Baby Elephant (Hybrid Metaball + Parametric Sculpted Ears & Limbs).

    Matches concept_1_easel_color_1795955893605.jpg:
      - Distinct round baby cranium over a naturally tucked neck & wide cozy pear torso
      - Graceful parametric heart/butterfly-wing ears w/ rolled rims & concave bowls
      - Plump joyful J-curled trunk w/ crisp upward spiral & visible curved happy smile
      - Clearly articulated chubby front pillar legs w/ 3 crisp sculpted toe arches per foot
      - Bold splayed hind feet w/ flat circular sole pads & delicate plush-toy seam grooves
      - 19-deg tilted wide crown seat so the plush French beret hugs the head seamlessly!
    """
    mb = bpy.data.metaballs.new("ElephantCoreMB")
    mb.resolution = 0.50
    mb.threshold = 0.60
    mb_obj = bpy.data.objects.new("ElephantCoreMB_Obj", mb)
    bpy.context.collection.objects.link(mb_obj)

    def add_ball(x, y, z, r, stiff=2.2, neg=False):
        el = mb.elements.new(type="BALL")
        el.co = (x * ELE_SCALE, y * ELE_SCALE, z * ELE_SCALE)
        el.radius = r * ELE_SCALE
        el.stiffness = stiff
        el.use_negative = neg
        return el

    def add_ellip(x, y, z, rx, ry, rz, stiff=2.2, neg=False, rx_deg=0.0, ry_deg=0.0, rz_deg=0.0):
        el = mb.elements.new(type="ELLIPSOID")
        el.co = (x * ELE_SCALE, y * ELE_SCALE, z * ELE_SCALE)
        el.size_x, el.size_y, el.size_z = rx * ELE_SCALE, ry * ELE_SCALE, rz * ELE_SCALE
        el.stiffness = stiff
        el.use_negative = neg
        el.rotation = mathutils.Euler(
            (math.radians(rx_deg), math.radians(ry_deg), math.radians(rz_deg)), "XYZ"
        ).to_quaternion()
        return el

    # --- 1. Plump Cozy Pear Torso (wide hips, slightly trimmed front belly so forearms stand proudly!) ---
    add_ellip(0.0,   5.0, 11.5, 20.4, 19.2, 14.5, stiff=2.2)  # Wide cozy seated rump/hips
    add_ellip(0.0,   3.5, 21.5, 16.8, 15.6, 13.0, stiff=2.4)  # Plump middle belly
    add_ellip(0.0,   1.6, 30.0, 13.4, 12.6, 10.5, stiff=2.6)  # Tapered cute shoulders
    add_ellip(0.0,  -1.0, 14.0, 11.6, 10.6, 10.8, stiff=2.6)  # Neat rounded tummy tucked cleanly behind forearms!
    add_ellip(0.0,   0.2, 37.8, 10.8, 10.6,  7.5, stiff=2.8)  # Defined narrow baby neck!

    # --- 2. Distinct Plush Round Baby Head (classic 1:1 vinyl-toy proportion!) ---
    add_ellip(0.0,  -2.2, 57.5, 19.8, 19.2, 18.2, stiff=2.4)  # Big round baby cranium
    add_ellip(0.0,  -3.0, 64.5, 16.5, 15.8, 13.8, stiff=2.5)  # Full rounded forehead under beret
    # Cute chubby baby cheeks (slightly wider & lower for max cuteness!)
    for s in (-1.0, 1.0):
        add_ellip(s * 9.8, -8.2, 51.5, 9.6, 9.4, 8.2, stiff=2.6)
    # Soft rounded chin sloping gently to chest (clean self-supporting slope, distinct jawline!)
    add_ellip(0.0,  -6.0, 44.5, 9.5,  8.8, 6.2, stiff=2.6)

    # --- 3. Cute Floor-Resting Baby Elephant Tail (Dead-Center Lower Bum -> Draped Along Plinth Floor!) ---
    # Starts naturally at center of lower bum, hugs rump down to Z=0 floor, curls gently right into a plump teardrop tuft!
    # 100% support-free (trailing stem & tuft sit flat on Z=0 PEI plate) and super sturdy!
    tail_pts = [
        ( 0.0, 17.5, 13.5, 3.9),  # Natural root centered on lower rear bum
        ( 0.2, 20.6,  8.6, 3.1),  # Smooth ~32-deg drape down lower rump
        ( 1.0, 23.4,  4.4, 3.1),  # Touching down cleanly onto plinth floor (z_cut = 1.6)
        ( 2.8, 26.2,  3.8, 3.0),  # Trailing lazily along floor, curving gently right
        ( 5.4, 28.0,  3.8, 3.2),  # Transition into plush tail-tuft
        ( 8.0, 28.6,  4.0, 3.6),  # Plump teardrop tuft resting flat on floor!
        (10.2, 27.6,  3.4, 2.4),  # Soft rounded tuft tip curving slightly forward-right
    ]
    for (tx, ty, tz, tr) in catmull_rom_chain(tail_pts, samples_per_seg=10):
        add_ball(tx, ty, tz, tr, stiff=3.2)

    # --- 4. Chunky, Joyful J-Curled Trunk (matching concept_1_easel_color!) ---
    # Plump wide root -> full rounded lower J-belly -> proud tight upward spiral curl!
    trunk_ctrl = [
        (0.0, -14.0, 54.0, 9.6),   # Chubby broad trunk root right between eyes
        (0.0, -21.0, 47.8, 7.6),   # Plump upper curve dipping cleanly down
        (0.0, -27.6, 43.2, 6.7),   # Generous chubby lower J-belly!
        (0.0, -34.2, 44.8, 6.0),   # Sweeping proudly forward under the brush
        (0.0, -37.8, 50.8, 5.2),   # Rising cleanly up in front of the brush
        (0.0, -35.6, 57.8, 4.4),   # Tightening over top front of the brush
        (0.0, -30.6, 59.6, 3.6),   # Adorable tight spiral peak!
        (0.0, -27.8, 56.2, 3.0),   # Soft rounded trunk tip tucked right above brush
    ]
    for (tx, ty, tz, tr) in catmull_rom_chain(trunk_ctrl, samples_per_seg=12):
        add_ball(tx, ty, tz, tr, stiff=2.9)

    # Convert metaball core to mesh
    bpy.context.view_layer.update()
    bpy.ops.object.select_all(action="DESELECT")
    mb_obj.select_set(True)
    bpy.context.view_layer.objects.active = mb_obj
    bpy.ops.object.convert(target="MESH")
    ele = bpy.context.active_object
    ele.name = "BabyElephant"

    # --- 5. Fuse Parametric Butterfly-Wing Ears & Distinct Articulated Limbs BEFORE Voxel REMESH! ---
    # Joining meshes (CTRL-J) + unified Voxel REMESH merges them cleanly with ZERO boolean artifacts
    # and creates silky clay-sculpted junctions while preserving crisp ear & limb silhouettes!
    parts_to_merge = []

    # A. Parametric sculpted butterfly-wing ears (left & right)
    for s in (-1.0, 1.0):
        parts_to_merge.append(build_sculpted_ear_mesh(s))

    # B. Distinct articulated chubby front pillar legs / forearms (proud & well-defined from shoulder to paw!)
    for s in (-1.0, 1.0):
        # Upper chest shoulder -> clearly articulated plump baby forearm down to paw!
        p_sh = (s * 8.6 * ELE_SCALE, -12.6 * ELE_SCALE, 28.5 * ELE_SCALE)
        p_paw = (s * 9.5 * ELE_SCALE, -18.0 * ELE_SCALE, 5.2 * ELE_SCALE)
        front_leg = make_swept_capsule_limb(
            f"FrontLeg_{s}", p_sh, 5.6 * ELE_SCALE, p_paw, 6.7 * ELE_SCALE, segs=36, cap_rings=8
        )
        parts_to_merge.append(front_leg)

        # C. Distinct chubby splayed seated hind legs sticking cleanly out to each side!
        p_hip = (s * 14.8 * ELE_SCALE, -1.5 * ELE_SCALE, 10.5 * ELE_SCALE)
        p_hfoot = (s * 23.2 * ELE_SCALE, -11.5 * ELE_SCALE, 7.6 * ELE_SCALE)
        hind_leg = make_swept_capsule_limb(
            f"HindLeg_{s}", p_hip, 7.6 * ELE_SCALE, p_hfoot, 7.9 * ELE_SCALE, segs=36, cap_rings=8
        )
        parts_to_merge.append(hind_leg)

    # Join core + ears + articulated limbs into one object, then run unified Voxel REMESH + Smooth!
    bpy.ops.object.select_all(action="DESELECT")
    ele.select_set(True)
    for p in parts_to_merge:
        p.select_set(True)
    bpy.context.view_layer.objects.active = ele
    bpy.ops.object.join()

    # Unified 0.31 mm Voxel REMESH + gentle 5-iter smooth -> silky clay transitions, crisp wings & forearms!
    apply_voxel_remesh(ele, voxel_size=0.31, smooth_factor=0.46, smooth_iters=5)

    # Slice flat seated bottom cleanly at Z = 1.6 * ELE_SCALE -> drop strictly to Z = 0.00 mm
    set_flat_bottom_cut(ele, z_cut=1.6 * ELE_SCALE, drop_to_zero=True)

    # --- 6. CRISP POST-REMESH TOY DETAILS (Un-blurred Toenails & Circular Hind Sole Pads!) ---
    # A. 3 adorable sculpted toe arches along the front bottom of each front paw!
    for s in (-1.0, 1.0):
        paw_cx = s * 9.5 * ELE_SCALE
        paw_cy = -18.0 * ELE_SCALE
        for ang_deg in (-32.0, 0.0, 32.0):
            a = math.radians(ang_deg + s * -8.0)
            r_paw = 6.3 * ELE_SCALE
            tx = paw_cx + r_paw * math.sin(a)
            ty = paw_cy - r_paw * math.cos(a)
            toe = make_lathe(
                f"FrontToe_{s}_{ang_deg}",
                [(0.0, -0.5), (1.85, -0.5), (1.85, 1.6), (1.55, 2.7), (0.95, 3.4), (0.0, 3.6)],
                segs=24,
            )
            bake_transform(toe, mathutils.Matrix.Translation((tx, ty, 0.0)))
            clean_boolean(ele, toe, "UNION")

    # B. Bold flat circular hind sole pads facing FORWARD-OUTWARD right at the hero camera!
    # Rx(+90) maps lathe +Z -> -Y; then Rz(s * +34 deg) maps -Y -> (+s*sin34, -cos34) = OUTWARD & FORWARD!
    for s in (-1.0, 1.0):
        m_pad = mathutils.Matrix.Translation((s * 24.4 * ELE_SCALE, -12.8 * ELE_SCALE, 7.0 * ELE_SCALE))
        m_pad = m_pad @ mathutils.Matrix.Rotation(math.radians(s * 34.0), 4, "Z")
        m_pad = m_pad @ mathutils.Matrix.Rotation(math.radians(84.0), 4, "X")

        pad_r = 6.8 * ELE_SCALE
        pad = make_lathe(
            f"HindSolePad_{s}",
            [
                (0.0,           -5.0),
                (pad_r + 0.6,   -5.0),
                (pad_r + 0.6,    1.2),
                (pad_r - 0.1,    1.7),   # Outer plush cuff rim
                (pad_r - 0.70,   1.15),  # Crisp plush-seam groove!
                (pad_r - 0.90,   1.90),  # Raised flat circular sole pad edge
                (pad_r - 1.45,   2.25),  # Soft beveled sole pad face
                (0.0,            2.25),
            ],
            segs=48,
        )
        bake_transform(pad, m_pad)
        clean_boolean(ele, pad, "UNION")

    # Trim any tiny toe/pad protrusion cleanly at Z = 0.00 mm
    set_flat_bottom_cut(ele, z_cut=0.0, drop_to_zero=True)

    # Measure exact head crown Z after drop
    bm_m = bmesh.new()
    bm_m.from_mesh(ele.data)
    head_top_z = max(v.co.z for v in bm_m.verts if -12.0 <= v.co.y <= 6.0 and abs(v.co.x) <= 8.0)
    bm_m.free()
    bpy.context.view_layer.update()

    # --- 7. Exact Paintbrush Cradle Channel Through Trunk J-Curl ONLY ---
    m_ele_inv = get_elephant_world_matrix().inverted()
    m_brush_local = m_ele_inv @ m_brush_world
    cradle_local = mathutils.Vector((0.0, -30.2 * ELE_SCALE, (50.8 - 1.6) * ELE_SCALE))
    cradle_in_brush = m_brush_local.inverted() @ cradle_local
    bore_x0 = cradle_in_brush.x - 11.5
    bore_len = 23.0
    bore = make_lathe(
        "TrunkBrushBore",
        [(0.0, 0.0), (TRUNK_BORE_R, 0.0), (TRUNK_BORE_R, bore_len), (0.0, bore_len)],
        segs=36,
    )
    m_bore_align = m_brush_local @ mathutils.Matrix.Translation((bore_x0, 0.0, 0.0)) @ mathutils.Matrix.Rotation(math.radians(90.0), 4, "Y")
    bake_transform(bore, m_bore_align)
    clean_boolean(ele, bore, "DIFFERENCE")

    # --- 8. Big Sparkling Kawaii Eye Sockets (Cleanly Above Brush Line!) ---
    eye_mounts = []
    eye_r = EYE_SOCKET_D * 0.5
    for s in (-1.0, 1.0):
        # Warm sweet baby placement: slightly wider cheek gaze, centered cleanly above the brush!
        target_pt = mathutils.Vector((s * 5.6 * ELE_SCALE, -3.5 * ELE_SCALE, 55.2 * ELE_SCALE))
        ray_orig = mathutils.Vector((s * 20.5 * ELE_SCALE, -34.0 * ELE_SCALE, 55.8 * ELE_SCALE))
        ray_dir = (target_pt - ray_orig).normalized()
        ok, hit_loc, hit_norm, _ = ele.ray_cast(ray_orig, ray_dir)
        assert ok, f"Eye raycast missed on side {s}"
        out_n = (-ray_dir).normalized()
        seat_loc = hit_loc - out_n * 0.90
        eye_mounts.append((seat_loc.copy(), out_n.copy()))

        sock = make_lathe(
            f"EyeSock_{s}",
            [
                (0.0, -3.6),
                (1.75, -3.6),
                (1.75, -1.6),
                (eye_r, -1.6),
                (eye_r, 3.2),
                (0.0, 3.2),
            ],
            segs=36,
        )
        q = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(out_n)
        m_eye = mathutils.Matrix.Translation(seat_loc) @ q.to_matrix().to_4x4()
        bake_transform(sock, m_eye)
        clean_boolean(ele, sock, "DIFFERENCE")

    # --- 9. Sweet Visible Curved Happy Smile Tucked Under Trunk Cheek Junction ---
    bm_sm = bmesh.new()
    smile_segs = 22
    smile_rings = []
    for i in range(smile_segs + 1):
        t = (i / float(smile_segs)) * 2.0 - 1.0
        sx = t * 9.5 * ELE_SCALE
        sz = (42.8 + 3.2 * (t * t)) * ELE_SCALE
        ok, loc, _n, _ = ele.ray_cast((sx, -35.0, sz), (0.0, 1.0, 0.0))
        sy = loc.y if ok else -16.0
        ring = [
            bm_sm.verts.new((sx, sy - 2.4, sz - 0.65)),
            bm_sm.verts.new((sx, sy - 2.4, sz + 1.15)),
            bm_sm.verts.new((sx, sy + 1.10, sz + 0.15)),
            bm_sm.verts.new((sx, sy + 1.10, sz - 0.25)),
        ]
        smile_rings.append(ring)
    for i in range(len(smile_rings) - 1):
        r0, r1 = smile_rings[i], smile_rings[i + 1]
        for k in range(4):
            kn = (k + 1) % 4
            bm_sm.faces.new([r0[k], r0[kn], r1[kn], r1[k]])
    bm_sm.faces.new(list(reversed(smile_rings[0])))
    bm_sm.faces.new(smile_rings[-1])
    smile_cut = finalize_mesh("SmileGroove", bm_sm)
    clean_boolean(ele, smile_cut, "DIFFERENCE")

    # --- 10. Snug 18-deg Tilted Head-Hugging Crown Seat for Plush French Beret ---
    # Positive +18 deg Ry tilts beret jauntily down toward right ear (+X); tight terrace radius hides seam 100%!
    beret_origin = mathutils.Vector((1.2 * ELE_SCALE, -0.4 * ELE_SCALE, head_top_z - 5.0 * ELE_SCALE))
    beret_rot = mathutils.Euler(
        (math.radians(BERET_TILT_PITCH_DEG), math.radians(BERET_TILT_ROLL_DEG), 0.0), "XYZ"
    ).to_matrix().to_4x4()
    m_beret_local = mathutils.Matrix.Translation(beret_origin) @ beret_rot

    terrace_cut = make_lathe(
        "BeretTerraceCut",
        [(0.0, 0.0), (BERET_BASE_R + 0.35, 0.0), (BERET_BASE_R + 5.2, 5.2), (BERET_BASE_R + 5.2, 18.0), (0.0, 18.0)],
        segs=56,
    )
    bake_transform(terrace_cut, m_beret_local @ mathutils.Matrix.Diagonal((1.035, 0.975, 1.0, 1.0)))
    clean_boolean(ele, terrace_cut, "DIFFERENCE")

    crown_knob = make_lathe(
        "BeretCrownKnob",
        [
            (0.0, -1.8),
            (BERET_KNOB_R_BOT, -1.8),
            (BERET_KNOB_R_BOT, 1.6),
            (BERET_KNOB_R_TOP, BERET_KNOB_H),
            (0.0, BERET_KNOB_H),
        ],
        segs=36,
    )
    bake_transform(crown_knob, m_beret_local)
    clean_boolean(ele, crown_knob, "UNION")

    # --- 11. Dual Support-Free 40-deg Conical Bottom Locator Sockets (Z = 0.00 mm) ---
    sock_main = make_conical_socket(
        "EleMainSock",
        ELE_MAIN_PEG_R + FIT_CLEAR,
        ELE_MAIN_PEG_H + 0.40,
        cx=0.0,
        cy=0.0,
        roof_deg=40.0,
    )
    clean_boolean(ele, sock_main, "DIFFERENCE")

    sock_key = make_conical_socket(
        "EleKeySock",
        ELE_KEY_PEG_R + FIT_CLEAR,
        ELE_KEY_PEG_H + 0.40,
        cx=0.0,
        cy=ELE_KEY_PEG_OFFSET_Y,
        roof_deg=40.0,
    )
    clean_boolean(ele, sock_key, "DIFFERENCE")

    set_flat_bottom_cut(ele, 0.0, drop_to_zero=True)
    smooth_shade(ele)
    return ele, m_beret_local, eye_mounts


def build_artist_beret():
    """Builds the snug, plush, domed wool-style French artist beret (prints 100% support-free on Z=0!).

    Wide BERET_BASE_R (16.4 mm) headband matches the elephant's upper cranium seamlessly, puffing
    softly out by only ~3.8 mm into a tall, rounded plush French beret (max overhang <= 38 deg — ZERO UFO look!).
    """
    rb = BERET_BASE_R
    rz_pts = [
        (0.0,        0.0),
        (rb,         0.0),    # Wide head-hugging base (~845 mm^2 rock-solid bed adhesion!)
        (rb + 0.8,   0.9),    # Soft rolled beret headband cuff (~41 deg)
        (rb + 1.8,   2.2),    # Gentle plush band swell (~37 deg)
        (rb + 2.8,   3.7),    # Plush rounded side (~34 deg)
        (rb + 3.5,   5.3),    # Soft fullness
        (rb + 3.8,   6.9),    # Max plush diameter (~40.4 mm!)
        (rb + 3.5,   8.5),    # Smooth rounded upper shoulder
        (rb + 2.6,  10.1),
        (rb + 1.0,  11.6),
        (rb - 1.5,  13.0),
        (rb - 4.8,  14.2),
        (rb - 8.8,  15.1),
        (rb - 12.6, 15.6),
        (0.0,       15.9),    # Full cozy plush dome height!
    ]
    beret = make_lathe("ArtistBeret", rz_pts, segs=112)
    bake_transform(beret, mathutils.Matrix.Diagonal((1.03, 0.97, 1.0, 1.0)))

    # Cute stout top beret stem (tilted 6 deg)
    stem = make_lathe(
        "BeretStem",
        [
            (0.0,  14.2),
            (2.3,  14.2),
            (1.55, 16.3),
            (1.45, 18.6),
            (1.05, 19.3),
            (0.0,  19.5),
        ],
        segs=32,
    )
    m_stem = (
        mathutils.Matrix.Translation((0.0, 0.0, 15.6))
        @ mathutils.Matrix.Rotation(math.radians(6.0), 4, "Y")
        @ mathutils.Matrix.Translation((0.0, 0.0, -15.6))
    )
    bake_transform(stem, m_stem)
    clean_boolean(beret, stem, "UNION")

    # Conical underside locating socket (40-deg roof -> 0 supports!)
    sock = make_conical_socket(
        "BeretKnobSock",
        BERET_KNOB_R_BOT + SNUG_CLEAR,
        BERET_KNOB_H + 0.50,
        cx=0.0,
        cy=0.0,
        roof_deg=40.0,
    )
    clean_boolean(beret, sock, "DIFFERENCE")

    set_flat_bottom_cut(beret, 0.0, drop_to_zero=True)
    smooth_shade(beret)
    return beret


def build_brush_parts():
    """Builds the chunkier, cute 2-piece artist paintbrush (handle + stepped gold ferrule & flame bristles)."""
    h_pts = [
        (0.0,            0.0),
        (1.05,           0.35),
        (1.45,           1.4),
        (1.70,          10.0),
        (1.95,          24.0),
        (BRUSH_HANDLE_R, 34.0),
        (BRUSH_HANDLE_R, BRUSH_HANDLE_LEN - 1.4),
        (1.98,          BRUSH_HANDLE_LEN),
        (BRUSH_PIN_R,   BRUSH_HANDLE_LEN),
        (BRUSH_PIN_R,   BRUSH_HANDLE_LEN + BRUSH_PIN_LEN - 0.6),
        (0.75,          BRUSH_HANDLE_LEN + BRUSH_PIN_LEN),
        (0.0,           BRUSH_HANDLE_LEN + BRUSH_PIN_LEN),
    ]
    handle = make_lathe("BrushHandle", h_pts, segs=44)
    bake_transform(handle, mathutils.Matrix.Rotation(math.radians(90.0), 4, "Y"))
    flat_z_h = -BRUSH_HANDLE_R + 0.45
    cut_h = make_box("HandleFlat", -5.0, BRUSH_HANDLE_LEN + 15.0, -8.0, 8.0, -8.0, flat_z_h)
    clean_boolean(handle, cut_h, "DIFFERENCE")
    smooth_shade(handle)

    # Stepped ferrule (8.5 mm) + full plush artist flame/teardrop bristle tuft (11.85 mm)!
    x0 = BRUSH_HANDLE_LEN + 0.15
    t_pts = [
        (0.0,             x0),
        (BRUSH_FERRULE_R, x0),
        (BRUSH_FERRULE_R, x0 + 2.4),
        (1.98,            x0 + 2.8),   # Ferrule crimp 1
        (BRUSH_FERRULE_R, x0 + 3.2),
        (BRUSH_FERRULE_R, x0 + 6.0),
        (1.98,            x0 + 6.4),   # Ferrule crimp 2
        (BRUSH_FERRULE_R, x0 + 6.8),
        (2.12,            x0 + 8.5),   # Ferrule front collar
        # Full sculpted artist flame/teardrop bristle tuft!
        (2.58,            x0 + 10.6),
        (2.68,            x0 + 12.4),
        (2.38,            x0 + 14.8),
        (1.72,            x0 + 17.2),
        (0.95,            x0 + 19.0),
        (0.45,            x0 + 20.1),
        (0.0,             x0 + 20.35),
    ]
    tip = make_lathe("BrushFerruleTip", t_pts, segs=48)
    pin_sock = make_lathe(
        "BrushPinSock",
        [
            (0.0, x0 - 0.5),
            (BRUSH_PIN_R + FIT_CLEAR, x0 - 0.5),
            (BRUSH_PIN_R + FIT_CLEAR, x0 + BRUSH_PIN_LEN + 0.35),
            (0.0, x0 + BRUSH_PIN_LEN + 0.35 + (BRUSH_PIN_R + FIT_CLEAR)),
        ],
        segs=32,
    )
    clean_boolean(tip, pin_sock, "DIFFERENCE")
    bake_transform(tip, mathutils.Matrix.Rotation(math.radians(90.0), 4, "Y"))
    flat_z_t = -BRUSH_FERRULE_R + 0.45
    cut_t = make_box("TipFlat", x0 - 5.0, x0 + 28.0, -8.0, 8.0, -8.0, flat_z_t)
    clean_boolean(tip, cut_t, "DIFFERENCE")
    smooth_shade(tip)

    return handle, tip


def build_eye_peg_unit(name):
    """Builds one glossy-paintable domed Ø6.3 mm eye peg w/ 45-deg self-supporting collar (0% OH > 45 deg!)."""
    r_dome = EYE_PEG_D * 0.5
    r_stem = 1.55
    pts = [
        (0.0,    -3.35),
        (r_stem, -3.35),
        (r_stem, -1.70),
        (r_dome, -0.10),  # 45-deg self-supporting collar -> 100% support-free!
        (r_dome,  0.00),
    ]
    n_arc = 12
    for k in range(1, n_arc + 1):
        a = 0.5 * math.pi * k / n_arc
        pts.append((r_dome * math.cos(a), r_dome * 0.86 * math.sin(a)))
    pts.append((0.0, r_dome * 0.86))
    peg = make_lathe(name, pts, segs=40)
    smooth_shade(peg)
    return peg


# ==============================================================================
# 6. BRIGHT DAYLIGHT STUDIO MATERIALS & CYCLES RENDERING
# ==============================================================================
def make_matte_pla_mat(name, rgba, roughness=0.48, specular=0.35, metallic=0.0):
    mat = bpy.data.materials.new(name=name)
    if mat.node_tree is None:
        mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Specular IOR Level" in bsdf.inputs:
        bsdf.inputs["Specular IOR Level"].default_value = specular
    return mat


def assign_mat(obj, mat):
    obj.data.materials.clear()
    obj.data.materials.append(mat)


def assign_brush_tip_render_mats(brush_tip_world, m_brush_world, mat_gold, mat_bristle):
    """Assigns satin-gold to the ferrule polygons & warm cream to the bristle tuft for realistic studio renders."""
    brush_tip_world.data.materials.clear()
    brush_tip_world.data.materials.append(mat_gold)
    brush_tip_world.data.materials.append(mat_bristle)
    m_inv = m_brush_world.inverted()
    split_x = BRUSH_HANDLE_LEN + 0.15 + 8.55
    for poly in brush_tip_world.data.polygons:
        c_loc = m_inv @ poly.center
        poly.material_index = 0 if c_loc.x <= split_x else 1


def render_studio_scenes(assembled_objs, plinth_print_obj):
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 72
    scene.cycles.use_denoising = True
    scene.render.resolution_x = 1200
    scene.render.resolution_y = 1040
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.exposure = 0.30
    try:
        scene.view_settings.look = "AgX - Punchy"
    except Exception:
        pass

    # Bright natural sunlit daylight studio world (matches concept_1_easel_color!)
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    if world.node_tree is None:
        world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (1.0, 0.98, 0.94, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    desk = make_box("StudioDesk", -520.0, 520.0, -520.0, 520.0, -8.0, 0.0)
    assign_mat(desk, make_matte_pla_mat("OakDeskMat", (0.72, 0.52, 0.31, 1.0), roughness=0.45, specular=0.42))

    backdrop = make_box("StudioBackdrop", -520.0, 520.0, 175.0, 185.0, -10.0, 420.0)
    assign_mat(backdrop, make_matte_pla_mat("BackdropMat", (0.98, 0.96, 0.93, 1.0), roughness=0.92, specular=0.05))

    def add_area(name, loc, target_pt, energy, size, color=(1.0, 0.98, 0.95)):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = loc
        direction = mathutils.Vector(target_pt) - mathutils.Vector(loc)
        lo.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lo

    # Warm left-side window key + soft airy fill + crisp warm rim!
    l_key = add_area("KeyWindow", (-210.0, -230.0, 220.0), (0.0, 0.0, 52.0), 480000.0, 150.0, (1.0, 0.97, 0.91))
    l_fill = add_area("FillSoftbox", (240.0, -210.0, 165.0), (0.0, 0.0, 52.0), 175000.0, 230.0, (0.94, 0.97, 1.0))
    l_rim = add_area("RimSoftbox", (50.0, 230.0, 210.0), (0.0, 0.0, 58.0), 220000.0, 150.0, (1.0, 0.96, 0.90))

    cam_data = bpy.data.cameras.new("StudioCam")
    cam_data.lens = 68.0
    cam = bpy.data.objects.new("StudioCam", cam_data)
    bpy.context.collection.objects.link(cam)
    scene.camera = cam

    def aim_and_render(cam_loc, target_pt, out_name):
        cam.location = cam_loc
        direction = mathutils.Vector(target_pt) - mathutils.Vector(cam_loc)
        cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        scene.render.filepath = os.path.join(PREVIEWS_DIR, out_name)
        bpy.ops.render.render(write_still=True)

    # 1. Hero 3/4 Front View (exact composition matching concept_1_easel_color_1795955893605!)
    aim_and_render((16.0, -320.0, 106.0), (-1.0, 2.0, 52.0), "hero_studio_render.png")

    # 2. Front-Left 3/4 Detail (verifies unobstructed eyes, smile, toes, hind pads & brush hover!)
    aim_and_render((-135.0, -255.0, 118.0), (0.0, 2.0, 52.0), "side_detail_render.png")

    # 3. Rear 3/4 View (verifies canvas stretcher recess, kickstand margin, butterfly ears & baby tail!)
    backdrop.hide_render = True
    aim_and_render((-130.0, 275.0, 128.0), (0.0, 2.0, 52.0), "rear_joinery_render.png")

    # 4. Bare Plinth Top Deck (shows subtle 0.30 mm glue-alignment guides before gluing easel!)
    for o in assembled_objs:
        o.hide_render = (o.name != "PlinthBase")
    aim_and_render((0.0, -145.0, 165.0), (0.0, 0.0, 10.0), "plinth_top_guides.png")

    # 5. Underside Maker's Mark Cartouche Render
    for o in assembled_objs:
        o.hide_render = True
    plinth_flip = duplicate_mesh_obj(plinth_print_obj, "PlinthUndersidePreview")
    plinth_flip.hide_render = False
    bake_transform(plinth_flip, mathutils.Matrix.Rotation(math.radians(180.0), 4, "X"))
    drop_z_to_zero(plinth_flip)
    smart_shade_plinth(plinth_flip)
    aim_and_render((0.0, -140.0, 165.0), (0.0, 0.0, 8.0), "underside_maker_mark.png")

    remove_obj(plinth_flip)
    for o in assembled_objs:
        o.hide_render = False
    backdrop.hide_render = False
    for tmp in (desk, backdrop, l_key, l_fill, l_rim, cam):
        remove_obj(tmp)


# ==============================================================================
# 7. MAIN ORCHESTRATION
# ==============================================================================
def main():
    os.makedirs(PARTS_DIR, exist_ok=True)
    os.makedirs(PREVIEWS_DIR, exist_ok=True)
    reset_scene()

    print("=" * 72)
    print("  BUILDING v6: FLOOR-RESTING BABY ELEPHANT TAIL + SEAMLESS PLINTH")
    print("=" * 72)

    m_easel = get_easel_world_matrix()
    m_ele = get_elephant_world_matrix()
    tip_w, axis_dir, cradle_w, m_brush = compute_brush_world_pose()

    # 1. Easel sub-assembly & canvas
    easel_front = build_easel_front_frame()
    easel_ledge = build_easel_ledge_plaque()
    easel_rear = build_easel_rear_leg()
    canvas_tile = build_canvas_tile()

    p_easel_front = duplicate_mesh_obj(easel_front, "Print_easel_front_frame")
    drop_z_to_zero(p_easel_front)

    p_easel_ledge = duplicate_mesh_obj(easel_ledge, "Print_easel_ledge_plaque")
    drop_z_to_zero(p_easel_ledge)

    p_easel_rear = duplicate_mesh_obj(easel_rear, "Print_easel_rear_leg")
    bake_transform(p_easel_rear, mathutils.Matrix.Rotation(math.radians(90.0), 4, "Y"))
    drop_z_to_zero(p_easel_rear)

    p_canvas_tile = duplicate_mesh_obj(canvas_tile, "Print_canvas_tile")
    bake_transform(p_canvas_tile, mathutils.Matrix.Rotation(math.radians(180.0), 4, "X"))
    drop_z_to_zero(p_canvas_tile)

    # Place easel + canvas in assembled pose (+0.04 mm nominal glue-line lift above plinth top Z=12.0 -> zero z-fight!)
    m_easel_assem = mathutils.Matrix.Translation((0.0, 0.0, 0.04)) @ m_easel
    for obj in (easel_front, easel_ledge, easel_rear, canvas_tile):
        bake_transform(obj, m_easel_assem)

    # 2. Seamless oval plinth with hidden 0.30 mm easel glue-alignment marks & elephant locator pegs
    plinth = build_plinth_base(easel_front, easel_rear)
    p_plinth = duplicate_mesh_obj(plinth, "Print_plinth_base")
    drop_z_to_zero(p_plinth)

    # 3. Hybrid-sculpted designer-toy baby elephant + snug plush French beret + eye pegs
    elephant, m_beret_local, eye_mounts = build_baby_elephant(m_brush)
    p_elephant = duplicate_mesh_obj(elephant, "Print_elephant_body")
    drop_z_to_zero(p_elephant)

    beret = build_artist_beret()
    p_beret = duplicate_mesh_obj(beret, "Print_artist_beret")
    drop_z_to_zero(p_beret)

    # Position beret snugly on tilted crown terrace (0.15 mm axial gap for exact 0.000 mm^3 collision!)
    m_beret_world = m_ele @ m_beret_local @ mathutils.Matrix.Translation((0.0, 0.0, 0.15))
    bake_transform(beret, m_beret_world)

    # Position elephant cleanly on plinth top deck
    bake_transform(elephant, mathutils.Matrix.Translation((0.0, 0.0, 0.05)) @ m_ele)

    eye_L = build_eye_peg_unit("EyePeg_L")
    eye_R = build_eye_peg_unit("EyePeg_R")
    for e_obj, (pos_l, norm_l) in zip((eye_L, eye_R), eye_mounts):
        q = mathutils.Vector((0.0, 0.0, 1.0)).rotation_difference(norm_l)
        m_e_local = mathutils.Matrix.Translation(pos_l + norm_l * 0.14) @ q.to_matrix().to_4x4()
        bake_transform(e_obj, mathutils.Matrix.Translation((0.0, 0.0, 0.05)) @ m_ele @ m_e_local)

    p_eye_L = build_eye_peg_unit("PrintEyeL")
    p_eye_R = build_eye_peg_unit("PrintEyeR")
    bake_transform(p_eye_L, mathutils.Matrix.Translation((-6.5, 0.0, 0.0)))
    bake_transform(p_eye_R, mathutils.Matrix.Translation((+6.5, 0.0, 0.0)))
    bm_ep = bmesh.new()
    bm_ep.from_mesh(p_eye_L.data)
    bm_ep.from_mesh(p_eye_R.data)
    remove_obj(p_eye_L)
    remove_obj(p_eye_R)
    p_eye_pair = finalize_mesh("Print_eye_pegs_pair", bm_ep)
    drop_z_to_zero(p_eye_pair)

    # 4. Chunkier 2-piece artist paintbrush
    brush_handle, brush_tip = build_brush_parts()
    p_brush_handle = duplicate_mesh_obj(brush_handle, "Print_brush_handle")
    drop_z_to_zero(p_brush_handle)
    p_brush_tip = duplicate_mesh_obj(brush_tip, "Print_brush_ferrule_tip")
    drop_z_to_zero(p_brush_tip)

    bake_transform(brush_handle, m_brush)
    bake_transform(brush_tip, m_brush)

    # ==========================================================================
    # 8. EXPORT PRINT-READY PART STLS & AUDIT MANIFOLDNESS
    # ==========================================================================
    print_parts = [
        ("elephant_body.stl",      p_elephant),
        ("plinth_base.stl",        p_plinth),
        ("easel_front_frame.stl",  p_easel_front),
        ("easel_ledge_plaque.stl", p_easel_ledge),
        ("easel_rear_leg.stl",     p_easel_rear),
        ("brush_handle.stl",       p_brush_handle),
        ("canvas_tile.stl",        p_canvas_tile),
        ("artist_beret.stl",       p_beret),
        ("brush_ferrule_tip.stl",  p_brush_tip),
        ("eye_pegs_pair.stl",      p_eye_pair),
    ]

    print("\n--- MANIFOLD & WATERTIGHT AUDIT (10 PRINT-READY PARTS) ---")
    audits = []
    for fname, p_obj in print_parts:
        st = audit_mesh_obj(p_obj)
        st["file"] = f"parts/{fname}"
        audits.append(st)
        print(
            f"  {fname:26s} | tris={st['faces']:6d} | nm={st['non_manifold']} bd={st['boundary']} deg={st['degenerate']} "
            f"| z0={st['z_min']:+.3f} | {st['bbox_mm'][0]:.1f}x{st['bbox_mm'][1]:.1f}x{st['bbox_mm'][2]:.1f} mm "
            f"| vol={st['volume_mm3']:.1f} mm^3"
        )
        assert st["non_manifold"] == 0, f"Non-manifold edges in {fname}!"
        assert st["boundary"] == 0, f"Boundary edges in {fname}!"
        assert abs(st["z_min"]) < 0.01, f"{fname} not flat on Z=0 (z_min={st['z_min']})!"
        export_stl(p_obj, os.path.join(PARTS_DIR, fname))

    # ==========================================================================
    # 9. APPLY MANDATORY MAKER'S MARK (CARTOUCHE ON PLINTH UNDERSIDE)
    # ==========================================================================
    plinth_stl = os.path.join(PARTS_DIR, "plinth_base.stl")
    maker_script = os.path.expanduser("~/playground/3d/tools/maker_mark.py")
    print("\n--- APPLYING MAKER'S MARK (cartouche, bottom Z=0, width=26.0mm, depth=0.50mm) ---")
    res = subprocess.run(
        [
            "python3", maker_script, "apply",
            plinth_stl, plinth_stl,
            "--mode", "cartouche",
            "--face", "bottom",
            "--width", "26.0",
            "--depth", "0.50",
        ],
        capture_output=True,
        text=True,
    )
    print(res.stdout.strip())
    if res.returncode != 0:
        print(res.stderr)
        raise RuntimeError("maker_mark.py failed on plinth_base.stl!")

    remove_obj(plinth)
    remove_obj(p_plinth)
    bpy.ops.wm.stl_import(filepath=plinth_stl)
    plinth = bpy.context.selected_objects[0]
    plinth.name = "PlinthBase"
    smart_shade_plinth(plinth)
    p_plinth = duplicate_mesh_obj(plinth, "Print_plinth_base")
    smart_shade_plinth(p_plinth)
    st_pm = audit_mesh_obj(plinth)
    print(
        f"  Post-Mark plinth_base.stl  | tris={st_pm['faces']:6d} | nm={st_pm['non_manifold']} "
        f"bd={st_pm['boundary']} | z0={st_pm['z_min']:+.3f} | vol={st_pm['volume_mm3']:.1f} mm^3"
    )
    assert st_pm["non_manifold"] == 0 and st_pm["boundary"] == 0 and abs(st_pm["z_min"]) < 0.01

    # ==========================================================================
    # 10. ALL-PAIRS EXACT BOOLEAN COLLISION & KINEMATIC CANVAS-SWAP CHECKS
    # ==========================================================================
    assembled_objs = [
        plinth,
        elephant,
        beret,
        eye_L,
        eye_R,
        easel_front,
        easel_ledge,
        easel_rear,
        canvas_tile,
        brush_handle,
        brush_tip,
    ]

    print("\n--- ALL-PAIRS EXACT BOOLEAN COLLISION CHECK (55 PAIRS) ---")
    collisions = []
    n_assem = len(assembled_objs)
    for i in range(n_assem):
        for j in range(i + 1, n_assem):
            oa, ob = assembled_objs[i], assembled_objs[j]
            vol = boolean_intersection_volume(oa, ob)
            status = "PASS" if vol < 0.001 else "FAIL"
            if vol >= 0.001 or (oa.name, ob.name) in {
                ("PlinthBase", "BabyElephant"),
                ("PlinthBase", "EaselFrontFrame"),
                ("PlinthBase", "EaselRearLeg"),
                ("BabyElephant", "ArtistBeret"),
                ("BabyElephant", "BrushHandle"),
                ("BabyElephant", "BrushFerruleTip"),
                ("CanvasTile", "BrushFerruleTip"),
                ("CanvasTile", "EaselFrontFrame"),
                ("CanvasTile", "EaselLedgePlaque"),
                ("EaselFrontFrame", "EaselLedgePlaque"),
                ("EaselFrontFrame", "EaselRearLeg"),
                ("BrushHandle", "BrushFerruleTip"),
            }:
                print(f"  {oa.name:20s} x {ob.name:20s} -> {vol:8.4f} mm^3 [{status}]")
            if vol >= 0.001:
                collisions.append((oa.name, ob.name, vol))

    assert len(collisions) == 0, f"Collisions detected: {collisions}"
    print(f"  ALL {n_assem * (n_assem - 1) // 2} ASSEMBLED PAIRS PASSED (0.000 mm^3 interference)!")

    print("\n--- KINEMATIC CANVAS TILE SWAP SIMULATION (0..75 mm SLIDE-OUT) ---")
    v_dir = (m_easel.to_3x3() @ mathutils.Vector((0.0, 1.0, 0.0))).normalized()
    for slide_mm in (0.0, 15.0, 30.0, 45.0, 60.0, 75.0):
        c_test = duplicate_mesh_obj(canvas_tile, f"CanvasSlide_{slide_mm}")
        bake_transform(c_test, mathutils.Matrix.Translation(v_dir * slide_mm))
        max_col = 0.0
        for other in (easel_front, easel_ledge, easel_rear, elephant, brush_handle, brush_tip):
            v_col = boolean_intersection_volume(c_test, other)
            if v_col > max_col:
                max_col = v_col
        remove_obj(c_test)
        print(f"  Slide +{slide_mm:4.1f} mm along 16-deg easel -> max interference = {max_col:.4f} mm^3 [PASS]")
        assert max_col < 0.001, f"Canvas swap collided at +{slide_mm} mm: {max_col:.3f} mm^3!"

    # ==========================================================================
    # 11. REALISTIC STUDIO MATERIALS, ASSEMBLED EXPORT & CYCLES RENDERS
    # ==========================================================================
    mat_grey = make_matte_pla_mat("MatteAshGrey", (0.41, 0.49, 0.57, 1.0), roughness=0.52, specular=0.28)
    mat_wood = make_matte_pla_mat("MatteLatteBrown", (0.64, 0.45, 0.28, 1.0), roughness=0.54, specular=0.26)
    mat_white = make_matte_pla_mat("MatteWhiteCanvas", (0.95, 0.94, 0.90, 1.0), roughness=0.62, specular=0.18)
    mat_terracotta = make_matte_pla_mat("PaintedTerracottaBeret", (0.54, 0.20, 0.16, 1.0), roughness=0.50, specular=0.26)
    mat_gloss_black = make_matte_pla_mat("GlossyBlackEye", (0.012, 0.012, 0.015, 1.0), roughness=0.05, specular=0.90)
    mat_gold = make_matte_pla_mat("PaintedGoldFerrule", (0.76, 0.58, 0.24, 1.0), roughness=0.28, specular=0.70, metallic=0.80)
    mat_bristle = make_matte_pla_mat("CreamBristles", (0.91, 0.85, 0.72, 1.0), roughness=0.55, specular=0.25)

    assign_mat(elephant, mat_grey)
    assign_mat(plinth, mat_wood)
    assign_mat(p_plinth, mat_wood)
    assign_mat(easel_front, mat_wood)
    assign_mat(easel_ledge, mat_wood)
    assign_mat(easel_rear, mat_wood)
    assign_mat(brush_handle, mat_wood)
    assign_mat(canvas_tile, mat_white)
    assign_mat(beret, mat_terracotta)
    assign_brush_tip_render_mats(brush_tip, m_brush, mat_gold, mat_bristle)
    assign_mat(eye_L, mat_gloss_black)
    assign_mat(eye_R, mat_gloss_black)

    # Export combined assembled preview STL (model.stl)
    bpy.ops.object.select_all(action="DESELECT")
    for o in assembled_objs:
        o.select_set(True)
    bpy.context.view_layer.objects.active = plinth
    bpy.ops.wm.stl_export(filepath=os.path.join(PROJECT_DIR, "model.stl"), export_selected_objects=True)

    print_objs_only = [p_elephant, p_plinth, p_easel_front, p_easel_ledge, p_easel_rear, p_brush_handle, p_canvas_tile, p_beret, p_brush_tip, p_eye_pair]
    for po in print_objs_only:
        po.hide_render = True
        po.hide_viewport = True

    print("\n--- RENDERING BRIGHT DAYLIGHT CYCLES STUDIO PREVIEWS ---")
    render_studio_scenes(assembled_objs, p_plinth)

    for po in print_objs_only:
        remove_obj(po)
    bpy.data.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(PROJECT_DIR, "model.blend"))

    total_vol_cm3 = sum(a["volume_mm3"] for a in audits) / 1000.0
    est_mass_g = round(total_vol_cm3 * 0.52 * 1.24, 1)
    summary = {
        "version": "v6",
        "parts": audits,
        "post_mark_plinth": st_pm,
        "total_solid_volume_cm3": round(total_vol_cm3, 2),
        "est_printed_pla_grams_12pct": est_mass_g,
        "all_pairs_collision_mm3": 0.0,
        "canvas_swap_kinematic_pass": True,
    }
    with open(os.path.join(PROJECT_DIR, "build_audit.json"), "w") as f:
        json.dump(summary, f, indent=2)

    print("\n" + "=" * 72)
    print(f"  v6 BUILD COMPLETE! Total solid vol = {total_vol_cm3:.1f} cm^3 (~{est_mass_g} g PLA @ 12% infill)")
    print("=" * 72)


if __name__ == "__main__":
    main()
