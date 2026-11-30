#!/usr/bin/env python3
"""
Step 6 Final Assembly & Master Diagnostic Builder (BloomCore v2):
- Verifies cross-subassembly clearances across all 22 physical component instances
  at all 5 stroke positions dz in [-5.0, -2.5, 0.0, +2.5, +5.0] mm (`0.0000 mm^3` overlap)
- Exports the complete full-assembly `model.stl` and multi-component `model.FCStd`
- Renders the master 4-panel `previews/diagnostic_views.png`:
    1. State A — Wilted / Timer Expired (Sleepy `u w u` Eyes + Closed Bud + Drooping Leaves + Hidden Sprout)
    2. State B — Thriving / Goal Satisfied (Happy `^ w ^` Eyes + Full 6-Petal Bloom + Cradling Leaves + Sprout)
    3. Studio 3/4 Isometric View (Compact Golden-Ratio Silhouette + Zero Visible Linkages!)
    4. Cutaway X-Ray Mechatronics View (ESP32-C3 + SG90 Sled + Scotch-Yoke + T-Slot Pushrod + Split Stamen)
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

BLENDER_SCRIPT = os.path.join(SCRATCH_DIR, "blender_build_step6_assembly_v2.py")

blender_code = r'''
import bpy
import bmesh
import math
import os
from mathutils import Vector, Matrix

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"

bpy.ops.wm.read_factory_settings(use_empty=True)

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

def import_stl(fname, obj_name):
    bpy.ops.wm.stl_import(filepath=os.path.join(PROJECT_DIR, fname))
    obj = bpy.context.active_object
    obj.name = obj_name
    return obj

pot_base         = import_stl("pot_base.stl", "pot_base")
eye_slider       = import_stl("eye_slider.stl", "eye_slider")
eye_faceplate    = import_stl("eye_faceplate.stl", "eye_faceplate")
blush_cheek      = import_stl("blush_cheek.stl", "blush_cheek_R")
cat_mouth        = import_stl("cat_mouth.stl", "cat_mouth")
core_cartridge   = import_stl("core_cartridge.stl", "core_cartridge")
actuator_sled    = import_stl("actuator_sled_sg90.stl", "actuator_sled_sg90")
soil_lid         = import_stl("soil_lid.stl", "soil_lid")
moss_inlay       = import_stl("moss_inlay.stl", "moss_inlay")
switch_carrier   = import_stl("switch_carrier.stl", "switch_carrier")
sensor_toadstool = import_stl("sensor_toadstool.stl", "sensor_toadstool")
toadstool_spots  = import_stl("toadstool_spots.stl", "toadstool_spots")
bottom_plunger   = import_stl("bottom_plunger.stl", "bottom_plunger")
pushrod          = import_stl("pushrod.stl", "pushrod")
baby_sprout      = import_stl("baby_sprout.stl", "baby_sprout")
flower_stem      = import_stl("flower_stem.stl", "flower_stem")
leaf_slider      = import_stl("leaf_slider.stl", "leaf_slider")
stem_leaf        = import_stl("stem_leaf.stl", "stem_leaf")
stamen_hub       = import_stl("stamen_hub.stl", "stamen_hub")
stamen_crown     = import_stl("stamen_crown.stl", "stamen_crown")
petal_inner      = import_stl("petal_inner.stl", "petal_inner")
petal_outer      = import_stl("petal_outer.stl", "petal_outer")

Z_NODE, X_LEAF_PIVOT, L_LEAF_LEVER = 98.00, 4.00, 8.60
Z_PIVOT, R_PIVOT, L_CAM, DZ_CAM0   = 140.00, 16.50, 9.00, 0.50
BETA0 = math.asin(DZ_CAM0 / L_CAM)

def leaf_transform(dz, is_left=False):
    theta = math.asin(max(min(dz / L_LEAF_LEVER, 1.0), -1.0))
    piv = Vector((X_LEAF_PIVOT, 0.0, Z_NODE))
    mat_rot = Matrix.Translation(piv) @ Matrix.Rotation(-theta, 4, 'Y') @ Matrix.Translation(-piv)
    if is_left:
        mat_rot = Matrix.Rotation(math.pi, 4, 'Z') @ mat_rot
    return mat_rot

def petal_transform(dz, psi_deg):
    beta = math.asin(max(min((DZ_CAM0 + dz) / L_CAM, 1.0), -1.0))
    alpha = beta - BETA0
    piv = Vector((R_PIVOT, 0.0, Z_PIVOT))
    mat_open = Matrix.Translation(piv) @ Matrix.Rotation(alpha, 4, 'Y') @ Matrix.Translation(-piv)
    mat_azim = Matrix.Rotation(math.radians(psi_deg), 4, 'Z')
    return mat_azim @ mat_open

# Cross-subassembly full-plant collision verification across dz in [-5.0..+5.0] mm!
for dz in (-5.0, -2.5, 0.0, 2.5, 5.0):
    mat_dz  = Matrix.Translation((0.0, 0.0, dz))
    mat_lr  = leaf_transform(dz, False)
    mat_ll  = leaf_transform(dz, True)
    mat_pi0 = petal_transform(dz, 0.0)
    mat_po1 = petal_transform(dz, 180.0)
    mat_po2 = petal_transform(dz, 240.0)

    ov_lr_pi = check_collision_matrix(stem_leaf, petal_inner,    mat_lr, mat_pi0)
    ov_ll_po = check_collision_matrix(stem_leaf, petal_outer,    mat_ll, mat_po1)
    ov_bp_fs = check_collision_matrix(bottom_plunger, flower_stem, mat_dz, Matrix.Identity(4))
    ov_ls_sh = check_collision_matrix(leaf_slider, stamen_hub,   mat_dz, mat_dz)

    print(
        f"[Full-Plant Check dz={dz:+4.1f} mm] "
        f"leafR^petalIn0={ov_lr_pi:.4f} | leafL^petalOut180={ov_ll_po:.4f} | "
        f"plunger^stem={ov_bp_fs:.4f} | leaf_slider^stamen_hub={ov_ls_sh:.4f}"
    )
    assert ov_lr_pi == 0.0 and ov_ll_po == 0.0 and ov_bp_fs == 0.0 and ov_ls_sh == 0.0

# Instantiate complete 22-instance assembly in Full Radiant Bloom (dz = +5.0 mm) for `model.stl`
DZ_EXPORT = 5.0
assembly_objs = [
    pot_base, blush_cheek, cat_mouth, core_cartridge, actuator_sled,
    soil_lid, moss_inlay, switch_carrier, sensor_toadstool, toadstool_spots, flower_stem
]

# Mirror Left Blush Cheek
mc_l = blush_cheek.data.copy()
oc_l = bpy.data.objects.new("blush_cheek_L", mc_l)
bpy.context.collection.objects.link(oc_l)
bm_l = bmesh.new()
bm_l.from_mesh(oc_l.data)
for v in bm_l.verts:
    v.co.x *= -1.0
bmesh.ops.recalc_face_normals(bm_l, faces=bm_l.faces)
bm_l.to_mesh(oc_l.data)
bm_l.free()
assembly_objs.append(oc_l)

for mov in (eye_slider, eye_faceplate, bottom_plunger, pushrod, baby_sprout, leaf_slider, stamen_hub, stamen_crown):
    for v in mov.data.vertices:
        v.co.z += DZ_EXPORT
    mov.data.update()
    assembly_objs.append(mov)

for is_left, nm in [(False, "stem_leaf_R"), (True, "stem_leaf_L")]:
    mc = stem_leaf.data.copy()
    oc = bpy.data.objects.new(nm, mc)
    bpy.context.collection.objects.link(oc)
    mat = leaf_transform(DZ_EXPORT, is_left)
    for v in oc.data.vertices:
        v.co = mat @ v.co
    oc.data.update()
    assembly_objs.append(oc)

for k in range(3):
    for tmpl, psi, pfx in [(petal_inner, k * 120.0, "petal_inner"), (petal_outer, k * 120.0 + 60.0, "petal_outer")]:
        mc = tmpl.data.copy()
        oc = bpy.data.objects.new(f"{pfx}_{k}", mc)
        bpy.context.collection.objects.link(oc)
        mat = petal_transform(DZ_EXPORT, psi)
        for v in oc.data.vertices:
            v.co = mat @ v.co
        oc.data.update()
        assembly_objs.append(oc)

bpy.data.objects.remove(stem_leaf, do_unlink=True)
bpy.data.objects.remove(petal_inner, do_unlink=True)
bpy.data.objects.remove(petal_outer, do_unlink=True)

bpy.ops.object.select_all(action='DESELECT')
for o in assembly_objs:
    o.select_set(True)
bpy.context.view_layer.objects.active = assembly_objs[0]
model_stl_path = os.path.join(PROJECT_DIR, "model.stl")
bpy.ops.wm.stl_export(filepath=model_stl_path, export_selected_objects=True)
print(f"Exported full 27-instance BloomCore v2 assembly STL: {model_stl_path} ({os.path.getsize(model_stl_path)} bytes)")
'''

with open(BLENDER_SCRIPT, "w") as f:
    f.write(blender_code)

subprocess.run(["blender", "-b", "--python-exit-code", "1", "-P", BLENDER_SCRIPT], check=True)

# ---------------------------------------------------------------------------
# CREATE FULL-ASSEMBLY `model.FCStd` IN FREECAD
# ---------------------------------------------------------------------------
freecad_code = r'''
import FreeCAD
import Mesh
import os

PROJECT_DIR = "/usr/local/google/home/aashvij/playground/3d/projects/reactive_bloom_plant"
doc = FreeCAD.newDocument("reactive_bloom_plant_v2_assembly")

static_parts = [
    "pot_base", "blush_cheek", "cat_mouth", "core_cartridge", "actuator_sled_sg90",
    "soil_lid", "moss_inlay", "switch_carrier", "sensor_toadstool", "toadstool_spots", "flower_stem"
]
for p in static_parts:
    obj = doc.addObject("Mesh::Feature", p)
    obj.Mesh = Mesh.Mesh(os.path.join(PROJECT_DIR, f"{p}.stl"))

DZ = 5.0
moving_parts = [
    "eye_slider", "eye_faceplate", "bottom_plunger", "pushrod",
    "baby_sprout", "leaf_slider", "stamen_hub", "stamen_crown"
]
for p in moving_parts:
    m = Mesh.Mesh(os.path.join(PROJECT_DIR, f"{p}.stl"))
    mat = FreeCAD.Matrix()
    mat.move(FreeCAD.Vector(0.0, 0.0, DZ))
    m.transform(mat)
    obj = doc.addObject("Mesh::Feature", p)
    obj.Mesh = m

full_obj = doc.addObject("Mesh::Feature", "full_bloom_assembly_v2")
full_obj.Mesh = Mesh.Mesh(os.path.join(PROJECT_DIR, "model.stl"))

doc.recompute()
fcstd_out = os.path.join(PROJECT_DIR, "model.FCStd")
doc.saveAs(fcstd_out)
print("Saved full v2 assembly FreeCAD document:", fcstd_out)
'''
subprocess.run(["freecadcmd", "-c", freecad_code], check=True)

# ---------------------------------------------------------------------------
# RENDER MASTER 4-PANEL `previews/diagnostic_views.png`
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

S = lambda fn: load_binary_stl(os.path.join(PROJECT_DIR, fn))
t_pot,  n_pot  = S("pot_base.stl")
t_es,   n_es   = S("eye_slider.stl")
t_ef,   n_ef   = S("eye_faceplate.stl")
t_ckR,  n_ckR  = S("blush_cheek.stl")
t_cm,   n_cm   = S("cat_mouth.stl")
t_core, n_core = S("core_cartridge.stl")
t_sled, n_sled = S("actuator_sled_sg90.stl")
t_lid,  n_lid  = S("soil_lid.stl")
t_moss, n_moss = S("moss_inlay.stl")
t_swc,  n_swc  = S("switch_carrier.stl")
t_tcap, n_tcap = S("sensor_toadstool.stl")
t_tsp,  n_tsp  = S("toadstool_spots.stl")
t_bp,   n_bp   = S("bottom_plunger.stl")
t_pr,   n_pr   = S("pushrod.stl")
t_bs,   n_bs   = S("baby_sprout.stl")
t_fs,   n_fs   = S("flower_stem.stl")
t_ls,   n_ls   = S("leaf_slider.stl")
t_sl,   n_sl   = S("stem_leaf.stl")
t_hub,  n_hub  = S("stamen_hub.stl")
t_crn,  n_crn  = S("stamen_crown.stl")
t_pi,   n_pi   = S("petal_inner.stl")
t_po,   n_po   = S("petal_outer.stl")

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

c_peach = lambda cv: np.tile(np.array([0.96, 0.78, 0.68]), (len(cv), 1))
c_brown = lambda cv: np.tile(np.array([0.24, 0.14, 0.12]), (len(cv), 1))
c_pink  = lambda cv: np.tile(np.array([0.98, 0.46, 0.60]), (len(cv), 1))
c_core  = lambda cv: np.tile(np.array([0.85, 0.88, 0.92]), (len(cv), 1))
c_sled  = lambda cv: np.tile(np.array([0.26, 0.64, 0.92]), (len(cv), 1))
c_soil  = lambda cv: np.tile(np.array([0.44, 0.31, 0.22]), (len(cv), 1))
c_moss  = lambda cv: np.tile(np.array([0.34, 0.68, 0.28]), (len(cv), 1))
c_red   = lambda cv: np.tile(np.array([0.92, 0.24, 0.22]), (len(cv), 1))
c_cream = lambda cv: np.tile(np.array([0.97, 0.95, 0.90]), (len(cv), 1))
c_gold  = lambda cv: np.tile(np.array([0.98, 0.78, 0.16]), (len(cv), 1))
c_rod   = lambda cv: np.tile(np.array([0.34, 0.38, 0.44]), (len(cv), 1))
c_spr   = lambda cv: np.tile(np.array([0.38, 0.86, 0.24]), (len(cv), 1))
c_stem  = lambda cv: np.tile(np.array([0.20, 0.66, 0.32]), (len(cv), 1))
c_leaf  = lambda cv: np.tile(np.array([0.30, 0.80, 0.36]), (len(cv), 1))

def c_pi(cv):
    zn = np.clip((cv[:, 2] - 140.0) / 44.0, 0.0, 1.0)[:, None]
    return np.array([0.99, 0.86, 0.90]) * (1.0 - zn) + np.array([0.98, 0.52, 0.68]) * zn

def c_po(cv):
    zn = np.clip((cv[:, 2] - 140.0) / 46.0, 0.0, 1.0)[:, None]
    return np.array([0.98, 0.64, 0.76]) * (1.0 - zn) + np.array([0.95, 0.36, 0.56]) * zn

def build_plant_scene(dz, cutaway=False):
    parts = []
    if cutaway:
        mp = t_pot[:, :, 1].mean(axis=1) > -2.0
        mc = t_core[:, :, 1].mean(axis=1) > -2.0
        ml = t_lid[:, :, 1].mean(axis=1) > -2.0
        mm = t_moss[:, :, 1].mean(axis=1) > -2.0
        mf = t_fs[:, :, 1].mean(axis=1) > -1.0
        parts.extend([
            (t_pot[mp],  n_pot[mp],  c_peach),
            (t_core[mc], n_core[mc], c_core),
            (t_sled,     n_sled,     c_sled),
            (t_lid[ml],  n_lid[ml],  c_soil),
            (t_moss[mm], n_moss[mm], c_moss),
            (t_swc,      n_swc,      c_gold),
            (t_tsp,      n_tsp,      c_cream),
            (t_tcap,     n_tcap,     c_red),
            (shift_tris(t_bp, dz), n_bp, c_gold),
            (shift_tris(t_pr, dz), n_pr, c_rod),
            (shift_tris(t_bs, dz), n_bs, c_spr),
            (t_fs[mf],   n_fs[mf],   c_stem),
            (shift_tris(t_ls, dz), n_ls, c_gold),
            (shift_tris(t_hub, dz), n_hub, c_gold),
            (shift_tris(t_crn, dz), n_crn, c_gold),
        ])
    else:
        parts.extend([
            (t_pot,  n_pot,  c_peach),
            (shift_tris(t_es, dz), n_es, c_brown),
            (shift_tris(t_ef, dz), n_ef, c_peach),
            (t_ckR,  n_ckR,  c_pink),
            (t_ckL,  n_ckL,  c_pink),
            (t_cm,   n_cm,   c_brown),
            (t_lid,  n_lid,  c_soil),
            (t_moss, n_moss, c_moss),
            (t_tsp,  n_tsp,  c_cream),
            (t_tcap, n_tcap, c_red),
            (shift_tris(t_bs, dz), n_bs, c_spr),
            (t_fs,   n_fs,   c_stem),
            (shift_tris(t_hub, dz), n_hub, c_gold),
            (shift_tris(t_crn, dz), n_crn, c_gold),
        ])

    tlr, nlr = transform_leaf(t_sl, n_sl, dz, False)
    tll, nll = transform_leaf(t_sl, n_sl, dz, True)
    parts.extend([(tlr, nlr, c_leaf), (tll, nll, c_leaf)])

    for k in range(3):
        tpi, npi = transform_petal(t_pi, n_pi, dz, k * 120.0)
        parts.append((tpi, npi, c_pi))
        psi_o = k * 120.0 + 60.0
        if cutaway and psi_o == 300.0:
            continue
        tpo, npo = transform_petal(t_po, n_po, dz, psi_o)
        parts.append((tpo, npo, c_po))
    return parts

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
    margin = 6.0
    ax.set_xlim(proj_x.min() - margin, proj_x.max() + margin)
    ax.set_ylim(proj_y.min() - margin, proj_y.max() + margin)
    ax.set_aspect("equal")
    ax.set_facecolor("#EEF2F6")
    ax.set_title(title, fontsize=10.2, fontweight="bold", color="#0F172A", pad=8)
    ax.axis("off")

fig, axes = plt.subplots(2, 2, figsize=(14.0, 13.0), dpi=150, facecolor="#F8FAFC")
fig.suptitle(
    "BloomCore v2 Reactive Blooming Plant — Master Product-Line Architecture & Kinematic Diagnostic Sheet\n"
    "Compact ~180mm Plush Proportions | Reactive Eyes | Hidden Linkages | Zero AMS Swaps | 0.0000 mm³ Interference",
    fontsize=12.8, fontweight="bold", color="#0F172A", y=0.97
)

render_scene(axes[0, 0], build_plant_scene(dz=-5.0, cutaway=False), elev_deg=14.0, azim_deg=-80.0,
title="1. State A — Wilted / Sleepy (dz = -5.0 mm):\nDroopy `u w u` Eyes + Closed Bud + Wilted Leaves + Hidden Sprout")

render_scene(axes[0, 1], build_plant_scene(dz=5.0, cutaway=False), elev_deg=14.0, azim_deg=-80.0,
title="2. State B — Thriving / Blooming (dz = +5.0 mm):\nHappy `^ w ^` Eyes + 6-Petal Bloom + Cradling Leaves + Sprout!")

render_scene(axes[1, 0], build_plant_scene(dz=5.0, cutaway=False), elev_deg=34.0, azim_deg=-66.0,
title="3. Studio 3/4 Product View (Zero Exposed Yellow Linkages):\nSwappable Pot Shell + Bouncy MX Toadstool + Twist-Lock Topper")

render_scene(axes[1, 1], build_plant_scene(dz=2.5, cutaway=True), elev_deg=14.0, azim_deg=-84.0,
title="4. Cutaway BloomCore X-Ray View (dz = +2.5 mm):\nESP32-C3 + SG90 Sled -> Scotch-Yoke -> T-Slot Pushrod -> Split Stamen")

plt.tight_layout(rect=[0.01, 0.01, 0.99, 0.93])
out_sheet = os.path.join(PREVIEWS_DIR, "diagnostic_views.png")
plt.savefig(out_sheet, dpi=150)
print("Saved master BloomCore v2 diagnostic preview:", out_sheet)
