#!/usr/bin/env python3
"""Render OPC `.3mf` plate showcase (`previews/baya_3mf_plates_sheet.png`) directly from unpacked 3MF XML/transforms."""

import json
import math
import os
import sys
import xml.etree.ElementTree as ET
import zipfile

import bpy
import bmesh
from mathutils import Matrix, Vector

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
NS_3MF = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
NS_PROD = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}UUID"


def _make_mat(name, base_rgba, roughness=0.45, metallic=0.0, emission=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
        bsdf.inputs["Emission Strength"].default_value = 0.70
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def _parse_3mf_into_meshes(three_mf_path):
    """Unpack 3D/3dmodel.model, model_settings.config, and project_settings.json directly from `.3mf`."""
    with zipfile.ZipFile(three_mf_path, "r") as zf:
        model_root = ET.fromstring(zf.read("3D/3dmodel.model"))
        cfg_root = ET.fromstring(zf.read("Metadata/model_settings.config"))
        proj_cfg = json.loads(zf.read("Metadata/project_settings.json"))

    obj_data = {}
    for obj_el in model_root.findall("./m:resources/m:object", NS_3MF):
        oid = obj_el.attrib["id"]
        name = obj_el.attrib["name"]
        mesh_el = obj_el.find("./m:mesh", NS_3MF)
        verts = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in mesh_el.findall("./m:vertices/m:vertex", NS_3MF)]
        tris = [(int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"])) for t in mesh_el.findall("./m:triangles/m:triangle", NS_3MF)]
        mdata = bpy.data.meshes.new(f"Mesh_{os.path.basename(three_mf_path)}_{oid}")
        mdata.from_pydata(verts, [], tris)
        mdata.update()
        obj_data[oid] = {"name": name, "mesh": mdata}

    build_by_ident = {}
    for item_el in model_root.findall("./m:build/m:item", NS_3MF):
        oid = item_el.attrib["objectid"]
        vals = [float(x) for x in item_el.attrib["transform"].split()]
        ident = int(item_el.attrib.get(NS_PROD, "").split("-")[-1])
        m0, m1, m2, m3, m4, m5, m6, m7, m8, tx, ty, tz = vals
        mat = Matrix(((m0, m3, m6, tx), (m1, m4, m7, ty), (m2, m5, m8, tz), (0.0, 0.0, 0.0, 1.0)))
        build_by_ident[ident] = {"object_id": oid, "matrix": mat}

    plates = {}
    for plate_el in cfg_root.findall("./plate"):
        meta = {m.attrib["key"]: m.attrib["value"] for m in plate_el.findall("./metadata")}
        pid = int(meta["plater_id"])
        insts = []
        for mi in plate_el.findall("./model_instance"):
            mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
            bit = build_by_ident[int(mm["identify_id"])]
            insts.append((bit["object_id"], bit["matrix"]))
        plates[pid] = {"meta": meta, "instances": insts}
    return obj_data, plates, proj_cfg


def _add_pei_plate_base(name, ox, oy, mat_plate, mat_rim):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ox + 128.0, oy + 128.0, -1.0))
    plate = bpy.context.active_object
    plate.name = name
    plate.scale = (256.0, 256.0, 2.0)
    bpy.ops.object.transform_apply(scale=True)
    plate.data.materials.append(mat_plate)

    bm = bmesh.new()
    # Exact 6.0 mm Bambu A1 keepout frame ([6.0, 250.0] mm -> 244.0 mm interior square)
    outer = 122.0
    for sx, sy, w, h in ((0.0, outer - 0.45, 244.0, 0.9), (0.0, -outer + 0.45, 244.0, 0.9), (outer - 0.45, 0.0, 0.9, 244.0), (-outer + 0.45, 0.0, 0.9, 244.0)):
        bmesh.ops.create_cube(bm, size=1.0, matrix=Matrix.Translation((ox + 128.0 + sx, oy + 128.0 + sy, 0.12)) @ Matrix.Diagonal((w, h, 0.24, 1.0)))
    fm = bpy.data.meshes.new(name + "_SafeFrameMesh")
    bm.to_mesh(fm)
    bm.free()
    frame = bpy.data.objects.new(name + "_SafeFrame", fm)
    bpy.context.collection.objects.link(frame)
    frame.data.materials.append(mat_rim)


