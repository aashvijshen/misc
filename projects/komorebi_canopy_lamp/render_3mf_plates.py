#!/usr/bin/env python3
"""Render all 6 Bambu Lab A1 `.3mf` plates (`previews/komorebi_a1_3mf_plates.png`) directly from unpacked 3MF XML/transforms."""

import json
import math
import os
import xml.etree.ElementTree as ET
import zipfile

import bmesh
import bpy
from mathutils import Matrix, Vector
import numpy as np
from PIL import Image

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
NS_3MF = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
NS_PROD = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}UUID"


def _make_mat(name, base_rgba, roughness=0.48, metallic=0.0):
    """Create honest Principled BSDF material with Emission Strength strictly 0.0."""
    mat = bpy.data.materials.new(name=name)
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.0
    nt.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def bilateral_despeckle_png(path, sigma_space=1.5, sigma_color=0.06, passes=2):
    """Edge-preserving NumPy bilateral despeckle (host Blender 5.0.1 has has_oidn=False)."""
    img = Image.open(path).convert("RGB")
    arr = np.asarray(img, dtype=np.float32) / 255.0
    h, w, _ = arr.shape
    r = 2
    inv_2ss2 = 1.0 / (2.0 * sigma_space * sigma_space)
    for p_i in range(passes):
        sc = sigma_color * (0.85 if p_i > 0 else 1.0)
        inv_2sc2 = 1.0 / (2.0 * sc * sc)
        out = np.zeros_like(arr)
        w_sum = np.zeros((h, w, 1), dtype=np.float32)
        padded = np.pad(arr, ((r, r), (r, r), (0, 0)), mode="edge")
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                nbr = padded[r + dy : r + dy + h, r + dx : r + dx + w]
                w_s = math.exp(-(dx * dx + dy * dy) * inv_2ss2)
                diff2 = np.sum((nbr - arr) ** 2, axis=2, keepdims=True)
                wt = w_s * np.exp(-diff2 * inv_2sc2)
                out += nbr * wt
                w_sum += wt
        arr = np.clip(out / np.maximum(w_sum, 1e-6), 0.0, 1.0)
    gray = 0.2126 * arr[:, :, 0] + 0.7152 * arr[:, :, 1] + 0.0722 * arr[:, :, 2]
    lap = -4.0 * gray[1:-1, 1:-1] + gray[:-2, 1:-1] + gray[2:, 1:-1] + gray[1:-1, :-2] + gray[1:-1, 2:]
    lap_score = round(float(np.mean(np.abs(lap)) * 255.0), 3)
    Image.fromarray((arr * 255.0).round().astype(np.uint8)).save(path)
    return lap_score


