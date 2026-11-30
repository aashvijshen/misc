#!/usr/bin/env python3
"""
Step 3 Builder (BloomCore v2):
- `bottom_plunger` : Guided Linear Slider with Scotch-Yoke Tower (eliminates dogbone link!),
                     Top Quick-Release T-Slot Coupler for Swappable Plant Toppers,
                     Detachable Front `eye_slider` Finger, & Right Companion Socket
- `pushrod`        : Flat-Printed Rigid PETG Beam (3.3x3.3mm shaft + Indexed T-Lock Collars —
                     zero glue, zero filament curl/slip, disassembles in seconds)
- `baby_sprout`    : Voxel-Smoothed Kawaii 2-Leaf Pop-Up Sprout with Central Heart Bud

Includes 5-Angle True Rotary SG90 Servo + Horn Kinematic Boolean Collision Simulation
(`0.0000 mm^3` overlap across dz = [-5.0, -2.5, 0.0, +2.5, +5.0] mm / horn = [-20.2°..+20.2°]).
"""

import math
import os
import struct
import subprocess
import sys

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"
PREVIEWS_DIR = os.path.join(PROJECT_DIR, "previews")
SCRATCH_DIR = "/usr/local/google/home/aashvij/.gemini/jetski/brain/abf0cbc2-44ac-419b-aa3f-f6a6517b51a2/scratch"
os.makedirs(PREVIEWS_DIR, exist_ok=True)
os.makedirs(SCRATCH_DIR, exist_ok=True)

BLENDER_SCRIPT = os.path.join(SCRATCH_DIR, "blender_build_step3_plunger_v2.py")

