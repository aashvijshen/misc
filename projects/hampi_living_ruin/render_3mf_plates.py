#!/usr/bin/env python3
"""Render Bambu Lab A1 `.3mf` plate showcase (`previews/hampi_a1_3mf_plates.png`) directly from unpacked 3MF XML/transforms."""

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


def _make_mat(name, base_rgba, roughness=0.45, metallic=0.0, alpha=1.0, emission=None):
    mat = bpy.data.materials.new(name=name)
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    out = nt.nodes.new("ShaderNodeOutputMaterial")
    bsdf = nt.nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = base_rgba
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Alpha" in bsdf.inputs and alpha < 1.0:
        bsdf.inputs["Alpha"].default_value = alpha
    if "Emission Strength" in bsdf.inputs:
        bsdf.inputs["Emission Strength"].default_value = 0.65 if emission is not None else 0.0
    if emission is not None and "Emission Color" in bsdf.inputs:
        bsdf.inputs["Emission Color"].default_value = emission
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
        verts = [
            (float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"]))
            for v in mesh_el.findall("./m:vertices/m:vertex", NS_3MF)
        ]
        tris = [
            (int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"]))
            for t in mesh_el.findall("./m:triangles/m:triangle", NS_3MF)
        ]
        bmesh_data = bpy.data.meshes.new(f"Mesh_{os.path.basename(three_mf_path)}_{oid}")
        bmesh_data.from_pydata(verts, [], tris)
        bmesh_data.update()
        obj_data[oid] = {"name": name, "mesh": bmesh_data}

    build_by_ident = {}
    for item_el in model_root.findall("./m:build/m:item", NS_3MF):
        oid = item_el.attrib["objectid"]
        vals = [float(x) for x in item_el.attrib["transform"].split()]
        uuid = item_el.attrib.get(NS_PROD, "")
        ident = int(uuid.split("-")[-1])
        # Convert 3MF row-vector affine matrix (m0..m11) into Blender column-major 4x4 Matrix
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
    """Build 256x256x2.0mm Textured PEI plate with chamfered notch tab and crisp perimeter frame."""
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(ox + 128.0, oy + 128.0, -1.0))
    plate = bpy.context.active_object
    plate.name = name
    plate.scale = (256.0, 256.0, 2.0)
    bpy.ops.object.transform_apply(scale=True)
    plate.data.materials.append(mat_plate)

    # Outer 6mm safe margin visual guide frame (244x244mm clear printable interior [6..250mm])
    bm = bmesh.new()
    frame_c, bar_len, bar_w = 122.45, 245.8, 0.9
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
    frame_mesh = bpy.data.meshes.new(name + "_SafeFrameMesh")
    bm.to_mesh(frame_mesh)
    bm.free()
    frame = bpy.data.objects.new(name + "_SafeFrame", frame_mesh)
    bpy.context.collection.objects.link(frame)
    frame.data.materials.append(mat_rim)


def _add_clearance_ring(name, cx, cy, radius_mm, ox, oy, mat_ring):
    """Add thin R=73mm By-Object extruder shroud clearance arc segments clipped inside the 256x256 PEI sheet."""
    segs = 96
    z1 = 0.45
    r_in, r_out = radius_mm - 0.75, radius_mm + 0.75
    bm2 = bmesh.new()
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
        p0 = bm2.verts.new((cx + r_in * c0, cy + r_in * s0, z1))
        p1 = bm2.verts.new((cx + r_out * c0, cy + r_out * s0, z1))
        p2 = bm2.verts.new((cx + r_out * c1, cy + r_out * s1, z1))
        p3 = bm2.verts.new((cx + r_in * c1, cy + r_in * s1, z1))
        bm2.faces.new((p0, p1, p2, p3))
    rmesh = bpy.data.meshes.new(name + "_Mesh")
    bm2.to_mesh(rmesh)
    bm2.free()
    robj = bpy.data.objects.new(name, rmesh)
    bpy.context.collection.objects.link(robj)
    robj.data.materials.append(mat_ring)


def _add_plate_caption(name, text_body, cx, cy, size_mm, mat_ink):
    """Add crisp flat 3D studio typography label on the tabletop margin without overlapping parts."""
    curve = bpy.data.curves.new(name=name + "_Curve", type="FONT")
    curve.body = text_body
    curve.align_x = "CENTER"
    curve.align_y = "CENTER"
    curve.size = size_mm
    curve.extrude = 0.22
    obj = bpy.data.objects.new(name, curve)
    bpy.context.collection.objects.link(obj)
    obj.location = (cx, cy, 0.25)
    obj.data.materials.append(mat_ink)
    return obj


def main():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 64
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.adaptive_threshold = 0.025
    scene.render.resolution_x = 1920
    scene.render.resolution_y = 1080
    scene.render.resolution_percentage = 100

    # Clean bright tabletop studio world
    world = bpy.data.worlds.new("StudioWorld")
    scene.world = world
    world.use_nodes = True
    wn = world.node_tree.nodes
    wn.clear()
    wout = wn.new("ShaderNodeOutputWorld")
    wbg = wn.new("ShaderNodeBackground")
    wbg.inputs["Color"].default_value = (0.76, 0.75, 0.73, 1.0)
    wbg.inputs["Strength"].default_value = 0.95
    world.node_tree.links.new(wbg.outputs["Background"], wout.inputs["Surface"])

    mat_floor = _make_mat("StudioFloor", (0.84, 0.83, 0.80, 1.0), roughness=0.68)
    mat_pei = _make_mat("TexturedGoldCharcoalPEI", (0.13, 0.125, 0.12, 1.0), roughness=0.38, metallic=0.65)
    mat_margin = _make_mat("SafeMarginLine", (0.90, 0.74, 0.34, 1.0), roughness=0.35, metallic=0.4)
    mat_terracotta = _make_mat("MatteTerracotta", (0.76, 0.21, 0.145, 1.0), roughness=0.76)
    mat_sandstone = _make_mat("WarmBuffSandstone", (0.73, 0.67, 0.58, 1.0), roughness=0.62)
    mat_shroud_ring = _make_mat("ExR73Ring", (0.14, 0.72, 0.60, 1.0), roughness=0.32, emission=None)
    mat_ink = _make_mat("CaptionInk", (0.11, 0.13, 0.16, 1.0), roughness=0.45)

    # Studio floor under all 9 plates (3x3 grid in XY, 320mm pitch -> [0..896] x [0..896] mm)
    bpy.ops.mesh.primitive_plane_add(size=6000.0, location=(448.0, 448.0, -2.1))
    bpy.context.active_object.data.materials.append(mat_floor)

    factory_3mf = os.path.join(PROJ_DIR, "hampi_a1_production_plates.3mf")
    express_3mf = os.path.join(PROJ_DIR, "hampi_a1_express_byobject.3mf")
    orders_3mf = os.path.join(PROJ_DIR, "orders", "hampi_custom_orders.3mf")
    f_objs, f_plates, _ = _parse_3mf_into_meshes(factory_3mf)
    e_objs, e_plates, _ = _parse_3mf_into_meshes(express_3mf)
    o_objs, o_plates, _ = _parse_3mf_into_meshes(orders_3mf)
    import json
    import zipfile
    import xml.etree.ElementTree as ET

    for arc_path, exp_plates in ((factory_3mf, 7), (express_3mf, 1), (orders_3mf, 1)):
        with zipfile.ZipFile(arc_path, "r") as zf:
            si_root = ET.fromstring(zf.read("Metadata/slice_info.config"))
            plate_nodes = si_root.findall("plate")
            assert len(plate_nodes) == exp_plates, (arc_path, len(plate_nodes))
            for idx_p, pnode in enumerate(plate_nodes, start=1):
                p_meta = {m.attrib.get("key"): m.attrib.get("value") for m in pnode.findall("metadata")}
                assert int(float(p_meta.get("prediction", 0))) > 0 and float(p_meta.get("weight", 0)) > 0, (arc_path, idx_p, p_meta)
                pdata = json.loads(zf.read(f"Metadata/plate_{idx_p}.json"))
                assert float(pdata.get("prediction_sec", 0)) > 0 and float(pdata.get("weight_g", 0)) > 0, (arc_path, idx_p)
                assert len(pdata["instances"]) > 0 and all(len(b["bbox_xyz_mm"]) == 6 for b in pdata["instances"]), (arc_path, idx_p)

    pitch = 320.0
    # All 9 plates rendered directly from unpacked 3MF archives (3x3 grid):
    # Top Row    (oy=640): P1 Plinth 4-Up, P2 Colonnade 6-Up, P3 Shrine Hood 16-Up
    # Middle Row (oy=320): P4 Column 100-Up, P5 Moss Sprue 4-Up, P6 Plaques 48-Up
    # Front Row  (oy=0):   P7 Peel Guide 6-Up, P8 Express By-Obj (R=73mm), P9 Orders 48-Up
    layout = [
        ("Plate1_Terracotta_4Up", "P1: Plinth 4-Up", f_objs, f_plates[1], mat_terracotta, 0.0, 2.0 * pitch, False),
        ("Plate2_Colonnade_6Up", "P2: Colonnade 6-Up", f_objs, f_plates[2], mat_sandstone, pitch, 2.0 * pitch, False),
        ("Plate3_Sandstone_16Up", "P3: Shrine Hood 16-Up", f_objs, f_plates[3], mat_sandstone, 2.0 * pitch, 2.0 * pitch, False),
        ("Plate4_BrokenCol_100Up", "P4: Column 100-Up", f_objs, f_plates[4], mat_sandstone, 0.0, pitch, False),
        ("Plate5_MossSprue_4Up", "P5: Moss Sprue 4-Up", f_objs, f_plates[5], mat_sandstone, pitch, pitch, False),
        ("Plate6_Custom_48Up", "P6: Plaques 48-Up", f_objs, f_plates[6], mat_sandstone, 2.0 * pitch, pitch, False),
        ("Plate7_PeelGuide_6Up", "P7: Peel Guide 6-Up", f_objs, f_plates[7], mat_terracotta, 0.0, 0.0, False),
        ("Plate8_Express_ByObject", "P8: Express By-Obj R73", e_objs, e_plates[1], mat_sandstone, pitch, 0.0, True),
        ("Plate9_Orders_48Up", "P9: Orders 48-Up", o_objs, o_plates[1], mat_sandstone, 2.0 * pitch, 0.0, False),
    ]

    for label, caption, objs_map, plate_info, mat_part, ox, oy, show_rings in layout:
        _add_pei_plate_base(f"PEI_{label}", ox, oy, mat_pei, mat_margin)
        _add_plate_caption(f"Cap_{label}", caption, ox + 128.0, oy - 21.0, 15.0, mat_ink)
        offset_mat = Matrix.Translation((ox, oy, 0.0))
        for idx, (oid, mat_world) in enumerate(plate_info["instances"]):
            src = objs_map[oid]
            ob = bpy.data.objects.new(f"{label}_{src['name']}_{idx}", src["mesh"])
            bpy.context.collection.objects.link(ob)
            ob.matrix_world = offset_mat @ mat_world
            if len(ob.data.materials) == 0:
                ob.data.materials.append(mat_part)
        if show_rings:
            # Show R=73mm extruder shroud exclusion arcs around each By-Object piece center
            for idx, (cx, cy) in enumerate(((44.0, 32.0), (210.0, 32.0), (62.0, 184.0), (208.0, 204.0))):
                _add_clearance_ring(f"ShroudRing_{idx}", ox + cx, oy + cy, 73.0, ox, oy, mat_shroud_ring)

    _add_plate_caption(
        "Title_Banner",
        "HAMPI LIVING BAOLI v4.1 (NODE 239) - ALL 9 BAMBU A1 .3MF PLATES (FACTORY + EXPRESS + ORDERS)",
        448.0,
        940.0,
        19.0,
        mat_ink,
    )

    # Key, Fill & Rim Area Lights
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

    add_area("KeyLight", (-260.0, -420.0, 1080.0), (448.0, 448.0, 0.0), 1350000.0, 700.0, (1.0, 0.97, 0.92))
    add_area("FillLight", (1240.0, -240.0, 820.0), (448.0, 448.0, 0.0), 650000.0, 820.0, (0.93, 0.96, 1.0))
    add_area("RimLight", (448.0, 1480.0, 820.0), (448.0, 448.0, 0.0), 650000.0, 780.0, (1.0, 0.99, 0.96))

    cam_data = bpy.data.cameras.new("PlateCam")
    cam_data.lens = 35.0
    cam_data.clip_start = 1.0
    cam_data.clip_end = 6000.0
    cam = bpy.data.objects.new("PlateCam", cam_data)
    bpy.context.collection.objects.link(cam)
    cam.location = Vector((448.0, -840.0, 1420.0))
    aim = Vector((448.0, 456.0, 0.0)) - cam.location
    cam.rotation_euler = aim.to_track_quat("-Z", "Y").to_euler()
    scene.camera = cam

    try:
        scene.view_settings.view_transform = "AgX"
        scene.view_settings.look = "AgX - Medium Contrast"
    except Exception:
        scene.view_settings.view_transform = "Standard"
    scene.view_settings.exposure = 0.05

    os.makedirs(os.path.join(PROJ_DIR, "previews"), exist_ok=True)
    out_png = os.path.join(PROJ_DIR, "previews", "hampi_a1_3mf_plates.png")
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)
    print(f"RENDERED_3MF_PREVIEW: {out_png} ({os.path.getsize(out_png)} B)")


if __name__ == "__main__":
    main()
