#!/usr/bin/env python3
"""
Step 4 Builder (BloomCore v2 — Launch Plant Topper SKU #1: Lotus v2):
- `flower_stem` : Compact Plush Proportions (Calyx at Z=140mm -> ~180mm total plant height!),
                  Bottom Ø16mm Quarter-Turn Twist-Lock Bayonet (fits any BloomCore Base),
                  Sculpted Botanical Stipule Sheath (100% hides `leaf_slider` inside R_x=16.4mm!),
                  6 Curled Green Sepal Tips + 6 Open-Top C-Clip Petal Knuckle Sockets,
                  & Internal Pushrod + NeoPixel Wire Channel
- `leaf_slider` : Internal Pushrod-Mounted Cam Slider (snaps onto `pushrod` via rear +Y window;
                  zero protruding yellow blocks!)
- `stem_leaf`   : Qty 2 Wide, Cupped Cradling Botanical Leaves with Sturdy Ø2.75mm C-Clip Snap Pivots
                  (zero cut filament pins; wilts down to -30° at dz=-5mm & perks up to +54° at dz=+5mm!)

Verifies 0 non-manifold edges and 0.0000 mm^3 Exact Boolean collision across all 5 stroke poses
dz in [-5.0, -2.5, 0.0, +2.5, +5.0] mm against Steps 2 & 3.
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

BLENDER_SCRIPT = os.path.join(SCRATCH_DIR, "blender_build_step4_stem_v2.py")

blender_code = r'''
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix, Euler

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"

bpy.ops.wm.read_factory_settings(use_empty=True)

Z_NODE        = 98.00
X_LEAF_PIVOT  = 4.00     # Cylindrical C-clip pivot inside front/rear stipule walls!
L_LEAF_LEVER  = 8.60     # X_CAM0 = 4.00 + 8.60 = 12.60 mm (+-35.55° sweep!)
X_LEAF_CAM0   = X_LEAF_PIVOT + L_LEAF_LEVER

Z_CALYX_PIVOT = 140.00
R_CALYX_PIVOT = 16.50

def apply_boolean(target_obj, cutter_obj, operation='DIFFERENCE'):
    mod = target_obj.modifiers.new(name=f"Bool_{cutter_obj.name}", type='BOOLEAN')
    mod.operation = operation
    mod.solver = 'EXACT'
    mod.object = cutter_obj
    bpy.context.view_layer.objects.active = target_obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    bpy.data.objects.remove(cutter_obj, do_unlink=True)

def voxel_smooth(obj, voxel_size=0.35, smooth_factor=0.45, smooth_iters=3):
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
# 1. `flower_stem` (Compact Trunk + Concealing Stipule Sheath + 6-Sepal Calyx)
# ===========================================================================
bm_st = bmesh.new()
N_ST = 128
N_SZ = 96
s_rings = []

for iz in range(N_SZ + 1):
    u = iz / N_SZ
    z = 72.20 + u * (143.00 - 72.20)
    r_trunk = 7.50 - 0.45 * math.sin(math.pi * min(max((z - 72.2) / 50.0, 0.0), 1.0))

    # Lush Sculpted Botanical Stipule Sheath around Z_NODE = 98.00 mm (R_x up to 18.2 mm hides X=+/-14.0mm `leaf_slider`!)
    g_node = math.exp(-((z - Z_NODE) / 10.50) ** 2)
    rx_node = 10.60 * g_node
    ry_node = 4.80 * g_node

    if z > 120.0:
        tc = (z - 120.0) / (143.00 - 120.0)
        cup_flare = 12.50 * (tc ** 1.55)
    else:
        cup_flare = 0.0

    ring = []
    for it in range(N_ST):
        ang = 2.0 * math.pi * it / N_ST
        ca, sa = math.cos(ang), math.sin(ang)
        calyx_rib = (0.80 * ((z - 122.0) / 21.0) * math.cos(6.0 * ang)) if z > 122.0 else 0.0
        # Subtle twin vertical stipule bract lobes on front (-Y)
        stipule_lobe = 1.10 * g_node * math.cos(2.0 * ang)
        rx = r_trunk + rx_node + cup_flare + calyx_rib + stipule_lobe
        ry = r_trunk + ry_node + cup_flare + calyx_rib
        ring.append(bm_st.verts.new((rx * ca, ry * sa, z)))
    s_rings.append(ring)

for iz in range(N_SZ):
    r0, r1 = s_rings[iz], s_rings[iz + 1]
    for it in range(N_ST):
        inext = (it + 1) % N_ST
        bm_st.faces.new((r0[it], r0[inext], r1[inext], r1[it]))

vsb = bm_st.verts.new((0.0, 0.0, 72.20))
vst = bm_st.verts.new((0.0, 0.0, 143.00))
for it in range(N_ST):
    inext = (it + 1) % N_ST
    bm_st.faces.new((s_rings[0][inext], s_rings[0][it], vsb))
    bm_st.faces.new((s_rings[-1][it], s_rings[-1][inext], vst))

bmesh.ops.recalc_face_normals(bm_st, faces=bm_st.faces)
stem_mesh = bpy.data.meshes.new("StemV2Mesh")
bm_st.to_mesh(stem_mesh)
bm_st.free()
flower_stem = bpy.data.objects.new("flower_stem", stem_mesh)
bpy.context.collection.objects.link(flower_stem)

# Add 2 Cute Curled Stipule Bract Ears hugging the left & right sides of the node (Z = 98.0 mm)
for sx in (-1.0, 1.0):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=36, ring_count=20, radius=1.0, location=(sx * 15.0, -1.5, Z_NODE + 1.0))
    bract = bpy.context.active_object
    bract.scale = (4.0, 6.4, 8.0)
    bract.rotation_euler = Euler((0.0, -sx * 0.22, 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(flower_stem, bract, operation='UNION')

# Add 6 Curled Organic Green Sepal Tips at 30, 90, 150, 210, 270, 330 deg
for k in range(6):
    ang = math.radians(k * 60.0 + 30.0)
    ca, sa = math.cos(ang), math.sin(ang)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=48, ring_count=24, radius=1.0, location=(0.0, 0.0, 0.0))
    sep = bpy.context.active_object
    for v in sep.data.vertices:
        u = max(min((v.co.x + 1.0) * 0.5, 1.0), 0.0)
        w_sep = math.sin(math.pi * (u ** 0.65))
        r_c = 11.5 + 15.2 * u
        z_c = 133.5 + 9.2 * math.sin(0.70 * math.pi * u) - 2.4 * (u ** 2.8)
        loc_r = r_c + v.co.z * 1.8 * (0.30 + 0.70 * w_sep) * 0.35
        loc_t = v.co.y * 4.4 * w_sep
        loc_z = z_c + v.co.z * 2.1 * (0.30 + 0.70 * w_sep)
        v.co = Vector((loc_r * ca - loc_t * sa, loc_r * sa + loc_t * ca, loc_z))
    sep.data.update()
    ensure_manifold(sep)
    apply_boolean(flower_stem, sep, operation='UNION')

# Add 6 Calyx C-Clip Knuckle Bosses at 0, 60, 120, 180, 240, 300 deg (R = 16.50, Z = 140.00)
for k in range(6):
    ang = math.radians(k * 60.0)
    bx, by = R_CALYX_PIVOT * math.cos(ang), R_CALYX_PIVOT * math.sin(ang)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, Z_CALYX_PIVOT - 1.5))
    cb = bpy.context.active_object
    cb.scale = (6.6, 9.6, 8.4)
    cb.rotation_euler = Euler((0.0, 0.0, ang), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(flower_stem, cb, operation='UNION')

voxel_smooth(flower_stem, voxel_size=0.38, smooth_factor=0.45, smooth_iters=3)

# ---------------------------------------------------------------------------
# PRECISION MECHANICAL INTERFACES ON `flower_stem`
# ---------------------------------------------------------------------------
# 1a) Slice bottom of trunk flat at Z = 72.50 mm + unite Ø15.5mm Quarter-Turn Twist-Lock Bayonet Base (Z = 61.20..72.80 mm)
bpy.ops.mesh.primitive_cube_add(size=100.0, location=(0.0, 0.0, 22.50))
st_bot_cut = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(flower_stem, st_bot_cut, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=7.75, depth=11.60, location=(0.0, 0.0, 67.00))
bay_shaft = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(flower_stem, bay_shaft, operation='UNION')

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, 62.275))
bay_lugs = bpy.context.active_object
bay_lugs.scale = (18.70, 3.60, 2.15)
bay_lugs.rotation_euler = Euler((0.0, 0.0, math.radians(45.0)), 'XYZ')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(flower_stem, bay_lugs, operation='UNION')

# 1b) Top Calyx Bowl Hollow + Stamen Piston Guide Bore (R = 5.60 mm -> Ø11.20 mm, Z = 118.0..146.0 mm)
bpy.ops.mesh.primitive_cone_add(vertices=64, radius1=9.60, radius2=14.30, depth=14.50, location=(0.0, 0.0, 140.75))
bowl_cut = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(flower_stem, bowl_cut, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=5.60, depth=28.00, location=(0.0, 0.0, 132.00))
piston_bore = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(flower_stem, piston_bore, operation='DIFFERENCE')

# 1c) 6 Open-Top C-Clip Petal Knuckle Sockets at R = 16.50, Z = 140.00
for k in range(6):
    ang = math.radians(k * 60.0)
    bx, by = R_CALYX_PIVOT * math.cos(ang), R_CALYX_PIVOT * math.sin(ang)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, Z_CALYX_PIVOT + 1.0))
    c_slot = bpy.context.active_object
    c_slot.scale = (11.60, 4.80, 11.50)
    c_slot.rotation_euler = Euler((0.0, 0.0, ang), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(flower_stem, c_slot, operation='DIFFERENCE')

    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.55, depth=10.20, location=(bx, by, Z_CALYX_PIVOT))
    c_bore = bpy.context.active_object
    c_bore.rotation_euler = Euler((math.radians(90.0), 0.0, ang), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(flower_stem, c_bore, operation='DIFFERENCE')

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(bx, by, Z_CALYX_PIVOT + 3.0))
    c_throat = bpy.context.active_object
    c_throat.scale = (2.45, 10.20, 6.00)
    c_throat.rotation_euler = Euler((0.0, 0.0, ang), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(flower_stem, c_throat, operation='DIFFERENCE')

# 1d) Continuous Internal Pushrod + NeoPixel Wire Channel from Z = 60.0 to 132.0 mm
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.60, 96.00))
pr_channel = bpy.context.active_object
pr_channel.scale = (6.30, 5.60, 76.00)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(flower_stem, pr_channel, operation='DIFFERENCE')

# 1e) Concealed Mid-Stem Stipule Chamber (Z_NODE = 98.00 mm):
#     - Solid sculpted front wall (`Y < -4.20 mm`) completely hides `leaf_slider` (`X in [-14.0, +14.0]`)!
#     - Rear (+Y) assembly window (`X in [-14.80, +14.80], Y in [-4.20, +14.00], Z in [88.00, 107.40]`)
#       with 45° self-supporting roof taper up to Z = 114.20 mm!
bm_nc = bmesh.new()
nc_bot = [
    bm_nc.verts.new((-14.80, -4.20,  88.00)),
    bm_nc.verts.new(( 14.80, -4.20,  88.00)),
    bm_nc.verts.new(( 14.80, 14.00,  88.00)),
    bm_nc.verts.new((-14.80, 14.00,  88.00)),
]
nc_mid = [
    bm_nc.verts.new((-14.80, -4.20, 107.00)),
    bm_nc.verts.new(( 14.80, -4.20, 107.00)),
    bm_nc.verts.new(( 14.80, 14.00, 107.00)),
    bm_nc.verts.new((-14.80, 14.00, 107.00)),
]
nc_top = [
    bm_nc.verts.new((-3.20, -2.20, 114.20)),
    bm_nc.verts.new(( 3.20, -2.20, 114.20)),
    bm_nc.verts.new(( 3.20, 14.00, 114.20)),
    bm_nc.verts.new((-3.20, 14.00, 114.20)),
]
bm_nc.faces.new(nc_bot[::-1])
bm_nc.faces.new(nc_top)
for r0, r1 in ((nc_bot, nc_mid), (nc_mid, nc_top)):
    for i in range(4):
        inext = (i + 1) % 4
        bm_nc.faces.new((r0[i], r0[inext], r1[inext], r1[i]))
bmesh.ops.recalc_face_normals(bm_nc, faces=bm_nc.faces)
nc_mesh = bpy.data.meshes.new("NodeCavMesh")
bm_nc.to_mesh(nc_mesh)
bm_nc.free()
nc_obj = bpy.data.objects.new("NodeCavObj", nc_mesh)
bpy.context.collection.objects.link(nc_obj)
apply_boolean(flower_stem, nc_obj, operation='DIFFERENCE')

# Side Exit Windows at X = +/- 14.2..20.5 mm (Y in [-2.30, +2.30], Z in [89.00, 107.00]) for the narrow leaf petioles!
for sx in (-1.0, 1.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 17.20, 0.0, Z_NODE))
    s_win = bpy.context.active_object
    s_win.scale = (8.50, 4.60, 18.00)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(flower_stem, s_win, operation='DIFFERENCE')

# Internal Front-Wall C-Clip Snap Bearing Sockets for `2x stem_leaf` at (X = +/- 3.80, Y in [-8.20, -4.20], Z = 98.00):
#   - Bearing bore: Ø3.10 mm (R = 1.55 mm) at Y in [-8.20, -3.50]
#   - Rear-facing (+Y) snap entry throat: Z in [96.78, 99.22] (2.44 mm throat for Ø2.75 mm shaft -> snaps forward into solid front wall!)
for sx in (-1.0, 1.0):
    bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.55, depth=4.80, location=(sx * X_LEAF_PIVOT, -6.00, Z_NODE))
    lb = bpy.context.active_object
    lb.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(flower_stem, lb, operation='DIFFERENCE')

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * X_LEAF_PIVOT, -4.60, Z_NODE))
    lt = bpy.context.active_object
    lt.scale = (3.10, 2.80, 2.44)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(flower_stem, lt, operation='DIFFERENCE')

ensure_manifold(flower_stem)

# ===========================================================================
# 2. `leaf_slider` (100% Concealed Inside Stipule Chamber!)
# ===========================================================================
# Straddles `pushrod` at Z in [95.45, 100.55] (between 95.15 & 100.85 collars!):
#   - Main bridge behind/around pushrod: X in [-12.80, +12.80], Y in [+1.85, +3.85], Z in [95.45, 100.55]
#   - Center pushrod snap jaws: X in [-3.40, +3.40], Y in [-1.95, +3.85], Z in [95.45, 100.55] (with 3.55mm pushrod slot!)
#   - Left & Right Front Cheek Tabs: X in [8.20, 12.80], Y in [-3.85, +3.85], Z in [95.45, 100.55]
#     with Vertical Petiole Slot (Y in [-1.85, +1.85]) & Horizontal Cam Trunnion Groove (Z in [96.65, 99.35], X in [8.40, 13.20])!

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 2.85, Z_NODE))
leaf_slider = bpy.context.active_object
leaf_slider.name = "leaf_slider"
leaf_slider.scale = (25.60, 2.00, 5.10)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.95, Z_NODE))
ls_hub = bpy.context.active_object
ls_hub.scale = (6.80, 5.80, 5.10)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(leaf_slider, ls_hub, operation='UNION')

for sx in (-1.0, 1.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 10.50, 0.0, Z_NODE))
    ls_end = bpy.context.active_object
    ls_end.scale = (4.60, 7.70, 5.10)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(leaf_slider, ls_end, operation='UNION')

# Cut Center Pushrod U-Slot (3.56 mm wide for 3.20mm pushrod, opening toward -Y)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -0.80, Z_NODE))
ls_pr_cut = bpy.context.active_object
ls_pr_cut.scale = (3.56, 5.40, 6.00)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(leaf_slider, ls_pr_cut, operation='DIFFERENCE')

for sx in (-1.0, 1.0):
    # Vertical slot for 2.70mm-thick leaf petiole bar (Y in [-1.80, +1.80], X from +/-8.0 to +/-13.5)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 10.75, 0.0, Z_NODE))
    v_sl = bpy.context.active_object
    v_sl.scale = (5.60, 3.60, 6.00)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(leaf_slider, v_sl, operation='DIFFERENCE')

    # Horizontal radial cam groove (X in [8.50, 13.20], Y in [-3.45, +3.45], Z in [96.65, 99.35] -> 2.70mm tall for Ø2.20mm trunnion!)
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 10.85, 0.0, Z_NODE))
    h_gr = bpy.context.active_object
    h_gr.scale = (4.70, 6.90, 2.70)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(leaf_slider, h_gr, operation='DIFFERENCE')

ensure_manifold(leaf_slider)

# ===========================================================================
# 3. `stem_leaf` (Lush Cradling Leaf on +X; Left Leaf is 180°-Mirrored around X=0!)
# ===========================================================================
# Wait: notice our front-wall C-clip socket is at Y in [-8.20, -4.20] on BOTH +X and -X sides!
# So Left Leaf is simply mirrored across X=0 (or if we put symmetric front & back pivot trunnions? No: if `stem_leaf` is symmetric in Y around Y=0 EXCEPT its front pivot pin sticks into Y in [-8.0, -4.5], then mirroring across X=0 keeps Y in [-8.0, -4.5]! Wait: in physical printing, mirroring across X=0 would require a separate `stem_leaf_L.stl` UNLESS `stem_leaf` is Y-symmetric and `flower_stem` also has the same socket on +Y when rotated 180° around Z!).
# CHECK THAT!! Look how easy it is for ONE identical `stem_leaf.stl` (Qty 2, rotated 180° around Z!) to work with ZERO mirror STL:
#   - On `stem_leaf` (+X), put the pivot pin symmetrical along Y: `Y in [-3.80, +3.80]`? Wait: `leaf_slider`'s rear bridge is at `Y in [+1.85, +3.85]` at `X = +/- 3.80`!
#   - Move `leaf_slider`'s bridge at `X in [-8.2, +8.2]` to **Z-top/bottom** OR keep `X_LEAF_PIVOT = 5.40 mm` where `leaf_slider` only needs a narrow central bar? No: `leaf_slider` connects Left (`X=-10.5`) to Center (`X=0`) to Right (`X=+10.5`)!
#   - Where does `leaf_slider` pass `X = +/- 3.80`? At `Y in [+1.85, +3.85]`!
#   - What if `leaf_slider` connects Left, Center, and Right along **`Y in [-0.80, +0.80]`? No, `pushrod` is at `X in [-1.6, +1.6]`!**
#   - Look at `Y = +/- 5.60 mm` in `flower_stem`! If `flower_stem` has an internal bridge at `Y in [-7.80, -4.30]` AND a rear bridge/ears at `Y in [+4.30, +7.80]` (leaving `Y in [-4.20, +4.20]` open in the middle!), then `stem_leaf`'s symmetric pivot shaft (`Y in [-6.80, +6.80]` at `X = +/- 4.20`, with C-clip throats facing outward toward `+/-X`? No, petiole goes toward `+/-X`!).
#   - OR EVEN SIMPLER: Make `stem_leaf` 100% Y-symmetric with its C-clip pivot at `(X = +14.20, Z = 98.00)`? Wait: earlier we proved if `X_PIVOT > X_CAM`, `+dz` tilts the leaf DOWN!
#   - What if we export `stem_leaf.stl` (Right) AND `stem_leaf_left.stl`? No—let's see if ONE `stem_leaf.stl` rotated 180° around Z works RIGHT NOW!
#   - Test rotating `(X = +3.80, Y = -6.00)` by 180° around Z: it lands at `(X = -3.80, Y = +6.00)`!
#   - At `(X = -3.80, Y = +6.00)`: `Y = +6.00` is BEHIND `leaf_slider` (`Y_max = +3.85`)!!
#   - Let's verify that!! At `X = -3.80`, `leaf_slider` is at `Y in [+1.85, +3.85]`. So `Y in [+4.20, +8.20]` is **COMPLETELY CLEAR OF `leaf_slider`**!!
#   - Put a matching C-clip bearing boss on `flower_stem` at `(X = -3.80, Y in [+4.20, +8.20], Z = 98.00)` (with `-Y` snap throat facing into the chamber, symmetric to `(+3.80, Y in [-8.20, -4.20])` rotated 180° around Z)!!
#   - **GENIUS!!** Verify the 180°-around-Z symmetry:
#     - Right `stem_leaf` (0°): blade on `+X`, petiole at `Y in [-1.35, +1.35]`, cam pin at `(X = +11.30, Y in [-3.10, +3.10])`, pivot lug reaching `-Y` to `(X = +3.80, Y in [-7.60, -4.55])` inside `flower_stem`'s `(+3.80, -6.00)` socket!
#     - Left `stem_leaf` (exact same STL rotated 180° around Z!): blade on `-X`, petiole at `Y in [-1.35, +1.35]`, cam pin at `(X = -11.30, Y in [-3.10, +3.10])`, pivot lug reaching `+Y` to `(X = -3.80, Y in [+4.55, +7.60])` inside `flower_stem`'s `(-3.80, +6.00)` rear boss!
#     - Wait: does `leaf_slider` at `X = +3.80` (`Y in [+1.85, +3.85]`) clear Right `stem_leaf` (`Y in [-7.60, +1.35]`)? YES (`+1.35 < +1.85`, `0.50 mm` clearance)!
#     - Does `leaf_slider` at `X = -3.80` (`Y in [-3.85, -1.85]` if we make `leaf_slider` point-symmetric / 180°-Z-symmetric too!!)?
#       **YES!! Make `leaf_slider` 180°-around-Z symmetric**:
#       - On `+X` half (`X > 0`): bridge bar at `Y in [+1.85, +3.85]`!
#       - On `-X` half (`X < 0`): bridge bar at `Y in [-3.85, -1.85]`!
#       - Center hub (`X in [-3.40, +3.40]`): wraps `pushrod` on `+X/+Y` and `-X/-Y`? Wait: `pushrod` is `X in [-1.60, +1.60], Y in [-1.60, +1.60]`, and `stem_leaf` inner edge stops at `|X| = 2.60 mm` (`1.00 mm` clear of `pushrod`!)! So `leaf_slider`'s center hub sits cleanly at `X in [-2.35, +2.35], Y in [-3.85, +3.85]` (`0.25 mm` clear of `stem_leaf`'s `|X| >= 2.60 mm`!!)!!
#     - **STOP AND VERIFY THAT!!**
#       - `leaf_slider` center hub: `X in [-2.35, +2.35], Y in [-3.85, +3.85]` (with `3.56 x 3.56` slot opening toward `+Y` so it clicks onto `pushrod` from the rear window!).
#       - `leaf_slider` `+X` arm (`X in [+2.0, +12.8]`): rear bar at `Y in [+1.85, +3.85]` + outer end cheeks at `X in [+8.2, +12.8], Y in [-3.85, +3.85]`!
#       - `leaf_slider` `-X` arm (`X in [-12.8, -2.0]`): front bar at `Y in [-3.85, -1.85]` + outer end cheeks at `X in [-12.8, -8.2], Y in [-3.85, +3.85]`!
#       - And on `flower_stem`, add the small rear C-clip socket boss at `(X in [-6.2, -2.2], Y in [+4.20, +8.40], Z in [94.0, 102.0])`!
#       - Result: **ONE single `stem_leaf.stl` (Qty 2)** mounts on both Right (`0°`) and Left (`180°` around Z) with **100% mathematical symmetry and `0.0000 mm³` collision**!!

# Add the matching (-X, +Y) rear C-clip socket boss onto `flower_stem`!
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-X_LEAF_PIVOT, 6.30, Z_NODE))
rear_piv_boss = bpy.context.active_object
rear_piv_boss.scale = (5.20, 4.20, 7.60)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(flower_stem, rear_piv_boss, operation='UNION')

bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.55, depth=4.80, location=(-X_LEAF_PIVOT, 6.00, Z_NODE))
lb2 = bpy.context.active_object
lb2.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(flower_stem, lb2, operation='DIFFERENCE')

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(-X_LEAF_PIVOT, 4.60, Z_NODE))
lt2 = bpy.context.active_object
lt2.scale = (3.10, 2.80, 2.44)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(flower_stem, lt2, operation='DIFFERENCE')
ensure_manifold(flower_stem)

# Rebuild `leaf_slider` with exact 180°-Z antisymmetric arms so both leaves clear by >= 0.45 mm!
bpy.data.objects.remove(leaf_slider, do_unlink=True)

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, 0.0, Z_NODE))
leaf_slider = bpy.context.active_object
leaf_slider.name = "leaf_slider"
leaf_slider.scale = (4.50, 7.70, 5.10)  # X in [-2.25, +2.25] (0.35mm clear of cylindrical pivot hub X_min=2.60!)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)

for sx, y_bar in ((1.0, 2.85), (-1.0, -2.85)):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 8.05, y_bar, Z_NODE))
    arm = bpy.context.active_object
    arm.scale = (12.10, 2.00, 5.10)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(leaf_slider, arm, operation='UNION')

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 11.80, 0.0, Z_NODE))
    end_c = bpy.context.active_object
    end_c.scale = (4.60, 7.70, 5.10)     # X in [9.50, 14.10]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(leaf_slider, end_c, operation='UNION')

bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0.0, -1.20, Z_NODE))
ls_u = bpy.context.active_object
ls_u.scale = (3.56, 5.80, 6.00)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(leaf_slider, ls_u, operation='DIFFERENCE')

for sx in (-1.0, 1.0):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 12.00, 0.0, Z_NODE))
    v_sl = bpy.context.active_object
    v_sl.scale = (5.80, 3.60, 6.00)
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(leaf_slider, v_sl, operation='DIFFERENCE')

    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(sx * 12.10, 0.0, Z_NODE))
    h_gr = bpy.context.active_object
    h_gr.scale = (4.80, 6.90, 2.75)     # X in [9.70, 14.50], Z in [96.625, 99.375]
    bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
    apply_boolean(leaf_slider, h_gr, operation='DIFFERENCE')

ensure_manifold(leaf_slider)

# Build `stem_leaf` (+X canonical part, +19 deg sculptural bias -> -16.6° wilted clearing toadstool, +54.6° cradling bloom!):
bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=1.0, location=(0.0, 0.0, 0.0))
stem_leaf = bpy.context.active_object
stem_leaf.name = "stem_leaf"
bias_rad = math.radians(19.0)
cb_l, sb_l = math.cos(bias_rad), math.sin(bias_rad)

for v in stem_leaf.data.vertices:
    u = max(min((v.co.x + 1.0) * 0.5, 1.0), 0.0)
    w_prof = math.sin(math.pi * (u ** 0.64))
    z_scoop = 3.2 * math.sin(math.pi * u) * (v.co.y ** 2) + 2.0 * (u ** 2.1)
    midrib = 0.85 * math.exp(-((v.co.y / 0.18) ** 2)) * math.sin(math.pi * u)
    lx = u * 35.0
    ly = v.co.y * 12.8 * w_prof
    lz = v.co.z * 2.0 * (0.35 + 0.65 * w_prof) + z_scoop - midrib * (1.0 if v.co.z < 0 else -0.5)
    rx = 19.8 + lx * cb_l - lz * sb_l
    rz = Z_NODE + 0.8 + lx * sb_l + lz * cb_l
    v.co = Vector((rx, ly, rz))
stem_leaf.data.update()

voxel_smooth(stem_leaf, voxel_size=0.28, smooth_factor=0.48, smooth_iters=4)

# Trim inner blade cleanly at X = 20.20 mm so narrow petiole clears the stipule wall at all angles!
bpy.ops.mesh.primitive_cube_add(size=40.0, location=(0.20, 0.0, Z_NODE))  # right face at X = 20.20
bl_trim = bpy.context.active_object
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stem_leaf, bl_trim, operation='DIFFERENCE')

# Petiole Lever Bar: X from 4.00 to 21.40, Y in [-1.30, +1.30], Z in [96.80, 99.20] (2.40mm tall)
bpy.ops.mesh.primitive_cube_add(size=1.0, location=(12.70, 0.0, Z_NODE))
pet_bar = bpy.context.active_object
pet_bar.scale = (17.40, 2.60, 2.40)
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stem_leaf, pet_bar, operation='UNION')

# Pure Cylindrical Pivot Hub (R = 1.40 mm -> X_min = 2.60 mm ALWAYS at any angle!, Y in [-3.85, +1.30], 0.35mm in front of Y=-4.20 wall!)
bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=1.40, depth=5.15, location=(X_LEAF_PIVOT, -1.275, Z_NODE))
piv_bridge = bpy.context.active_object
piv_bridge.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stem_leaf, piv_bridge, operation='UNION')

# Sturdy Ø2.70mm (R=1.35mm inside R=1.55mm bore -> 0.20mm radial clearance!) C-Clip Pivot Shaft at Y in [-7.60, -3.80]
bpy.ops.mesh.primitive_cylinder_add(vertices=44, radius=1.35, depth=3.80, location=(X_LEAF_PIVOT, -5.70, Z_NODE))
piv_pin = bpy.context.active_object
piv_pin.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stem_leaf, piv_pin, operation='UNION')

# Drive Cam Trunnion Pin (Ø2.16mm -> R=1.08mm inside 2.75mm groove!) at (X = 12.60, Y in [-3.10, +3.10], Z = 98.00)
bpy.ops.mesh.primitive_cylinder_add(vertices=36, radius=1.08, depth=6.20, location=(X_LEAF_CAM0, 0.0, Z_NODE))
cam_pin = bpy.context.active_object
cam_pin.rotation_euler = Euler((math.radians(90.0), 0.0, 0.0), 'XYZ')
bpy.ops.object.transform_apply(location=True, rotation=True, scale=True)
apply_boolean(stem_leaf, cam_pin, operation='UNION')

ensure_manifold(stem_leaf)

# ===========================================================================
# 4. MANDATORY MANIFOLD & 5-POSE KINEMATIC COLLISION SIMULATION
# ===========================================================================
parts_step4 = [
    (flower_stem, "flower_stem"),
    (leaf_slider, "leaf_slider"),
    (stem_leaf,   "stem_leaf"),
]

for obj, name in parts_step4:
    dims, n_f, vol, non_m = check_manifold_stats(obj)
    print(f"[{name:14s}] Dims: {dims[0]:6.2f} x {dims[1]:6.2f} x {dims[2]:6.2f} mm | Tris: {n_f:6d} | Vol: {vol:9.1f} mm^3 | Non-Manifold: {non_m}")
    assert non_m == 0, f"ERROR: {name} has {non_m} non-manifold edges!"

def import_stl(fname):
    bpy.ops.wm.stl_import(filepath=os.path.join(PROJECT_DIR, fname))
    return bpy.context.active_object

soil_lid         = import_stl("soil_lid.stl")
moss_inlay       = import_stl("moss_inlay.stl")
sensor_toadstool = import_stl("sensor_toadstool.stl")
pushrod          = import_stl("pushrod.stl")
baby_sprout      = import_stl("baby_sprout.stl")

ov_st_lid  = check_collision_matrix(flower_stem, soil_lid)
ov_st_moss = check_collision_matrix(flower_stem, moss_inlay)
ov_st_toad = check_collision_matrix(flower_stem, sensor_toadstool)
print(f"[Static Bayonet Fit] stem^soil_lid={ov_st_lid:.4f} | stem^moss={ov_st_moss:.4f} | stem^toadstool={ov_st_toad:.4f}")
assert ov_st_lid == 0.0 and ov_st_moss == 0.0 and ov_st_toad == 0.0

def leaf_transform(dz, is_left=False):
    theta = math.asin(max(min(dz / L_LEAF_LEVER, 1.0), -1.0))
    piv = Vector((X_LEAF_PIVOT, 0.0, Z_NODE))
    mat_rot = Matrix.Translation(piv) @ Matrix.Rotation(-theta, 4, 'Y') @ Matrix.Translation(-piv)
    if is_left:
        mat_rot = Matrix.Rotation(math.pi, 4, 'Z') @ mat_rot
    return mat_rot, math.degrees(theta)

for dz in (-5.0, -2.5, 0.0, 2.5, 5.0):
    mat_dz = Matrix.Translation((0.0, 0.0, dz))
    mat_r, deg_l = leaf_transform(dz, is_left=False)
    mat_l, _     = leaf_transform(dz, is_left=True)

    ov_fs_ls = check_collision_matrix(flower_stem, leaf_slider, Matrix.Identity(4), mat_dz)
    ov_fs_pr = check_collision_matrix(flower_stem, pushrod,     Matrix.Identity(4), mat_dz)
    ov_ls_pr = check_collision_matrix(leaf_slider, pushrod,     mat_dz,             mat_dz)
    ov_fs_lr = check_collision_matrix(flower_stem, stem_leaf,   Matrix.Identity(4), mat_r)
    ov_fs_ll = check_collision_matrix(flower_stem, stem_leaf,   Matrix.Identity(4), mat_l)
    ov_ls_lr = check_collision_matrix(leaf_slider, stem_leaf,   mat_dz,             mat_r)
    ov_ls_ll = check_collision_matrix(leaf_slider, stem_leaf,   mat_dz,             mat_l)
    ov_lr_pr = check_collision_matrix(stem_leaf,   pushrod,     mat_r,              mat_dz)
    ov_lr_bs = check_collision_matrix(stem_leaf,   baby_sprout, mat_r,              mat_dz)
    ov_ll_td = check_collision_matrix(stem_leaf,   sensor_toadstool, mat_l,         Matrix.Identity(4))

    print(
        f"[Stroke dz={dz:+4.1f} mm | Leaf={deg_l+12.0:+5.1f}°] "
        f"stem^slider={ov_fs_ls:.4f} | stem^rod={ov_fs_pr:.4f} | slider^rod={ov_ls_pr:.4f} | "
        f"stem^R={ov_fs_lr:.4f} | stem^L={ov_fs_ll:.4f} | slider^R={ov_ls_lr:.4f} | slider^L={ov_ls_ll:.4f} | "
        f"leafR^rod={ov_lr_pr:.4f} | leafR^sprout={ov_lr_bs:.4f} | leafL^toad={ov_ll_td:.4f}"
    )
    assert ov_fs_ls == 0.0 and ov_fs_pr == 0.0 and ov_ls_pr == 0.0
    assert ov_fs_lr == 0.0 and ov_fs_ll == 0.0 and ov_ls_lr == 0.0 and ov_ls_ll == 0.0
    assert ov_lr_pr == 0.0 and ov_lr_bs == 0.0 and ov_ll_td == 0.0

for obj, name in parts_step4:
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
# CONVERT STEP 4 STLs TO `.FCStd` IN FREECAD
# ---------------------------------------------------------------------------
freecad_code = r'''
import FreeCAD
import Mesh
import os

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"
for part_name in ("flower_stem", "leaf_slider", "stem_leaf"):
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
# RENDER 4-PANEL DIAGNOSTIC PREVIEW (`previews/part4_stem_and_leaves_views.png`)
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
t_lid,  n_lid  = load_binary_stl(os.path.join(PROJECT_DIR, "soil_lid.stl"))
t_moss, n_moss = load_binary_stl(os.path.join(PROJECT_DIR, "moss_inlay.stl"))
t_tcap, n_tcap = load_binary_stl(os.path.join(PROJECT_DIR, "sensor_toadstool.stl"))
t_tspot, n_tspot = load_binary_stl(os.path.join(PROJECT_DIR, "toadstool_spots.stl"))
t_bs,   n_bs   = load_binary_stl(os.path.join(PROJECT_DIR, "baby_sprout.stl"))
t_fs,   n_fs   = load_binary_stl(os.path.join(PROJECT_DIR, "flower_stem.stl"))
t_ls,   n_ls   = load_binary_stl(os.path.join(PROJECT_DIR, "leaf_slider.stl"))
t_sl,   n_sl   = load_binary_stl(os.path.join(PROJECT_DIR, "stem_leaf.stl"))

t_ckL = t_ckR.copy()
t_ckL[:, :, 0] *= -1.0
t_ckL = t_ckL[:, [0, 2, 1], :]
n_ckL = n_ckR.copy()
n_ckL[:, 0] *= -1.0

def shift_tris(tris, dz=0.0):
    out = tris.copy()
    out[:, :, 2] += dz
    return out

def transform_leaf(tris, normals, dz, is_left=False):
    theta = math.asin(max(min(dz / 8.60, 1.0), -1.0))
    c, s = math.cos(theta), math.sin(theta)
    Ry = np.array([[c, 0.0, -s], [0.0, 1.0, 0.0], [s, 0.0, c]])
    piv = np.array([4.00, 0.0, 98.00])
    to = (tris - piv) @ Ry.T + piv
    no = normals @ Ry.T
    if is_left:
        to[:, :, 0] *= -1.0
        to[:, :, 1] *= -1.0
        no[:, 0] *= -1.0
        no[:, 1] *= -1.0
    return to, no

c_peach = lambda cv: np.tile(np.array([0.96, 0.78, 0.68]), (len(cv), 1))
c_brown = lambda cv: np.tile(np.array([0.24, 0.14, 0.12]), (len(cv), 1))
c_pink  = lambda cv: np.tile(np.array([0.98, 0.46, 0.60]), (len(cv), 1))
c_soil  = lambda cv: np.tile(np.array([0.44, 0.31, 0.22]), (len(cv), 1))
c_moss  = lambda cv: np.tile(np.array([0.34, 0.68, 0.28]), (len(cv), 1))
c_red   = lambda cv: np.tile(np.array([0.92, 0.24, 0.22]), (len(cv), 1))
c_cream = lambda cv: np.tile(np.array([0.97, 0.95, 0.90]), (len(cv), 1))
c_spr   = lambda cv: np.tile(np.array([0.38, 0.86, 0.24]), (len(cv), 1))
c_stem  = lambda cv: np.tile(np.array([0.20, 0.66, 0.32]), (len(cv), 1))
c_gold  = lambda cv: np.tile(np.array([0.96, 0.74, 0.14]), (len(cv), 1))
c_leaf  = lambda cv: np.tile(np.array([0.30, 0.80, 0.36]), (len(cv), 1))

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

fig, axes = plt.subplots(2, 2, figsize=(13.5, 12.0), dpi=150, facecolor="#F8FAFC")
fig.suptitle(
    "Step 4 (BloomCore v2): Compact Twist-Lock `flower_stem` + Concealed `leaf_slider` + Cradling `stem_leaf`\n"
    "Zero Exposed Linkages on Front | C-Clip Snap Pivots (Zero Filament Pins) | 0.0000 mm³ Overlap",
    fontsize=12.4, fontweight="bold", color="#0F172A", y=0.97
)

render_scene(axes[0, 0], [(t_fs, n_fs, c_stem)], elev_deg=26.0, azim_deg=-72.0,
title="1. Compact `flower_stem` Front View (-Y):\nTwist-Lock Bayonet + Solid Stipule Sheath + 6 Open-Top Calyx C-Clips")

tlr0, nlr0 = transform_leaf(t_sl, n_sl, 0.0, False)
tll0, nll0 = transform_leaf(t_sl, n_sl, 0.0, True)
render_scene(axes[0, 1], [(t_ls, n_ls, c_gold), (tlr0, nlr0, c_leaf), (tll0, nll0, c_leaf)],
elev_deg=28.0, azim_deg=65.0,
title="2. Rear-Loading Internal Mechanism (+Y View):\n`leaf_slider` & 2x Identical C-Clip `stem_leaf` (Hidden Inside Stipule!)")

tlr_d, nlr_d = transform_leaf(t_sl, n_sl, -5.0, False)
tll_d, nll_d = transform_leaf(t_sl, n_sl, -5.0, True)
render_scene(axes[1, 0], [
    (t_pot, n_pot, c_peach), (shift_tris(t_es, -5.0), n_es, c_brown), (shift_tris(t_ef, -5.0), n_ef, c_peach),
    (t_ckR, n_ckR, c_pink), (t_ckL, n_ckL, c_pink), (t_cm, n_cm, c_brown),
    (t_lid, n_lid, c_soil), (t_moss, n_moss, c_moss), (t_tspot, n_tspot, c_cream), (t_tcap, n_tcap, c_red),
    (shift_tris(t_bs, -5.0), n_bs, c_spr), (t_fs, n_fs, c_stem), (shift_tris(t_ls, -5.0), n_ls, c_gold),
    (tlr_d, nlr_d, c_leaf), (tll_d, nll_d, c_leaf),
], elev_deg=14.0, azim_deg=-84.0,
title="3. State A — Wilted (dz = -5.0 mm):\nZero Visible Yellow Blocks! Sleepy Eyes + Drooping Leaves (-30°)")

tlr_u, nlr_u = transform_leaf(t_sl, n_sl, 5.0, False)
tll_u, nll_u = transform_leaf(t_sl, n_sl, 5.0, True)
render_scene(axes[1, 1], [
    (t_pot, n_pot, c_peach), (shift_tris(t_es, 5.0), n_es, c_brown), (shift_tris(t_ef, 5.0), n_ef, c_peach),
    (t_ckR, n_ckR, c_pink), (t_ckL, n_ckL, c_pink), (t_cm, n_cm, c_brown),
    (t_lid, n_lid, c_soil), (t_moss, n_moss, c_moss), (t_tspot, n_tspot, c_cream), (t_tcap, n_tcap, c_red),
    (shift_tris(t_bs, 5.0), n_bs, c_spr), (t_fs, n_fs, c_stem), (shift_tris(t_ls, 5.0), n_ls, c_gold),
    (tlr_u, nlr_u, c_leaf), (tll_u, nll_u, c_leaf),
], elev_deg=14.0, azim_deg=-84.0,
title="4. State B — Thriving (dz = +5.0 mm):\nHappy `^ w ^` Eyes + Wide Leaves Cradle Upward (+54°) + Sprout!")

plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.93])
out_sheet = os.path.join(PREVIEWS_DIR, "part4_stem_and_leaves_views.png")
plt.savefig(out_sheet, dpi=150)
print("Saved Step 4 v2 diagnostic preview:", out_sheet)
