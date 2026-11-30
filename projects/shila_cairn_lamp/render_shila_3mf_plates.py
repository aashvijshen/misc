#!/usr/bin/env python3
"""Render Bambu Lab A1 `.3mf` plate showcase (`previews/shila_a1_3mf_plates.png`) from unpacked `.3mf` XML."""

import json
import math
import os
import sys
import xml.etree.ElementTree as ET
import zipfile

import bpy
import numpy as np
from mathutils import Matrix, Vector
from PIL import Image

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
NS_3MF = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
NS_PROD = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}UUID"


def _make_mat(name, rgba, rough=0.50, metallic=0.0, emit=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nt = mat.node_tree
    bsdf = nt.nodes.get("Principled BSDF")
    if bsdf:
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Roughness"].default_value = rough
        bsdf.inputs["Metallic"].default_value = metallic
        if emit is not None and "Emission Color" in bsdf.inputs:
            bsdf.inputs["Emission Color"].default_value = emit
            bsdf.inputs["Emission Strength"].default_value = 0.55
    return mat


def _parse_3mf(path):
    with zipfile.ZipFile(path, "r") as zf:
        model_root = ET.fromstring(zf.read("3D/3dmodel.model"))
        cfg_root = ET.fromstring(zf.read("Metadata/model_settings.config"))
    obj_data = {}
    for obj_el in model_root.findall("./m:resources/m:object", NS_3MF):
        oid = obj_el.attrib["id"]
        mesh_el = obj_el.find("./m:mesh", NS_3MF)
        verts = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in mesh_el.findall("./m:vertices/m:vertex", NS_3MF)]
        tris = [(int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"])) for t in mesh_el.findall("./m:triangles/m:triangle", NS_3MF)]
        m = bpy.data.meshes.new(f"M3_{os.path.basename(path)}_{oid}")
        m.from_pydata(verts, [], tris)
        m.update()
        obj_data[oid] = {"name": obj_el.attrib["name"], "mesh": m}

    by_ident = {}
    for item_el in model_root.findall("./m:build/m:item", NS_3MF):
        vals = [float(x) for x in item_el.attrib["transform"].split()]
        m0, m1, m2, m3, m4, m5, m6, m7, m8, tx, ty, tz = vals
        mat = Matrix(((m0, m3, m6, tx), (m1, m4, m7, ty), (m2, m5, m8, tz), (0.0, 0.0, 0.0, 1.0)))
        ident = int(item_el.attrib[NS_PROD].split("-")[-1])
        by_ident[ident] = {"object_id": item_el.attrib["objectid"], "matrix": mat}

    plates = {}
    for p_el in cfg_root.findall("./plate"):
        meta = {m.attrib["key"]: m.attrib["value"] for m in p_el.findall("./metadata")}
        pid = int(meta["plater_id"])
        insts = []
        for mi in p_el.findall("./model_instance"):
            mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
            b = by_ident[int(mm["identify_id"])]
            insts.append((b["object_id"], b["matrix"]))
        plates[pid] = {"meta": meta, "instances": insts}
    return obj_data, plates


def _bilateral_denoise_png(path: str, sigma_spatial: float = 1.4, sigma_color: float = 0.08) -> None:
    img = Image.open(path).convert("RGB")
    arr = np.asarray(img, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    pad = 2
    padded = np.pad(arr, ((pad, pad), (pad, pad), (0, 0)), mode="edge")
    acc = np.zeros_like(arr)
    w_sum = np.zeros((h, w, 1), dtype=np.float32)
    inv_sp2 = -0.5 / (sigma_spatial * sigma_spatial)
    inv_col2 = -0.5 / (sigma_color * sigma_color)
    for dy in range(-pad, pad + 1):
        for dx in range(-pad, pad + 1):
            sp_w = math.exp((dx * dx + dy * dy) * inv_sp2)
            nbr = padded[pad + dy : pad + dy + h, pad + dx : pad + dx + w, :]
            wt = sp_w * np.exp(np.sum((nbr - arr) ** 2, axis=2, keepdims=True) * inv_col2)
            acc += nbr * wt
            w_sum += wt
    Image.fromarray(np.clip((acc / np.maximum(w_sum, 1e-6)) * 255.0, 0, 255).astype(np.uint8)).save(path)


def main():
    proj_dir = PROJ_DIR
    out_override = None
    for i, a in enumerate(sys.argv):
        if a == "--proj-dir" and i + 1 < len(sys.argv):
            proj_dir = os.path.abspath(sys.argv[i + 1])
        elif a == "--out" and i + 1 < len(sys.argv):
            out_override = os.path.abspath(sys.argv[i + 1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_pei = _make_mat("PEI_Plate", (0.14, 0.16, 0.19, 1.0), 0.72)
    m_rim = _make_mat("PEI_Rim", (0.72, 0.62, 0.36, 1.0), 0.35, 0.55)
    m_charcoal = _make_mat("CharcoalSlatePLA", (0.14, 0.16, 0.19, 1.0), 0.72)
    m_trav = _make_mat("WarmSandPLA", (0.68, 0.62, 0.54, 1.0), 0.80)
    m_bone = _make_mat("MatteCreamPLA", (0.90, 0.85, 0.74, 1.0), 0.78)
    m_express = _make_mat("ExpressGoldRim", (0.86, 0.66, 0.34, 1.0), 0.35, 0.5, emit=(0.8, 0.5, 0.2, 1.0))

    f_objs, f_plates = _parse_3mf(os.path.join(proj_dir, "shila_a1_production_plates.3mf"))
    e_objs, e_plates = _parse_3mf(os.path.join(proj_dir, "shila_a1_express_byobject.3mf"))
    o_objs, o_plates = _parse_3mf(os.path.join(proj_dir, "orders", "shila_custom_orders.3mf"))

    # 8 plates total in a 4 x 2 grid (6 factory + 1 Express By-Object + 1 Bespoke Orders 72-Up)
    layout = [
        (0, 1, "factory", 1, m_charcoal, False),
        (1, 1, "factory", 2, m_charcoal, False),
        (2, 1, "factory", 3, m_trav, False),
        (3, 1, "factory", 4, m_bone, False),
        (0, 0, "factory", 5, m_trav, False),
        (1, 0, "factory", 6, m_trav, False),
        (2, 0, "express", 1, m_trav, True),
        (3, 0, "orders", 1, m_trav, False),
    ]
    pitch = 290.0
    for col, row, kind, pid, mat_part, is_exp in layout:
        ox, oy = col * pitch, row * pitch
        bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ox + 128.0, oy + 128.0, -1.2))
        bed = bpy.context.active_object
        bed.scale = (256.0, 256.0, 2.4)
        bpy.ops.object.transform_apply(scale=True)
        bed.data.materials.append(m_pei)
        for rx, ry, sx, sy in ((ox + 128.0, oy + 2.0, 256.0, 2.0), (ox + 128.0, oy + 254.0, 256.0, 2.0), (ox + 2.0, oy + 128.0, 2.0, 252.0), (ox + 254.0, oy + 128.0, 2.0, 252.0)):
            bpy.ops.mesh.primitive_cube_add(size=1.0, location=(rx, ry, 0.2))
            b = bpy.context.active_object
            b.scale = (sx, sy, 0.5)
            bpy.ops.object.transform_apply(scale=True)
            b.data.materials.append(m_express if is_exp else m_rim)

        src_o = f_objs if kind == "factory" else (e_objs if kind == "express" else o_objs)
        src_p = f_plates if kind == "factory" else (e_plates if kind == "express" else o_plates)
        for idx, (oid, mat4) in enumerate(src_p[pid]["instances"]):
            o = bpy.data.objects.new(f"P_{kind}_{pid}_{idx}", src_o[oid]["mesh"])
            bpy.context.collection.objects.link(o)
            o.matrix_world = Matrix.Translation((ox, oy, 0.0)) @ mat4
            o.data.materials.append(mat_part)

    bpy.ops.mesh.primitive_plane_add(size=2600.0, location=(563.0, 270.0, -3.0))
    desk = bpy.context.active_object
    desk.data.materials.append(_make_mat("Desk", (0.88, 0.89, 0.91, 1.0), 0.90))

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = False
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 810
    scene.world = bpy.data.worlds.new("W")
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.85, 0.87, 0.90, 1.0)
        bg.inputs["Strength"].default_value = 0.95

    kd = bpy.data.lights.new("K", type="AREA")
    kd.energy, kd.size = 1200000.0, 1100.0
    ko = bpy.data.objects.new("K", kd)
    bpy.context.collection.objects.link(ko)
    ko.location = (563.0, -240.0, 900.0)
    ko.rotation_euler = (Vector((563.0, 270.0, 0.0)) - ko.location).to_track_quat("-Z", "Y").to_euler()

    cd = bpy.data.cameras.new("C")
    cd.type, cd.ortho_scale, cd.clip_end = "ORTHO", 1280.0, 5000.0
    co = bpy.data.objects.new("C", cd)
    bpy.context.collection.objects.link(co)
    scene.camera = co
    co.location = (563.0, -340.0, 680.0)
    co.rotation_euler = (Vector((563.0, 270.0, 0.0)) - co.location).to_track_quat("-Z", "Y").to_euler()

    out = out_override or os.path.join(proj_dir, "previews", "shila_a1_3mf_plates.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    _bilateral_denoise_png(out)
    print("RENDERED_SHILA_3MF_PLATES:", out)


if __name__ == "__main__":
    main()
