#!/usr/bin/env python3
"""
Step 5 Builder (BloomCore v2 — Split Glowing Stamen & Snap-In Lotus Petals):
- `stamen_hub`   : Lower Guided Umbrella Cam Hub with 6 OPEN-TOP Radial Cam Grooves +
                   Quick-Lock T-Slot Socket for `pushrod` (eliminates v1's "ship in a bottle" assembly!)
- `stamen_crown` : Snap-On Translucent Golden Stamen Cap + Concealing Scalloped Nectar Skirt
                   (locks all 6 petal cam trunnions in 1 click & houses a 5x5mm WS2812B NeoPixel!)
- `petal_inner`  : Qty 3 (0°, 120°, 240°) Cupped Striated Lotus Petals with Ø2.75mm C-Clip Snap Knuckles
- `petal_outer`  : Qty 3 (60°, 180°, 300°) Radially Staggered Outer Lotus Petals with C-Clip Snap Knuckles

Verifies 0 non-manifold edges on all 4 parts and 0.0000 mm^3 Exact Boolean collision across all
5 stroke positions dz in [-5.0, -2.5, 0.0, +2.5, +5.0] mm (67.7° total blooming sweep).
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

BLENDER_SCRIPT = os.path.join(SCRATCH_DIR, "blender_build_step5_petals_v2.py")

blender_code = r'''
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"

bpy.ops.wm.read_factory_settings(use_empty=True)

Z_PIVOT = 140.00
R_PIVOT = 16.50
L_CAM   = 9.00
DZ_CAM0 = 0.50
Z_CAM0  = Z_PIVOT + DZ_CAM0                             # 140.50 mm
R_CAM0  = R_PIVOT - math.sqrt(L_CAM**2 - DZ_CAM0**2)    # 7.5139 mm
BETA0   = math.asin(DZ_CAM0 / L_CAM)

def apply_boolean(target_obj, cutter_obj, operation='DIFFERENCE'):
    mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type='BOOLEAN')
    mod.operation = operation
    mod.solver = 'EXACT'
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)

def voxel_smooth(obj, voxel_size=0.30, smooth_factor=0.45, smooth_iters=3):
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
# 1. `stamen_hub` (Lower Guided Slider + 6 OPEN-TOP Radial Cam Grooves!)
# ===========================================================================
# Lower cylindrical guide stem: R = 5.20 mm (0.40mm clearance in Ø11.20mm bore), Z = 125.50 to 139.00 mm
bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=5.20, depth=13.50, location=(0.0, 0.0, 132.25))
stamen_hub = bpy.context.active_object
stamen_hub.name = "stamen_hub"
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

# Tapered Umbrella Cam Hub: Z = 138.60 to 141.75 mm (TOP IS AT Z = 141.75 mm so cam grooves open out the top!)
bpy.ops.mesh.primitive_cone_add(vertices=96, radius1=9.05, radius2=9.95, depth=3.15, location=(0.0, 0.0, 140.175))
umb_cone = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stamen_hub, umb_cone, operation='UNION')

# Cut 6 Open-Top Radial Lever Slots & Cam Trunnion Grooves at 0, 60, 120, 180, 240, 300 deg:
for k in range(6):
    ang = math.radians(k * 60.0)
    ca, sa = math.cos(ang), math.sin(ang)
    # Narrow outer radial lever slot: width 3.10 mm, R from 5.30 to 12.00 mm, Z from 137.00 to 143.00 mm
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(8.65 * ca, 8.65 * sa, 140.00))
    v_slot = bpy.context.active_object
    v_slot.scale = (6.70, 3.10, 6.00)
    v_slot.rotation_euler = Euler((0.0, 0.0, ang), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(stamen_hub, v_slot, operation='DIFFERENCE')

    # Wide OPEN-TOP cam trunnion U-groove: floor at Z = 139.25 mm (1.25mm below Z_CAM0=140.50, 0.25mm clear of R=1.00mm trunnion!),
    # open all the way through Z = 141.75 mm so all 6 petal trunnions drop straight in from above during assembly!
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(8.65 * ca, 8.65 * sa, 141.00))
    u_groove = bpy.context.active_object
    u_groove.scale = (5.20, 5.80, 3.50)  # Z from 139.25 to 142.75 (open top!)
    u_groove.rotation_euler = Euler((0.0, 0.0, ang), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(stamen_hub, u_groove, operation='DIFFERENCE')

# Cut 3 Top Alignment Peg Holes at 30, 150, 270 deg (R = 7.40 mm, Ø2.50 mm, Z = 139.30..142.00 mm) for `stamen_crown`!
for k in range(3):
    ang = math.radians(k * 120.0 + 30.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.25, depth=3.00,
                                        location=(7.40 * math.cos(ang), 7.40 * math.sin(ang), 140.60))
    ph = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(stamen_hub, ph, operation='DIFFERENCE')

# Cut Internal Quick-Lock T-Slot Socket for `pushrod` Top T-Head (`Z in [134.80, 136.80]`, X in [-2.70, +2.70], Y in [-1.60, +1.60])
# + Central NeoPixel Wire Pass-Through Hole up into `stamen_crown`!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -1.20, 130.00))
pr_shaft_slot = bpy.context.active_object
pr_shaft_slot.scale = (3.60, 6.20, 11.00)  # Z = 124.50..135.50
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stamen_hub, pr_shaft_slot, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -1.20, 135.80))
pr_thead_slot = bpy.context.active_object
pr_thead_slot.scale = (5.90, 6.20, 2.50)   # Z = 134.55..137.05 (0.25mm clearance around [134.80, 136.80]!)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stamen_hub, pr_thead_slot, operation='DIFFERENCE')

# Central Ø4.20 mm NeoPixel Wire Duct through top of `stamen_hub` (Z = 124.5..142.5, shifted +Y=1.2mm)
bpy.ops.mesh.primitive_cylinder_add(vertices=32, radius=2.10, depth=20.0, location=(0.0, 1.20, 134.0))
led_duct = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stamen_hub, led_duct, operation='DIFFERENCE')

ensure_manifold(stamen_hub)

# ===========================================================================
# 2. `stamen_crown` (Snap-On Translucent Golden Cap + Concealing Skirt + WS2812B Cavity)
# ===========================================================================
# Bottom face at Z = 141.90 mm (+0.15 mm clearance above `stamen_hub` Z=141.75 & +0.40mm above R=1.00mm cam trunnions at Z_max=141.50!):
#   - Locks all 6 petal cam trunnions captive from above!
#   - Scalloped golden nectar cushion (R up to 9.90 mm at Z=141.9..145.0, then puffy 6-anther crown up to Z=153.5 mm)
#     visually masks the inner cam slots from top and 3/4 views!
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1.0, location=(0.0, 0.0, 0.0))
stamen_crown = bpy.context.active_object
stamen_crown.name = "stamen_crown"
for v in stamen_crown.data.vertices:
    ang = math.atan2(v.co.y, v.co.x)
    r_xy = math.sqrt(v.co.x**2 + v.co.y**2)
    lobe = 1.0 + 0.07 * math.cos(6.0 * ang) * (r_xy ** 2)
    # Wider concealing nectar cushion (R = 8.4 mm) while clearing swan-neck arches at R > 9.2 mm!
    vx = v.co.x * 8.10 * lobe
    vy = v.co.y * 8.10 * lobe
    vz = 146.40 + v.co.z * 5.60
    v.co = Vector((vx, vy, vz))
stamen_crown.data.update()

for k in range(6):
    ang = math.radians(k * 60.0 + 30.0)
    bx, by = 5.90 * math.cos(ang), 5.90 * math.sin(ang)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1.0, location=(0.0, 0.0, 0.0))
    anther = bpy.context.active_object
    for v in anther.data.vertices:
        v.co = Vector((bx + v.co.x * 2.55, by + v.co.y * 2.55, 149.80 + v.co.z * 3.10))
    anther.data.update()
    apply_boolean(stamen_crown, anther, operation='UNION')

bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1.0, location=(0.0, 0.0, 0.0))
stigma = bpy.context.active_object
for v in stigma.data.vertices:
    v.co = Vector((v.co.x * 2.90, v.co.y * 2.90, 151.80 + v.co.z * 2.00))
stigma.data.update()
apply_boolean(stamen_crown, stigma, operation='UNION')

voxel_smooth(stamen_crown, voxel_size=0.26, smooth_factor=0.48, smooth_iters=4)

# Slice bottom strictly flat at Z = 141.90 mm + add cylindrical sealing flange (R = 9.85 mm, Z = 141.90..143.10 mm)
bpy.ops.mesh.primitive_cube_add(size=40.0, location=(0.0, 0.0, 121.90))  # top at Z = 141.90
sc_trim = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stamen_crown, sc_trim, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cylinder_add(vertices=72, radius=9.80, depth=1.20, location=(0.0, 0.0, 142.50))
sc_rim = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stamen_crown, sc_rim, operation='UNION')

# Cut 6 Radial Relief Notches in `sc_rim` & lower cushion (R in [6.00, 11.20] mm, width 3.20 mm) so upward-arching petal swan-necks have 100% clearance!
for k in range(6):
    ang = math.radians(k * 60.0)
    ca, sa = math.cos(ang), math.sin(ang)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(8.60 * ca, 8.60 * sa, 143.30))
    sn_cut = bpy.context.active_object
    sn_cut.scale = (5.20, 3.20, 3.60)
    sn_cut.rotation_euler = Euler((0.0, 0.0, ang), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(stamen_crown, sn_cut, operation='DIFFERENCE')

# Add 3 Snap Alignment Pegs on underside at 30, 150, 270 deg (R = 7.40 mm, R_peg = 1.07 mm < 1.25 mm hole, Z = 139.65..142.10 mm)
for k in range(3):
    ang = math.radians(k * 120.0 + 30.0)
    bpy.ops.mesh.primitive_cylinder_add(vertices=28, radius=1.07, depth=2.45,
                                        location=(7.40 * math.cos(ang), 7.40 * math.sin(ang), 140.875))
    peg = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(stamen_crown, peg, operation='UNION')

# Hollow Internal WS2812B NeoPixel Pocket (Ø9.2 mm dome, Z = 141.80..148.50 mm -> thin glowing golden diffuser shell!)
bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=4.60, depth=5.50, location=(0.0, 0.0, 144.55))
neo_cav = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stamen_crown, neo_cav, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=4.60, radius2=1.20, depth=3.20, location=(0.0, 0.0, 148.90))
neo_top = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stamen_crown, neo_top, operation='DIFFERENCE')

ensure_manifold(stamen_crown)

# ===========================================================================
# 3. `petal_inner` & `petal_outer` (Cupped Striated Lotus Petals + C-Clip Snap Knuckles!)
# ===========================================================================
def build_petal(name, is_outer=False):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=72, ring_count=40, radius=1.0, location=(0.0, 0.0, 0.0))
    blade = bpy.context.active_object
    blade.name = f"{name}_blade"

    r_offset = 3.60 if is_outer else 0.00
    w_max    = 15.20 if is_outer else 12.60
    h_len    = 46.50 if is_outer else 44.00

    for v in blade.data.vertices:
        u = max(min((v.co.z + 1.0) * 0.5, 1.0), 0.0)
        s = v.co.y
        w_env = (math.sin(math.pi * (u ** 0.72)) ** 0.85) * (1.0 - 0.15 * (1.0 - u) ** 3)
        half_w = 1.85 + (w_max - 1.85) * w_env

        dr_closed = (
            (0.40 + r_offset * 0.55) * (1.0 - u)
            + (2.80 + r_offset) * math.sin(math.pi * (u ** 0.80))
            - (5.20 if not is_outer else 4.20) * (u ** 1.65)
            + 1.35 * (max(u - 0.82, 0.0) / 0.18) ** 2
        )
        dz_closed = 2.00 + h_len * u
        cup_depth = (3.40 if not is_outer else 4.10) * math.sin(math.pi * (u ** 0.75)) * (s ** 2)
        striation = 0.28 * math.cos(7.0 * math.pi * s) * math.sin(math.pi * u) * (1.0 - 0.3 * abs(s))
        thick_half = 1.20 * (0.34 + 0.66 * math.sin(math.pi * (u ** 0.70)))

        r_local = R_PIVOT + dr_closed - cup_depth + v.co.x * thick_half + striation * (1.0 if v.co.x > 0 else -0.5)
        y_local = s * half_w
        z_local = Z_PIVOT + dz_closed + v.co.x * 0.25

        ang_mid = math.radians(33.18)
        ca, sa = math.cos(ang_mid), math.sin(ang_mid)
        dx = r_local - R_PIVOT
        dz = z_local - Z_PIVOT
        v.co = Vector((R_PIVOT + dx * ca + dz * sa, y_local, Z_PIVOT - dx * sa + dz * ca))

    blade.data.update()
    voxel_smooth(blade, voxel_size=0.30, smooth_factor=0.45, smooth_iters=3)

    # Sturdy Integral Ø2.75 mm (R = 1.375 mm) C-Clip Snap Pivot Shaft at (R_PIVOT = 16.50, Z_PIVOT = 140.00, Y in [-4.50, +4.50])
    # Snaps straight down through the 2.45mm calyx throat into the Ø3.10mm bearing bore — ZERO cut filament pins!
    bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=1.375, depth=9.00, location=(R_PIVOT, 0.0, Z_PIVOT))
    petal_obj = bpy.context.active_object
    petal_obj.name = name
    petal_obj.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

    # Center knuckle hub (R = 2.25 mm, width Y = 3.80 mm inside 4.80mm clevis slot)
    bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=2.25, depth=3.80, location=(R_PIVOT, 0.0, Z_PIVOT))
    k_hub = bpy.context.active_object
    k_hub.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(petal_obj, k_hub, operation='UNION')

    bridge_x = 18.20 + (0.80 if is_outer else 0.0)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bridge_x, 0.0, Z_PIVOT + 1.10))
    k_br = bpy.context.active_object
    k_br.scale = (4.20 + (1.60 if is_outer else 0.0), 3.80, 3.50)
    k_br.rotation_euler = Euler((0.0, math.radians(25.0), 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(petal_obj, k_br, operation='UNION')

    bpy.ops.mesh.primitive_cube_add(size=20.0, location=(7.50, 0.0, Z_PIVOT - 8.40))  # top at Z_PIVOT + 1.60
    b_trim = bpy.context.active_object
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(blade, b_trim, operation='DIFFERENCE')
    apply_boolean(petal_obj, blade, operation='UNION')

    # Swan-Neck Cam Lever Arm (width Y = 2.30 mm inside 3.10mm slot; arch height +2.55 mm clears bowl rim & crown notch!)
    bm_lev = bmesh.new()
    N_LR = 28
    l_rings = []
    for ir in range(N_LR + 1):
        t = ir / N_LR
        xc = R_PIVOT * (1.0 - t) + R_CAM0 * t
        zc = (Z_PIVOT * (1.0 - t) + Z_CAM0 * t) + 2.55 * math.sin(math.pi * t)
        hh = 0.95
        yh = 1.15
        l_rings.append([
            bm_lev.verts.new((xc, -yh, zc - hh)),
            bm_lev.verts.new((xc,  yh, zc - hh)),
            bm_lev.verts.new((xc,  yh, zc + hh)),
            bm_lev.verts.new((xc, -yh, zc + hh)),
        ])
    for ir in range(N_LR):
        r0, r1 = l_rings[ir], l_rings[ir + 1]
        for j in range(4):
            jn = (j + 1) % 4
            bm_lev.faces.new((r0[j], r0[jn], r1[jn], r1[j]))
    bm_lev.faces.new((l_rings[0][3], l_rings[0][2], l_rings[0][1], l_rings[0][0]))
    bm_lev.faces.new((l_rings[-1][0], l_rings[-1][1], l_rings[-1][2], l_rings[-1][3]))
    bmesh.ops.recalc_face_normals(bm_lev, faces=bm_lev.faces)
    lm = bpy.data.meshes.new(f"{name}_lev")
    bm_lev.to_mesh(lm)
    bm_lev.free()
    lo = bpy.data.objects.new(f"{name}_lev", lm)
    bpy.context.collection.objects.link(lo)
    ensure_manifold(lo)
    apply_boolean(petal_obj, lo, operation='UNION')

    # Sturdy Ø1.96 mm (R = 0.98 mm — 35% thicker than v1!) Cam Trunnion Pin at (R_CAM0=7.5139, Z_CAM0=140.50, Y in [-2.50, +2.50])
    # Drops straight into `stamen_hub` U-groove [139.25, 141.75] and is capped by `stamen_crown` at Z = 141.90!
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=0.98, depth=5.00, location=(R_CAM0, 0.0, Z_CAM0))
    c_pin = bpy.context.active_object
    c_pin.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(petal_obj, c_pin, operation='UNION')

    ensure_manifold(petal_obj)
    return petal_obj

petal_inner = build_petal("petal_inner", is_outer=False)
petal_outer = build_petal("petal_outer", is_outer=True)

# ===========================================================================
# 4. MANDATORY MANIFOLD & 5-POSE KINEMATIC COLLISION SIMULATION
# ===========================================================================
parts_step5 = [
    (stamen_hub,   "stamen_hub"),
    (stamen_crown, "stamen_crown"),
    (petal_inner,  "petal_inner"),
    (petal_outer,  "petal_outer"),
]

for obj, name in parts_step5:
    dims, n_f, vol, non_m = check_manifold_stats(obj)
    print(f"[{name:14s}] Dims: {dims[0]:6.2f} x {dims[1]:6.2f} x {dims[2]:6.2f} mm | Tris: {n_f:6d} | Vol: {vol:9.1f} mm^3 | Non-Manifold: {non_m}")
    assert non_m == 0, f"ERROR: {name} has {non_m} non-manifold edges!"

def import_stl(fname):
    bpy.ops.wm.stl_import(filepath=os.path.join(PROJECT_DIR, fname))
    return bpy.context.active_object

flower_stem = import_stl("flower_stem.stl")
pushrod     = import_stl("pushrod.stl")

ov_hc = check_collision_matrix(stamen_hub, stamen_crown)
ov_hp = check_collision_matrix(stamen_hub, pushrod)
ov_cp = check_collision_matrix(stamen_crown, pushrod)
print(f"[Stamen Assembly Fit] hub^crown={ov_hc:.4f} | hub^pushrod={ov_hp:.4f} | crown^pushrod={ov_cp:.4f}")
assert ov_hc == 0.0 and ov_hp == 0.0 and ov_cp == 0.0

def petal_transform(dz, psi_deg):
    beta = math.asin(max(min((DZ_CAM0 + dz) / L_CAM, 1.0), -1.0))
    alpha = beta - BETA0
    piv = Vector((R_PIVOT, 0.0, Z_PIVOT))
    mat_open = Matrix.Translation(piv) @ Matrix.Rotation(alpha, 4, 'Y') @ Matrix.Translation(-piv)
    mat_azim = Matrix.Rotation(math.radians(psi_deg), 4, 'Z')
    return mat_azim @ mat_open, math.degrees(alpha)

for dz in (-5.0, -2.5, 0.0, 2.5, 5.0):
    mat_dz = Matrix.Translation((0.0, 0.0, dz))
    mat_pi0, alpha_deg = petal_transform(dz, 0.0)
    mat_pi1, _         = petal_transform(dz, 120.0)
    mat_po0, _         = petal_transform(dz, 60.0)
    mat_po1, _         = petal_transform(dz, 180.0)

    ov_hub_st = check_collision_matrix(stamen_hub,   flower_stem,  mat_dz,  Matrix.Identity(4))
    ov_crn_st = check_collision_matrix(stamen_crown, flower_stem,  mat_dz,  Matrix.Identity(4))
    ov_pi_st  = check_collision_matrix(petal_inner,  flower_stem,  mat_pi0, Matrix.Identity(4))
    ov_po_st  = check_collision_matrix(petal_outer,  flower_stem,  mat_po0, Matrix.Identity(4))
    ov_pi_hub = check_collision_matrix(petal_inner,  stamen_hub,   mat_pi0, mat_dz)
    ov_po_hub = check_collision_matrix(petal_outer,  stamen_hub,   mat_po0, mat_dz)
    ov_pi_crn = check_collision_matrix(petal_inner,  stamen_crown, mat_pi0, mat_dz)
    ov_po_crn = check_collision_matrix(petal_outer,  stamen_crown, mat_po0, mat_dz)
    ov_pi_pi  = check_collision_matrix(petal_inner,  petal_inner,  mat_pi0, mat_pi1)
    ov_po_po  = check_collision_matrix(petal_outer,  petal_outer,  mat_po0, mat_po1)
    ov_pi_po  = check_collision_matrix(petal_inner,  petal_outer,  mat_pi0, mat_po0)

    print(
        f"[Stroke dz={dz:+4.1f} mm | Petal={alpha_deg:+5.1f}°] "
        f"hub^stem={ov_hub_st:.4f} | crn^stem={ov_crn_st:.4f} | in^stem={ov_pi_st:.4f} | out^stem={ov_po_st:.4f} | "
        f"in^hub={ov_pi_hub:.4f} | in^crn={ov_pi_crn:.4f} | out^crn={ov_po_crn:.4f} | "
        f"in^in={ov_pi_pi:.4f} | out^out={ov_po_po:.4f} | in^out={ov_pi_po:.4f}"
    )
    assert ov_hub_st == 0.0 and ov_crn_st == 0.0 and ov_pi_st == 0.0 and ov_po_st == 0.0
    assert ov_pi_hub == 0.0 and ov_po_hub == 0.0 and ov_pi_crn == 0.0 and ov_po_crn == 0.0
    assert ov_pi_pi == 0.0 and ov_po_po == 0.0 and ov_pi_po == 0.0

for obj, name in parts_step5:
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
# CONVERT STEP 5 STLs TO `.FCStd` IN FREECAD
# ---------------------------------------------------------------------------
freecad_code = r'''
import FreeCAD
import Mesh
import os

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"
for part_name in ("stamen_hub", "stamen_crown", "petal_inner", "petal_outer"):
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
# RENDER 4-PANEL DIAGNOSTIC PREVIEW (`previews/part5_stamen_and_petals_views.png`)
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

t_fs,  n_fs  = load_binary_stl(os.path.join(PROJECT_DIR, "flower_stem.stl"))
t_hub, n_hub = load_binary_stl(os.path.join(PROJECT_DIR, "stamen_hub.stl"))
t_crn, n_crn = load_binary_stl(os.path.join(PROJECT_DIR, "stamen_crown.stl"))
t_pi,  n_pi  = load_binary_stl(os.path.join(PROJECT_DIR, "petal_inner.stl"))
t_po,  n_po  = load_binary_stl(os.path.join(PROJECT_DIR, "petal_outer.stl"))

mask_top = t_fs[:, :, 2].mean(axis=1) > 115.0
t_fs_top, n_fs_top = t_fs[mask_top], n_fs[mask_top]

def shift_tris(tris, dz=0.0):
    out = tris.copy()
    out[:, :, 2] += dz
    return out

def transform_petal(tris, normals, dz, psi_deg):
    L_CAM, DZ_CAM0 = 9.00, 0.50
    BETA0 = math.asin(DZ_CAM0 / L_CAM)
    beta = math.asin(max(min((DZ_CAM0 + dz) / L_CAM, 1.0), -1.0))
    alpha = beta - BETA0
    ca, sa = math.cos(alpha), math.sin(alpha)
    Ry = np.array([[ca, 0.0, sa], [0.0, 1.0, 0.0], [-sa, 0.0, ca]])
    piv = np.array([16.50, 0.0, 140.00])
    t1 = (tris - piv) @ Ry.T + piv
    n1 = normals @ Ry.T
    psi = math.radians(psi_deg)
    cp, sp = math.cos(psi), math.sin(psi)
    Rz = np.array([[cp, -sp, 0.0], [sp, cp, 0.0], [0.0, 0.0, 1.0]])
    return t1 @ Rz.T, n1 @ Rz.T

c_stem = lambda cv: np.tile(np.array([0.22, 0.70, 0.34]), (len(cv), 1))
c_hub  = lambda cv: np.tile(np.array([0.92, 0.68, 0.12]), (len(cv), 1))
c_crn  = lambda cv: np.tile(np.array([1.00, 0.84, 0.22]), (len(cv), 1))

def c_pi(cv):
    zn = np.clip((cv[:, 2] - 140.0) / 44.0, 0.0, 1.0)[:, None]
    return np.array([0.99, 0.86, 0.90]) * (1.0 - zn) + np.array([0.98, 0.52, 0.68]) * zn

def c_po(cv):
    zn = np.clip((cv[:, 2] - 140.0) / 46.0, 0.0, 1.0)[:, None]
    return np.array([0.98, 0.64, 0.76]) * (1.0 - zn) + np.array([0.95, 0.36, 0.56]) * zn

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
    margin = 4.5
    ax.set_xlim(proj_x.min() - margin, proj_x.max() + margin)
    ax.set_ylim(proj_y.min() - margin, proj_y.max() + margin)
    ax.set_aspect("equal")
    ax.set_facecolor("#EEF2F6")
    ax.set_title(title, fontsize=10.0, fontweight="bold", color="#0F172A", pad=8)
    ax.axis("off")

fig, axes = plt.subplots(2, 2, figsize=(13.5, 12.0), dpi=150, facecolor="#F8FAFC")
fig.suptitle(
    "Step 5 (BloomCore v2): Split Glowing `stamen_hub` + `stamen_crown` (WS2812B Cavity) + 6 Snap-In Petals\n"
    "Effortless Drop-In Top Assembly | Zero Filament Pins | 0.0000 mm³ Overlap Across 67.7° Sweep",
    fontsize=12.4, fontweight="bold", color="#0F172A", y=0.97
)

t_pi0, n_pi0 = transform_petal(t_pi, n_pi, 0.0, 0.0)
t_po0, n_po0 = transform_petal(t_po, n_po, 0.0, 180.0)
render_scene(axes[0, 0], [
    (t_hub, n_hub, c_hub),
    (shift_tris(t_crn, 10.0), n_crn, c_crn),
    (t_pi0, n_pi0, c_pi),
    (t_po0, n_po0, c_po),
], elev_deg=20.0, azim_deg=-80.0,
title="1. Exploded Split-Stamen Assembly:\nDrop 6 Petals Into Open-Top `stamen_hub`, Click `stamen_crown` On Top!")

p_closed = [(t_fs_top, n_fs_top, c_stem), (shift_tris(t_hub, -5.0), n_hub, c_hub), (shift_tris(t_crn, -5.0), n_crn, c_crn)]
for k in range(3):
    tp, np_ = transform_petal(t_pi, n_pi, -5.0, k * 120.0)
    p_closed.append((tp, np_, c_pi))
    tpo, npo = transform_petal(t_po, n_po, -5.0, k * 120.0 + 60.0)
    p_closed.append((tpo, npo, c_po))
render_scene(axes[0, 1], p_closed, elev_deg=20.0, azim_deg=-65.0,
title="2. State A — Closed Lotus Bud (dz = -5.0 mm, -33.2°):\n3 Outer Petals Nest Cleanly Outside 3 Inner Petals")

p_open = [(t_fs_top, n_fs_top, c_stem), (shift_tris(t_hub, 5.0), n_hub, c_hub), (shift_tris(t_crn, 5.0), n_crn, c_crn)]
for k in range(3):
    tp, np_ = transform_petal(t_pi, n_pi, 5.0, k * 120.0)
    p_open.append((tp, np_, c_pi))
    tpo, npo = transform_petal(t_po, n_po, 5.0, k * 120.0 + 60.0)
    p_open.append((tpo, npo, c_po))
render_scene(axes[1, 0], p_open, elev_deg=24.0, azim_deg=-65.0,
title="3. State B — Full Radiant Bloom (dz = +5.0 mm, +34.5°):\nConcealing Golden Stamen Skirt + 6 Striated Petals")

render_scene(axes[1, 1], p_open, elev_deg=62.0, azim_deg=-90.0,
title="4. Top-Down Rosette View:\nConcealed Levers + Puffy Golden NeoPixel Crown + 6 Sepals")

plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.93])
out_sheet = os.path.join(PREVIEWS_DIR, "part5_stamen_and_petals_views.png")
plt.savefig(out_sheet, dpi=150)
print("Saved Step 5 v2 diagnostic preview:", out_sheet)
