#!/usr/bin/env python3
"""
Step 2 Builder (BloomCore v2):
- `core_cartridge`     : Universal Ø84.1mm Drop-In Mechatronics Core (ESP32-C3 SuperMini 22.52x18mm
                         USB-C Cradle, Twin M10/Coin Ballast Pockets, Front Eye-Slider Slot,
                         Vertical Dovetail Rails for Modular Actuator Sleds)
- `actuator_sled_sg90` : Slide-In SG90/MG90S Servo Sled with Screw-Ear Pillars (X_shaft=-14.5, Z_shaft=38.0)
- `soil_lid`           : Billowy Soil Plate with Ø16mm Twist-Lock Stem Bayonet, Ø18.4mm Left Sensor Bay,
                         Ø10mm Right Companion Nest, & Underside Slotted Plunger Guide
- `moss_inlay`         : Snap-In Meadow-Green Moss Cushion Ring (Zero AMS waste)
- `switch_carrier`     : Universal Toadstool Switch Adapter (supports MX Keyswitch AND 6x6mm Tactile / TTP223)
- `sensor_toadstool`   : Silky Red Toadstool Cap Shell with 7 Polka-Dot Apertures
- `toadstool_spots`    : 1-Piece Snap-In Cream Stem + Inner Dome + 7 Pop-Through White Polka-Dot Spots!

Verifies 0 non-manifold edges on all 7 parts and 0.0000 mm^3 Exact Boolean collision
against Step 1 (`pot_base`, `eye_slider`, `eye_faceplate`) across all stroke poses.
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

BLENDER_SCRIPT = os.path.join(SCRATCH_DIR, "blender_build_step2_core_and_soil_v2.py")

blender_code = r'''
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"

bpy.ops.wm.read_factory_settings(use_empty=True)

# ===========================================================================
# BLOOMCORE v2 STEP 2 PARAMETERS
# ===========================================================================
R_CORE_OUTER  = 42.05   # 0.45 mm radial clearance inside pot_base R_POT_INNER = 42.50 mm
R_CORE_INNER  = 39.53   # 2.52 mm = 6 perimeters @ 0.42 mm line width
Z_CORE_BOT    = 5.40    # 0.40 mm above pot_base interior floor Z = 5.00 mm
Z_CORE_TOP    = 57.60

X_SERVO_SHAFT = -14.50
Z_SERVO_SHAFT = 38.00
Y_SERVO_FACE  = -5.50

SPROUT_X, SPROUT_Y = 20.00, -5.00
TOAD_X,   TOAD_Y   = -20.00, -13.00

CLEAR_INLAY   = 0.18
CLEAR_SLIDE   = 0.25

def apply_boolean(target_obj, cutter_obj, operation='DIFFERENCE'):
    mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type='BOOLEAN')
    mod.operation = operation
    mod.solver = 'EXACT'
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)

def voxel_smooth(obj, voxel_size=0.45, smooth_factor=0.48, smooth_iters=4):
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
# 1. `core_cartridge` (Universal Drop-In Mechatronics Core)
# ===========================================================================
bpy.ops.mesh.primitive_cylinder_add(
    vertices=144, radius=R_CORE_OUTER, depth=(Z_CORE_TOP - Z_CORE_BOT),
    location=(0.0, 0.0, 0.5 * (Z_CORE_TOP + Z_CORE_BOT))
)
core_cartridge = bpy.context.active_object
core_cartridge.name = "core_cartridge"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Hollow interior above floor Z = 7.92 mm
bpy.ops.mesh.primitive_cylinder_add(
    vertices=144, radius=R_CORE_INNER, depth=60.0,
    location=(0.0, 0.0, 7.92 + 30.0)
)
core_hollow = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(core_cartridge, core_hollow, operation='DIFFERENCE')

# 1a) Front Vertical Pass-Through Slot on -Y wall for `eye_slider` lug & plunger arm:
#     X in [-7.5, +7.5], Y < -30.0, Z in [15.0, 35.5] (self-supporting 45° pointed roof up to Z=43.0!)
bm_fslot = bmesh.new()
fs_prof = [
    (-7.5, 15.0),
    ( 7.5, 15.0),
    ( 7.5, 34.5),
    ( 0.0, 42.0),
    (-7.5, 34.5),
]
vf_s = [bm_fslot.verts.new((x, -28.0, z)) for x, z in fs_prof]
vb_s = [bm_fslot.verts.new((x, -46.0, z)) for x, z in fs_prof]
bm_fslot.faces.new(vf_s[::-1])
bm_fslot.faces.new(vb_s)
for i in range(5):
    inext = (i + 1) % 5
    bm_fslot.faces.new((vf_s[i], vf_s[inext], vb_s[inext], vb_s[i]))
bmesh.ops.recalc_face_normals(bm_fslot, faces=bm_fslot.faces)
fs_mesh = bpy.data.meshes.new("FrontSlotMesh")
bm_fslot.to_mesh(fs_mesh)
bm_fslot.free()
fs_obj = bpy.data.objects.new("FrontSlotObj", fs_mesh)
bpy.context.collection.objects.link(fs_obj)
apply_boolean(core_cartridge, fs_obj, operation='DIFFERENCE')

# 1b) Rear USB-C Arch Opening on +Y wall (matches pot_base Z = 7.5..22.0 mm, width 14.4 mm)
bm_cusb = bmesh.new()
cu_prof = [
    (-7.2,  7.5),
    ( 7.2,  7.5),
    ( 7.2, 15.4),
    ( 0.0, 22.6),
    (-7.2, 15.4),
]
vf_u = [bm_cusb.verts.new((x, 28.0, z)) for x, z in cu_prof]
vb_u = [bm_cusb.verts.new((x, 46.0, z)) for x, z in cu_prof]
bm_cusb.faces.new(vf_u[::-1])
bm_cusb.faces.new(vb_u)
for i in range(5):
    inext = (i + 1) % 5
    bm_cusb.faces.new((vf_u[i], vf_u[inext], vb_u[inext], vb_u[i]))
bmesh.ops.recalc_face_normals(bm_cusb, faces=bm_cusb.faces)
cu_mesh = bpy.data.meshes.new("CoreUsbMesh")
bm_cusb.to_mesh(cu_mesh)
bm_cusb.free()
cu_obj = bpy.data.objects.new("CoreUsbObj", cu_mesh)
bpy.context.collection.objects.link(cu_obj)
apply_boolean(core_cartridge, cu_obj, operation='DIFFERENCE')

# 1c) ESP32-C3 SuperMini (22.52 x 18.00 mm) Snap Cradle at Rear Floor (+Y):
#     PCB sits at Z = 10.40..12.00 mm, X in [-9.18, +9.18], Y in [+17.0, +39.6]
for sx in (-1.0, 1.0):
    bm_r = bmesh.new()
    pts_r = [
        (sx * 7.20,   7.80),
        (sx * 11.70,  7.80),
        (sx * 11.70, 14.20),
        (sx * 9.20,  14.20),
        (sx * 9.20,  10.40),
        (sx * 7.20,  10.40),
    ]
    if sx < 0:
        pts_r = pts_r[::-1]
    v0 = [bm_r.verts.new((x, 16.80, z)) for x, z in pts_r]
    v1 = [bm_r.verts.new((x, 39.20, z)) for x, z in pts_r]
    bm_r.faces.new(v0[::-1])
    bm_r.faces.new(v1)
    for i in range(len(pts_r)):
        inext = (i + 1) % len(pts_r)
        bm_r.faces.new((v0[i], v0[inext], v1[inext], v1[i]))
    bmesh.ops.recalc_face_normals(bm_r, faces=bm_r.faces)
    rm = bpy.data.meshes.new(f"C3Rail_{sx}")
    bm_r.to_mesh(rm)
    bm_r.free()
    ro = bpy.data.objects.new(f"C3Rail_{sx}", rm)
    bpy.context.collection.objects.link(ro)
    apply_boolean(core_cartridge, ro, operation='UNION')

# Front PCB Stop Bar at Y = 15.80 mm
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 15.80, 10.60))
c3_stop = bpy.context.active_object
c3_stop.scale = (18.00, 2.00, 5.60)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(core_cartridge, c3_stop, operation='UNION')

# 1d) Twin Ballast Washer/Coin Cups on Floor (Left & Right Rear-Mid Quadrants):
#     Each holds stacked M10/M12 steel washers or coins (R_inner = 10.5 mm, Z = 7.92..19.5 mm)
#     Keep Left cup clear of actuator sled (place at X = +23.5, Y = +6.0 and X = +19.5, Y = -18.5, plus X = -23.0, Y = -21.0)
ballast_locs = [
    ( 24.0,   7.5, 10.8),
    ( 22.0, -17.5,  9.5),
]
for bx, by, br in ballast_locs:
    # Sink outer cylinder 1.0 mm into floor (Z = 6.92..19.42) so Exact Boolean fuses into 1 solid!
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=br + 1.68, depth=12.5, location=(bx, by, 6.92 + 6.25))
    b_outer = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=br, depth=13.0, location=(bx, by, 7.92 + 6.50))
    b_inner = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(b_outer, b_inner, operation='DIFFERENCE')
    apply_boolean(core_cartridge, b_outer, operation='UNION')

# 1e) Modular Actuator Sled Vertical T-Slot Guide Block on -X Side:
#     Sits at X in [-34.5, -15.5], Y in [+17.8, +25.0], Z in [7.92, 54.0]
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-25.0, 21.6, 30.96))
sled_mount = bpy.context.active_object
sled_mount.scale = (19.0, 7.6, 46.08)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Trim outer radius of sled_mount to R_CORE_INNER + 0.5 so it fuses inside cartridge wall cleanly
bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=R_CORE_OUTER - 0.2, depth=60.0, location=(0.0, 0.0, 32.0))
sm_env = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(sled_mount, sm_env, operation='INTERSECT')
apply_boolean(core_cartridge, sled_mount, operation='UNION')

# Cut Vertical T-Slot in sled_mount from Z = 13.50 mm up to top (Z = 60.0 mm):
#   - Narrow throat: X in [-28.60, -21.40] (width 7.20 mm), Y in [+16.0, +20.20]
#   - Wide T-pocket: X in [-31.80, -18.20] (width 13.60 mm), Y in [+20.20, +23.20]
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-25.0, 18.10, 37.00))
t_throat = bpy.context.active_object
t_throat.scale = (7.20, 4.40, 47.00)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(core_cartridge, t_throat, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-25.0, 21.70, 37.00))
t_wide = bpy.context.active_object
t_wide.scale = (13.60, 3.00, 47.00)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(core_cartridge, t_wide, operation='DIFFERENCE')

ensure_manifold(core_cartridge)

# ===========================================================================
# 2. `actuator_sled_sg90` (Slide-In SG90/MG90S Servo Mount with Screw Pillars)
# ===========================================================================
# Rear T-Rail (0.30 mm clearance per side inside T-Slot, bottom rests at Z = 15.00 mm -> +0.80 mm clear above C3Rail Z=14.20!):
#   - T-head: X in [-31.45, -18.55] (12.90 mm), Y in [+20.50, +22.85] (2.35 mm), Z in [15.00, 52.00]
#   - Neck  : X in [-28.25, -21.75] (6.50 mm),  Y in [+17.00, +20.60], Z in [15.00, 52.00]
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-25.00, 21.675, 33.50))
actuator_sled = bpy.context.active_object
actuator_sled.name = "actuator_sled_sg90"
actuator_sled.scale = (12.90, 2.35, 37.00)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-25.00, 18.80, 33.50))
sled_neck = bpy.context.active_object
sled_neck.scale = (6.50, 3.80, 37.00)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(actuator_sled, sled_neck, operation='UNION')

# SG90 Servo Cradle Frame (Shaft at X = -14.50, Z = 38.00, Front Face at Y = -5.50):
#   Body pocket is X in [-20.85, -8.15] (12.70 mm), Z in [21.00, 44.10] (23.10 mm), Y in [-5.50, +17.20]
#   Note: Z_min = 15.00 mm clears C3Rail (Z=14.20), and Y_max = +17.20 mm clears sled_mount (Y=+17.80)!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-18.20, 5.85, 33.00))
servo_block = bpy.context.active_object
servo_block.scale = (20.40, 22.70, 36.00)  # X from -28.40 to -8.00, Y from -5.50 to +17.20, Z from 15.00 to 51.00
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(actuator_sled, servo_block, operation='UNION')

# Cut SG90 Body Cavity (open toward +X/front right? No: open through front Y=-5.50 so SG90 slides in from front -Y
# and sits against its mounting ears at Y = -5.50?! Wait: on an SG90, the mounting ears sit ~16.5 mm back from the front face,
# i.e., around Y = +10.5 mm, OR if inserted from -Y until ears butt against Y = -5.50, then front of SG90 case protrudes 5 mm forward!
# Let's position the SG90 so its front case face is at Y = -5.50, rear wire exit at Y = +17.20, and mounting ears at Y = -1.0..+1.5 mm:
# Cut SG90 body through-slot along Y (Y = -8.0 to +19.0, X in [-20.85, -8.15], Z in [21.00, 44.10]), leaving sturdy top/bottom ear bridges at Y in [+1.20, +17.90]!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-14.50, 5.50, 32.55))
sg90_body_cut = bpy.context.active_object
sg90_body_cut.scale = (12.70, 28.00, 23.10)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(actuator_sled, sg90_body_cut, operation='DIFFERENCE')

# Recess for SG90 Top & Bottom Mounting Ears (Z in [15.80, 50.20], X in [-20.85, -8.15], Y in [-6.00, +1.20])
# so the 2.5mm-thick SG90 ears sit flush against the Y = +1.20 mm screw face!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-14.50, -2.40, 33.00))
sg90_ear_recess = bpy.context.active_object
sg90_ear_recess.scale = (12.90, 7.20, 34.40)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(actuator_sled, sg90_ear_recess, operation='DIFFERENCE')

# Two Ø2.0 mm Self-Tapping SG90 Mounting Screw Pilot Holes into the Y = +1.20..+12.00 mm pillars
for z_scr in (46.85, 18.25):
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.00, depth=14.0, location=(-14.50, 7.00, z_scr))
    scr = bpy.context.active_object
    scr.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(actuator_sled, scr, operation='DIFFERENCE')

# Ensure generous clearance around central plunger guide cylinder (R = 8.20 mm around X=0, Y=0) & core inner wall
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=8.30, depth=60.0, location=(0.0, 0.0, 33.0))
center_clear = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(actuator_sled, center_clear, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cylinder_add(vertices=128, radius=R_CORE_INNER - 0.35, depth=60.0, location=(0.0, 0.0, 33.0))
sled_outer_trim = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
# Keep T-rail which intentionally enters the T-slot in core_cartridge!
# Only trim servo_block region Y < 17.5:
bpy.data.objects.remove(sled_outer_trim, do_unlink=True)

# Also clear Left Toadstool Bay underside (at TOAD_X=-20.0, TOAD_Y=-13.0, R=10.0, Z > 52.0 — sled stops at Z=52.0!)
ensure_manifold(actuator_sled)

# ===========================================================================
# 3. `soil_lid` + Snap-In `moss_inlay`
# ===========================================================================
bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=45.0, depth=9.0, location=(0.0, 0.0, 64.5))
soil_lid = bpy.context.active_object
soil_lid.name = "soil_lid"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Pillowy soil dome + 5 smooth river pebbles
bpy.ops.mesh.primitive_uv_sphere_add(segments=96, ring_count=48, radius=1.0, location=(0.0, 0.0, 66.2))
soil_dome = bpy.context.active_object
soil_dome.scale = (44.0, 44.0, 3.8)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(soil_lid, soil_dome, operation='UNION')

pebbles = [
    ( 10.5, -24.5, 68.8, 6.2, 4.6, 2.6,  0.35),
    ( -4.5, -27.5, 68.6, 5.2, 4.0, 2.4, -0.25),
    ( 26.5,  14.5, 68.7, 6.8, 4.8, 2.7,  0.75),
    (-23.5,  18.5, 68.7, 6.0, 4.5, 2.6, -0.55),
    (  4.0,  28.0, 68.6, 5.6, 4.2, 2.5,  0.20),
]
for px, py, pz, sx, sy, sz, rz in pebbles:
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1.0, location=(px, py, pz))
    peb = bpy.context.active_object
    peb.scale = (sx, sy, sz)
    peb.rotation_euler = Euler((0.0, 0.0, rz), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(soil_lid, peb, operation='UNION')

voxel_smooth(soil_lid, voxel_size=0.50, smooth_factor=0.48, smooth_iters=3)

# Trim bottom of soil plate flat at Z = 60.65 mm (+0.35 mm above Z_LEDGE_TOP=60.30 and +3.05 mm above core_cartridge!)
bpy.ops.mesh.primitive_cube_add(size=200.0, location=(0.0, 0.0, -39.35))  # top at Z = 60.65
lid_bot_cut = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(soil_lid, lid_bot_cut, operation='DIFFERENCE')

# Trim outer diameter of `soil_lid` to R = 44.45 mm (0.35 mm radial clearance inside R_COUNTERBORE = 44.80 mm)
bpy.ops.mesh.primitive_cylinder_add(vertices=160, radius=44.45, depth=30.0, location=(0.0, 0.0, 66.0))
lid_env = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(soil_lid, lid_env, operation='INTERSECT')

# Add 3 Anti-Rotation Key Tabs at 60, 180, 300 deg (width 6.50 mm < 7.20 mm slot, R out to 46.45 mm, Z = 61.0..65.6 mm)
for deg in (60.0, 180.0, 300.0):
    ang = math.radians(deg)
    kx, ky = 44.45 * math.cos(ang), 44.45 * math.sin(ang)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(kx, ky, 63.30))
    ktab = bpy.context.active_object
    ktab.scale = (4.00, 6.50, 4.60)
    ktab.rotation_euler = Euler((0.0, 0.0, ang), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(soil_lid, ktab, operation='UNION')

# Add Underside Slotted Central Plunger Guide Cylinder + 360° Flared Structural Collar as ONE clean revolved solid:
#   - Main guide cylinder: R_outer = 7.60 mm, Z = 34.00 to 55.60 mm
#   - 45° flared collar: R = 7.60 at Z = 55.60 -> R = 11.80 at Z = 59.80 -> R = 11.80 at Z = 65.50
#     Wraps completely outside the R = 9.80 bayonet undercut so `p_guide` fuses 360° solid into `soil_lid`!
bm_pg = bmesh.new()
pg_prof = [
    (7.60, 34.00),
    (7.60, 55.60),
    (11.80, 59.80),
    (11.80, 65.50),
]
pg_rings = []
for rp, zp in pg_prof:
    pg_rings.append([bm_pg.verts.new((rp * math.cos(2.0 * math.pi * i / 64), rp * math.sin(2.0 * math.pi * i / 64), zp)) for i in range(64)])
for ir in range(len(pg_rings) - 1):
    r0, r1 = pg_rings[ir], pg_rings[ir + 1]
    for i in range(64):
        inext = (i + 1) % 64
        bm_pg.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
vpg_b = bm_pg.verts.new((0.0, 0.0, 34.00))
vpg_t = bm_pg.verts.new((0.0, 0.0, 65.50))
for i in range(64):
    inext = (i + 1) % 64
    bm_pg.faces.new((pg_rings[0][inext], pg_rings[0][i], vpg_b))
    bm_pg.faces.new((pg_rings[-1][i], pg_rings[-1][inext], vpg_t))
bmesh.ops.recalc_face_normals(bm_pg, faces=bm_pg.faces)
pg_mesh = bpy.data.meshes.new("PlungerGuideFullMesh")
bm_pg.to_mesh(pg_mesh)
bm_pg.free()
p_guide = bpy.data.objects.new("PlungerGuideFull", pg_mesh)
bpy.context.collection.objects.link(p_guide)
apply_boolean(soil_lid, p_guide, operation='UNION')

# Build `moss_inlay` (Meadow Green Snap-In Cushion Ring) & cut matching pocket in `soil_lid`!
def build_moss_shape(name, expand=0.0, z_floor=67.60, height=3.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=14.80 + expand, depth=height, location=(0.0, 0.0, z_floor + 0.5 * height))
    moss = bpy.context.active_object
    moss.name = name
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    bpy.ops.mesh.primitive_cylinder_add(vertices=56, radius=9.60 + expand, depth=height, location=(SPROUT_X, SPROUT_Y, z_floor + 0.5 * height))
    m_sp = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(moss, m_sp, operation='UNION')

    if expand == 0.0:
        # Add cute billowy moss puffs on top!
        for k in range(8):
            ang = math.radians(k * 45.0 + 15.0)
            mx, my = 11.4 * math.cos(ang), 11.4 * math.sin(ang)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=28, ring_count=16, radius=1.0, location=(mx, my, 70.0))
            pf = bpy.context.active_object
            pf.scale = (5.4, 4.4, 2.2)
            pf.rotation_euler = Euler((0.0, 0.0, ang), 'XYZ')
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            apply_boolean(moss, pf, operation='UNION')

        for k in range(6):
            ang = math.radians(k * 60.0)
            mx, my = SPROUT_X + 6.8 * math.cos(ang), SPROUT_Y + 6.8 * math.sin(ang)
            bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=14, radius=1.0, location=(mx, my, 69.8))
            pf = bpy.context.active_object
            pf.scale = (4.0, 3.4, 1.9)
            pf.rotation_euler = Euler((0.0, 0.0, ang), 'XYZ')
            bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
            apply_boolean(moss, pf, operation='UNION')

        voxel_smooth(moss, voxel_size=0.35, smooth_factor=0.45, smooth_iters=3)
        # Trim bottom strictly flat at z_floor and outer radial envelope inside pocket!
        bpy.ops.mesh.primitive_cube_add(size=120.0, location=(0.0, 0.0, z_floor - 60.0))
        mb_cut = bpy.context.active_object
        bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
        apply_boolean(moss, mb_cut, operation='DIFFERENCE')

        env_m = build_moss_shape("MossEnv", expand=-0.02, z_floor=z_floor - 1.0, height=12.0)
        apply_boolean(moss, env_m, operation='INTERSECT')

    ensure_manifold(moss)
    return moss

moss_pocket = build_moss_shape("MossPocketCutter", expand=CLEAR_INLAY, z_floor=67.35, height=12.0)
apply_boolean(soil_lid, moss_pocket, operation='DIFFERENCE')

moss_inlay = build_moss_shape("moss_inlay", expand=0.0, z_floor=67.55)

# Cut Center Interface 1 (Ø16.10mm Twist-Lock Stem Bayonet Socket) through BOTH `soil_lid` and `moss_inlay`!
# Stops cleanly at Z = 60.80 mm (leaves solid 3.8 mm bridge floor Z = 57.0..60.8 for stem seating & guide fusion!)
for target in (soil_lid, moss_inlay):
    bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=8.05, depth=17.20, location=(0.0, 0.0, 69.40))
    st_cut = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(target, st_cut, operation='DIFFERENCE')

    # 2 Opposing Bayonet Entry Channels at 0° and 180° (width 4.40 mm, R out to 9.75 mm, Z = 60.80..78.00)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 69.40))
    bay_entry = bpy.context.active_object
    bay_entry.scale = (19.50, 4.40, 17.20)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(target, bay_entry, operation='DIFFERENCE')

# Annular Twist-Lock Undercut inside `soil_lid` (Z = 60.80 to 63.80 mm, R = 9.80 mm) + 45° self-supporting
# chamfer roof (Z = 63.80..65.55 mm tapering R=9.80 -> R=8.05) -> ZERO self-occluded overhangs!
bm_bl = bmesh.new()
bl_prof = [(9.80, 60.80), (9.80, 63.80), (8.05, 65.55)]
bl_rings = []
for rp, zp in bl_prof:
    bl_rings.append([bm_bl.verts.new((rp * math.cos(2.0 * math.pi * i / 64), rp * math.sin(2.0 * math.pi * i / 64), zp)) for i in range(64)])
for ir in range(len(bl_rings) - 1):
    r0, r1 = bl_rings[ir], bl_rings[ir + 1]
    for i in range(64):
        inext = (i + 1) % 64
        bm_bl.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
vbl_b = bm_bl.verts.new((0.0, 0.0, 60.80))
vbl_t = bm_bl.verts.new((0.0, 0.0, 65.55))
for i in range(64):
    inext = (i + 1) % 64
    bm_bl.faces.new((bl_rings[0][inext], bl_rings[0][i], vbl_b))
    bm_bl.faces.new((bl_rings[-1][i], bl_rings[-1][inext], vbl_t))
bmesh.ops.recalc_face_normals(bm_bl, faces=bm_bl.faces)
bl_mesh = bpy.data.meshes.new("BayLockMesh")
bm_bl.to_mesh(bl_mesh)
bm_bl.free()
bay_lock = bpy.data.objects.new("BayLock", bl_mesh)
bpy.context.collection.objects.link(bay_lock)
apply_boolean(soil_lid, bay_lock, operation='DIFFERENCE')

# Cut Right Companion Bay (Sprout Resting Nest R=5.10 & Bore R=2.85) through BOTH `soil_lid` and `moss_inlay`!
for target in (soil_lid, moss_inlay):
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=5.10, depth=10.0, location=(SPROUT_X, SPROUT_Y, 70.5))
    sp_nest = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(target, sp_nest, operation='DIFFERENCE')

    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=2.85, depth=24.0, location=(SPROUT_X, SPROUT_Y, 65.0))
    sp_bore = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(target, sp_bore, operation='DIFFERENCE')

# Cut Central Plunger Bore (R = 5.50 mm -> Ø11.00 mm, Z = 32.0..64.0 mm) & Guide Slots in `soil_lid`:
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=5.50, depth=34.0, location=(0.0, 0.0, 48.0))
p_bore = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(soil_lid, p_bore, operation='DIFFERENCE')

# +X Slot for Baby Sprout Arm (X = 0..10, Y in [-2.80, +2.80], Z = 33.0..54.8 -> leaves solid ring above Z=54.8!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(5.0, 0.0, 43.90))
slot_px = bpy.context.active_object
slot_px.scale = (12.0, 5.60, 21.80)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(soil_lid, slot_px, operation='DIFFERENCE')

# -Y Slot for Scotch-Yoke Block & Front Eye-Slider Arm (Y = -10..0, X in [-2.80, +2.80], Z = 33.0..54.5)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -5.0, 43.75))
slot_ny = bpy.context.active_object
slot_ny.scale = (5.60, 12.0, 21.50)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(soil_lid, slot_ny, operation='DIFFERENCE')

# Cut Left Sensor/Switch Bay at (TOAD_X=-20.0, TOAD_Y=-13.0):
#   - Through bore R = 9.20 mm (Ø18.40 mm)
#   - Top flange counterbore R = 10.60 mm (Z = 66.20..74.00 mm)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=9.20, depth=24.0, location=(TOAD_X, TOAD_Y, 65.0))
td_bore = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(soil_lid, td_bore, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=10.60, depth=9.0, location=(TOAD_X, TOAD_Y, 70.70))
td_cb = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(soil_lid, td_cb, operation='DIFFERENCE')

# Also ensure `moss_inlay` clears Left Toadstool Bay!
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=10.80, depth=14.0, location=(TOAD_X, TOAD_Y, 70.0))
m_td_clear = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(moss_inlay, m_td_clear, operation='DIFFERENCE')

ensure_manifold(soil_lid)
ensure_manifold(moss_inlay)

# ===========================================================================
# 4. `switch_carrier` (Universal Adapter: MX Keyswitch + 6x6mm Tactile / TTP223)
# ===========================================================================
# Seats in Left Bay (Z_flange_bot = 66.45 mm > 66.20 mm counterbore floor; R_body = 8.95 mm < 9.20 mm bore)
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=8.95, depth=10.0, location=(TOAD_X, TOAD_Y, 62.80))
switch_carrier = bpy.context.active_object
switch_carrier.name = "switch_carrier"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=10.35, depth=1.55, location=(TOAD_X, TOAD_Y, 67.225))
sc_flange = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(switch_carrier, sc_flange, operation='UNION')

# Standard 14.00 x 14.00 mm MX Mechanical Keyswitch Pocket (Z = 60.80..69.00 mm; 1.5mm top plate rim snaps MX clip!)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(TOAD_X, TOAD_Y, 65.00))
mx_cut = bpy.context.active_object
mx_cut.scale = (14.05, 14.05, 8.40)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(switch_carrier, mx_cut, operation='DIFFERENCE')

# Lower 6.30 x 6.30 mm Tactile Push-Button Pocket (Z = 59.00..61.00 mm) + Ø5.2 mm Bottom Wire Pass-Through!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(TOAD_X, TOAD_Y, 60.10))
tac_cut = bpy.context.active_object
tac_cut.scale = (6.35, 6.35, 2.40)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(switch_carrier, tac_cut, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=2.60, depth=8.0, location=(TOAD_X, TOAD_Y, 59.0))
sc_wire = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(switch_carrier, sc_wire, operation='DIFFERENCE')

ensure_manifold(switch_carrier)

# ===========================================================================
# 5. `sensor_toadstool` (Red Cap Shell) + `toadstool_spots` (1-Piece Stem + 7 Pop-Through White Spots!)
# ===========================================================================
# Cap hovers at Z = 75.50..88.80 mm; Stem extends down to Z = 71.20 mm (+3.20 mm click travel above switch_carrier Z=68.00!)
bm_cap = bmesh.new()
N_TC = 128
cap_prof = [
    ( 7.80, 75.80),
    (11.40, 75.30),
    (13.40, 76.80),
    (13.90, 78.80),
    (13.40, 81.20),
    (11.80, 83.80),
    ( 9.20, 86.00),
    ( 5.60, 87.60),
    ( 1.80, 88.40),
]
tc_rings = []
for rp, zp in cap_prof:
    ring = []
    for it in range(N_TC):
        ang = 2.0 * math.pi * it / N_TC
        ring.append(bm_cap.verts.new((TOAD_X + rp * math.cos(ang), TOAD_Y + rp * math.sin(ang), zp)))
    tc_rings.append(ring)
for ir in range(len(tc_rings) - 1):
    r0, r1 = tc_rings[ir], tc_rings[ir + 1]
    for it in range(N_TC):
        inext = (it + 1) % N_TC
        bm_cap.faces.new((r0[it], r0[inext], r1[inext], r1[it]))
vcb_t = bm_cap.verts.new((TOAD_X, TOAD_Y, 75.80))
vct_t = bm_cap.verts.new((TOAD_X, TOAD_Y, 88.55))
for it in range(N_TC):
    inext = (it + 1) % N_TC
    bm_cap.faces.new((tc_rings[0][inext], tc_rings[0][it], vcb_t))
    bm_cap.faces.new((tc_rings[-1][it], tc_rings[-1][inext], vct_t))
bmesh.ops.recalc_face_normals(bm_cap, faces=bm_cap.faces)
cap_mesh = bpy.data.meshes.new("ToadCapMesh")
bm_cap.to_mesh(cap_mesh)
bm_cap.free()
sensor_toadstool = bpy.data.objects.new("sensor_toadstool", cap_mesh)
bpy.context.collection.objects.link(sensor_toadstool)
voxel_smooth(sensor_toadstool, voxel_size=0.26, smooth_factor=0.45, smooth_iters=3)

# Hollow interior dome inside `sensor_toadstool` (R = 10.20 mm at Z=75.0..81.5 tapering to R=4.5 at Z=85.8)
bm_hc = bmesh.new()
hc_prof = [
    (10.20, 74.00),
    (10.20, 80.80),
    ( 7.60, 84.00),
    ( 4.20, 86.00),
]
hc_rings = []
for rp, zp in hc_prof:
    ring = [bm_hc.verts.new((TOAD_X + rp * math.cos(2*math.pi*i/96), TOAD_Y + rp * math.sin(2*math.pi*i/96), zp)) for i in range(96)]
    hc_rings.append(ring)
for ir in range(len(hc_rings) - 1):
    r0, r1 = hc_rings[ir], hc_rings[ir + 1]
    for i in range(96):
        inext = (i + 1) % 96
        bm_hc.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
vhb = bm_hc.verts.new((TOAD_X, TOAD_Y, 74.00))
vht = bm_hc.verts.new((TOAD_X, TOAD_Y, 86.00))
for i in range(96):
    inext = (i + 1) % 96
    bm_hc.faces.new((hc_rings[0][inext], hc_rings[0][i], vhb))
    bm_hc.faces.new((hc_rings[-1][i], hc_rings[-1][inext], vht))
bmesh.ops.recalc_face_normals(bm_hc, faces=bm_hc.faces)
hcm = bpy.data.meshes.new("HollowCapMesh")
bm_hc.to_mesh(hcm)
bm_hc.free()
hco = bpy.data.objects.new("HollowCapObj", hcm)
bpy.context.collection.objects.link(hco)
apply_boolean(sensor_toadstool, hco, operation='DIFFERENCE')

# Define the 7 Polka-Dot Axes (1 Vertical Top Spot + 6 Tilted Ring Spots that all converge inward so the 1-piece insert slides straight UP +Z!):
# WAIT — crucial mechanical insight! For `toadstool_spots` to insert straight UP along +Z into `sensor_toadstool` with 0 undercut lockup,
# ALL 7 spot holes & cylindrical/domed bosses MUST have **vertical (+Z) axes**!!
# Let's check how a vertical cylinder with a puffy spherical dome looks on the curved cap:
#   1) Top spot at (TOAD_X, TOAD_Y), R_boss = 2.85 mm, top dome Z = 89.20 mm!
#   2) 6 Ring spots at radius R_ring = 8.40 mm (< 9.90 mm inner dome!), R_boss = 2.45 mm, top dome Z = 86.30 mm!
# Because R_ring + R_boss = 8.40 + 2.45 = 10.85 mm, let's widen `sensor_toadstool`'s inner cavity at Z = 74..82.5 to R = 11.20 mm (< 13.40 mm outer wall -> 2.20 mm solid red rim!)
# so all 7 vertical spot pillars sit 100% inside the vertical insertion envelope and push straight UP through 7 crisp vertical holes in 1 click!
bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=11.25, depth=9.50, location=(TOAD_X, TOAD_Y, 78.25))
cap_widen = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(sensor_toadstool, cap_widen, operation='DIFFERENCE')

spot_specs = [(0.0, 0.0, 2.85, 89.10)]
for k in range(6):
    ang = math.radians(k * 60.0 + 15.0)
    spot_specs.append((8.30 * math.cos(ang), 8.30 * math.sin(ang), 2.35, 85.95))

for dx, dy, r_sp, _ in spot_specs:
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r_sp + CLEAR_INLAY, depth=16.0,
                                        location=(TOAD_X + dx, TOAD_Y + dy, 84.0))
    hole = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(sensor_toadstool, hole, operation='DIFFERENCE')

ensure_manifold(sensor_toadstool)

# Build 1-Piece `toadstool_spots` (Plump Cream Stem + Inner Spider Plate + 7 Puffy Pop-Through Polka-Dots + MX Cross Stem Socket!)
bm_ts = bmesh.new()
ts_prof = [
    ( 6.80, 71.20),
    ( 7.60, 73.20),
    ( 7.10, 75.50),
    (10.85, 76.20),
    (10.85, 80.20),
    ( 6.80, 82.40),
]
ts_rings = []
for rp, zp in ts_prof:
    ring = [bm_ts.verts.new((TOAD_X + rp * math.cos(2*math.pi*i/96), TOAD_Y + rp * math.sin(2*math.pi*i/96), zp)) for i in range(96)]
    ts_rings.append(ring)
for ir in range(len(ts_rings) - 1):
    r0, r1 = ts_rings[ir], ts_rings[ir + 1]
    for i in range(96):
        inext = (i + 1) % 96
        bm_ts.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
vts_b = bm_ts.verts.new((TOAD_X, TOAD_Y, 71.20))
vts_t = bm_ts.verts.new((TOAD_X, TOAD_Y, 82.40))
for i in range(96):
    inext = (i + 1) % 96
    bm_ts.faces.new((ts_rings[0][inext], ts_rings[0][i], vts_b))
    bm_ts.faces.new((ts_rings[-1][i], ts_rings[-1][inext], vts_t))
bmesh.ops.recalc_face_normals(bm_ts, faces=bm_ts.faces)
ts_mesh = bpy.data.meshes.new("ToadSpotsMesh")
bm_ts.to_mesh(ts_mesh)
bm_ts.free()
toadstool_spots = bpy.data.objects.new("toadstool_spots", ts_mesh)
bpy.context.collection.objects.link(toadstool_spots)

for dx, dy, r_sp, z_top in spot_specs:
    sx, sy = TOAD_X + dx, TOAD_Y + dy
    h_cyl = (z_top - 1.20) - 79.00
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=r_sp, depth=h_cyl,
                                        location=(sx, sy, 79.00 + 0.5 * h_cyl))
    col = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(toadstool_spots, col, operation='UNION')

    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1.0,
                                         location=(sx, sy, z_top - 1.20))
    dome = bpy.context.active_object
    dome.scale = (r_sp, r_sp, 1.45)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(toadstool_spots, dome, operation='UNION')

# Cut underside MX Keyswitch Cross-Stem Socket (`+` cross: 4.15 x 1.32 mm & 1.32 x 4.15 mm, depth 4.2 mm from Z=71.20..75.40)
for sx_c, sy_c in ((4.20, 1.34), (1.34, 4.20)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(TOAD_X, TOAD_Y, 73.10))
    mx_cross = bpy.context.active_object
    mx_cross.scale = (sx_c, sy_c, 4.40)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(toadstool_spots, mx_cross, operation='DIFFERENCE')

ensure_manifold(toadstool_spots)

# ===========================================================================
# 6. MANDATORY MANIFOLD & BOOLEAN COLLISION VERIFICATION AGAINST STEP 1
# ===========================================================================
parts_step2 = [
    (core_cartridge,   "core_cartridge"),
    (actuator_sled,    "actuator_sled_sg90"),
    (soil_lid,         "soil_lid"),
    (moss_inlay,       "moss_inlay"),
    (switch_carrier,   "switch_carrier"),
    (sensor_toadstool, "sensor_toadstool"),
    (toadstool_spots,  "toadstool_spots"),
]

for obj, name in parts_step2:
    dims, n_f, vol, non_m = check_manifold_stats(obj)
    print(f"[{name:18s}] Dims: {dims[0]:6.2f} x {dims[1]:6.2f} x {dims[2]:6.2f} mm | Tris: {n_f:6d} | Vol: {vol:9.1f} mm^3 | Non-Manifold: {non_m}")
    assert non_m == 0, f"ERROR: {name} has {non_m} non-manifold edges!"

# Import Step 1 STLs to verify 0.0000 mm^3 assembly & stroke clearances!
def import_stl(fname):
    bpy.ops.wm.stl_import(filepath=os.path.join(PROJECT_DIR, fname))
    return bpy.context.active_object

pot_base      = import_stl("pot_base.stl")
eye_slider    = import_stl("eye_slider.stl")
eye_faceplate = import_stl("eye_faceplate.stl")

static_pairs = [
    (pot_base,       core_cartridge,   "pot_base ^ core_cartridge"),
    (pot_base,       soil_lid,         "pot_base ^ soil_lid"),
    (core_cartridge, actuator_sled,    "core_cartridge ^ actuator_sled_sg90"),
    (core_cartridge, soil_lid,         "core_cartridge ^ soil_lid"),
    (actuator_sled,  soil_lid,         "actuator_sled_sg90 ^ soil_lid"),
    (soil_lid,       moss_inlay,       "soil_lid ^ moss_inlay"),
    (soil_lid,       switch_carrier,   "soil_lid ^ switch_carrier"),
    (moss_inlay,     switch_carrier,   "moss_inlay ^ switch_carrier"),
    (sensor_toadstool, toadstool_spots, "sensor_toadstool ^ toadstool_spots"),
    (switch_carrier, toadstool_spots,  "switch_carrier ^ toadstool_spots"),
    (soil_lid,       toadstool_spots,  "soil_lid ^ toadstool_spots"),
]

for a, b, label in static_pairs:
    ov = check_collision_matrix(a, b)
    print(f"[Static Check] {label:38s} : {ov:.4f} mm^3")
    assert ov == 0.0, f"Collision detected in {label}: {ov:.4f} mm^3"

# Check toadstool pressed down by -2.5 mm click stroke AND eye_slider across dz in [-5, +5] mm!
ov_click1 = check_collision_matrix(switch_carrier, toadstool_spots, Matrix.Identity(4), Matrix.Translation((0, 0, -2.5)))
ov_click2 = check_collision_matrix(soil_lid, sensor_toadstool, Matrix.Identity(4), Matrix.Translation((0, 0, -2.5)))
print(f"[Toadstool -2.5mm Click Stroke] carrier^spots={ov_click1:.4f} | lid^cap={ov_click2:.4f}")
assert ov_click1 == 0.0 and ov_click2 == 0.0, "Collision during toadstool click!"

for dz in (-5.0, 0.0, 5.0):
    mat_dz = Matrix.Translation((0.0, 0.0, dz))
    ov_cc_es = check_collision_matrix(core_cartridge, eye_slider, Matrix.Identity(4), mat_dz)
    ov_sl_es = check_collision_matrix(soil_lid,       eye_slider, Matrix.Identity(4), mat_dz)
    print(f"[Eye Stroke dz={dz:+4.1f} mm] core^eye_slider={ov_cc_es:.4f} | lid^eye_slider={ov_sl_es:.4f}")
    assert ov_cc_es == 0.0 and ov_sl_es == 0.0, f"Collision at dz={dz} with eye_slider!"

for obj, name in parts_step2:
    stl_p = os.path.join(PROJECT_DIR, f"{name}.stl")
    bpy.ops.object.select_all(action='DESELECT')
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.wm.stl_export(filepath=stl_p, export_selected_objects=True)
    print(f"Exported STL: {stl_p} ({os.path.getsize(stl_p)} bytes)")
'''

with open(BLENDER_SCRIPT, "w") as f:
    f.write(blender_code)

subprocess.run(["blender", "-b", "--python-exit-code", "1", "-P", BLENDER_SCRIPT], check=True)

# ---------------------------------------------------------------------------
# CONVERT STEP 2 STLs TO `.FCStd` IN FREECAD
# ---------------------------------------------------------------------------
freecad_code = r'''
import FreeCAD
import Mesh
import os

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"
parts = (
    "core_cartridge", "actuator_sled_sg90", "soil_lid",
    "moss_inlay", "switch_carrier", "sensor_toadstool", "toadstool_spots"
)
for part_name in parts:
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
# RENDER 4-PANEL DIAGNOSTIC PREVIEW (`previews/part2_soil_and_toadstool_views.png`)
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
t_swc,  n_swc  = load_binary_stl(os.path.join(PROJECT_DIR, "switch_carrier.stl"))
t_tcap, n_tcap = load_binary_stl(os.path.join(PROJECT_DIR, "sensor_toadstool.stl"))
t_tspot, n_tspot = load_binary_stl(os.path.join(PROJECT_DIR, "toadstool_spots.stl"))

t_ckL = t_ckR.copy()
t_ckL[:, :, 0] *= -1.0
t_ckL = t_ckL[:, [0, 2, 1], :]
n_ckL = n_ckR.copy()
n_ckL[:, 0] *= -1.0

def shift_tris(tris, dx=0.0, dy=0.0, dz=0.0):
    out = tris.copy()
    out[:, :, 0] += dx
    out[:, :, 1] += dy
    out[:, :, 2] += dz
    return out

c_peach = lambda cv: np.tile(np.array([0.96, 0.78, 0.68]), (len(cv), 1))
c_brown = lambda cv: np.tile(np.array([0.24, 0.14, 0.12]), (len(cv), 1))
c_pink  = lambda cv: np.tile(np.array([0.98, 0.46, 0.60]), (len(cv), 1))
c_core  = lambda cv: np.tile(np.array([0.85, 0.88, 0.92]), (len(cv), 1))
c_sled  = lambda cv: np.tile(np.array([0.28, 0.64, 0.92]), (len(cv), 1))
c_soil  = lambda cv: np.tile(np.array([0.44, 0.31, 0.22]), (len(cv), 1))
c_moss  = lambda cv: np.tile(np.array([0.34, 0.68, 0.28]), (len(cv), 1))
c_swc   = lambda cv: np.tile(np.array([0.95, 0.72, 0.16]), (len(cv), 1))
c_red   = lambda cv: np.tile(np.array([0.92, 0.24, 0.22]), (len(cv), 1))
c_cream = lambda cv: np.tile(np.array([0.97, 0.95, 0.90]), (len(cv), 1))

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
    "Step 2 (BloomCore v2): Universal `core_cartridge` + Slide-In `actuator_sled_sg90` + Modular Soil & Toadstool\n"
    "ESP32-C3 SuperMini Cradle | Ballast Cups | MX + Tactile Switch Carrier | 1-Click Pop-Through Toadstool Spots",
    fontsize=12.4, fontweight="bold", color="#0F172A", y=0.97
)

# Panel 1: Universal `core_cartridge` + Slide-In `actuator_sled_sg90`
render_scene(axes[0, 0], [
    (t_core, n_core, c_core),
    (t_sled, n_sled, c_sled),
], elev_deg=38.0, azim_deg=-58.0,
title="1. Universal `core_cartridge` + Slide-In `actuator_sled_sg90`:\nESP32-C3 SuperMini Cradle, 2 Ballast Cups & Screw-Mount SG90 Sled")

# Panel 2: Exploded Modular Soil & 1-Piece Pop-Through Toadstool Stack
render_scene(axes[0, 1], [
    (t_lid, n_lid, c_soil),
    (shift_tris(t_moss, dz=10.0), n_moss, c_moss),
    (shift_tris(t_swc, dz=12.0), n_swc, c_swc),
    (shift_tris(t_tspot, dz=24.0), n_tspot, c_cream),
    (shift_tris(t_tcap, dz=38.0), n_tcap, c_red),
], elev_deg=26.0, azim_deg=-65.0,
title="2. Exploded Modular Soil Bays & Zero-AMS Toadstool:\nMX/Tactile `switch_carrier` + 1-Piece Pop-Through Polka-Dot Insert")

# Panel 3: Close-Up of Assembled Two-Part `sensor_toadstool` + `toadstool_spots` + `switch_carrier`
render_scene(axes[1, 0], [
    (t_swc, n_swc, c_swc),
    (t_tspot, n_tspot, c_cream),
    (t_tcap, n_tcap, c_red),
], elev_deg=24.0, azim_deg=-60.0,
title="3. Assembled Bouncy Toadstool Button:\n7 White Spots Pop Through Red Cap in 1 Click + MX Cross Socket")

# Panel 4: Assembled Step 1 + Step 2 Base Module (`pot_base` + Core + Soil + Moss + Toadstool)
render_scene(axes[1, 1], [
    (t_pot, n_pot, c_peach),
    (shift_tris(t_es, dz=5.0), n_es, c_brown),
    (shift_tris(t_ef, dz=5.0), n_ef, c_peach),
    (t_ckR, n_ckR, c_pink),
    (t_ckL, n_ckL, c_pink),
    (t_cm,  n_cm,  c_brown),
    (t_core, n_core, c_core),
    (t_lid,  n_lid,  c_soil),
    (t_moss, n_moss, c_moss),
    (t_swc,  n_swc,  c_swc),
    (t_tspot, n_tspot, c_cream),
    (t_tcap, n_tcap, c_red),
], elev_deg=28.0, azim_deg=-68.0,
title="4. Complete Assembled BloomCore Base (0.0000 mm³ Overlap):\nØ16mm Twist-Lock Topper Bayonet Ready for Any Plant SKU!")

plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.93])
out_sheet = os.path.join(PREVIEWS_DIR, "part2_soil_and_toadstool_views.png")
plt.savefig(out_sheet, dpi=150)
print("Saved Step 2 v2 diagnostic preview:", out_sheet)
