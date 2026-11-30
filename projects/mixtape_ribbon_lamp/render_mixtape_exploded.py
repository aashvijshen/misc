#!/usr/bin/env python3
"""Render clean isometric engineering exploded assembly diagram (`previews/exploded_cad_render.png`)."""

import math
import os
import bpy
from mathutils import Vector
from PIL import Image, ImageDraw, ImageFont

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
PREV_DIR = os.path.join(PROJ_DIR, "previews")


def _hex_rgba(hx: str):
    h = hx.lstrip("#")
    return tuple(pow(int(h[i:i + 2], 16) / 255.0, 2.2) for i in (0, 2, 4)) + (1.0,)


def _mat(name: str, hex_col: str, rough: float = 0.55, metal: float = 0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = _hex_rgba(hex_col)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    if "Emission Strength" in b.inputs:
        b.inputs["Emission Strength"].default_value = 0.0
    return m


def _point_at(cam, tgt: Vector):
    cam.rotation_euler = (tgt - cam.location).to_track_quat("-Z", "Y").to_euler()


def render_exploded():
    os.makedirs(PREV_DIR, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=os.path.join(PROJ_DIR, "model.blend"))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.samples = 64
    scene.cycles.use_denoising = True
    try:
        den_items = [e.identifier for e in scene.cycles.bl_rna.properties["denoiser"].enum_items]
        if "OPENIMAGEDENOISE" in den_items:
            scene.cycles.denoiser = "OPENIMAGEDENOISE"
    except Exception:
        pass
    scene.render.resolution_x = 1600
    scene.render.resolution_y = 1000

    mats = {
        "Asm_Plinth": _mat("Slate", "#3A3F45", 0.52),
        "Asm_Ribbon": _mat("SlateR", "#3A3F45", 0.52),
        "Asm_Arch": _mat("SlateA", "#3A3F45", 0.52),
        "Asm_Faceplate": _mat("SlateFP", "#3A3F45", 0.52),
        "Asm_Body": _mat("Cream", "#F2EAD8", 0.56),
        "Asm_Door": _mat("CreamD", "#F2EAD8", 0.56),
        "Asm_Plaque": _mat("CreamP", "#F2EAD8", 0.56),
        "Asm_Window": _mat("Frosted", "#F6E7CF", 0.35),
        "Asm_Keys": _mat("Coral", "#E26D5A", 0.65),
        "Asm_PadL": _mat("CoralL", "#E26D5A", 0.65),
        "Asm_PadR": _mat("CoralR", "#E26D5A", 0.65),
        "Asm_AcaciaWood": _mat("Acacia", "#8A532B", 0.45),
        "Asm_TIG_ER308L": _mat("SteelT", "#B8C0C8", 0.25, 0.96),
        "Asm_Ball_0": _mat("Steel0", "#B8C0C8", 0.22, 0.96),
        "Asm_Ball_1": _mat("Steel1", "#B8C0C8", 0.22, 0.96),
        "Asm_Ball_2": _mat("Steel2", "#B8C0C8", 0.22, 0.96),
        "Asm_USBC_Puck": _mat("PuckWhite", "#E6E4DF", 0.40),
    }

    shifts = {
        "Asm_Plinth": Vector((0.0, 0.0, 0.0)),
        "Asm_Plaque": Vector((0.0, -38.0, -14.0)),
        "Asm_Ball_0": Vector((0.0, 0.0, -22.0)),
        "Asm_Ball_1": Vector((-18.0, 0.0, -22.0)),
        "Asm_Ball_2": Vector((18.0, 0.0, -22.0)),
        "Asm_AcaciaWood": Vector((0.0, -14.0, 32.0)),
        "Asm_Ribbon": Vector((0.0, 24.0, 48.0)),
        "Asm_TIG_ER308L": Vector((38.0, 38.0, 56.0)),
        "Asm_Body": Vector((0.0, 0.0, 78.0)),
        "Asm_Window": Vector((0.0, -34.0, 74.0)),
        "Asm_Faceplate": Vector((0.0, -72.0, 72.0)),
        "Asm_Keys": Vector((0.0, -56.0, 56.0)),
        "Asm_USBC_Puck": Vector((0.0, 44.0, 82.0)),
        "Asm_Door": Vector((0.0, 80.0, 90.0)),
        "Asm_Arch": Vector((0.0, 0.0, 126.0)),
        "Asm_PadL": Vector((-44.0, 0.0, 100.0)),
        "Asm_PadR": Vector((44.0, 0.0, 100.0)),
    }

    for obj in list(bpy.data.objects):
        if obj.name in mats:
            obj.hide_render = False
            obj.location += shifts.get(obj.name, Vector((0, 0, 0)))
            obj.data.materials.clear()
            obj.data.materials.append(mats[obj.name])
            for poly in obj.data.polygons:
                poly.use_smooth = True
        else:
            obj.hide_render = True

    # Add crisp NTAG215 Spotify NFC disc behind BayonetDoor
    bpy.ops.mesh.primitive_cylinder_add(vertices=48, radius=12.5, depth=1.0, location=(0.0, 118.0, 120.0), rotation=(math.radians(76.0), 0.0, 0.0))
    nfc = bpy.context.active_object
    nfc.name = "Asm_NTAG215_Disc"
    nfc.data.materials.append(_mat("NFCCopper", "#D29B4F", 0.35, 0.65))

    bpy.ops.mesh.primitive_plane_add(size=2400.0, location=(0.0, 0.0, -42.0))
    floor = bpy.context.active_object
    floor.data.materials.append(_mat("CleanFloor", "#E9E6DF", 0.85))

    world = scene.world or bpy.data.worlds.new("World")
    scene.world = world
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs["Color"].default_value = (0.86, 0.86, 0.85, 1.0)
    world.node_tree.nodes["Background"].inputs["Strength"].default_value = 0.85

    k_d = bpy.data.lights.new("ExplodeKey", type="AREA")
    k_d.energy = 3200000.0
    k_d.size = 500.0
    k = bpy.data.objects.new("ExplodeKey", k_d)
    k.location = (-380.0, -340.0, 520.0)
    bpy.context.collection.objects.link(k)
    _point_at(k, Vector((0.0, 24.0, 125.0)))

    r_d = bpy.data.lights.new("ExplodeRim", type="AREA")
    r_d.energy = 950000.0
    r_d.size = 420.0
    r_obj = bpy.data.objects.new("ExplodeRim", r_d)
    r_obj.location = (380.0, 220.0, 360.0)
    bpy.context.collection.objects.link(r_obj)
    _point_at(r_obj, Vector((0.0, 20.0, 120.0)))

    cam_d = bpy.data.cameras.new("ExplodeCam")
    cam_d.lens = 34.0
    cam_d.clip_start = 1.0
    cam_d.clip_end = 10000.0
    cam = bpy.data.objects.new("ExplodeCam", cam_d)
    cam.location = Vector((-455.0, -445.0, 295.0))
    bpy.context.collection.objects.link(cam)
    _point_at(cam, Vector((0.0, 36.0, 128.0)))
    scene.camera = cam

    out_png = os.path.join(PREV_DIR, "exploded_cad_render.png")
    scene.render.filepath = out_png
    bpy.ops.render.render(write_still=True)

    im = Image.open(out_png).convert("RGB")
    dr = ImageDraw.Draw(im)
    try:
        fn = ImageFont.load_default(size=18)
    except TypeError:
        fn = ImageFont.load_default()
    dr.rectangle([24, 24, 960, 62], fill=(32, 34, 38))
    dr.text((40, 34), "MIXTAPE RIBBON LAMP (NODE 257) | EXPLODED BOM: 3 SPOOLS + ACACIA + ER308L TIG + USB-C + NTAG215", fill=(242, 234, 216), font=fn)
    im.save(out_png)


if __name__ == "__main__":
    render_exploded()
