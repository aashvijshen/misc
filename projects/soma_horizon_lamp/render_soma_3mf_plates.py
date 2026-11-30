#!/usr/bin/env python3
"""Render Soma Portfolio `.3mf` Plate Blueprint (`previews/soma_a1_3mf_plates.png`)."""

import os
import sys
import xml.etree.ElementTree as ET
import zipfile

import bpy
from mathutils import Matrix, Vector

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
NS_3MF = {"m": "http://schemas.microsoft.com/3dmanufacturing/core/2015/02"}
NS_PROD = "{http://schemas.microsoft.com/3dmanufacturing/production/2015/06}UUID"


def _make_mat(name, rgba, rough=0.55, metallic=0.0, emit=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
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
        mr = ET.fromstring(zf.read("3D/3dmodel.model"))
        cr = ET.fromstring(zf.read("Metadata/model_settings.config"))
    objs = {}
    for oel in mr.findall("./m:resources/m:object", NS_3MF):
        oid = oel.attrib["id"]
        mel = oel.find("./m:mesh", NS_3MF)
        verts = [(float(v.attrib["x"]), float(v.attrib["y"]), float(v.attrib["z"])) for v in mel.findall("./m:vertices/m:vertex", NS_3MF)]
        tris = [(int(t.attrib["v1"]), int(t.attrib["v2"]), int(t.attrib["v3"])) for t in mel.findall("./m:triangles/m:triangle", NS_3MF)]
        m = bpy.data.meshes.new(f"SM_{os.path.basename(path)}_{oid}")
        m.from_pydata(verts, [], tris)
        m.update()
        objs[oid] = m
    by_id = {}
    for iel in mr.findall("./m:build/m:item", NS_3MF):
        vals = [float(x) for x in iel.attrib["transform"].split()]
        m0, m1, m2, m3, m4, m5, m6, m7, m8, tx, ty, tz = vals
        mat = Matrix(((m0, m3, m6, tx), (m1, m4, m7, ty), (m2, m5, m8, tz), (0.0, 0.0, 0.0, 1.0)))
        ident = int(iel.attrib[NS_PROD].split("-")[-1])
        by_id[ident] = (iel.attrib["objectid"], mat)
    plates = {}
    for pel in cr.findall("./plate"):
        meta = {m.attrib["key"]: m.attrib["value"] for m in pel.findall("./metadata")}
        pid = int(meta["plater_id"])
        insts = []
        for mi in pel.findall("./model_instance"):
            mm = {m.attrib["key"]: m.attrib["value"] for m in mi.findall("./metadata")}
            oid, mat = by_id[int(mm["identify_id"])]
            insts.append((oid, mat))
        plates[pid] = insts
    return objs, plates


def main():
    proj_dir = PROJ_DIR
    out_override = None
    for i, a in enumerate(sys.argv):
        if a == "--proj-dir" and i + 1 < len(sys.argv):
            proj_dir = os.path.abspath(sys.argv[i + 1])
        elif a == "--out" and i + 1 < len(sys.argv):
            out_override = os.path.abspath(sys.argv[i + 1])
    bpy.ops.wm.read_factory_settings(use_empty=True)
    m_pei = _make_mat("PEI", (0.14, 0.16, 0.19, 1.0), 0.72)
    m_rim = _make_mat("Rim", (0.72, 0.62, 0.36, 1.0), 0.35, 0.55)
    m_exp = _make_mat("Exp", (0.86, 0.66, 0.34, 1.0), 0.35, 0.5, emit=(0.8, 0.5, 0.2, 1.0))
    m_alab = _make_mat("Alabaster", (0.93, 0.89, 0.82, 1.0), 0.78)
    m_slate = _make_mat("Charcoal", (0.19, 0.21, 0.25, 1.0), 0.72)
    m_warm_sand = _make_mat("WarmSandPLA", (0.687, 0.624, 0.539, 1.0), 0.66, 0.0)

    fo, fp = _parse_3mf(os.path.join(proj_dir, "soma_a1_production_plates.3mf"))
    eo, ep = _parse_3mf(os.path.join(proj_dir, "soma_a1_express_byobject.3mf"))
    oo, op = _parse_3mf(os.path.join(proj_dir, "orders", "soma_custom_orders.3mf"))

    # 4 cols x 2 rows (Plates 1..5 + Express By-Object + Custom Orders 16-Up Cassette)
    layout = [
        (0, 1, "f", 1, m_alab, False),
        (1, 1, "f", 2, m_slate, False),
        (2, 1, "f", 3, m_warm_sand, False),
        (3, 1, "f", 4, m_slate, False),
        (0, 0, "f", 5, m_alab, False),
        (1, 0, "e", 1, m_alab, True),
        (2, 0, "o", 1, m_warm_sand, False),
    ]
    pitch = 290.0
    for col, row, kind, pid, mat_p, is_exp in layout:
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
            b.data.materials.append(m_exp if is_exp else m_rim)
        so = fo if kind == "f" else (eo if kind == "e" else oo)
        sp = fp if kind == "f" else (ep if kind == "e" else op)
        for idx, (oid, mat4) in enumerate(sp[pid]):
            o = bpy.data.objects.new(f"S_{kind}_{pid}_{idx}", so[oid])
            bpy.context.collection.objects.link(o)
            o.matrix_world = Matrix.Translation((ox, oy, 0.0)) @ mat4
            o.data.materials.append(mat_p)

    bpy.ops.mesh.primitive_plane_add(size=2800.0, location=(563.0, 270.0, -3.0))
    bpy.context.active_object.data.materials.append(_make_mat("Desk", (0.94, 0.94, 0.93, 1.0), 0.88))

    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 48
    scene.cycles.use_adaptive_sampling = True
    scene.cycles.use_denoising = True
    try:
        scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.render.resolution_x = 1440
    scene.render.resolution_y = 810
    scene.view_settings.exposure = 0.25
    scene.world = bpy.data.worlds.new("W")
    bg = scene.world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (0.93, 0.94, 0.96, 1.0)
        bg.inputs["Strength"].default_value = 1.15

    kd = bpy.data.lights.new("K", type="AREA")
    kd.energy, kd.color, kd.size = 2400000.0, (1.0, 0.99, 0.96), 1300.0
    ko = bpy.data.objects.new("K", kd)
    bpy.context.collection.objects.link(ko)
    ko.location = (380.0, -260.0, 920.0)
    ko.rotation_euler = (Vector((563.0, 270.0, 0.0)) - ko.location).to_track_quat("-Z", "Y").to_euler()

    fd = bpy.data.lights.new("Fill", type="AREA")
    fd.energy, fd.color, fd.size = 950000.0, (0.92, 0.95, 1.0), 1100.0
    fo_lt = bpy.data.objects.new("Fill", fd)
    bpy.context.collection.objects.link(fo_lt)
    fo_lt.location = (880.0, 620.0, 760.0)
    fo_lt.rotation_euler = (Vector((563.0, 270.0, 0.0)) - fo_lt.location).to_track_quat("-Z", "Y").to_euler()

    cd = bpy.data.cameras.new("C")
    cd.type, cd.ortho_scale, cd.clip_end = "ORTHO", 1280.0, 5000.0
    co = bpy.data.objects.new("C", cd)
    bpy.context.collection.objects.link(co)
    scene.camera = co
    co.location = (563.0, -340.0, 680.0)
    co.rotation_euler = (Vector((563.0, 270.0, 0.0)) - co.location).to_track_quat("-Z", "Y").to_euler()

    out = out_override or os.path.join(proj_dir, "previews", "soma_a1_3mf_plates.png")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    scene.render.filepath = out
    bpy.ops.render.render(write_still=True)
    print("RENDERED_SOMA_3MF_PLATES:", out)


if __name__ == "__main__":
    main()