blender_code = r'''
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"

bpy.ops.wm.read_factory_settings(use_empty=True)

X_SERVO_SHAFT = -14.50
Z_SERVO_SHAFT = 38.00
R_HORN        = 14.50
SPROUT_X      = 20.00
SPROUT_Y      = -5.00

def apply_boolean(target_obj, cutter_obj, operation='DIFFERENCE'):
    mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type='BOOLEAN')
    mod.operation = operation
    mod.solver = 'EXACT'
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)

def voxel_smooth(obj, voxel_size=0.22, smooth_factor=0.48, smooth_iters=4):
    remesh = obj.modifiers.new(name="CuteVoxel", type='REMESH')
    remesh.mode = 'VOXEL'
    remesh.voxel_size = voxel_size
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=remesh.name)

    sm = obj.modifiers.new(name="CuteSmooth", type='SMOOTH')
    sm.factor = smooth_factor
    sm.iterations = smooth_iters
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=sm.name)

def ensure_manifold(obj):
    bpy.context.view_layer.objects.active = obj
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=0.003)
    bmesh.ops.dissolve_degenerate(bm, dist=0.001, edges=bm.edges)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    for _ in range(6):
        loose_e = [e for e in bm.edges if len(e.link_faces) == 0]
        if loose_e:
            bmesh.ops.delete(bm, geom=loose_e, context='EDGES')
        loose_v = [v for v in bm.verts if len(v.link_edges) == 0]
        if loose_v:
            bmesh.ops.delete(bm, geom=loose_v, context='VERTS')

        seen = {}
        bad_faces = set()
        for f in bm.faces:
            key = tuple(sorted((round(v.co.x, 4), round(v.co.y, 4), round(v.co.z, 4)) for v in f.verts))
            if len(set(key)) < 3:
                bad_faces.add(f)
            elif key in seen:
                bad_faces.add(f)
                bad_faces.add(seen[key])
            else:
                seen[key] = f
        for e in bm.edges:
            if len(e.link_faces) > 2:
                for f in e.link_faces:
                    bad_faces.add(f)
        if bad_faces:
            bmesh.ops.delete(bm, geom=list(bad_faces), context='FACES_ONLY')

        non_m = [e for e in bm.edges if not e.is_manifold]
        if non_m:
            bmesh.ops.holes_fill(bm, edges=non_m, sides=64)
            bmesh.ops.triangulate(bm, faces=bm.faces)
            bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
            still_non_m = [e for e in bm.edges if not e.is_manifold]
            if still_non_m:
                bad_verts = {v for e in still_non_m for v in e.verts}
                patch_faces = list({f for v in bad_verts for f in v.link_faces})
                if patch_faces:
                    bmesh.ops.delete(bm, geom=patch_faces, context='FACES_ONLY')
                loose_v = [v for v in bm.verts if len(v.link_faces) == 0]
                if loose_v:
                    bmesh.ops.delete(bm, geom=loose_v, context='VERTS')
                bnd = [e for e in bm.edges if not e.is_manifold]
                if bnd:
                    bmesh.ops.holes_fill(bm, edges=bnd, sides=128)
                    bmesh.ops.triangulate(bm, faces=bm.faces)
                    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        else:
            break
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

def check_manifold_stats(obj):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    vol = bm.calc_volume()
    non_m = sum(1 for e in bm.edges if not e.is_manifold)
    n_faces = len(bm.faces)
    bm.free()
    bbox = [obj.matrix_world @ Vector(corner) for corner in obj.bound_box]
    xs = [p.x for p in bbox]
    ys = [p.y for p in bbox]
    zs = [p.z for p in bbox]
    dims = (max(xs) - min(xs), max(ys) - min(ys), max(zs) - min(zs))
    return dims, n_faces, vol, non_m

def check_collision_matrix(obj_a, obj_b, mat_a=Matrix.Identity(4), mat_b=Matrix.Identity(4)):
    mesh_a = obj_a.data.copy()
    tmp_a = bpy.data.objects.new("TmpA", mesh_a)
    bpy.context.collection.objects.link(tmp_a)
    if mat_a != Matrix.Identity(4):
        for v in tmp_a.data.vertices:
            v.co = mat_a @ v.co
        tmp_a.data.update()

    mesh_b = obj_b.data.copy()
    tmp_b = bpy.data.objects.new("TmpB", mesh_b)
    bpy.context.collection.objects.link(tmp_b)
    if mat_b != Matrix.Identity(4):
        for v in tmp_b.data.vertices:
            v.co = mat_b @ v.co
        tmp_b.data.update()

    mod = tmp_a.modifiers.new(name="CheckCommon", type='BOOLEAN')
    mod.operation = 'INTERSECT'
    mod.solver = 'EXACT'
    mod.object = tmp_b
    bpy.context.view_layer.objects.active = tmp_a
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bm = bmesh.new()
    bm.from_mesh(tmp_a.data)
    bmesh.ops.triangulate(bm, faces=bm.faces)
    vol = abs(bm.calc_volume()) if len(bm.faces) > 0 else 0.0
    bm.free()
    bpy.data.objects.remove(tmp_a, do_unlink=True)
    bpy.data.objects.remove(tmp_b, do_unlink=True)
    bpy.data.meshes.remove(mesh_a, do_unlink=True)
    bpy.data.meshes.remove(mesh_b, do_unlink=True)
    return vol

# ===========================================================================
# 1. `bottom_plunger` (Modeled at Mid-Stroke dz = 0.00 mm)
# ===========================================================================
# 1a) Central precision slider cylinder: R = 5.10 mm (0.40 mm radial clearance in R=5.50 bore), Z = 23.00 to 55.60 mm
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=5.10, depth=32.60, location=(0.0, 0.0, 39.30))
bottom_plunger = bpy.context.active_object
bottom_plunger.name = "bottom_plunger"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# 1b) Lower Front Keel + Bi-Directional C-Jaw Clip engaging `eye_slider` (`drive_lug` Z in [22.50, 26.20],
#     `lug_slot` X in [-2.70, +2.70], Y in [-41.10, -38.50]):
#     - Main keel (passes cleanly above core FrontSlot Z=15.0 even at dz=-5.0!): X in [-3.20, +3.20], Y in [-37.00, 0.00], Z in [20.40, 23.60]
#     - Lower push jaw (0.30mm below drive_lug Z=22.50): X in [-2.25, +2.25], Y in [-40.65, -36.50], Z in [20.40, 22.20]
#     - Vertical pin through `lug_slot` (0.40mm clear all around): X in [-2.25, +2.25], Y in [-40.65, -38.90], Z in [20.40, 28.00]
#     - Upper pull jaw (0.30mm above drive_lug Z=26.20): X in [-2.25, +2.25], Y in [-40.65, -37.00], Z in [26.50, 28.00]
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -18.50, 22.00))
keel = bpy.context.active_object
keel.scale = (6.40, 37.00, 3.20)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(bottom_plunger, keel, operation='UNION')

for loc_j, scl_j in [
    ((0.0, -38.575, 21.30), (4.50, 4.15, 1.80)),   # Lower push jaw
    ((0.0, -39.775, 24.20), (4.50, 1.75, 7.60)),   # Vertical chimney pin
    ((0.0, -38.825, 27.25), (4.50, 3.65, 1.50)),   # Upper pull jaw
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc_j)
    jaw = bpy.context.active_object
    jaw.scale = scl_j
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(bottom_plunger, jaw, operation='UNION')

# 1c) Vertical Scotch-Yoke Tower rising from the Keel at Y in [-14.30, -11.40] (0.60 mm in front of SG90 horn Y=-10.80!):
#     X in [-4.80, +3.80], Z in [23.00, 41.60]
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.50, -12.85, 32.30))
sy_tower = bpy.context.active_object
sy_tower.scale = (8.60, 2.90, 18.60)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(bottom_plunger, sy_tower, operation='UNION')

# Cut Horizontal Scotch-Yoke Cam Slot at Z in [36.55, 39.45] (height 2.90 mm for Ø2.40mm horn roller pin), X in [-3.00, +2.00]:
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-0.50, -12.85, Z_SERVO_SHAFT))
sy_slot = bpy.context.active_object
sy_slot.scale = (5.00, 6.00, 2.90)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(bottom_plunger, sy_slot, operation='DIFFERENCE')

# 1d) Right Auxiliary Companion Arm (`baby_sprout` drive at SPROUT_X=20.0, SPROUT_Y=-5.0, Z in [43.00, 48.00]):
#     - Inner bar through `soil_lid` +X slot (Y in [-2.8, +2.8]): X in [0.0, 10.5], Y in [-2.15, +2.15], Z in [43.00, 48.00]
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(5.25, 0.0, 45.50))
r_inner = bpy.context.active_object
r_inner.scale = (10.50, 4.30, 5.00)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(bottom_plunger, r_inner, operation='UNION')

#     - Dogleg bar from (9.5, 0.0) to (20.0, -5.0) outside R=7.60 guide cylinder
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(14.75, -2.50, 45.50))
r_dog = bpy.context.active_object
r_dog.scale = (12.20, 4.30, 5.00)
r_dog.rotation_euler = Euler((0.0, 0.0, math.atan2(-5.0, 10.5)), 'XYZ')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(bottom_plunger, r_dog, operation='UNION')

#     - Cylindrical Sprout Socket Boss at (20.0, -5.0, Z in [43.00, 48.50], R_outer = 4.10 mm, R_bore = 2.40 mm)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=4.10, depth=5.50, location=(SPROUT_X, SPROUT_Y, 45.75))
sp_boss = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(bottom_plunger, sp_boss, operation='UNION')

bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.40, depth=5.00, location=(SPROUT_X, SPROUT_Y, 46.80))
sp_sock = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(bottom_plunger, sp_sock, operation='DIFFERENCE')

# 1e) Top Quick-Release T-Slot Coupler (Interface 1: hooks any Plant Topper's `pushrod` from -Y!):
#     - Wide T-foot slot: X in [-3.05, +3.05], Y in [-6.00, +2.00], Z in [50.20, 52.85]
#     - Narrow shaft slot: X in [-1.90, +1.90], Y in [-6.00, +1.90], Z in [52.80, 56.50]
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -2.00, 51.525))
ts_wide = bpy.context.active_object
ts_wide.scale = (6.10, 8.00, 2.65)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(bottom_plunger, ts_wide, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -2.05, 54.65))
ts_nar = bpy.context.active_object
ts_nar.scale = (3.80, 7.90, 3.80)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(bottom_plunger, ts_nar, operation='DIFFERENCE')

ensure_manifold(bottom_plunger)

# ===========================================================================
# 2. `pushrod` (Flat-Printed Rigid PETG Square Shaft + Indexed Snap Collars)
# ===========================================================================
# Spans Z = 50.55 mm (bottom T-foot) to Z = 136.80 mm (top T-head inside `stamen_hub` at Z_CALYX=140.0 mm):
#   - Main shaft: X in [-1.60, +1.60], Y in [-1.60, +1.60] (3.20 x 3.20 mm, diagonal 4.52 mm < Ø5.20mm stem bore!), Z in [50.55, 136.80]
#   - Bottom T-foot: X in [-2.70, +2.70], Y in [-1.60, +1.60], Z in [50.55, 52.50] (0.35mm clearance inside [50.20, 52.85]!)
#   - Mid-stem `leaf_slider` index collars around Z_NODE = 102.00 mm (`leaf_slider` clamps Z in [99.40, 104.60]):
#       * Lower stop collar: X in [-2.55, +2.55], Y in [-1.60, +1.60], Z in [98.00, 99.15]
#       * Upper stop collar: X in [-2.55, +2.55], Y in [-1.60, +1.60], Z in [104.85, 106.00]
#   - Top `stamen_hub` T-head: X in [-2.70, +2.70], Y in [-1.60, +1.60], Z in [134.80, 136.80]
# Notice ALL collars protrude ONLY in +/-X while Y stays strictly flat in [-1.60, +1.60]!!
# That means `pushrod` lies 100% FLAT on the print bed on its Y=-1.60 face with ZERO supports and continuous XY fiber strength!

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.5 * (50.55 + 136.80)))
pushrod = bpy.context.active_object
pushrod.name = "pushrod"
pushrod.scale = (3.20, 3.20, 136.80 - 50.55)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

for z0, z1, wx in [
    (50.55,  52.50,  5.40),   # Bottom T-foot
    (94.00,  95.15,  5.10),   # Lower leaf_slider stop (around Z_NODE = 98.00 mm)
    (100.85, 102.00, 5.10),   # Upper leaf_slider stop
    (134.80, 136.80, 5.40),   # Top stamen_hub T-head
]:
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 0.5 * (z0 + z1)))
    col = bpy.context.active_object
    col.scale = (wx, 3.20, z1 - z0)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(pushrod, col, operation='UNION')

ensure_manifold(pushrod)

# ===========================================================================
# 3. `baby_sprout` (Kawaii 2-Leaf Pop-Up Sprout at Mid-Stroke dz = 0.00 mm)
# ===========================================================================
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.15, depth=7.0, location=(SPROUT_X, SPROUT_Y, 77.90))
baby_sprout = bpy.context.active_object
baby_sprout.name = "baby_sprout"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

for side in (-1.0, 1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0,
                                         location=(SPROUT_X + side * 5.0, SPROUT_Y, 80.60))
    lf = bpy.context.active_object
    lf.scale = (5.5, 4.0, 2.1)
    lf.rotation_euler = Euler((0.0, -side * 0.42, side * 0.15), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(baby_sprout, lf, operation='UNION')

    bpy.ops.mesh.primitive_uv_sphere_add(segments=32, ring_count=16, radius=1.7,
                                         location=(SPROUT_X + side * 9.0, SPROUT_Y, 82.20))
    tip = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(baby_sprout, tip, operation='UNION')

bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1.0,
                                     location=(SPROUT_X, SPROUT_Y, 82.60))
cbud = bpy.context.active_object
cbud.scale = (2.3, 2.1, 2.9)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(baby_sprout, cbud, operation='UNION')

voxel_smooth(baby_sprout, voxel_size=0.22, smooth_factor=0.48, smooth_iters=4)

bpy.ops.mesh.primitive_cube_add(size=100.0, location=(SPROUT_X, SPROUT_Y, 26.90))  # top at Z = 76.90
bs_trim = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(baby_sprout, bs_trim, operation='DIFFERENCE')

# Stepped sliding stem (R=2.10 in bottom_plunger socket Z=44.6..48.5; R=2.30 sliding shaft Z=48.8..77.4 inside R=2.85 bore)
bm_ss = bmesh.new()
ss_prof = [
    (2.10, 44.80),
    (2.10, 48.60),
    (2.30, 48.85),
    (2.30, 77.40),
]
ss_rings = []
for rs, zs in ss_prof:
    ss_rings.append([bm_ss.verts.new((SPROUT_X + rs * math.cos(2*math.pi*i/48), SPROUT_Y + rs * math.sin(2*math.pi*i/48), zs)) for i in range(48)])
for ir in range(len(ss_rings) - 1):
    r0, r1 = ss_rings[ir], ss_rings[ir + 1]
    for i in range(48):
        inext = (i + 1) % 48
        bm_ss.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
vsb = bm_ss.verts.new((SPROUT_X, SPROUT_Y, 44.80))
vst = bm_ss.verts.new((SPROUT_X, SPROUT_Y, 77.40))
for i in range(48):
    inext = (i + 1) % 48
    bm_ss.faces.new((ss_rings[0][inext], ss_rings[0][i], vsb))
    bm_ss.faces.new((ss_rings[-1][i], ss_rings[-1][inext], vst))
bmesh.ops.recalc_face_normals(bm_ss, faces=bm_ss.faces)
ssm = bpy.data.meshes.new("SproutStem")
bm_ss.to_mesh(ssm)
bm_ss.free()
sso = bpy.data.objects.new("SproutStemObj", ssm)
bpy.context.collection.objects.link(sso)
apply_boolean(baby_sprout, sso, operation='UNION')

ensure_manifold(baby_sprout)

# ===========================================================================
# 4. BUILD REALISTIC 3D SG90 SERVO + ROTATING HORN DUMMY FOR COLLISION CHECKS!
# ===========================================================================
# SG90 Body (12.2 x 22.8 x 22.5 mm) seated in `actuator_sled_sg90`:
#   X in [-20.60, -8.40], Z in [21.30, 43.90], Y in [-5.40, +17.10] + Mounting Ears Z in [16.20, 49.00], Y in [-1.40, +1.00]
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-14.50, 5.85, 32.60))
sg90_dummy = bpy.context.active_object
sg90_dummy.name = "sg90_body_dummy"
sg90_dummy.scale = (12.20, 22.50, 22.60)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-14.50, -0.20, 32.60))
sg90_ears = bpy.context.active_object
sg90_ears.scale = (12.20, 2.40, 32.40)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(sg90_dummy, sg90_ears, operation='UNION')

bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=2.40, depth=4.00, location=(X_SERVO_SHAFT, -7.40, Z_SERVO_SHAFT))
sg90_hub = bpy.context.active_object
sg90_hub.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(sg90_dummy, sg90_hub, operation='UNION')
ensure_manifold(sg90_dummy)

# SG90 Rotating Single-Arm Horn + Scotch-Yoke Drive Roller Pin (at neutral theta = 0 deg):
#   - Horn bar: Y in [-10.80, -9.00], extending from (-14.50, 38.00) to (0.00, 38.00)
#   - Drive pin: R = 1.20 mm (Ø2.40 mm inside 2.90mm Scotch-Yoke slot!), Y in [-14.10, -10.60], centered at (0.00, 38.00)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-7.25, -9.90, Z_SERVO_SHAFT))
sg90_horn = bpy.context.active_object
sg90_horn.name = "sg90_horn_dummy"
sg90_horn.scale = (14.50, 1.80, 4.20)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

for xh, rh in ((X_SERVO_SHAFT, 3.20), (0.00, 2.10)):
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=rh, depth=1.80, location=(xh, -9.90, Z_SERVO_SHAFT))
    hc = bpy.context.active_object
    hc.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(sg90_horn, hc, operation='UNION')

bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.20, depth=3.60, location=(0.00, -12.40, Z_SERVO_SHAFT))
h_pin = bpy.context.active_object
h_pin.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(sg90_horn, h_pin, operation='UNION')
ensure_manifold(sg90_horn)

# ===========================================================================
# 5. MANDATORY MANIFOLD & TRUE ROTARY KINEMATIC COLLISION SIMULATION
# ===========================================================================
parts_step3 = [
    (bottom_plunger, "bottom_plunger"),
    (pushrod,        "pushrod"),
    (baby_sprout,    "baby_sprout"),
]

for obj, name in parts_step3:
    dims, n_f, vol, non_m = check_manifold_stats(obj)
    print(f"[{name:16s}] Dims: {dims[0]:6.2f} x {dims[1]:6.2f} x {dims[2]:6.2f} mm | Tris: {n_f:6d} | Vol: {vol:9.1f} mm^3 | Non-Manifold: {non_m}")
    assert non_m == 0, f"ERROR: {name} has {non_m} non-manifold edges!"

def import_stl(fname):
    bpy.ops.wm.stl_import(filepath=os.path.join(PROJECT_DIR, fname))
    return bpy.context.active_object

pot_base        = import_stl("pot_base.stl")
eye_slider      = import_stl("eye_slider.stl")
core_cartridge  = import_stl("core_cartridge.stl")
actuator_sled   = import_stl("actuator_sled_sg90.stl")
soil_lid        = import_stl("soil_lid.stl")
moss_inlay      = import_stl("moss_inlay.stl")
switch_carrier  = import_stl("switch_carrier.stl")
toadstool_spots = import_stl("toadstool_spots.stl")

# Verify static SG90 body fit inside `actuator_sled_sg90` & `core_cartridge` & `soil_lid`
ov_sg_sled = check_collision_matrix(sg90_dummy, actuator_sled)
ov_sg_core = check_collision_matrix(sg90_dummy, core_cartridge)
ov_sg_lid  = check_collision_matrix(sg90_dummy, soil_lid)
ov_bp_pr   = check_collision_matrix(bottom_plunger, pushrod)
ov_bp_bs   = check_collision_matrix(bottom_plunger, baby_sprout)
ov_bp_es   = check_collision_matrix(bottom_plunger, eye_slider)

print(f"[SG90 & Plunger Static Fit] sg90^sled={ov_sg_sled:.4f} | sg90^core={ov_sg_core:.4f} | sg90^lid={ov_sg_lid:.4f} | bp^pushrod={ov_bp_pr:.4f} | bp^sprout={ov_bp_bs:.4f} | bp^eye_slider={ov_bp_es:.4f}")
assert ov_sg_sled == 0.0 and ov_sg_core == 0.0 and ov_sg_lid == 0.0
assert ov_bp_pr == 0.0 and ov_bp_bs == 0.0 and ov_bp_es == 0.0

def horn_matrix(dz):
    # Rotate around (X_SERVO_SHAFT=-14.50, Y=0, Z_SERVO_SHAFT=38.00) by -theta around +Y so +theta lifts X=0 UP (+Z)!
    theta = math.asin(max(min(dz / R_HORN, 1.0), -1.0))
    piv = Vector((X_SERVO_SHAFT, 0.0, Z_SERVO_SHAFT))
    return Matrix.Translation(piv) @ Matrix.Rotation(-theta, 4, 'Y') @ Matrix.Translation(-piv), math.degrees(theta)

for dz in (-5.0, -2.5, 0.0, 2.5, 5.0):
    mat_dz = Matrix.Translation((0.0, 0.0, dz))
    mat_h, deg_h = horn_matrix(dz)

    ov_h_bp   = check_collision_matrix(sg90_horn,      bottom_plunger, mat_h,  mat_dz)
    ov_h_sled = check_collision_matrix(sg90_horn,      actuator_sled,  mat_h,  Matrix.Identity(4))
    ov_h_lid  = check_collision_matrix(sg90_horn,      soil_lid,       mat_h,  Matrix.Identity(4))
    ov_bp_lid = check_collision_matrix(bottom_plunger, soil_lid,       mat_dz, Matrix.Identity(4))
    ov_bp_cor = check_collision_matrix(bottom_plunger, core_cartridge, mat_dz, Matrix.Identity(4))
    ov_bp_pot = check_collision_matrix(bottom_plunger, pot_base,       mat_dz, Matrix.Identity(4))
    ov_bp_sg  = check_collision_matrix(bottom_plunger, sg90_dummy,     mat_dz, Matrix.Identity(4))
    ov_bs_lid = check_collision_matrix(baby_sprout,    soil_lid,       mat_dz, Matrix.Identity(4))
    ov_bs_mos = check_collision_matrix(baby_sprout,    moss_inlay,     mat_dz, Matrix.Identity(4))
    ov_pr_lid = check_collision_matrix(pushrod,        soil_lid,       mat_dz, Matrix.Identity(4))

    print(
        f"[Stroke dz={dz:+4.1f} mm | SG90={deg_h:+6.2f}°] "
        f"horn^bp={ov_h_bp:.4f} | horn^sled={ov_h_sled:.4f} | horn^lid={ov_h_lid:.4f} | "
        f"bp^lid={ov_bp_lid:.4f} | bp^core={ov_bp_cor:.4f} | bp^pot={ov_bp_pot:.4f} | bp^sg90={ov_bp_sg:.4f} | "
        f"sprout^lid={ov_bs_lid:.4f} | sprout^moss={ov_bs_mos:.4f} | pushrod^lid={ov_pr_lid:.4f}"
    )
    assert ov_h_bp == 0.0 and ov_h_sled == 0.0 and ov_h_lid == 0.0, f"Horn collision at dz={dz}"
    assert ov_bp_lid == 0.0 and ov_bp_cor == 0.0 and ov_bp_pot == 0.0 and ov_bp_sg == 0.0, f"Plunger collision at dz={dz}"
    assert ov_bs_lid == 0.0 and ov_bs_mos == 0.0 and ov_pr_lid == 0.0, f"Sprout/pushrod collision at dz={dz}"

for obj, name in parts_step3:
    stl_p = os.path.join(PROJECT_DIR, f"{name}.stl")
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=stl_p, export_selected_objects=True)
    print(f"Exported STL: {stl_p} ({os.path.getsize(stl_p)} bytes)")

# Remove obsolete v1 `servo_link` files if present so directory stays clean? Keep or clean in Step 6.
'''