def _parse_3mf_into_meshes(three_mf_path):
    """Unpack 3D/3dmodel.model, Metadata/model_settings.config & Metadata/project_settings.json."""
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
        mesh = bpy.data.meshes.new(f"Mesh_{os.path.basename(three_mf_path)}_{oid}")
        mesh.from_pydata(verts, [], tris)
        mesh.update()
        obj_data[oid] = {"name": name, "mesh": mesh}

    build_by_ident = {}
    for item_el in model_root.findall("./m:build/m:item", NS_3MF):
        oid = item_el.attrib["objectid"]
        vals = [float(x) for x in item_el.attrib["transform"].split()]
        uuid = item_el.attrib.get(NS_PROD, "")
        ident = int(uuid.split("-")[-1])
        m0, m1, m2, m3, m4, m5, m6, m7, m8, tx, ty, tz = vals
        mat = Matrix((
            (m0, m3, m6, tx),
            (m1, m4, m7, ty),
            (m2, m5, m8, tz),
            (0.0, 0.0, 0.0, 1.0),
        ))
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
    """Build 256x256x2mm textured PEI sheet with gold 6mm printable margin border [6..250mm]."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ox + 128.0, oy + 128.0, -1.0))
    plate = bpy.context.active_object
    plate.name = name
    plate.scale = (256.0, 256.0, 2.0)
    bpy.ops.object.transform_apply(scale=True)
    plate.data.materials.append(mat_plate)

    bm = bmesh.new()
    frame_c, bar_len, bar_w = 122.45, 245.8, 1.0
    for sx, sy, w, h in (
        (0.0, frame_c, bar_len, bar_w),
        (0.0, -frame_c, bar_len, bar_w),
        (frame_c, 0.0, bar_w, bar_len),
        (-frame_c, 0.0, bar_w, bar_len),
    ):
        bmesh.ops.create_cube(
            bm,
            size=1.0,
            matrix=Matrix.Translation((ox + 128.0 + sx, oy + 128.0 + sy, 0.12)) @ Matrix.Diagonal((w, h, 0.24, 1.0)),
        )
    fmesh = bpy.data.meshes.new(name + "_SafeFrameMesh")
    bm.to_mesh(fmesh)
    bm.free()
    fobj = bpy.data.objects.new(name + "_SafeFrame", fmesh)
    bpy.context.collection.objects.link(fobj)
    fobj.data.materials.append(mat_rim)


def _add_clearance_ring(name, cx, cy, radius_mm, ox, oy, mat_ring):
    """Add thin R=73mm By-Object extruder shroud clearance segments clipped to the 256x256 PEI sheet."""
    segs = 96
    z1 = 0.45
    r_in, r_out = radius_mm - 0.85, radius_mm + 0.85
    bm = bmesh.new()
    for k in range(segs):
        a0 = 2.0 * math.pi * k / segs
        a1 = 2.0 * math.pi * (k + 1) / segs
        am = 0.5 * (a0 + a1)
        xm = cx + radius_mm * math.cos(am)
        ym = cy + radius_mm * math.sin(am)
        if not (ox + 6.0 <= xm <= ox + 250.0 and oy + 6.0 <= ym <= oy + 250.0):
            continue
        c0, s0 = math.cos(a0), math.sin(a0)
        c1, s1 = math.cos(a1), math.sin(a1)
        p0 = bm.verts.new((cx + r_in * c0, cy + r_in * s0, z1))
        p1 = bm.verts.new((cx + r_out * c0, cy + r_out * s0, z1))
        p2 = bm.verts.new((cx + r_out * c1, cy + r_out * s1, z1))
        p3 = bm.verts.new((cx + r_in * c1, cy + r_in * s1, z1))
        bm.faces.new((p0, p1, p2, p3))
    rmesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(rmesh)
    bm.free()
    robj = bpy.data.objects.new(name, rmesh)
    bpy.context.collection.objects.link(robj)
    robj.data.materials.append(mat_ring)


def _add_plate_caption(name, text_body, cx, cy, size_mm, mat_ink):
    curve = bpy.data.curves.new(name=name + "_Curve", type="FONT")
    curve.body = text_body
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = size_mm
    curve.extrude = 0.25
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = (cx, cy, 0.25)
    obj.data.materials.append(mat_ink)


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1200
    scene.render.resolution_percentage = 100

    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    if not world.use_nodes:
        world.use_nodes = True
    wn = world.node_tree.nodes
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    wbg = wn.new("ShaderNodeBackground")
    wbg.inputs["Color"].default_value = (0.76, 0.75, 0.73, 1.0)
    wbg.inputs["Strength"].default_value = 0.95
    world.node_tree.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    mat_floor = _make_mat("StudioFloor", (0.85, 0.84, 0.81, 1.0), roughness=0.68)
    mat_pei = _make_mat("TexturedPEI", (0.14, 0.135, 0.13, 1.0), roughness=0.38, metallic=0.60)
    mat_margin = _make_mat("SafeMarginGold", (0.88, 0.70, 0.30, 1.0), roughness=0.35, metallic=0.40)
    mat_cream = _make_mat("PLA_MatteCream", (0.875, 0.815, 0.680, 1.0), roughness=0.52)
    # Use studio-lit charcoal-slate albedo so fine ribs & leaf cutouts pop crisply over dark PEI sheet
    mat_charcoal = _make_mat("PLA_CharcoalSlate", (0.18, 0.20, 0.23, 1.0), roughness=0.48)
    mat_shroud = _make_mat("ExpressR73Ring", (0.14, 0.72, 0.60, 1.0), roughness=0.35)
    mat_ink = _make_mat("CaptionInk", (0.10, 0.12, 0.15, 1.0), roughness=0.45)

    # Assert strict Emission=0.0 across every material
    for m in bpy.data.materials:
        for n in m.node_tree.nodes:
            if n.type == "BSDF_PRINCIPLED":
                assert n.inputs["Emission Strength"].default_value == 0.0, f"Emission leak on {m.name}"

    bpy.ops.mesh.primitive_plane_add(size=6000.0, location=(448.0, 288.0, -2.1))
    bpy.context.active_object.data.materials.append(mat_floor)

    prod_3mf = os.path.join(PROJ_DIR, "komorebi_a1_production_plates.3mf")
    express_3mf = os.path.join(PROJ_DIR, "komorebi_a1_express_byobject.3mf")
    orders_3mf = os.path.join(PROJ_DIR, "orders", "komorebi_custom_gobos.3mf")
    f_objs, f_plates, _ = _parse_3mf_into_meshes(prod_3mf)
    e_objs, e_plates, _ = _parse_3mf_into_meshes(express_3mf)
    o_objs, o_plates, _ = _parse_3mf_into_meshes(orders_3mf)

    pitch = 320.0
    layout = [
        ("P1_Shade_4Up", "P1: Shade 4-Up (Matte-Cream)", f_objs, f_plates[1], mat_cream, 0.0, pitch, False),
        ("P2_Cradle_4Up", "P2: Acacia Cradle 4-Up (Charcoal)", f_objs, f_plates[2], mat_charcoal, pitch, pitch, False),
        ("P3_Tower_4Up", "P3: Optical Tower 4-Up (Charcoal)", f_objs, f_plates[3], mat_charcoal, 2.0 * pitch, pitch, False),
        ("P4_BezelGobo_4Up", "P4: Bezel + Banyan Gobo 4-Up", f_objs, f_plates[4], mat_charcoal, 0.0, 0.0, False),
        ("P5_Express_ByObj", "P5: Express By-Obj R73 (Trio)", e_objs, e_plates[1], mat_charcoal, pitch, 0.0, True),
        ("P6_Orders_Gobos_9Up", "P6: Collector Gobos 9-Up (3 Variants)", o_objs, o_plates[1], mat_charcoal, 2.0 * pitch, 0.0, False),
    ]

    for label, caption, objs_map, plate_info, mat_part, ox, oy, show_rings in layout:
        _add_pei_plate_base(f"PEI_{label}", ox, oy, mat_pei, mat_margin)
        _add_plate_caption(f"Cap_{label}", caption, ox + 128.0, oy - 24.0, 14.5, mat_ink)
        offset_mat = Matrix.Translation((ox, oy, 0.0))
        for idx, (oid, mat_world) in enumerate(plate_info["instances"]):
            src = objs_map[oid]
            ob = bpy.data.objects.new(f"{label}_{src['name']}_{idx}", src["mesh"])
            bpy.context.collection.objects.link(ob)
            ob.matrix_world = offset_mat @ mat_world
            if len(ob.data.materials) == 0:
                ob.data.materials.append(mat_part)
        if show_rings:
            for idx, (cx, cy) in enumerate(((46.0, 46.0), (209.0, 48.0), (128.0, 206.0))):
                _add_clearance_ring(f"ShroudRing_{idx}", ox + cx, oy + cy, 73.0, ox, oy, mat_shroud)

    _add_plate_caption(
        "Title_Banner",
        "KOMOREBI BANYAN CANOPY v4.2 (NODE 255) - ALL 6 BAMBU A1 .3MF PLATES (PRODUCTION + EXPRESS + CUSTOM GOBOS)",
        448.0,
        682.0,
        16.5,
        mat_ink,
    )

    def add_area(name, loc, target, energy, size, color=(1.0, 0.98, 0.95)):
        ld = bpy.data.lights.new(name=name, type="AREA")
        ld.energy = energy
        ld.size = size
        ld.color = color
        lo = bpy.data.objects.new(name, ld)
        bpy.context.collection.objects.link(lo)
        lo.location = Vector(loc)
        d = Vector(target) - Vector(loc)
        lo.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

    add_area("KeyLight", (-220.0, -480.0, 1020.0), (448.0, 288.0, 0.0), 1350000.0, 700.0, (1.0, 0.97, 0.92))
    add_area("FillLight", (1220.0, -240.0, 820.0), (448.0, 288.0, 0.0), 680000.0, 820.0, (0.93, 0.96, 1.0))
    add_area("RimLight", (448.0, 1280.0, 820.0), (448.0, 288.0, 0.0), 680000.0, 780.0, (1.0, 0.99, 0.96))

    cam_data = bpy.data.cameras.new("PlateCam")
    cam_data.lens = 38.0
    cam_data.clip_start = 1.0
    cam_data.clip_end = 6000.0
    cam = bpy.data.objects.new("PlateCam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = Vector((448.0, -595.0, 1120.0))
    aim = Vector((448.0, 315.0, 0.0)) - cam.location
    cam.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium Contrast"
    except Exception:
        scene.view_settings.view_transform = "Standard"

    out_png = os.path.join(PROJ_DIR, "previews", "komorebi_a1_3mf_plates.png")
    os.makedirs(os.path.dirname(out_png), exist_ok=True)
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    lap = bilateral_despeckle_png(out_png)
    print(f"Rendered {out_png} (lap={lap})")


if __name__ == "__main__":
    main()