def _add_clearance_ring(name, cx, cy, radius_mm, ox, oy, mat_ring):
    segs = 96
    z1 = 0.45
    r_in, r_out = radius_mm - 0.85, radius_mm + 0.85
    bm2 = bmesh.new()
    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * (k + 1) / segs
        am = 0.5 * (a0 + a1)
        xm, ym = cx + radius_mm * math.cos(am), cy + radius_mm * math.sin(am)
        if not (ox + 6.0 <= xm <= ox + 250.0 and oy + 6.0 <= ym <= oy + 250.0):
            continue
        p0 = bm2.verts.new((cx + r_in * math.cos(a0), cy + r_in * math.sin(a0), z1))
        p1 = bm2.verts.new((cx + r_out * math.cos(a0), cy + r_out * math.sin(a0), z1))
        p2 = bm2.verts.new((cx + r_out * math.cos(a1), cy + r_out * math.sin(a1), z1))
        p3 = bm2.verts.new((cx + r_in * math.cos(a1), cy + r_in * math.sin(a1), z1))
        bm2.faces.new((p0, p1, p2, p3))
    rmesh = bpy.data.meshes.new(name + "_Mesh")
    bm2.to_mesh(rmesh)
    bm2.free()
    robj = bpy.data.objects.new(name, rmesh)
    bpy.context.collection.objects.link(robj)
    robj.data.materials.append(mat_ring)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.render.resolution_x = 1750
    scene.render.resolution_y = 1050
    scene.render.image_settings.file_format = "PNG"

    world = bpy.data.worlds.new("PlateWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    bg.inputs["Color"].default_value = (0.075, 0.082, 0.095, 1.0)
    bg.inputs["Strength"].default_value = 0.85

    mat_pei = _make_mat("TexturedPEI", (0.13, 0.135, 0.145, 1.0), roughness=0.40, metallic=0.35)
    mat_rim = _make_mat("GoldMargin", (0.85, 0.65, 0.22, 1.0), roughness=0.35, metallic=0.75)
    mat_ring = _make_mat("ShroudCyan", (0.10, 0.72, 0.88, 1.0), roughness=0.35, emission=(0.10, 0.75, 0.92, 1.0))

    mat_by_object = {
        "acacia_pebble_plinth": _make_mat("EarthBrown", (0.28, 0.20, 0.13, 1.0), roughness=0.58),
        "baya_arch_bough": _make_mat("EarthBrownBough", (0.31, 0.22, 0.14, 1.0), roughness=0.58),
        "baya_woven_nest": _make_mat("HempRope", (0.56, 0.42, 0.24, 1.0), roughness=0.62),
        "baya_nest_cap": _make_mat("HempCap", (0.60, 0.46, 0.27, 1.0), roughness=0.58),
        "baya_bird_body": _make_mat("PastelMint", (0.44, 0.74, 0.58, 1.0), roughness=0.45),
        "baya_bird_belly": _make_mat("MatteCream", (0.90, 0.85, 0.72, 1.0), roughness=0.48),
        "baya_beak_cassette": _make_mat("CoralRed", (0.761, 0.153, 0.102, 1.0), roughness=0.40),
        "baya_eye_cassette": _make_mat("SlateEye", (0.20, 0.22, 0.26, 1.0), roughness=0.32),
        "baya_custom_plaque": _make_mat("CreamPlaque", (0.88, 0.83, 0.70, 1.0), roughness=0.46),
        "baya_custom_order": _make_mat("CreamOrder", (0.94, 0.88, 0.76, 1.0), roughness=0.44),
        "baya_order_home": _make_mat("CreamHome", (0.94, 0.88, 0.76, 1.0), roughness=0.44),
        "baya_order_shanti": _make_mat("CreamShanti", (0.94, 0.88, 0.76, 1.0), roughness=0.44),
        "a1_r250_pei_lifter_v2": _make_mat("SlateTool", (0.20, 0.22, 0.26, 1.0), roughness=0.42, metallic=0.15),
        "a1_grazing_cam_mount": _make_mat("SlateCam", (0.18, 0.20, 0.24, 1.0), roughness=0.44, metallic=0.10),
    }

    factory_3mf = os.path.join(PROJ_DIR, "baya_a1_production_plates.3mf")
    by_3mf = os.path.join(PROJ_DIR, "baya_a1_express_byobject.3mf")
    custom_3mf = os.path.join(PROJ_DIR, "orders", "baya_custom_orders.3mf")
    f_objs, f_plates, _ = _parse_3mf_into_meshes(factory_3mf)
    b_objs, b_plates, _ = _parse_3mf_into_meshes(by_3mf)
    c_objs, c_plates, _ = _parse_3mf_into_meshes(custom_3mf)

    # 5 cols x 3 rows grid (Plates 1-11 Factory + Express By-Object + Custom Orders 36-Up) -> ALL 13/13 plates
    pitch = 300.0
    slots = [(c * pitch, (2 - r) * pitch) for r in range(3) for c in range(5)]

    for pid in range(1, 12):
        ox, oy = slots[pid - 1]
        _add_pei_plate_base(f"PEI_Plate_{pid}", ox, oy, mat_pei, mat_rim)
        for idx, (oid, mat_local) in enumerate(f_plates[pid]["instances"]):
            info = f_objs[oid]
            o = bpy.data.objects.new(f"F_P{pid}_{idx}_{info['name']}", info["mesh"])
            o.matrix_world = Matrix.Translation((ox, oy, 0.0)) @ mat_local
            o.data.materials.append(mat_by_object.get(info["name"].removesuffix(".stl"), mat_by_object["baya_woven_nest"]))
            bpy.context.collection.objects.link(o)

    # Slot 12 (row 2 col 1): Express By-Object Hemp-Rope Pilot with R=73mm clearance rings
    bx, by = slots[11]
    _add_pei_plate_base("PEI_Express_ByObject", bx, by, mat_pei, mat_rim)
    for idx, (oid, mat_local) in enumerate(b_plates[1]["instances"]):
        info = b_objs[oid]
        o = bpy.data.objects.new(f"B_P1_{idx}_{info['name']}", info["mesh"])
        o.matrix_world = Matrix.Translation((bx, by, 0.0)) @ mat_local
        o.data.materials.append(mat_by_object.get(info["name"].removesuffix(".stl"), mat_by_object["baya_woven_nest"]))
        bpy.context.collection.objects.link(o)
        bb = [o.matrix_world @ v.co for v in o.data.vertices]
        cx = 0.5 * (min(p.x for p in bb) + max(p.x for p in bb))
        cy = 0.5 * (min(p.y for p in bb) + max(p.y for p in bb))
        _add_clearance_ring(f"ClearRing_{idx}", cx, cy, 73.0, bx, by, mat_ring)

    # Slot 13 (row 2 col 2): Standalone Custom Orders 36-Up (12x BLR-26 / 12x HOME / 12x SHANTI)
    cx_p, cy_p = slots[12]
    _add_pei_plate_base("PEI_Custom_Orders_36Up", cx_p, cy_p, mat_pei, mat_rim)
    for idx, (oid, mat_local) in enumerate(c_plates[1]["instances"]):
        info = c_objs[oid]
        o = bpy.data.objects.new(f"C_P1_{idx}_{info['name']}", info["mesh"])
        o.matrix_world = Matrix.Translation((cx_p, cy_p, 0.0)) @ mat_local
        o.data.materials.append(mat_by_object.get(info["name"].removesuffix(".stl"), mat_by_object["baya_custom_order"]))
        bpy.context.collection.objects.link(o)

    bpy.ops.object.light_add(type="SUN", location=(728.0, 428.0, 1200.0))
    sun_k = bpy.context.active_object
    sun_k.data.energy = 4.2
    sun_k.data.angle = math.radians(18.0)
    sun_k.data.color = (1.0, 0.97, 0.92)
    sun_k.rotation_euler = (math.radians(32.0), math.radians(-18.0), math.radians(-22.0))

    bpy.ops.object.light_add(type="SUN", location=(728.0, 428.0, 1200.0))
    sun_f = bpy.context.active_object
    sun_f.data.energy = 1.6
    sun_f.data.angle = math.radians(35.0)
    sun_f.data.color = (0.85, 0.92, 1.0)
    sun_f.rotation_euler = (math.radians(-28.0), math.radians(22.0), math.radians(150.0))

    bpy.ops.object.camera_add(location=(728.0, -560.0, 1480.0))
    cam = bpy.context.active_object
    cam.data.lens = 36.0
    cam.data.clip_start = 1.0
    cam.data.clip_end = 10000.0
    direction = (Vector((728.0, 415.0, 0.0)) - cam.location).normalized()
    cam.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    out_png = os.path.join(PROJ_DIR, "previews", "baya_3mf_plates_sheet.png")
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED_BAYA_3MF_SHEET:{out_png}")


if __name__ == "__main__":
    main()