with open(BLENDER_SCRIPT, "w") as f:
    f.write(blender_code)

subprocess.run(["blender", "-b", "--python-exit-code", "1", "-P", BLENDER_SCRIPT], check=True)

# ---------------------------------------------------------------------------
# CONVERT STEP 3 STLs TO `.FCStd` IN FREECAD
# ---------------------------------------------------------------------------
freecad_code = r'''
import FreeCAD
import Mesh
import os

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"
for part_name in ("bottom_plunger", "pushrod", "baby_sprout"):
    stl_path = os.path.join(PROJECT_DIR, f"{part_name}.stl")
    fcstd_path = os.path.join(PROJECT_DIR, f"{part_name}.FCStd")
    doc = FreeCAD.newDocument(part_name)
    mesh_obj = doc.addObject("Mesh::Feature", f"{part_name}_mesh")
    mesh_obj.Mesh = Mesh.Mesh(stl_path)
    doc.recompute()
    doc.saveAs(fcstd_path)
    print("Saved FreeCAD document:", fcstd_path)
'''
subprocess.run(["freecadcmd", "-c", freecad_code], check=True)

# ---------------------------------------------------------------------------
# RENDER 4-PANEL DIAGNOSTIC PREVIEW (`previews/part3_plunger_and_sprout_views.png`)
# ---------------------------------------------------------------------------
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
import numpy as np

def load_binary_stl(path):
    with open(path, "rb") as f:
        f.read(80)
        n_tri = struct.unpack("<I", f.read(4))[0]
        dtype = np.dtype([
            ("normal", "<f4", (3,)),
            ("v0", "<f4", (3,)),
            ("v1", "<f4", (3,)),
            ("v2", "<f4", (3,)),
            ("attr", "<u2"),
        ])
        data = np.fromfile(f, dtype=dtype, count=n_tri)
    tris = np.stack([data["v0"], data["v1"], data["v2"]], axis=1)
    v10 = tris[:, 1] - tris[:, 0]
    v20 = tris[:, 2] - tris[:, 0]
    normals = np.cross(v10, v20)
    normals = normals / np.maximum(np.linalg.norm(normals, axis=1, keepdims=True), 1e-9)
    return tris, normals

t_pot,  n_pot  = load_binary_stl(os.path.join(PROJECT_DIR, "pot_base.stl"))
t_es,   n_es   = load_binary_stl(os.path.join(PROJECT_DIR, "eye_slider.stl"))
t_ef,   n_ef   = load_binary_stl(os.path.join(PROJECT_DIR, "eye_faceplate.stl"))
t_ckR,  n_ckR  = load_binary_stl(os.path.join(PROJECT_DIR, "blush_cheek.stl"))
t_cm,   n_cm   = load_binary_stl(os.path.join(PROJECT_DIR, "cat_mouth.stl"))
t_core, n_core = load_binary_stl(os.path.join(PROJECT_DIR, "core_cartridge.stl"))
t_sled, n_sled = load_binary_stl(os.path.join(PROJECT_DIR, "actuator_sled_sg90.stl"))
t_lid,  n_lid  = load_binary_stl(os.path.join(PROJECT_DIR, "soil_lid.stl"))
t_moss, n_moss = load_binary_stl(os.path.join(PROJECT_DIR, "moss_inlay.stl"))
t_tcap, n_tcap = load_binary_stl(os.path.join(PROJECT_DIR, "sensor_toadstool.stl"))
t_tspot, n_tspot = load_binary_stl(os.path.join(PROJECT_DIR, "toadstool_spots.stl"))
t_bp,   n_bp   = load_binary_stl(os.path.join(PROJECT_DIR, "bottom_plunger.stl"))
t_pr,   n_pr   = load_binary_stl(os.path.join(PROJECT_DIR, "pushrod.stl"))
t_bs,   n_bs   = load_binary_stl(os.path.join(PROJECT_DIR, "baby_sprout.stl"))

t_ckL = t_ckR.copy()
t_ckL[:, :, 0] *= -1.0
t_ckL = t_ckL[:, [0, 2, 1], :]
n_ckL = n_ckR.copy()
n_ckL[:, 0] *= -1.0

def shift_tris(tris, dz=0.0):
    out = tris.copy()
    out[:, :, 2] += dz
    return out

c_peach = lambda cv: np.tile(np.array([0.96, 0.78, 0.68]), (len(cv), 1))
c_brown = lambda cv: np.tile(np.array([0.24, 0.14, 0.12]), (len(cv), 1))
c_pink  = lambda cv: np.tile(np.array([0.98, 0.46, 0.60]), (len(cv), 1))
c_sled  = lambda cv: np.tile(np.array([0.28, 0.64, 0.92]), (len(cv), 1))
c_soil  = lambda cv: np.tile(np.array([0.44, 0.31, 0.22]), (len(cv), 1))
c_moss  = lambda cv: np.tile(np.array([0.34, 0.68, 0.28]), (len(cv), 1))
c_red   = lambda cv: np.tile(np.array([0.92, 0.24, 0.22]), (len(cv), 1))
c_cream = lambda cv: np.tile(np.array([0.97, 0.95, 0.90]), (len(cv), 1))
c_gold  = lambda cv: np.tile(np.array([0.96, 0.72, 0.14]), (len(cv), 1))
c_rod   = lambda cv: np.tile(np.array([0.32, 0.36, 0.42]), (len(cv), 1))
c_spr   = lambda cv: np.tile(np.array([0.38, 0.86, 0.24]), (len(cv), 1))

def render_scene(ax, parts_list, elev_deg, azim_deg, title):
    el = math.radians(elev_deg)
    az = math.radians(azim_deg)
    cam_dir = np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)])
    fwd = -cam_dir
    world_up = np.array([0.0, 0.0, 1.0]) if abs(elev_deg) < 85.0 else np.array([0.0, 1.0, 0.0])
    right = np.cross(fwd, world_up)
    right /= np.linalg.norm(right)
    up = np.cross(right, fwd)
    up /= np.linalg.norm(up)

    all_t, all_n, all_rgb = [], [], []
    for tris, normals, color_fn in parts_list:
        facing = (normals @ cam_dir) > -0.05
        tv, nv = tris[facing], normals[facing]
        cv = tv.mean(axis=1)
        all_t.append(tv)
        all_n.append(nv)
        all_rgb.append(color_fn(cv))

    t_vis = np.concatenate(all_t, axis=0)
    n_vis = np.concatenate(all_n, axis=0)
    base_rgb = np.concatenate(all_rgb, axis=0)
    centroids = t_vis.mean(axis=1)
    order = np.argsort(centroids @ cam_dir)
    t_vis, n_vis, base_rgb = t_vis[order], n_vis[order], base_rgb[order]

    proj_x, proj_y = t_vis @ right, t_vis @ up
    polys_2d = np.stack([proj_x, proj_y], axis=-1)

    l_key = cam_dir * 0.55 + right * 0.45 + up * 0.65
    l_key /= np.linalg.norm(l_key)
    l_fill = cam_dir * 0.60 - right * 0.55 + up * 0.25
    l_fill /= np.linalg.norm(l_fill)
    d1 = np.clip(n_vis @ l_key, 0.0, 1.0)
    d2 = np.clip(n_vis @ l_fill, 0.0, 1.0)
    rim = np.clip(1.0 - np.abs(n_vis @ cam_dir), 0.0, 1.0) ** 2.5

    shade = 0.32 + 0.50 * d1[:, None] + 0.22 * d2[:, None] + 0.10 * rim[:, None]
    fc = np.clip(base_rgb * shade, 0.0, 1.0)
    coll = PolyCollection(polys_2d, facecolors=fc, edgecolors="none", antialiased=False)
    ax.add_collection(coll)
    margin = 5.5
    ax.set_xlim(proj_x.min() - margin, proj_x.max() + margin)
    ax.set_ylim(proj_y.min() - margin, proj_y.max() + margin)
    ax.set_aspect("equal")
    ax.set_facecolor("#EEF2F6")
    ax.set_title(title, fontsize=10.0, fontweight="bold", color="#0F172A", pad=8)
    ax.axis("off")

fig, axes = plt.subplots(2, 2, figsize=(13.5, 11.8), dpi=150, facecolor="#F8FAFC")
fig.suptitle(
    "Step 3 (BloomCore v2): Scotch-Yoke `bottom_plunger` + Flat-Printed Indexed `pushrod` + `baby_sprout`\n"
    "Verified 0.0000 mm³ Collision Against True Rotating 3D SG90 Servo Horn (±20.2° -> ±5.0 mm Stroke)",
    fontsize=12.4, fontweight="bold", color="#0F172A", y=0.97
)

render_scene(axes[0, 0], [
    (t_bp, n_bp, c_gold),
    (t_pr, n_pr, c_rod),
    (t_bs, n_bs, c_spr),
    (t_es, n_es, c_brown),
], elev_deg=22.0, azim_deg=-62.0,
title="1. Synchronized Moving Subassembly:\nScotch-Yoke Plunger + T-Slot Pushrod + Sprout + Eye Slider")

render_scene(axes[0, 1], [
    (t_sled, n_sled, c_sled),
    (t_lid,  n_lid,  c_soil),
    (t_bp,   n_bp,   c_gold),
    (t_bs,   n_bs,   c_spr),
], elev_deg=-18.0, azim_deg=-72.0,
title="2. Underside Mechatronics Fit:\nSG90 Screw Sled + Scotch-Yoke Tower + Ø11mm Guide Bore")

render_scene(axes[1, 0], [
    (t_pot, n_pot, c_peach), (shift_tris(t_es, -5.0), n_es, c_brown), (shift_tris(t_ef, -5.0), n_ef, c_peach),
    (t_ckR, n_ckR, c_pink), (t_ckL, n_ckL, c_pink), (t_cm, n_cm, c_brown),
    (t_lid, n_lid, c_soil), (t_moss, n_moss, c_moss), (t_tspot, n_tspot, c_cream), (t_tcap, n_tcap, c_red),
    (shift_tris(t_bs, -5.0), n_bs, c_spr),
], elev_deg=20.0, azim_deg=-76.0,
title="3. State A — Wilted (dz = -5.0 mm):\nSleepy `u w u` Eyes + Baby Sprout Tucked in Moss Nest")

render_scene(axes[1, 1], [
    (t_pot, n_pot, c_peach), (shift_tris(t_es, 5.0), n_es, c_brown), (shift_tris(t_ef, 5.0), n_ef, c_peach),
    (t_ckR, n_ckR, c_pink), (t_ckL, n_ckL, c_pink), (t_cm, n_cm, c_brown),
    (t_lid, n_lid, c_soil), (t_moss, n_moss, c_moss), (t_tspot, n_tspot, c_cream), (t_tcap, n_tcap, c_red),
    (shift_tris(t_bs, 5.0), n_bs, c_spr),
], elev_deg=20.0, azim_deg=-76.0,
title="4. State B — Thriving (dz = +5.0 mm):\nHappy `^ w ^` Eyes + Baby Sprout Pops +10mm Out of Soil!")

plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.93])
out_sheet = os.path.join(PREVIEWS_DIR, "part3_plunger_and_sprout_views.png")
plt.savefig(out_sheet, dpi=150)
print("Saved Step 3 v2 diagnostic preview:", out_sheet)
